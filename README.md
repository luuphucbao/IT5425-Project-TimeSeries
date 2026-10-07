# ĐỒ ÁN MÔN HỌC: Quản trị và trực quan hóa dữ liệu (IT5425)

> **Giảng viên hướng dẫn:** TS. Nguyễn Văn Sơn  
> **Nhóm thực hiện:** Nhóm 8 (Kỳ 2026.1)  
> **Thành viên nhóm:**  
> - **Lưu Phúc Bảo** - 202416131 *(Nhóm trưởng - Phụ trách Phần 1 & Phần 6)*  
> - **Nguyễn Thành Long** - 20235142 *(Phụ trách Phần 2)*  
> - **Vũ Hoàng Dương** - 202416175 *(Phụ trách Phần 3)*  
> - **Nguyễn Minh Tuấn** - 20232356 *(Phụ trách Phần 4)*  
> - **Đỗ Hồng Đức** - 20235040 *(Phụ trách Phần 5)*  
> - **Trần Quang Huy** - 20235112 *(Phụ trách Phần 7)*  
> - **Nguyễn Hữu Dũng** - 20235052 *(Phụ trách Phần 8)*  
>
> **Đề tài:** Hệ thống Quản trị Hồ Dữ liệu Đa tầng (Time-Series Medallion Lakehouse) và Phân tích Kinh tế lượng Chuỗi Thời gian Đa biến cho Thị trường Tài chính Việt Nam  
> **Giai đoạn dữ liệu:** 10 năm (01/01/2015 – 31/12/2024), 8 chuỗi tài sản và chỉ báo vĩ mô.

---

## 1. Tổng Quan Kiến Trúc Hồ Dữ Liệu (Medallion Lakehouse)

Dự án áp dụng kiến trúc hồ dữ liệu 3 tầng (**Bronze $\to$ Silver $\to$ Gold**) nhằm đảm bảo tính toàn vẹn, tối ưu hóa I/O với kỹ thuật phân vùng, hiệu năng truy vấn phân tích vượt trội (OLAP) và ngăn ngừa hoàn toàn hiện tượng rò rỉ dữ liệu tương lai (*No Look-ahead Bias*):

```text
[API Nguon Mo]
   |-- vnstock (VCI/SSI)  --> VN-INDEX
   |-- yfinance           --> S&P 500, Dau tho WTI, Trai phieu US10Y, USD Index (DXY)
   +-- FRED St. Louis Fed --> CPI My, Lai suat Fed Funds, San xuat cong nghiep (INDPRO)
         |
         v (Extraction & Watermark Tracking)
[01_Bronze (Raw Data)]
   Luu tru bat bien (Immutable) cac file CSV tho theo tung nguon du lieu lam Audit Trail.
         |
         v (Cleaning, Hive-style Partitioning, Snappy Parquet)
[02_Silver (Cleaned & Partitioned Parquet)]
   - Chuan hoa kieu du lieu so, ngay thang, loai bo ban ghi trung lap va loc gia <= 0.
   - Tinh daily return va log return: r_t = ln(P_t / P_{t-1}).
   - Dong bo lich giao dich lech nhau giua san HOSE va NYSE tu moc bat dau chung (common start) bang forward-fill (ffill), triet tieu hoan toan Look-ahead Bias / Data Leakage (tuyet doi khong dung backward-fill).
   - Luu tru Parquet phan vung Hive-style: indicator={key}/year={YYYY}/data.parquet
     ho tro co che Partition Pruning bo qua phan vung khong can thiet khi truy van.
         |
         v (Star Schema DDL, ASOF Joins, SQL Window Functions)
[03_Gold (DuckDB Star Schema Lakehouse)]
   - Database tap trung: data/03_gold/financial_macro.duckdb
   - Dinh nghia Star Schema gom 3 bang chieu (dim_date: 3.653 ngay, dim_indicator: 8 chi so,
     dim_events: cac cu soc lon) va 1 bang Fact trung tam (fact_timeseries: 12.914 ban ghi).
   - Tich hop Views phan tich chuyen sau:
     + v_market_macro_asof: Can chinh da tan so bang toan tu ASOF JOIN khong ro ri tuong lai.
     + v_technical_window_features: Tinh toan day xuong CSDL (Pushdown Computation)
       cho cac dac trung ky thuat (SMA-20, SMA-50, Rolling Volatility, Lagged Returns).
         |
         v (Zero-copy Arrow IPC Streaming)
[DataLoader SDK -> Phuc vu 7 Chuyen de Phan tich & Web Dashboard]
```

---

## 2. Cấu Trúc Thư Mục Dự Án

