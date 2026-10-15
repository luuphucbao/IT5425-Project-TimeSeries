# TỪ ĐIỂN DỮ LIỆU & DÒNG CHẢY DỮ LIỆU (DATA DICTIONARY & LINEAGE)

> **Môn học:** Quản trị và trực quan hóa dữ liệu (IT5425)  
> **Chuyên đề Phần 2:** Quản trị và kiểm soát chất lượng dữ liệu (Data Governance)  
> **Sinh viên:** Nguyễn Thành Long — MSSV: 20235142  
> **Thời gian:** 10 năm (01/01/2015 – 31/12/2024)

---

## 1. Sơ Đồ Dòng Chảy Dữ Liệu (Data Lineage)

Dữ liệu di chuyển qua kiến trúc Medallion Lakehouse 3 tầng (Bronze $\to$ Silver $\to$ Gold) và được kiểm soát chất lượng qua cổng Pandera (Quality Gate) trước khi bàn giao cho các chuyên đề phân tích tiếp theo.

```mermaid
flowchart TD
    subgraph S1["1. Nguồn Dữ Liệu Gốc"]
        A1["vnstock (HOSE / Vietcap)"]
        A2["yfinance (Yahoo Finance)"]
        A3["FRED (St. Louis Fed)"]
    end

    subgraph S2["2. Tầng Bronze (CSV Thô)"]
        B1["data/01_bronze/*.csv"]
    end

    subgraph S3["3. Tầng Silver (Parquet Sạch)"]
        C1["Chuỗi riêng lẻ: {key}_clean.parquet"]
        C2["Chuỗi đồng bộ: market_daily.parquet (Forward-fill)"]
        C3["Chuỗi vĩ mô: macro_monthly.parquet"]
    end

    subgraph S4["4. Tầng Gold (Star Schema DuckDB)"]
        D1[("financial_macro.duckdb")]
        D2["dim_date | dim_indicator | dim_events"]
        D3["fact_timeseries (12,914 dòng)"]
    end

    subgraph S5["5. Cổng Quản Trị Chất Lượng (Data Governance Gate)"]
        E1["Pandera Schema Contracts (18 Rules)"]
        E2["Audit Script: quality_check.py"]
        E3["Unit Tests: test_data_governance.py"]
    end

    subgraph S6["6. Chuyên Đề Tiêu Thụ Dữ Liệu"]
        F1["Phần 3: Kiểm định tính dừng (ADF, KPSS, Johansen)"]
        F2["Phần 4: Phân rã mùa vụ STL & Chow test"]
        F3["Phần 5: Mô hình VAR/VECM & Granger Causality"]
        F4["Phần 6: Biểu đồ nến OHLCV & EDA"]
        F5["Phần 7: Mô phỏng kịch bản Stress Testing"]
        F6["Phần 8: Web Dashboard (Streamlit)"]
    end

    A1 & A2 & A3 --> B1
    B1 --> C1
    C1 -->|Forward-fill| C2
    B1 --> C3
    C1 & C3 --> D1
    D1 --- D2 & D3
    C1 & C2 & C3 & D3 --> E1
    E1 --> E2 & E3
    E2 & E3 -->|100% Passed| F1 & F2 & F3 & F4 & F5 & F6
```

---

## 2. Danh Mục Chỉ Số (Data Catalog - 8 Indicators)

| Mã chỉ số | Tên chỉ số | Phân loại | Tần suất | Đơn vị | Nguồn gốc | Ý nghĩa kinh tế |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`VNINDEX`** | VN-Index | Chứng khoán VN | Ngày | Điểm | Vietcap / HOSE | Thị trường chứng khoán Việt Nam (biến phụ thuộc chính). |
| **`SP500`** | S&P 500 (`^GSPC`) | Chứng khoán Mỹ | Ngày | Điểm | Yahoo Finance | Thị trường tài chính quốc tế và khẩu vị rủi ro toàn cầu. |
| **`OIL_WTI`** | Dầu thô WTI (`CL=F`) | Hàng hóa | Ngày | USD/thùng | NYMEX | Chi phí năng lượng đầu vào và nhóm ngành dầu khí. |
| **`US10Y`** | Lợi suất TPCP Mỹ 10 năm | Lãi suất | Ngày | % | CBOE | Lãi suất phi rủi ro quốc tế; tác động dòng vốn ngoại FII. |
| **`DXY`** | Dollar Index (`DX-Y.NYB`) | Tiền tệ | Ngày | Điểm | ICE | Sức mạnh USD; tác động tỷ giá USD/VND và dự trữ ngoại hối. |
| **`CPI`** | Giá tiêu dùng Mỹ (`CPIAUCSL`) | Vĩ mô | Tháng | Điểm | FRED / BLS | Thước đo lạm phát lõi; định hướng chính sách tiền tệ của Fed. |
| **`FEDFUNDS`** | Lãi suất Fed Funds hiệu dụng | Lãi suất | Tháng | % | FRED / Fed | Lãi suất điều hành của Cục Dự trữ Liên bang Mỹ. |
| **`INDPRO`** | Sản xuất công nghiệp Mỹ | Vĩ mô | Tháng | Điểm | FRED / Fed | Hoạt động sản xuất thực tế và chu kỳ kinh tế toàn cầu. |

