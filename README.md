# DAZONE 2026: Home Credit Uplift Modeling (vòng 3.1)

Với từng khách hàng hiện hữu, nên truyền thông **Cash Loan** hay **Credit Card** trước để tăng chuyển đổi của toàn danh mục?

## Kết quả chính

1. **Truyền thông Cash tốt hơn Card, nhưng chênh lệch nhỏ.** Gửi Cash thay vì Card làm tỷ lệ ký vay tăng 0,76 điểm % (5,50% lên 6,26%), và làm tỷ lệ mở thẻ giảm 0,24 điểm % (2,84% xuống 2,61%).
2. **Hiệu quả tập trung ở nhóm đầu.** 10% khách hàng có điểm cao nhất tạo khoảng 71% số khoản vay tăng thêm; 20% đầu tạo khoảng 87%.
3. **Qini của mô hình Cash là 0,0034** (KTC 95%: 0,0025 đến 0,0043), đo ngoài-fold trên tập train. Biểu đồ minh họa trong đề có Qini 0,00148, nhưng trên tập dữ liệu khác nên chỉ để tham khảo thang đo.
4. **Chưa có bằng chứng rằng chọn sản phẩm riêng cho từng khách tốt hơn gửi Cash cho tất cả**, khi một thẻ đáng giá bằng một khoản vay. Giá trị của mô hình nằm ở việc chọn *ai được liên hệ trước*.

![Qini](docs/r3/qini_curves.png)

### Đính chính con số +3,42 điểm %

Bản trước báo cáo "baseline uplift = +3,42 điểm %", lấy tỷ lệ **ký vay** của nhóm Cash trừ tỷ lệ **mở thẻ** của nhóm Card. Đó là hai outcome khác nhau, nên hiệu số chủ yếu phản ánh việc khoản vay vốn phổ biến hơn thẻ. Khách nhận truyền thông Card vẫn ký vay ở mức 5,50%.

Cách đúng là so **cùng một outcome** giữa hai nhóm:

| Outcome | Gửi Cash | Gửi Card | Chênh lệch thô (Cash - Card) | Sau hiệu chỉnh lệch nhóm |
|---|---:|---:|---:|---:|
| Ký vay | 6,26% | 5,50% | +0,76 điểm % | +0,83 |
| Mở thẻ | 2,61% | 2,84% | -0,24 điểm % | -0,16 (chưa chắc chắn, z = 1,9) |
| Ít nhất một sản phẩm | 8,41% | 7,90% | +0,51 điểm % | +0,63 |

Các bảng "segment uplift" và heatmap trong `Data_Understanding_R3.ipynb` (mục G đến L) dùng cách tính cũ, **không nên trích dẫn**. `EDA_HomeCredit_Cash_vs_Card.ipynb` tính đúng.

## Chạy lại

```bash
pip install -r requirements.txt
```

```bash
python run_r3.py --quick
```

Bỏ `--quick` để chạy đủ hai seed CV (khoảng 9 phút trên 4 nhân). Kết quả ghi vào `outputs/r3/`, gồm `test_predictions.csv` cho 34.080 khách hàng của tập test. Kiểm thử: `python -m pytest`.

**Lấy dữ liệu:** `Data/` không nằm trong nhánh hiện tại. Đặt hai file của ban tổ chức vào `Data/HomeCredit/dazone_sample.csv` và `Data/HomeCredit/dazone_sample_test.csv`.

## Phương pháp

- **Outcome:** ba bài toán (`cash`, `card`, `any`), mỗi bài dùng cùng một outcome ở hai nhóm (`r3/data.py`).
- **Qini:** đúng công thức trang 18 của đề, chuẩn hóa theo tổng số khách mỗi nhóm (`r3/metrics.py`).
- **Đánh giá:** CV 5-fold, chỉ chấm điểm trên dự đoán ngoài-fold; bootstrap theo khách hàng để có khoảng tin cậy.
- **Kiểm tra phân bổ ngẫu nhiên:** đề mô tả treatment là ngẫu nhiên, nhưng feature vẫn dự đoán được treatment với AUC 0,587, và `f_ever_default` thiếu 7,1% ở nhóm Cash so với 3,0% ở nhóm Card. Vì vậy pipeline báo thêm ước lượng AIPW. Kết luận về Cash không đổi.

