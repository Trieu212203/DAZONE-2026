# Business Understanding

## 1. Tổng Quan Bối Cảnh Kinh Doanh

Home Credit là công ty tài chính tiêu dùng với tập khách hàng hiện hữu lớn. Trong bối cảnh chi phí thu hút khách hàng mới ngày càng cao, việc khai thác hiệu quả tập khách hàng hiện tại thông qua các chiến dịch bán chéo sản phẩm trở thành một hướng đi quan trọng để tăng trưởng doanh thu và tối ưu hiệu quả marketing.

Trong bài toán này, Home Credit cần tối ưu chiến lược truyền thông cho hai sản phẩm chính: **Cash Loan** và **Credit Card**. Cùng một khách hàng có thể phù hợp với nhiều sản phẩm tài chính khác nhau, tuy nhiên mức độ quan tâm, nhu cầu và khả năng phản hồi với từng sản phẩm có thể khác nhau đáng kể. Một khách hàng có thể dễ chuyển đổi hơn khi được giới thiệu vay tiền mặt, trong khi một khách hàng khác lại phản hồi tốt hơn với thẻ tín dụng.

Do đó, vấn đề cốt lõi không phải là gửi cùng một thông điệp đại trà đến toàn bộ khách hàng, mà là lựa chọn **đúng sản phẩm cho đúng khách hàng**. Việc cá nhân hóa chiến lược truyền thông theo từng khách hàng giúp doanh nghiệp tăng hiệu quả chuyển đổi, giảm lãng phí chi phí truyền thông và cải thiện trải nghiệm khách hàng.

## 2. Business Problem

Home Credit cần quyết định nên ưu tiên truyền thông sản phẩm nào cho từng khách hàng trong danh mục hiện hữu: **Cash Loan** hay **Credit Card**. Mục tiêu kinh doanh không chỉ là dự đoán khách hàng nào có khả năng chuyển đổi cao, mà là xác định sản phẩm nào tạo ra **mức chuyển đổi gia tăng** tốt hơn cho từng khách hàng.

Nói cách khác, doanh nghiệp cần trả lời câu hỏi:

> Nên truyền thông Cash Loan hay Credit Card cho từng khách hàng để tối đa hóa số lượng chuyển đổi gia tăng trong toàn danh mục?

Nếu lựa chọn sai chiến lược truyền thông, Home Credit có thể đối mặt với nhiều rủi ro kinh doanh. Thứ nhất, ngân sách marketing có thể bị lãng phí khi truyền thông sản phẩm không phù hợp với nhu cầu thực tế của khách hàng. Thứ hai, conversion rate tổng thể có thể giảm do khách hàng không phản hồi với thông điệp nhận được. Thứ ba, việc gửi sai thông điệp có thể làm giảm chất lượng trải nghiệm khách hàng. Cuối cùng, doanh nghiệp có thể bỏ lỡ doanh thu tiềm năng từ những khách hàng đáng lẽ có thể chuyển đổi nếu được truyền thông sản phẩm phù hợp hơn.

## 3. Unit Of Analysis

Đơn vị phân tích của bài toán là **từng khách hàng**.

Mỗi dòng dữ liệu tương ứng với một khách hàng trong tập khách hàng hiện hữu của Home Credit. Các thông tin đi kèm có thể bao gồm đặc điểm nhân khẩu học, hành vi tài chính, lịch sử giao dịch, lịch sử hoạt động, trạng thái quan hệ với Home Credit và thông tin liên quan đến chiến dịch truyền thông nếu có.

Việc xác định đơn vị phân tích ở cấp khách hàng là phù hợp với mục tiêu cá nhân hóa quyết định marketing: mỗi khách hàng sẽ được đánh giá để xác định nên ưu tiên truyền thông Cash Loan hay Credit Card.

## 4. Treatment, Comparison Group Và Outcome

Trong bài toán uplift modeling này, biến treatment là **loại sản phẩm được truyền thông đến khách hàng**.

Cụ thể:

- **Positive treatment:** Cash Loan - khách hàng được truyền thông sản phẩm vay tiền mặt.
- **Comparison/control treatment:** Credit Card - khách hàng được truyền thông sản phẩm thẻ tín dụng.

