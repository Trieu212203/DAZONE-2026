# DAZONE 2026 - Home Credit Uplift Modeling

Tài liệu này giải thích toàn bộ flow dự án theo góc nhìn business, dành cho cả người không có nền tảng kỹ thuật.

Mục tiêu chính của dự án không phải chỉ là dự đoán ai sẽ mua sản phẩm, mà là trả lời câu hỏi quan trọng hơn:

> Với từng khách hàng, nên truyền thông **Cash Loan** hay **Credit Card** để tạo ra nhiều chuyển đổi gia tăng nhất?

Nói đơn giản, dự án giúp Home Credit chọn **đúng sản phẩm cho đúng người**, thay vì gửi cùng một thông điệp cho tất cả khách hàng.

---

## 1. Tóm tắt cho người không technical

Home Credit có hai sản phẩm muốn giới thiệu cho khách hàng hiện hữu:

- **Cash Loan:** khoản vay tiền mặt.
- **Credit Card:** thẻ tín dụng.

Bài toán không chỉ hỏi:

> Khách hàng nào có khả năng mua sản phẩm?

Mà hỏi sâu hơn:

> Nếu cùng một khách hàng, gửi Cash Loan hay Credit Card thì lựa chọn nào làm khách hàng dễ chuyển đổi hơn?

Ví dụ:

| Khách hàng | Nếu gửi Cash Loan | Nếu gửi Credit Card | Quyết định tốt hơn |
|---|---:|---:|---|
| A | 8% | 3% | Gửi Cash Loan |
| B | 2% | 7% | Gửi Credit Card |
| C | 1% | 1% | Có thể không cần liên hệ |
| D | 9% | 9% | Hai sản phẩm tương đương, xét thêm chi phí/risk |

Điểm quan trọng: một khách hàng trong thực tế chỉ nhận một sản phẩm. Ta không thể quan sát trực tiếp điều gì sẽ xảy ra nếu khách đó nhận sản phẩm còn lại. Vì vậy, cần dùng **uplift modeling** để ước lượng kịch bản chưa quan sát được.

---

## 2. Hình dung bài toán bằng sơ đồ

### 2.1. Câu hỏi kinh doanh

```mermaid
flowchart LR
    A["Danh sách khách hàng hiện hữu"] --> B{"Nên gửi sản phẩm nào?"}
    B --> C["Cash Loan"]
    B --> D["Credit Card"]
    C --> E["Khách hàng có chuyển đổi không?"]
    D --> E
    E --> F["Đo chuyển đổi gia tăng"]
```

Nếu chỉ dùng model dự đoán thông thường, ta thường hỏi: “Ai dễ mua nhất?”.

Với uplift modeling, ta hỏi: “Ai sẽ **thay đổi hành vi** khi được chọn đúng sản phẩm?”. Đây mới là nhóm tạo thêm giá trị cho chiến dịch.

### 2.2. Ví dụ trực quan

```mermaid
flowchart TD
    A["Cùng một khách hàng"] --> B["Kịch bản 1: gửi Cash Loan"]
    A --> C["Kịch bản 2: gửi Credit Card"]
    B --> D["Xác suất chuyển đổi Cash"]
    C --> E["Xác suất chuyển đổi Card"]
    D --> F["So sánh hai xác suất"]
    E --> F
    F --> G{"Sản phẩm nào tạo thêm chuyển đổi?"}
    G --> H["Ưu tiên Cash Loan"]
    G --> I["Ưu tiên Credit Card"]
    G --> J["Không khác biệt rõ"]
```

---

## 3. Flow tổng thể của dự án

```mermaid
flowchart LR
    A["Dữ liệu khách hàng"] --> B["Hiểu bài toán kinh doanh"]
    B --> C["Kiểm tra chất lượng dữ liệu"]
    C --> D["So sánh nhóm Cash và Card"]
    D --> E["Tìm phân khúc phản hồi khác nhau"]
    E --> F["Nhóm feature theo ý nghĩa business"]
    F --> G["Tạo và chọn feature"]
    G --> H["Huấn luyện uplift model"]
    H --> I["Xếp hạng khách hàng"]
    I --> J["Chọn Cash Loan hoặc Credit Card"]
    J --> K["Đo chuyển đổi gia tăng bằng Qini"]
```