```text
IT5425-Project-TimeSeries/
|-- data/
|   |-- 01_bronze/                  # Du lieu CSV tho crawl tu cac API (8 chi so)
|   |-- 02_silver/                  # Du lieu tong hop va kho Parquet phan vung Hive-style
|   |   |-- partitioned/            # 80 partitions: indicator={key}/year={YYYY}/data.parquet
|   |   |-- market_daily.parquet    # Chuoi ngay dong bo (VNINDEX, SP500, OIL, US10Y, DXY)
|   |   +-- aligned_monthly.parquet # Chuoi thang hop nhat vi mo va tai chinh
|   +-- 03_gold/                    # CSDL DuckDB Star Schema: financial_macro.duckdb
|-- src/
|   |-- 01_data_engineering/        # PHAN 1: DATA PIPELINE & LAKEHOUSE (NHOM TRUONG)
|   |   |-- __init__.py
|   |   |-- config.py               # Cau hinh danh muc chi so, duong dan, moc thoi gian
|   |   |-- ingest_raw.py           # Crawl du lieu tho tu vnstock, yfinance, FRED ve Bronze
|   |   |-- clean_transform.py      # Lam sach, ffill dong bo lich, xuat Parquet & Hive partitions
|   |   |-- schema.sql              # DDL dinh nghia Star Schema, Views ASOF va Window Functions
|   |   |-- build_lakehouse.py      # Khoi tao CSDL DuckDB Gold va build Star Schema + Views
|   |   |-- ingest_incremental.py   # Pipeline nap tang dan voi Watermarking va Idempotent Merge
|   |   |-- data_loader.py          # SDK tien ich Zero-copy Arrow streaming cho ca nhom
|   |   +-- benchmark_olap.py       # Do luong toc do DuckDB vs SQLite vs Pandas & Partition Pruning
|   |-- 02_data_governance/         # PHẦN 2: DATA GOVERNANCE & PROFILING (NGUYỄN THÀNH LONG)
|   |   |-- __init__.py             # Đóng gói API module Data Governance
|   |   |-- schemas.py              # Bộ 18 quy tắc Pandera Data Contracts trên Silver và Gold
|   |   |-- quality_check.py        # Audit Engine kiểm toán tự động & xuất chứng nhận Data Health
|   |   |-- outlier_detector.py     # Rolling Hampel Filter (Median & MAD) & phân loại cú sốc
|   |   |-- visualize_data_health.py# Bộ ba biểu đồ Missing Matrix, Return Distribution, Hampel Bounds
|   |   +-- data_dictionary.md      # Data Catalog 8 chỉ số, từ điển trường & sơ đồ Data Lineage
|   |-- 03_stationarity/            # PHẦN 3: BIẾN ĐỔI DỮ LIỆU, KIỂM ĐỊNH DỪNG & BARTLETT (VŨ HOÀNG DƯƠNG)
|   |   |-- __init__.py             # Đóng gói Public API module Stationarity
|   |   |-- data_transformation.py  # Pipeline biến đổi Log/Diff, kiểm định ADF/KPSS & dải Bartlett ±1.96/√T
|   |   |-- stationarity_visualization.py # Bộ ba biểu đồ Plotly: Before-After, Correlogram, Heatmap p-value
|   |   |-- stationarity_dashboard.py # Component Streamlit nhúng trực tiếp vào Dashboard Phần 8
|   |   |-- run_pipeline.py         # CLI thực thi tự động, ghi DuckDB Gold & xuất ảnh PNG báo cáo
|   |   |-- transformation_policy.md# Chính sách biến đổi dữ liệu chi tiết cho 8 chuỗi
|   |-- 04_decomposition/           # PHẦN 4: PHÂN RÃ ROBUST STL, CHOW TEST & TRỰC QUAN MÙA VỤ (NGUYỄN MINH TUẤN)
|   |   |-- __init__.py             # Đóng gói API module Decomposition
|   |   |-- decomposition.py        # Robust STL Decomposition (Trend, Seasonal, Residual)
|   |   |-- parametric.py           # Parametric Baseline (Polynomial + Seasonal Dummy) đối chứng RMSE/MAE
|   |   |-- chow_test.py            # Kiểm định điểm gãy cấu trúc Chow Test trên mô hình AR(1)
|   |   |-- data_access.py          # Repository đọc/ghi CSDL DuckDB Gold (fact_decomposition, fact_chow_test)
|   |   |-- visualizations.py       # Bộ 32 biểu đồ HTML tương tác Plotly (STL 4-panel, Seasonal Subseries, Cycle, Events)
|   |   |-- config_p4.py            # Cấu hình danh mục chỉ số và đường dẫn artifact P04
|   |   +-- main.py                 # Pipeline thực thi tự động toàn diện Phần 4
|   |-- 05_multidim_var/            # Phần 5: Mô hình VAR & Granger Causality (TV 5)
|   |-- 06_market_viz/              # PHẦN 6: TRỰC QUAN HÓA EDA & GIÁM SÁT THỊ TRƯỜNG (NHÓM TRƯỞNG)
|   |   |-- __init__.py             # Đóng gói Public API module Market Viz
|   |   |-- constants.py            # Design Tokens: Bảng mã màu, Template Tufte, 4 Chu kỳ kinh tế
|   |   |-- candlestick.py          # Nến OHLCV, Volume Subplot, SMA 20/50, Bollinger Bands, Resample D/W/M
|   |   |-- correlation.py          # Rolling Correlation Matrix (30-180D), Coolwarm Heatmap, Time Series
|   |   |-- distribution.py         # Phân phối Violin Plot tích hợp Boxplot, Skewness/Kurtosis, Ridgeline
|   |   |-- events_linked.py        # Linked Views Master 10Y - Detail 14D & Đo lường tác động vĩ mô
|   |   |-- market_explorer.py      # Component giao diện hoàn chỉnh chuẩn Stephen Few nhúng Dashboard
|   |   +-- export_figures.py       # Script xuất tự động 4 biểu đồ độ phân giải cao cho báo cáo
|   |-- 07_scenario_sim_viz/        # Phần 7: Mô phỏng kịch bản kinh tế & PyVis Network (TV 6)
|   +-- 08_web_dashboard/           # Phần 8: Dashboard tổng hợp Streamlit (TV 7)
|-- reports/
|   |-- data_health_report.json     # Chứng nhận nghiệm thu dữ liệu máy đọc (Data Health Certificate)
|   |-- data_health_report.md       # Báo cáo kiểm toán chất lượng định dạng Markdown
|   +-- figures/                    # Kho ảnh biểu đồ phân giải cao (300 DPI) cho báo cáo
|       |-- missing_matrix.png      # Ma trận khuyết thiếu trước vs sau Forward-fill
|       |-- return_distribution_yearly.png # Phân phối Violin lợi suất VNINDEX vs SP500 (2015-2024)
|       |-- hampel_oil_wti.png      # Dải băng Hampel Bounds phát hiện WTI crash -60.17%
|       |-- hampel_vnindex.png      # Dải băng Hampel Bounds VN-Index
|       |-- hampel_sp500.png        # Dải băng Hampel Bounds S&P 500
|       |-- p03_stationarity/       # Bộ 7 biểu đồ Correlogram ACF/PACF có dải Bartlett cho Báo cáo
|       |   |-- p3_acf_pacf_vnindex.png
|       |   |-- p3_acf_pacf_sp500.png
|       |   |-- p3_acf_pacf_oil_wti.png
|       |   |-- p3_acf_pacf_us10y.png
|       |   |-- p3_acf_pacf_dxy.png
|       |   |-- p3_acf_pacf_cpi.png
|       |   +-- p3_acf_pacf_indpro.png
|       |-- p06_candlestick_vnindex.png           # Biểu đồ nến OHLCV & Volume Subplot VN-Index (2023-2024)
|       |-- p06_rolling_correlation_heatmap.png   # Ma trận tương quan động 60 phiên (Coolwarm Wilke)
|       |-- p06_return_distribution_violin.png    # Phân phối lợi suất Violin theo 4 chu kỳ kinh tế
|       +-- p06_macro_event_linked_view.png       # Biểu đồ lọc liên kết Linked Views cú sốc Covid-19
|-- tests/
|   |-- test_data_engineering.py    # Bộ kiểm thử 11 Unit Tests cho Data Pipeline (Phần 1)
|   |-- test_data_governance.py     # Bộ kiểm thử 12 Unit Tests cho Data Governance (Phần 2)
|   |-- test_stationarity.py        # Bộ kiểm thử 5 Unit Tests cho Transformation & Kiểm định dừng (Phần 3)
|   |-- test_stationarity_visualization.py # Bộ kiểm thử 3 Unit Tests cho Trực quan hóa & DuckDB handoff (Phần 3)
|   +-- test_market_viz.py          # Bộ kiểm thử 26 Unit Tests cho Market Viz & EDA (Phần 6)
|-- BaoCao_TienDo_Market_Viz.tex    # Báo cáo chuyên môn & tiến độ chi tiết Phần 6 (LaTeX)
|-- BaoCao_TienDo_Market_Viz.md     # Báo cáo chuyên môn định dạng Markdown trực quan
|-- BaoCao.tex                      # Báo cáo LaTeX chính của đề tài (53 trang)
|-- BaoCao.pdf                      # Bản in PDF hoàn thiện của báo cáo
|-- requirements.txt                # Danh sách thư viện Python cần thiết
+-- README.md                       # Hướng dẫn sử dụng và bàn giao dự án
```

