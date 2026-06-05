# Feature Groups for Uplift Modeling EDA

## Business Objective

Bài toán hướng đến **uplift modeling** để tối ưu chiến lược truyền thông sản phẩm cho từng khách hàng.

Mục tiêu business là trả lời câu hỏi:

> Với mỗi khách hàng, nên ưu tiên truyền thông **Cash Loan** hay **Credit Card** để tối đa hóa conversion uplift?

Trong bài toán này:

* `treatment`: chiến lược truyền thông được phân bổ ngẫu nhiên, gồm `Cash` hoặc `Card`.
* `cash_sign_30d`: khách hàng ký khoản vay tiền mặt trong vòng 30 ngày sau treatment.
* `card_sign_30d`: khách hàng mở thẻ tín dụng trong vòng 30 ngày sau treatment.

Mục tiêu technical là xây dựng feature và model giúp tăng **Qini Coefficient**, tức là xếp hạng đúng những khách hàng có khả năng tạo ra conversion gia tăng khi nhận đúng treatment.

---

# 1. Demographic / Socio-economic Profile

## Features

```python
demographic_features = [
    "cli_age",
    "cli_job",
    "cli_marital_status",
    "cli_contact_region_level",
    "cli_education",
    "cli_emp_period",
    "cli_contact_region_population_grp",
]
```

## Business Meaning

Nhóm này mô tả đặc điểm nền tảng của khách hàng như tuổi, nghề nghiệp, học vấn, khu vực sinh sống và tình trạng hôn nhân.

Các feature này giúp mô hình hiểu nhóm khách hàng nào có thể phù hợp hơn với:

* **Cash Loan**: khách hàng có nhu cầu tài chính trực tiếp, cần dòng tiền ngắn hạn.
* **Credit Card**: khách hàng có hành vi tiêu dùng, thanh toán, hoặc khả năng sử dụng tín dụng tuần hoàn.

## Expected Uplift Signal

* Khách hàng trẻ, urban, học vấn cao có thể phản hồi tốt hơn với Credit Card.
* Khách hàng có gia đình, công việc ổn định, nhu cầu tài chính lớn có thể phản hồi tốt hơn với Cash Loan.
* Tuy nhiên nhóm này thường là feature nền, nên cần kết hợp với risk, affordability và behavior để tăng Qini.

---

# 2. Credit Risk / Credit Quality

## Features

```python
credit_risk_features = [
    "risk_grp",
    "worst_credit_status",
    "cnt_month_status1",
    "f_ever_default",
    "f_approve_last_process",
]
```

## Business Meaning

Nhóm này phản ánh chất lượng tín dụng, lịch sử rủi ro và khả năng được duyệt sản phẩm tài chính.

Đây là nhóm rất quan trọng trong domain finance vì khách hàng có nhu cầu cao nhưng risk xấu vẫn có thể không tạo conversion thật do không được duyệt.

## Expected Uplift Signal

* Risk tốt + từng được approve có thể tạo uplift cao hơn.
* Risk xấu có thể làm giảm uplift dù khách hàng có nhu cầu.
* Cash Loan thường nhạy với risk hơn vì là khoản vay trực tiếp.
* Credit Card cũng phụ thuộc risk, nhưng có thể khác về cơ chế hạn mức và approval.

---

# 3. Affordability / Debt Burden

## Features

```python
affordability_features = [
    "ratio_monthly_amt_l6m_vs_n6m",
    "cnt_lender_has2pay_last_24m",
    "cnt_total_payment",
    "cnt_report_bank_6m",
    "cnt_report_institution_12m",
]
```

## Business Meaning

Nhóm này đo áp lực tài chính, nghĩa vụ trả nợ và khả năng gánh thêm sản phẩm tín dụng mới.

Nó giúp phân biệt giữa:

* Khách hàng có nhu cầu tài chính thật.
* Khách hàng đang quá tải nợ.
* Khách hàng còn khả năng nhận thêm sản phẩm.

## Expected Uplift Signal

* Debt burden vừa phải + lịch sử trả nợ tốt có thể tạo Cash uplift cao.
* Debt burden quá cao có thể làm giảm approval và giảm uplift.
* Debt burden thấp + lịch sử tín dụng tốt có thể phù hợp với Credit Card.
* Nhóm này nên được kết hợp với risk group và offer limit.

---

# 4. Historical Relationship With Home Credit

## Features

```python
home_credit_relationship_features = [
    "cnt_month_from_first_transaction",
    "cnt_month_from_last_transaction",
    "cnt_month_from_last_appl",
    "cnt_total_payment",
    "last_offer_limit",
    "last_process_channel",
    "f_approve_last_process",
]
```

