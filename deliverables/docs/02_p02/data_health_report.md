# Biên Bản Nghiệm Thu Chất Lượng Dữ Liệu (Data Health Certificate)

- **Người thực hiện:** Nguyễn Thành Long — MSSV: 20235142
- **Học phần:** IT5425 - Quản trị và Trực quan hóa Dữ liệu (Kỳ 2026.1)
- **Chuyên môn:** Phần 2 — Data Governance, Automated Quality Profiling & Metadata Catalog
- **Thời gian kiểm toán:** 2026-11-12 09:10:26
- **Trạng thái:** **VALIDATED** (100% Hợp đồng dữ liệu hợp lệ)

## 1. Tóm tắt các chỉ số sức khỏe dữ liệu

| Chỉ số | Kết quả | Đánh giá |
| :--- | :---: | :--- |
| Tổng đối tượng kiểm toán | 11/11 | Đạt 100% (Bao quát 11 chỉ số + 5 Bluechips) |
| Tỷ lệ khuyết thiếu (Null Rate) | 0.00% | Không còn ô trống sau Forward-fill |
| Độ trễ lịch giao dịch lớn nhất | 3 ngày | Đạt chuẩn Rule 15 (<= 10 ngày) |
| Xử lý dị biệt WTI âm 20/04/2020 | Đạt chuẩn (+0.01 USD) | Bảo toàn sự kiện lịch sử & kích hoạt cờ ngoại lai |
| Cờ ngày giao dịch thực tế | Đạt chuẩn | Bổ sung is_trading_day_vn & is_trading_day_us phục vụ VAR |
| Toàn vẹn tham chiếu Star Schema | 100% | 0 bản ghi mồ côi (Rule 18) |

## 2. Bảng kết quả kiểm định chi tiết

| Tên tệp / Bảng | Số dòng | Tỷ lệ Null | Trạng thái | Chi tiết kiểm toán |
| :--- | :---: | :---: | :---: | :--- |
| `VNINDEX_clean.parquet` | 2,499 | 0.00% | **PASSED** | Hop le | Min: 521.88, Max: 1528.57 |
| `SP500_clean.parquet` | 2,515 | 0.00% | **PASSED** | Hop le | Min: 1829.08, Max: 6090.27 |
| `OIL_WTI_clean.parquet` | 2,513 | 0.00% | **PASSED** | Hop le | Min: 0.01, Max: 123.70 |
| `US10Y_clean.parquet` | 2,514 | 0.00% | **PASSED** | Hop le | Min: 0.50, Max: 4.99 |
| `DXY_clean.parquet` | 2,514 | 0.00% | **PASSED** | Hop le | Min: 88.59, Max: 114.11 |
| `USDVND_clean.parquet` | 2,607 | 0.00% | **PASSED** | Hop le | Min: 20922.00, Max: 25469.00 |
| `market_daily.parquet` | 2,606 | 0.00% | **PASSED** | Dong bo 6 chi so + co lich giao dich | Max gap: 3 ngay |
| `macro_monthly.parquet` | 120 | 0.00% | **PASSED** | Tu 2015-01 den 2024-12 | Du 120 thang (5 bien vi mo goc) |
| `vn_bluechips_daily.parquet` | 12,911 | 0.00% | **PASSED** | Hop le 5 ma (FPT, HPG, MWG, VCB, VIC) | 0 gia am/null |
| `fact_timeseries (DuckDB)` | 15,762 | 0.00% | **PASSED** | Toan ven Star Schema (11 chi so) | 15,762 ban ghi |
| `fact_vn_bluechips (DuckDB)` | 12,911 | 0.00% | **PASSED** | Toan ven Star Schema (5 ma co phieu) | 12,911 ban ghi |

## 3. Kết luận bàn giao
Toàn bộ 16 chuỗi dữ liệu tầng Silver và 5 bảng tầng Gold Lakehouse đã được kiểm định nghiêm ngặt qua 7 bộ Pandera Schema Contracts và thuật toán Rolling Hampel Filter.
Dữ liệu đạt chuẩn chất lượng cao nhất, sẵn sàng chuyển tiếp cho các phân hệ tiếp theo (Phần 3: Kiểm định tính dừng, Phần 4: Phân rã chuỗi thời gian, Phần 5: Mô hình VAR, Phần 6: Giám sát thị trường).