---

## 3. Từ Điển Trường Dữ Liệu (Field Dictionary)

### 3.1. Chuỗi tài chính riêng lẻ (`data/02_silver/{key}_clean.parquet`)

| Tên trường | Kiểu dữ liệu | Null | Ràng buộc Pandera | Ý nghĩa |
| :--- | :--- | :---: | :--- | :--- |
| `date` | `datetime64[ns]` | Không | `Unique`, `Monotonic Increasing`, 2015–2024 | Ngày giao dịch. |
| `close` | `float64` | Không | `close > 0` (Chặn giá âm) | Giá đóng cửa phiên. |
| `open` | `float64` | Có | `open > 0` (VNINDEX) | Giá mở cửa phiên. |
| `high` | `float64` | Có | `high >= low`, `high > 0` | Giá cao nhất phiên. |
| `low` | `float64` | Có | `low <= high`, `low > 0` | Giá thấp nhất phiên. |
| `volume` | `int64` | Có | `volume >= 0` | Khối lượng giao dịch. |
| `daily_return` | `float64` | Có | Dòng đầu Null | Tỷ suất sinh lời ngày: $R_t = \frac{P_t}{P_{t-1}} - 1$. |
| `log_return` | `float64` | Có | $[-0.75, +0.75]$, không chứa vô cực | Lợi suất logarit: $r_t = \ln(P_t / P_{t-1})$. |

---

### 3.2. Chuỗi đồng bộ lịch giao dịch (`data/02_silver/market_daily.parquet`)
Hợp nhất lịch giao dịch lệch nhau giữa sàn HOSE và NYSE bằng kỹ thuật Forward-fill (`ffill`).

| Tên trường | Kiểu dữ liệu | Null | Ràng buộc Pandera | Ý nghĩa |
| :--- | :--- | :---: | :--- | :--- |
| `date` | `datetime64[ns]` | Không | `Max gap <= 10 ngày`, `Unique` | Ngày làm việc chuẩn hóa toàn cầu. |
| `{KEY}_close` | `float64` | **Không** | `Null Rate = 0%`, $>0$ | Giá đóng cửa 5 chỉ số sau khi ffill. |
| `US10Y_close` | `float64` | **Không** | $\in [0\%, 25\%]$ | Lãi suất trái phiếu Mỹ sau khi ffill. |
| `{KEY}_log_return` | `float64` | **Không** | Thị trường $\pm 35\%$, Dầu/Lãi suất $\pm 75\%$ | Lợi suất logarit đồng bộ giữa VN và Mỹ. |

---

### 3.3. Chuỗi vĩ mô hàng tháng (`data/02_silver/macro_monthly.parquet`)

| Tên trường | Kiểu dữ liệu | Null | Ràng buộc Pandera | Công thức tính |
| :--- | :--- | :---: | :--- | :--- |
| `date` | `datetime64[ns]` | Không | Đủ 120 tháng (2015-01 $\to$ 2024-12) | Mốc ngày đầu tháng. |
| `cpi` | `float64` | Không | $\in [100, 500]$ | Chỉ số CPI nguyên bản. |
| `indpro` | `float64` | Không | $\in [50, 250]$ | Chỉ số sản xuất công nghiệp nguyên bản. |
| `fedfunds` | `float64` | Không | $\in [0\%, 25\%]$ | Lãi suất Fed Funds nguyên bản. |
| `cpi_yoy` | `float64` | Có | $\in [-5\%, +30\%]$ (12 tháng đầu Null) | Lạm phát năm: $\frac{\text{CPI}_t - \text{CPI}_{t-12}}{\text{CPI}_{t-12}} \times 100\%$. |
| `cpi_mom` | `float64` | Có | $\in [-5\%, +10\%]$ (Tháng đầu Null) | Lạm phát tháng: $\frac{\text{CPI}_t - \text{CPI}_{t-1}}{\text{CPI}_{t-1}} \times 100\%$. |
| `indpro_yoy` | `float64` | Có | $\in [-30\%, +30\%]$ (12 tháng đầu Null) | Tăng trưởng sản xuất: $\text{pct\_change}(12) \times 100\%$. |
| `fedfunds_diff`| `float64` | Có | $\in [-5, +5]$ (Tháng đầu Null) | Biến thiên lãi suất: $\text{FedFunds}_t - \text{FedFunds}_{t-1}$. |

---

### 3.4. CSDL DuckDB Gold Star Schema (`financial_macro.duckdb`)

- **`dim_date`:** Bảng chiều thời gian (3.653 dòng: 2015-01-01 $\to$ 2024-12-31). Khóa chính: `date_key` (INT, `YYYYMMDD`).
- **`dim_indicator`:** Bảng chiều chỉ số (8 dòng). Khóa chính: `indicator_key` (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `CPI`, `FEDFUNDS`, `INDPRO`).
- **`dim_events`:** Bảng chiều sự kiện kinh tế / điểm gãy cấu trúc (dành cho Chow test ở Phần 4). Khóa chính: `event_key`.
- **`fact_timeseries`:** Bảng dữ kiện trung tâm (12.914 dòng). Khóa chính kết hợp: `(date_key, indicator_key)`.