---

## 3. Hướng Dẫn Cài Đặt & Sử Dụng Dữ Liệu Chuẩn

> [!IMPORTANT]
> **QUY ĐỊNH BẮT BUỘC VỀ DỮ LIỆU DÀNH CHO TẤT CẢ THÀNH VIÊN (P2 $\to$ P8):**
> Để đảm bảo tính nhất quán $100\%$ về số dòng và tránh hiện tượng lệch dữ liệu giữa các thành viên, **CÁC THÀNH VIÊN TUYỆT ĐỐI KHÔNG TỰ CHẠY LẠI CÀO MẠNG (`ingest_raw.py`) HOẶC TIỀN XỬ LÝ LẠI DỮ LIỆU**.
> 
> Toàn bộ kho dữ liệu hồ chứa (gồm đủ 3 tầng: `01_bronze`, `02_silver`, `03_gold/financial_macro.duckdb`) đã được Nhóm trưởng đóng gói chuẩn hóa và lưu trữ cố định tại:
> 🔗 **Google Drive Nhóm:** [Tải bộ dữ liệu chuẩn IT5425 tại đây](https://drive.google.com/drive/folders/1E9HMof7rnXy5AqDNrPnmWu2BCbGFw2gg?hl=vi)
> 
> **Thao tác thiết lập nhanh (Chỉ mất 30 giây):**
> 1. Truy cập link Google Drive trên, tải file `data.zip` về máy.
> 2. Giải nén trực tiếp vào thư mục gốc dự án `IT5425-Project-TimeSeries/` (sao cho có thư mục `data/` với 3 tầng `01_bronze`, `02_silver`, `03_gold`).
> 3. Bắt đầu phân tích hoặc lập trình ứng dụng ngay bằng SDK `DataLoader` (xem Mục 4)!

### 3.1. Cài đặt môi trường
Yêu cầu Python $\ge$ 3.10 (khuyến nghị Python 3.12 hoặc 3.14). Cài đặt các thư viện phụ thuộc:

```bash
pip install -r requirements.txt
```

### 3.2. Tái tạo Pipeline từ đầu (Chỉ dành cho Nhóm trưởng / Chấm điểm Data Engineering)

Các lệnh dưới đây chỉ phục vụ việc kiểm thử tự động hóa quy trình ETL/ELT từ nguồn mở ban đầu khi chấm điểm đồ án:

```bash
# Bước 1: Crawl dữ liệu thô từ API về data/01_bronze/
python src/01_data_engineering/ingest_raw.py

# Bước 2: Làm sạch, đồng bộ lịch giao dịch và xuất ra Parquet + Hive-style partitions
python src/01_data_engineering/clean_transform.py

# Bước 3: Khởi tạo Star Schema, Views và nạp dữ liệu vào DuckDB Gold
python src/01_data_engineering/build_lakehouse.py
```

### 3.3. Pipeline nạp dữ liệu tăng dần (Incremental Ingestion)

Pipeline kiểm tra Watermark (`MAX(full_date)`) trong CSDL và thực thi merge dữ liệu mới mà không cần full refresh:

```bash
python src/01_data_engineering/ingest_incremental.py
```

### 3.4. Chạy kiểm thử tự động (Unit Tests)

Dự án trang bị hệ thống kiểm thử tự động toàn diện gồm **57 ca kiểm thử** bao phủ cả 4 phân hệ đã hoàn thành:

```bash
# Kiểm thử toàn bộ dự án (57 tests)
python -m pytest -v

# Kiểm thử riêng phân hệ Data Engineering (Phần 1 - 11 tests)
python -m pytest tests/test_data_engineering.py -v

# Kiểm thử riêng phân hệ Data Governance (Phần 2 - 12 tests)
python -m pytest tests/test_data_governance.py -v

# Kiểm thử riêng phân hệ Kiểm định tính dừng & Bartlett (Phần 3 - 8 tests)
python -m pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v

# Kiểm thử riêng phân hệ Market Viz & EDA (Phần 6 - 26 tests)
python -m pytest tests/test_market_viz.py -v
```

Kết quả: **57/57 tests passed (100%)** trong thời gian chỉ **5.31 giây**.

---

## 4. Hướng Dẫn Sử Dụng SDK `DataLoader` Dành Cho Cả Nhóm

Các thành viên phụ trách các phần phân tích sau (P2 đến P8) **không cần viết code kết nối database phức tạp**, chỉ cần import lớp `DataLoader` và sử dụng trong context manager:

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/01_data_engineering")

from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Lấy chuỗi nến OHLCV VN-INDEX phục vụ EDA (Phần 6)
    df_vn = loader.get_indicator("VNINDEX", start="2020-01-01", end="2024-12-31")

    # 2. Lấy ma trận log return đã đồng bộ theo ngày giữa VN và Mỹ (Phần 3, 4, 5)
    df_returns = loader.get_aligned_returns(["VNINDEX", "SP500", "OIL_WTI"], freq="D")

    # 3. Lấy dữ liệu căn chỉnh đa tần số qua toán tử ASOF JOIN không rò rỉ tương lai (Phần 5)
    df_asof = loader.get_asof_aligned(start="2020-01-01")

    # 4. Lấy đặc trưng kỹ thuật tính toán đẩy xuống CSDL (Pushdown Window Functions)
    df_feat = loader.get_technical_features("VNINDEX")

    # 5. Truy vấn Zero-copy Arrow IPC memory streaming không tốn RAM
    table_arrow = loader.query_arrow("SELECT * FROM fact_timeseries LIMIT 1000;")

    # 6. Lấy danh sách các mốc sự kiện kinh tế lớn cho kiểm định Chow test (Phần 4)
    df_events = loader.get_events()

    # 7. Lấy chuỗi dừng I(0) chuẩn hóa đã qua kiểm định chéo ADF/KPSS (Phần 3 -> Phục vụ Mô hình VAR Phần 5)
    df_stationary = loader.get_stationary_series(["VNINDEX", "SP500", "US10Y", "OIL_WTI", "DXY"])
```

---

## 5. Kết Quả Đo Lường Hiệu Năng Thực Nghiệm (OLAP Benchmark)

Chạy script benchmark thực nghiệm:
```bash
python src/01_data_engineering/benchmark_olap.py
```

### 5.1. So sánh dung lượng lưu trữ
| Định dạng / Hệ thống | Dung lượng (KB) | Tỷ lệ so với CSV gốc | Ghi chú |
| :--- | :---: | :---: | :--- |
| CSV Raw (Bronze) | 1.049,0 KB | 100,0% | Tệp thô nguyên trạng |
| SQLite Database | 1.220,0 KB | 116,3% | Row-based RDBMS |
| **Apache Parquet (Silver -- Hive Partitioned)** | **940,6 KB** | **89,7%** | **Nén cột Snappy + Dictionary Encoding** |
| DuckDB Database (Gold -- Star Schema) | 8.460,0 KB | 806,5% | Tích hợp 4 bảng Star Schema + 2 Views phân tích |

### 5.2. So sánh tốc độ xử lý truy vấn phân tích (OLAP Aggregation)
| Tác vụ truy vấn (Query) | DuckDB (ms) | SQLite (ms) | Pandas in-memory (ms) | Tốc độ vượt trội của DuckDB |
| :--- | :---: | :---: | :---: | :--- |
| **Q1:** Aggregation toàn bộ bảng Fact (12.914 dòng) | **2,10 ms** | 1,69 ms | 3,91 ms | Nhanh hơn Pandas 1,9x |
| **Q2:** Star Schema Join (Fact $\times$ Dim) | **4,45 ms** | 6,80 ms | 4,28 ms | Nhanh hơn SQLite 1,5x |
| **Q3:** Lọc VN-Index + Gom nhóm theo tháng (2020–2024) | **1,77 ms** | 303,88 ms | 5,57 ms | **Nhanh hơn SQLite 171,7x**, hơn Pandas 3,1x |

### 5.3. Thực nghiệm chuyên sâu Partition Pruning & ASOF JOIN
1. **Hiệu quả Partition Pruning trên Parquet:** Khi truy vấn lọc một năm xác định (`WHERE year = 2024`), DuckDB bỏ qua hoàn toàn 9 phân vùng còn lại. Thời gian truy vấn giảm từ **6,11 ms** (quét toàn bộ) xuống còn **4,32 ms** (kích hoạt Pruning), tương đương **tiết kiệm 29,2% thời gian đọc I/O đĩa**.
2. **Hiệu năng khớp nối ASOF JOIN:** Khớp nối không rò rỉ dữ liệu giữa 2.500 phiên giao dịch và 120 kỳ vĩ mô thực thi trên động cơ vector DuckDB trong **11,33 ms**, lưu trữ tập trung tại CSDL mà không tiêu tốn bộ nhớ ứng dụng.

---

## 6. Quản Trị Dữ Liệu, Kiểm Định Chất Lượng & Trực Quan Hóa (Phần 2 - Data Governance)

Chuyên môn Phần 2 do **Nguyễn Thành Long (20235142)** phụ trách, đóng vai trò là **Cổng kiểm soát chất lượng (Quality Gate)** khép kín giữa hạ tầng lưu trữ và các mô hình phân tích kinh tế lượng tiếp theo.

### 6.1. Kiến trúc Hợp đồng Dữ liệu (18 Quy tắc Pandera Schema Contracts)
Phân hệ xây dựng 4 lược đồ kiểm định nghiêm ngặt theo khung DAMA-DMBOK 6 chiều:
1. `MarketSeriesCleanSchema`: Ràng buộc giá dương ($P_t > 0$), không trùng lặp ngày, trục thời gian tăng đơn điệu và biên độ lợi suất thực tế.
2. `AlignedMarketDailySchema`: Ràng buộc 0.00% Null sau Forward-fill và bước nhảy thời gian tối đa $\le 10$ ngày.
3. `MacroMonthlySchema`: Đủ 120 tháng quan sát (2015–2024) và ràng buộc biên độ lạm phát, lãi suất.
4. `FactTimeseriesSchema`: Toàn vẹn khóa ngoại Star Schema, kiểm tra toàn vẹn hơn 12.900 bản ghi và bao quát 2 trường mở rộng `diff_value`, `stationary_value` (nullable=True) theo chuẩn `strict=True` phục vụ bàn giao dữ liệu cho Phần 3 và Phần 5.

### 6.2. Phát hiện Ngoại lai Động qua Rolling Hampel Filter (Robust Statistics)
* **Giải quyết bài toán:** Z-score $3\sigma$ cổ điển bị hiệu ứng Masking / Swamping khi gặp cú sốc lớn. Phân hệ triển khai **Rolling Hampel Filter** dựa trên Rolling Median và Rolling MAD ($\times 1.4826$), đạt Breakdown Point 50%.
* **Triết lý quản trị:** Không xóa bỏ điểm ngoại lai mà phân loại nguyên nhân và gắn cờ `OutlierFlag = 1`. Giúp nhận diện chính xác các sự kiện lịch sử như Dầu WTI âm ngày 21/04/2020 ($-60.17\%$) và khủng hoảng thanh khoản US10Y tháng 03/2020 ($+40.48\%$), bảo toàn dữ liệu cho kiểm định Chow test (Phần 4) và mô hình VAR (Phần 5).

### 6.3. Bộ Ba Trực Quan Hóa Sức Khỏe Dữ Liệu (Data Health Visualizations)
Tự động xuất 5 biểu đồ chất lượng cao (300 DPI) tại `reports/figures/`:
1. **Heatmap ma trận khuyết thiếu (`missing_matrix.png`):** Minh chứng lệch pha lịch HOSE/NYSE và hiệu quả lấp đầy của Forward-fill.
2. **Violin & Boxplot phân phối lợi suất (`return_distribution_yearly.png`):** Kiểm chứng tính chất phi chuẩn, đuôi dày (*Fat-tailed*) và gom cụm biến động (*Volatility clustering*) trong các năm 2020 và 2022.
3. **Dải băng trượt Hampel Bounds (`hampel_oil_wti.png`, `hampel_vnindex.png`, `hampel_sp500.png`):** Đường Trung vị trượt và dải tin cậy động $\pm 3\text{ MAD}$, làm nổi bật các cú sốc hệ thống.

### 6.4. Hướng dẫn Thực thi Phân hệ Data Governance

```bash
# 1. Chay kiem toan toan dien va xuat bien ban Data Health Certificate
python src/02_data_governance/quality_check.py

# 2. Quet ngoai lai dong bang Rolling Hampel Filter tren toan bo cac chuoi
python src/02_data_governance/outlier_detector.py

# 3. Sinh bo ba bieu do truc quan hoa suc khoe du lieu (reports/figures/)
python src/02_data_governance/visualize_data_health.py

# 4. Chay 12 Unit Tests kiem thu chat luong du lieu
python -m pytest tests/test_data_governance.py -v
```

### 6.5. Sản phẩm Đầu ra Bàn giao (Handoff Artifacts)
* **Chứng nhận nghiệm thu dữ liệu:** `reports/data_health_report.json` (máy đọc) và `reports/data_health_report.md` (trực quan) xác nhận **STATUS: VALIDATED** (8/8 targets PASSED, 0.00% Null, 0 orphan records).
* **Data Catalog & Lineage:** `src/02_data_governance/data_dictionary.md`.
* **Bộ ảnh đồ thị:** `reports/figures/*.png` sẵn sàng cho Báo cáo LaTeX và Dashboard Streamlit (Phần 8).

---

## 7. Biến Đổi Dữ Liệu, Kiểm Định Tính Dừng & Trực Quan Hóa Chẩn Đoán (Phần 3 - Stationarity & Bartlett Asymptotics)

Chuyên môn Phần 3 do **Vũ Hoàng Dương (202416175)** phụ trách, đóng vai trò là **Bộ tiền xử lý toán - kinh tế lượng cốt lõi**, chuyển hóa các chuỗi tài chính - vĩ mô gốc có xu thế trôi dạt thành các chuỗi dừng $I(0)$ chuẩn hóa, ngăn chặn triệt để hiện tượng hồi quy giả mạo (*Spurious Regression*) trước khi đưa vào Mô hình VAR đa biến (Phần 5).

### 7.1. Cơ Sở Lý Thuyết & Quy Chuẩn Kiểm Định Chéo (ADF vs KPSS)
* **Nguy cơ của chuỗi không dừng:** Chuỗi có xu thế trôi dạt (Stochastic Drift / Unit Root) làm mất tính ổn định của kỳ vọng và hiệp phương sai theo thời gian, khiến hai chuỗi độc lập hoàn toàn vẫn có hệ số tương quan ảo rất cao ($R^2 \approx 1$).
* **Quy tắc biến đổi có kiểm soát:** Không áp dụng máy móc phép biến đổi cho mọi chuỗi. Phân hệ định nghĩa chính sách biến đổi phù hợp (`src/03_stationarity/transformation_policy.md`):
  - Chuỗi mức giá dương (`VNINDEX`, `SP500`, `OIL_WTI`, `DXY`): Áp dụng sai phân log (`log_diff_value` tương đương log return).
  - Chuỗi lãi suất, điểm phần trăm (`US10Y`, `FEDFUNDS`): Áp dụng sai phân thường theo đơn vị gốc (`diff_value = X_t - X_{t-1}`).
  - Chuỗi vĩ mô lạm phát (`CPI`): Áp dụng sai phân log bậc 2 (`log_diff2_value`).
* **Chiến lược kiểm định chéo đối ngẫu (Dual Hypothesis Testing):**
  - **ADF test:** $H_0$: Chuỗi có nghiệm đơn vị (không dừng) $\to$ Đạt tính dừng khi $p < \alpha$ ($\alpha = 0.05$).
  - **KPSS test:** $H_0$: Chuỗi dừng quanh một hằng số $\to$ Đạt tính dừng khi $p \ge \alpha$.
  - **Nguyên tắc phân loại:** Chỉ xác nhận `stationary` khi **cả hai kiểm định cùng đồng thuận**. Nếu kết quả mâu thuẫn hoặc không đủ độ tin cậy thống kê (như chuỗi `FEDFUNDS`), hệ thống ghi nhận trung thực là `inconclusive`, kiên quyết không ép chuỗi vào danh sách đầu vào $I(0)$ của Phần 5.

### 7.2. Ý Nghĩa Tiệm Cận Của Công Thức Bartlett ($\pm 1.96 / \sqrt{T}$)
* Với giả thiết chuỗi là nhiễu trắng thuần túy (White Noise), các hệ số tự tương quan mẫu $\hat{\rho}_k$ tuân theo phân phối chuẩn tiệm cận: $\hat{\rho}_k \sim \mathcal{N}(0, 1/T)$.
* Khoảng tin cậy 95% tiệm cận Bartlett đóng vai trò là **ngưỡng chẩn đoán trực quan (Diagnostic Threshold)**:
  $$\text{Bartlett Band} = \left[ -\frac{1.96}{\sqrt{T}}, +\frac{1.96}{\sqrt{T}} \right]$$
* Bất kỳ độ trễ nào ($k \ge 1$) có cột tự tương quan vượt ra ngoài dải này được highlight cảnh báo màu cam (Amber), chứng minh chuỗi vẫn còn phụ thuộc thời gian (Autocorrelation) cần tiếp tục xử lý.

### 7.3. Bộ Ba Trực Quan Hóa Chẩn Đoán Tính Dừng (Plotly Interactive)
1. **Biểu đồ Trước ↔ Sau Biến đổi (`build_before_after_chart`):** Hai đồ thị con liên kết đồng bộ trục thời gian (`shared_xaxes=True`), giữ nguyên trục tung riêng biệt. Đường nét đứt màu hổ phách biểu diễn mốc 0 (đối với chuỗi sai phân) hoặc trung bình mẫu (đối với chuỗi mức), làm nổi bật sự chuyển đổi từ chuỗi trôi dạt sang chuỗi dao động dừng quanh 0.
2. **Interactive Correlogram ACF/PACF (`build_correlogram_chart`):** Hiển thị song song hàm tự tương quan (ACF) và tự tương quan riêng phần (PACF). Tích hợp dải bóng mờ trong suốt và đường nét đứt biểu diễn ngưỡng Bartlett $\pm 1.96/\sqrt{T}$. Tự động ẩn độ trễ $k=0$ để tối đa hóa tỷ lệ Data-to-Ink (Edward Tufte).
3. **Ma trận nhiệt p-value ADF vs KPSS (`build_pvalue_heatmap`):** Trực quan hóa chẩn đoán chéo theo bảng màu phân kỳ 3 trạng thái: Xanh lá (Đạt tiêu chuẩn), Đỏ nhạt (Chưa đạt), Xám (Thiếu dữ liệu). Mỗi ô hiển thị giá trị p-value thực tế kèm ký hiệu $\bigstar$ tại hàng được chọn bàn giao cho Phần 5.

### 7.4. Hướng Dẫn Sử Dụng & Tích Hợp Dành Cho Các Thành Viên Tiếp Theo

#### A. Dành cho Thành viên 5 (Mô hình VAR):
Lấy chuỗi dừng $I(0)$ chuẩn hóa thông qua SDK `DataLoader` mà không cần xử lý sai phân thủ công:
```python
from data_loader import DataLoader

with DataLoader() as loader:
    # Truy vấn chuỗi dừng I(0) dài ngày (long format) đã được kiểm định chéo
    df_stationary = loader.get_stationary_series(["VNINDEX", "SP500", "US10Y", "OIL_WTI"])
    
    # Chuyển đổi sang ma trận đa biến (wide format) sẵn sàng nạp vào statsmodels VAR:
    var_matrix = df_stationary.pivot(index="date", columns="indicator_key", values="stationary_value").dropna()
```

#### B. Dành cho Thành viên 8 (Web Dashboard):
Nhúng trực tiếp phân hệ chẩn đoán tính dừng vào Tab Chuyên môn của Dashboard tổng hợp:
```python
import streamlit as st
import sys
sys.path.insert(0, "src/03_stationarity")
from stationarity_dashboard import render_stationarity_dashboard

# Nhúng vào Tab của Streamlit
with st.tab("Kiểm định Tính Dừng"):
    render_stationarity_dashboard(in_tab=True)
```

#### C. Lệnh Thực thi Pipeline & Dashboard Độc lập:
```bash
# 1. Chạy pipeline biến đổi dữ liệu, kiểm định ADF/KPSS và lưu kết quả vào DuckDB
python src/03_stationarity/run_pipeline.py

# 2. Khởi chạy giao diện Stationarity Lab tương tác (Streamlit + Plotly)
streamlit run src/03_stationarity/stationarity_dashboard.py

# 3. Chạy toàn bộ 8 bài Unit Test của Phần 3
python -m pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v
```

### 7.5. Sản Phẩm Bàn Giao Của Phân Hệ (Handoff Artifacts)
* **Cơ sở dữ liệu DuckDB Gold:**
  - Bổ sung 2 cột `diff_value` và `stationary_value` trong bảng `fact_timeseries`.
  - Bảng chẩn đoán cấp chuỗi `p3_stationarity_diagnostics` (7 chuỗi đạt chuẩn $I(0)$: VNINDEX, SP500, OIL_WTI, US10Y, DXY, CPI, INDPRO).
  - Bảng lưu hệ số tự tương quan `p3_acf_pacf` kèm dải tin cậy Bartlett theo từng độ trễ.
* **Bộ ảnh đồ thị học thuật:** 7 biểu đồ Correlogram ACF/PACF chuẩn mực lưu tại `reports/figures/p03_stationarity/`.
* **Bộ kiểm thử tự động:** `tests/test_stationarity.py` & `tests/test_stationarity_visualization.py` đạt **8/8 tests passed (100%)**.

---

## 8. Phân Rã Chuỗi Thời Gian, Kiểm Định Điểm Gãy & Trực Quan Hóa Mùa Vụ (Phần 4 - Decomposition & Chow Test)

Chuyên môn Phần 4 do **Nguyễn Minh Tuấn (20232356)** phụ trách, tập trung bóc tách các chiều biến động dài hạn, tính mùa vụ chu kỳ và kiểm định tác động của các cú sốc vĩ mô lên cấu trúc chuỗi thời gian tài chính.

### 8.1. Thuật toán Phân rã Robust STL & Đối chứng Mô hình Tham số
* **Robust STL (LOESS Smoothing):** Áp dụng thuật toán LOESS kháng ngoại lai từ `statsmodels.tsa.seasonal` để phân rã 8 chuỗi chỉ số thành 3 thành phần cộng tính:
  $$Y_t = T_t + S_t + R_t$$
  - Chu kỳ mùa vụ: $s = 252$ phiên cho dữ liệu ngày giao dịch, $s = 12$ tháng cho dữ liệu vĩ mô.
  - Chuỗi đã hiệu chỉnh mùa vụ: $\text{Seasonally Adjusted} = Y_t - S_t$.
  - Sai số tái dựng cực tiểu ($\max |Y_t - (T_t + S_t + R_t)| \le 9.09 \times 10^{-13}$), bảo toàn toàn vẹn $100\%$ dữ liệu gốc.
* **Đối chứng Mô hình Tham số (Parametric Baseline):** Xây dựng baseline kết hợp xu thế đa thức bậc hai ($t + t^2$) và biến giả mùa vụ (11 biến giả tháng cho chuỗi ngày). Sai số RMSE và MAE của STL vượt trội hoàn toàn mô hình tham số cứng.

### 8.2. Kiểm định Điểm gãy Cấu trúc Chow Test trên Mô hình AR(1)
Thực hiện kiểm định Chow Test trên chuỗi tỷ suất sinh lời ($r_t$) nhằm phát hiện sự thay đổi cấu trúc mang tính thống kê tại 3 mốc sự kiện vĩ mô lớn:
1. `EVT_COVID19_CRASH` (11/03/2020)
2. `EVT_FED_RATE_HIKE_2022` (16/03/2022)
3. `EVT_VN_BOND_CRUNCH_2022` (06/10/2022)

Kết quả chỉ ra biến cố Covid-19 và chu kỳ tăng lãi suất Fed 2022 gây ra gãy cấu trúc có ý nghĩa thống kê cao ($p < 0.01$) trên các tài sản quốc tế (S&P 500, US10Y, CPI), trong khi VN-Index thể hiện tính trễ và biến động nội tại riêng biệt.

### 8.3. Bộ 32 Biểu đồ Tương tác Plotly (Offline Runtime)
Tại thư mục `reports/figures/04_decomposition/`, mỗi chỉ số trong 8 chỉ số sở hữu bộ 4 biểu đồ HTML tương tác cao cấp:
1. **STL 4-Panel Decomposition:** 4 tầng quan sát (Observed, Trend, Seasonal, Residual) liên kết chung trục hoành.
2. **Seasonal Subseries Plot:** Chia nhỏ các tháng/chu kỳ qua 10 năm theo nguyên lý thị giác Claus Wilke.
3. **Cycle Plot:** Đồ thị chu kỳ theo tháng biểu diễn biến động trung bình và dải biến thiên.
4. **Trend LOESS kèm Nhãn Sự kiện:** Đường xu thế bóc tách tích hợp chú thích các mốc khủng hoảng từ `dim_events`.

Tất cả các file HTML dùng chung thư viện `plotly.min.js` cục bộ, tải offline mượt mà không phụ thuộc internet.

### 8.4. Lệnh Thực thi & Kiểm thử Phần 4
```bash
# Thực thi pipeline phân rã, tính Chow test, cập nhật DuckDB và xuất biểu đồ
python src/04_decomposition/main.py

# Chạy toàn bộ 11 ca kiểm thử Phần 4
python -m pytest tests/test_chow_test.py tests/test_decomposition.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py -v
```

### 8.5. Sản phẩm Bàn giao Của Phân Hệ (Handoff Artifacts)
* **CSDL DuckDB Gold (`financial_macro.duckdb`):**
  - Bảng `fact_decomposition`: 12.914 dòng chứa đầy đủ các trường `trend_component`, `seasonal_component`, `residual_component`, `seasonally_adjusted`.
  - Bảng `fact_chow_test`: 21 bản ghi lưu giá trị kiểm định $F$, $p\text{-value}$, bậc tự do và cờ ý nghĩa thống kê.
* **Báo cáo chuyên môn:** `reports/chapters/04_decomposition.tex` và `reports/04_decomposition_implementation_report.md`.
* **Bộ kiểm thử tự động:** 11 ca unit/integration test đạt **100% Passed**.

---

## 9. Trực Quan Hóa Khám Phá (EDA) & Giám Sát Thị Trường Tài Chính - Vĩ Mô (Phần 6 - Market Viz)

Chuyên môn Phần 6 do **Lưu Phúc Bảo (202416131 - Nhóm trưởng)** phụ trách, đóng vai trò là cây cầu nối thị giác tương tác giữa hồ dữ liệu Medallion Lakehouse (Phần 1), chứng nhận chất lượng Pandera (Phần 2) với các mô hình kinh tế lượng chuyên sâu (Phần 3, 4, 5).

### 8.1. Ba Trụ Cột Lý Thuyết Thị Giác Học Thuật Chuẩn Mực
Toàn bộ hệ thống đồ họa tương tác tuân thủ nghiêm ngặt các nguyên lý thiết kế kinh điển:
1. **Edward Tufte (1983) - Tối đa hóa tỷ lệ Data-to-Ink:** Loại bỏ triệt để rác đồ họa ("Chartjunk"), giảm độ đậm đường lưới ($\alpha = 0.15 - 0.20$), gán nhãn trực tiếp (*Direct Labeling*) giá đóng cửa mới nhất và tên sự kiện ngay trên đường đồ thị thay vì bắt mắt dịch chuyển sang bảng chú giải.
2. **Claus O. Wilke (2019) - Chuẩn mực bảng màu khoa học:** Bắt buộc sử dụng bảng màu phân kỳ **Coolwarm (Diverging)** cho ma trận tương quan (Xanh navy tại -1.0, Trắng ngà tại 0.0, Đỏ thẫm tại +1.0). Tuyệt đối bài trừ bảng màu Cầu vồng (Rainbow/Jet) do độ sáng không đơn điệu. Mã hóa màu nến chuẩn tài chính: Bullish Green (`#00A86B`) và Bearish Red (`#D32F2F`).
3. **Stephen Few (2006, 2013) - Phân cấp thị giác & Thiết kế Dashboard:** Bố cục không gian theo thứ tự ưu tiên nhận thức (Top KPI Cards $\to$ Nến trung tâm $\to$ Ma trận tương quan & Violin Plot song song). Hiện thực hóa cơ chế lọc liên kết **Linked Views (Brush-and-Link)** phân tầng Master - Detail.

### 8.2. Bộ Tứ Trực Quan Hóa Khám Phá Chuyên Nghiệp (300 DPI)
Hệ thống tự động xuất 4 biểu đồ độ phân giải cao tại `reports/figures/`:
1. **Biểu đồ nến kỹ thuật OHLCV & Volume Subplot (`p06_candlestick_vnindex.png`):** Tầng 1 thể hiện nến Nhật, đường xu hướng SMA 20, SMA 50 và dải biến động Bollinger Bands ($20, 2\sigma$); tầng 2 thể hiện cột khối lượng mã hóa màu theo phiên tăng/giảm. Tích hợp công cụ gộp nến Resampling (Daily $\to$ Weekly $\to$ Monthly).
2. **Ma trận tương quan động lăn Heatmap (`p06_rolling_correlation_heatmap.png`):** Ma trận tương quan chéo $5 \times 5$ giữa VN-Index, S&P 500, Dầu WTI, US10Y và DXY qua cửa sổ trượt $W=60$ phiên, hiển thị số liệu 2 chữ số thập phân trên từng ô kèm chữ tự động đảo màu tương phản.
3. **Phân phối lợi suất Violin Plot tích hợp Boxplot nhúng (`p06_return_distribution_violin.png`):** So sánh hình thái biến động qua 4 chu kỳ kinh tế mẫu (Bình thường mới, Đại dịch Covid-19, Thắt chặt tiền tệ 2022-2023, Phục hồi 2024), khắc phục triệt để nhược điểm "giấu rủi ro đuôi" (Fat tails / Leptokurtic) của biểu đồ cột trung bình.
4. **Lọc liên kết Linked Views đối với biến cố vĩ mô (`p06_macro_event_linked_view.png`):** Cơ chế Brush-and-Link đồng bộ giữa biểu đồ toàn cảnh 10 năm (Master Overview) và cửa sổ phóng to $\pm 14$ ngày (Detail Zoom View) đối với cú sốc Covid-19 (03/2020), tự động đo lường Lợi suất tích lũy, Realized Volatility và Max Drawdown.

### 8.3. Hướng Dẫn Thực Thi Phân Hệ Market Viz
Bạn có thể chạy thử nghiệm độc lập từng cấu phần hoặc xuất toàn bộ tài nguyên:

```bash
# 1. Chạy demo biểu đồ nến OHLCV & Volume Subplot (Hỗ trợ tham số --asset, --timeframe D/W/M, --show)
python src/06_market_viz/candlestick.py --asset VNINDEX --timeframe D

# 2. Chạy demo ma trận tương quan động Rolling Correlation (Hỗ trợ --window 30/60/90/180)
python src/06_market_viz/correlation.py --window 60

# 3. Chạy demo phân phối lợi suất Violin Plot & Ridgeline KDE
python src/06_market_viz/distribution.py --group-by regime

# 4. Chạy demo lọc liên kết Linked Views phân tích cú sốc vĩ mô
python src/06_market_viz/events_linked.py --event EVT_COVID19_CRASH

# 5. Tự động kết xuất toàn bộ 4 ảnh biểu đồ độ phân giải cao vào reports/figures/
python src/06_market_viz/export_figures.py

# 6. Chạy bộ kiểm thử tự động 26 tests của Phần 6
python -m pytest tests/test_market_viz.py -v
```

### 8.4. Đóng Gói Component Sẵn Sàng Tích Hợp Streamlit Dashboard (Phần 8)
Thành viên phụ trách Web Dashboard (TV 7) có thể nhúng trực tiếp toàn bộ giao diện khám phá thị trường làm Tab 1 chỉ với 3 dòng lệnh:

```python
import streamlit as st
from src.06_market_viz import render_market_explorer

# Nhúng toàn bộ giao diện chuẩn Stephen Few vào Tab 1 của ứng dụng
render_market_explorer()
```

### 9.5. Sản Phẩm Bàn Giao Của Phân Hệ (Handoff Artifacts)
* **Báo cáo chuyên môn & tiến độ chi tiết:** `BaoCao_TienDo_Market_Viz.tex` (bản in LaTeX học thuật đầy đủ bìa, mục lục, bảng biểu, hình vẽ và 5 câu hỏi vấn đáp) và `BaoCao_TienDo_Market_Viz.md` (định dạng Markdown trực quan).
* **Bộ 4 ảnh biểu đồ chất lượng cao:** `reports/figures/p06_*.png`.
* **Bộ kiểm thử tự động:** `tests/test_market_viz.py` đạt **26/26 tests passed (100%)**.

---

## 10. Bàn Giao Cho Các Chuyên Đề Tiếp Theo (Phần 5, Phần 7, Phần 8)

* **Phần 5 (Mô hình VAR - TV 5):** Gọi trực tiếp `loader.get_stationary_series(...)` để nhận ma trận chuỗi dừng $I(0)$ chuẩn hóa đã kiểm định chéo ADF/KPSS từ Phần 3, truy vấn `fact_decomposition` lấy chuỗi đã khử mùa vụ từ Phần 4, kết hợp dữ liệu ASOF JOIN vĩ mô và ma trận tương quan động rolling (Phần 6).
* **Phần 7 (Mô phỏng kịch bản - TV 6):** Sử dụng các mốc chu kỳ kinh tế `ECONOMIC_REGIMES`, kết quả kiểm định điểm gãy `fact_chow_test` (Phần 4) và thông số đo lường tác động sự kiện (`calculate_event_window_metrics`) để mô phỏng kịch bản sốc chính sách.
* **Phần 8 (Web Dashboard - TV 7):** Tích hợp component `StationarityDashboardComponent` (Phần 3) làm Tab Kiểm định Tính Dừng, bộ 32 biểu đồ HTML phân rã mùa vụ (Phần 4) và component `MarketExplorerComponent` (Phần 6) làm Tab Giám sát Thị trường & EDA trung tâm của toàn bộ ứng dụng web.
