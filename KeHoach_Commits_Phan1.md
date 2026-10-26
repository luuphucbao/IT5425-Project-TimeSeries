# KẾ HOẠCH CHI TIẾT CÁC COMMIT HOÀN THIỆN MẢNG CHUYÊN MÔN 1 (PHẦN 1 — DATA ENGINEERING & MEDALLION LAKEHOUSE)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Phân hệ:** Phần 1 — Kỹ nghệ Dữ liệu Nâng cao, Hồ Dữ liệu Phân tầng (Medallion Lakehouse), Pipeline Nạp Tăng dần & Tối ưu Truy vấn DuckDB OLAP  
> **Người phụ trách:** Lưu Phúc Bảo (202416131 — Nhóm trưởng)  
> **Nhánh phát triển đề xuất:** `feature/p01-medallion-lakehouse-v2` (hoặc commit trực tiếp theo chuỗi nguyên tử vào nhánh làm việc)

---

## 1. ĐÁNH GIÁ HIỆN TRẠNG & KHOẢNG TRỐNG KỸ THUẬT (GAP ANALYSIS)

Đối chiếu giữa bản đặc tả trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) và hiện trạng mã nguồn tại [`IT5425-Project-TimeSeries/`](./), tình trạng của **Mảng chuyên môn 1** như sau:

### 1.1. Những hạng mục đã có sẵn (Baseline hiện tại)
1. **Dữ liệu thô Tầng Bronze (`data/01_bronze/`):** Đã thu thập và kiểm định đủ **16/16 tệp CSV** (6 chuỗi thị trường/tỷ giá ngày, 5 chuỗi vĩ mô tháng, 5 cổ phiếu Bluechips đại diện ngành) giai đoạn 01/01/2015 – 31/12/2024.
2. **Cấu hình cơ bản (`config.py` & `ingest_raw.py`):** Đã có 11 chỉ số trong `INDICATORS` và danh sách `VN_BLUECHIPS = ["VCB", "FPT", "HPG", "VIC", "MWG"]` (hiện đang ở trạng thái *modified* chưa commit).
3. **Khung Pipeline phiên bản cũ (8 chỉ số):** Các tệp `clean_transform.py`, `schema.sql`, `build_lakehouse.py`, `ingest_incremental.py`, `data_loader.py`, `benchmark_olap.py` và `tests/test_data_engineering.py` mới chỉ xử lý **8 chỉ số ban đầu** (chưa có `USDVND`, `VN_CPI`, `VN_RATE` và bảng `fact_vn_bluechips`).

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)
| Mã Gap | Hạng mục kỹ thuật trong `KeHoach_BTL_IT5425_Nhom7.tex` | Hiện trạng trong Codebase (`src/01_data_engineering/`) | Tác động nếu không xử lý |
|:---:|:---|:---|:---|
| **G1** | Metadata độ trễ công bố (`release_lag_days`) và phân ngành `VN_BLUECHIPS` | `config.py` chưa có trường `release_lag_days` cho từng chỉ số và chưa có từ điển ánh xạ mã Bluechip $\to$ ngành kinh tế (`sector_name`). | Không thể tính `effective_release_date` chống Look-ahead bias và thiếu thông tin ngành trong bảng `fact_vn_bluechips`. |
| **G2** | Xử lý dị biệt giá dầu WTI âm ngày 20/04/2020 (`-37.63 USD/thùng`) | `clean_transform.py` (dòng 69) đang dùng `df = df[df["close"] > 0]`, làm **xóa mất ngày lịch sử 20/04/2020** thay vì cắt ngưỡng sàn dương (`Flooring = +0.01 USD`) và gắn cờ `outlier_flag`. | Đánh mất cú sốc lịch sử COVID-19 trên chuỗi giá dầu và lệch ngày giao dịch với các tài sản khác. |
| **G3** | Xử lý kỳ nghỉ Tết Nguyên Đán khi đồng bộ lịch HOSE/NYSE & Mở rộng tầng Silver lên 11 chỉ số + 5 Bluechips | `clean_transform.py` mới chạy trên 5 mã thị trường và 3 mã vĩ mô; chưa xuất `USDVND_clean.parquet`, `vn_bluechips_daily.parquet`; `market_daily.parquet` chưa gắn cờ `is_trading_day_vn` / `is_trading_day_us`. | Chuỗi ngày nghỉ Tết có lợi suất `0.0` giả tạo làm kéo lệch tương quan và hệ số VAR về 0; thiếu dữ liệu Silver cho Phần 2, 5, 6. |
| **G4** | Mở rộng Star Schema DuckDB Gold (`fact_vn_bluechips`, `dim_indicator`, `fact_timeseries`) | `schema.sql` và `build_lakehouse.py` mới có 4 bảng cho 8 chỉ số; `test_gold_duckdb_schema` đang bị **FAIL** vì `dim_indicator` trong DB cũ chỉ có 8 dòng trong khi `INDICATORS` có 11. | Pipeline kiểm thử tự động thất bại; Phần 6 không có bảng `fact_vn_bluechips` để phân tích độ nhạy ngành. |
| **G5** | Thuật toán `ASOF JOIN` cộng bù độ trễ công bố (`effective_release_date`) & View `v_sector_relative_strength` | `v_market_macro_asof` đang nối trực tiếp trên ngày đầu tháng (`d.full_date`) gây Look-ahead bias (ví dụ lấy CPI tháng 5 ngay ngày 01/05 dù giữa tháng 6 mới công bố); chưa có View `v_sector_relative_strength`. | Vi phạm cam kết chống rò rỉ dữ liệu tương lai khi giảng viên vấn đáp; thiếu View OLAP so sánh ngành. |
| **G6** | Nâng cấp `DataLoader` SDK & `IncrementalIngestionPipeline` | `data_loader.py` chưa có hàm `get_bluechips()`, `get_sector_relative_strength()`, chưa có tùy chọn lọc ngày giao dịch thực tế (`only_trading_days`); `ingest_incremental.py` mới mặc định 5 chỉ số. | Các phần sau (Phần 5, 6, 8) phải tự viết truy vấn SQL thủ công thay vì gọi qua SDK chuẩn. |
| **G7** | Biểu đồ thực nghiệm Benchmark 300 DPI, Unit Tests & Tài liệu bàn giao | Chưa xuất biểu đồ trực quan hóa Benchmark OLAP & Partition Pruning ra `deliverables/figures/01_data_engineering/`; `test_data_engineering.py` và `deliverables/docs/01_p01/README.md` chưa cập nhật lên 16 nguồn dữ liệu. | Thiếu hình vẽ minh chứng cho Chương 2 báo cáo và số liệu tài liệu bàn giao bị lệch với CSDL thực tế. |