Hiện tại dự án đã hoàn thành phần **Business Understanding**, **Data Understanding**, **EDA** và **Feature Grouping**. Phần xây dựng, kiểm định và triển khai model là bước tiếp theo.

---

## 4. Dữ liệu đang có

Mỗi dòng đại diện cho **một khách hàng**.

| Thành phần | Ý nghĩa dễ hiểu |
|---|---|
| `customer_id` | Mã khách hàng |
| `treatment` | Sản phẩm đã được truyền thông: `cash` hoặc `card` |
| `cash_sign_30d` | Khách hàng có ký Cash Loan trong 30 ngày hay không |
| `card_sign_30d` | Khách hàng có mở Credit Card trong 30 ngày hay không |
| Các feature còn lại | Thông tin nhân khẩu học, tín dụng, khoản vay, tương tác và lịch sử với Home Credit |

Outcome được tính theo sản phẩm khách hàng thực sự nhận:

```text
Nếu treatment = cash -> dùng cash_sign_30d
Nếu treatment = card -> dùng card_sign_30d
```

### 4.1. Dòng dữ liệu đi qua dự án như thế nào?

```mermaid
flowchart LR
    A["Raw data"] --> B["Làm sạch dữ liệu"]
    B --> C["Tạo outcome đúng theo treatment"]
    C --> D["Nhóm feature theo domain business"]
    D --> E["EDA và heatmap"]
    E --> F["Feature engineering"]
    F --> G["Model uplift"]
    G --> H["Danh sách khách hàng + sản phẩm đề xuất"]
```

---

## 5. Kết quả EDA nổi bật

### 5.1. Bức tranh chung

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

### 5.2. Baseline uplift có nghĩa gì?

```text
Baseline uplift
= Conversion rate của nhóm Cash
- Conversion rate của nhóm Card
= 6,26% - 2,84%
= 3,42 điểm phần trăm
```

Con số này cho thấy Cash Loan đang tốt hơn Credit Card **trên trung bình toàn bộ dữ liệu**. Tuy nhiên, nó không có nghĩa mọi khách hàng đều nên nhận Cash Loan.

Có thể tồn tại các nhóm khách hàng mà:

- Cash Loan tốt hơn rõ rệt.
- Credit Card tốt hơn rõ rệt.
- Cả hai sản phẩm gần như không khác nhau.
- Cả hai sản phẩm đều không nên truyền thông mạnh vì khả năng phản hồi thấp.

Đó chính là lý do cần uplift modeling.

### 5.3. Minh họa bằng 4 nhóm khách hàng

| Nhóm khách hàng | Hành vi nếu nhận Cash | Hành vi nếu nhận Card | Ý nghĩa business |
|---|---|---|---|
| **Persuadable** | Chuyển đổi cao | Chuyển đổi thấp | Nhóm nên ưu tiên đúng sản phẩm, tạo uplift thật |
| **Sure thing** | Chuyển đổi cao | Chuyển đổi cao | Khách vốn đã dễ mua, truyền thông thêm chưa chắc tạo giá trị gia tăng |
| **Lost cause** | Chuyển đổi thấp | Chuyển đổi thấp | Khó chuyển đổi dù gửi sản phẩm nào |
| **Do-not-disturb** | Có thể phản ứng xấu với một sản phẩm | Tốt hơn với sản phẩm còn lại hoặc không liên hệ | Cần tránh gửi sai thông điệp |

```mermaid
flowchart TD
    A["Toàn bộ khách hàng"] --> B["Persuadable: cần chọn đúng sản phẩm"]
    A --> C["Sure thing: vốn đã dễ mua"]
    A --> D["Lost cause: khó chuyển đổi"]
    A --> E["Do-not-disturb: gửi sai có thể gây tác dụng ngược"]
    B --> F["Đây là nhóm uplift model muốn tìm nhất"]
```

---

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

