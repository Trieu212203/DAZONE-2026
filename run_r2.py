"""Pipeline vòng 2 (ZaloPay): python run_r2.py"""
import pandas as pd

from r2 import dashboard, data, framework

OUT = data.ROOT / "outputs" / "r2"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tx, _ = data.load()
    npu = data.build_npu(tx)
    m = npu[npu["mature"]]
    ok = tx[tx["transStatus"] == 1]
    summary = pd.Series({
        "npu": len(npu), "campaigns": npu["campaignID"].nunique(),
        "npu_mature": len(m), "success_rate": len(ok) / len(tx),
        "gmv": ok["amount"].sum(), "discount_total": ok["discountAmount"].sum(),
        "discount_first_tx": npu["first_discount"].sum(),
        "cac_first_tx": npu["first_discount"].mean(),
        "retention_30d": m["retained"].mean(), "organic_retention_30d": m["organic_retained"].mean(),
    }, name="value")
    table, bench = framework.campaign_table(npu)
    rho, n = framework.validate(npu)
    summary["cost_per_quality"] = bench["cost_per_quality"]
    spend = m.groupby(m["campaignID"].map(table["action"]).fillna("Dưới 100 NPU"))
    actions = spend.agg(npu=("mature", "size"), discount_30d=("discount_window", "sum"),
                        organic_retained=("organic_retained", "sum"))
    actions["share_npu"] = actions["npu"] / actions["npu"].sum()
    actions["share_discount"] = actions["discount_30d"] / actions["discount_30d"].sum()
    actions["share_quality"] = actions["organic_retained"] / actions["organic_retained"].sum()
    monthly = npu.groupby("month").agg(npu=("mature", "size"), cac=("first_discount", "mean"))
    monthly["organic_retention"] = m.groupby("month")["organic_retained"].mean()
    monthly["mature_share"] = npu.groupby("month")["mature"].mean()
    cat = m.groupby("report_cat").agg(npu=("mature", "size"), retention=("retained", "mean"),
                                      organic_retention=("organic_retained", "mean"),
                                      cac=("first_discount", "mean")).sort_values("npu", ascending=False)
    for name, d in {"summary": summary, "campaigns": table, "monthly": monthly,
                    "categories": cat, "actions": actions, "validation": rho}.items():
        d.to_csv(OUT / f"{name}.csv")
    dashboard.write(npu, table, bench, OUT / "dashboard.html")
    pd.options.display.width = 250
    pd.options.display.max_columns = 40
    print(summary.map("{:,.4f}".format).to_string(), "\n")
    print(monthly.round(3), "\n"); print(cat.round(3), "\n"); print(rho.round(3), "campaigns:", n, "\n")
    show = ["npu", "npu_mature", "main_category", "retention", "organic_retention", "ci_low", "ci_high",
            "expected", "vs_expected", "expansion", "cac", "discount_30d", "cost_per_quality", "action"]
    print(table[show].round(3).to_string()); print(actions.round(3).to_string())


if __name__ == "__main__":
    main()
