# DAZONE 2026 - Home Credit Uplift Modeling

Tài liệu này giải thích toàn bộ flow hiện tại theo góc nhìn business, dành cho cả người không có nền tảng kỹ thuật.

## 1. Bài toán cần giải quyết

Home Credit có hai sản phẩm muốn giới thiệu cho khách hàng hiện hữu:

- **Cash Loan:** khoản vay tiền mặt.
- **Credit Card:** thẻ tín dụng.

Câu hỏi không chỉ là:

> Khách hàng nào có khả năng mua sản phẩm?

Mà quan trọng hơn là:

> Với từng khách hàng, giới thiệu Cash Loan hay Credit Card sẽ tạo ra nhiều chuyển đổi hơn?

Ví dụ, một khách hàng vốn đã muốn mở thẻ tín dụng thì gửi quảng cáo Cash Loan có thể không giúp ích, thậm chí làm mất cơ hội chuyển đổi. Vì vậy, mục tiêu là chọn **đúng sản phẩm cho đúng người**, thay vì gửi một thông điệp giống nhau cho tất cả.

## 2. Flow tổng thể

```mermaid
flowchart LR
    A["Dữ liệu khách hàng"] --> B["Hiểu bài toán kinh doanh"]
    B --> C["Kiểm tra chất lượng dữ liệu"]
    C --> D["So sánh nhóm Cash và Card"]
    D --> E["Tìm các phân khúc phản hồi khác nhau"]
    E --> F["Nhóm feature theo ý nghĩa business"]
    F --> G["Tạo và chọn feature"]
    G --> H["Huấn luyện uplift model"]
    H --> I["Xếp hạng khách hàng"]
    I --> J["Chọn Cash Loan hoặc Credit Card"]
    J --> K["Đo chuyển đổi gia tăng bằng Qini"]
```

Hiện tại dự án đã hoàn thành phần **Business Understanding**, **Data Understanding**, **EDA** và **Feature Grouping**. Phần xây dựng, kiểm định và triển khai model là bước tiếp theo.

## 3. Dữ liệu đang có

Mỗi dòng đại diện cho **một khách hàng**.

| Thành phần | Ý nghĩa |
|---|---|
| `customer_id` | Mã khách hàng |
| `treatment` | Sản phẩm đã được truyền thông: `cash` hoặc `card` |
| `cash_sign_30d` | Có ký Cash Loan trong 30 ngày hay không |
| `card_sign_30d` | Có mở Credit Card trong 30 ngày hay không |
| Các feature còn lại | Nhân khẩu học, tín dụng, khoản vay, tương tác và lịch sử với Home Credit |

Outcome được tính theo sản phẩm khách hàng thực sự nhận:

```text
Nếu treatment = cash -> dùng cash_sign_30d
Nếu treatment = card -> dùng card_sign_30d
```

## 4. Kết quả EDA nổi bật

### Bức tranh chung

| Chỉ số | Kết quả | Diễn giải |
|---|---:|---|
| Số khách hàng | 136.992 | Quy mô đủ lớn cho phân tích ban đầu |
| Số cột gốc | 44 | Gồm ID, treatment, outcome và thông tin khách hàng |
| Khách nhận Cash Loan | 75.612 (55,19%) | Hai nhóm tương đối cân bằng |
| Khách nhận Credit Card | 61.380 (44,81%) | Không có nhóm quá nhỏ |
| Conversion chung | 4,73% | Chuyển đổi là sự kiện khá hiếm |
| Conversion Cash Loan | 6,26% | Cao hơn mức toàn danh mục |
| Conversion Credit Card | 2,84% | Thấp hơn Cash Loan trong mẫu hiện tại |
| Baseline uplift | +3,42 điểm % | Cash đang cao hơn Card ở mức tổng thể |
| Dòng trùng lặp | 0 | Không phát hiện bản ghi trùng hoàn toàn |
| Feature thiếu trên 30% | 8 | Missing value là vấn đề quan trọng cần xử lý |

### Baseline uplift có nghĩa gì?

```text
Baseline uplift
= Conversion rate của nhóm Cash
- Conversion rate của nhóm Card
= 6,26% - 2,84%
= 3,42 điểm phần trăm
```