Outcome là việc khách hàng có chuyển đổi trong vòng 30 ngày sau khi nhận truyền thông hay không.

- **Outcome = 1:** khách hàng có chuyển đổi trong vòng 30 ngày sau truyền thông.
- **Outcome = 0:** khách hàng không chuyển đổi trong khoảng thời gian quan sát.

Khách hàng có thể ký vay hoặc mở thẻ **bất kể** được truyền thông sản phẩm nào, nên mỗi phép so sánh phải dùng **cùng một outcome ở cả hai nhóm**: ký vay, mở thẻ, hoặc ít nhất một trong hai. Không được lấy tỷ lệ ký vay của nhóm Cash trừ tỷ lệ mở thẻ của nhóm Card.

Ở đây, Credit Card được sử dụng làm nhóm so sánh để đo lường tác động gia tăng của việc truyền thông Cash Loan so với Credit Card.

## 5. Vì Sao Đây Là Uplift Modeling, Không Phải Propensity Modeling

Bài toán này không nên được tiếp cận như một bài toán binary classification hoặc propensity modeling thông thường. Propensity modeling thường trả lời câu hỏi:

> Khách hàng có khả năng chuyển đổi cao hay thấp?

Cách tiếp cận này chỉ tập trung vào xác suất chuyển đổi chung của khách hàng, mà không chỉ ra liệu chiến dịch hoặc sản phẩm được truyền thông có thật sự tạo ra tác động gia tăng hay không.

Trong khi đó, uplift modeling trả lời câu hỏi khác và phù hợp hơn với mục tiêu kinh doanh:

> Khách hàng sẽ có xác suất chuyển đổi cao hơn bao nhiêu nếu nhận truyền thông Cash Loan thay vì Credit Card?

Điểm khác biệt quan trọng nằm ở việc phân biệt giữa **xác suất chuyển đổi** và **tác động gia tăng do treatment gây ra**. Một khách hàng có xác suất chuyển đổi cao chưa chắc là khách hàng nên được ưu tiên, nếu họ có thể chuyển đổi dù nhận bất kỳ chiến dịch nào. Ngược lại, một khách hàng có propensity ở mức trung bình nhưng có uplift cao lại có thể là nhóm rất giá trị, vì quyết định truyền thông đúng sản phẩm có thể tạo ra sự thay đổi đáng kể trong hành vi chuyển đổi.

Do đó, trọng tâm của bài toán là ước lượng tác động khác biệt giữa hai chiến lược truyền thông, thay vì chỉ dự đoán khả năng chuyển đổi tuyệt đối.

## 6. Modeling Objective

Mục tiêu của mô hình là ước lượng **uplift score** cho từng khách hàng, thể hiện mức độ gia tăng xác suất chuyển đổi khi khách hàng được truyền thông Cash Loan thay vì Credit Card.

Công thức khái niệm:

```text
uplift = P(conversion | Cash Loan) - P(conversion | Credit Card)
```

Diễn giải uplift score:

- **uplift > 0:** khách hàng phản hồi tốt hơn với Cash Loan. Do đó, nên ưu tiên truyền thông Cash Loan cho khách hàng này.
- **uplift < 0:** khách hàng phản hồi tốt hơn với Credit Card. Do đó, nên ưu tiên truyền thông Credit Card.
- **uplift gần 0:** hai chiến lược có tác động tương đương, hoặc khách hàng ít bị ảnh hưởng bởi loại sản phẩm được truyền thông.

Như vậy, uplift score không chỉ phản ánh khả năng chuyển đổi, mà còn hỗ trợ xác định sản phẩm nào có khả năng tạo ra tác động gia tăng tốt hơn đối với từng khách hàng.

## 7. Business Decision Từ Model Output

Kết quả đầu ra của mô hình không chỉ dùng để dự đoán outcome, mà trực tiếp hỗ trợ ra quyết định truyền thông ở cấp khách hàng.

