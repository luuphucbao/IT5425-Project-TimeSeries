# Biên Bản Nghiệm Thu Chất Lượng Dữ Liệu (Data Health Certificate)

- **Người thực hiện:** Nguyễn Thành Long — MSSV: 20235142
- **Học phần:** IT5425 - Quản trị và Trực quan hóa Dữ liệu (Kỳ 2026.1)
- **Chuyên môn:** Phần 2 — Data Governance, Automated Quality Profiling & Metadata Catalog
- **Thời gian kiểm toán:** 2026-10-04 23:07:51
- **Trạng thái:** **VALIDATED** (100% Hợp đồng dữ liệu hợp lệ)

## 1. Tóm tắt các chỉ số sức khỏe dữ liệu

| Chỉ số | Kết quả | Đánh giá |
| :--- | :---: | :--- |
| Tổng đối tượng kiểm toán | 8/8 | Đạt 100% |
| Tỷ lệ khuyết thiếu (Null Rate) | 0.00% | Không còn ô trống sau Forward-fill |
| Độ trễ lịch giao dịch lớn nhất | 3 ngày | Đạt chuẩn Rule 15 (<= 10 ngày) |
| Toàn vẹn tham chiếu Star Schema | 100% | 0 bản ghi mồ côi (Rule 18) |

## 2. Bảng kết quả kiểm định chi tiết

| Tên tệp / Bảng | Số dòng | Tỷ lệ Null | Trạng thái | Chi tiết kiểm toán |
| :--- | :---: | :---: | :---: | :--- |
| `VNINDEX_clean.parquet` | 2,499 | 0.00% | **PASSED** | Hop le | Min: 521.88, Max: 1528.57 |
| `SP500_clean.parquet` | 2,515 | 0.00% | **PASSED** | Hop le | Min: 1829.08, Max: 6090.27 |
| `OIL_WTI_clean.parquet` | 2,512 | 0.00% | **PASSED** | Hop le | Min: 10.01, Max: 123.70 |
| `US10Y_clean.parquet` | 2,514 | 0.00% | **PASSED** | Hop le | Min: 0.50, Max: 4.99 |
| `DXY_clean.parquet` | 2,514 | 0.00% | **PASSED** | Hop le | Min: 88.59, Max: 114.11 |
| `market_daily.parquet` | 2,608 | 0.00% | **PASSED** | Dong bo 5 chi so | Max gap: 3 ngay |
| `macro_monthly.parquet` | 120 | 0.00% | **PASSED** | Tu 2015-01 den 2024-12 | Du 120 thang |
| `fact_timeseries (DuckDB)` | 12,914 | 0.00% | **PASSED** | Toan ven Star Schema (8 chi so) | 12,914 ban ghi |

## 3. Kết luận bàn giao
Toàn bộ dữ liệu tầng Silver và Gold đã được kiểm định nghiêm ngặt qua 18 quy tắc Pandera Contracts và thuật toán Rolling Hampel Filter.
Dữ liệu đạt chuẩn chất lượng cao nhất, sẵn sàng chuyển tiếp cho các phân hệ tiếp theo (Phần 3: Kiểm định tính dừng, Phần 4: Phân rã chuỗi thời gian, Phần 5: Mô hình VAR).
