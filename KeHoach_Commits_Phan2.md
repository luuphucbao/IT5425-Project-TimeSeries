# KẾ HOẠCH CHI TIẾT CÁC COMMIT HOÀN THIỆN MẢNG CHUYÊN MÔN 2 (PHẦN 2 — DATA GOVERNANCE, AUTOMATED QUALITY PROFILING & METADATA CATALOG)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Phân hệ:** Phần 2 — Quản trị Dữ liệu, Kiểm định Chất lượng Tự động (Pandera Contracts) & Quản lý Siêu dữ liệu (Metadata Catalog & Rolling Hampel Filter)  
> **Người phụ trách:** Nguyễn Thành Long (MSSV: 20235142 — Thành viên 2)  
> **Nhánh phát triển đề xuất:** `feature/p02-data-governance-v2` (hoặc commit trực tiếp theo chuỗi nguyên tử vào nhánh làm việc)

---

## 1. ĐÁNH GIÁ HIỆN TRẠNG & KHOẢNG TRỐNG KỸ THUẬT (GAP ANALYSIS)

Đối chiếu giữa bản đặc tả trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) (Mục Phần 2, dòng 215, 366, 437–462) và hiện trạng mã nguồn tại [`src/02_data_governance/`](src/02_data_governance/) sau khi Phần 1 đã nâng cấp tầng Silver/Gold lên **11 chỉ số + 5 cổ phiếu Bluechips**, tình trạng của **Mảng chuyên môn 2** như sau:

### 1.1. Những hạng mục đã có sẵn (Baseline hiện tại)
1. **Khung Hợp đồng Dữ liệu Pandera phiên bản cũ (`schemas.py`):** Đã định nghĩa 6 schema (`MarketSeriesCleanSchema`, `AlignedMarketDailySchema`, `MacroMonthlySchema`, `FactTimeseriesSchema`, `DecompositionSchema`, `ChowTestSchema`) với `strict=True`, nhưng mới chỉ hỗ trợ **8 chỉ số ban đầu** (chưa có `USDVND`, `VN_CPI`, `VN_RATE`, cờ ngày giao dịch, cờ ngoại lai và bảng `fact_vn_bluechips`).
2. **Bộ lọc Ngoại lai Động (`outlier_detector.py`):** Đã cài đặt thuật toán **Rolling Hampel Filter** (Rolling Median $\tilde{x}_t$ và $\text{MAD}_t \times 1.4826$) đối chiếu với **Moving Z-score**, nhưng mới quét 5 chuỗi thị trường cũ và chưa đồng bộ với cơ chế cắt ngưỡng sàn dương (`Flooring = +0.01 USD`) của giá dầu WTI ngày `2020-04-20`.
3. **Script Kiểm toán & Trực quan hóa (`quality_check.py`, `visualize_data_health.py`):** Đã có khung xuất chứng nhận `data_health_report.json` / `.md` và 3 nhóm biểu đồ 300 DPI (`missing_matrix.png`, `return_distribution_yearly.png`, `hampel_*.png`), nhưng đang giới hạn ở 8 đối tượng kiểm toán cũ.
4. **Hiện trạng chạy kiểm thử `pytest tests/test_data_governance.py -v`:** Hiện đang **FAIL 5/13 tests** do tầng Silver và Gold đã được Phần 1 mở rộng cấu trúc cột và danh mục chỉ số, làm kích hoạt lỗi `SchemaErrors` (`strict=True`) của Pandera.

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)
| Mã Gap | Hạng mục kỹ thuật trong `KeHoach_BTL_IT5425_Nhom7.tex` | Hiện trạng trong Codebase (`src/02_data_governance/`) | Tác động nếu không xử lý |
|:---:|:---|:---|:---|
| **G1** | Mở rộng `AlignedMarketDailySchema` và `MarketSeriesCleanSchema` cho kênh tỷ giá `USDVND`, cờ lịch giao dịch & sàn dương WTI | `AlignedMarketDailySchema` (`strict=True`) thiếu cột `USDVND_close`, `USDVND_log_return`, `is_trading_day_vn`, `is_trading_day_us`; `MarketSeriesCleanSchema` và `AlignedMarketDailySchema` đặt ngưỡng `log_return` cứng `[-0.75, 0.75]` nên bị **FAIL** tại phiên `2020-04-20` và `2020-04-21` của `OIL_WTI` sau khi cắt sàn dương `+0.01 USD` ($\ln(0.01/18.27) = -7.51$). | `test_market_individual_series_schema[OIL_WTI]` và `test_calendar_aligned_market_daily_schema` bị **FAIL**; hợp đồng dữ liệu từ chối tệp `market_daily.parquet` mới của Phần 1. |
| **G2** | Mở rộng `MacroMonthlySchema` cho biến vĩ mô nội địa (`VN_CPI`, `VN_RATE`) | `MacroMonthlySchema` (`strict=True`) chỉ khai báo 3 biến Mỹ (`cpi`, `indpro`, `fedfunds`), thiếu 5 cột mới trong `macro_monthly.parquet`: `vn_cpi`, `vn_rate`, `vn_cpi_yoy`, `vn_cpi_mom`, `vn_rate_diff`. | `test_macro_monthly_schema` bị **FAIL** với lỗi `column 'vn_cpi' not in DataFrameSchema`. |
| **G3** | Mở rộng `FactTimeseriesSchema`, `DecompositionSchema`, `ChowTestSchema` lên 11 chỉ số & Bổ sung mới `BluechipsSchema` | `Check.isin` mới chỉ chấp nhận 8 chỉ số; `FactTimeseriesSchema` (`strict=True`) thiếu cột `outlier_flag` (`pa.Bool`); chưa có `BluechipsSchema` để kiểm định `vn_bluechips_daily.parquet` và bảng `fact_vn_bluechips` (5 mã `VCB, FPT, HPG, VIC, MWG`). | `test_gold_fact_timeseries_schema` bị **FAIL**; bảng `fact_vn_bluechips` (12.911 dòng) không có hợp đồng kiểm định chất lượng bảo vệ. |
| **G4** | Kiểm chứng điểm dị biệt giá dầu WTI âm ngày `2020-04-20` & Quét ngoại lai trên 6 chuỗi Daily + 5 mã Bluechips | `outlier_detector.py` mới quét 5 chuỗi cũ (thiếu `USDVND` và rổ `VN_BLUECHIPS`); chưa đối chiếu cờ `outlier_flag` kỹ thuật ngày `2020-04-20` (giá âm cắt sàn `+0.01 USD`) với cờ `OutlierFlag` thống kê của Rolling Hampel Filter. | `test_rolling_hampel_outlier_detection` bị **FAIL** (do trước kia ngày `2020-04-20` bị xóa nên cú sốc rơi vào `2020-04-21`, nay ngày `2020-04-20` được bảo toàn với `log_return = -7.51` còn `2020-04-21` là nhịp hồi kỹ thuật `+6.91`). |
| **G5** | Nâng cấp hệ thống Kiểm toán Tự động (`quality_check.py`) & Chứng nhận `data_health_report.json` / `.md` | `DataQualityAuditor` mới kiểm tra 8 đối tượng (5 chuỗi lẻ, `market_daily`, `macro_monthly`, `fact_timeseries`); chưa kiểm toán `USDVND_clean.parquet`, `vn_bluechips_daily.parquet`, bảng `fact_vn_bluechips` và toàn vẹn khóa ngoại mở rộng. | Biên bản nghiệm thu `data_health_report.json` bị lỗi thời, không phản ánh đúng 11 chỉ số và 5 cổ phiếu trụ cột của Lakehouse. |
| **G6** | Nâng cấp Dashboard Trực quan hóa Sức khỏe Dữ liệu (`visualize_data_health.py`) 300 DPI | `plot_missing_data_matrix` mới vẽ 5 chuỗi (thiếu `USDVND` và minh họa kỳ nghỉ Tết Nguyên Đán qua cờ `is_trading_day_vn`); `plot_hampel_bounds` chú thích ngày cú sốc WTI cũ (`2020-04-21`) và chưa xuất biểu đồ cho `USDVND`. | Biểu đồ minh chứng trong Chương 2 báo cáo chưa đồng bộ với tập dữ liệu 16 chuỗi và xử lý WTI Flooring mới. |
| **G7** | Cập nhật Từ điển Dữ liệu (`data_dictionary.md`), Bộ Unit Tests (`test_data_governance.py`) & Tài liệu bàn giao P02 | `data_dictionary.md` và `deliverables/docs/02_p02/README.md` vẫn ghi 8 chỉ số và 12.914 dòng; `test_data_governance.py` chưa có test cho `BluechipsSchema`, `USDVND`, biến vĩ mô Việt Nam và WTI Flooring ngày `2020-04-20`. | Không đạt 100% test pass khi chạy `pytest` và thiếu tài liệu Data Catalog đầy đủ cho các phần 3, 4, 5, 6, 7, 8. |