Con số này cho thấy Cash Loan đang tốt hơn Credit Card **trên trung bình toàn bộ dữ liệu**. Tuy nhiên, nó không có nghĩa mọi khách hàng đều nên nhận Cash Loan. Có thể tồn tại các phân khúc mà Card hiệu quả hơn; đó chính là lý do cần uplift modeling.

### Các điểm cần lưu ý

- Conversion thấp nên accuracy có thể gây hiểu nhầm. Một model đoán tất cả khách hàng không chuyển đổi vẫn có accuracy cao.
- Một số feature thiếu dữ liệu rất nhiều, có cột thiếu trên 80-90%.
- Việc thiếu dữ liệu cũng có thể mang ý nghĩa business, ví dụ khách hàng chưa từng có giao dịch hoặc lịch sử tín dụng.
- Một số đặc điểm khách hàng khác nhau giữa nhóm Cash và Card. Cần kiểm soát sự mất cân bằng này trước khi diễn giải kết quả như tác động nhân quả.
- Các segment có uplift rất cao nhưng ít khách hàng cần được kiểm tra lại trên validation set.

## 5. Uplift score là gì?

Model cần ước lượng hai kịch bản cho cùng một khách hàng:

```text
Khả năng chuyển đổi nếu nhận Cash Loan
-
Khả năng chuyển đổi nếu nhận Credit Card
= Uplift score
```

| Uplift score | Quyết định gợi ý |
|---|---|
| Lớn hơn 0 | Ưu tiên Cash Loan |
| Nhỏ hơn 0 | Ưu tiên Credit Card |
| Gần 0 | Hai sản phẩm tương đương; cân nhắc chi phí, giá trị khách hàng hoặc không liên hệ |

Điểm khó là một khách hàng chỉ nhận một sản phẩm trong thực tế. Ta không quan sát được điều gì sẽ xảy ra nếu cùng khách hàng đó nhận sản phẩm còn lại. Model được dùng để ước lượng kịch bản chưa quan sát này.

## 6. EDA đang thực hiện những gì?

```mermaid
flowchart TD
    A["1. Đọc dữ liệu"] --> B["2. Xác định treatment và outcome"]
    B --> C["3. Kiểm tra missing, kiểu dữ liệu, trùng lặp"]
    C --> D["4. Kiểm tra tỷ lệ Cash và Card"]
    D --> E["5. So sánh conversion giữa hai nhóm"]
    E --> F["6. Kiểm tra feature có cân bằng không"]
    F --> G["7. Chia khách hàng thành các segment"]
    G --> H["8. Tính uplift thô trong từng segment"]
    H --> I["9. Vẽ heatmap và tìm interaction"]
    I --> J["10. Đề xuất feature cho modeling"]
```

EDA ở đây không chỉ hỏi “feature nào liên quan đến conversion?”, mà còn hỏi:

> Feature nào giúp phân biệt khi nào Cash hiệu quả hơn Card và ngược lại?

## 7. Các nhóm feature

Feature được chia theo ý nghĩa business để dễ phân tích và tránh nhìn từng cột rời rạc.

| Nhóm | Câu hỏi business | Vai trò kỳ vọng |
|---|---|---|
| Nhân khẩu học | Khách hàng là ai? | Bối cảnh nền về tuổi, nghề, học vấn, gia đình và khu vực |
| Chất lượng tín dụng | Khách hàng có rủi ro không? | Xác định khả năng được duyệt và chuyển đổi thật |
| Khả năng chi trả | Khách hàng còn sức vay không? | Phân biệt nhu cầu thật với tình trạng quá tải nợ |
| Quan hệ với Home Credit | Khách hàng gắn bó và tương tác gần đây không? | Đo độ quen thuộc, recency và lịch sử sử dụng |
| Xu hướng Cash Loan | Khách hàng có nhu cầu hoặc thói quen vay tiền mặt không? | Nhận diện độ phù hợp với Cash Loan |
| Xu hướng Credit Card | Khách hàng còn nhu cầu thẻ hay đã bão hòa? | Nhận diện độ phù hợp với Credit Card |
| Khả năng liên hệ | Có thật sự tiếp cận được khách hàng không? | Campaign chỉ có tác động khi thông điệp đến được khách hàng |
| Nhu cầu tín dụng bên ngoài | Khách hàng có đang tìm vốn ở nơi khác không? | Đo nhu cầu thị trường và cạnh tranh |
| Offer và approval | Home Credit có thể bán sản phẩm cho khách này không? | Kết nối nhu cầu với khả năng vận hành thực tế |
| RFM tài chính | Khách tương tác gần đây, thường xuyên và giá trị bao nhiêu? | Tóm tắt mức độ hoạt động và giá trị khách hàng |

