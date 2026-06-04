from __future__ import annotations

import os
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"
FIGURE_DIR = OUTPUT_DIR / "figures"
os.environ.setdefault("MPLCONFIGDIR", str(OUTPUT_DIR / ".matplotlib"))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    import seaborn as sns
except ImportError:  # pragma: no cover
    sns = None


DATA_DIR = ROOT / "Data"
SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".parquet"}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(col).strip() for col in df.columns]
    return df


def scan_data_files() -> list[Path]:
    search_roots = [DATA_DIR if DATA_DIR.exists() else ROOT]
    files: list[Path] = []
    ignored_parts = {".venv", "outputs", "__pycache__"}

    for search_root in search_roots:
        for path in search_root.rglob("*"):
            if not path.is_file():
                continue
            if any(part in ignored_parts for part in path.parts):
                continue
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(path)

    return sorted(files)


def load_table(path: Path) -> dict[str, pd.DataFrame]:
    if path.suffix.lower() == ".csv":
        return {path.stem: normalize_columns(pd.read_csv(path))}
    if path.suffix.lower() in {".xlsx", ".xls"}:
        sheets = pd.read_excel(path, sheet_name=None)
        return {
            f"{path.stem}__{sheet_name}": normalize_columns(df)
            for sheet_name, df in sheets.items()
        }
    if path.suffix.lower() == ".parquet":
        return {path.stem: normalize_columns(pd.read_parquet(path))}
    return {}


