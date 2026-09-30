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
   - Dong bo lich giao dich lech nhau giua san HOSE va NYSE bang forward-fill (ffill).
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
|   |-- 03_stationary_process/      # Phần 3: Kiểm định tính dừng & đồng tích hợp (TV 3)
|   |-- 04_trend_seasonality/       # Phần 4: Phân rã xu thế & biến động mùa vụ (TV 4)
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
|       |-- p06_candlestick_vnindex.png           # Biểu đồ nến OHLCV & Volume Subplot VN-Index (2023-2024)
|       |-- p06_rolling_correlation_heatmap.png   # Ma trận tương quan động 60 phiên (Coolwarm Wilke)
|       |-- p06_return_distribution_violin.png    # Phân phối lợi suất Violin theo 4 chu kỳ kinh tế
|       +-- p06_macro_event_linked_view.png       # Biểu đồ lọc liên kết Linked Views cú sốc Covid-19
|-- tests/
|   |-- test_data_engineering.py    # Bộ kiểm thử 11 Unit Tests cho Data Pipeline (Phần 1)
|   |-- test_data_governance.py     # Bộ kiểm thử 12 Unit Tests cho Data Governance (Phần 2)
|   +-- test_market_viz.py          # Bộ kiểm thử 26 Unit Tests cho Market Viz & EDA (Phần 6)
|-- BaoCao_TienDo_Market_Viz.tex    # Báo cáo chuyên môn & tiến độ chi tiết Phần 6 (LaTeX)
|-- BaoCao_TienDo_Market_Viz.md     # Báo cáo chuyên môn định dạng Markdown trực quan
|-- BaoCao.tex                      # Báo cáo LaTeX chính của đề tài (53 trang)
|-- BaoCao.pdf                      # Bản in PDF hoàn thiện của báo cáo
|-- requirements.txt                # Danh sách thư viện Python cần thiết
+-- README.md                       # Hướng dẫn sử dụng và bàn giao dự án
```

---

## 3. Hướng Dẫn Cài Đặt & Thực Thi Pipeline

### 3.1. Cài đặt môi trường
Yêu cầu Python $\ge$ 3.10 (khuyến nghị Python 3.12 hoặc 3.14). Cài đặt các thư viện phụ thuộc:

```bash
pip install -r requirements.txt
```

### 3.2. Chạy toàn bộ Pipeline dữ liệu (Từ Bronze đến Gold)

Bạn có thể chạy tuần tự 3 bước sau để tự động tải dữ liệu và xây dựng lại CSDL DuckDB:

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

Dự án trang bị hệ thống kiểm thử tự động toàn diện gồm **49 ca kiểm thử** bao phủ cả 3 phân hệ đã hoàn thành:

```bash
# Kiểm thử toàn bộ dự án (49 tests)
python -m pytest -v

# Kiểm thử riêng phân hệ Data Engineering (Phần 1 - 11 tests)
python -m pytest tests/test_data_engineering.py -v

# Kiểm thử riêng phân hệ Data Governance (Phần 2 - 12 tests)
python -m pytest tests/test_data_governance.py -v

# Kiểm thử riêng phân hệ Market Viz & EDA (Phần 6 - 26 tests)
python -m pytest tests/test_market_viz.py -v
```

Kết quả: **49/49 tests passed (100%)** trong thời gian chỉ **3.21 giây**.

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
4. `FactTimeseriesSchema`: Toàn vẹn khóa ngoại Star Schema và kiểm tra toàn vẹn hơn 12.900 bản ghi.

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

## 7. Trực Quan Hóa Khám Phá (EDA) & Giám Sát Thị Trường Tài Chính - Vĩ Mô (Phần 6 - Market Viz)

Chuyên môn Phần 6 do **Lưu Phúc Bảo (202416131 - Nhóm trưởng)** phụ trách, đóng vai trò là cây cầu nối thị giác tương tác giữa hồ dữ liệu Medallion Lakehouse (Phần 1), chứng nhận chất lượng Pandera (Phần 2) với các mô hình kinh tế lượng chuyên sâu (Phần 3, 4, 5).

### 7.1. Ba Trụ Cột Lý Thuyết Thị Giác Học Thuật Chuẩn Mực
Toàn bộ hệ thống đồ họa tương tác tuân thủ nghiêm ngặt các nguyên lý thiết kế kinh điển:
1. **Edward Tufte (1983) - Tối đa hóa tỷ lệ Data-to-Ink:** Loại bỏ triệt để rác đồ họa ("Chartjunk"), giảm độ đậm đường lưới ($\alpha = 0.15 - 0.20$), gán nhãn trực tiếp (*Direct Labeling*) giá đóng cửa mới nhất và tên sự kiện ngay trên đường đồ thị thay vì bắt mắt dịch chuyển sang bảng chú giải.
2. **Claus O. Wilke (2019) - Chuẩn mực bảng màu khoa học:** Bắt buộc sử dụng bảng màu phân kỳ **Coolwarm (Diverging)** cho ma trận tương quan (Xanh navy tại -1.0, Trắng ngà tại 0.0, Đỏ thẫm tại +1.0). Tuyệt đối bài trừ bảng màu Cầu vồng (Rainbow/Jet) do độ sáng không đơn điệu. Mã hóa màu nến chuẩn tài chính: Bullish Green (`#00A86B`) và Bearish Red (`#D32F2F`).
3. **Stephen Few (2006, 2013) - Phân cấp thị giác & Thiết kế Dashboard:** Bố cục không gian theo thứ tự ưu tiên nhận thức (Top KPI Cards $\to$ Nến trung tâm $\to$ Ma trận tương quan & Violin Plot song song). Hiện thực hóa cơ chế lọc liên kết **Linked Views (Brush-and-Link)** phân tầng Master - Detail.