| Trường | Kiểu dữ liệu | Null | Ràng buộc Pandera | Ý nghĩa |
| :--- | :--- | :---: | :--- | :--- |
| `date_key` | `INT` | Không | `date_key in [20150101, 20241231]` | Khóa ngày liên kết `dim_date`. |
| `indicator_key` | `VARCHAR` | Không | Thuộc đúng danh mục 8 chỉ số | Khóa liên kết `dim_indicator`. |
| `raw_value` | `DOUBLE` | Không | `raw_value > 0` | Giá đóng cửa hoặc chỉ số gốc. |
| `log_value` | `DOUBLE` | Có | Số thực (Null với FEDFUNDS) | $\ln(\text{raw\_value})$. |
| `daily_return` | `DOUBLE` | Có | Số thực | Lợi suất ngày/tháng. |
| `log_return` | `DOUBLE` | Có | Số thực | Lợi suất logarit. |
| `volume` | `BIGINT` | Có | `volume >= 0` | Khối lượng giao dịch (VNINDEX). |

- **`fact_decomposition`:** Bảng dữ kiện phân rã chuỗi thời gian Robust STL (12.914 dòng - Phần 4). Khóa chính: `(date_key, indicator_key)`.
  * `date_key` (`DATE`): Mốc thời gian quan sát.
  * `indicator_key` (`VARCHAR`): Khóa chỉ số (8 chỉ số).
  * `frequency` (`VARCHAR`): Tần suất (`daily` hoặc `monthly`).
  * `period` (`INT`): Chu kỳ mùa vụ (252 ngày hoặc 12 tháng).
  * `observed` (`DOUBLE`): Giá trị quan sát gốc ($Y_t$).
  * `trend_component` (`DOUBLE`): Thành phần xu thế ($T_t$).
  * `seasonal_component` (`DOUBLE`): Thành phần mùa vụ ($S_t$).
  * `residual_component` (`DOUBLE`): Thành phần nhiễu dư ($R_t$).
  * `seasonally_adjusted` (`DOUBLE`): Chuỗi đã hiệu chỉnh mùa vụ ($Y_t - S_t$).
  * `reconstruction_error` (`DOUBLE`): Sai số tái dựng ($\le 10^{-10}$, bảo toàn dữ liệu gốc).

- **`fact_chow_test`:** Bảng dữ kiện kiểm định điểm gãy cấu trúc Chow test (21 bản ghi - Phần 4).
  * `indicator_key` (`VARCHAR`), `event_key` (`VARCHAR`), `event_date` (`DATE`): Khóa nhận diện sự kiện và chuỗi kiểm định.
  * `f_stat` (`DOUBLE`), `p_value` (`DOUBLE`): Thống kê kiểm định $F$ và mức ý nghĩa $p$-value.
  * `df1`, `df2`, `n_before`, `n_after`: Bậc tự do và số quan sát trước/sau mốc sự kiện.
  * `significant_05`, `significant_01` (`BOOLEAN`): Cờ đánh dấu ý nghĩa thống kê ở mức 5% và 1%.

---

## 4. Kết Quả Kiểm Toán Dữ Liệu Thực Tế

Thực thi kiểm toán tự động bởi `src/02_data_governance/quality_check.py`:

| Tệp / Bảng dữ liệu | Số dòng | Tỷ lệ Null | Trạng thái | Chi tiết kiểm toán |
| :--- | :---: | :---: | :---: | :--- |
| `VNINDEX_clean.parquet` | 2.499 | 0.00% | **PASSED** | Giá min: 521.88 — max: 1528.57 |
| `SP500_clean.parquet` | 2.515 | 0.00% | **PASSED** | Giá min: 1829.08 — max: 6090.27 |
| `OIL_WTI_clean.parquet` | 2.512 | 0.00% | **PASSED** | Giá min: 10.01 — max: 123.70 |
| `US10Y_clean.parquet` | 2.514 | 0.00% | **PASSED** | Lãi suất min: 0.50% — max: 4.99% |
| `DXY_clean.parquet` | 2.514 | 0.00% | **PASSED** | Chỉ số min: 88.59 — max: 114.11 |
| `market_daily.parquet` | 2.608 | 0.00% | **PASSED** | Đồng bộ 5 chỉ số; khoảng cách tối đa: 3 ngày |
| `macro_monthly.parquet` | 120 | 0.00% | **PASSED** | Đủ 120 tháng quan sát (2015-01 $\to$ 2024-12) |
| `fact_timeseries` (DuckDB) | 12.914 | 0.00% | **PASSED** | Toàn vẹn Star Schema (8 chỉ số); 12.914 bản ghi |

**Kết luận:** Dữ liệu đạt chuẩn 100% theo bộ 18 quy tắc hợp đồng, sẵn sàng bàn giao cho các chuyên đề phân tích tiếp theo.