def detect_table_roles(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    roles: dict[str, str] = {}
    for name, df in tables.items():
        cols = set(df.columns)
        if {"transID", "userID", "reqDate"}.issubset(cols):
            roles[name] = "transaction"
        elif {"appID", "report_cat"}.issubset(cols):
            roles[name] = "merchant"
        elif "userID" in cols:
            roles[name] = "user"
        else:
            roles[name] = "other"
    return roles


def print_table_overview(tables: dict[str, pd.DataFrame], roles: dict[str, str]) -> None:
    print("\n=== Loaded tables ===")
    for name, df in tables.items():
        print(f"\n[{name}] role={roles[name]} shape={df.shape}")
        print("columns:", list(df.columns))
        print("dtypes:")
        print(df.dtypes.astype(str).to_string())
        print("sample:")
        print(df.head(5).to_string(index=False))


def table_quality_summary(name: str, df: pd.DataFrame, role: str) -> list[dict]:
    rows = []
    for col in df.columns:
        missing_count = int(df[col].isna().sum())
        rows.append(
            {
                "table": name,
                "role": role,
                "metric": "column_missing",
                "column": col,
                "value": missing_count,
                "pct": missing_count / len(df) if len(df) else np.nan,
            }
        )

    rows.append(
        {
            "table": name,
            "role": role,
            "metric": "full_row_duplicates",
            "column": "",
            "value": int(df.duplicated().sum()),
            "pct": df.duplicated().mean() if len(df) else np.nan,
        }
    )

    for key in ["transID", "userID"]:
        if key in df.columns:
            dup_count = int(df[key].duplicated().sum())
            rows.append(
                {
                    "table": name,
                    "role": role,
                    "metric": f"duplicate_{key}",
                    "column": key,
                    "value": dup_count,
                    "pct": dup_count / len(df) if len(df) else np.nan,
                }
            )

    return rows


def parse_transaction_dates(txn: pd.DataFrame) -> pd.DataFrame:
    txn = txn.copy()
    if "reqDate" in txn.columns:
        txn["reqDate"] = pd.to_datetime(txn["reqDate"], errors="coerce")
    return txn


def add_promo_flag(txn: pd.DataFrame) -> pd.DataFrame:
    txn = txn.copy()
    promo_parts = []
    if "discountAmount" in txn.columns:
        txn["discountAmount"] = pd.to_numeric(txn["discountAmount"], errors="coerce")
        promo_parts.append(txn["discountAmount"].fillna(0).gt(0))
    if "campaignID" in txn.columns:
        campaign_not_null = txn["campaignID"].notna()
        if pd.api.types.is_numeric_dtype(txn["campaignID"]):
            campaign_not_null = campaign_not_null & txn["campaignID"].ne(0)
        promo_parts.append(campaign_not_null)
    txn["has_promotion"] = np.logical_or.reduce(promo_parts) if promo_parts else False
    return txn


def infer_success_flag(txn: pd.DataFrame) -> tuple[pd.Series | None, str]:
    if "transStatus" not in txn.columns:
        return None, "Missing transStatus; success/fail metrics skipped."

    status_counts = txn["transStatus"].value_counts(dropna=False).sort_index()
    message = "transStatus distribution:\n" + status_counts.to_string()

    non_null_statuses = set(txn["transStatus"].dropna().unique())
    if 1 in non_null_statuses:
        return txn["transStatus"].eq(1), message + "\nAssumption: transStatus == 1 is successful."
    if len(non_null_statuses) == 2:
        majority = txn["transStatus"].mode(dropna=True).iloc[0]
        return txn["transStatus"].eq(majority), (
            message
            + f"\nWarning: no status 1 found. Using majority status {majority!r} as a weak success proxy."
        )
    return None, message + "\nWarning: cannot confidently infer successful status."


def describe_numeric(txn: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    rows = []
    for col in columns:
        if col not in txn.columns:
            continue
        series = pd.to_numeric(txn[col], errors="coerce")
        desc = series.describe(percentiles=[0.01, 0.05, 0.5, 0.95, 0.99])
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        rows.append(
            {
                "column": col,
                "count": int(series.count()),
                "min": desc.get("min", np.nan),
                "p01": desc.get("1%", np.nan),
                "p05": desc.get("5%", np.nan),
                "median": desc.get("50%", np.nan),
                "mean": desc.get("mean", np.nan),
                "p95": desc.get("95%", np.nan),
                "p99": desc.get("99%", np.nan),
                "max": desc.get("max", np.nan),
                "iqr_outlier_count": int(((series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)).sum()),
            }
        )
    return pd.DataFrame(rows)


def save_barplot(df: pd.DataFrame, x: str, y: str, title: str, path: Path) -> None:
    if df.empty:
        return
    plt.figure(figsize=(12, 7))
    if sns:
        sns.barplot(data=df, x=x, y=y, color="#4c78a8")
    else:
        plt.barh(df[y].astype(str), df[x])
    plt.title(title)
    plt.xlabel(x)
    plt.ylabel(y)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def save_scatterplot(df: pd.DataFrame, x: str, y: str, title: str, path: Path) -> None:
    if df.empty or x not in df.columns or y not in df.columns:
        return
    plot_df = df[[x, y]].replace([np.inf, -np.inf], np.nan).dropna()
    if plot_df.empty:
        return
    plt.figure(figsize=(10, 7))
    if sns:
        sns.scatterplot(data=plot_df, x=x, y=y, alpha=0.75)
    else:
        plt.scatter(plot_df[x], plot_df[y], alpha=0.75)
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def build_first_txn(txn: pd.DataFrame) -> pd.DataFrame:
    required = {"userID", "reqDate"}
    if not required.issubset(txn.columns):
        raise ValueError(f"Cannot identify first transaction. Missing: {sorted(required - set(txn.columns))}")

    sort_cols = ["userID", "reqDate"]
    if "transID" in txn.columns:
        sort_cols.append("transID")
    first_txn = txn.sort_values(sort_cols).groupby("userID", as_index=False).head(1).copy()
    first_txn["is_first_promo"] = first_txn["has_promotion"]
    return first_txn


def build_user_behavior(txn: pd.DataFrame, first_txn: pd.DataFrame) -> pd.DataFrame:
    txn = txn.merge(
        first_txn[["userID", "reqDate"]].rename(columns={"reqDate": "first_reqDate"}),
        on="userID",
        how="inner",
    )
    txn["is_post_first"] = txn["reqDate"].gt(txn["first_reqDate"])
    txn["days_since_first"] = (txn["reqDate"] - txn["first_reqDate"]).dt.total_seconds() / 86400
    txn["is_d7_repeat"] = txn["is_post_first"] & txn["days_since_first"].between(0, 7, inclusive="right")
    txn["is_d30_repeat"] = txn["is_post_first"] & txn["days_since_first"].between(0, 30, inclusive="right")
    txn["is_non_promo"] = ~txn["has_promotion"]

    aggregations = {
        "transID": "count" if "transID" in txn.columns else "size",
        "is_post_first": "sum",
        "amount": "sum" if "amount" in txn.columns else "size",
        "userChargeAmount": "sum" if "userChargeAmount" in txn.columns else "size",
        "discountAmount": "sum" if "discountAmount" in txn.columns else "size",
        "has_promotion": "sum",
        "is_non_promo": "sum",
        "is_d7_repeat": "max",
        "is_d30_repeat": "max",
    }

    available_aggs = {k: v for k, v in aggregations.items() if k in txn.columns}
    behavior = txn.groupby("userID").agg(available_aggs)
    rename_map = {
        "transID": "total_txn_count",
        "is_post_first": "post_txn_count",
        "amount": "total_amount",
        "userChargeAmount": "total_paid_amount",
        "discountAmount": "total_discount",
        "has_promotion": "promo_txn_count",
        "is_non_promo": "non_promo_txn_count",
        "is_d7_repeat": "D7_retained",
        "is_d30_repeat": "D30_retained",
    }
    behavior = behavior.rename(columns=rename_map).reset_index()
    if "total_txn_count" not in behavior.columns:
        counts = txn.groupby("userID").size().rename("total_txn_count").reset_index()
        behavior = behavior.merge(counts, on="userID", how="left")

    second_txn = (
        txn[txn["is_post_first"]]
        .sort_values(["userID", "reqDate"])
        .groupby("userID", as_index=False)
        .head(1)[["userID", "days_since_first"]]
        .rename(columns={"days_since_first": "days_to_second_txn"})
    )
    behavior = behavior.merge(second_txn, on="userID", how="left")
    behavior["has_repeat"] = behavior["total_txn_count"].gt(1)
    behavior["promo_only_user"] = behavior.get("non_promo_txn_count", 0).eq(0)

    post_paid = txn[txn["is_post_first"]].groupby("userID")["userChargeAmount"].sum().rename("post_paid_amount")
    post_discount = txn[txn["is_post_first"]].groupby("userID")["discountAmount"].sum().rename("post_discount")
    behavior = behavior.merge(post_paid, on="userID", how="left").merge(post_discount, on="userID", how="left")
    behavior[["post_paid_amount", "post_discount"]] = behavior[["post_paid_amount", "post_discount"]].fillna(0)
    return behavior


def add_observation_windows(user_behavior: pd.DataFrame, first_txn: pd.DataFrame, max_date: pd.Timestamp) -> pd.DataFrame:
    out = user_behavior.merge(first_txn[["userID", "reqDate"]].rename(columns={"reqDate": "first_reqDate"}), on="userID")
    out["has_D7_window"] = out["first_reqDate"].le(max_date - pd.Timedelta(days=7))
    out["has_D30_window"] = out["first_reqDate"].le(max_date - pd.Timedelta(days=30))
    out["D7_retained_windowed"] = np.where(out["has_D7_window"], out["D7_retained"], np.nan)
    out["D30_retained_windowed"] = np.where(out["has_D30_window"], out["D30_retained"], np.nan)
    return out


def build_campaign_metrics(
    txn: pd.DataFrame,
    first_txn: pd.DataFrame,
    user_behavior: pd.DataFrame,
) -> pd.DataFrame:
    if "campaignID" not in first_txn.columns:
        return pd.DataFrame()

    acquired = first_txn[first_txn["is_first_promo"]].copy()
    campaign_user = acquired[["userID", "campaignID"]].merge(user_behavior, on="userID", how="left")

    user_metrics = campaign_user.groupby("campaignID").agg(
        total_npu=("userID", "nunique"),
        one_time_rate=("has_repeat", lambda x: 1 - x.mean()),
        repeat_rate=("has_repeat", "mean"),
        promo_only_user_rate=("promo_only_user", "mean"),
        D7_retention=("D7_retained_windowed", "mean"),
        D30_retention=("D30_retained_windowed", "mean"),
        D7_window_users=("has_D7_window", "sum"),
        D30_window_users=("has_D30_window", "sum"),
    )

    txn_by_acquired = txn.merge(acquired[["userID", "campaignID"]], on="userID", suffixes=("", "_first"))
    campaign_col = "campaignID_first"
    txn_metrics = txn_by_acquired.groupby(campaign_col).agg(
        total_transactions=("userID", "size"),
        total_paid_amount=("userChargeAmount", "sum"),
        total_discount=("discountAmount", "sum"),
        promo_txn_share=("has_promotion", "mean"),
    )

    metrics = user_metrics.join(txn_metrics, how="left")
    metrics["CAC"] = metrics["total_discount"] / metrics["total_npu"]
    metrics["paid_amount_per_discount"] = metrics["total_paid_amount"] / metrics["total_discount"].replace(0, np.nan)
    metrics["low_quality_signal_score"] = (
        metrics["one_time_rate"].fillna(0)
        + metrics["promo_only_user_rate"].fillna(0)
        + (1 - metrics["repeat_rate"].fillna(0))
    )
    return metrics.reset_index().sort_values(["total_npu", "repeat_rate"], ascending=[False, False])


def categorical_summary(df: pd.DataFrame, group_col: str, user_behavior: pd.DataFrame | None = None) -> pd.DataFrame:
    if group_col not in df.columns:
        return pd.DataFrame()
    summary = df.groupby(group_col).agg(
        transaction_count=("userID", "size"),
        unique_users=("userID", "nunique"),
    )
    return summary.reset_index().sort_values("transaction_count", ascending=False)


def write_notes(
    tables: dict[str, pd.DataFrame],
    roles: dict[str, str],
    txn: pd.DataFrame,
    success_message: str,
    first_txn: pd.DataFrame,
    user_behavior: pd.DataFrame,
    campaign_metrics: pd.DataFrame,
    numeric_summary: pd.DataFrame,
) -> None:
    lines: list[str] = []
    lines.append("# EDA Notes\n")
    lines.append("## Data Quality Notes\n")
    lines.append(f"- Tables loaded: {len(tables)}.")
    for name, df in tables.items():
        lines.append(f"- `{name}` ({roles[name]}): {df.shape[0]:,} rows x {df.shape[1]:,} columns.")
    lines.append(f"- {success_message.replace(chr(10), ' ')}")
    if "reqDate" in txn.columns:
        lines.append(f"- `reqDate` range: {txn['reqDate'].min()} to {txn['reqDate'].max()}.")
    if "transID" in txn.columns:
        lines.append(f"- Duplicate `transID`: {int(txn['transID'].duplicated().sum()):,}.")
    if not numeric_summary.empty:
        max_outlier = numeric_summary.sort_values("iqr_outlier_count", ascending=False).head(1)
        row = max_outlier.iloc[0]
        lines.append(f"- Highest IQR outlier count: `{row['column']}` with {int(row['iqr_outlier_count']):,} rows.")

    lines.append("\n## Initial Campaign Findings\n")
    promo_first = first_txn[first_txn["is_first_promo"]]
    lines.append(f"- Total users/NPU in transaction table: {first_txn['userID'].nunique():,}.")
    lines.append(f"- NPU with promotion at first transaction: {promo_first['userID'].nunique():,}.")
    if "campaignID" in promo_first.columns:
        lines.append(f"- Campaigns acquiring NPU: {promo_first['campaignID'].nunique():,}.")
    if not campaign_metrics.empty:
        top = campaign_metrics.head(5)
        lines.append("- Top campaigns by NPU:")
        for _, row in top.iterrows():
            lines.append(
                f"  - `{row['campaignID']}`: {int(row['total_npu']):,} NPU, "
                f"repeat_rate={row['repeat_rate']:.2%}, one_time_rate={row['one_time_rate']:.2%}, "
                f"CAC={row['CAC']:.2f}"
            )
        low_quality = campaign_metrics[campaign_metrics["total_npu"].ge(max(20, campaign_metrics["total_npu"].quantile(0.5)))]
        low_quality = low_quality.sort_values("low_quality_signal_score", ascending=False).head(5)
        lines.append("- Campaigns to inspect for low quality signals:")
        for _, row in low_quality.iterrows():
            lines.append(
                f"  - `{row['campaignID']}`: one_time={row['one_time_rate']:.2%}, "
                f"repeat={row['repeat_rate']:.2%}, promo_only={row['promo_only_user_rate']:.2%}"
            )

    lines.append("\n## User Behavior Findings\n")
    lines.append(f"- Overall repeat rate: {user_behavior['has_repeat'].mean():.2%}.")
    lines.append(f"- One-time user rate: {(~user_behavior['has_repeat']).mean():.2%}.")
    if "has_D7_window" in user_behavior.columns:
        d7 = user_behavior.loc[user_behavior["has_D7_window"], "D7_retained"].mean()
        d30 = user_behavior.loc[user_behavior["has_D30_window"], "D30_retained"].mean()
        lines.append(f"- D7 retention among users with full window: {d7:.2%}.")
        lines.append(f"- D30 retention among users with full window: {d30:.2%}.")
    lines.append(f"- Promo-only user rate: {user_behavior['promo_only_user'].mean():.2%}.")

    lines.append("\n## Next EDA Direction\n")
    lines.append("- Deep dive high-volume campaigns with high one-time and promo-only rates.")
    lines.append("- Compare first merchant/use case cohorts against repeat and non-promo repeat behavior.")
    lines.append("- Check whether failed transactions concentrate in specific platform/SOF/appID groups.")
    lines.append("- Build monthly cohorts if campaign timing is important for D7/D30 comparability.")

    (OUTPUT_DIR / "eda_notes.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    warnings.filterwarnings("ignore", category=UserWarning)
    OUTPUT_DIR.mkdir(exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    data_files = scan_data_files()
    if not data_files:
        raise FileNotFoundError("No CSV/Excel/Parquet files found.")

    tables: dict[str, pd.DataFrame] = {}
    for path in data_files:
        tables.update(load_table(path))

    roles = detect_table_roles(tables)
    print_table_overview(tables, roles)

    quality_rows = []
    for name, df in tables.items():
        quality_rows.extend(table_quality_summary(name, df, roles[name]))
    quality = pd.DataFrame(quality_rows)
    quality.to_csv(OUTPUT_DIR / "eda_data_quality_summary.csv", index=False)

    txn_names = [name for name, role in roles.items() if role == "transaction"]
    if not txn_names:
        raise ValueError("No transaction table detected. Need columns transID, userID, reqDate.")
    txn = parse_transaction_dates(tables[txn_names[0]])
    txn = add_promo_flag(txn)

    success_flag, success_message = infer_success_flag(txn)
    print("\n=== Success status check ===")
    print(success_message)
    if success_flag is not None:
        txn["is_success"] = success_flag

    numeric_cols = ["amount", "userChargeAmount", "discountAmount"]
    numeric_summary = describe_numeric(txn, numeric_cols)
    numeric_summary.to_csv(OUTPUT_DIR / "numeric_distribution_summary.csv", index=False)

    print("\n=== Numeric distributions ===")
    print(numeric_summary.to_string(index=False))

    unique_cols = ["userID", "campaignID", "appID", "platform", "sof", "deviceID", "userIP"]
    unique_summary = pd.DataFrame(
        [
            {"column": col, "unique_count": txn[col].nunique(dropna=True)}
            for col in unique_cols
            if col in txn.columns
        ]
    )
    unique_summary.to_csv(OUTPUT_DIR / "transaction_unique_counts.csv", index=False)
    print("\n=== Unique counts ===")
    print(unique_summary.to_string(index=False))

    first_txn = build_first_txn(txn)
    first_txn.to_csv(OUTPUT_DIR / "npu_first_txn.csv", index=False)

    total_npu = first_txn["userID"].nunique()
    promo_first_npu = first_txn["is_first_promo"].sum()
    campaign_count = first_txn.loc[first_txn["is_first_promo"], "campaignID"].nunique() if "campaignID" in first_txn else np.nan
    print("\n=== NPU first transaction ===")
    print(f"total NPU/users: {total_npu:,}")
    print(f"NPU with promotion at first transaction: {promo_first_npu:,}")
    print(f"campaigns acquiring NPU: {campaign_count:,}")
    if "campaignID" in first_txn.columns:
        print(first_txn[first_txn["is_first_promo"]]["campaignID"].value_counts().head(20).to_string())

    user_behavior = build_user_behavior(txn, first_txn)
    user_behavior = add_observation_windows(user_behavior, first_txn, txn["reqDate"].max())
    user_behavior.to_csv(OUTPUT_DIR / "user_behavior_summary.csv", index=False)

    campaign_metrics = build_campaign_metrics(txn, first_txn, user_behavior)
    campaign_metrics.to_csv(OUTPUT_DIR / "campaign_basic_metrics.csv", index=False)
    campaign_metrics[
        [
            "campaignID",
            "total_npu",
            "repeat_rate",
            "one_time_rate",
            "D7_retention",
            "D30_retention",
            "D7_window_users",
            "D30_window_users",
        ]
    ].to_csv(OUTPUT_DIR / "campaign_retention_metrics.csv", index=False)

    if not campaign_metrics.empty:
        save_barplot(
            campaign_metrics.head(20).sort_values("total_npu"),
            "total_npu",
            "campaignID",
            "Top 20 Campaigns by NPU",
            FIGURE_DIR / "top20_campaign_by_npu.png",
        )
        save_barplot(
            campaign_metrics.sort_values("total_discount", ascending=False).head(20).sort_values("total_discount"),
            "total_discount",
            "campaignID",
            "Top 20 Campaigns by Discount",
            FIGURE_DIR / "top20_campaign_by_discount.png",
        )
        save_scatterplot(
            campaign_metrics,
            "total_npu",
            "paid_amount_per_discount",
            "Campaign NPU vs Paid Amount per Discount",
            FIGURE_DIR / "campaign_npu_vs_paid_per_discount.png",
        )
        save_scatterplot(
            campaign_metrics,
            "total_npu",
            "repeat_rate",
            "Campaign NPU vs Repeat Rate",
            FIGURE_DIR / "campaign_npu_vs_repeat_rate.png",
        )

    merchant_names = [name for name, role in roles.items() if role == "merchant"]
    if merchant_names and "appID" in txn.columns:
        merchant = tables[merchant_names[0]]
        txn_merchant = txn.merge(merchant, on="appID", how="left")
        categorical_summary(txn_merchant, "report_cat").to_csv(OUTPUT_DIR / "merchant_category_summary.csv", index=False)
        categorical_summary(txn_merchant, "report_sub_cat").to_csv(OUTPUT_DIR / "merchant_sub_category_summary.csv", index=False)

        first_category = first_txn.merge(merchant, on="appID", how="left")
        first_category.groupby(["campaignID", "report_cat"], dropna=False).size().rename("npu").reset_index().sort_values(
            "npu", ascending=False
        ).to_csv(OUTPUT_DIR / "campaign_category_npu.csv", index=False)
        first_category.groupby("report_cat", dropna=False)["userID"].nunique().rename("npu").reset_index().sort_values(
            "npu", ascending=False
        ).to_csv(OUTPUT_DIR / "first_category_npu.csv", index=False)

    for col in ["platform", "sof"]:
        if col in txn.columns:
            categorical_summary(txn, col).to_csv(OUTPUT_DIR / f"{col}_transaction_summary.csv", index=False)
            first_col = first_txn[["userID", col]].merge(user_behavior[["userID", "has_repeat"]], on="userID", how="left")
            first_col.groupby(col).agg(
                npu=("userID", "nunique"),
                repeat_rate=("has_repeat", "mean"),
            ).reset_index().sort_values("npu", ascending=False).to_csv(OUTPUT_DIR / f"first_{col}_npu_repeat.csv", index=False)

    promo_dependency = user_behavior.merge(first_txn[["userID", "campaignID"]], on="userID", how="left")
    promo_dependency.groupby("campaignID").agg(
        npu=("userID", "nunique"),
        promotion_only_user_rate=("promo_only_user", "mean"),
        non_promo_repeat_rate=("non_promo_txn_count", lambda x: x.gt(0).mean()),
        avg_post_discount=("post_discount", "mean"),
        avg_post_paid_amount=("post_paid_amount", "mean"),
    ).reset_index().sort_values(["promotion_only_user_rate", "npu"], ascending=[False, False]).to_csv(
        OUTPUT_DIR / "campaign_promo_dependency.csv", index=False
    )

    write_notes(
        tables=tables,
        roles=roles,
        txn=txn,
        success_message=success_message,
        first_txn=first_txn,
        user_behavior=user_behavior,
        campaign_metrics=campaign_metrics,
        numeric_summary=numeric_summary,
    )

    print("\n=== Output files written ===")
    for path in sorted(OUTPUT_DIR.rglob("*")):
        if path.is_file():
            print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