### So sánh mô hình (Qini ngoài-fold, seed 2026 / seed 7)

| Mô hình | Cash | Card |
|---|---:|---:|
| **constant_odds** (chọn) | **0,00337 / 0,00343** | **0,00099 / 0,00103** |
| s_lgbm | 0,00306 / 0,00328 | 0,00006 / 0,00048 |
| x_lgbm | 0,00305 / 0,00298 | 0,00008 / 0,00035 |
| dr_lgbm | 0,00293 / 0,00281 | 0,00000 / 0,00035 |
| t_logit | 0,00238 / 0,00229 | 0,00008 / -0,00042 |
| t_lgbm | 0,00222 / 0,00247 | 0,00001 / 0,00002 |

`constant_odds` gồm một mô hình chuyển đổi chung và một hệ số treatment chung trên thang log-odds. Nó xếp hạng giống mô hình propensity thông thường, nhưng trả ra uplift theo đơn vị xác suất. Nó thắng vì tác động treatment rất nhỏ so với nhiễu, và khách vốn dễ chuyển đổi cũng là khách phản ứng mạnh nhất với truyền thông. Với Cash, khác biệt so với X-learner và DR-learner chưa có ý nghĩa thống kê; lý do chọn là đơn giản hơn mà không kém.

### Khuyến nghị

- Mặc định truyền thông Cash trước, theo thứ tự `priority_rank`.
- Nếu ngân sách có hạn, dừng ở khoảng 20% đầu. Từ 50% trở xuống không thấy uplift rõ ràng.
- Tính theo chênh lệch thô, Card chỉ có lợi hơn trên toàn danh mục khi một thẻ đáng giá trên khoảng 3,2 khoản vay (khoảng 5 nếu dùng số đã hiệu chỉnh). Cần Home Credit cung cấp biên lợi nhuận; truyền vào bằng `--card-value`.

### Giới hạn

- Dữ liệu không có nhóm **không được liên hệ**, nên chỉ đo được Cash so với Card, không đo được tác động của bản thân việc liên hệ.
- Mô hình được chọn trên chính các kết quả ngoài-fold này, nên Qini trên tập test ẩn nhãn có thể thấp hơn đôi chút.
- `constant_odds` giả định Cash không gây tác dụng ngược ở bất kỳ khách nào, nên không phát hiện được nhóm "do-not-disturb".

## Cấu trúc

| Đường dẫn | Nội dung |
|---|---|
| `run_r3.py`, `r3/` | Pipeline vòng 3.1 |
| `tests/` | Kiểm thử cho cả hai vòng |
| `docs/r3/` | Bảng kết quả và biểu đồ của lần chạy gần nhất |
| `Scripts/R3/` | EDA và tài liệu phân tích ban đầu |
| `run_r2.py`, `r2/` | Pipeline vòng 2 (ZaloPay): một lệnh dựng lại bảng số, báo cáo, dashboard và slide |
| `docs/r2/report.md` | Báo cáo vòng 2: EDA, framework, kiểm chứng, so sánh campaign, đề xuất |
| `docs/r2/dashboard.html` | Dashboard tương tác, mở trực tiếp bằng trình duyệt |
| `docs/r2/slides.pdf` | Slide vòng 2 (17 trang, tông màu ZaloPay) |
| `docs/r2/slides.pptx` | Bản PowerPoint của slide trên, chữ và bảng sửa được, có ghi chú người nói |
| `docs/r2/*.csv` | Mọi bảng số dùng trong báo cáo và slide |
| `Slide/`, `Question/` | Đề thi và bài nộp vòng 2 cũ (số CAC và one-time đã được đính chính) |

Chạy vòng 2: giải nén `Slide/ZALO_PAY.zip` vào `Data/ZaloPay/`, rồi `python run_r2.py`. Bước slide cần Node, Playwright và mạng (để tải font); thêm `--no-slides` nếu không có. File trong `docs/r2/` do lệnh này sinh ra, nên hãy sửa ở `r2/` thay vì sửa trực tiếp.
