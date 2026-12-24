"""Toàn bộ con số của vòng 2. Báo cáo, slide và dashboard chỉ đọc từ đây, không gõ số tay."""
import numpy as np
import pandas as pd

from . import data, framework
from .framework import GO, STOP

GOOD, BAD = 7623, 8932       # cặp phân tích sâu: cùng use case, cùng mức giảm
SMALL = "Dưới 100 NPU"
DAYS = (3, 7, 14, 21, 30)


def overview(tx, npu):
    m, ok = npu[npu["mature"]], tx[tx["transStatus"] == 1]
    size = npu["campaignID"].value_counts()
    gap = ok[ok["userID"].isin(npu.index)].sort_values(["time", "transID"]).groupby("userID")["time"]
    second = (gap.diff())[gap.cumcount() == 1]
    return pd.Series({
        "transactions": len(tx), "success_rate": len(ok) / len(tx), "gmv": ok["amount"].sum(),
        "npu": len(npu), "campaigns": npu["campaignID"].nunique(), "npu_mature": len(m),
        "top10_share": size.head(10).sum() / len(npu), "campaigns_under_10": (size < 10).sum(),
        "second_within_1h": (second <= pd.Timedelta(hours=1)).mean(),
        "discount_total": ok["discountAmount"].sum(), "discount_first_tx": npu["first_discount"].sum(),
        "cac_first_tx": npu["first_discount"].mean(), "retention_30d": m["retained"].mean(),
        "organic_retention_30d": m["organic_retained"].mean(),
        "cost_per_quality": m["discount_window"].sum() / m["organic_retained"].sum(),
        "discount_without_campaign": ((ok["campaignID"] == 0) & (ok["discountAmount"] > 0)).sum(),
    }, name="value", dtype=float)


def breakdown(npu, key):
    """NPU và CAC tính trên mọi NPU; chất lượng chỉ trên NPU đủ cửa sổ."""
    m = npu[npu["mature"]].groupby(key)
    t = npu.groupby(key).agg(npu=("mature", "size"), mature_share=("mature", "mean"), cac=("first_discount", "mean"))
    t["npu_mature"], t["retention"] = m.size(), m["retained"].mean()
    t["organic_retention"] = m["organic_retained"].mean()
    t["cost_per_quality"] = m["discount_window"].sum() / m["organic_retained"].sum()
    return t


def return_curve(npu):
    """Tỷ lệ NPU đã quay lại, cộng dồn theo ngày."""
    m = npu[npu["mature"]]
    return pd.DataFrame({"any": [(m["back_day"] <= d).mean() for d in DAYS],
                         "organic": [(m["organic_day"] <= d).mean() for d in DAYS]},
                        index=pd.Index(DAYS, name="day"))


def later_value(npu):
    """Hành vi 30 ngày đầu -> còn giao dịch tự nguyện ở ngày 31-90."""
    m = npu[npu["mature_90"]]
    g = np.select([m["organic_retained"], m["retained"]], ["organic", "promo"], "none")
    return m.groupby(g)["organic_31_90"].agg(npu="size", rate="mean")


def action_summary(npu, table):
    m = npu[npu["mature"]]
    label = lambda d: d["campaignID"].map(table["action"]).fillna(SMALL)
    t = m.groupby(label(m)).agg(npu=("mature", "size"), discount_30d=("discount_window", "sum"),
                                organic_retained=("organic_retained", "sum"))
    t.index.name = "action"
    t["campaigns"] = table["action"].value_counts()
    t.loc[SMALL, "campaigns"] = npu["campaignID"].nunique() - len(table)
    for new, old in {"share_npu": "npu", "share_discount": "discount_30d", "share_quality": "organic_retained"}.items():
        t[new] = t[old] / t[old].sum()
    t["cost_per_quality"] = t["discount_30d"] / t["organic_retained"]
    late = npu[npu["mature_90"]]
    t["organic_31_90"] = late.groupby(label(late))["organic_31_90"].mean()
    return t


