# EDA Notes

## Data Quality Notes

- Tables loaded: 3.
- `merchant_info__Sheet1` (merchant): 748 rows x 3 columns.
- `transaction_info__Sheet1` (transaction): 301,107 rows x 14 columns.
- `user_info__Sheet1` (user): 33,686 rows x 3 columns.
- transStatus distribution: transStatus -1343         2 -998          4 -357         88 -354         43 -352        364 -348        234 -344         69 -333       1946 -332       4557 -309          7 -308          1 -268        213 -267          1 -244         44 -239         18 -217      19643 -200         26 -148          2 -119         15 -117          1 -92          21 -87          12 -68         574 -63         134 -59           3 -54         326 -17           4 -16          14  0            1  1       272740 Assumption: transStatus == 1 is successful.
- `reqDate` range: 2022-06-01 00:02:22.282000 to 2022-12-31 23:59:48.186000.
- Duplicate `transID`: 0.
- Highest IQR outlier count: `userChargeAmount` with 34,661 rows.

## Initial Campaign Findings

- Total users/NPU in transaction table: 33,664.
- NPU with promotion at first transaction: 32,618.
- Campaigns acquiring NPU: 439.
- Top campaigns by NPU:
  - `8932.0`: 3,631 NPU, repeat_rate=63.45%, one_time_rate=36.55%, CAC=51254.88
  - `8386.0`: 1,889 NPU, repeat_rate=79.25%, one_time_rate=20.75%, CAC=31227.25
  - `8248.0`: 1,469 NPU, repeat_rate=92.10%, one_time_rate=7.90%, CAC=90875.21
  - `10249.0`: 1,454 NPU, repeat_rate=62.10%, one_time_rate=37.90%, CAC=66949.03
  - `7421.0`: 1,317 NPU, repeat_rate=82.00%, one_time_rate=18.00%, CAC=74590.34
- Campaigns to inspect for low quality signals:
  - `10637.0`: one_time=76.19%, repeat=23.81%, promo_only=76.19%
  - `10636.0`: one_time=71.74%, repeat=28.26%, promo_only=80.43%
  - `10286.0`: one_time=66.67%, repeat=33.33%, promo_only=85.19%
  - `9732.0`: one_time=62.89%, repeat=37.11%, promo_only=80.41%
  - `10632.0`: one_time=63.89%, repeat=36.11%, promo_only=76.67%

## User Behavior Findings

- Overall repeat rate: 80.21%.
- One-time user rate: 19.79%.
- D7 retention among users with full window: 57.14%.
- D30 retention among users with full window: 71.90%.
- Promo-only user rate: 37.51%.

## Next EDA Direction

- Deep dive high-volume campaigns with high one-time and promo-only rates.
- Compare first merchant/use case cohorts against repeat and non-promo repeat behavior.
- Check whether failed transactions concentrate in specific platform/SOF/appID groups.
- Build monthly cohorts if campaign timing is important for D7/D30 comparability.