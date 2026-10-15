# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P01

> **Chuyên đề:** Kỹ nghệ Dữ liệu Nâng cao, Hồ Dữ liệu Phân tầng (Medallion Lakehouse), Pipeline Nạp Tăng dần & Tối ưu Truy vấn DuckDB OLAP  
> **Phụ trách:** Lưu Phúc Bảo (MSSV: 202416131 - Nhóm trưởng)  
> **Trạng thái:** ✅ Đã hoàn thành 100% (11/11 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Cơ sở dữ liệu DuckDB Gold (`data/03_gold/financial_macro.duckdb` - 19.9 MB):**
  * `dim_date`: 3.653 ngày quan sát (01/01/2015 – 31/12/2024).
  * `dim_indicator`: 8 danh mục chỉ số thị trường và vĩ mô chuẩn hóa.
  * `dim_events`: 3 mốc sự kiện kinh tế lớn (Covid-19, Fed tăng lãi suất 2022, Khủng hoảng TPDN VN 2022).
  * `fact_timeseries`: 12.914 bản ghi trung tâm chuẩn hóa Star Schema.
  * `v_market_macro_asof`: View nối ASOF JOIN căn chỉnh đa tần suất không rò rỉ dữ liệu tương lai.
  * `v_technical_window_features`: View tính toán đẩy xuống CSDL (Pushdown Computation) cho SMA-20, SMA-50, Rolling Volatility, Lagged Returns.
- **Kho tệp cột Apache Parquet Silver (`data/02_silver/`):**
  * `partitioned/`: 80 phân vùng Hive-style (`indicator={key}/year={YYYY}/data.parquet`) nén Snappy hỗ trợ Partition Pruning.
  * `market_daily.parquet`: 2.608 phiên giao dịch đã forward-fill đồng bộ lịch HOSE/NYSE.
  * `macro_monthly.parquet`: 120 tháng vĩ mô hợp nhất (CPI, FEDFUNDS, INDPRO).
- **Kho dữ liệu thô Bronze (`data/01_bronze/*.csv`):** 8 tệp CSV bất biến làm Audit Trail.
- **SDK Dùng Chung:** `src/01_data_engineering/data_loader.py` cung cấp lớp `DataLoader`.
- **Bộ kiểm thử tự động:** `tests/test_data_engineering.py` (11 ca kiểm thử, 100% pass).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

Toàn bộ thành viên từ Phần 2 đến Phần 8 **không cần viết code kết nối database phức tạp**, chỉ cần import lớp `DataLoader` và sử dụng an toàn qua context manager:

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

    # 8. Lấy chuỗi phân rã Robust STL và chuỗi đã khử mùa vụ (Phần 4 -> Phục vụ VAR Phần 5 & Dashboard Phần 8)
    df_decomp = loader.get_decomposition_series("VNINDEX", start="2020-01-01")

    # 9. Lấy kết quả kiểm định điểm gãy cấu trúc Chow test (Phần 4 -> Phục vụ Mô phỏng kịch bản Phần 7)
    df_chow = loader.get_chow_test_results("VNINDEX")
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)
- **Khóa chính & Khóa ngoại:**
  * Bảng Fact: Cặp khóa `(date_key, indicator_key)`. `date_key` định dạng số nguyên `YYYYMMDD` (từ `20150101` đến `20241231`).
  * Khóa ngoại đảm bảo toàn vẹn tham chiếu 100% (0 bản ghi mồ côi).
- **Chống rò rỉ dữ liệu (No Look-ahead Bias):**
  * Đồng bộ lịch giao dịch HOSE/NYSE chỉ sử dụng Forward-fill (`ffill`) từ mốc xuất phát chung. Cấm tuyệt đối Backward-fill (`bfill`).
  * Nối dữ liệu vĩ mô công bố chậm qua toán tử `ASOF JOIN`, không dùng JOIN theo ngày đầu tháng.
- **Dữ liệu chuẩn cố định:** Không tự chạy lại `ingest_raw.py`. Dữ liệu chuẩn được tải từ `data.zip` trên Google Drive nhóm.

---

## 4. Tài Liệu Nghiên Cứu & Kết Quả Thực Nghiệm Chi Tiết (Deep-Dive & Benchmarks)

### 4.1. Kết Quả Đo Lường Hiệu Năng Thực Nghiệm (OLAP Benchmark)
Chạy script benchmark thực nghiệm:
```bash
python src/01_data_engineering/benchmark_olap.py
```