## Business Meaning

Nhóm này phản ánh mức độ gắn bó, lịch sử tương tác và độ gần đây của khách hàng với Home Credit.

Khách hàng có tương tác gần đây, từng thanh toán nhiều lần hoặc từng được duyệt có thể dễ phản hồi với chiến dịch hơn.

## Expected Uplift Signal

* Recency thấp, tức khách hàng mới tương tác gần đây, có thể dễ bị tác động bởi truyền thông.
* Frequency cao có thể cho thấy khách hàng quen với hệ sinh thái Home Credit.
* Offer limit tốt và từng được approve có thể tăng xác suất conversion sau treatment.
* Nhóm này thường mạnh cho ranking uplift.

---

# 5. Cash Loan Affinity / Loan Behavior

## Features

```python
cash_loan_affinity_features = [
    "min_sign_vol",
    "avg_sign_vol",
    "ratio_vol_HouseCredit_cash_appl_12m",
    "cnt_earlyterminated_cash",
    "cnt_earlyterminted_pos",
    "cnt_noinsurance_loan_24m",
    "cnt_terminated_loan_12m",
    "amt_terminated_loan_12m",
]
```

## Business Meaning

Nhóm này đo mức độ quen thuộc và xu hướng sử dụng sản phẩm vay, đặc biệt là Cash Loan.

Đây là nhóm giúp mô hình nhận diện khách hàng có khả năng phản hồi tốt với truyền thông Cash.

## Expected Uplift Signal

* Từng có cash loan hoặc volume cash cao có thể cho thấy Cash affinity cao.
* Early termination có thể là tín hiệu tốt hoặc xấu:

  * Tốt nếu khách hàng trả sớm vì có khả năng tài chính.
  * Xấu nếu thể hiện nhu cầu không ổn định hoặc hành vi sản phẩm bất thường.
* Cần phân biệt giữa propensity và uplift:

  * Khách hàng từng vay cash nhiều có thể có cash propensity cao.
  * Nhưng cash uplift chỉ cao nếu truyền thông Cash làm họ convert nhiều hơn so với Card.

---

# 6. Credit Card Saturation / Card Affinity

## Features

```python
credit_card_affinity_features = [
    "cnt_month_over3_credit_card_6m",
]
```

## Business Meaning

Nhóm này đo mức độ khách hàng đã sử dụng nhiều thẻ tín dụng hay chưa.

Feature này giúp kiểm tra khách hàng có còn dư địa phản hồi với Credit Card hay đã bị bão hòa nhu cầu thẻ.

## Expected Uplift Signal

* Nếu đã có quá nhiều thẻ, Card uplift có thể thấp do nhu cầu đã bão hòa.
* Nếu khách hàng quen dùng thẻ, Card uplift vẫn có thể cao nếu offer phù hợp.
* Cần xem interaction với risk, income proxy, education, urban level và contactability.

---

# 7. Contactability / Communication Responsiveness

## Features

```python
contactability_features = [
    "cnt_connected_tls",
    "cnt_fail_tls_3m",
    "f_appointment_3m",
    "ratio_conn_tls_weekend_12m",
    "ratio_conn_tls_endmonth_12m",
    "cnt_inbound_tls_12m",
]
```

## Business Meaning

Nhóm này đo khả năng liên hệ, khả năng phản hồi và mức độ tương tác của khách hàng với truyền thông.

Đây là nhóm cực kỳ quan trọng với uplift modeling vì campaign chỉ tạo uplift nếu khách hàng thật sự nhận và phản hồi với thông điệp.

## Expected Uplift Signal

* Nhiều cuộc gọi kết nối thành công có thể tăng khả năng campaign tác động.
* Nhiều cuộc gọi thất bại có thể làm giảm hiệu quả truyền thông.
* Có appointment gần đây là tín hiệu engagement tốt.
* Inbound call cao có thể cho thấy khách hàng chủ động quan tâm.
* Nhóm này có thể giúp tăng Qini mạnh vì liên quan trực tiếp đến khả năng bị tác động bởi treatment.

---

# 8. External Credit Demand / Market Competition

## Features

```python
external_credit_demand_features = [
    "cnt_bank_inst_appl_12m",
    "cnt_fi_inst_appl_12m",
    "cnt_report_bank_6m",
    "cnt_report_institution_12m",
]
```

## Business Meaning

Nhóm này phản ánh nhu cầu tín dụng của khách hàng bên ngoài Home Credit và mức độ cạnh tranh từ các ngân hàng/tổ chức tài chính khác.

