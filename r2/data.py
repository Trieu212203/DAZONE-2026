"""Đọc 3 bảng ZaloPay và dựng bảng một-dòng-một-NPU."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Data" / "ZaloPay"
CSV = " - Sheet1.csv"
WINDOW = 30  # ngày quan sát sau giao dịch đầu
GRACE = 1    # giao dịch trong 24h đầu chưa tính là quay lại


def load(folder=None):
    """Đọc ba bảng từ .xlsx (repo DAZONE-2026) hoặc .csv (thư mục Data của repo R2)."""
    folder = Path(folder) if folder else next((d for d in (DATA, ROOT.parent / "Data") if d.is_dir()), DATA)
    cache, src = folder / "transaction_info.pkl", folder / "transaction_info.xlsx"
    if src.is_file():
        read = lambda name: pd.read_excel(folder / f"{name}.xlsx")
    elif (folder / f"{src.name}{CSV}").is_file():
        read = lambda name: pd.read_csv(folder / f"{name}.xlsx{CSV}")
    else:
        raise FileNotFoundError(f"Thiếu {src}. Giải nén Slide/ZALO_PAY.zip vào {folder}.")
    if src.is_file() and cache.is_file() and cache.stat().st_mtime >= src.stat().st_mtime:
        tx = pd.read_pickle(cache)
    else:
        tx = read("transaction_info")
        if src.is_file():
            tx.to_pickle(cache)
    tx["time"] = pd.to_datetime(tx["reqDate"], format="mixed")
    merchants, users = read("merchant_info"), read("user_info")
    users["created_account_date"] = pd.to_datetime(users["created_account_date"])
    tx = tx.merge(merchants, on="appID", how="left", validate="many_to_one")
    return tx, users


def build_npu(tx, window=WINDOW, grace=GRACE):
    """Mỗi dòng là một user có giao dịch thành công ĐẦU TIÊN gắn với campaign.

    Mọi chỉ số chất lượng nằm trong cùng cửa sổ `window` ngày; NPU chưa đủ cửa sổ
    quan sát có mature=False và phải bị loại khỏi phép so sánh chất lượng.
    """
    ok = tx[tx["transStatus"] == 1].sort_values(["time", "transID"])
    first = ok.drop_duplicates("userID").set_index("userID")
    npu = first.loc[first["campaignID"] > 0, [
        "time", "campaignID", "report_cat", "report_sub_cat", "sof", "platform",
        "promotion_type", "amount", "discountAmount"]].rename(columns={
            "time": "first_time", "amount": "first_amount", "discountAmount": "first_discount"})
    npu["month"] = npu["first_time"].dt.strftime("%Y-%m")
    end = tx["time"].max()
    npu["mature"] = npu["first_time"] <= end - pd.Timedelta(days=window)
    npu["mature_90"] = npu["first_time"] <= end - pd.Timedelta(days=90)

    r = ok[ok["userID"].isin(npu.index)].copy()
    r["day"] = (r["time"] - r["userID"].map(npu["first_time"])).dt.total_seconds() / 86400
    # Tự nguyện = không campaign và không giảm giá (có giao dịch giảm giá dù campaignID = 0).
    r["organic"] = (r["campaignID"] == 0) & (r["discountAmount"] == 0)

    w = r[r["day"] <= window]
    back = w[w["day"] >= grace]
    org = back[back["organic"]]
    users = lambda d: npu.index.isin(d["userID"].unique())
    npu["retained"] = users(back)
    for name, d in {"back_day": back, "organic_day": org}.items():
        npu[name] = d.groupby("userID")["day"].min().reindex(npu.index)
    npu["organic_retained"] = users(org)
    npu["n_tx_back"] = back.groupby("userID").size().reindex(npu.index, fill_value=0)
    npu["organic_paid"] = org.groupby("userID")["userChargeAmount"].sum().reindex(npu.index, fill_value=0)
    npu["expanded"] = w.groupby("userID")["report_cat"].nunique().reindex(npu.index).ge(2)
    npu["discount_window"] = w.groupby("userID")["discountAmount"].sum().reindex(npu.index)
    late = r[(r["day"] > window) & (r["day"] <= 90) & r["organic"]]
    npu["organic_31_90"] = users(late)
    return npu
