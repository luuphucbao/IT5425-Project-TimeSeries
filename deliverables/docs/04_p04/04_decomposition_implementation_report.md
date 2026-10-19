# Báo cáo triển khai Phần 4

## 1. Trạng thái bàn giao

- Trạng thái dữ liệu: **COMPLETE**
- Độ phủ: **8/8** chỉ số kỳ vọng
- Chỉ số chưa xử lý: **Không có**
- Nguồn dữ liệu: Gold DuckDB (`data/03_gold/financial_macro.duckdb`)
- Biểu đồ pipeline: HTML tương tác, dùng chung runtime `plotly.min.js`.
- Ảnh PNG 300 DPI cho bản in được xuất riêng bằng `export_report.py` từ kết quả đã lưu.

## 2. Độ phủ dữ liệu

| Indicator   | Status    |   Observations | Note               |
|:------------|:----------|---------------:|:-------------------|
| VNINDEX     | PROCESSED |           2499 | daily, period=252  |
| SP500       | PROCESSED |           2515 | daily, period=252  |
| OIL_WTI     | PROCESSED |           2512 | daily, period=252  |
| US10Y       | PROCESSED |           2514 | daily, period=252  |
| DXY         | PROCESSED |           2514 | daily, period=252  |
| CPI         | PROCESSED |            120 | monthly, period=12 |
| FEDFUNDS    | PROCESSED |            120 | monthly, period=12 |
| INDPRO      | PROCESSED |            120 | monthly, period=12 |

## 3. Kết quả phân rã

| Indicator   | Frequency   |   Period |    N |   STL RMSE |   STL MAE |   STL Max Error |   Residual SD |   Baseline RMSE |   Baseline MAE |
|:------------|:------------|---------:|-----:|-----------:|----------:|----------------:|--------------:|----------------:|---------------:|
| CPI         | monthly     |       12 |  120 |          0 |         0 |       0         |      1.47797  |        3.69341  |       2.85904  |
| DXY         | daily       |      252 | 2514 |          0 |         0 |       1.421e-14 |      2.54337  |        3.56911  |       2.7649   |
| FEDFUNDS    | monthly     |       12 |  120 |          0 |         0 |       4.441e-16 |      0.388063 |        1.17153  |       1.01478  |
| INDPRO      | monthly     |       12 |  120 |          0 |         0 |       0         |      2.2802   |        2.68829  |       1.76265  |
| OIL_WTI     | daily       |      252 | 2512 |          0 |         0 |       1.421e-14 |      8.20763  |       13.2083   |       9.40323  |
| SP500       | daily       |      252 | 2515 |          0 |         0 |       9.095e-13 |    240.003    |      295.685    |     219.86     |
| US10Y       | daily       |      252 | 2514 |          0 |         0 |       8.882e-16 |      0.295294 |        0.726227 |       0.612106 |
| VNINDEX     | daily       |      252 | 2499 |          0 |         0 |       2.274e-13 |    110.899    |      129.395    |      95.5098   |

Các cột lỗi STL chỉ kiểm tra đẳng thức tái dựng
`observed = trend + seasonal + residual`; chúng không phải thước đo dự báo.
Baseline RMSE/MAE đo sai lệch khớp trong mẫu của mô hình xu hướng đa thức bậc hai
và biến giả mùa vụ. Không so trực tiếp với lỗi tái dựng STL để khẳng định chất lượng
dự báo; các chỉ số có đơn vị khác nhau cũng không được xếp hạng bằng RMSE tuyệt đối.

## 4. Kết quả Chow Test

Kiểm định dùng AR(1) trên chuỗi lợi suất khi đủ dữ liệu; chỉ dùng `raw_value`
khi không có chuỗi lợi suất phù hợp.