> Feature nào giúp phân biệt khi nào Cash hiệu quả hơn Card và khi nào Card hiệu quả hơn Cash?

---

## 7. Các nhóm feature theo domain business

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

### 7.1. Bản đồ feature dễ hình dung

```mermaid
flowchart TD
    A["Thông tin khách hàng"] --> B["Khách hàng là ai?"]
    A --> C["Khách hàng có đủ điều kiện không?"]
    A --> D["Khách hàng có nhu cầu gì?"]
    A --> E["Có liên hệ được không?"]
    A --> F["Khách hàng có giá trị không?"]

    B --> B1["Nhân khẩu học"]
    C --> C1["Credit quality"]
    C --> C2["Affordability"]
    D --> D1["Cash tendency"]
    D --> D2["Card tendency"]
    D --> D3["External credit demand"]
    E --> E1["Contactability"]
    F --> F1["Home Credit relationship"]
    F --> F2["RFM tài chính"]
```

### 7.2. Thứ tự ưu tiên hiện tại

1. Khả năng liên hệ và phản hồi truyền thông.
2. Chất lượng tín dụng.
3. Độ phù hợp với Cash Loan hoặc Credit Card.
4. Lịch sử quan hệ với Home Credit.
5. Khả năng chi trả và áp lực nợ.
6. Nhu cầu tín dụng bên ngoài.
7. Offer, approval và khả năng vận hành.
8. Nhân khẩu học.

Lý do là uplift cần tìm người **có thể thay đổi hành vi vì thông điệp**, không chỉ người vốn đã có xác suất mua cao.

---

## 8. Cách đọc heatmap

Các biểu đồ được lưu tại `outputs/eda_feature_group_heatmaps/`.

### 8.1. Correlation heatmap

![Credit risk correlation heatmap](outputs/eda_feature_group_heatmaps/feature_group_credit_risk_credit_quality_corr_heatmap.png)

Biểu đồ này cho biết các feature có xu hướng đi cùng nhau hay không:

- Màu càng đậm: mối liên hệ càng mạnh.
- Hai feature quá giống nhau có thể gây dư thừa.
- Có thể tạo ratio hoặc chọn feature dễ giải thích hơn.

### 8.2. Numeric uplift heatmap

![Contactability uplift heatmap](outputs/eda_feature_group_heatmaps/feature_group_contactability_communication_responsiveness_numeric_uplift_heatmap.png)

Biểu đồ này chia khách hàng thành các khoảng giá trị và so sánh Cash với Card:

- Uplift dương: vùng khách hàng nghiêng về Cash Loan.
- Uplift âm: vùng khách hàng nghiêng về Credit Card.
- Uplift gần 0: hai treatment ít khác biệt.
- Chỉ nên tin các vùng có đủ khách hàng ở cả hai nhóm.

### 8.3. Categorical uplift heatmap

![Demographic uplift heatmap](outputs/eda_feature_group_heatmaps/feature_group_demographic_socio_economic_profile_categorical_uplift_heatmap.png)

Biểu đồ giúp so sánh uplift giữa các nhóm như nghề nghiệp, học vấn, khu vực hoặc tình trạng hôn nhân.

Heatmap hiện dùng để **tìm giả thuyết và interaction feature**, chưa phải rule để quyết định trực tiếp cho khách hàng.

### 8.4. Cách đọc heatmap theo logic business

```mermaid
flowchart LR
    A["Nhìn một vùng trên heatmap"] --> B{"Vùng đó có đủ số lượng khách không?"}
    B -->|"Không"| C["Không kết luận vội"]
    B -->|"Có"| D{"Uplift dương hay âm?"}
    D -->|"Dương"| E["Gợi ý Cash Loan tốt hơn trong segment này"]
    D -->|"Âm"| F["Gợi ý Credit Card tốt hơn trong segment này"]
    D -->|"Gần 0"| G["Hai sản phẩm chưa khác biệt rõ"]
    E --> H["Đưa vào giả thuyết feature/model"]
    F --> H
    G --> H
```

---

## 9. Uplift score là gì?

Model cần ước lượng hai kịch bản cho cùng một khách hàng:

```text
Uplift score = Khả năng chuyển đổi nếu nhận Cash Loan - Khả năng chuyển đổi nếu nhận Credit Card
```

| Uplift score | Diễn giải | Quyết định gợi ý |
|---:|---|---|
| Lớn hơn 0 | Cash Loan có khả năng tạo thêm chuyển đổi | Ưu tiên Cash Loan |
| Nhỏ hơn 0 | Credit Card có khả năng tạo thêm chuyển đổi | Ưu tiên Credit Card |
| Gần 0 | Hai sản phẩm tương đương | Cân nhắc chi phí, risk, giá trị khách hàng hoặc không liên hệ |

### 9.1. Hình dung bằng ví dụ một khách hàng

```mermaid
flowchart LR
    A["Khách hàng X"] --> B["Model ước lượng nếu gửi Cash: 8%"]
    A --> C["Model ước lượng nếu gửi Card: 3%"]
    B --> D["Uplift = 8% - 3% = +5 điểm %"]
    C --> D
    D --> E["Quyết định: gửi Cash Loan"]
```

### 9.2. Output cuối cùng mong muốn

| customer_id | P(Cash) | P(Card) | Uplift Cash - Card | Sản phẩm đề xuất | Ý nghĩa |
|---|---:|---:|---:|---|---|
| C001 | 0,08 | 0,03 | +0,05 | Cash Loan | Cash tốt hơn rõ |
| C002 | 0,02 | 0,07 | -0,05 | Credit Card | Card tốt hơn rõ |
| C003 | 0,01 | 0,01 | 0,00 | Không ưu tiên | Gần như không khác biệt |

---

## 10. Model sẽ tạo ra quyết định như thế nào?

```mermaid
flowchart LR
    A["Khách hàng"] --> B["Ước lượng P chuyển đổi nếu nhận Cash"]
    A --> C["Ước lượng P chuyển đổi nếu nhận Card"]
    B --> D["P Cash - P Card"]
    C --> D
    D --> E{"Uplift score"}
    E -->|"Dương"| F["Gửi Cash Loan"]
    E -->|"Âm"| G["Gửi Credit Card"]
    E -->|"Gần 0"| H["Áp dụng tiêu chí business khác"]
```

Model không chỉ dự đoán “có mua hay không”, mà hỗ trợ một quyết định cụ thể: **nên gửi sản phẩm nào**.

### 10.1. Vì sao không dùng classification thông thường?

| Classification thông thường | Uplift modeling |
|---|---|
| Hỏi: ai có xác suất mua cao? | Hỏi: gửi sản phẩm nào làm khách hàng thay đổi hành vi? |
| Có thể ưu tiên khách vốn đã dễ mua | Ưu tiên khách tạo thêm chuyển đổi do chọn đúng treatment |
| Tối ưu accuracy/AUC | Tối ưu Qini/uplift |
| Phù hợp bài toán dự đoán nhu cầu | Phù hợp bài toán tối ưu chiến dịch truyền thông |

```mermaid
flowchart TD
    A["Model classification"] --> B["Chọn người dễ mua nhất"]
    C["Model uplift"] --> D["Chọn người tăng xác suất mua nhiều nhất khi gửi đúng sản phẩm"]
    B --> E["Có thể lãng phí ngân sách cho khách vốn đã mua"]
    D --> F["Tập trung vào chuyển đổi gia tăng"]
```

---

## 11. Đánh giá thành công bằng Qini

Chỉ số chính là **Qini Curve / Qini Coefficient**.

Hiểu đơn giản, Qini kiểm tra:

> Khi ưu tiên liên hệ nhóm khách hàng được model xếp hạng cao nhất, doanh nghiệp có tạo ra nhiều chuyển đổi gia tăng hơn cách chọn ngẫu nhiên không?

Model có Qini tốt sẽ đưa những khách hàng mà việc chọn đúng sản phẩm tạo khác biệt lớn lên đầu danh sách.

### 11.1. Hình dung Qini bằng danh sách khách hàng

