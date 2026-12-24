import pandas as pd
import pytest

from r2 import analysis, dashboard, data, framework, pptx_export, text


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


def test_return_day_ignores_first_24h(npu):
    assert pd.isna(npu.loc["quick", "back_day"])
    assert npu.loc["organic", "organic_day"] == 10 and pd.isna(npu.loc["promo", "organic_day"])


def test_grace_and_window_can_change():
    d = tx([("a", "2022-06-01 10:00", 1, 10, 1), ("a", "2022-06-01 13:00", 0, 0, 1),
            ("b", "2022-06-01", 1, 10, 1), ("b", "2022-06-21", 0, 0, 1), ("c", "2022-12-31", 1, 10, 1)])
    assert data.build_npu(d, grace=1 / 24)["organic_retained"].to_dict() == {"a": True, "b": True, "c": False}
    assert not data.build_npu(d, window=14)["organic_retained"].any()


def test_dashboard_cells_add_up(npu):
    c = dashboard.cells(npu)
    m = npu[npu["mature"]]
    assert c["npu"].sum() == len(npu) and c["mature"].sum() == len(m)
    assert c["organic"].sum() == c["o30"].sum() == m["organic_retained"].sum()
    assert c["retained"].sum() == c["a30"].sum() == m["retained"].sum()


def test_text_format():
    assert text.n(1234567.89, 1) == "1.234.567,9" and text.p(.3526) == "35,3%" and text.sg(-.1616) == "−16,2"


def test_ab_size():
    assert 1150 < analysis.ab_size(.231) < 1250


def test_pptx_export(tmp_path):
    import json
    from pptx import Presentation
    word = lambda t, **k: dict(runs=[{"text": t, "bold": True, "color": "0033c9"}], size=40, align="start", line=1.2, lines=1, **k)
    page = {"id": "a", "bg": "ffffff", "notes": "ghi chú", "items": [
        dict(kind="text", box=[128, 112, 900, 60], title=True, **word("Tiêu đề")),
        dict(kind="rect", box=[128, 300, 400, 50], fill="00a854"),
        dict(kind="table", box=[128, 400, 800, 60], rows=[{"h": 60, "head": True, "cells": [
            word("Ô", w=800, fill=None, rule="0033c9", pad=20)]}])]}
    (tmp_path / "l.json").write_text(json.dumps([page]))
    pptx_export.build(tmp_path / "l.json", tmp_path, tmp_path / "o.pptx", "T")
    s = Presentation(tmp_path / "o.pptx").slides[0]
    assert s.shapes.title.text_frame.text == "Tiêu đề"
    assert [x.table.cell(0, 0).text for x in s.shapes if x.has_table] == ["Ô"]
    assert s.notes_slide.notes_text_frame.text == "ghi chú"
