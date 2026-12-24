"""Framework đánh giá campaign: chất lượng NPU trên chi phí, trong cùng cửa sổ 30 ngày."""
import numpy as np
import pandas as pd

GO, STOP = "Mở rộng", "Dừng/làm lại"
MIN_NPU = 100  # dưới mức này khoảng tin cậy quá rộng để kết luận


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z**2 / n
    mid = (p + z**2 / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return mid - half, mid + half


def expected_rate(npu, level="report_cat"):
    """Tỷ lệ kỳ vọng của mỗi NPU theo danh mục merchant đầu tiên x tháng, bỏ chính
    campaign của họ ra. Ô quá mỏng (<50 NPU khác) lùi về danh mục, rồi về toàn bộ."""
    y = npu["organic_retained"].astype(float)

    def leave_out(keys):
        if keys:
            g, c = npu.groupby(keys), npu.groupby(keys + ["campaignID"])
            tot, n = (g["organic_retained"].transform(f).astype(float) for f in ("sum", "size"))
        else:
            c = npu.groupby("campaignID")
            tot, n = float(y.sum()), float(len(y))
        own, m = (c["organic_retained"].transform(f).astype(float) for f in ("sum", "size"))
        rest = n - m
        return ((tot - own) / rest.where(rest > 0)).where(rest >= 50)

    return leave_out([level, "month"]).fillna(leave_out([level])).fillna(leave_out([]))


def campaign_table(npu, min_npu=MIN_NPU, z=1.96, level="report_cat"):
    total = npu.groupby("campaignID").size()
    m = npu[npu["mature"]].copy()
    m["expected"] = expected_rate(m, level)
    g = m.groupby("campaignID")
    t = pd.DataFrame({
        "npu": total,
        "npu_mature": g.size(),
        "first_seen": g["first_time"].min().dt.date,
        "last_seen": g["first_time"].max().dt.date,
        "main_category": g["report_cat"].agg(lambda s: s.mode().iat[0]),
        "retention": g["retained"].mean(),
        "organic_retention": g["organic_retained"].mean(),
        "expected": g["expected"].mean(),
        "tx_back": g["n_tx_back"].mean(),
        "organic_paid": g["organic_paid"].mean(),
        "expansion": g["expanded"].mean(),
        "cac": g["first_discount"].mean(),
        "discount_30d": g["discount_window"].mean(),
    })
    t = t[t["npu_mature"] >= min_npu].copy()
    k = m[m["organic_retained"]].groupby("campaignID").size().reindex(t.index, fill_value=0)
    t["ci_low"], t["ci_high"] = wilson(k, t["npu_mature"], z)
    t["promo_only"] = 1 - (t["organic_retention"] / t["retention"])
    t["vs_expected"] = t["organic_retention"] - t["expected"]
    t["cost_per_quality"] = t["discount_30d"] * t["npu_mature"] / k.where(k > 0)

    bench = {"organic_retention": m["organic_retained"].mean(),
             "cost_per_quality": m["discount_window"].sum() / m["organic_retained"].sum()}
    # Phải hơn (hoặc kém) CẢ mức chung lẫn mức kỳ vọng của danh mục, để không thưởng
    # hay phạt campaign chỉ vì merchant của nó vốn dễ/khó giữ chân.
    base = bench["organic_retention"]
    t["quality"] = np.select([t["ci_low"] > t["expected"].clip(lower=base),
                              t["ci_high"] < t["expected"].clip(upper=base)], ["Cao", "Thấp"], "Trung bình")
    cheap = t["cost_per_quality"] <= bench["cost_per_quality"]
    t["action"] = np.select(
        [(t["quality"] == "Cao") & cheap, (t["quality"] == "Cao"), (t["quality"] == "Thấp") & ~cheap,
         (t["quality"] == "Thấp")],
        [GO, "Giữ, giảm chi phí", STOP, "Sửa chất lượng"], "Theo dõi")
    return t.sort_values("npu", ascending=False), bench


def validate(npu, min_npu=MIN_NPU):
    """Chỉ số 30 ngày đầu có dự báo được NPU còn tự nguyện giao dịch ngày 31-90 không?"""
    m = npu[npu["mature_90"]]
    g = m.groupby("campaignID")
    t = pd.DataFrame({"n": g.size(), "future": g["organic_31_90"].mean(),
                      "Số NPU": g.size(), "Retention 30 ngày": g["retained"].mean(),
                      "Retention tự nguyện 30 ngày": g["organic_retained"].mean(),
                      "CAC giao dịch đầu": g["first_discount"].mean(),
                      "Số giao dịch quay lại": g["n_tx_back"].mean()})
    t = t[t["n"] >= min_npu]
    rho = t.drop(columns=["n", "future"]).corrwith(t["future"], method="spearman")
    return rho.rename("spearman").sort_values(ascending=False), len(t)