Nó giúp mô hình hiểu khách hàng đang có nhu cầu tài chính thật hay đang có dấu hiệu apply quá nhiều nơi.

## Expected Uplift Signal

* Nhiều application gần đây có thể cho thấy nhu cầu vay thật, tốt cho Cash Loan.
* Tuy nhiên apply quá nhiều nơi cũng có thể là tín hiệu rủi ro.
* Nhiều bank relationship có thể phù hợp hơn với Credit Card nếu risk tốt.
* Nhóm này nên kết hợp với credit risk và affordability.

---

# 9. Offer / Approval / Operational Readiness

## Features

```python
offer_approval_features = [
    "last_offer_limit",
    "last_process_channel",
    "f_approve_last_process",
    "risk_grp",
]
```

## Business Meaning

Nhóm này đo khả năng Home Credit có thể thực sự bán sản phẩm thành công cho khách hàng.

Một khách hàng có nhu cầu nhưng không có offer tốt, không được approve, hoặc risk không phù hợp thì conversion sau treatment vẫn thấp.

## Expected Uplift Signal

* Offer limit cao có thể tăng khả năng conversion.
* Được approve ở process gần nhất là tín hiệu tốt.
* Kênh xử lý gần nhất có thể phản ánh chất lượng lead hoặc hành vi tương tác.
* Nhóm này giúp tránh target khách hàng có propensity cao nhưng khó convert thực tế.

---

# 10. RFM Finance Version

## Features

```python
rfm_finance_features = {
    "recency": [
        "cnt_month_from_last_appl",
        "cnt_month_from_last_transaction",
    ],
    "frequency": [
        "cnt_total_payment",
        "cnt_connected_tls",
        "cnt_inbound_tls_12m",
        "cnt_bank_inst_appl_12m",
        "cnt_fi_inst_appl_12m",
    ],
    "monetary": [
        "min_sign_vol",
        "avg_sign_vol",
        "last_offer_limit",
        "amt_terminated_loan_12m",
    ],
}
```

## Business Meaning

Đây là phiên bản RFM trong domain finance:

* **Recency**: khách hàng tương tác gần đây hay đã lâu không tương tác.
* **Frequency**: khách hàng tương tác/thanh toán/apply thường xuyên hay ít.
* **Monetary**: giá trị tài chính, hạn mức, volume hoặc giá trị khoản vay.

## Expected Uplift Signal

* Recency tốt giúp campaign dễ tác động hơn.
* Frequency cao cho thấy khách hàng quen với hệ sinh thái tài chính.
* Monetary cao giúp ưu tiên nhóm có giá trị kinh doanh lớn hơn.
* Nhóm này hữu ích cho uplift ranking và Qini vì giúp mô hình đưa nhóm khách hàng có khả năng tạo incremental conversion lên đầu danh sách.

---

# Summary of Feature Groups

```python
feature_groups = {
    "Demographic / Socio-economic Profile": demographic_features,
    "Credit Risk / Credit Quality": credit_risk_features,
    "Affordability / Debt Burden": affordability_features,
    "Historical Relationship With Home Credit": home_credit_relationship_features,
    "Cash Loan Affinity / Loan Behavior": cash_loan_affinity_features,
    "Credit Card Saturation / Card Affinity": credit_card_affinity_features,
    "Contactability / Communication Responsiveness": contactability_features,
    "External Credit Demand / Market Competition": external_credit_demand_features,
    "Offer / Approval / Operational Readiness": offer_approval_features,
}
```

---

# Priority for Qini Improvement

Theo logic finance và uplift modeling, các nhóm feature nên được ưu tiên theo thứ tự:

1. Contactability / Communication Responsiveness
2. Credit Risk / Credit Quality
3. Product Affinity: Cash Loan Affinity và Credit Card Affinity
4. Historical Relationship With Home Credit
5. Affordability / Debt Burden
6. External Credit Demand / Market Competition
7. Offer / Approval / Operational Readiness
8. Demographic / Socio-economic Profile

Lý do:

Qini không chỉ thưởng cho việc dự đoán ai có khả năng conversion cao. Qini thưởng cho việc xếp đúng những khách hàng mà **quyết định truyền thông Cash hay Card thật sự tạo ra conversion gia tăng** lên đầu danh sách.

Vì vậy, các feature liên quan đến khả năng bị tác động bởi campaign, khả năng được duyệt, độ phù hợp sản phẩm, và độ gần đây trong quan hệ với Home Credit thường quan trọng hơn feature demographic thuần túy.
