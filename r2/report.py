"""Sinh docs/r2/report.md. Lời kết luận viết tay, con số lấy từ analysis.run()."""
from .analysis import BAD, GOOD, SMALL
from .framework import GO, MIN_NPU, STOP
from .text import USE, n, p, sg


def table(head, rows, right=1):
    line = lambda c: "| " + " | ".join(c) + " |"
    return "\n".join([line(head), line(["---"] * right + ["---:"] * (len(head) - right))] + [line(r) for r in rows])


def build(r):
    t = r["tables"]
    s, c, a, dd, lv = t["summary"], t["campaigns"], t["actions"], t["deep_dive"], t["later_value"]
    rho, ho, ro, cu = t["validation"], t["holdout"], t["robustness"], t["return_curve"]
    x, y = dd[GOOD], dd[BAD]
    month, base = int(r["shared"][0][5:]), s.organic_retention_30d
    use = t["usecases"].reset_index(level=0, drop=True)
    use = use[use.npu_mature >= 400].sort_values("organic_retention", ascending=False)
    top = lambda k: [[str(i), n(v.npu), p(v.organic_retention), sg(v.vs_expected), n(v.cost_per_quality)]
                     for i, v in c[c.action == k].head(6).iterrows()]
    camp = ["Campaign", "NPU", "Retention tự nguyện", "So kỳ vọng ngành (điểm %)", "Chi phí / NPU chất lượng (đ)"]
    big = c.head(10)
    return f"""# Vòng 2 (ZaloPay): đánh giá chất lượng NPU theo campaign

<!-- File do `python run_r2.py` sinh ra. Sửa lời văn trong r2/report.py. -->

**Kết luận:** {n(a.campaigns[STOP])} campaign nhóm "Dừng/làm lại" dùng {p(a.share_discount[STOP])} discount trong 30 ngày đầu nhưng chỉ tạo {p(a.share_quality[STOP])} NPU chất lượng. {n(a.campaigns[GO])} campaign "Mở rộng" dùng {p(a.share_discount[GO])} và tạo {p(a.share_quality[GO])}. Campaign kéo nhiều NPU nhất ({BAD}) nằm trong nhóm nên dừng hoặc làm lại.

NPU chất lượng là NPU quay lại **tự nguyện** (không campaign, không giảm giá) từ sau 24 giờ đến hết ngày 30.

## 1. Tình hình chung

- {n(s.transactions)} giao dịch, {p(s.success_rate)} thành công, GMV {n(s.gmv / 1e9, 1)} tỷ đồng.
- {n(s.npu)} NPU từ {n(s.campaigns)} campaign. CAC giao dịch đầu trung bình {n(s.cac_first_tx)} đ.
- 10 campaign lớn nhất mang về {p(s.top10_share, 0)} NPU, trong đó {(big.action == GO).sum()} campaign đáng mở rộng. {n(s.campaigns_under_10)} campaign có dưới 10 NPU.

### Theo use case của giao dịch đầu

{table(["Use case", "NPU", "Retention tự nguyện", "CAC (đ)", "Chi phí / NPU chất lượng (đ)"], [[USE[i], n(v.npu), p(v.organic_retention), n(v.cac), n(v.cost_per_quality)] for i, v in use.iterrows()])}

Tên tiếng Việt do nhóm diễn giải từ mã danh mục. Cùng ngành Obligation Payment, học phí giữ {p(use.organic_retention["Obligation_Payment_Education_Fee"], 0)} khách còn trả nợ vay chỉ {p(use.organic_retention["Obligation_Payment_Loan_Repayment"], 0)}, nên không thể so thẳng các campaign với nhau.

### Theo tháng

{table(["Tháng", "NPU", "Retention tự nguyện", "CAC (đ)"], [[k, n(v.npu), p(v.organic_retention) if v.mature_share == 1 else "chưa đủ dữ liệu", n(v.cac)] for k, v in t["monthly"].iterrows()])}

Tháng 9 giữ khách tốt nhất với CAC thấp nhất; tháng 11 ngược lại, CAC cao nhất và retention thấp nhất.

### Hành vi sau giao dịch đầu

- {p(s.retention_30d)} NPU quay lại trong 30 ngày, {p(base)} quay lại tự nguyện. Sau 7 ngày, tỷ lệ tự nguyện đã đạt {p(cu.organic[7])}.
- Trong số NPU có giao dịch thứ hai, {p(s.second_within_1h, 0)} thực hiện trong vòng 1 giờ. Vì vậy 24 giờ đầu không được tính là quay lại.

## 2. Framework

{table(["Chiều đề gợi ý", "Chỉ số trong 30 ngày đầu", "Cột"], [
    ["Retention", "Tỷ lệ NPU quay lại", "`retention`"],
    ["Promotion dependency", "Tỷ lệ quay lại tự nguyện. **Chỉ số chính**", "`organic_retention`"],
    ["Engagement", "Số giao dịch quay lại mỗi NPU", "`tx_back`"],
    ["Monetary value", "Số tiền tự trả mỗi NPU (trung bình, nhạy với giao dịch lớn)", "`organic_paid`"],
    ["Behavioral expansion", "Tỷ lệ dùng từ 2 danh mục merchant", "`expansion`"],
    ["Hiệu quả chi phí", "Discount 30 ngày / số NPU chất lượng", "`cost_per_quality`"]], right=3)}

**Quy tắc hành động** cho {len(c)} campaign có từ {MIN_NPU} NPU đủ 30 ngày quan sát:

- Chất lượng *Cao* hoặc *Thấp* khi cả khoảng tin cậy 95% nằm trên hoặc dưới **cả** mức chung ({p(base)}) lẫn kỳ vọng ngành. Kỳ vọng ngành là retention tự nguyện của các campaign khác cùng danh mục merchant và cùng tháng.
- **Mở rộng:** Cao, chi phí không quá {n(s.cost_per_quality)} đ mỗi NPU chất lượng. **Giữ, giảm chi phí:** Cao nhưng đắt hơn.
- **Dừng/làm lại:** Thấp và đắt. **Sửa chất lượng:** Thấp nhưng rẻ (hiện không có campaign nào). Còn lại: **Theo dõi**.

### Kết quả phân nhóm

{table(["Nhóm", "Campaign", "NPU", "Discount", "NPU chất lượng", "Chi phí / NPU chất lượng (đ)", "Còn giao dịch tự nguyện ngày 31–90"], [[k, n(v.campaigns), p(v.share_npu), p(v.share_discount), p(v.share_quality), n(v.cost_per_quality), p(v.organic_31_90)] for k, v in a.loc[[GO, "Giữ, giảm chi phí", "Theo dõi", STOP, SMALL]].iterrows()])}

## 3. Framework có đáng tin không?

**Dự báo giá trị lâu dài.** Tỷ lệ còn giao dịch tự nguyện ở ngày 31–90 là {p(lv.rate["organic"], 0)} với người đã quay lại tự nguyện, {p(lv.rate["promo"], 0)} với người chỉ quay lại nhờ khuyến mãi, {p(lv.rate["none"], 0)} với người không quay lại. Ở cấp campaign ({r["n_rho"]} campaign, tương quan hạng Spearman), số NPU chỉ đạt {n(rho["Số NPU"], 2)}; retention tổng đạt {n(rho["Retention 30 ngày"], 2)}, retention tự nguyện đạt {n(rho["Retention tự nguyện 30 ngày"], 2)}. Khác biệt giữa hai loại retention chưa có ý nghĩa thống kê.

**Kiểm tra trên người dùng khác.** Gán nhãn trên một nửa NPU rồi đo trên nửa còn lại (50 lần): nhóm Mở rộng giữ {p(ho.organic_retention[GO])}, nhóm Dừng giữ {p(ho.organic_retention[STOP])}.

**Đổi giả định.** Không campaign nào đảo giữa Mở rộng và Dừng trong {len(ro)} phép thử:

{table(["Giả định thay đổi", "Campaign so được", "Giữ nguyên nhãn"], [[k, n(v.campaigns), p(v.same, 0)] for k, v in ro.iterrows()])}

## 4. So sánh campaign

### Mở rộng: 6 campaign lớn nhất

{table(camp, top(GO))}

### Dừng/làm lại: 6 campaign lớn nhất

{table(camp, top(STOP))}

## 5. Phân tích sâu: {GOOD} (tốt) và {BAD} (chưa tốt)

Cả hai chủ yếu là nạp điện thoại/data và cùng giảm {n(x.cac)} đ ở giao dịch đầu.

{table(["", str(GOOD), str(BAD)], [
    ["NPU", n(x.npu), n(y.npu)],
    ["Retention tự nguyện 30 ngày", p(x.organic_retention), p(y.organic_retention)],
    [f"Riêng tháng {month}, khi cả hai cùng chạy", f"{p(x.same_month)} ({n(x.same_month_npu)} NPU)", f"{p(y.same_month)} ({n(y.same_month_npu)} NPU)"],
    ["Kỳ vọng ngành", p(x.expected), p(y.expected)],
    ["Còn giao dịch tự nguyện ngày 31–90", p(x.organic_31_90), p(y.organic_31_90)],
    ["Giá trị giao dịch đầu (trung vị)", n(x.first_amount) + " đ", n(y.first_amount) + " đ"],
    ["Tài khoản mở dưới 7 ngày", p(x.new_account), p(y.new_account)],
    ["Giao dịch có khuyến mãi mỗi NPU", n(x.promo_tx, 1), n(y.promo_tx, 1)],
    ["Discount 30 ngày mỗi NPU", n(x.discount_30d) + " đ", n(y.discount_30d) + " đ"],
    ["Chi phí / NPU chất lượng", n(x.cost_per_quality) + " đ", n(y.cost_per_quality) + " đ"]])}

Trừ dòng NPU, chỉ tính NPU đủ thời gian quan sát.

- Phần lớn thời gian hai campaign chạy ở các tháng khác nhau, nên nhóm so thêm riêng tháng {month}: khoảng cách vẫn còn nguyên.
- Ở {BAD}, {p(y.amount_20k, 0)} NPU giao dịch đúng 20.000 đ, tức được giảm một nửa. Họ dùng tiếp chuỗi khuyến mãi {", ".join(map(str, sorted(r["chain"][BAD])))}, và {p(1 - y.retention, 0)} không quay lại sau 24 giờ đầu.

**Đề xuất cho {BAD}:** nâng giao dịch tối thiểu lên 50.000 đ, và mở ưu đãi kế tiếp sau một giao dịch tự nguyện thay vì phát liền chuỗi voucher. Cần A/B test trước khi áp dụng rộng: khoảng {n(round(r["ab_size"], -2))} NPU mỗi nhóm để phát hiện mức tăng 5 điểm % (ý nghĩa 5%, lực kiểm định 80%).

## 6. Giới hạn

- Không có nhóm đối chứng. Kết quả cho biết campaign nào **thu hút** NPU tốt hơn, chưa chứng minh campaign **tạo ra** chất lượng đó.
- Dữ liệu là mẫu, nên không suy ra xu hướng tổng NPU theo tháng.
- Chi phí chỉ gồm discount; không có doanh thu nên chưa tính được LTV/CAC thật.
- Có {n(s.discount_without_campaign)} giao dịch thành công được giảm giá dù `campaignID = 0`; pipeline xem chúng là có khuyến mãi.

## 7. Khác gì bài nộp cũ?

{table(["Bài cũ", "Bản này"], [
    ["CAC 62.199 đ, chia toàn bộ discount cả kỳ cho NPU", f"CAC chỉ tính discount của giao dịch đầu: **{n(s.cac_first_tx)} đ**; discount 30 ngày báo riêng"],
    ["Retention tính trên thời gian quan sát không đều giữa các tháng", f"Mọi NPU dùng cùng cửa sổ 30 ngày; loại {n(s.npu - s.npu_mature)} NPU chưa đủ"],
    ["Giao dịch thứ hai vài phút sau cũng tính là quay lại", "Chỉ tính từ sau 24 giờ"],
    ["So thẳng campaign ở các ngành khác nhau", "So với kỳ vọng của cùng danh mục và tháng"],
    ["Slide ghi 8932 có 2.251 NPU", f"Tính lại từ dữ liệu gốc: **{n(y.npu)}**"]], right=2)}

Bảng đầy đủ nằm trong các file `.csv` cùng thư mục. Dashboard: `dashboard.html`. Slide: `slides.pdf`.
"""
