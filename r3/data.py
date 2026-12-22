"""Đọc dữ liệu, định nghĩa outcome và chuẩn bị feature."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TRAIN_PATH = ROOT / "Data" / "HomeCredit" / "dazone_sample.csv"
TEST_PATH = ROOT / "Data" / "HomeCredit" / "dazone_sample_test.csv"

NON_FEATURES = {"customer_id", "treatment", "cash_sign_30d", "card_sign_30d"}

# Mỗi bài toán uplift phải dùng CÙNG MỘT outcome ở cả hai nhóm treatment.
# (outcome, nhóm được coi là "treated")
TASKS = {
    "cash": ("cash_sign_30d", "cash"),  # Cash làm tăng ký vay bao nhiêu so với Card?
    "card": ("card_sign_30d", "card"),  # Card làm tăng mở thẻ bao nhiêu so với Cash?
    "any": ("any_sign_30d", "cash"),    # Cash làm tăng tổng số KH chuyển đổi bao nhiêu?
}


def load(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu {path}. Xem mục 'Lấy dữ liệu' trong README.")
    df = pd.read_csv(path)
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")])
    df["treatment"] = df["treatment"].str.strip().str.lower()
    if not df["treatment"].isin(["cash", "card"]).all():
        raise ValueError("treatment chỉ được nhận giá trị cash/card")
    if df["customer_id"].duplicated().any():
        raise ValueError("customer_id bị trùng")
    return df


def outcome_and_treatment(df, task):
    outcome, treated = TASKS[task]
    if outcome == "any_sign_30d":
        y = df[["cash_sign_30d", "card_sign_30d"]].max(axis=1)
    else:
        y = df[outcome]
    if y.isna().any():
        raise ValueError(f"{outcome} có giá trị thiếu, không thể train/đánh giá")
    return y.to_numpy(float), df["treatment"].eq(treated).to_numpy(int)


def _ratio(a, b):
    return a / b.where(b > 0)


def make_features(df, categories=None):
    """Feature theo từng dòng (không học gì từ outcome).

    Trả về (X, categories); truyền categories của train khi xử lý tập test.
    """
    X = df[[c for c in df.columns if c not in NON_FEATURES]].copy()
    X["cli_age"] = X["cli_age"].where(X["cli_age"].between(18, 100))
    X["offer_headroom"] = _ratio(X["last_offer_limit"], X["avg_sign_vol"])
    X["loan_growth"] = _ratio(X["avg_sign_vol"], X["min_sign_vol"])
    X["early_term_total"] = X["cnt_earlyterminated_cash"] + X["cnt_earlyterminted_pos"]
    X["ext_appl_total"] = X["cnt_bank_inst_appl_12m"] + X["cnt_fi_inst_appl_12m"]
    X["fail_ratio"] = _ratio(
        X["cnt_fail_tls_3m"], X["cnt_fail_tls_3m"] + X["cnt_connected_tls"]
    )
    X["n_missing"] = df[[c for c in df.columns if c not in NON_FEATURES]].isna().sum(axis=1)

    cat_cols = X.select_dtypes(exclude="number").columns
    if categories is None:
        categories = {c: sorted(X[c].dropna().unique()) for c in cat_cols}
    for c, values in categories.items():
        X[c] = pd.Categorical(X[c], categories=values)
    return X.replace([np.inf, -np.inf], np.nan), categories
