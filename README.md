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
|   |-- 02_data_governance/         # Phan 2: Kiem dinh chat luong Pandera & Data Catalog (TV 2)
|   |-- 03_stationary_process/      # Phan 3: Kiem dinh tinh dung & dong tich hop (TV 3)
|   |-- 04_trend_seasonality/       # Phan 4: Phan ra xu the & bien dong mua vu (TV 4)
|   |-- 05_multidim_var/            # Phan 5: Mo hinh VAR & Granger Causality (TV 5)
|   |-- 06_market_viz/              # Phan 6: Bieu do nen ky thuat & EDA thi truong (Nhóm trưởng)
|   |-- 07_scenario_sim_viz/        # Phan 7: Mo phong kich ban kinh te & PyVis Network (TV 6)
|   +-- 08_web_dashboard/           # Phan 8: Dashboard tong hop Streamlit (TV 7)
|-- tests/
|   +-- test_data_engineering.py    # Bo kiem thu tu dong 11 Unit Tests (pytest)
|-- BaoCao.tex                      # Bao cao LaTeX chinh cua de tai
|-- BaoCao.pdf                      # Ban in PDF hoan thien cua bao cao
|-- requirements.txt                # Danh sach thu vien Python can thiet
+-- README.md                       # Huong dan su dung va ban giao du an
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
# Buoc 1: Crawl du lieu tho tu API ve data/01_bronze/
python src/01_data_engineering/ingest_raw.py

# Buoc 2: Lam sach, dong bo lich giao dich va xuat ra Parquet + Hive-style partitions
python src/01_data_engineering/clean_transform.py

# Buoc 3: Khoi tao Star Schema, Views va nap du lieu vao DuckDB Gold
python src/01_data_engineering/build_lakehouse.py
```

### 3.3. Pipeline nạp dữ liệu tăng dần (Incremental Ingestion)

Pipeline kiểm tra Watermark (`MAX(full_date)`) trong CSDL và thực thi merge dữ liệu mới mà không cần full refresh:

```bash
python src/01_data_engineering/ingest_incremental.py
```

### 3.4. Chạy kiểm thử tự động (Unit Tests)

Dự án trang bị bộ **11 bài unit test** bao phủ 100% các thành phần dữ liệu, schema, views, tính năng nạp tăng dần và Zero-copy Arrow streaming:

```bash
# Chay bang pytest
python -m pytest tests/test_data_engineering.py -v
```

Kết quả: **11/11 tests passed (100%)** trong thời gian dưới **0.9 giây**.

---

## 4. Hướng Dẫn Sử Dụng SDK `DataLoader` Dành Cho Cả Nhóm

Các thành viên phụ trách các phần phân tích sau (P2 đến P8) **không cần viết code kết nối database phức tạp**, chỉ cần import lớp `DataLoader` và sử dụng trong context manager:

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/01_data_engineering")

from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Lay chuoi nen OHLCV VN-INDEX phuc vu EDA (Phan 6)
    df_vn = loader.get_indicator("VNINDEX", start="2020-01-01", end="2024-12-31")

    # 2. Lay ma tran log return da dong bo theo ngay giua VN va My (Phan 3, 4, 5)
    df_returns = loader.get_aligned_returns(["VNINDEX", "SP500", "OIL_WTI"], freq="D")

    # 3. Lay du lieu can chinh da tan so qua toan tu ASOF JOIN khong ro ri tuong lai (Phan 5)
    df_asof = loader.get_asof_aligned(start="2020-01-01")

    # 4. Lay dac trung ky thuat tinh toan day xuong CSDL (Pushdown Window Functions)
    df_feat = loader.get_technical_features("VNINDEX")

    # 5. Truy van Zero-copy Arrow IPC memory streaming khong ton RAM
    table_arrow = loader.query_arrow("SELECT * FROM fact_timeseries LIMIT 1000;")

    # 6. Lay danh sach cac moc su kien kinh te lon cho kiem dinh Chow test (Phan 4)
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

## 6. Kế Hoạch Bàn Giao (Handoff) Cho Phần 2 (Thành viên 2)

- **Hạ tầng đã sẵn sàng:** Toàn bộ dữ liệu Bronze (CSV), Silver (Parquet đơn bản và Hive-style Partitioned) và Gold (`financial_macro.duckdb`) đã hoàn tất và được bảo vệ bởi 11 unit tests.
- **Bàn giao cho Thành viên 2 (Data Governance):**
  - Sử dụng tệp `data/02_silver/` và CSDL DuckDB Gold để xây dựng bộ kiểm định chất lượng tự động bằng thư viện **Pandera** theo khung DAMA-DMBOK 6 chiều.
  - Khởi tạo Data Catalog, từ điển dữ liệu (Data Dictionary) và sơ đồ dòng dữ liệu (Data Lineage).