### Thứ tự ưu tiên hiện tại

1. Khả năng liên hệ và phản hồi truyền thông.
2. Chất lượng tín dụng.
3. Độ phù hợp với Cash Loan hoặc Credit Card.
4. Lịch sử quan hệ với Home Credit.
5. Khả năng chi trả và áp lực nợ.
6. Nhu cầu tín dụng bên ngoài.
7. Offer, approval và khả năng vận hành.
8. Nhân khẩu học.

Lý do là uplift cần tìm người **có thể thay đổi hành vi vì thông điệp**, không chỉ người vốn đã có xác suất mua cao.

## 8. Cách đọc heatmap

Các biểu đồ được lưu tại `outputs/eda_feature_group_heatmaps/`.

### Correlation heatmap

![Credit risk correlation heatmap](outputs/eda_feature_group_heatmaps/feature_group_credit_risk_credit_quality_corr_heatmap.png)

Biểu đồ này cho biết các feature có xu hướng đi cùng nhau hay không:

- Màu càng đậm: mối liên hệ càng mạnh.
- Hai feature quá giống nhau có thể gây dư thừa.
- Có thể tạo ratio hoặc chọn feature dễ giải thích hơn.

### Numeric uplift heatmap

![Contactability uplift heatmap](outputs/eda_feature_group_heatmaps/feature_group_contactability_communication_responsiveness_numeric_uplift_heatmap.png)

Biểu đồ này chia khách hàng thành các khoảng giá trị và so sánh Cash với Card:

- Uplift dương: vùng khách hàng nghiêng về Cash Loan.
- Uplift âm: vùng khách hàng nghiêng về Credit Card.
- Uplift gần 0: hai treatment ít khác biệt.
- Chỉ nên tin các vùng có đủ khách hàng ở cả hai nhóm.

### Categorical uplift heatmap

![Demographic uplift heatmap](outputs/eda_feature_group_heatmaps/feature_group_demographic_socio_economic_profile_categorical_uplift_heatmap.png)

Biểu đồ giúp so sánh uplift giữa các nhóm như nghề nghiệp, học vấn, khu vực hoặc tình trạng hôn nhân.

Heatmap hiện dùng để **tìm giả thuyết và interaction feature**, chưa phải rule để quyết định trực tiếp cho khách hàng.

## 9. Hướng feature engineering

Từ EDA, các hướng feature tiếp theo gồm:

- Tạo cờ `was_missing` trước khi điền dữ liệu thiếu.
- Dùng median cho biến số và nhóm phổ biến hoặc nhãn `Missing` cho biến phân loại.
- Biến đổi log cho các biến tiền có phân phối lệch.
- Tạo ratio thể hiện áp lực tài chính hoặc mức độ hoạt động.
- Tạo feature Recency, Frequency, Monetary theo ngữ cảnh tài chính.
- Tạo interaction giữa đặc điểm khách hàng và treatment.
- Gom các category hiếm để model ổn định hơn.
- Chỉ học cách impute, chia bin và cap outlier trên training set để tránh leakage.

Các cột tạo từ outcome như `any_sign_30d`, `cash_preferred_actual`, `card_preferred_actual` hoặc uplift proxy **chỉ dùng cho EDA**, tuyệt đối không đưa vào model.

## 10. Model sẽ tạo ra quyết định như thế nào?

