# Vòng 2 (ZaloPay): đánh giá chất lượng NPU theo campaign

<!-- File do `python run_r2.py` sinh ra. Sửa lời văn trong r2/report.py. -->

**Kết luận:** 14 campaign nhóm "Dừng/làm lại" dùng 43,6% discount trong 30 ngày đầu nhưng chỉ tạo 18,0% NPU chất lượng. 14 campaign "Mở rộng" dùng 11,0% và tạo 28,2%. Campaign kéo nhiều NPU nhất (8932) nằm trong nhóm nên dừng hoặc làm lại.

NPU chất lượng là NPU quay lại **tự nguyện** (không campaign, không giảm giá) từ sau 24 giờ đến hết ngày 30.

## 1. Tình hình chung

- 301.107 giao dịch, 90,6% thành công, GMV 57,0 tỷ đồng.
- 33.631 NPU từ 447 campaign. CAC giao dịch đầu trung bình 28.443 đ.
- 10 campaign lớn nhất mang về 45% NPU, trong đó 3 campaign đáng mở rộng. 273 campaign có dưới 10 NPU.

### Theo use case của giao dịch đầu

| Use case | NPU | Retention tự nguyện | CAC (đ) | Chi phí / NPU chất lượng (đ) |
| --- | ---: | ---: | ---: | ---: |
| Giao đồ ăn | 757 | 64,5% | 17.820 | 42.001 |
| Học phí | 923 | 60,3% | 43.998 | 84.487 |
| Game | 1.680 | 55,6% | 43.119 | 104.810 |
| Gói data | 598 | 52,1% | 7.138 | 30.343 |
| Sàn mua sắm | 1.874 | 48,3% | 8.956 | 56.653 |
| Dịch vụ định kỳ | 551 | 40,4% | 42.995 | 160.940 |
| Thẻ trả trước | 2.288 | 37,8% | 8.927 | 54.113 |
| Tiện ích | 9.675 | 32,5% | 47.984 | 214.169 |
| Chưa phân loại | 1.631 | 29,0% | 75.648 | 464.062 |
| Nạp điện thoại | 11.462 | 27,5% | 9.274 | 167.619 |
| Trả nợ vay | 424 | 19,5% | 58.561 | 1.049.630 |

Tên tiếng Việt do nhóm diễn giải từ mã danh mục. Cùng ngành Obligation Payment, học phí giữ 60% khách còn trả nợ vay chỉ 19%, nên không thể so thẳng các campaign với nhau.

### Theo tháng

| Tháng | NPU | Retention tự nguyện | CAC (đ) |
| --- | ---: | ---: | ---: |
| 2022-06 | 7.915 | 32,6% | 24.442 |
| 2022-07 | 5.157 | 36,6% | 28.597 |
| 2022-08 | 4.440 | 33,8% | 24.464 |
| 2022-09 | 4.811 | 41,1% | 21.595 |
| 2022-10 | 4.083 | 36,8% | 34.850 |
| 2022-11 | 3.772 | 32,0% | 38.685 |
| 2022-12 | 3.453 | chưa đủ dữ liệu | 33.277 |

Tháng 9 giữ khách tốt nhất với CAC thấp nhất; tháng 11 ngược lại, CAC cao nhất và retention thấp nhất.

### Hành vi sau giao dịch đầu

- 46,0% NPU quay lại trong 30 ngày, 35,3% quay lại tự nguyện. Sau 7 ngày, tỷ lệ tự nguyện đã đạt 16,0%.
- Trong số NPU có giao dịch thứ hai, 41% thực hiện trong vòng 1 giờ. Vì vậy 24 giờ đầu không được tính là quay lại.

## 2. Framework

| Chiều đề gợi ý | Chỉ số trong 30 ngày đầu | Cột |
| --- | --- | --- |
| Retention | Tỷ lệ NPU quay lại | `retention` |
| Promotion dependency | Tỷ lệ quay lại tự nguyện. **Chỉ số chính** | `organic_retention` |
| Engagement | Số giao dịch quay lại mỗi NPU | `tx_back` |
| Monetary value | Số tiền tự trả mỗi NPU (trung bình, nhạy với giao dịch lớn) | `organic_paid` |
| Behavioral expansion | Tỷ lệ dùng từ 2 danh mục merchant | `expansion` |
| Hiệu quả chi phí | Discount 30 ngày / số NPU chất lượng | `cost_per_quality` |

