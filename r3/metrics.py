"""Qini theo đúng công thức trong đề thi vòng 3.1 (trang 18)."""
import numpy as np


def qini_curve(y, t, score, weight=None):
    """gain(phi) = conv_treated(phi)/N_treated - conv_control(phi)/N_control.

    N là TỔNG số khách mỗi nhóm, nên điểm cuối của đường cong bằng đúng ATE thô.
    Khách trùng score được gộp thành một điểm để kết quả không phụ thuộc thứ tự dòng.
    """
    y, t, score = np.asarray(y, float), np.asarray(t), np.asarray(score, float)
    w = np.ones_like(y) if weight is None else np.asarray(weight, float)
    if not np.isfinite(score).all():
        raise ValueError("score có NaN/inf")
    order = np.argsort(-score, kind="stable")
    return _curve_sorted(y[order], t[order], w[order], _tie_ends(score[order]))


def _tie_ends(sorted_score):
    return np.r_[np.flatnonzero(np.diff(sorted_score)), len(sorted_score) - 1]


def _curve_sorted(y, t, w, ends):
    wt, wc = w * (t == 1), w * (t == 0)
    gain = np.cumsum(wt * y) / wt.sum() - np.cumsum(wc * y) / wc.sum()
    frac = np.cumsum(w) / w.sum()
    return np.r_[0.0, frac[ends]], np.r_[0.0, gain[ends]]


def _area(frac, gain):
    return np.trapezoid(gain, frac) - gain[-1] / 2


def qini_coefficient(y, t, score, weight=None):
    """AUC_model - AUC_random."""
    return _area(*qini_curve(y, t, score, weight))


def bootstrap_qini(y, t, scores, n_boot=200, seed=0):
    """Bootstrap theo khách hàng, dùng chung mẫu cho mọi model để so sánh theo cặp.

    scores: dict tên -> score. Trả về dict tên -> mảng n_boot.
    """
    y, t = np.asarray(y, float), np.asarray(t)
    prepared = {}
    for name, s in scores.items():
        s = np.asarray(s, float)
        order = np.argsort(-s, kind="stable")
        prepared[name] = (order, y[order], t[order], _tie_ends(s[order]))
    rng = np.random.default_rng(seed)
    out = {name: np.empty(n_boot) for name in scores}
    for b in range(n_boot):
        w = rng.poisson(1.0, len(y)).astype(float)
        for name, (order, ys, ts, ends) in prepared.items():
            out[name][b] = _area(*_curve_sorted(ys, ts, w[order], ends))
    return out


def qini_adjusted(phi, score):
    """Qini tính từ pseudo-outcome AIPW, đã hiệu chỉnh lệch nhóm. Trả về (qini, se)."""
    phi, score = np.asarray(phi, float), np.asarray(score, float)
    order = np.argsort(-score, kind="stable")
    ends = _tie_ends(score[order])
    # Mỗi khách góp phi vào mọi điểm từ thứ hạng của mình trở đi: trọng số 1 - hạng - 1/2.
    start = np.r_[0, ends[:-1] + 1]
    mid = (start + ends + 1) / 2 / len(phi)
    weight = 0.5 - np.repeat(mid, ends - start + 1)
    x = phi[order] * weight
    return x.mean(), x.std(ddof=1) / len(x) ** 0.5


def ate(y, t):
    """ATE thô và sai số chuẩn."""
    y, t = np.asarray(y, float), np.asarray(t)
    a, b = y[t == 1], y[t == 0]
    return a.mean() - b.mean(), np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