| indicator_key   | event_key               | event_date   | target         |   f_stat |   p_value | significant_05   | significant_01   |
|:----------------|:------------------------|:-------------|:---------------|---------:|----------:|:-----------------|:-----------------|
| CPI             | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return | 4.32936  |  0.015409 | True             | False            |
| CPI             | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return | 4.93891  |  0.008769 | True             | True             |
| DXY             | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   | 0.394128 |  0.674309 | False            | False            |
| DXY             | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 0.130527 |  0.877639 | False            | False            |
| DXY             | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 0.263969 |  0.768019 | False            | False            |
| FEDFUNDS        | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return | 1.91321  |  0.152316 | False            | False            |
| FEDFUNDS        | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return | 4.00343  |  0.020877 | True             | False            |
| INDPRO          | EVT_COVID19_CRASH       | 2020-03-11   | monthly_return | 0.453515 |  0.636654 | False            | False            |
| INDPRO          | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | monthly_return | 0.200922 |  0.818296 | False            | False            |
| OIL_WTI         | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   | 1.18749  |  0.305156 | False            | False            |
| OIL_WTI         | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 1.04173  |  0.352996 | False            | False            |
| OIL_WTI         | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 0.968438 |  0.379818 | False            | False            |
| SP500           | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   | 4.72113  |  0.008984 | True             | True             |
| SP500           | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 9.58686  |  7.1e-05  | True             | True             |
| SP500           | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 4.74364  |  0.008785 | True             | True             |
| US10Y           | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   | 5.53075  |  0.004012 | True             | True             |
| US10Y           | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 0.203833 |  0.815612 | False            | False            |
| US10Y           | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 0.098095 |  0.906567 | False            | False            |
| VNINDEX         | EVT_COVID19_CRASH       | 2020-03-11   | daily_return   | 0.062457 |  0.939455 | False            | False            |
| VNINDEX         | EVT_FED_RATE_HIKE_2022  | 2022-03-16   | daily_return   | 0.985895 |  0.373251 | False            | False            |
| VNINDEX         | EVT_VN_BOND_CRUNCH_2022 | 2022-10-06   | daily_return   | 0.727264 |  0.483332 | False            | False            |

## 5. Giới hạn sử dụng

- STL toàn mẫu chỉ dùng cho mô tả; không đưa trực tiếp các thành phần vào dự báo ngoài mẫu vì có look-ahead bias.
- Chow Test AR(1) là kiểm định điểm gãy tại các mốc đã biết, không phải thuật toán tự phát hiện mọi điểm gãy.
- Trạng thái chỉ đạt `COMPLETE` khi cả 8 chỉ số kỳ vọng có dữ liệu Gold và sinh đủ artifact.

## 6. Phạm vi và nguồn gốc phương pháp

- STL chạy trên `raw_value` của từng chỉ số; Phần 3 và Phần 4 đọc Gold song song.
  Không yêu cầu lấy `stationary_value` làm đầu vào STL.
- Ngày: `period=252`, robust=True; tháng: `period=12`, robust=True.
  Các cửa sổ làm trơn khác dùng mặc định statsmodels; 252 phiên chỉ xấp xỉ một năm.
- Baseline chuẩn hóa thời gian về [-1, 1], đa thức bậc hai; dùng 11 biến giả tháng
  cho ngày và 11 biến giả vị trí chu kỳ cho dữ liệu tháng.
- Chow dùng mô hình AR(1), tối thiểu 30 cặp quan sát mỗi phía sau khi tạo lag.
  Chuỗi tháng tại mốc 06/10/2022 có đoạn sau ngắn nên không mặc định có 24 phép thử.
- P-value chưa hiệu chỉnh đa kiểm định hoặc phương sai thay đổi. P lớn không
  chứng minh không có tác động; chưa đủ bằng chứng để kết luận VNINDEX phản ứng trễ.
- Seasonal adjustment không bảo đảm tính dừng hoặc loại bỏ look-ahead của STL toàn mẫu.

## 7. Tái tạo và bàn giao báo cáo

```bash
# Read persisted results via DataLoader, without changing Gold or running STL.
python src/04_decomposition/export_report.py

# Recompute Phase 4 only when the team needs refreshed analytical results.
python src/04_decomposition/main.py
```

Không chạy lại crawler hoặc làm sạch dữ liệu để viết báo cáo. Nhận bộ Gold chuẩn
của nhóm; snapshot cục bộ cần được đối chiếu với snapshot nghiệm thu của nhóm.

- Hướng dẫn tiêu thụ và schema: [README.md](README.md).
- Chương học thuật (sinh từ `src/04_decomposition/report_chapter.tex`):
  `deliverables/chapters/04_decomposition.tex`.
- Ảnh bản in: `deliverables/figures/04_decomposition/report/`.
- Bằng chứng snapshot và chỉ số tái tính: `report_evidence.json` khi chạy công cụ
  xuất báo cáo; hash phản ánh CSDL đầu vào, không phải chứng chỉ chính thức của nhóm.
- Bốn góc nhìn HTML: STL 4 hàng, mùa vụ theo tháng, chu kỳ từng năm và xu thế/sự kiện.
  Cycle plot hiện không có dải tin cậy; bốn HTML chưa phải Linked Views liên thông.

## 8. Kiểm chứng phương pháp

Đối chiếu API [STL của statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.tsa.seasonal.STL.html),
[công thức Chow của Stata](https://www.stata.com/support/faqs/statistics/computing-chow-statistic/)
và [bố cục nhiều ô của Wilke](https://clauswilke.com/dataviz/multi-panel-figures.html).
Log test riêng phải ghi rõ pass/skip; trạng thái COMPLETE ở đây là độ phủ xử lý,
không thay thế kiểm tra biên dịch PDF hoặc nghiệm thu dự báo.