**Quy tắc hành động** cho 54 campaign có từ 100 NPU đủ 30 ngày quan sát:

- Chất lượng *Cao* hoặc *Thấp* khi cả khoảng tin cậy 95% nằm trên hoặc dưới **cả** mức chung (35,3%) lẫn kỳ vọng ngành. Kỳ vọng ngành là retention tự nguyện của các campaign khác cùng danh mục merchant và cùng tháng.
- **Mở rộng:** Cao, chi phí không quá 159.613 đ mỗi NPU chất lượng. **Giữ, giảm chi phí:** Cao nhưng đắt hơn.
- **Dừng/làm lại:** Thấp và đắt. **Sửa chất lượng:** Thấp nhưng rẻ (hiện không có campaign nào). Còn lại: **Theo dõi**.

### Kết quả phân nhóm

| Nhóm | Campaign | NPU | Discount | NPU chất lượng | Chi phí / NPU chất lượng (đ) | Còn giao dịch tự nguyện ngày 31–90 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mở rộng | 14 | 19,5% | 11,0% | 28,2% | 62.035 | 52,0% |
| Giữ, giảm chi phí | 2 | 4,3% | 5,1% | 4,8% | 169.161 | 57,0% |
| Theo dõi | 24 | 33,5% | 25,3% | 34,2% | 117.970 | 43,9% |
| Dừng/làm lại | 14 | 29,3% | 43,6% | 18,0% | 385.462 | 26,1% |
| Dưới 100 NPU | 393 | 13,4% | 15,0% | 14,7% | 163.641 | 43,2% |

## 3. Framework có đáng tin không?

**Dự báo giá trị lâu dài.** Tỷ lệ còn giao dịch tự nguyện ở ngày 31–90 là 66% với người đã quay lại tự nguyện, 50% với người chỉ quay lại nhờ khuyến mãi, 22% với người không quay lại. Ở cấp campaign (38 campaign, tương quan hạng Spearman), số NPU chỉ đạt 0,03; retention tổng đạt 0,83, retention tự nguyện đạt 0,74. Khác biệt giữa hai loại retention chưa có ý nghĩa thống kê.

**Kiểm tra trên người dùng khác.** Gán nhãn trên một nửa NPU rồi đo trên nửa còn lại (50 lần): nhóm Mở rộng giữ 51,3%, nhóm Dừng giữ 21,0%.

**Đổi giả định.** Không campaign nào đảo giữa Mở rộng và Dừng trong 8 phép thử:

| Giả định thay đổi | Campaign so được | Giữ nguyên nhãn |
| --- | ---: | ---: |
| Cửa sổ 14 ngày | 54 | 80% |
| Cửa sổ 45 ngày | 52 | 88% |
| Cửa sổ 60 ngày | 47 | 87% |
| Bỏ qua 1 giờ đầu | 54 | 94% |
| Bỏ qua 3 ngày đầu | 54 | 91% |
| Bỏ qua 7 ngày đầu | 54 | 89% |
| Khoảng tin cậy 99% | 54 | 94% |
| Kỳ vọng theo use case | 54 | 87% |

## 4. So sánh campaign

### Mở rộng: 6 campaign lớn nhất

| Campaign | NPU | Retention tự nguyện | So kỳ vọng ngành (điểm %) | Chi phí / NPU chất lượng (đ) |
| --- | ---: | ---: | ---: | ---: |
| 8300 | 1.260 | 41,2% | +5,5 | 105.600 |
| 7623 | 809 | 53,0% | +24,5 | 40.377 |
| 8927 | 771 | 49,9% | +21,6 | 33.705 |
| 9448 | 578 | 67,6% | +19,9 | 34.731 |
| 9167 | 463 | 40,0% | +8,8 | 53.752 |
| 8409 | 451 | 63,4% | +7,7 | 60.449 |

### Dừng/làm lại: 6 campaign lớn nhất

