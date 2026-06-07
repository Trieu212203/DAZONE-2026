from pathlib import Path

import nbformat as nbf


ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK_PATH = ROOT / "Scripts" / "R3" / "EDA_HomeCredit_Cash_vs_Card.ipynb"


def md(text):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text):
    return nbf.v4.new_code_cell(text.strip())


cells = [
    md(
        """
# Home Credit - Production EDA for Cash Loan vs Credit Card

Notebook này triển khai đầy đủ checklist trong hai tài liệu EDA đơn biến và đa biến:

1. Baseline treatment, target và approval.
2. Data quality, rule checks, bucket rules và EDA đơn biến.
3. Treatment view cho từng segment với minimum sample size và khoảng tin cậy.
4. EDA đa biến theo Demographic, quan hệ với Home Credit, hành vi vay, risk và communication.
5. Bảng insight, giả thuyết campaign và danh sách ưu tiên có guardrail.

Các chênh lệch trong EDA là **uplift proxy mô tả**, không phải kết luận nhân quả cuối cùng.
Quyết định production vẫn cần được xác nhận bằng uplift model và Qini trên validation/out-of-time set.
"""
    ),
    md("## 1. Setup và đọc dữ liệu"),
    code(
        r"""
from pathlib import Path
import json
import re
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display, Markdown

warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 120)
pd.set_option("display.max_rows", 200)
pd.set_option("display.float_format", lambda x: f"{x:,.4f}")
sns.set_theme(style="whitegrid", palette="Set2")

# Đường dẫn production cố định, notebook được chạy từ project root.
DATA_PATH = Path("Data/HomeCredit/dazone_sample.csv")
OUTPUT_DIR = Path("outputs/business_eda")
CHART_DIR = OUTPUT_DIR / "charts"
UNIVARIATE_DIR = OUTPUT_DIR / "univariate"
MULTIVARIATE_DIR = OUTPUT_DIR / "multivariate"

for directory in [OUTPUT_DIR, CHART_DIR, UNIVARIATE_DIR, MULTIVARIATE_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Xóa artifact do chính notebook sinh ở lần chạy trước để tránh báo cáo lẫn output cũ.
for pattern, directory in [
    ("*.png", CHART_DIR),
    ("*.csv", UNIVARIATE_DIR),
    ("*.csv", MULTIVARIATE_DIR),
]:
    for artifact in directory.glob(pattern):
        artifact.unlink()

if not DATA_PATH.is_file():
    raise FileNotFoundError(f"Không tìm thấy file dữ liệu cố định: {DATA_PATH.resolve()}")

df = pd.read_csv(DATA_PATH)
df = df.drop(columns=[c for c in df.columns if str(c).lower().startswith("unnamed")])

REQUIRED_COLUMNS = ["customer_id", "treatment", "cash_sign_30d", "card_sign_30d"]
missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
if missing_required:
    raise KeyError(f"Thiếu cột bắt buộc: {missing_required}")

df["treatment"] = df["treatment"].astype("string").str.lower().str.strip()
valid_treatments = {"cash", "card"}
unknown_treatments = sorted(set(df["treatment"].dropna()) - valid_treatments)
if unknown_treatments:
    raise ValueError(f"Treatment chưa được hỗ trợ: {unknown_treatments}")

for col in ["cash_sign_30d", "card_sign_30d"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
    invalid = df.loc[df[col].notna() & ~df[col].isin([0, 1]), col]
    if not invalid.empty:
        raise ValueError(f"{col} có giá trị ngoài 0/1: {sorted(invalid.unique())[:10]}")

df["treatment_cash"] = df["treatment"].eq("cash").astype(int)
df["treatment_card"] = df["treatment"].eq("card").astype(int)
df["any_sign_30d"] = (
    df["cash_sign_30d"].eq(1) | df["card_sign_30d"].eq(1)
).astype(int)
df["aligned_conversion_30d"] = np.where(
    df["treatment"].eq("cash"), df["cash_sign_30d"], df["card_sign_30d"]
)

print("Data:", DATA_PATH.resolve())
print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]:,} columns")
display(df.head())
"""
    ),
    md("## 2. Cấu hình feature, bucket và helper"),
    code(
        r"""
ID_COLS = ["customer_id"]
TARGET_COLS = ["cash_sign_30d", "card_sign_30d", "any_sign_30d", "aligned_conversion_30d"]
TREATMENT_COLS = ["treatment", "treatment_cash", "treatment_card"]

FEATURE_GROUPS = {
    "Demographic": [
        "cli_age", "cli_emp_period", "cli_job", "cli_marital_status",
        "cli_contact_region_level", "cli_contact_region_population_grp", "cli_education",
    ],
    "Relationship_HC": [
        "cnt_month_from_first_transaction", "cnt_month_from_last_transaction",
        "cnt_month_from_last_appl", "cnt_total_payment", "min_sign_vol",
        "avg_sign_vol", "last_offer_limit", "ratio_vol_hcvn_cash_appl_12m",
    ],
    "Borrowing_Behavior": [
        "cnt_bank_inst_appl_12m", "cnt_fi_inst_appl_12m", "cnt_report_bank_6m",
        "cnt_report_institution_12m", "cnt_month_over3_credit_card_6m",
        "cnt_lender_has2pay_last_24m", "max_cntr_len_fi_12m",
        "cnt_earlyterminated_cash", "cnt_earlyterminted_pos",
        "cnt_terminated_loan_12m", "amt_terminated_loan_12m",
        "cnt_noinsurance_loan_24m", "last_process_channel", "f_approve_last_process",
    ],
    "Financial_Risk": [
        "risk_grp", "worst_credit_status", "f_ever_default",
        "cnt_month_status1", "ratio_monthly_amt_l6m_vs_n6m",
    ],
    "Communication": [
        "cnt_connected_tls", "cnt_fail_tls_3m", "ratio_conn_tls_weekend_12m",
        "ratio_conn_tls_endmonth_12m", "cnt_inbound_tls_12m", "f_appointment_3m",
    ],
}

FEATURES = list(dict.fromkeys(
    feature for features in FEATURE_GROUPS.values() for feature in features
))
missing_features = [c for c in FEATURES if c not in df.columns]
if missing_features:
    raise KeyError(f"Dataset thiếu feature trong checklist: {missing_features}")

BUCKET_SPECS = {
    "cli_age": ([-np.inf, 25, 35, 45, 55, np.inf], ["<25", "25-34", "35-44", "45-54", "55+"]),
    "cli_emp_period": ([-np.inf, 6, 12, 36, 60, np.inf], ["<6m", "6-12m", "1-3y", "3-5y", "5y+"]),
    "cnt_month_from_first_transaction": ([-np.inf, 6, 12, 24, np.inf], ["0-5m", "6-11m", "12-23m", "24m+"]),
    "cnt_month_from_last_transaction": ([-np.inf, 3, 6, 12, np.inf], ["0-2m", "3-5m", "6-11m", "12m+"]),
    "cnt_month_from_last_appl": ([-np.inf, 3, 6, 12, np.inf], ["0-2m", "3-5m", "6-11m", "12m+"]),
    "ratio_monthly_amt_l6m_vs_n6m": ([-np.inf, 0.8, 1.0, 1.2, np.inf], ["<0.8", "0.8-1.0", "1.0-1.2", ">1.2"]),
    "worst_credit_status": ([-np.inf, 1.5, np.inf], ["Clean (=1)", "Issue (>=2)"]),
    "cnt_report_bank_6m": ([-np.inf, 1, 3, np.inf], ["0", "1-2", "3+"]),
    "cnt_report_institution_12m": ([-np.inf, 1, 3, np.inf], ["0", "1-2", "3+"]),
    "cnt_month_over3_credit_card_6m": ([-np.inf, 1, 3, np.inf], ["0", "1-2", "3+"]),
    "cnt_inbound_tls_12m": ([-np.inf, 1, 2, 4, np.inf], ["0", "1", "2-3", "4+"]),
}

MIN_TOTAL_N = 100
MIN_TREATMENT_N = 30


def safe_name(value):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("_").lower()


def save_figure(filename):
    path = CHART_DIR / filename
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()
    return path


def wilson_interval(successes, n, z=1.96):
    if not n:
        return np.nan, np.nan
    p = successes / n
    denominator = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denominator
    margin = z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denominator
    return center - margin, center + margin


def uplift_ci(rate_a, n_a, rate_b, n_b, z=1.96):
    if not n_a or not n_b or pd.isna(rate_a) or pd.isna(rate_b):
        return np.nan, np.nan
    diff = rate_a - rate_b
    se = np.sqrt(rate_a * (1 - rate_a) / n_a + rate_b * (1 - rate_b) / n_b)
    return diff - z * se, diff + z * se


def add_bucket(data, col):
    bucket_col = f"{col}__bucket"
    series = pd.to_numeric(data[col], errors="coerce")
    if col in BUCKET_SPECS:
        bins, labels = BUCKET_SPECS[col]
        bucket = pd.cut(series, bins=bins, labels=labels, right=False)
    elif series.nunique(dropna=True) <= 10:
        bucket = series.astype("object")
    else:
        bucket = pd.qcut(series, q=5, duplicates="drop")
    data[bucket_col] = bucket.astype("object")
    data[bucket_col] = data[bucket_col].where(pd.notna(data[bucket_col]), "Missing")
    return bucket_col


def segment_treatment_table(data, segment_col):
    rows = []
    for segment, group in data.groupby(segment_col, dropna=False, observed=True):
        cash_group = group[group["treatment"].eq("cash")]
        card_group = group[group["treatment"].eq("card")]
        n_cash, n_card = len(cash_group), len(card_group)

        cash_cash = cash_group["cash_sign_30d"].mean()
        cash_card = card_group["cash_sign_30d"].mean()
        card_card = card_group["card_sign_30d"].mean()
        card_cash = cash_group["card_sign_30d"].mean()
        cash_uplift = cash_cash - cash_card
        card_uplift = card_card - card_cash
        cash_low, cash_high = uplift_ci(cash_cash, n_cash, cash_card, n_card)
        card_low, card_high = uplift_ci(card_card, n_card, card_cash, n_cash)

        reliable = (
            len(group) >= MIN_TOTAL_N
            and n_cash >= MIN_TREATMENT_N
            and n_card >= MIN_TREATMENT_N
        )
        significant_cash = reliable and pd.notna(cash_low) and cash_low > 0
        significant_card = reliable and pd.notna(card_low) and card_low > 0

        if significant_cash and cash_uplift > card_uplift:
            recommendation = "Cash candidate"
        elif significant_card and card_uplift > cash_uplift:
            recommendation = "Card candidate"
        elif cash_uplift > 0 or card_uplift > 0:
            recommendation = "Review - CI crosses zero"
        else:
            recommendation = "Do not prioritize"

        rows.append({
            segment_col: segment,
            "n_total": len(group),
            "n_cash_treatment": n_cash,
            "n_card_treatment": n_card,
            "cash_sign_rate_all": group["cash_sign_30d"].mean(),
            "card_sign_rate_all": group["card_sign_30d"].mean(),
            "cash_sign_if_cash_treatment": cash_cash,
            "cash_sign_if_card_treatment": cash_card,
            "cash_uplift_proxy": cash_uplift,
            "cash_uplift_ci_low": cash_low,
            "cash_uplift_ci_high": cash_high,
            "card_sign_if_card_treatment": card_card,
            "card_sign_if_cash_treatment": card_cash,
            "card_uplift_proxy": card_uplift,
            "card_uplift_ci_low": card_low,
            "card_uplift_ci_high": card_high,
            "is_reliable_sample": reliable,
            "recommendation": recommendation,
        })
    return pd.DataFrame(rows).sort_values("n_total", ascending=False)


def plot_segment(table, segment_col, title, filename, top_n=15):
    if table.empty:
        return
    plot_df = table.head(top_n).copy()
    plot_df[segment_col] = plot_df[segment_col].astype(str)
    long_df = plot_df.melt(
        id_vars=[segment_col, "n_total"],
        value_vars=["cash_uplift_proxy", "card_uplift_proxy"],
        var_name="metric",
        value_name="uplift_proxy",
    )
    plt.figure(figsize=(max(10, len(plot_df) * 0.75), 5))
    sns.barplot(data=long_df, x=segment_col, y="uplift_proxy", hue="metric")
    plt.axhline(0, color="black", linewidth=1)
    plt.title(title)
    plt.xlabel(segment_col)
    plt.ylabel("Uplift proxy")
    plt.xticks(rotation=40, ha="right")
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.1%}"))
    plt.tight_layout()
    save_figure(filename)


def cross_table(data, row_col, col_col):
    combined = data[row_col].astype(str) + " | " + data[col_col].astype(str)
    temp = data.assign(_segment=combined)
    result = segment_treatment_table(temp, "_segment")
    return result.rename(columns={"_segment": "segment"})


def cross_heatmap(data, row_col, col_col, metric, title, filename):
    temp = data.copy()
    table = cross_table(temp, row_col, col_col)
    reliable = table[table["is_reliable_sample"]].copy()
    if reliable.empty:
        return table
    split = reliable["segment"].str.split(" \| ", n=1, expand=True)
    reliable["_row"] = split[0]
    reliable["_col"] = split[1]
    pivot = reliable.pivot(index="_row", columns="_col", values=metric)
    if not pivot.empty and pivot.size <= 200:
        plt.figure(figsize=(max(7, pivot.shape[1] * 1.1), max(4, pivot.shape[0] * 0.65)))
        sns.heatmap(pivot, annot=True, fmt=".2%", cmap="RdBu_r", center=0)
        plt.title(title)
        plt.xlabel(col_col)
        plt.ylabel(row_col)
        plt.tight_layout()
        save_figure(filename)
    return table


def export_pair(data, pair_id, row_col, col_col, title):
    table = cross_table(data, row_col, col_col)
    table.insert(0, "analysis_id", pair_id)
    table.insert(1, "business_question", title)
    table.to_csv(MULTIVARIATE_DIR / f"{pair_id}_{safe_name(row_col)}_x_{safe_name(col_col)}.csv", index=False)
    cross_heatmap(
        data, row_col, col_col, "cash_uplift_proxy",
        f"{pair_id} - Cash uplift proxy: {title}",
        f"{pair_id}_cash_uplift.png",
    )
    cross_heatmap(
        data, row_col, col_col, "card_uplift_proxy",
        f"{pair_id} - Card uplift proxy: {title}",
        f"{pair_id}_card_uplift.png",
    )
    return table
"""
    ),
    md("## 3. Baseline: treatment, target và approval"),
    code(
        r"""
treatment_summary = (
    df.groupby("treatment")
    .agg(
        customers=("customer_id", "size"),
        cash_sign_rate=("cash_sign_30d", "mean"),
        card_sign_rate=("card_sign_30d", "mean"),
        any_sign_rate=("any_sign_30d", "mean"),
        aligned_conversion_rate=("aligned_conversion_30d", "mean"),
        approval_rate=("f_approve_last_process", "mean"),
    )
    .reset_index()
)
treatment_summary["share"] = treatment_summary["customers"] / len(df)
treatment_summary.to_csv(OUTPUT_DIR / "baseline_treatment_target_approval.csv", index=False)

target_baseline = pd.DataFrame({
    "metric": ["cash_sign_30d", "card_sign_30d", "any_sign_30d", "f_approve_last_process"],
    "rate": [
        df["cash_sign_30d"].mean(), df["card_sign_30d"].mean(),
        df["any_sign_30d"].mean(), df["f_approve_last_process"].mean(),
    ],
})
target_baseline.to_csv(OUTPUT_DIR / "baseline_target_rates.csv", index=False)

display(treatment_summary)
display(target_baseline)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
sns.barplot(data=treatment_summary, x="treatment", y="customers", ax=axes[0])
axes[0].set_title("Treatment allocation")
rate_long = treatment_summary.melt(
    id_vars="treatment",
    value_vars=["cash_sign_rate", "card_sign_rate", "approval_rate"],
    var_name="metric", value_name="rate",
)
sns.barplot(data=rate_long, x="treatment", y="rate", hue="metric", ax=axes[1])
axes[1].set_title("Target and approval by treatment")
axes[1].yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.1%}"))
plt.tight_layout()
save_figure("00_baseline_treatment_target_approval.png")
"""
    ),
    md("## 4. Data quality, rule checks và bucket rules"),
    code(
        r"""
duplicate_customer_ids = int(df["customer_id"].duplicated().sum())

dq_rows = []
for feature in FEATURES:
    s = df[feature]
    numeric = pd.to_numeric(s, errors="coerce") if pd.api.types.is_numeric_dtype(s) else None
    dq_rows.append({
        "feature": feature,
        "group": next(group for group, cols in FEATURE_GROUPS.items() if feature in cols),
        "dtype": str(s.dtype),
        "n_missing": int(s.isna().sum()),
        "missing_rate": s.isna().mean(),
        "n_unique": s.nunique(dropna=True),
        "min": numeric.min() if numeric is not None else np.nan,
        "max": numeric.max() if numeric is not None else np.nan,
        "mean": numeric.mean() if numeric is not None else np.nan,
        "median": numeric.median() if numeric is not None else np.nan,
    })
data_quality_summary = pd.DataFrame(dq_rows)
data_quality_summary.to_csv(OUTPUT_DIR / "feature_data_quality_summary.csv", index=False)

emp_years = pd.to_numeric(df["cli_emp_period"], errors="coerce") / 12
logical_checks = pd.DataFrame([
    {
        "check": "duplicate_customer_id",
        "violations": duplicate_customer_ids,
        "rule": "customer_id must be unique",
    },
    {
        "check": "invalid_age",
        "violations": int((~df["cli_age"].between(18, 100)).sum()),
        "rule": "18 <= cli_age <= 100",
    },
    {
        "check": "employment_before_age_15",
        "violations": int((emp_years > (df["cli_age"] - 15)).fillna(False).sum()),
        "rule": "cli_emp_period / 12 <= cli_age - 15",
    },
    {
        "check": "negative_numeric_values",
        "violations": int(sum(
            (pd.to_numeric(df[c], errors="coerce") < 0).sum()
            for c in FEATURES if pd.api.types.is_numeric_dtype(df[c])
        )),
        "rule": "count, amount, month and ratio features should be non-negative",
    },
])
logical_checks.to_csv(OUTPUT_DIR / "data_quality_rule_checks.csv", index=False)

bucket_rule_rows = []
for feature in FEATURES:
    if pd.api.types.is_numeric_dtype(df[feature]):
        bucket_col = add_bucket(df, feature)
        if feature in BUCKET_SPECS:
            bins, labels = BUCKET_SPECS[feature]
            rule = f"fixed bins={bins}; labels={labels}"
        elif df[feature].nunique(dropna=True) <= 10:
            rule = "native discrete values"
        else:
            rule = "quintile buckets with duplicate edges removed"
        bucket_rule_rows.append({"feature": feature, "bucket_column": bucket_col, "rule": rule})

bucket_rules = pd.DataFrame(bucket_rule_rows)
bucket_rules.to_csv(OUTPUT_DIR / "feature_bucket_rules.csv", index=False)
with open(OUTPUT_DIR / "feature_bucket_rules.md", "w", encoding="utf-8") as handle:
    handle.write("# Feature bucket rules\n\n")
    handle.write("| feature | bucket_column | rule |\n")
    handle.write("|---|---|---|\n")
    for row in bucket_rules.itertuples(index=False):
        rule = str(row.rule).replace("|", r"\|")
        handle.write(f"| {row.feature} | {row.bucket_column} | {rule} |\n")

display(data_quality_summary)
display(logical_checks)
"""
    ),
    md("## 5. EDA đơn biến đầy đủ"),
    code(
        r"""
univariate_outputs = []
for group_name, features in FEATURE_GROUPS.items():
    for feature in features:
        segment_col = f"{feature}__bucket" if f"{feature}__bucket" in df.columns else feature
        table = segment_treatment_table(df, segment_col)
        table.insert(0, "feature", feature)
        table.insert(1, "feature_group", group_name)
        table.rename(columns={segment_col: "segment"}, inplace=True)
        table.to_csv(UNIVARIATE_DIR / f"{safe_name(feature)}.csv", index=False)
        univariate_outputs.append(table)
        plot_segment(
            table.rename(columns={"segment": segment_col}),
            segment_col,
            f"{feature}: uplift proxy by segment",
            f"univariate_{safe_name(feature)}.png",
        )

eda_univariate_summary = pd.concat(univariate_outputs, ignore_index=True)
eda_univariate_summary.to_csv(OUTPUT_DIR / "eda_univariate_summary.csv", index=False)

reliable_univariate = eda_univariate_summary[
    eda_univariate_summary["is_reliable_sample"]
].copy()
print(f"Exported {len(univariate_outputs)} univariate feature tables.")
display(reliable_univariate.head(30))
"""
    ),
    md(
        """
## 6. Derived features cho EDA đa biến

Derived features chỉ phục vụ mô tả và feature engineering candidate. Mọi biến communication
phải được xác nhận timestamp trước khi đưa vào model để tránh leakage.
"""
    ),
    code(
        r"""
def safe_divide(numerator, denominator):
    numerator = pd.to_numeric(numerator, errors="coerce")
    denominator = pd.to_numeric(denominator, errors="coerce")
    return numerator.div(denominator.replace(0, np.nan))


df["employment_years"] = pd.to_numeric(df["cli_emp_period"], errors="coerce") / 12
df["employment_logic_status"] = np.where(
    df["employment_years"] > (df["cli_age"] - 15),
    "Review: employment before age 15",
    "Logical",
)
df["payments_per_tenure_month"] = safe_divide(
    df["cnt_total_payment"], df["cnt_month_from_first_transaction"].clip(lower=1)
)
df["loan_growth_ratio"] = safe_divide(df["avg_sign_vol"], df["min_sign_vol"])
df["offer_headroom_ratio"] = safe_divide(df["last_offer_limit"], df["avg_sign_vol"])
df["last_appl_transaction_gap"] = (
    pd.to_numeric(df["cnt_month_from_last_appl"], errors="coerce")
    - pd.to_numeric(df["cnt_month_from_last_transaction"], errors="coerce")
)
df["early_terminated_hc_total"] = (
    df["cnt_earlyterminated_cash"].fillna(0) + df["cnt_earlyterminted_pos"].fillna(0)
)
df["avg_terminated_amount"] = safe_divide(
    df["amt_terminated_loan_12m"], df["cnt_terminated_loan_12m"]
)
df["old_debt_gap"] = (
    df["cnt_lender_has2pay_last_24m"].fillna(0)
    - df["cnt_report_institution_12m"].fillna(0)
)
df["connection_rate_proxy"] = safe_divide(
    df["cnt_connected_tls"],
    df["cnt_connected_tls"].fillna(0) + df["cnt_fail_tls_3m"].fillna(0),
)
df["inbound_outbound_ratio"] = safe_divide(
    df["cnt_inbound_tls_12m"], df["cnt_connected_tls"].clip(lower=1)
)

df["credit_source_profile"] = np.select(
    [
        df["cnt_bank_inst_appl_12m"].fillna(0).gt(0) & df["cnt_fi_inst_appl_12m"].fillna(0).gt(0),
        df["cnt_bank_inst_appl_12m"].fillna(0).gt(0),
        df["cnt_fi_inst_appl_12m"].fillna(0).gt(0),
    ],
    ["Bank + FI", "Bank only", "FI only"],
    default="No application",
)
df["weekend_endmonth_lifestyle"] = np.select(
    [
        df["ratio_conn_tls_weekend_12m"].fillna(0).gt(0) & df["ratio_conn_tls_endmonth_12m"].fillna(0).gt(0),
        df["ratio_conn_tls_weekend_12m"].fillna(0).gt(0),
        df["ratio_conn_tls_endmonth_12m"].fillna(0).gt(0),
    ],
    ["Weekend high + Endmonth high", "Weekend only", "Endmonth only"],
    default="Both low",
)
df["inbound_appointment_profile"] = np.select(
    [
        df["cnt_inbound_tls_12m"].fillna(0).gt(0) & df["f_appointment_3m"].fillna(0).eq(1),
        df["cnt_inbound_tls_12m"].fillna(0).gt(0),
        df["f_appointment_3m"].fillna(0).eq(1),
    ],
    ["Inbound + Appointment", "Inbound only", "Appointment only"],
    default="Neither",
)

DERIVED_NUMERIC = [
    "employment_years", "payments_per_tenure_month", "loan_growth_ratio",
    "offer_headroom_ratio", "last_appl_transaction_gap", "early_terminated_hc_total",
    "avg_terminated_amount", "old_debt_gap", "connection_rate_proxy",
    "inbound_outbound_ratio",
]
for col in DERIVED_NUMERIC:
    add_bucket(df, col)

derived_summary = df[DERIVED_NUMERIC].describe().T
derived_summary.to_csv(OUTPUT_DIR / "derived_feature_summary.csv")
display(derived_summary)
"""
    ),
    md("## 7. EDA đa biến - Demographic"),
    code(
        r"""
multivariate_results = {}

DEMOGRAPHIC_PAIRS = [
    ("Q1_1", "cli_age__bucket", "employment_logic_status", "Tuổi x thâm niên công việc và logic outlier"),
    ("Q1_2", "cli_job", "cli_education", "Nghề nghiệp x học vấn"),
    ("Q1_3", "cli_contact_region_level", "cli_contact_region_population_grp", "Vùng miền x loại đô thị"),
    ("Q1_4", "cli_marital_status", "cli_contact_region_level", "Hôn nhân x vùng miền"),
    ("Q1_6", "cli_age__bucket", "cli_education", "Thế hệ tuổi x học vấn"),
]
for pair_id, row_col, col_col, title in DEMOGRAPHIC_PAIRS:
    multivariate_results[pair_id] = export_pair(df, pair_id, row_col, col_col, title)

age_marriage_region = (
    df.groupby(["cli_marital_status", "cli_contact_region_level"], dropna=False)
    .agg(n=("customer_id", "size"), mean_age=("cli_age", "mean"), median_age=("cli_age", "median"))
    .reset_index()
)
age_marriage_region.to_csv(MULTIVARIATE_DIR / "Q1_4_mean_age_by_marital_region.csv", index=False)
display(age_marriage_region.head(20))
"""
    ),
    md("## 8. EDA đa biến - Gắn bó với Home Credit"),
    code(
        r"""
RELATIONSHIP_PAIRS = [
    ("Q2_1", "cnt_month_from_first_transaction__bucket", "payments_per_tenure_month__bucket", "Tenure x payment frequency"),
    ("Q2_3", "min_sign_vol__bucket", "avg_sign_vol__bucket", "Khoản vay nhỏ nhất x trung bình"),
    ("Q2_4", "avg_sign_vol__bucket", "offer_headroom_ratio__bucket", "Khoản vay trung bình x offer headroom"),
    ("Q2_5", "ratio_vol_hcvn_cash_appl_12m__bucket", "cnt_total_payment__bucket", "Cash loyalty x payment depth"),
    ("Q2_6", "cnt_month_from_first_transaction__bucket", "avg_sign_vol__bucket", "Tenure x average loan volume"),
    ("Q2_7", "cnt_month_from_last_appl__bucket", "cnt_month_from_last_transaction__bucket", "Last application x last transaction recency"),
]
for pair_id, row_col, col_col, title in RELATIONSHIP_PAIRS:
    multivariate_results[pair_id] = export_pair(df, pair_id, row_col, col_col, title)
"""
    ),
    md("## 9. EDA đa biến - Hành vi vay"),
    code(
        r"""
BORROWING_PAIRS = [
    ("Q3_1", "cnt_bank_inst_appl_12m__bucket", "cnt_fi_inst_appl_12m__bucket", "Bank applications x FI applications"),
    ("Q3_2", "cnt_report_bank_6m__bucket", "cnt_report_institution_12m__bucket", "Bank reports x institution reports"),
    ("Q3_3", "cnt_month_over3_credit_card_6m__bucket", "cnt_bank_inst_appl_12m__bucket", "Multi-card x bank applications"),
    ("Q3_4", "cnt_earlyterminated_cash__bucket", "cnt_earlyterminted_pos__bucket", "Early termination Cash x POS"),
    ("Q3_5", "early_terminated_hc_total__bucket", "cnt_terminated_loan_12m__bucket", "Early termination HC x external"),
    ("Q3_6", "avg_terminated_amount__bucket", "avg_sign_vol__bucket", "Average terminated amount x average signed volume"),
    ("Q3_7", "cnt_lender_has2pay_last_24m__bucket", "max_cntr_len_fi_12m__bucket", "Number of lenders x maximum FI contract length"),
    ("Q3_8", "cnt_lender_has2pay_last_24m__bucket", "cnt_report_institution_12m__bucket", "Lenders to pay x active institutions"),
    ("Q3_9", "last_process_channel", "f_approve_last_process__bucket", "Last process channel x approval"),
    ("Q3_10", "cnt_noinsurance_loan_24m__bucket", "cnt_earlyterminated_cash__bucket", "No-insurance loans x early-terminated Cash"),
]
for pair_id, row_col, col_col, title in BORROWING_PAIRS:
    multivariate_results[pair_id] = export_pair(df, pair_id, row_col, col_col, title)

credit_source_table = segment_treatment_table(df, "credit_source_profile")
credit_source_table.to_csv(MULTIVARIATE_DIR / "Q3_1_credit_source_quadrants.csv", index=False)

channel_approval = (
    df.groupby("last_process_channel", dropna=False)
    .agg(
        customers=("customer_id", "size"),
        approval_rate=("f_approve_last_process", "mean"),
        cash_sign_rate=("cash_sign_30d", "mean"),
        card_sign_rate=("card_sign_30d", "mean"),
    )
    .reset_index()
)
channel_approval.to_csv(MULTIVARIATE_DIR / "Q3_9_channel_approval_conversion.csv", index=False)
display(channel_approval)
"""
    ),
    md("## 10. EDA đa biến - Chất lượng và áp lực tài chính"),
    code(
        r"""
RISK_PAIRS = [
    ("Q4_2", "risk_grp", "f_ever_default__bucket", "Internal risk group x historical default"),
    ("Q4_3", "ratio_monthly_amt_l6m_vs_n6m__bucket", "worst_credit_status__bucket", "Debt pressure x worst credit status"),
    ("Q4_4", "risk_grp", "cnt_month_status1__bucket", "Internal risk x clean months externally"),
    ("Q4_5", "f_ever_default__bucket", "ratio_monthly_amt_l6m_vs_n6m__bucket", "Historical default x debt pressure trend"),
    ("Q4_6", "worst_credit_status__bucket", "cnt_month_status1__bucket", "Current status x clean months"),
]
for pair_id, row_col, col_col, title in RISK_PAIRS:
    multivariate_results[pair_id] = export_pair(df, pair_id, row_col, col_col, title)

df["financial_early_warning"] = np.select(
    [
        df["ratio_monthly_amt_l6m_vs_n6m"].gt(1.2)
        & df["worst_credit_status"].fillna(1).le(1)
        & df["cnt_month_status1"].fillna(0).ge(12),
        df["ratio_monthly_amt_l6m_vs_n6m"].gt(1.2)
        | df["worst_credit_status"].fillna(1).ge(2)
        | df["f_ever_default"].fillna(0).eq(1),
    ],
    ["Currently clean but pressure rising", "High-risk signal"],
    default="No obvious warning",
)
early_warning_table = segment_treatment_table(df, "financial_early_warning")
early_warning_table.to_csv(MULTIVARIATE_DIR / "Q4_6_financial_early_warning.csv", index=False)
display(early_warning_table)
"""
    ),
    md("## 11. EDA đa biến - Communication và intent"),
    code(
        r"""
COMMUNICATION_PAIRS = [
    ("Q5_1", "cnt_connected_tls__bucket", "cnt_fail_tls_3m__bucket", "Connected outbound x failed outbound"),
    ("Q5_2", "ratio_conn_tls_weekend_12m__bucket", "ratio_conn_tls_endmonth_12m__bucket", "Weekend x end-month connection"),
    ("Q5_3", "cnt_inbound_tls_12m__bucket", "f_appointment_3m__bucket", "Inbound calls x appointment"),
    ("Q5_4", "cnt_inbound_tls_12m__bucket", "cnt_connected_tls__bucket", "Inbound x successful outbound"),
    ("Q5_5", "cnt_fail_tls_3m__bucket", "f_appointment_3m__bucket", "Failed outbound x appointment"),
    ("Q5_6", "cnt_connected_tls__bucket", "inbound_outbound_ratio__bucket", "Outbound connection x inbound/outbound ratio"),
]
for pair_id, row_col, col_col, title in COMMUNICATION_PAIRS:
    multivariate_results[pair_id] = export_pair(df, pair_id, row_col, col_col, title)

lifestyle_table = segment_treatment_table(df, "weekend_endmonth_lifestyle")
lifestyle_table.to_csv(MULTIVARIATE_DIR / "Q5_2_lifestyle_quadrants.csv", index=False)
intent_table = segment_treatment_table(df, "inbound_appointment_profile")
intent_table.to_csv(MULTIVARIATE_DIR / "Q5_3_inbound_appointment_profile.csv", index=False)
display(lifestyle_table)
display(intent_table)
"""
    ),
    md("## 12. Tổng hợp insight và bảng ưu tiên campaign"),
    code(
        r"""
candidate = reliable_univariate.copy()
candidate["best_positive_uplift"] = candidate[
    ["cash_uplift_proxy", "card_uplift_proxy"]
].max(axis=1)
candidate["preferred_product"] = np.select(
    [
        candidate["recommendation"].eq("Cash candidate"),
        candidate["recommendation"].eq("Card candidate"),
    ],
    ["Cash", "Card"],
    default="Review",
)
candidate["requires_risk_review"] = candidate["feature_group"].isin(
    ["Financial_Risk", "Borrowing_Behavior"]
)
candidate["requires_timestamp_check"] = candidate["feature_group"].eq("Communication")
candidate["missing_segment"] = candidate["segment"].astype(str).str.strip().str.lower().isin(
    ["missing", "xna", "nan", "none", "unknown"]
)
candidate["actionable"] = (
    candidate["recommendation"].isin(["Cash candidate", "Card candidate"])
    & ~candidate["missing_segment"]
)
candidate["priority_score"] = (
    candidate["best_positive_uplift"].clip(lower=0)
    * np.log1p(candidate["n_total"])
)

business_segments_priority = (
    candidate[candidate["actionable"]]
    .sort_values(["priority_score", "n_total"], ascending=False)
    .reset_index(drop=True)
)
business_segments_priority["priority_rank"] = np.arange(1, len(business_segments_priority) + 1)
business_segments_priority["status"] = np.where(
    business_segments_priority["requires_timestamp_check"],
    "Validate timestamp before modeling",
    np.where(
        business_segments_priority["requires_risk_review"],
        "Validate with risk policy",
        "Modeling candidate",
    ),
)
business_segments_priority.to_csv(
    OUTPUT_DIR / "business_segments_priority.csv", index=False
)

business_insight_candidate_table = candidate[
    [
        "feature_group", "feature", "segment", "n_total",
        "cash_uplift_proxy", "cash_uplift_ci_low", "cash_uplift_ci_high",
        "card_uplift_proxy", "card_uplift_ci_low", "card_uplift_ci_high",
        "recommendation", "requires_risk_review", "requires_timestamp_check",
    ]
].sort_values(["feature_group", "feature", "n_total"], ascending=[True, True, False])
business_insight_candidate_table.to_csv(
    OUTPUT_DIR / "business_insight_candidate_table.csv", index=False
)

segment_recommendation_hypothesis_table = business_segments_priority.head(30).copy()
segment_recommendation_hypothesis_table["observation"] = (
    segment_recommendation_hypothesis_table["feature"].astype(str)
    + " = " + segment_recommendation_hypothesis_table["segment"].astype(str)
    + "; n=" + segment_recommendation_hypothesis_table["n_total"].map("{:,.0f}".format)
)
segment_recommendation_hypothesis_table["hypothesis"] = (
    "Kiểm tra lại ưu tiên " + segment_recommendation_hypothesis_table["preferred_product"]
    + " bằng uplift model và Qini."
)
segment_recommendation_hypothesis_table.to_csv(
    OUTPUT_DIR / "segment_recommendation_hypothesis_table.csv", index=False
)

multivariate_manifest = pd.DataFrame([
    {
        "analysis_id": pair_id,
        "rows": len(table),
        "reliable_segments": int(table["is_reliable_sample"].sum()),
        "output_directory": str(MULTIVARIATE_DIR),
    }
    for pair_id, table in multivariate_results.items()
])
multivariate_manifest.to_csv(OUTPUT_DIR / "multivariate_analysis_manifest.csv", index=False)

display(business_segments_priority.head(30))
display(multivariate_manifest)
"""
    ),
    md("## 13. Validation và bàn giao"),
    code(
        r"""
EXPECTED_OUTPUTS = [
    "baseline_treatment_target_approval.csv",
    "baseline_target_rates.csv",
    "feature_data_quality_summary.csv",
    "data_quality_rule_checks.csv",
    "feature_bucket_rules.csv",
    "feature_bucket_rules.md",
    "eda_univariate_summary.csv",
    "derived_feature_summary.csv",
    "business_segments_priority.csv",
    "business_insight_candidate_table.csv",
    "segment_recommendation_hypothesis_table.csv",
    "multivariate_analysis_manifest.csv",
]

validation_rows = []
for filename in EXPECTED_OUTPUTS:
    path = OUTPUT_DIR / filename
    validation_rows.append({
        "artifact": filename,
        "exists": path.exists(),
        "size_bytes": path.stat().st_size if path.exists() else 0,
    })

validation = pd.DataFrame(validation_rows)
validation["passed"] = validation["exists"] & validation["size_bytes"].gt(0)
validation.to_csv(OUTPUT_DIR / "production_validation.csv", index=False)

if not validation["passed"].all():
    failed = validation.loc[~validation["passed"], "artifact"].tolist()
    raise RuntimeError(f"Thiếu output production: {failed}")

if (business_segments_priority["best_positive_uplift"] <= 0).any():
    raise AssertionError("Priority table không được chứa uplift proxy không dương.")

print(f"Completed: {len(FEATURES)} univariate features")
print(f"Completed: {len(multivariate_results)} multivariate analyses")
print(f"Saved charts: {len(list(CHART_DIR.glob('*.png')))}")
print(f"Saved univariate tables: {len(list(UNIVARIATE_DIR.glob('*.csv')))}")
print(f"Saved multivariate tables: {len(list(MULTIVARIATE_DIR.glob('*.csv')))}")
display(validation)
"""
    ),
    md(
        """
## Kết luận sử dụng

- Bảng `business_segments_priority.csv` là danh sách **giả thuyết ưu tiên**, không phải targeting rule cuối cùng.
- Segment risk phải qua policy phê duyệt.
- Feature communication phải xác nhận được ghi nhận trước treatment.
- Uplift model cần đánh giá bằng Qini/AUUC trên validation hoặc out-of-time set.
"""
    ),
]

notebook = nbf.v4.new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3"},
    },
)
nbf.write(notebook, NOTEBOOK_PATH)
print(f"Wrote {NOTEBOOK_PATH}")
