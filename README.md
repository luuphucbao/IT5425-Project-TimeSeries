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
> **Đề tài:** Xây dựng Hệ thống Thu thập, Hồ Dữ liệu Đa tầng (Time-Series Lakehouse) và Phân tích Kinh tế lượng Chuỗi Thời gian Đa biến cho Thị trường Tài chính Việt Nam  
> **Giai đoạn dữ liệu:** 10 năm (01/01/2015 – 31/12/2024)

---

## 1. Tổng Quan Kiến Trúc Hồ Dữ Liệu (Medallion Lakehouse)

Dự án áp dụng kiến trúc hồ dữ liệu 3 tầng (**Bronze $\to$ Silver $\to$ Gold**) nhằm đảm bảo tính toàn vẹn, hiệu năng truy vấn phân tích cao (OLAP) và ngăn ngừa hoàn toàn hiện tượng rò rỉ dữ liệu tương lai (*No Look-ahead Bias*):

```text
[Nguon API Mo]
   |-- vnstock (VCI/SSI)  --> VN-INDEX
   |-- yfinance           --> S&P 500, Dau tho WTI, Trai phieu US10Y, USD Index (DXY)
   +-- FRED St. Louis Fed --> CPI My, Lai suat Fed Funds, San xuat cong nghiep (INDPRO)
         |
         v
[01_Bronze (Raw Data)]
   Luu tru nguyen ban cac file CSV tho theo tung nguon tai lieu.
         |
         v
[02_Silver (Cleaned & Aligned Parquet)]
   - Chuan hoa kieu du lieu so, ngay thang.
   - Tinh daily return va log return: r_t = ln(P_t / P_{t-1}).
   - Dong bo lich giao dich lech nhau giua san HOSE va NYSE bang forward-fill (ffill).
   - Xuat dinh dang cot Apache Parquet toi uu dung luong nen.
         |
         v
[03_Gold (DuckDB Star Schema Lakehouse)]
   - Database tap trung: data/03_gold/financial_macro.duckdb
   - Dinh nghia Star Schema gom 3 bang chieu (dim_date, dim_indicator, dim_events)
     va 1 bang Fact trung tam (fact_timeseries) voi hon 12.900 ban ghi.
```

---

## 2. Cấu Trúc Thư Mục Dự Án

```text
IT5425-Project-TimeSeries/
|-- data/
|   |-- 01_bronze/                  # Du lieu CSV tho crawl tu cac API
|   |-- 02_silver/                  # Du lieu sach da dong bo dang Apache Parquet
|   +-- 03_gold/                    # CSDL DuckDB: financial_macro.duckdb
|-- src/
|   |-- 01_data_engineering/        # PHAN 1: DATA PIPELINE & LAKEHOUSE (NHOM TRUONG)
|   |   |-- __init__.py
|   |   |-- config.py               # Cau hinh danh muc chi so, duong dan, moc thoi gian
|   |   |-- ingest_raw.py           # Crawl du lieu tu vnstock, yfinance, FRED ve Bronze
|   |   |-- clean_transform.py      # Lam sach, ffill dong bo lich, xuat Parquet Silver
|   |   |-- schema.sql              # DDL dinh nghia Star Schema cho DuckDB
|   |   |-- build_lakehouse.py      # Nap du lieu Parquet vao DuckDB Gold
|   |   |-- data_loader.py          # SDK tien ich cho cac thanh vien khac truy van
|   |   +-- benchmark_olap.py       # Do luong toc do DuckDB vs SQLite vs Pandas
|   |-- 02_data_governance/         # Phan 2: Kiem dinh chat luong Pandera (TV 2)
|   |-- 03_stationary_process/      # Phan 3: Kiem dinh tinh dung & dong tich hop (TV 3)
|   |-- 04_trend_seasonality/       # Phan 4: Phan ra xu the & bien dong mua vu (TV 4)
|   |-- 05_multidim_var/            # Phan 5: Mo hinh VAR & Granger Causality (TV 5)
|   |-- 06_market_viz/              # Phan 6: Bieu do nen ky thuat & EDA thi truong (Nhóm trưởng)
|   |-- 07_scenario_sim_viz/        # Phan 7: Mo phong kich ban kinh te (TV 6)
|   +-- 08_web_dashboard/           # Phan 8: Dashboard tong hop Streamlit (TV 7)
|-- tests/
|   +-- test_data_engineering.py    # Bo kiem thu tu dong (Unit Tests)
|-- requirements.txt                # Danh sach thu vien Python can thiet
+-- README.md                       # Huong dan su dung va ban giao du an
```

---

## 3. Hướng Dẫn Cài Đặt & Thực Thi Pipeline

### 3.1. Cài đặt môi trường
Yêu cầu Python $\ge$ 3.10 (khuyến nghị Python 3.12 hoặc 3.14). Cài đặt các thư viện phụ thuộc:

```bash
pip install -r requirements.txt
```

### 3.2. Chạy toàn bộ Pipeline dữ liệu (Từ Bronze đến Gold)

