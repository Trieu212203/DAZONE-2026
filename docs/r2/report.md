# Vòng 2 (ZaloPay): đánh giá chất lượng NPU theo campaign

**Kết luận:** 14 campaign thuộc nhóm "Dừng/làm lại" dùng 43,6% discount trong 30 ngày đầu nhưng chỉ tạo 18,0% NPU chất lượng. 14 campaign "Mở rộng" dùng 11,0% và tạo 28,2%. Campaign kéo nhiều NPU nhất (8932) nằm trong nhóm nên dừng hoặc làm lại.

NPU chất lượng = NPU quay lại **tự nguyện** (không campaign, không giảm giá) từ sau 24 giờ đến hết ngày 30.

## Đính chính so với bài cũ

| Vấn đề trong bài cũ | Cách làm mới |
|---|---|
| CAC 62.199 đ chia toàn bộ discount cả kỳ cho NPU | CAC chỉ tính discount của giao dịch đầu: **28.443 đ**. Discount 30 ngày được báo riêng |
| One-time/mixed tính trên thời gian quan sát không đều: NPU tháng 6 có 7 tháng để quay lại, NPU tháng 12 chỉ vài ngày | Mọi NPU dùng cùng cửa sổ 30 ngày; loại 3.391 NPU chưa đủ cửa sổ khỏi phần chất lượng |
| Giao dịch thứ hai vài phút sau cũng tính là quay lại (trong số user có giao dịch thứ hai, 41% thực hiện trong vòng 1 giờ) | Chỉ tính từ sau 24 giờ |
| So trực tiếp campaign ở ngành khác nhau | So với mức kỳ vọng của cùng danh mục merchant và tháng |
| Slide ghi 8932 có 2.251 NPU, dashboard ghi 3.740 | Tính lại từ dữ liệu gốc: **3.740** |

## Framework

| Chiều đề gợi ý | Chỉ số (30 ngày đầu) |
|---|---|
| Retention | `retention`: tỷ lệ NPU quay lại |
| Promotion dependency | `organic_retention`: quay lại tự nguyện. **Chỉ số chính** |
| Engagement | `tx_back`: số giao dịch quay lại mỗi NPU |
| Monetary value | `organic_paid`: số tiền tự trả mỗi NPU, trung bình nên nhạy với giao dịch lớn |
| Behavioral expansion | `expansion`: dùng từ 2 danh mục merchant |
| Hiệu quả chi phí | `cost_per_quality`: discount 30 ngày / số NPU chất lượng |

**Quy tắc hành động** (campaign từ 100 NPU đủ cửa sổ):

- Chất lượng *Cao/Thấp* khi cả khoảng tin cậy 95% nằm trên/dưới **cả** mức chung (35,3%) lẫn mức kỳ vọng của ngành.
- Mở rộng: Cao và chi phí không quá 159.613 đ/NPU chất lượng. Giữ, giảm chi phí: Cao nhưng đắt hơn.
- Dừng/làm lại: Thấp và đắt. Sửa chất lượng: Thấp nhưng rẻ (hiện không có campaign nào). Còn lại: Theo dõi.

Ngưỡng 100 NPU, 24 giờ và 30 ngày là giả định, chỉnh trong `r2/data.py` và `r2/framework.py`.

### Framework có dự báo được giá trị lâu dài không?

- **Cấp user:** tỷ lệ còn giao dịch tự nguyện ở ngày 31–90 là 66% với người đã quay lại tự nguyện, 50% với người chỉ quay lại nhờ khuyến mãi, 22% với người không quay lại.
- **Cấp campaign** (38 campaign, tương quan hạng Spearman với kết quả ngày 31–90): số NPU chỉ đạt 0,03, tức volume không nói gì về chất lượng. Retention tổng đạt 0,83, retention tự nguyện đạt 0,74; khác biệt giữa hai chỉ số này chưa có ý nghĩa thống kê.

## Phân tích sâu: 7623 (tốt) và 8932 (chưa tốt)

Cả hai chủ yếu là nạp tiền điện thoại/data và cùng giảm 10.000 đ ở giao dịch đầu, nên so sánh khá công bằng.

| | 7623 | 8932 |
|---|---:|---:|
| NPU | 809 | 3.740 |
| Retention tự nguyện 30 ngày | 53,0% | 23,1% |
| Kỳ vọng của ngành | 28,5% | 39,3% |
| Còn giao dịch tự nguyện ngày 31–90 | 53,8% | 22,1% |
| Giá trị giao dịch đầu (trung vị) | 50.000 đ | 20.000 đ |
| Tài khoản mở dưới 7 ngày | 18,7% | 46,5% |
| Giao dịch có khuyến mãi mỗi NPU, 30 ngày | 1,7 | 3,1 |
| Discount 30 ngày mỗi NPU | 21.411 đ | 53.335 đ |
| Chi phí / NPU chất lượng | 40.377 đ | 230.478 đ |

- Ở 8932, 87% NPU đủ 30 ngày quan sát thực hiện đúng giao dịch 20.000 đ, tức được giảm một nửa. NPU sau đó dùng tiếp chuỗi khuyến mãi 8934, 8935, 8936, 8938, nhưng 71% không quay lại sau 24 giờ.
- Không thấy dấu hiệu gian lận qua thiết bị hoặc IP dùng chung, nên vấn đề nhiều khả năng nằm ở thiết kế ưu đãi và tệp khách hàng.

**Đề xuất cho 8932:** nâng giá trị giao dịch tối thiểu lên 50.000 đ, và gắn ưu đãi tiếp theo với một giao dịch tự nguyện thay vì phát liền chuỗi voucher. Nên thử A/B trước khi áp dụng rộng.

## Giới hạn

- Dữ liệu chỉ gồm NPU có khuyến mãi ở giao dịch đầu và không có nhóm đối chứng. Kết quả cho biết campaign nào **thu hút** NPU tốt hơn, chưa chứng minh campaign **gây ra** chất lượng đó.
- Dữ liệu là mẫu, nên không suy ra xu hướng tổng NPU theo tháng.
- Chi phí chỉ gồm discount; không có doanh thu nên chưa tính được LTV/CAC thật.
- Có 3.232 giao dịch giảm giá dù `campaignID = 0`; pipeline xem chúng là có khuyến mãi.

Bảng đầy đủ: `campaigns.csv`, `actions.csv`, `monthly.csv`, `categories.csv`, `validation.csv`. Dashboard: `dashboard.html` (mở bằng trình duyệt, không cần mạng).