```mermaid
flowchart TD
    A["Model chấm điểm uplift cho từng khách hàng"] --> B["Sắp xếp từ uplift cao đến thấp"]
    B --> C["Top 10% khách hàng"]
    B --> D["Top 20% khách hàng"]
    B --> E["Top 50% khách hàng"]
    C --> F["Đo chuyển đổi gia tăng tích lũy"]
    D --> F
    E --> F
    F --> G["So với chọn ngẫu nhiên"]
    G --> H["Khoảng cách càng lớn thì Qini càng tốt"]
```

### 11.2. Nói ngắn gọn

| Nếu model tốt | Nếu model kém |
|---|---|
| Khách hàng có uplift cao được xếp lên đầu | Xếp hạng gần giống chọn ngẫu nhiên |
| Top khách hàng tạo thêm nhiều chuyển đổi | Top khách hàng không tạo thêm nhiều giá trị |
| Qini cao | Qini thấp hoặc âm |

Ngoài Qini, khi triển khai thực tế cần theo dõi thêm:

- Số chuyển đổi gia tăng.
- Chi phí trên mỗi chuyển đổi gia tăng.
- Doanh thu hoặc lợi nhuận gia tăng.
- Tỷ lệ liên hệ thành công.
- Rủi ro tín dụng và tỷ lệ approval.
- Trải nghiệm khách hàng và tần suất truyền thông.

---

## 12. Hướng feature engineering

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

### 12.1. Flow chống leakage

```mermaid
flowchart LR
    A["Chia train/validation trước"] --> B["Học impute/bin/cap trên train"]
    B --> C["Áp dụng lại cho validation"]
    C --> D["Train model"]
    D --> E["Đánh giá Qini trên validation"]
    E --> F["Chỉ tin kết quả validation, không tin train score"]
```

---

## 13. Trạng thái hiện tại và bước tiếp theo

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

```mermaid
flowchart TD
    A["1. Chia train/validation"] --> B["2. Xây preprocessing pipeline"]
    B --> C["3. Tạo baseline model đơn giản"]
    C --> D["4. Thử các uplift learner"]
    D --> E["5. So sánh Qini trên validation"]
    E --> F["6. Kiểm tra độ ổn định segment"]
    F --> G["7. Chuyển uplift score thành policy Cash/Card"]
    G --> H["8. Theo dõi hiệu quả business sau triển khai"]
```

---

## 14. Cấu trúc tài liệu

| File | Nội dung |
|---|---|
| `Scripts/R3/Business_Understanding_Report.md` | Phân tích bài toán kinh doanh và mục tiêu uplift |
| `Scripts/R3/Data_Understanding_R3.ipynb` | Notebook EDA chính, đã chạy trên dữ liệu hiện tại |
| `Scripts/R3/Feature_Grouping.md` | Giải thích chi tiết từng nhóm feature |
| `Scripts/R3/EDA_Uplift_Schema_Template.ipynb` | Template phương pháp EDA uplift cho schema tổng quát |
| `outputs/eda_feature_group_heatmaps/` | Heatmap và bảng tổng hợp đã xuất |
| `Data/HomeCredit/dazone_sample.csv` | Dữ liệu train/EDA hiện tại |
| `Data/HomeCredit/dazone_sample_test.csv` | Dữ liệu test |

---

## 15. Kết luận ngắn

Dữ liệu hiện tại cho thấy Cash Loan có conversion trung bình cao hơn Credit Card khoảng **3,42 điểm phần trăm**. Tuy nhiên, quyết định tốt nhất không phải là gửi Cash Loan cho tất cả khách hàng.

Giá trị của dự án nằm ở việc tìm ra:

- Ai thực sự phản hồi tốt hơn với Cash Loan.
- Ai phù hợp hơn với Credit Card.
- Ai gần như không thay đổi dù nhận sản phẩm nào.
- Ai nên được ưu tiên truyền thông để tạo **chuyển đổi gia tăng** thật.

Kết quả cuối cùng cần là một danh sách khách hàng được xếp hạng và gắn với hành động cụ thể, giúp Home Credit tăng chuyển đổi, sử dụng ngân sách hiệu quả hơn và giảm truyền thông không phù hợp.