Bạn có thể chạy tuần tự 3 bước sau để tự động tải dữ liệu mới nhất và xây dựng lại CSDL DuckDB:

```bash
# Buoc 1: Crawl du lieu tho tu API ve data/01_bronze/
python src/01_data_engineering/ingest_raw.py

# Buoc 2: Lam sach, dong bo lich giao dich va xuat ra data/02_silver/*.parquet
python src/01_data_engineering/clean_transform.py

# Buoc 3: Khoi tao Star Schema va nap du lieu vao DuckDB Gold
python src/01_data_engineering/build_lakehouse.py
```

### 3.3. Chạy kiểm thử tự động (Unit Tests)

Dự án có sẵn bộ 6 bài unit test kiểm tra tính toàn vẹn của dữ liệu và CSDL:

```bash
# Cach 1: Chay truc tiep bang Python
python tests/test_data_engineering.py

# Cach 2: Chay bang pytest
python -m pytest tests/test_data_engineering.py -v
```

---

## 4. Hướng Dẫn Sử Dụng SDK `DataLoader` Dành Cho Cả Nhóm

Các thành viên phụ trách các phần phân tích sau (P2 đến P8) **không cần viết code kết nối database phức tạp**, chỉ cần import lớp `DataLoader`:

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/01_data_engineering")

from data_loader import DataLoader

# Khoi tao loader ket noi read-only toi DuckDB Lakehouse
loader = DataLoader()

# 1. Lay chuoi gia day du kem nen OHLCV (Danh cho Phan 6 EDA)
df_vn = loader.get_indicator("VNINDEX", start="2020-01-01", end="2024-12-31")

# 2. Lay ma tran log return da dong bo theo ngay giua VN va My (Danh cho Phan 3, 4, 5)
df_returns = loader.get_aligned_returns(["VNINDEX", "SP500", "OIL_WTI"], freq="D")

# 3. Lay bo du lieu thang hop nhat kem bien vi mo (Danh cho mo hinh VAR o Phan 5)
df_var = loader.get_aligned_returns(freq="M")

# 4. Lay danh sach cac moc su kien kinh te lon (Danh cho kiem dinh Chow test o Phan 3, 4)
df_events = loader.get_events()

# 5. Chay cau lenh SQL OLAP truc tiep voi toc do duoi 5ms
df_custom = loader.query("""
    SELECT d.year, AVG(f.raw_value) AS gia_dau_tb
    FROM fact_timeseries f
    JOIN dim_date d ON f.date_key = d.date_key
    WHERE f.indicator_key = 'OIL_WTI'
    GROUP BY d.year
    ORDER BY d.year;
""")

loader.close()
```

---

## 5. Kết Quả Đo Lường Hiệu Năng Thực Nghiệm (Mục 2.1 Báo Cáo)

Chạy script benchmark thực nghiệm:
```bash
python src/01_data_engineering/benchmark_olap.py
```

### 5.1. So sánh dung lượng lưu trữ
| Định dạng / Hệ thống | Dung lượng (KB) | Tỷ lệ so với CSV gốc |
| :--- | :---: | :---: |
| CSV Raw (Bronze) | 1.049 KB | 100.0% |
| SQLite Database | 1.220 KB | 116.3% |
| **Apache Parquet (Silver)** | **940 KB** | **89.7%** *(Nén tốt nhất)* |
| DuckDB Database (Gold) | 8.460 KB | Tích hợp sẵn 4 bảng Star Schema |

### 5.2. So sánh tốc độ xử lý truy vấn phân tích (OLAP Aggregation)
| Tác vụ truy vấn (Query) | DuckDB (ms) | SQLite (ms) | Pandas in-memory (ms) | Tốc độ vượt trội của DuckDB |
| :--- | :---: | :---: | :---: | :---: |
| **Q1:** Aggregation toàn bộ bảng Fact | **1.98 ms** | 1.62 ms | 3.43 ms | Nhanh hơn Pandas 1.7x |
| **Q2:** Star Schema Join (Fact $\times$ Dim) | **4.62 ms** | 7.04 ms | 4.37 ms | Nhanh hơn SQLite 1.5x |
| **Q3:** Lọc VN-Index + Gom nhóm theo tháng (2020–2024) | **1.64 ms** | 285.86 ms | 4.87 ms | **Nhanh hơn SQLite 174x**, hơn Pandas 3x |

---

## 6. Kế Hoạch Bàn Giao (Handoff) Cho Phần 2 (Thành viên 2)

- **Hạ tầng đã sẵn sàng:** Toàn bộ dữ liệu Bronze (CSV), Silver (Parquet) và Gold (`financial_macro.duckdb`) đã hoàn tất và được kiểm thử tự động.
- **Bàn giao cho Thành viên 2 (Data Governance):**
  - Sử dụng tệp `data/02_silver/*.parquet` và DuckDB để xây dựng bộ kiểm định chất lượng tự động bằng thư viện **Pandera** (kiểm tra phân phối, chặn giá âm, kiểm tra tính liên tục của chuỗi thời gian).
  - Khởi tạo Data Catalog và từ điển dữ liệu (Data Dictionary).
