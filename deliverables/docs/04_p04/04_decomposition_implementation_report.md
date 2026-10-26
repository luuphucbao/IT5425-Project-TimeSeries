# Báo cáo triển khai Phần 4

## 1. Trạng thái bàn giao

- Trạng thái dữ liệu: **COMPLETE**
- Độ phủ: **11/11** chỉ số kỳ vọng
- Chỉ số chưa xử lý: **Không có**
- Nguồn dữ liệu: Gold DuckDB (`data/03_gold/financial_macro.duckdb`)
- Biểu đồ bàn giao: HTML tương tác, dùng chung runtime `plotly.min.js`; pipeline không cam kết PNG tĩnh.

## 2. Độ phủ dữ liệu

| Indicator   | Status    |   Observations | Note               |
|:------------|:----------|---------------:|:-------------------|
| VNINDEX     | PROCESSED |           2499 | daily, period=252  |
| SP500       | PROCESSED |           2515 | daily, period=252  |
| OIL_WTI     | PROCESSED |           2513 | daily, period=252  |
| US10Y       | PROCESSED |           2514 | daily, period=252  |
| DXY         | PROCESSED |           2514 | daily, period=252  |
| USDVND      | PROCESSED |           2607 | daily, period=252  |
| CPI         | PROCESSED |            120 | monthly, period=12 |
| FEDFUNDS    | PROCESSED |            120 | monthly, period=12 |
| INDPRO      | PROCESSED |            120 | monthly, period=12 |
| VN_CPI      | PROCESSED |            120 | monthly, period=12 |
| VN_RATE     | PROCESSED |            120 | monthly, period=12 |

## 3. Kết quả phân rã

| Indicator   | Frequency   |   Period |    N |   STL RMSE |   STL MAE |   STL Max Error |   Residual SD |   Baseline RMSE |   Baseline MAE |
|:------------|:------------|---------:|-----:|-----------:|----------:|----------------:|--------------:|----------------:|---------------:|
| CPI         | monthly     |       12 |  120 |          0 |         0 |       2.842e-14 |      1.47797  |        3.69341  |       2.85904  |
| DXY         | daily       |      252 | 2514 |          0 |         0 |       1.421e-14 |      2.54337  |        3.56911  |       2.7649   |
| FEDFUNDS    | monthly     |       12 |  120 |          0 |         0 |       8.882e-16 |      0.388063 |        1.17153  |       1.01478  |
| INDPRO      | monthly     |       12 |  120 |          0 |         0 |       0         |      2.2802   |        2.68829  |       1.76265  |
| OIL_WTI     | daily       |      252 | 2513 |          0 |         0 |       1.421e-14 |      8.25674  |       13.265    |       9.42971  |
| SP500       | daily       |      252 | 2515 |          0 |         0 |       9.095e-13 |    240.003    |      295.685    |     219.86     |
| US10Y       | daily       |      252 | 2514 |          0 |         0 |       8.882e-16 |      0.295294 |        0.726227 |       0.612106 |
| USDVND      | daily       |      252 | 2607 |          0 |         0 |       3.638e-12 |    267.38     |      438.818    |     355.335    |
| VNINDEX     | daily       |      252 | 2499 |          0 |         0 |       2.274e-13 |    110.899    |      129.395    |      95.5098   |
| VN_CPI      | monthly     |       12 |  120 |          0 |         0 |       1.421e-14 |      0.667833 |        0.753043 |       0.536573 |
| VN_RATE     | monthly     |       12 |  120 |          0 |         0 |       4.441e-16 |      0.441696 |        0.61742  |       0.498437 |

Các cột lỗi STL chỉ kiểm tra đẳng thức tái dựng
`observed = trend + seasonal + residual`; chúng không phải thước đo dự báo.
Baseline RMSE/MAE dùng để so sánh với mô hình xu hướng đa thức bậc hai và biến giả tháng.

## 4. Kết quả Chow Test

Kiểm định dùng AR(1) trên chuỗi lợi suất khi đủ dữ liệu; chỉ dùng `raw_value`
khi không có chuỗi lợi suất phù hợp.

| indicator_key   | event_key               | event_date   | target         |    f_stat |   p_value | significant_05   | significant_01   |
|:----------------|:------------------------|:-------------|:---------------|----------:|----------:|:-----------------|:-----------------|
| CPI             | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return |  4.32936  |  0.015409 | True             | False            |
| CPI             | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return |  4.93891  |  0.008769 | True             | True             |
| DXY             | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  0.394128 |  0.674309 | False            | False            |
| DXY             | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   |  0.130527 |  0.877639 | False            | False            |
| DXY             | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   |  0.263969 |  0.768019 | False            | False            |
| FEDFUNDS        | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return |  1.91321  |  0.152316 | False            | False            |
| FEDFUNDS        | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return |  4.00343  |  0.020877 | True             | False            |
| INDPRO          | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return |  0.453515 |  0.636654 | False            | False            |
| INDPRO          | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return |  0.200922 |  0.818296 | False            | False            |
| OIL_WTI         | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  0.539552 |  0.583077 | False            | False            |
| OIL_WTI         | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   |  0.194821 |  0.822994 | False            | False            |
| OIL_WTI         | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   |  0.144422 |  0.86553  | False            | False            |
| SP500           | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  4.72113  |  0.008984 | True             | True             |
| SP500           | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   |  9.58686  |  7.1e-05  | True             | True             |
| SP500           | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   |  4.74364  |  0.008785 | True             | True             |
| US10Y           | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  5.53075  |  0.004012 | True             | True             |
| US10Y           | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   |  0.203833 |  0.815612 | False            | False            |
| US10Y           | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   |  0.098095 |  0.906567 | False            | False            |
| USDVND          | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  2.96964  |  0.051496 | False            | False            |
| USDVND          | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 25.5327   |  0        | True             | True             |
| USDVND          | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 24.2942   |  0        | True             | True             |
| VNINDEX         | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   |  0.062457 |  0.939455 | False            | False            |
| VNINDEX         | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   |  0.985895 |  0.373251 | False            | False            |
| VNINDEX         | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   |  0.727264 |  0.483332 | False            | False            |
| VN_CPI          | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return |  0.691921 |  0.502704 | False            | False            |
| VN_CPI          | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return |  0.465806 |  0.628818 | False            | False            |
| VN_RATE         | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return |  0.576733 |  0.563361 | False            | False            |
| VN_RATE         | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return |  6.02617  |  0.003252 | True             | True             |

## 5. Giới hạn sử dụng

- STL toàn mẫu chỉ dùng cho mô tả; không đưa trực tiếp các thành phần vào dự báo ngoài mẫu vì có look-ahead bias.
- Chow Test AR(1) là kiểm định điểm gãy tại các mốc đã biết, không phải thuật toán tự phát hiện mọi điểm gãy.
- Trạng thái chỉ đạt `COMPLETE` khi cả 11 chỉ số kỳ vọng có dữ liệu Gold và sinh đủ artifact.