---

## 2. LỘ TRÌNH 6 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Mỗi commit dưới đây được thiết kế theo chuẩn **Conventional Commits** với **message tiếng Việt không dấu**, độc lập, rõ ràng và có bước kiểm thử xác nhận ngay sau khi thực hiện:

```
Commit 1: feat(p02): mo rong hop dong du lieu pandera cho 11 chi so, co lich giao dich, san duong wti va bang bluechips
   │
   ▼
Commit 2: feat(p02): nang cap bo phat hien ngoai lai rolling hampel cho 6 chuoi daily, bluechips va cu soc wti 2020-04-20
   │
   ▼
Commit 3: feat(p02): nang cap he thong kiem toan chat luong tu dong va xuat chung chi data health cho 16 nguon du lieu
   │
   ▼
Commit 4: feat(p02): cap nhat bo bieu do truc quan hoa suc khoe du lieu va hampel bounds chuan 300 dpi
   │
   ▼
Commit 5: test(p02): mo rong bo unit test kiem dinh pandera schemas, wti flooring, bluechips va hampel filter
   │
   ▼
Commit 6: docs(p02): cap nhat tu dien du lieu data dictionary, tai lieu ban giao p02 va bao cao latex muc 2.2
```

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Mở rộng Hợp đồng Dữ liệu Pandera (`schemas.py`) cho 11 Chỉ số & Rổ Bluechips
- **Commit Message:**
  ```text
  feat(p02): mo rong hop dong du lieu pandera cho 11 chi so, co lich giao dich, san duong wti va bang bluechips
  ```
- **Các tệp thay đổi:**
  - [`src/02_data_governance/schemas.py`](src/02_data_governance/schemas.py)
- **Nội dung công việc chi tiết:**
  1. **Định nghĩa hằng số danh mục chuẩn**:
     - `VALID_INDICATORS_11 = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND", "CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"]`
     - `VALID_BLUECHIPS_5 = ["VCB", "FPT", "HPG", "VIC", "MWG"]`
     - `VALID_SECTORS_5 = ["Banking", "Technology", "Steel & Industrials", "Real Estate", "Retail & Consumer"]`
  2. **Cập nhật `MarketSeriesCleanSchema`**:
     - Bổ sung cột tùy chọn `outlier_flag`: `Column(pa.Bool, nullable=True, required=False, coerce=True)`.
     - Cập nhật kiểm tra miền `log_return`: Kiểm tra thông minh theo ngữ cảnh — với các phiên thông thường (`outlier_flag == False` hoặc không có cờ), `log_return` nằm trong `[-0.75, 0.75]`; đối với phiên kích hoạt cắt sàn dương kỹ thuật (`outlier_flag == True` ngày `2020-04-20` và phiên hồi phục liền kề `2020-04-21` của `OIL_WTI`), cho phép biên độ kỹ thuật `[-8.0, 8.0]` đồng thời đảm bảo `close >= 0.01 > 0` và tuyệt đối không chứa `NaN`/`±inf`.
  3. **Cập nhật `AlignedMarketDailySchema` (`strict=True`)**:
     - Bổ sung `USDVND_close`: `Column(pa.Float64, nullable=False, checks=[Check.in_range(15000.0, 35000.0)])`.
     - Bổ sung `USDVND_log_return`: `Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.10, 0.10)])`.
     - Mở rộng `OIL_WTI_log_return` (`Check.in_range(-8.0, 8.0)`) để tương thích với bước Flooring `+0.01 USD` ngày `2020-04-20`.
     - Bổ sung 2 cột cờ lịch giao dịch mới:
       - `is_trading_day_vn`: `Column(pa.Bool, nullable=False)`
       - `is_trading_day_us`: `Column(pa.Bool, nullable=False)`
  4. **Cập nhật `MacroMonthlySchema` (`strict=True`)**:
     - Bổ sung 5 cột vĩ mô nội địa Việt Nam:
       - `vn_cpi`: `Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 300.0)])`
       - `vn_rate`: `Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)])`
       - `vn_cpi_yoy`: `Column(pa.Float64, nullable=True, checks=[Check.in_range(-10.0, 30.0)])`
       - `vn_cpi_mom`: `Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 10.0)])`
       - `vn_rate_diff`: `Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 5.0)])`
  5. **Cập nhật `FactTimeseriesSchema`, `DecompositionSchema`, `ChowTestSchema` (`strict=True`)**:
     - Mở rộng `Check.isin(VALID_INDICATORS_11)` cho trường `indicator_key` ở cả 3 schema.
     - Trong `FactTimeseriesSchema`: Bổ sung cột `outlier_flag`: `Column(pa.Bool, nullable=True, required=False, coerce=True)`.
  6. **Bổ sung mới `BluechipsSchema` (`strict=True`)**:
     - Kiểm định cả tệp `vn_bluechips_daily.parquet` (tầng Silver) và bảng `fact_vn_bluechips` (tầng Gold):
       - Kiểm tra `ticker` thuộc `VALID_BLUECHIPS_5`, `sector_name` thuộc `VALID_SECTORS_5`.
       - Kiểm tra `open, high, low, close > 0`, `high >= low`, `volume >= 0`, `log_return` trong `[-0.35, 0.35]`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy lệnh kiểm tra nhanh xác nhận toàn bộ các bảng Silver & Gold vượt qua `validate(lazy=True)` của 7 schemas trong `schemas.py` mà không phát sinh bất kỳ lỗi `SchemaError` nào.