---

## 2. LỘ TRÌNH 7 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Mỗi commit dưới đây được thiết kế theo chuẩn **Conventional Commits**, độc lập, rõ ràng và có bước kiểm thử xác nhận ngay sau khi thực hiện:

```
Commit 1: feat(p01): bo sung metadata do tre cong bo, thong tin nganh bluechips va pipeline thu thap bronze
   │
   ▼
Commit 2: feat(p01): nang cap silver etl cat san gia dau wti am, co ngay giao dich va ho tro 16 chuoi du lieu
   │
   ▼
Commit 3: feat(p01): mo rong duckdb gold star schema voi bang fact_vn_bluechips va view asof join bu do tre cong bo
   │
   ▼
Commit 4: feat(p01): mo rong data loader sdk va pipeline nap tang dan cho ro bluechips va lich giao dich
   │
   ▼
Commit 5: feat(p01): nang cap bo benchmark olap da chieu va xuat bieu do thuc nghiem 300 dpi
   │
   ▼
Commit 6: test(p01): mo rong bo unit test cho 11 chi so, cat san wti, asof join do tre cong bo va bang bluechips
   │
   ▼
Commit 7: docs(p01): cap nhat tai lieu ban giao p01, huong dan phan tich bronze va chuong 1-2 bao cao latex
```

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Chuẩn hóa Metadata Cấu hình & Pipeline Thu thập Tầng Bronze
- **Commit Message:**
  ```text
  feat(p01): bo sung metadata do tre cong bo, thong tin nganh bluechips va pipeline thu thap bronze
  ```
- **Các tệp thay đổi:**
  - [`src/01_data_engineering/config.py`](src/01_data_engineering/config.py)
  - [`src/01_data_engineering/ingest_raw.py`](src/01_data_engineering/ingest_raw.py)
  - [`data/01_bronze/*.csv`](data/01_bronze/) & [`data/01_bronze/README.md`](data/01_bronze/README.md)
