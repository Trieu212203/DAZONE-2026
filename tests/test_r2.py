import pandas as pd
import pytest

from r2 import data, framework


def tx(rows):
    d = pd.DataFrame(rows, columns=["userID", "time", "campaignID", "discountAmount", "transStatus"])
    d["time"] = pd.to_datetime(d["time"], format="mixed")
    d["transID"] = range(len(d))
    d["amount"], d["userChargeAmount"] = 100, 100 - d["discountAmount"]
    d["report_cat"] = d["report_sub_cat"] = "A"
    return d.assign(sof="s", platform="p", promotion_type="voucher")


@pytest.fixture
def npu():
    return data.build_npu(tx([
        ("fail_first", "2022-06-01", 9, 10, -1), ("fail_first", "2022-06-02", 1, 10, 1),
        ("quick", "2022-06-01 10:00", 1, 10, 1), ("quick", "2022-06-01 10:30", 0, 0, 1),
        ("organic", "2022-06-01", 1, 10, 1), ("organic", "2022-06-11", 0, 0, 1),
        ("promo", "2022-06-01", 1, 10, 1), ("promo", "2022-06-11", 1, 10, 1),
        ("hidden", "2022-06-01", 1, 10, 1), ("hidden", "2022-06-11", 0, 5, 1),
        ("late", "2022-06-01", 1, 10, 1), ("late", "2022-07-20", 0, 0, 1),
        ("no_promo", "2022-06-01", 0, 0, 1),
        ("young", "2022-12-20", 1, 10, 1), ("young", "2022-12-31", 0, 0, 1),
    ]))


def test_first_successful_transaction_defines_npu(npu):
    assert npu.loc["fail_first", "campaignID"] == 1
    assert "no_promo" not in npu.index


def test_retention_windows(npu):
    assert npu["retained"].to_dict() == {"fail_first": False, "quick": False, "organic": True,
                                         "promo": True, "hidden": True, "late": False, "young": True}
    assert set(npu.index[npu["organic_retained"]]) == {"organic", "young"}
    assert not npu.loc[["promo", "hidden"], "organic_retained"].any()
    assert npu.loc["late", "organic_31_90"]
    assert not npu.loc["young", "mature"] and npu.loc["organic", "mature"]


def test_expected_excludes_own_campaign():
    d = pd.DataFrame({"campaignID": [1] * 60 + [2] * 60, "report_cat": "A", "month": "2022-06",
                      "organic_retained": [True] * 60 + [False] * 60})
    e = framework.expected_rate(d)
    assert (e[:60] == 0).all() and (e[60:] == 1).all()