```mermaid
flowchart LR
    A["Khách hàng"] --> B["Ước lượng P chuyển đổi nếu nhận Cash"]
    A --> C["Ước lượng P chuyển đổi nếu nhận Card"]
    B --> D["Cash probability - Card probability"]
    C --> D
    D --> E{"Uplift score"}
    E -->|Dương| F["Gửi Cash Loan"]
    E -->|Âm| G["Gửi Credit Card"]
    E -->|Gần 0| H["Áp dụng tiêu chí business khác"]
```

Model không chỉ dự đoán “có mua hay không”, mà hỗ trợ một quyết định cụ thể: **nên gửi sản phẩm nào**.

## 11. Đánh giá thành công

Chỉ số chính là **Qini Curve / Qini Coefficient**.

Hiểu đơn giản, Qini kiểm tra:

> Khi ưu tiên liên hệ nhóm khách hàng được model xếp hạng cao nhất, doanh nghiệp có tạo ra nhiều chuyển đổi gia tăng hơn cách chọn ngẫu nhiên không?

Model có Qini tốt sẽ đưa những khách hàng mà việc chọn đúng sản phẩm tạo khác biệt lớn lên đầu danh sách.

Ngoài Qini, khi triển khai thực tế cần theo dõi thêm:

- Số chuyển đổi gia tăng.
- Chi phí trên mỗi chuyển đổi gia tăng.
- Doanh thu hoặc lợi nhuận gia tăng.
- Tỷ lệ liên hệ thành công.
- Rủi ro tín dụng và tỷ lệ approval.
- Trải nghiệm khách hàng và tần suất truyền thông.

## 12. Trạng thái hiện tại và bước tiếp theo

| Giai đoạn | Trạng thái |
|---|---|
| Business Understanding | Hoàn thành |
| Data Understanding | Hoàn thành |
| EDA tổng quan | Hoàn thành |
| Phân tích uplift theo segment | Hoàn thành ở mức khám phá |
| Feature grouping và heatmap | Hoàn thành |
| Data preprocessing pipeline | Chưa hoàn thiện |
| Uplift model | Chưa thực hiện trong repo hiện tại |
| Cross-validation và Qini | Chưa thực hiện |
| Business targeting policy | Chưa chốt |

Flow modeling đề xuất:

1. Chia train/validation đúng cách và giữ tỷ lệ treatment/outcome.
2. Xây preprocessing pipeline không leakage.
3. Tạo baseline model đơn giản.
4. Thử các uplift learner phù hợp.
5. So sánh bằng Qini trên validation.
6. Kiểm tra độ ổn định của các segment.
7. Chuyển uplift score thành policy Cash/Card có xét chi phí và risk.

## 13. Cấu trúc tài liệu

| File | Nội dung |
|---|---|
| `Scripts/R3/Business_Understanding_Report.md` | Phân tích bài toán kinh doanh và mục tiêu uplift |
| `Scripts/R3/Data_Understanding_R3.ipynb` | Notebook EDA chính, đã chạy trên dữ liệu hiện tại |
| `Scripts/R3/Feature_Grouping.md` | Giải thích chi tiết từng nhóm feature |
| `Scripts/R3/EDA_Uplift_Schema_Template.ipynb` | Template phương pháp EDA uplift cho schema tổng quát |
| `outputs/eda_feature_group_heatmaps/` | Heatmap và bảng tổng hợp đã xuất |
| `Data/HomeCredit/dazone_sample.csv` | Dữ liệu train/EDA hiện tại |
| `Data/HomeCredit/dazone_sample_test.csv` | Dữ liệu test |

## 14. Kết luận ngắn

Dữ liệu hiện tại cho thấy Cash Loan có conversion trung bình cao hơn Credit Card khoảng **3,42 điểm phần trăm**. Tuy nhiên, quyết định tốt nhất không phải gửi Cash Loan cho tất cả khách hàng.

Giá trị của dự án nằm ở việc tìm ra:

- Ai thực sự phản hồi tốt hơn với Cash Loan.
- Ai phù hợp hơn với Credit Card.
- Ai gần như không thay đổi dù nhận sản phẩm nào.

Kết quả cuối cùng cần là một danh sách khách hàng được xếp hạng và gắn với hành động cụ thể, giúp Home Credit tăng **chuyển đổi gia tăng**, sử dụng ngân sách hiệu quả hơn và giảm truyền thông không phù hợp.
