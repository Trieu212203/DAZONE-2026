"""Pipeline vòng 3.1: ATE -> so sánh learner (OOF Qini) -> chính sách -> dự đoán test.

    python run_r3.py                    # toàn bộ
    python run_r3.py --quick            # một seed CV, nhanh gần gấp đôi
    python run_r3.py --card-value 4     # 1 thẻ đáng giá bằng 4 khoản vay
"""
import argparse
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")  # worker joblib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from r3 import data, learners, metrics

OUT = data.ROOT / "outputs" / "r3"
# Hai seed CV: seed đầu để chọn model, seed sau để kiểm tra lựa chọn có ổn định không.
SEEDS = (2026, 7)
FINAL = "constant_odds"


def ate_table(tasks, phis):
    rows = []
    for name, (y, t) in tasks.items():
        raw, se = metrics.ate(y, t)
        phi = phis[name]
        rows.append({"task": name, "outcome": data.TASKS[name][0],
                     "treated_rate": y[t == 1].mean(), "control_rate": y[t == 0].mean(),
                     "ate_raw": raw, "se_raw": se,
                     "ate_aipw": phi.mean(), "se_aipw": phi.std(ddof=1) / len(phi) ** 0.5})
    return pd.DataFrame(rows)


def compare(name, y, t, phi, scores, seed):
    boot = metrics.bootstrap_qini(y, t, scores)
    rows = []
    for m, s in scores.items():
        lo, hi = np.percentile(boot[m], [2.5, 97.5])
        dlo, dhi = np.percentile(boot[m] - boot[FINAL], [2.5, 97.5])
        adj, adj_se = metrics.qini_adjusted(phi, s)
        rows.append({"task": name, "cv_seed": seed, "model": m,
                     "qini": metrics.qini_coefficient(y, t, s), "ci_low": lo, "ci_high": hi,
                     "diff_vs_final_low": dlo, "diff_vs_final_high": dhi,
                     "qini_adj": adj, "qini_adj_se": adj_se})
    return pd.DataFrame(rows).sort_values("qini", ascending=False)


def decile_table(df, score):
    d = 10 - pd.qcut(pd.Series(score).rank(method="first"), 10, labels=False)
    rows = []
    for k in range(1, 11):
        g = df[(d == k).to_numpy()]
        row = {"decile": k, "n": len(g)}
        for task in data.TASKS:
            y, t = data.outcome_and_treatment(g, task)
            est, se = metrics.ate(y, t)
            row |= {f"{task}_rate": y.mean(), f"{task}_uplift": est, f"{task}_se": se}
        rows.append(row)
    return pd.DataFrame(rows)


def policy_table(policies, phi_cash, phi_card, ratios):
    """Giá trị tăng thêm so với gửi Card cho tất cả, đơn vị: khoản vay / 1.000 KH.

    Đổi 1 khách từ Card sang Cash: được tau_cash khoản vay, mất tau_card thẻ.
    """
    rows = []
    for v in ratios:
        gain = phi_cash - v * phi_card
        for name, make in policies.items():
            send_cash = make(v)
            x = send_cash * gain
            diff = (send_cash - 1.0) * gain  # so với gửi Cash cho tất cả
            rows.append({"card_value": v, "policy": name, "share_cash": send_cash.mean(),
                         "value_per_1000": 1000 * x.mean(),
                         "se": 1000 * x.std(ddof=1) / len(x) ** 0.5,
                         "vs_all_cash_per_1000": 1000 * diff.mean(),
                         "vs_all_cash_se": 1000 * diff.std(ddof=1) / len(x) ** 0.5})
    return pd.DataFrame(rows)


def plot_qini(tasks, oof, path):
    titles = {"cash": "Cash: ký khoản vay", "card": "Card: mở thẻ", "any": "Tổng chuyển đổi"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, (name, (y, t)) in zip(axes, tasks.items()):
        for m, color, lw in [(FINAL, "#c8102e", 2), ("x_lgbm", "#4a5568", 1.2)]:
            f, g = metrics.qini_curve(y, t, oof[name][m])
            ax.plot(100 * f, 100 * g, color=color, lw=lw,
                    label=f"{m}  Qini={metrics.qini_coefficient(y, t, oof[name][m]):.5f}")
        ax.plot([0, 100], [0, 100 * g[-1]], "--", color="#a0aec0", label="Ngẫu nhiên")
        ax.set(title=titles[name], xlabel="% khách hàng được chọn", ylabel="Uplift tích lũy (điểm %)")
        ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--card-value", type=float, default=1.0,
                    help="Giá trị 1 thẻ tính theo số khoản vay (mặc định 1)")
    ap.add_argument("--quick", action="store_true", help="Một seed CV thay vì hai")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    df = data.load(data.TRAIN_PATH)
    X, cats = data.make_features(df)
    tasks = {k: data.outcome_and_treatment(df, k) for k in data.TASKS}

    phis = dict(zip(tasks, Parallel(n_jobs=3)(
        delayed(learners.dr_pseudo_outcome)(X, y, t) for y, t in tasks.values())))
    ates = ate_table(tasks, phis)
    ates.to_csv(OUT / "ate.csv", index=False)
    print(ates.round(5).to_string(index=False), "\n")

    oof, results = {}, []
    for seed in SEEDS[:1] if args.quick else SEEDS:
        for name, (y, t) in tasks.items():
            scores = learners.oof_predict(list(learners.LEARNERS), X, y, t, seed=seed)
            if seed == SEEDS[0]:
                oof[name] = scores
            results.append(compare(name, y, t, phis[name], scores, seed))
            print(results[-1].round(6).to_string(index=False), "\n", flush=True)
    pd.concat(results).to_csv(OUT / "model_comparison.csv", index=False)
    plot_qini(tasks, oof, OUT / "qini_curves.png")

    deciles = decile_table(df, oof["cash"][FINAL])
    deciles.to_csv(OUT / "deciles.csv", index=False)
    print(deciles.round(4).to_string(index=False), "\n")

    n = len(df)
    policies = {
        "all_card": lambda v: np.zeros(n),
        "all_cash": lambda v: np.ones(n),
        "constant_odds": lambda v: (oof["cash"][FINAL] > v * oof["card"][FINAL]).astype(float),
        "x_learner": lambda v: (oof["cash"]["x_lgbm"] > v * oof["card"]["x_lgbm"]).astype(float),
    }
    pol = policy_table(policies, phis["cash"], phis["card"], ratios=[1, 2, 3, 5, 8])
    pol.to_csv(OUT / "policy_value.csv", index=False)
    print(pol.round(3).to_string(index=False), "\n")

    test = data.load(data.TEST_PATH)
    Xt, _ = data.make_features(test, cats)
    pred = pd.DataFrame({"customer_id": test["customer_id"]})
    for name in ("cash", "card"):
        pred[f"uplift_{name}"] = learners.LEARNERS[FINAL]().fit(X, *tasks[name]).predict(Xt)
    pred["recommended_product"] = np.where(
        pred["uplift_cash"] >= args.card_value * pred["uplift_card"], "cash", "card")
    pred["priority_rank"] = pred["uplift_cash"].rank(ascending=False, method="first").astype(int)
    pred.to_csv(OUT / "test_predictions.csv", index=False)
    print(pred["recommended_product"].value_counts().to_string())
    print(pred.describe().round(5).to_string())


if __name__ == "__main__":
    main()