- **Nội dung công việc chi tiết:**
  1. Trong `config.py`:
     - Bổ sung thuộc tính `"release_lag_days"` vào từng phần tử của `INDICATORS`:
       - Nhóm Daily (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`): `"release_lag_days": 0`.
       - Nhóm Monthly: `"CPI": 15` (BLS công bố giữa tháng kế tiếp), `"FEDFUNDS": 1` (kết thúc tháng), `"INDPRO": 16` (Fed công bố giữa tháng kế tiếp), `"VN_CPI": 5` (GSO công bố đầu tháng/cuối tháng), `"VN_RATE": 1` (NHNN cập nhật).
     - Bổ sung hằng số `WTI_PRICE_FLOOR = 0.01` (sàn dương kỹ thuật cho giá dầu WTI).
     - Bổ sung từ điển `VN_BLUECHIPS_META`:
       ```python
       VN_BLUECHIPS_META = {
           "VCB": {"name": "Vietcombank", "sector": "Banking"},
           "FPT": {"name": "FPT Corp", "sector": "Technology"},
           "HPG": {"name": "Hoa Phat Group", "sector": "Steel & Industrials"},
           "VIC": {"name": "Vingroup", "sector": "Real Estate"},
           "MWG": {"name": "Mobile World", "sector": "Retail & Consumer"},
       }
       ```
  2. Trong `ingest_raw.py`:
     - Chuẩn hóa hàm nạp tự động cho cả 11 chỉ số (`vnstock`, `yfinance`, `fred_csv`, `gso_imf`, `sbv_imf`) và 5 cổ phiếu `VN_BLUECHIPS` với cơ chế kiểm tra tồn tại an toàn (Idempotent check).
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python -c "from src.01_data_engineering.config import INDICATORS, VN_BLUECHIPS_META; assert len(INDICATORS)==11 and len(VN_BLUECHIPS_META)==5"` thành công.

---

### 🔹 Commit 2: Nâng cấp Pipeline Làm sạch Tầng Silver, Xử lý Giá dầu WTI Âm & Đồng bộ Lịch Tết
- **Commit Message:**
  ```text
  feat(p01): nang cap silver etl cat san gia dau wti am, co ngay giao dich va ho tro 16 chuoi du lieu
  ```
- **Các tệp thay đổi:**
  - [`src/01_data_engineering/clean_transform.py`](src/01_data_engineering/clean_transform.py)
  - [`data/02_silver/*.parquet`](data/02_silver/) & [`data/02_silver/partitioned/`](data/02_silver/partitioned/)
- **Nội dung công việc chi tiết:**
  1. **Xử lý điểm dị biệt kỹ thuật giá dầu WTI âm ngày 20/04/2020 (`clean_market_series`)**:
     - Thay vì lọc bỏ `df[df["close"] > 0]` làm mất ngày 20/04/2020, đối với `indicator_key == "OIL_WTI"`:
       - Lưu giá gốc vào cột `raw_close` (hoặc giữ nguyên bản chất cú sốc bằng cờ `outlier_flag = (df["close"] <= 0)`).
       - Áp dụng cắt ngưỡng sàn dương tối thiểu: `df["close"] = df["close"].clip(lower=WTI_PRICE_FLOOR)` (`+0.01 USD`) trước khi tính `np.log(df["close"] / df["close"].shift(1))`.
       - Đảm bảo 0 giá trị `NaN` hoặc `-inf` phát sinh, giữ nguyên vẹn phiên 20/04/2020 và đánh dấu `outlier_flag = True`.
  2. **Mở rộng xử lý 6 chuỗi thị trường & gắn cờ ngày giao dịch thực tế (`build_aligned_market_daily`)**:
     - Nâng `market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]`.
     - Trước khi thực hiện `.ffill()`, ghi nhận 2 cột boolean `is_trading_day_vn` (ngày có giao dịch thực trên sàn HOSE) và `is_trading_day_us` (ngày có giao dịch thực trên sàn NYSE) vào `market_daily.parquet`.
     - Nhờ đó, trong các kỳ nghỉ Tết Nguyên Đán (5–7 phiên HOSE nghỉ), các phân hệ sau có thể lọc `is_trading_day_vn == True` để không bị chuỗi lợi suất `0.0` làm sai lệch tương quan.
  3. **Mở rộng xử lý 5 chuỗi vĩ mô tháng (`macro_monthly.parquet` & `aligned_monthly.parquet`)**:
     - Nâng `macro_keys = ["CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"]`.
     - Hợp nhất đủ 5 biến vĩ mô (`cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate`) và tính đầy đủ các biến phái sinh: `cpi_yoy`, `cpi_mom`, `indpro_yoy`, `fedfunds_diff`, `vn_cpi_yoy`, `vn_cpi_mom`, `vn_rate_diff`.
     - Ghép vào `aligned_monthly.parquet` cùng 6 chuỗi thị trường cuối tháng.
  4. **Làm sạch & Hợp nhất 5 cổ phiếu Bluechips (`clean_bluechips_daily`)**:
     - Đọc 5 tệp `BLUECHIP_{ticker}_raw.csv`, chuẩn hóa cột `date, ticker, sector_name, open, high, low, close, volume, daily_return, log_return` và xuất ra `data/02_silver/vn_bluechips_daily.parquet`.
  5. **Phân vùng Hive-style (`export_hive_partitioned`)**:
     - Xuất 110 phân vùng Hive-style (`11 indicators × 10 years`) tại `data/02_silver/partitioned/indicator={key}/year={YYYY}/data.parquet`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/01_data_engineering/clean_transform.py`:
    - Tạo đủ 6 tệp `{KEY}_clean.parquet`, `market_daily.parquet`, `macro_monthly.parquet`, `aligned_monthly.parquet`, `vn_bluechips_daily.parquet` và 110 phân vùng Hive.
    - Kiểm tra ngày `2020-04-20` trong `OIL_WTI_clean.parquet`: tồn tại, `close == 0.01`, `outlier_flag == True`, `log_return` hữu hạn.

---

### 🔹 Commit 3: Mở rộng Lược đồ Star Schema DuckDB Gold & Views OLAP Chống Rò rỉ Tương lai
- **Commit Message:**
  ```text
  feat(p01): mo rong duckdb gold star schema voi bang fact_vn_bluechips va view asof join bu do tre cong bo
  ```
- **Các tệp thay đổi:**
  - [`src/01_data_engineering/schema.sql`](src/01_data_engineering/schema.sql)
  - [`src/01_data_engineering/build_lakehouse.py`](src/01_data_engineering/build_lakehouse.py)
  - [`data/03_gold/financial_macro.duckdb`](data/03_gold/financial_macro.duckdb)
- **Nội dung công việc chi tiết:**
  1. **Cập nhật DDL trong `schema.sql` và `build_lakehouse.py`**:
     - Bảng `dim_indicator`: Thêm cột `release_lag_days INT NOT NULL DEFAULT 0`.
     - Bảng `fact_timeseries`: Thêm cột `outlier_flag BOOLEAN DEFAULT FALSE`.
     - Bảng mới `fact_vn_bluechips`:
       ```sql
       CREATE TABLE IF NOT EXISTS fact_vn_bluechips (
           date_key INT NOT NULL REFERENCES dim_date(date_key),
           ticker VARCHAR(20) NOT NULL,
           sector_name VARCHAR(50) NOT NULL,
           open DOUBLE,
           high DOUBLE,
           low DOUBLE,
           close DOUBLE,
           volume BIGINT,
           daily_return DOUBLE,
           log_return DOUBLE,
           PRIMARY KEY (date_key, ticker)
       );
       ```
  2. **Nạp dữ liệu vào DuckDB Gold (`build_lakehouse.py`)**:
     - `populate_dim_indicator(con)`: Nạp đủ 11 chỉ số kèm `release_lag_days`.
     - `populate_fact_timeseries(con)`: Nạp đủ 6 chuỗi Daily (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`) và 5 chuỗi Monthly (`CPI`, `FEDFUNDS`, `INDPRO`, `VN_CPI`, `VN_RATE`).
     - `populate_fact_vn_bluechips(con)`: Nạp 5 cổ phiếu trụ cột từ `vn_bluechips_daily.parquet` (~12.900 bản ghi).
  3. **Nâng cấp View `v_market_macro_asof` (Cộng bù độ trễ công bố `release_lag_days`)**:
     - Tính ngày công bố thực tế: `effective_release_date = d.full_date + (i.release_lag_days * INTERVAL 1 DAY)`.
     - Thực hiện `ASOF LEFT JOIN` giữa 6 chuỗi thị trường ngày (`vnindex`, `sp500`, `oil_wti`, `dxy`, `us10y`, `usdvnd`) với 5 chuỗi vĩ mô (`cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate`) theo điều kiện `m.full_date >= macro.effective_release_date`.
  4. **Bổ sung View `v_sector_relative_strength`**:
     - Dùng SQL Window Functions tính chỉ số sức mạnh giá quy chuẩn (Rebased = 100 tại ngày đầu kỳ) và tỷ suất sinh lời tương đối của 5 mã `VCB, FPT, HPG, VIC, MWG` so với `VNINDEX`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/01_data_engineering/build_lakehouse.py` hoàn tất không lỗi, kiểm tra `v_indicator_summary` hiển thị đủ 11 chỉ số và `fact_vn_bluechips` có đủ 5 mã cổ phiếu.

---

### 🔹 Commit 4: Mở rộng SDK `DataLoader` & Pipeline Nạp Tăng dần (`IncrementalIngestionPipeline`)
- **Commit Message:**
  ```text
  feat(p01): mo rong data loader sdk va pipeline nap tang dan cho ro bluechips va lich giao dich
  ```
- **Các tệp thay đổi:**
  - [`src/01_data_engineering/data_loader.py`](src/01_data_engineering/data_loader.py)
  - [`src/01_data_engineering/ingest_incremental.py`](src/01_data_engineering/ingest_incremental.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `data_loader.py`**:
     - Cập nhật `get_aligned_returns(indicator_keys=None, freq="D", start=None, end=None, only_vn_trading_days=False)`: Khi `only_vn_trading_days=True` (hoặc phục vụ tính tương quan / VAR Ngày), tự động lọc theo `is_trading_day_vn == True` để loại bỏ các phiên nghỉ lễ/Tết Nguyên Đán được forward-fill.
     - Cập nhật `get_macro(start=None, end=None)` trả về đầy đủ 5 chuỗi vĩ mô quốc tế & nội địa (`cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate` cùng các cột YoY/MoM/Diff).
     - Bổ sung phương thức `get_bluechips(tickers=None, start=None, end=None)` truy vấn bảng `fact_vn_bluechips`.
     - Bổ sung phương thức `get_sector_relative_strength(start=None, end=None)` truy vấn view `v_sector_relative_strength`.
  2. **Trong `ingest_incremental.py`**:
     - Mở rộng `run_sync()` hỗ trợ mặc định cả 6 chỉ số Daily (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`).
     - Bổ sung hàm `get_bluechip_watermark(con, ticker)` và hỗ trợ đồng bộ tăng dần cho bảng `fact_vn_bluechips`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/01_data_engineering/data_loader.py` và `python src/01_data_engineering/ingest_incremental.py` thành công 100%.

---

### 🔹 Commit 5: Nâng cấp Benchmark Hiệu năng OLAP Đa chiều & Xuất Biểu đồ 300 DPI
- **Commit Message:**
  ```text
  feat(p01): nang cap bo benchmark olap da chieu va xuat bieu do thuc nghiem 300 dpi
  ```
- **Các tệp thay đổi:**
  - [`src/01_data_engineering/benchmark_olap.py`](src/01_data_engineering/benchmark_olap.py)
  - `deliverables/figures/01_data_engineering/p01_olap_benchmark_3metrics.png`
  - `deliverables/figures/01_data_engineering/p01_partition_pruning_asof.png`
- **Nội dung công việc chi tiết:**
  1. Nâng cấp `benchmark_olap.py` theo đúng yêu cầu trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex):
     - Đo lường trên bộ dữ liệu mở rộng đầy đủ (11 chỉ số + 5 Bluechips, 110 phân vùng Hive).
     - Đo đủ **3 khía cạnh**:
       1. *Thời gian thực thi truy vấn (Query Execution Time - ms)*: DuckDB vs SQLite vs Pandas CSV.
       2. *Dung lượng lưu trữ đĩa (Storage Footprint - KB)*: Raw CSV vs SQLite vs Snappy Parquet vs DuckDB.
       3. *Mức tiêu thụ bộ nhớ RAM đỉnh (Peak Memory Footprint - MB)*: Đo qua `tracemalloc` khi đọc toàn bộ bảng vs Zero-copy Arrow streaming.
  2. Tự động vẽ và xuất 2 biểu đồ học thuật chuẩn 300 DPI (áp dụng nguyên lý Claus Wilke / Edward Tufte, Direct Labeling, Despine):
     - `p01_olap_benchmark_3metrics.png`: Biểu đồ 3-panel so sánh Query Time, Storage Footprint và RAM Footprint.
     - `p01_partition_pruning_asof.png`: Biểu đồ so sánh tốc độ Full Scan vs Hive Partition Pruning (110 phân vùng) và DuckDB Vectorized `ASOF JOIN` vs Pandas `merge_asof`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `python src/01_data_engineering/benchmark_olap.py` sinh ra 2 tệp PNG độ phân giải 300 DPI trong `deliverables/figures/01_data_engineering/` và in bảng kết quả Markdown ra màn hình.

---

### 🔹 Commit 6: Mở rộng Bộ Kiểm thử Tự động (`test_data_engineering.py`)
- **Commit Message:**
  ```text
  test(p01): mo rong bo unit test cho 11 chi so, cat san wti, asof join do tre cong bo va bang bluechips
  ```
- **Các tệp thay đổi:**
  - [`tests/test_data_engineering.py`](tests/test_data_engineering.py)
- **Nội dung công việc chi tiết:**
  1. Cập nhật các ca kiểm thử hiện có cho bộ 11 chỉ số + 5 Bluechips:
     - `test_bronze_files_exist_and_non_empty`: Kiểm tra đủ 11 tệp `{KEY}_raw.csv` + 5 tệp `BLUECHIP_{TICKER}_raw.csv` (16 tệp).
     - `test_silver_parquet_files`: Kiểm tra thêm `USDVND_clean.parquet` và `vn_bluechips_daily.parquet`.
     - `test_calendar_alignment_integrity`: Kiểm tra `len(close_cols) == 6` và sự tồn tại của cột `is_trading_day_vn`, `is_trading_day_us`.
     - `test_hive_partitioning`: Nâng ngưỡng kiểm tra lên `len(part_files) >= 110` (11 chỉ số × 10 năm).
  2. Bổ sung **3 ca kiểm thử mới** đặc thù theo kế hoạch chỉnh sửa:
     - `test_wti_negative_price_flooring`: Kiểm tra ngày `2020-04-20` của `OIL_WTI` trong tầng Silver và Gold có `raw_value == 0.01`, `outlier_flag == True`, `log_value` và `log_return` không bị `NaN`/`-inf`.
     - `test_asof_join_publication_lag_no_lookahead`: Kiểm tra trong `v_market_macro_asof`, giá trị CPI của tháng $m$ chỉ xuất hiện từ ngày `effective_release_date` (sau khi cộng `release_lag_days = 15`), tuyệt đối không xuất hiện vào ngày 01 đầu tháng $m$.
     - `test_bluechips_table_and_sdk`: Kiểm tra bảng `fact_vn_bluechips` có đủ 5 mã (`VCB, FPT, HPG, VIC, MWG`) và hàm `loader.get_bluechips()` / `loader.get_sector_relative_strength()` hoạt động chuẩn xác.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `pytest tests/test_data_engineering.py -v` đạt **14/14 tests PASSED (100%)**.
  - Kiểm tra lại các test của các phần khác (`pytest`) để đảm bảo tính tương thích ngược (Backward Compatibility) hoặc ghi nhận các hằng số cần đồng bộ ở Phần 2.

---

### 🔹 Commit 7: Cập nhật Tài liệu Bàn giao P01, README Dự án & Báo cáo LaTeX (Chương 1 & Mục 2.1)
- **Commit Message:**
  ```text
  docs(p01): cap nhat tai lieu ban giao p01, huong dan phan tich bronze va chuong 1-2 bao cao latex
  ```
- **Các tệp thay đổi:**
  - [`deliverables/docs/01_p01/README.md`](deliverables/docs/01_p01/README.md)
  - [`PhanTich_DuLieu_Bronze.md`](PhanTich_DuLieu_Bronze.md)
  - [`README.md`](README.md)
  - [`BaoCao.tex`](BaoCao.tex) & [`BaoCao.pdf`](BaoCao.pdf)
- **Nội dung công việc chi tiết:**
  1. Cập nhật [`deliverables/docs/01_p01/README.md`](deliverables/docs/01_p01/README.md):
     - Cập nhật quy mô dữ liệu lên 11 chỉ số vĩ mô – thị trường + 5 mã `VN_BLUECHIPS`, 110 phân vùng Hive-style, bảng `fact_vn_bluechips`, view `v_sector_relative_strength`.
     - Cập nhật bảng kết quả Benchmark thực nghiệm mới nhất và hướng dẫn sử dụng các hàm SDK mới (`get_bluechips`, `get_sector_relative_strength`, `only_vn_trading_days`).
  2. Cập nhật [`BaoCao.tex`](BaoCao.tex) (Chương 1 & Chương 2 - Mục 2.1 do Nhóm trưởng phụ trách):
     - Bổ sung mô tả kênh truyền dẫn tỷ giá `USDVND`, vĩ mô nội địa `VN_CPI`, `VN_RATE` và 5 cổ phiếu trụ cột `VN_BLUECHIPS`.
     - Bổ sung lý giải xử lý điểm dị biệt kỹ thuật giá dầu WTI âm ngày 20/04/2020 (Flooring `+0.01 USD`), lọc ngày nghỉ Tết Nguyên Đán (`is_trading_day_vn`), bù độ trễ công bố `effective_release_date` trong `ASOF JOIN` và giải pháp kép cho bài toán *Small File Problem*.
     - Nhúng các biểu đồ Benchmark mới từ `deliverables/figures/01_data_engineering/` và biên dịch lại `BaoCao.pdf` không có lỗi hay cảnh báo `Overfull \hbox`.
- **Tiêu chí nghiệm thu (Verification):**
  - Biên dịch `BaoCao.tex` thành `BaoCao.pdf` đạt exit code 0, kiểm tra `git status` sạch sẽ.

---

## 4. BẢNG TỔNG HỢP LỘ TRÌNH THỰC THI NHANH

| Thứ tự | Mã Commit (Tiếng Việt Không Dấu) | Tệp tác động chính | Lệnh kiểm tra nhanh (Verification Command) |
|:---:|:---|:---|:---|
| **1** | `feat(p01): bo sung metadata do tre cong bo, thong tin nganh bluechips va pipeline thu thap bronze` | `config.py`, `ingest_raw.py`, `data/01_bronze/` | `python src/01_data_engineering/ingest_raw.py` |
| **2** | `feat(p01): nang cap silver etl cat san gia dau wti am, co ngay giao dich va ho tro 16 chuoi du lieu` | `clean_transform.py`, `data/02_silver/` | `python src/01_data_engineering/clean_transform.py` |
| **3** | `feat(p01): mo rong duckdb gold star schema voi bang fact_vn_bluechips va view asof join bu do tre cong bo` | `schema.sql`, `build_lakehouse.py`, `data/03_gold/` | `python src/01_data_engineering/build_lakehouse.py` |
| **4** | `feat(p01): mo rong data loader sdk va pipeline nap tang dan cho ro bluechips va lich giao dich` | `data_loader.py`, `ingest_incremental.py` | `python src/01_data_engineering/data_loader.py` |
| **5** | `feat(p01): nang cap bo benchmark olap da chieu va xuat bieu do thuc nghiem 300 dpi` | `benchmark_olap.py`, `deliverables/figures/01_data_engineering/` | `python src/01_data_engineering/benchmark_olap.py` |
| **6** | `test(p01): mo rong bo unit test cho 11 chi so, cat san wti, asof join do tre cong bo va bang bluechips` | `tests/test_data_engineering.py` | `pytest tests/test_data_engineering.py -v` |
| **7** | `docs(p01): cap nhat tai lieu ban giao p01, huong dan phan tich bronze va chuong 1-2 bao cao latex` | `deliverables/docs/01_p01/README.md`, `BaoCao.tex` | `pdflatex -interaction=nonstopmode BaoCao.tex` |