| Campaign | NPU | Retention tự nguyện | So kỳ vọng ngành (điểm %) | Chi phí / NPU chất lượng (đ) |
| --- | ---: | ---: | ---: | ---: |
| 8932 | 3.740 | 23,1% | −16,2 | 230.478 |
| 7421 | 1.355 | 28,6% | −3,0 | 208.409 |
| 8202 | 1.251 | 15,6% | −16,7 | 440.235 |
| 9037 | 676 | 23,2% | −12,7 | 537.499 |
| 7817 | 631 | 22,3% | −9,4 | 176.833 |
| 7422 | 536 | 21,8% | −9,6 | 249.177 |

## 5. Phân tích sâu: 7623 (tốt) và 8932 (chưa tốt)

Cả hai chủ yếu là nạp điện thoại/data và cùng giảm 10.000 đ ở giao dịch đầu.

|  | 7623 | 8932 |
| --- | ---: | ---: |
| NPU | 809 | 3.740 |
| Retention tự nguyện 30 ngày | 53,0% | 23,1% |
| Riêng tháng 8, khi cả hai cùng chạy | 50,5% (198 NPU) | 18,9% (265 NPU) |
| Kỳ vọng ngành | 28,5% | 39,3% |
| Còn giao dịch tự nguyện ngày 31–90 | 53,8% | 22,1% |
| Giá trị giao dịch đầu (trung vị) | 50.000 đ | 20.000 đ |
| Tài khoản mở dưới 7 ngày | 18,7% | 46,5% |
| Giao dịch có khuyến mãi mỗi NPU | 1,7 | 3,1 |
| Discount 30 ngày mỗi NPU | 21.411 đ | 53.335 đ |
| Chi phí / NPU chất lượng | 40.377 đ | 230.478 đ |

Trừ dòng NPU, chỉ tính NPU đủ thời gian quan sát.

- Phần lớn thời gian hai campaign chạy ở các tháng khác nhau, nên nhóm so thêm riêng tháng 8: khoảng cách vẫn còn nguyên.
- Ở 8932, 87% NPU giao dịch đúng 20.000 đ, tức được giảm một nửa. Họ dùng tiếp chuỗi khuyến mãi 8934, 8935, 8936, 8938, và 71% không quay lại sau 24 giờ đầu.

**Đề xuất cho 8932:** nâng giao dịch tối thiểu lên 50.000 đ, và mở ưu đãi kế tiếp sau một giao dịch tự nguyện thay vì phát liền chuỗi voucher. Cần A/B test trước khi áp dụng rộng: khoảng 1.200 NPU mỗi nhóm để phát hiện mức tăng 5 điểm % (ý nghĩa 5%, lực kiểm định 80%).

## 6. Giới hạn

- Không có nhóm đối chứng. Kết quả cho biết campaign nào **thu hút** NPU tốt hơn, chưa chứng minh campaign **tạo ra** chất lượng đó.
- Dữ liệu là mẫu, nên không suy ra xu hướng tổng NPU theo tháng.
- Chi phí chỉ gồm discount; không có doanh thu nên chưa tính được LTV/CAC thật.
- Có 3.114 giao dịch thành công được giảm giá dù `campaignID = 0`; pipeline xem chúng là có khuyến mãi.

## 7. Khác gì bài nộp cũ?

| Bài cũ | Bản này |
| --- | --- |
| CAC 62.199 đ, chia toàn bộ discount cả kỳ cho NPU | CAC chỉ tính discount của giao dịch đầu: **28.443 đ**; discount 30 ngày báo riêng |
| Retention tính trên thời gian quan sát không đều giữa các tháng | Mọi NPU dùng cùng cửa sổ 30 ngày; loại 3.391 NPU chưa đủ |
| Giao dịch thứ hai vài phút sau cũng tính là quay lại | Chỉ tính từ sau 24 giờ |
| So thẳng campaign ở các ngành khác nhau | So với kỳ vọng của cùng danh mục và tháng |
| Slide ghi 8932 có 2.251 NPU | Tính lại từ dữ liệu gốc: **3.740** |

Bảng đầy đủ nằm trong các file `.csv` cùng thư mục. Dashboard: `dashboard.html`. Slide: `slides.pdf`.