#### A. So sánh dung lượng lưu trữ
| Định dạng / Hệ thống | Dung lượng (KB) | Tỷ lệ so với CSV gốc | Ghi chú |
| :--- | :---: | :---: | :--- |
| CSV Raw (Bronze) | 1.049,0 KB | 100,0% | Tệp thô nguyên trạng |
| SQLite Database | 1.220,0 KB | 116,3% | Row-based RDBMS |
| **Apache Parquet (Silver -- Hive Partitioned)** | **940,6 KB** | **89,7%** | **Nén cột Snappy + Dictionary Encoding** |
| DuckDB Database (Gold -- Star Schema) | 8.460,0 KB | 806,5% | Tích hợp 4 bảng Star Schema + 2 Views phân tích |

#### B. So sánh tốc độ xử lý truy vấn phân tích (OLAP Aggregation)
| Tác vụ truy vấn (Query) | DuckDB (ms) | SQLite (ms) | Pandas in-memory (ms) | Tốc độ vượt trội của DuckDB |
| :--- | :---: | :---: | :---: | :--- |
| **Q1:** Aggregation toàn bộ bảng Fact (12.914 dòng) | **2,10 ms** | 1,69 ms | 3,91 ms | Nhanh hơn Pandas 1,9x |
| **Q2:** Star Schema Join (Fact $\times$ Dim) | **4,45 ms** | 6,80 ms | 4,28 ms | Nhanh hơn SQLite 1,5x |
| **Q3:** Lọc VN-Index + Gom nhóm theo tháng (2020–2024) | **1,77 ms** | 303,88 ms | 5,57 ms | **Nhanh hơn SQLite 171,7x**, hơn Pandas 3,1x |

#### C. Thực nghiệm chuyên sâu Partition Pruning & ASOF JOIN
1. **Hiệu quả Partition Pruning trên Parquet:** Khi truy vấn lọc một năm xác định (`WHERE year = 2024`), DuckDB bỏ qua hoàn toàn 9 phân vùng còn lại. Thời gian truy vấn giảm từ **6,11 ms** (quét toàn bộ) xuống còn **4,32 ms** (kích hoạt Pruning), tương đương **tiết kiệm 29,2% thời gian đọc I/O đĩa**.
2. **Hiệu năng khớp nối ASOF JOIN:** Khớp nối không rò rỉ dữ liệu giữa 2.500 phiên giao dịch và 120 kỳ vĩ mô thực thi trên động cơ vector DuckDB trong **11,33 ms**, lưu trữ tập trung tại CSDL mà không tiêu tốn bộ nhớ ứng dụng.

### 4.2. Hướng Dẫn Tải Dữ Liệu Chuẩn & Cài Đặt Môi Trường (Setup & Ingestion Runbook)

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
> 3. Bắt đầu phân tích hoặc lập trình ứng dụng ngay bằng SDK `DataLoader`!

#### A. Cài đặt môi trường
Yêu cầu Python $\ge$ 3.10 (khuyến nghị Python 3.12 hoặc 3.14). Cài đặt các thư viện phụ thuộc:
```bash
pip install -r requirements.txt
```

#### B. Tái tạo Pipeline từ đầu (Chỉ dành cho Nhóm trưởng / Chấm điểm Data Engineering)
Các lệnh dưới đây chỉ phục vụ việc kiểm thử tự động hóa quy trình ETL/ELT từ nguồn mở ban đầu khi chấm điểm đồ án:
```bash
# Bước 1: Crawl dữ liệu thô từ API về data/01_bronze/
python src/01_data_engineering/ingest_raw.py

# Bước 2: Làm sạch, đồng bộ lịch giao dịch và xuất ra Parquet + Hive-style partitions
python src/01_data_engineering/clean_transform.py

# Bước 3: Khởi tạo Star Schema, Views và nạp dữ liệu vào DuckDB Gold
python src/01_data_engineering/build_lakehouse.py
```

#### C. Pipeline nạp dữ liệu tăng dần (Incremental Ingestion)
Pipeline kiểm tra Watermark (`MAX(full_date)`) trong CSDL và thực thi merge dữ liệu mới mà không cần full refresh:
```bash
python src/01_data_engineering/ingest_incremental.py
```

#### D. Chạy kiểm thử tự động (Unit Tests)
```bash
# 1. Kiểm thử toàn bộ hệ thống dự án (69 tests)
python -m pytest -v

# 2. Kiểm thử riêng phân hệ Data Engineering (Phần 1 - 11 tests)
python -m pytest tests/test_data_engineering.py -v
```

*(Kết quả: **69/69 tests passed - 100%** khẳng định tính toàn vẹn tuyệt đối của hệ sinh thái dữ liệu trước khi bàn giao).*

### 4.3. Tham Khảo Báo Cáo Học Thuật
- Báo cáo học thuật chi tiết: Chương 2 của `BaoCao.tex` (Mục 2.1).
- Script đo lường hiệu năng OLAP: `src/01_data_engineering/benchmark_olap.py`.