### 7.2. Bộ Tứ Trực Quan Hóa Khám Phá Chuyên Nghiệp (300 DPI)
Hệ thống tự động xuất 4 biểu đồ độ phân giải cao tại `reports/figures/`:
1. **Biểu đồ nến kỹ thuật OHLCV & Volume Subplot (`p06_candlestick_vnindex.png`):** Tầng 1 thể hiện nến Nhật, đường xu hướng SMA 20, SMA 50 và dải biến động Bollinger Bands ($20, 2\sigma$); tầng 2 thể hiện cột khối lượng mã hóa màu theo phiên tăng/giảm. Tích hợp công cụ gộp nến Resampling (Daily $\to$ Weekly $\to$ Monthly).
2. **Ma trận tương quan động lăn Heatmap (`p06_rolling_correlation_heatmap.png`):** Ma trận tương quan chéo $5 \times 5$ giữa VN-Index, S&P 500, Dầu WTI, US10Y và DXY qua cửa sổ trượt $W=60$ phiên, hiển thị số liệu 2 chữ số thập phân trên từng ô kèm chữ tự động đảo màu tương phản.
3. **Phân phối lợi suất Violin Plot tích hợp Boxplot nhúng (`p06_return_distribution_violin.png`):** So sánh hình thái biến động qua 4 chu kỳ kinh tế mẫu (Bình thường mới, Đại dịch Covid-19, Thắt chặt tiền tệ 2022-2023, Phục hồi 2024), khắc phục triệt để nhược điểm "giấu rủi ro đuôi" (Fat tails / Leptokurtic) của biểu đồ cột trung bình.
4. **Lọc liên kết Linked Views đối với biến cố vĩ mô (`p06_macro_event_linked_view.png`):** Cơ chế Brush-and-Link đồng bộ giữa biểu đồ toàn cảnh 10 năm (Master Overview) và cửa sổ phóng to $\pm 14$ ngày (Detail Zoom View) đối với cú sốc Covid-19 (03/2020), tự động đo lường Lợi suất tích lũy, Realized Volatility và Max Drawdown.

### 7.3. Hướng Dẫn Thực Thi Phân Hệ Market Viz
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

### 7.4. Đóng Gói Component Sẵn Sàng Tích Hợp Streamlit Dashboard (Phần 8)
Thành viên phụ trách Web Dashboard (TV 7) có thể nhúng trực tiếp toàn bộ giao diện khám phá thị trường làm Tab 1 chỉ với 3 dòng lệnh:

```python
import streamlit as st
from src.06_market_viz import render_market_explorer

# Nhúng toàn bộ giao diện chuẩn Stephen Few vào Tab 1 của ứng dụng
render_market_explorer()
```

### 7.5. Sản Phẩm Bàn Giao Của Phân Hệ (Handoff Artifacts)
* **Báo cáo chuyên môn & tiến độ chi tiết:** `BaoCao_TienDo_Market_Viz.tex` (bản in LaTeX học thuật đầy đủ bìa, mục lục, bảng biểu, hình vẽ và 5 câu hỏi vấn đáp) và `BaoCao_TienDo_Market_Viz.md` (định dạng Markdown trực quan).
* **Bộ 4 ảnh biểu đồ chất lượng cao:** `reports/figures/p06_*.png`.
* **Bộ kiểm thử tự động:** `tests/test_market_viz.py` đạt **26/26 tests passed (100%)**.

---

## 8. Bàn Giao Cho Các Chuyên Đề Tiếp Theo (Phần 3 - Phần 8)

* **Phần 3 (Kiểm định tính dừng - TV 3) & Phần 4 (Phân rã STL - TV 4):** Sử dụng `DataLoader` để lấy chuỗi lợi suất sạch và các mốc sự kiện kinh tế đã được gắn nhãn `OutlierFlag`.
* **Phần 5 (Mô hình VAR - TV 5):** Sử dụng ma trận chuỗi dừng $I(0)$, dữ liệu ASOF JOIN vĩ mô và ma trận tương quan động rolling.
* **Phần 7 (Mô phỏng kịch bản - TV 6):** Sử dụng các mốc chu kỳ kinh tế `ECONOMIC_REGIMES` và thông số đo lường tác động sự kiện (`calculate_event_window_metrics`) để mô phỏng kịch bản sốc.
* **Phần 8 (Web Dashboard - TV 7):** Tích hợp component `MarketExplorerComponent` làm Tab Giám sát Thị trường & EDA trung tâm của toàn bộ ứng dụng web.