def robustness(tx, npu, table, repeats=50, seed=0):
    """Đổi từng giả định rồi xem nhãn có đổi không; và chấm nhãn trên nửa user chưa dùng để gán."""
    base = table["action"]
    runs = {"Cửa sổ 14 ngày": (dict(window=14), 1.96), "Cửa sổ 45 ngày": (dict(window=45), 1.96),
            "Cửa sổ 60 ngày": (dict(window=60), 1.96), "Bỏ qua 1 giờ đầu": (dict(grace=1 / 24), 1.96),
            "Bỏ qua 3 ngày đầu": (dict(grace=3), 1.96), "Bỏ qua 7 ngày đầu": (dict(grace=7), 1.96),
            "Khoảng tin cậy 99%": ({}, 2.576)}
    labels = {k: framework.campaign_table(data.build_npu(tx, **kw) if kw else npu, z=z)[0]["action"]
              for k, (kw, z) in runs.items()}
    labels["Kỳ vọng theo use case"] = framework.campaign_table(npu, level="report_sub_cat")[0]["action"]
    rows = {}
    for name, new in labels.items():
        j = pd.DataFrame({"a": base, "b": new}).dropna()
        rows[name] = {"campaigns": len(j), "same": (j["a"] == j["b"]).mean(),
                      "flipped": int(((j["a"] == GO) & (j["b"] == STOP) | (j["a"] == STOP) & (j["b"] == GO)).sum()),
                      "good": new.get(GOOD), "bad": new.get(BAD)}
    rng, out = np.random.default_rng(seed), []
    for _ in range(repeats):
        half = rng.random(len(npu)) < .5
        label = framework.campaign_table(npu[half], min_npu=framework.MIN_NPU // 2)[0]["action"]
        rest = npu[~half & npu["mature"]]
        g = rest.groupby(rest["campaignID"].map(label))
        out.append(pd.DataFrame({"organic_retention": g["organic_retained"].mean(),
                                 "cost_per_quality": g["discount_window"].sum() / g["organic_retained"].sum()}))
    holdout = pd.concat(out).groupby(level=0).mean().loc[[GO, STOP]]
    holdout.index.name = "action"
    return pd.DataFrame(rows).T.rename_axis("assumption"), holdout


def deep_dive(tx, users, npu, table):
    born = users.set_index("userID")["created_account_date"]
    ok = tx[(tx["transStatus"] == 1) & (tx["campaignID"] > 0) & tx["userID"].isin(npu.index)]
    day = (ok["time"] - ok["userID"].map(npu["first_time"])).dt.total_seconds() / 86400
    promo = ok[(day <= data.WINDOW)]
    shared = sorted(set.intersection(*[set(npu.loc[(npu["campaignID"] == c) & npu["mature"], "month"].value_counts()
                                          .loc[lambda s: s >= framework.MIN_NPU].index) for c in (GOOD, BAD)]))
    col, chain = {}, {}
    for c in (GOOD, BAD):
        m = npu[(npu["campaignID"] == c) & npu["mature"]]
        r = table.loc[c]
        mine = promo[promo["userID"].isin(m.index)]
        same = m[m["month"].isin(shared)]
        col[c] = {"npu": r["npu"], "npu_mature": r["npu_mature"], "cac": r["cac"],
                  "retention": r["retention"], "organic_retention": r["organic_retention"], "expected": r["expected"],
                  "same_month": same["organic_retained"].mean(), "same_month_npu": len(same),
                  "organic_31_90": m.loc[m["mature_90"], "organic_31_90"].mean(),
                  "first_amount": m["first_amount"].median(), "amount_20k": (m["first_amount"] == 20000).mean(),
                  "new_account": ((m["first_time"] - born.reindex(m.index)).dt.days < 7).mean(),
                  "promo_tx": len(mine) / len(m), "discount_30d": r["discount_30d"],
                  "cost_per_quality": r["cost_per_quality"], "expansion": r["expansion"]}
        chain[c] = mine.loc[mine["campaignID"] != c, "campaignID"].value_counts().head(4).index.tolist()
    return pd.DataFrame(col).rename_axis("metric"), chain, shared


def ab_size(p, lift=.05, z=1.96 + .8416):
    """NPU mỗi nhóm để phát hiện mức tăng `lift` (ý nghĩa 5% hai phía, lực kiểm định 80%)."""
    q = p + lift
    return z**2 * (p * (1 - p) + q * (1 - q)) / lift**2


def run():
    tx, users = data.load()
    npu = data.build_npu(tx)
    table, bench = framework.campaign_table(npu)
    rho, n_rho = framework.validate(npu)
    robust, holdout = robustness(tx, npu, table)
    dive, chain, shared = deep_dive(tx, users, npu, table)
    r = dict(npu=npu, ab_size=ab_size(table.loc[BAD, "organic_retention"]), bench=bench, n_rho=n_rho, chain=chain, shared=shared, tables=dict(
        summary=overview(tx, npu), campaigns=table, actions=action_summary(npu, table),
        monthly=breakdown(npu, "month"),
        categories=breakdown(npu, "report_cat").sort_values("npu", ascending=False),
        usecases=breakdown(npu, ["report_cat", "report_sub_cat"]).sort_values("npu", ascending=False),
        return_curve=return_curve(npu), later_value=later_value(npu), validation=rho,
        robustness=robust, holdout=holdout, deep_dive=dive))
    # Lời văn trong báo cáo và slide dựa trên các kết luận này: dữ liệu đổi thì phải viết lại.
    assert table.loc[GOOD, "action"] == GO and table.loc[BAD, "action"] == STOP
    assert robust["flipped"].sum() == 0 and table["npu"].idxmax() == BAD
    return r