Sau khi có uplift score, Home Credit có thể xếp hạng khách hàng theo mức uplift, từ đó xác định nhóm khách hàng nên nhận truyền thông Cash Loan và nhóm khách hàng nên nhận truyền thông Credit Card. Cách tiếp cận này giúp doanh nghiệp cá nhân hóa chiến dịch marketing, phân bổ ngân sách hiệu quả hơn và tập trung nguồn lực vào những khách hàng có khả năng tạo ra chuyển đổi gia tăng cao nhất.

Về mặt vận hành, model output có thể được sử dụng để xây dựng danh sách target cho từng sản phẩm. Những khách hàng có uplift dương cao sẽ được ưu tiên cho Cash Loan, trong khi những khách hàng có uplift âm có thể phù hợp hơn với Credit Card. Nhóm khách hàng có uplift gần 0 có thể được xem xét với các tiêu chí kinh doanh bổ sung như chi phí liên hệ, giá trị khách hàng, hạn mức sản phẩm hoặc tần suất truyền thông.

## 8. Evaluation Perspective

Trong bài toán uplift modeling, các chỉ số đánh giá classification thông thường như accuracy hoặc AUC không phản ánh đầy đủ chất lượng của mô hình. Lý do là các chỉ số này chủ yếu đo khả năng dự đoán outcome, trong khi mục tiêu của bài toán là đo khả năng xác định **tác động gia tăng** của treatment.

Chỉ số phù hợp hơn trong bối cảnh này là **Qini Curve** và **Qini Coefficient**. Qini đo lường khả năng mô hình xếp hạng khách hàng theo incremental uplift, tức là khả năng đưa những khách hàng có tác động gia tăng cao lên đầu danh sách target.

Một mô hình uplift tốt là mô hình giúp doanh nghiệp ưu tiên đúng nhóm khách hàng mà việc chọn Cash Loan thay vì Credit Card tạo ra nhiều chuyển đổi gia tăng nhất. Vì vậy, Qini phù hợp hơn accuracy hoặc AUC trong việc đánh giá giá trị kinh doanh thực tế của mô hình.

## 9. Expected Business Impact

Nếu triển khai hiệu quả, bài toán uplift modeling có thể mang lại nhiều tác động kinh doanh tích cực cho Home Credit.

Thứ nhất, doanh nghiệp có thể tăng số lượng chuyển đổi gia tăng bằng cách lựa chọn sản phẩm truyền thông phù hợp hơn cho từng khách hàng. Thứ hai, ngân sách marketing được sử dụng hiệu quả hơn nhờ giảm việc gửi thông điệp không phù hợp. Thứ ba, doanh thu từ hoạt động bán chéo có thể được cải thiện khi khách hàng nhận được sản phẩm gần với nhu cầu và khả năng phản hồi của họ hơn.

Ngoài ra, chiến lược này còn giúp cải thiện trải nghiệm khách hàng, vì khách hàng ít bị làm phiền bởi những thông điệp không liên quan. Về dài hạn, uplift modeling hỗ trợ Home Credit ra quyết định marketing dựa trên dữ liệu, hướng tới cá nhân hóa truyền thông và tối ưu hóa giá trị khách hàng trong toàn danh mục.

## 10. Tóm Tắt

Bài toán của Home Credit là tối ưu chiến lược truyền thông bán chéo cho tập khách hàng hiện hữu bằng cách quyết định nên ưu tiên giới thiệu Cash Loan hay Credit Card cho từng khách hàng. Thay vì chỉ dự đoán khách hàng nào có khả năng chuyển đổi cao, mục tiêu trọng tâm là ước lượng tác động gia tăng của việc truyền thông Cash Loan so với Credit Card đối với xác suất chuyển đổi trong vòng 30 ngày.

Do đó, đây là một bài toán uplift modeling/treatment effect estimation, trong đó model cần tạo ra uplift score cho từng khách hàng. Uplift score giúp doanh nghiệp xác định nhóm khách hàng nên nhận Cash Loan, nhóm nên nhận Credit Card và nhóm ít bị ảnh hưởng bởi sự khác biệt giữa hai chiến lược. Cách tiếp cận này giúp tối đa hóa incremental conversion, tối ưu ngân sách marketing, tăng doanh thu bán chéo và cải thiện trải nghiệm khách hàng thông qua truyền thông cá nhân hóa.
