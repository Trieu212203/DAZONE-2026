"""Các uplift learner. Interface chung: fit(X, y, t), predict(X) -> uplift."""
import numpy as np
from joblib import Parallel, delayed
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, QuantileTransformer

SEED = 2026
_TREE = dict(learning_rate=0.03, subsample=0.8, subsample_freq=1, colsample_bytree=0.6,
             reg_lambda=20.0, random_state=SEED, n_jobs=1, verbose=-1)


def clf():
    return LGBMClassifier(n_estimators=200, num_leaves=15, min_child_samples=300, **_TREE)


def effect_reg():
    # Tín hiệu uplift rất nhỏ so với nhiễu: cây nông, lá lớn.
    return LGBMRegressor(n_estimators=120, num_leaves=6, min_child_samples=2000, **_TREE)


def logit(X):
    cat = X.select_dtypes(exclude="number").columns.tolist()
    num = [c for c in X.columns if c not in cat]
    prep = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                              QuantileTransformer(n_quantiles=100, random_state=SEED)), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=100), cat),
    ])
    return make_pipeline(prep, LogisticRegression(C=0.05, max_iter=500))


def _p(model, X):
    return model.predict_proba(X)[:, 1]


def _crossfit(X, y, t, folds=3):
    """Dự đoán ngoài-fold của mu0, mu1 và propensity e(x)."""
    mu0, mu1, e = (np.empty(len(y)) for _ in range(3))
    for tr, va in StratifiedKFold(folds, shuffle=True, random_state=SEED).split(X, 2 * t + y):
        Xtr, ytr, ttr, Xva = X.iloc[tr], y[tr], t[tr], X.iloc[va]
        mu0[va] = _p(clf().fit(Xtr[ttr == 0], ytr[ttr == 0]), Xva)
        mu1[va] = _p(clf().fit(Xtr[ttr == 1], ytr[ttr == 1]), Xva)
        e[va] = _p(clf().fit(Xtr, ttr), Xva)
    return mu0, mu1, np.clip(e, 0.1, 0.9)


def aipw(y, t, mu0, mu1, e):
    """Pseudo-outcome AIPW; trung bình của nó là ATE đã hiệu chỉnh lệch nhóm."""
    return mu1 - mu0 + t * (y - mu1) / e - (1 - t) * (y - mu0) / (1 - e)


def dr_pseudo_outcome(X, y, t):
    return aipw(y, t, *_crossfit(X, y, t))


class ConstantOdds:
    """Một P(y|x) chung + MỘT hệ số treatment chung trên thang log-odds.

    Uplift = sigmoid(l + d*(1-share)) - sigmoid(l - d*share). Nếu d > 0 và tỷ lệ
    chuyển đổi dưới 50%, thứ hạng trùng với xếp theo P(y|x): đây đồng thời là mốc
    "propensity ranking", nhưng trả ra uplift theo đơn vị xác suất.
    """
    def fit(self, X, y, t):
        self.m, self.share = clf().fit(X, y), t.mean()
        o1, o0 = (y[t == k].mean() / (1 - y[t == k].mean()) for k in (1, 0))
        self.delta = np.log(o1 / o0)
        return self

    def predict(self, X):
        p = np.clip(_p(self.m, X), 1e-6, 1 - 1e-6)
        l = np.log(p / (1 - p))
        sig = lambda z: 1 / (1 + np.exp(-z))
        return sig(l + self.delta * (1 - self.share)) - sig(l - self.delta * self.share)


class SLearner:
    def fit(self, X, y, t):
        self.m = clf().fit(X.assign(_t=t), y)
        return self

    def predict(self, X):
        return _p(self.m, X.assign(_t=1)) - _p(self.m, X.assign(_t=0))


class TLearner:
    def __init__(self, linear=False):
        self.linear = linear

    def fit(self, X, y, t):
        new = (lambda: logit(X)) if self.linear else clf
        self.m0, self.m1 = (new().fit(X[t == k], y[t == k]) for k in (0, 1))
        return self

    def predict(self, X):
        return _p(self.m1, X) - _p(self.m0, X)


class XDRLearner:
    """X-learner và DR-learner dùng chung nuisance; predict trả về 2 cột (x, dr)."""
    def fit(self, X, y, t):
        mu0, mu1, e = _crossfit(X, y, t)
        self.t1 = effect_reg().fit(X[t == 1], (y - mu0)[t == 1])
        self.t0 = effect_reg().fit(X[t == 0], (mu1 - y)[t == 0])
        self.dr = effect_reg().fit(X, aipw(y, t, mu0, mu1, e))
        self.share = t.mean()
        return self

    def predict(self, X):
        x = self.share * self.t0.predict(X) + (1 - self.share) * self.t1.predict(X)
        return np.column_stack([x, self.dr.predict(X)])


LEARNERS = {
    "constant_odds": ConstantOdds,
    "s_lgbm": SLearner,
    "t_logit": lambda: TLearner(linear=True),
    "t_lgbm": TLearner,
    "x_lgbm+dr_lgbm": XDRLearner,
}


def oof_predict(names, X, y, t, folds=5, seed=SEED, n_jobs=4):
    """Dự đoán ngoài-fold cho các learner; trả về dict tên -> uplift."""
    splits = list(StratifiedKFold(folds, shuffle=True, random_state=seed).split(X, 2 * t + y))

    def one(name, tr, va):
        p = LEARNERS[name]().fit(X.iloc[tr], y[tr], t[tr]).predict(X.iloc[va])
        return name, va, p.reshape(len(va), -1)

    out = {n: np.empty(len(y)) for name in names for n in name.split("+")}
    jobs = [(n, tr, va) for n in names for tr, va in splits]
    for name, va, p in Parallel(n_jobs=n_jobs)(delayed(one)(*j) for j in jobs):
        for i, n in enumerate(name.split("+")):
            out[n][va] = p[:, i]
    return out