---

### 🔹 Commit 2: Nâng cấp Bộ Phát hiện Ngoại lai Động (`outlier_detector.py`) cho 6 Chuỗi Thị trường, Rổ Bluechips & Cú sốc WTI 20/04/2020
- **Commit Message:**
  ```text
  feat(p02): nang cap bo phat hien ngoai lai rolling hampel cho 6 chuoi daily, bluechips va cu soc wti 2020-04-20
  ```
- **Các tệp thay đổi:**
  - [`src/02_data_governance/outlier_detector.py`](src/02_data_governance/outlier_detector.py)
- **Nội dung công việc chi tiết:**
  1. **Mở rộng phạm vi quét ngoại lai (`audit_all_market_outliers`)**:
     - Nâng danh sách `symbols = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]` (đủ 6 chuỗi thị trường & tỷ giá tần suất ngày).
     - Bổ sung hàm `audit_bluechips_outliers(silver_dir=SILVER_DIR)` quét ngoại lai bằng Rolling Hampel Filter trên từng cổ phiếu thuộc rổ `VN_BLUECHIPS` (`VCB, FPT, HPG, VIC, MWG`).
  2. **Đồng bộ hóa phân loại cú sốc & kiểm chứng điểm dị biệt giá dầu WTI âm ngày `2020-04-20`**:
     - Cập nhật `classify_anomaly_reason(date, symbol, return_val)` để nhận diện thêm các đợt biến động tỷ giá `USDVND` (như giai đoạn NHNN điều chỉnh biên độ tỷ giá quý 4/2022) và phân biệt rõ:
       - **Technical Flooring & Economic Shock (`2020-04-20` trên `OIL_WTI`)**: Giá hợp đồng tương lai WTI tháng 5/2020 rơi xuống `-37.63 USD/thùng`, đã được Phần 1 cắt ngưỡng sàn dương kỹ thuật `+0.01 USD` (`outlier_flag = True`) và đồng thời bị Rolling Hampel Filter bắt giữ (`OutlierFlag = 1`).
       - **Pure Economic Shocks**: Các cú sốc thị trường thực tế (COVID-19 tháng 03/2020, xung đột Nga–Ukraine tháng 03/2022, Fed tăng lãi suất 2022) được bảo toàn nguyên vẹn biên độ cho kiểm định Chow test (Phần 4) và mô hình VAR (Phần 5).
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/02_data_governance/outlier_detector.py` in báo cáo chi tiết cho cả 6 chuỗi thị trường ngày và 5 mã Bluechips, xác nhận ngày `2020-04-20` của `OIL_WTI` có `OutlierFlag == 1` và `outlier_flag == True`.

---

### 🔹 Commit 3: Nâng cấp Hệ thống Kiểm toán Chất lượng Tự động (`quality_check.py`) & Xuất Chứng nhận Data Health Mở rộng
- **Commit Message:**
  ```text
  feat(p02): nang cap he thong kiem toan chat luong tu dong va xuat chung chi data health cho 16 nguon du lieu
  ```
- **Các tệp thay đổi:**
  - [`src/02_data_governance/quality_check.py`](src/02_data_governance/quality_check.py)
  - [`deliverables/docs/02_p02/data_health_report.json`](deliverables/docs/02_p02/data_health_report.json)
  - [`deliverables/docs/02_p02/data_health_report.md`](deliverables/docs/02_p02/data_health_report.md)
- **Nội dung công việc chi tiết:**
  1. **Mở rộng `DataQualityAuditor` trong `quality_check.py` lên 5 bước kiểm toán toàn diện (11 đối tượng đích)**:
     - `[1/5] validate_market_individual()`: Kiểm định 6 tệp `{KEY}_clean.parquet` (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`) qua `MarketSeriesCleanSchema`.
     - `[2/5] validate_aligned_daily()`: Kiểm định `market_daily.parquet` (6 chỉ số đồng bộ lịch + 2 cột cờ `is_trading_day_vn`, `is_trading_day_us`) qua `AlignedMarketDailySchema`.
     - `[3/5] validate_macro_monthly()`: Kiểm định `macro_monthly.parquet` (5 chỉ số vĩ mô Mỹ & Việt Nam: `cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate`) qua `MacroMonthlySchema`.
     - `[4/5] validate_bluechips_daily()`: Kiểm định `vn_bluechips_daily.parquet` (5 cổ phiếu `VCB, FPT, HPG, VIC, MWG` — 12.911 dòng) qua `BluechipsSchema`.
     - `[5/5] validate_gold_lakehouse()`: Kiểm định bảng `fact_timeseries` (11 chỉ số — 15.762 dòng) qua `FactTimeseriesSchema`, bảng `fact_vn_bluechips` (12.911 dòng) qua `BluechipsSchema`, và kiểm tra 0 khóa ngoại mồ côi (`orphaned_dates == 0`, `orphaned_indicators == 0`).
  2. **Xuất mới biên bản nghiệm thu `data_health_report.json` và `data_health_report.md`**:
     - Ghi nhận trạng thái `"status": "VALIDATED"`, `"total_targets": 11`, `"passed_targets": 11`, `"failed_targets": 0`, kèm thống kê chi tiết về xử lý WTI Flooring ngày `2020-04-20` và cờ lịch giao dịch Tết Nguyên Đán.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/02_data_governance/quality_check.py` đạt **11/11 targets PASSED (100% VALIDATED)** và cập nhật thành công 2 tệp báo cáo JSON/MD.

---

### 🔹 Commit 4: Cập nhật Bộ Biểu đồ Trực quan hóa Sức khỏe Dữ liệu (`visualize_data_health.py`) Chuẩn 300 DPI
- **Commit Message:**
  ```text
  feat(p02): cap nhat bo bieu do truc quan hoa suc khoe du lieu va hampel bounds chuan 300 dpi
  ```
- **Các tệp thay đổi:**
  - [`src/02_data_governance/visualize_data_health.py`](src/02_data_governance/visualize_data_health.py)
  - [`deliverables/figures/02_data_governance/missing_matrix.png`](deliverables/figures/02_data_governance/missing_matrix.png)
  - [`deliverables/figures/02_data_governance/return_distribution_yearly.png`](deliverables/figures/02_data_governance/return_distribution_yearly.png)
  - [`deliverables/figures/02_data_governance/hampel_oil_wti.png`](deliverables/figures/02_data_governance/hampel_oil_wti.png)
  - [`deliverables/figures/02_data_governance/hampel_vnindex.png`](deliverables/figures/02_data_governance/hampel_vnindex.png)
  - [`deliverables/figures/02_data_governance/hampel_sp500.png`](deliverables/figures/02_data_governance/hampel_sp500.png)
  - `deliverables/figures/02_data_governance/hampel_usdvnd.png`
- **Nội dung công việc chi tiết:**
  1. **Nâng cấp `plot_missing_data_matrix`**:
     - Mở rộng ma trận khuyết thiếu lên đủ **6 chuỗi thị trường ngày** (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`), thể hiện rõ sự lệch lịch giao dịch HOSE (nghỉ Tết Nguyên Đán) và NYSE trước khi Forward-fill và trạng thái `0.00% Null` sau khi đồng bộ kèm cờ `is_trading_day_vn`.
  2. **Nâng cấp `plot_hampel_bounds`**:
     - Trên biểu đồ `hampel_oil_wti.png`, cập nhật chú thích mũi tên chỉ đúng vào phiên lịch sử `2020-04-20` (WTI Negative Price Crash — Floored at `$0.01`) và hiển thị rõ dải băng trượt $\tilde{x}_t \pm 3\text{ MAD}_t$ kháng nhiễu (không bị phình rộng nhân tạo như Z-score).
     - Xuất bổ sung biểu đồ `hampel_usdvnd.png` để minh họa phát hiện các đợt điều chỉnh tỷ giá USD/VND.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/02_data_governance/visualize_data_health.py` sinh đầy đủ các tệp ảnh PNG 300 DPI sắc nét trong `deliverables/figures/02_data_governance/`.

---

### 🔹 Commit 5: Mở rộng Bộ Kiểm thử Tự động (`tests/test_data_governance.py`)
- **Commit Message:**
  ```text
  test(p02): mo rong bo unit test kiem dinh pandera schemas, wti flooring, bluechips va hampel filter
  ```
- **Các tệp thay đổi:**
  - [`tests/test_data_governance.py`](tests/test_data_governance.py)
- **Nội dung công việc chi tiết:**
  1. Cập nhật các ca kiểm thử hiện có theo quy mô Lakehouse mới:
     - `@pytest.mark.parametrize("symbol", ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"])`: Kiểm tra đủ 6 chuỗi thị trường riêng lẻ.
     - `test_calendar_aligned_market_daily_schema`: Kiểm tra `len(close_cols) == 6`, sự tồn tại và tính hợp lệ của `is_trading_day_vn`, `is_trading_day_us` qua `AlignedMarketDailySchema`.
     - `test_macro_monthly_schema`: Kiểm tra đủ 5 biến vĩ mô gốc (`cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate`) và các biến phái sinh qua `MacroMonthlySchema`.
     - `test_gold_fact_timeseries_schema`: Kiểm tra đủ 11 chỉ số (`len(df_fact) == 15762`) và cột `outlier_flag` qua `FactTimeseriesSchema`.
     - `test_rolling_hampel_outlier_detection`: Kiểm tra chính xác phiên `2020-04-20` của `OIL_WTI` có `close == 0.01`, `outlier_flag == True`, `OutlierFlag == 1` và `log_return < -0.5`.
     - `test_data_health_visualizations_and_json_report`: Kiểm tra `data["summary"]["passed_targets"] == 11` và đủ các biểu đồ 300 DPI.
  2. Bổ sung **2 ca kiểm thử mới**:
     - `test_bluechips_silver_and_gold_schema`: Kiểm định cả `vn_bluechips_daily.parquet` và bảng `fact_vn_bluechips` trong DuckDB bằng `BluechipsSchema` (`strict=True`), xác nhận đủ 5 mã `VCB, FPT, HPG, VIC, MWG` và 0 giá trị âm/Null.
     - `test_wti_flooring_governance_contract`: Kiểm chứng phối hợp giữa Phần 1 và Phần 2 tại ngày `2020-04-20` (vượt qua kiểm định miền giá dương `close > 0`, không sinh `NaN` ở `log_return`, và kích hoạt đồng thời cờ `outlier_flag` trong DuckDB cùng `OutlierFlag` của Hampel Filter).
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `pytest tests/test_data_governance.py -v` đạt **16/16 tests PASSED (100%)**.
  - Chạy kết hợp `pytest tests/test_data_engineering.py tests/test_data_governance.py -v` đạt **100% PASSED**.

---

### 🔹 Commit 6: Cập nhật Từ điển Dữ liệu (`data_dictionary.md`), Tài liệu Bàn giao P02 & Báo cáo LaTeX
- **Commit Message:**
  ```text
  docs(p02): cap nhat tu dien du lieu data dictionary, tai lieu ban giao p02 va bao cao latex muc 2.2
  ```
- **Các tệp thay đổi:**
  - [`src/02_data_governance/data_dictionary.md`](src/02_data_governance/data_dictionary.md)
  - [`deliverables/docs/02_p02/README.md`](deliverables/docs/02_p02/README.md)
  - [`deliverables/docs/02_p02/data_structure_report.tex`](deliverables/docs/02_p02/data_structure_report.tex)
- **Nội dung công việc chi tiết:**
  1. **Trong `src/02_data_governance/data_dictionary.md`**:
     - Cập nhật sơ đồ Mermaid Data Lineage từ 5 nguồn dữ liệu gốc (`vnstock`, `yfinance`, `FRED`, `GSO/IMF`, `SBV/IMF`) $\to$ 16 tệp CSV Bronze $\to$ 10 tệp Parquet Silver & 110 phân vùng Hive $\to$ 5 bảng Star Schema DuckDB Gold (`dim_date`, `dim_indicator`, `dim_events`, `fact_timeseries`, `fact_vn_bluechips`) $\to$ Cổng kiểm định Pandera (7 Schemas).
     - Mở rộng Bảng Danh mục Chỉ số lên **11 chỉ số vĩ mô – thị trường** (bổ sung `USDVND`, `VN_CPI`, `VN_RATE` kèm `release_lag_days`) và **Bảng Danh mục 5 cổ phiếu Bluechips đại diện ngành**.
     - Cập nhật Từ điển Trường dữ liệu (Field Dictionary) cho các cột mới (`is_trading_day_vn`, `is_trading_day_us`, `outlier_flag`, `release_lag_days`, `fact_vn_bluechips`) và bảng kết quả kiểm toán thực tế 11/11 đối tượng.
  2. **Trong `deliverables/docs/02_p02/README.md` và `data_structure_report.tex`**:
     - Đồng bộ hóa số liệu kiểm toán (11 chỉ số, 15.762 dòng `fact_timeseries`, 12.911 dòng `fact_vn_bluechips`, 7 Pandera Schemas, 16/16 unit tests passed) và hướng dẫn sử dụng `BluechipsSchema`.
- **Tiêu chí nghiệm thu (Verification):**
  - Kiểm tra toàn bộ liên kết và bảng biểu trong `data_dictionary.md`, `deliverables/docs/02_p02/README.md` chính xác 100% với trạng thái thực tế của CSDL DuckDB.

---

## 4. BẢNG TỔNG HỢP LỘ TRÌNH THỰC THI NHANH

| Thứ tự | Mã Commit (Tiếng Việt Không Dấu) | Tệp tác động chính | Lệnh kiểm tra nhanh (Verification Command) |
|:---:|:---|:---|:---|
| **1** | `feat(p02): mo rong hop dong du lieu pandera cho 11 chi so, co lich giao dich, san duong wti va bang bluechips` | `src/02_data_governance/schemas.py` | `python -c "import src.02_data_governance.schemas"` |
| **2** | `feat(p02): nang cap bo phat hien ngoai lai rolling hampel cho 6 chuoi daily, bluechips va cu soc wti 2020-04-20` | `src/02_data_governance/outlier_detector.py` | `python src/02_data_governance/outlier_detector.py` |
| **3** | `feat(p02): nang cap he thong kiem toan chat luong tu dong va xuat chung chi data health cho 16 nguon du lieu` | `src/02_data_governance/quality_check.py`, `deliverables/docs/02_p02/data_health_report.*` | `python src/02_data_governance/quality_check.py` |
| **4** | `feat(p02): cap nhat bo bieu do truc quan hoa suc khoe du lieu va hampel bounds chuan 300 dpi` | `src/02_data_governance/visualize_data_health.py`, `deliverables/figures/02_data_governance/` | `python src/02_data_governance/visualize_data_health.py` |
| **5** | `test(p02): mo rong bo unit test kiem dinh pandera schemas, wti flooring, bluechips va hampel filter` | `tests/test_data_governance.py` | `pytest tests/test_data_governance.py -v` |
| **6** | `docs(p02): cap nhat tu dien du lieu data dictionary, tai lieu ban giao p02 va bao cao latex muc 2.2` | `src/02_data_governance/data_dictionary.md`, `deliverables/docs/02_p02/README.md` | `pytest tests/test_data_governance.py -v` |
