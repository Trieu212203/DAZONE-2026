"""Xuất dashboard HTML tự chứa từ bảng NPU."""
import json
from pathlib import Path

from .framework import expected_rate

TEMPLATE = Path(__file__).with_name("dashboard.html")
FIELDS = ["campaign", "month", "category", "npu", "mature", "retained", "organic", "expected",
          "cac_sum", "disc30", "tx_back", "expanded", "late_n", "late"]


def cells(npu):
    """Gộp theo campaign x tháng x danh mục; chỉ gồm tổng, nên bộ lọc cộng lại được chính xác."""
    m = npu["mature"]
    d = npu[["campaignID", "month", "report_cat"]].copy()
    d["npu"], d["mature"] = 1, m.astype(int)
    d["retained"], d["organic"] = npu["retained"] & m, npu["organic_retained"] & m
    d["expected"] = expected_rate(npu[m]).reindex(d.index).fillna(0)
    d["cac_sum"] = npu["first_discount"]
    d["disc30"], d["tx_back"] = npu["discount_window"].where(m, 0), npu["n_tx_back"].where(m, 0)
    d["expanded"] = npu["expanded"] & m
    d["late_n"], d["late"] = npu["mature_90"], npu["organic_31_90"] & npu["mature_90"]
    out = d.groupby(["campaignID", "month", "report_cat"]).sum().reset_index()
    out.columns = FIELDS
    num = FIELDS[3:]
    out[num] = out[num].astype(float).round(4)
    return out


def write(npu, table, bench, path):
    payload = {"fields": FIELDS, "rows": cells(npu).values.tolist(),
               "actions": {str(k): v for k, v in table["action"].items()},
               "bench": {k: float(v) for k, v in bench.items()}}
    text = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/").replace(".0,", ",").replace(".0]", "]")
    Path(path).write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", text), encoding="utf-8")
