# Tài Liệu Đặc Tả Chi Tiết Hai Luồng Kiến Trúc Dự Án IT5425 (`PROJECT_WORKFLOWS.md`)

> **Mục đích tài liệu:** Cung cấp đặc tả kỹ thuật đầy đủ, chuẩn hóa và có thể tra cứu trực tiếp đến từng tệp mã nguồn, bảng dữ liệu và hàm thực thi cho các AI Agent (hoặc kỹ sư mới) khi đọc hiểu, kiểm thử, bảo trì hoặc mở rộng dự án **IT5425 — Nhóm 8**.
>
> **Nguồn đối chiếu chính:**
> - Sơ đồ Archify Chế độ 1 (Batch Baseline): `.archify/workflow-it5425-project-flow-20261202-090600/candidate.json` (`it5425-project-flow.html`)
> - Sơ đồ Archify Chế độ 2 (Lambda Live): `.archify/workflow-it5425-project-flow-20261202-090600/candidate-live.json` (`it5425-lambda-live.html`)
> - Mã nguồn thực thi: `src/01_data_engineering/` → `src/08_web_dashboard/`, `dags/it5425_lambda_dag.py`, và bản đồ tag `src/CODE_MAP.md`.

---

## 1. Tổng Quan Kiến Trúc & Nguyên Tắc Bất Biến

Dự án triển khai kiến trúc **Medallion + Lambda Dual-Timeline Isolation** cho bài toán phân tích chuỗi thời gian kinh tế vĩ mô – tài chính Việt Nam & Quốc tế, chia thành **3 Trụ cột (8 Phân hệ P1–P8)** và vận hành theo **2 Luồng (Chế độ) cô lập hoàn toàn về mặt vật lý**:

1. **Luồng 1 — Chế Độ Batch Baseline (2015–2024):** Kho nền bất biến (`data/03_gold/financial_macro.duckdb`), đóng băng mốc `31/12/2024` để đảm bảo tái lập 100% toàn bộ số liệu, kiểm định và biểu đồ trong Báo cáo LaTeX & Slide bảo vệ.
2. **Luồng 2 — Chế Độ Lambda Live (2025–2026):** Kho Live Sandbox (`data/03_gold/financial_macro_live.duckdb`), nhân bản từ Gold Batch, nhận dữ liệu vi sai (delta) từ API/Replay Buffer qua cổng kiểm toán Pandera, tự động làm mới kiểm định tính dừng (P3), giám sát Model Drift 2 lớp (MAD + KS-test) và cho phép tái huấn luyện mô hình VAR/VARX (P5) cô lập mà không bao giờ làm bẩn kho gốc 2015–2024.

### 1.1. Danh Mục Dữ Liệu Chuẩn (`src/01_data_engineering/config.py`)

- **11 Chỉ số Vĩ mô & Thị trường (`INDICATORS`):**
  - *6 chuỗi tần suất Ngày (`Daily`, `release_lag_days = 0`):* `VNINDEX` (`vnstock`), `SP500` (`^GSPC`), `OIL_WTI` (`CL=F`), `US10Y` (`^TNX`), `DXY` (`DX-Y.NYB`), `USDVND` (`VND=X`) (5 chuỗi quốc tế lấy qua `yfinance`).
  - *5 chuỗi tần suất Tháng (`Monthly`, có độ trễ công bố thực tế `release_lag_days`):* `CPI` (`CPIAUCSL`, trễ 15 ngày), `FEDFUNDS` (trễ 1 ngày), `INDPRO` (trễ 16 ngày) từ FRED; `VN_CPI` (trễ 5 ngày, GSO/IMF) và `VN_RATE` (trễ 1 ngày, SBV/IMF).
- **5 Cổ phiếu Bluechips trụ cột HOSE (`VN_BLUECHIPS`):** `VCB` (Banking), `FPT` (Technology), `HPG` (Steel & Industrials), `VIC` (Real Estate), `MWG` (Retail & Consumer).
- **3 Sự kiện Kinh tế Trọng yếu (`KEY_ECONOMIC_EVENTS` cho Chow Test P4):**
  - `EVT_COVID19_CRASH` (`2020-03-11`): Covid-19 bùng phát toàn cầu (`Crisis` / `Severe`).
  - `EVT_FED_RATE_HIKE_2022` (`2022-03-16`): Fed bắt đầu tăng lãi suất (`Policy Shock` / `High`).
  - `EVT_VN_BOND_CRUNCH_2022` (`2022-10-06`): Biến động trái phiếu doanh nghiệp VN (`Financial Shock` / `High`).

### 1.2. Các Bất Biến Hệ Thống (Core Invariants — Bắt Buộc Tuân Thủ)

1. **Immutable Batch Master:** Tuyệt đối không ghi đè, không nạp delta 2025–2026 và không chạy Live Retrain lên `data/03_gold/financial_macro.duckdb`. Mọi thao tác Live chỉ được tác động lên `data/03_gold/financial_macro_live.duckdb`.
2. **Zero Look-ahead Bias:**
   - Đồng bộ lịch giao dịch HOSE/NYSE Mon–Fri chỉ dùng **forward-fill (`ffill`)**, tuyệt đối không dùng `bfill`.
   - Ghép chuỗi vĩ mô tháng vào chuỗi thị trường ngày dùng `ASOF LEFT JOIN` dịch chuyển theo `release_date = full_date + INTERVAL <release_lag_days> DAY`.
   - Không `ffill` lợi suất khi chuẩn bị dữ liệu cho VAR (`[P5-NO-FFILL-RET]`).
3. **No-Deletion Outlier Policy:** Bộ lọc Rolling Hampel (`3 × MAD`) chỉ gắn cờ `outlier_flag = TRUE`, không xóa bản ghi để giữ trọn các cú sốc lịch sử (vd. dầu WTI âm ngày `20/04/2020` được cắt sàn kỹ thuật về `WTI_PRICE_FLOOR = 0.01` để tính logarit và gắn cờ).
4. **Read-Only Concurrency:** Các tiến trình đọc (P2–P8, Streamlit) luôn mở DuckDB với `read_only=True` thông qua `DataLoader` hoặc `DashboardBackend` để tránh lỗi khóa tệp trên Windows.
5. **Human-in-the-Loop Retrain:** Speed Layer & Airflow DAG chỉ phát hiện và cảnh báo Model Drift, không tự động ghi đè trọng số VAR nếu chưa có lệnh kích hoạt có kiểm soát từ quản trị viên.

---

## 2. Hợp Đồng Kho Dữ Liệu & Lược Đồ DuckDB Gold

### 2.1. Phân Tầng Lưu Trữ Medallion

| Tầng | Đường dẫn | Định dạng | Vai trò |
| :--- | :--- | :--- | :--- |
| **Bronze** | `data/01_bronze/` | CSV thô | Lưu nguyên trạng dữ liệu kéo từ `vnstock`, `yfinance`, `FRED`, `GSO/SBV` phục vụ kiểm toán. |
| **Silver** | `data/02_silver/` & `data/02_silver/partitioned/` | Parquet (Hive-partitioned theo năm) | Dữ liệu đã làm sạch, cắt sàn WTI, chặn lỗi volume ảo 200x, tính lợi suất và đồng bộ `ffill`. |
| **Replay Buffer** | `data/02_silver/stream_replay_buffer.parquet` | Parquet | Kho đệm chuỗi thực tế 2025–2026 cho Speed Layer: hỗ trợ tua tiến/lùi theo ngày giờ VN và dự phòng offline. |
| **Gold (Batch)** | `data/03_gold/financial_macro.duckdb` | DuckDB Star Schema | Kho nền bất biến `2015-01-01` → `2024-12-31` (Luồng 1). |
| **Gold (Live)** | `data/03_gold/financial_macro_live.duckdb` | DuckDB Star Schema | Bản sao mở rộng `2015-01-01` → `2025–2026` (Luồng 2). |

### 2.2. Các Bảng & View Trong DuckDB Gold (Chung Lược Đồ Cho Cả 2 Luồng)

| Nhóm | Tên Bảng / View | Nguồn Tạo / Ghi | Vai trò & Khóa chính |
| :--- | :--- | :--- | :--- |
| **Dimension** | `dim_date` | P1 (`schema.sql`, `build_lakehouse.py`) | Chiều thời gian (`PK: date_key`), chứa `full_date`, `is_trading_day_vn`, `is_trading_day_us`. |
| **Dimension** | `dim_indicator` | P1 | Metadata 11 chỉ số (`PK: indicator_key`), gồm `frequency`, `release_lag_days`, `source_api`. |
| **Dimension** | `dim_events` | P1 | 3 sự kiện kinh tế trọng yếu (`PK: event_key`). |
| **Fact Gốc** | `fact_timeseries` | P1 (tạo/upsert), P2 (`outlier_flag`), P3 (`log_value`, `diff_value`, `stationary_value`) | Chuỗi 11 chỉ số (`PK: date_key, indicator_key`). |
| **Fact Gốc** | `fact_vn_bluechips` | P1 (tạo/upsert) | OHLCV + lợi suất 5 Bluechips (`PK: date_key, ticker`). |
| **SQL View** | `v_market_macro_asof` | P1 (`schema.sql`) | `ASOF LEFT JOIN` chuỗi ngày với 5 chuỗi vĩ mô tháng theo `release_date` chống Look-ahead Bias. |
| **SQL View** | `v_technical_window_features` | P1 (`schema.sql`) | Pushdown Window Functions: `sma_20`, `sma_50`, `rolling_volatility_20d`, `lag_1_return`, `lag_5_return`. |
| **SQL View** | `v_sector_relative_strength` | P1 (`schema.sql`) | Base-100 (`normalized_score_100`) & `excess_return_vs_vnindex` cho 5 Bluechips. |
| **Fact P3** | `p3_stationarity_diagnostics`, `p3_acf_pacf` | P3 (`data_transformation.py`) | Kết quả kiểm định chéo ADF/KPSS và giá trị ACF/PACF kèm dải Bartlett (phục vụ P5 & Tab 6). |
| **Fact P4** | `fact_decomposition`, `fact_chow_test` | P4 (`main.py`) | 3 thành phần Robust STL (Trend, Seasonal, Residual) và 33 kiểm định Chow Test (phục vụ Tab 2). |
| **Fact P5** | `fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf` | P5 (`gold_writer.py`, ghi nguyên tử) | Dự báo Fan Chart 12 bước, nhân quả Granger, phân rã phương sai FEVD và hàm phản ứng xung IRF (phục vụ P7 & Tab 3–4). |

---

## 3. Luồng 1: Chế Độ Batch Baseline (2015–2024) — Kho Nền Bất Biến

> **Tệp DuckDB hoạt động:** `data/03_gold/financial_macro.duckdb` (`timeline_mode = "snapshot_2024"`)  
> **Mục tiêu:** Xây dựng và đóng băng bộ dữ liệu lịch sử 10 năm (`2015-01-01` → `2024-12-31`), kiểm toán DAMA-DMBOK, huấn luyện toàn bộ mô hình kinh tế lượng (P3–P5) và phục vụ hiển thị/đối chiếu ở chế độ **chỉ đọc an toàn**.

### 3.1. Sơ Đồ Luồng Batch Baseline (Tương Đương `candidate.json`)

```mermaid
flowchart LR
    subgraph P12["Trụ Cột I · Dữ Liệu Batch (P1–P2)"]
        direction LR
        sources["Nguồn Dữ Liệu<br/>vnstock · yfinance · FRED · GSO/SBV<br/>(11 chỉ số + 5 Bluechips)"]
        bronze_silver["P1 · Bronze–Silver<br/>CSV thô → Parquet + ffill<br/>(No Look-ahead Bias)"]
        gold_batch[("P1 · Gold Batch<br/>Star Schema · 2015–2024<br/>financial_macro.duckdb")]
        p2_governance["P2 · Quản Trị<br/>7 Pandera · Hampel 3×MAD<br/>(100% Pass · outlier_flag)"]
        p8_governance["P8 · Quản Trị (Tab 5–6)<br/>Chỉ đọc · Audit Snapshot 2024"]
        speed_portal(["Mở Lambda Live<br/>Luồng 2025–2026 →"])
    end

    subgraph P35["Trụ Cột II · Kinh Tế Lượng (P3–P5 · Ghi ngược Gold)"]
        direction LR
        p4_decomp["P4 · STL & Chow<br/>Robust STL · 33 Chow test<br/>(Ghi fact_decomposition & fact_chow_test)"]
        p3_stationarity["P3 · Tính Dừng<br/>ADF/KPSS · Bartlett ACF<br/>(Ghi p3_* & stationary_value)"]
        p5_var["P5 · VAR / VARX<br/>Granger · IRF · FEVD · Fan<br/>(Ghi fact_var_*)"]
    end

    subgraph P68["Trụ Cột III · Web & Viz (P6–P8)"]
        direction LR
        p6_market_viz["P6 · Market EDA<br/>Nến OHLCV · 5 Bluechips<br/>(Tab 1 · 2015–2024)"]
        p7_scenario["P7 · What-if Sim<br/>Shock Engine · PyVis · Sankey<br/>(Tab 4 · dưới 35ms RAM)"]
        p8_business["P8 · Nghiệp Vụ<br/>Anh Minh · KPI & Tab 1–4<br/>(Báo cáo Batch 2024)"]
    end

    %% Luồng chính & nhánh dữ liệu (14 cạnh khớp candidate.json)
    sources -->|"CSV thô"| bronze_silver
    bronze_silver -->|"Parquet + ffill"| gold_batch
    gold_batch -->|"kiểm toán"| p2_governance
    gold_batch -->|"chuỗi & sự kiện"| p4_decomp
    gold_batch -->|"OHLCV & sự kiện"| p6_market_viz
    p2_governance -->|"đạt 7 schemas"| p3_stationarity
    p2_governance -.->|"Tab 5: Health"| p8_governance
    p8_governance -.->|"chuyển Live"| speed_portal
    p3_stationarity ==>|"chuỗi dừng I(0)"| p5_var
    p4_decomp -->|"Tab 2: STL & Chow"| p8_business
    p5_var ==>|"IRF · FEVD · Granger"| p7_scenario
    p5_var -->|"Tab 3: VAR & Fan"| p8_business
    p6_market_viz -->|"Tab 1: EDA"| p8_business
    p7_scenario ==>|"Tab 4: What-if"| p8_business
```

**Đường dẫn chính (`mainPath`):** `sources` → `bronze_silver` → `gold_batch` → `p2_governance` → `p3_stationarity` → `p5_var` → `p7_scenario` → `p8_business`.

### 3.2. Phân Rã Chi Tiết Từng Nút Trong Luồng 1

#### Giai đoạn 1 — Medallion Batch (P1)
1. **`sources` — Nguồn Dữ Liệu Mở:**
   - **Mã nguồn:** `src/01_data_engineering/ingest_raw.py` (chứng khoán VN `vnstock` L23–41, quốc tế `yfinance` L44–64, vĩ mô FRED & GSO/SBV L67–112) và `src/01_data_engineering/seed_macro_data.py`.
   - **Đầu ra:** Tệp CSV nguyên bản lưu tại `data/01_bronze/`.
2. **`bronze_silver` — Làm Sạch & Đồng Bộ Lịch (Bronze → Silver):**
   - **Mã nguồn:** `src/01_data_engineering/clean_transform.py` (cắt sàn WTI `+0.01` L39–89; đồng bộ lịch HOSE/NYSE Mon–Fri bằng `ffill` không `bfill` `[P1-CALENDAR-FFILL]` L120–246; làm sạch 5 Bluechips & chặn lỗi volume ảo gấp `200x` từ `yfinance` `[P1-VOL-200X]` L167).
   - **Đầu ra:** Tệp Parquet sạch tại `data/02_silver/<INDICATOR>_clean.parquet` và phân vùng Hive theo năm tại `data/02_silver/partitioned/`.
3. **`gold_batch` — Kho Nền Star Schema & DataLoader SDK:**
   - **Mã nguồn:** `src/01_data_engineering/build_lakehouse.py` (xây dựng Star Schema L33–106; tạo View `ASOF LEFT JOIN` `[P1-ASOF-JOIN]` L330–420), `src/01_data_engineering/schema.sql`, `src/01_data_engineering/data_loader.py` (`[P1-DATALOADER-SDK]` L41–89: `read_only=True`, `query()`, `query_arrow()` Zero-copy Apache Arrow IPC).
   - **Đầu ra:** `data/03_gold/financial_macro.duckdb` chứa 3 bảng `dim_*`, 2 bảng `fact_*` gốc và 3 View phân tích.

#### Giai đoạn 2 — Quản Trị, Kiểm Định & Mô Hình Kinh Tế Lượng (P2–P7)
4. **`p2_governance` — Quản Trị Dữ Liệu (DAMA-DMBOK):**
   - **Mã nguồn:** `src/02_data_governance/schemas.py` (7 hợp đồng Pandera Batch/Gold: `MarketSeriesCleanSchema`, `AlignedMarketDailySchema`, `MacroMonthlySchema`, `FactTimeseriesSchema`, `BluechipsSilverSchema`, `BluechipsGoldSchema`, `DecompositionSchema`, `ChowTestSchema` với bộ điều phối `BluechipsSchema`), `src/02_data_governance/quality_check.py` (`[P2-HEALTH-CERT]`), `src/02_data_governance/outlier_detector.py` (`[P2-HAMPEL-MAD]` Rolling Hampel `3×MAD` Breakdown Point 50%, `[P2-WTI-FLOOR]` gắn cờ `outlier_flag`).
   - **Đầu ra:** Báo cáo kiểm toán `deliverables/docs/02_p02/data_health_report.json` (100% Pass, 0% Null) và cột `outlier_flag` cập nhật trong Gold.
5. **`p3_stationarity` — Kiểm Định Tính Dừng & Biến Đổi I(0):**
   - **Mã nguồn:** `src/03_stationarity/data_transformation.py` (`[P3-TRANSFORM-I0]` L98–122, `[P3-ADF-KPSS]` ma trận kiểm định chéo 2×2 L129–225, `[P3-BARTLETT]` dải tiệm cận `±1.96/sqrt(T)` L214, `[P3-FEDFUNDS-RULE]` chính sách trung thực `inconclusive` cho `FEDFUNDS` L257, `persist_results()` L436–470).
   - **Ghi ngược Gold:** Cập nhật `log_value`, `diff_value`, `stationary_value` trong `fact_timeseries` và ghi mới 2 bảng `p3_stationarity_diagnostics`, `p3_acf_pacf`.
6. **`p4_decomp` — Phân Rã Robust STL & Điểm Gãy Cấu Trúc Chow Test:**
   - **Mã nguồn:** `src/04_decomposition/decomposition.py` (`[P4-ROBUST-STL]` trọng số bisquare chống ngoại lai), `src/04_decomposition/chow_test.py` (`[P4-CHOW-TEST]` kiểm định AR(1) cho 11 chỉ số × 3 sự kiện = 33 kiểm định), `src/04_decomposition/main.py` (`ensure_output_tables()` L118–160).
   - **Ghi ngược Gold:** Ghi 2 bảng `fact_decomposition` và `fact_chow_test` phục vụ Tab 2.
7. **`p5_var` — Mô Hình Kinh Tế Lượng Đa Biến VAR / VARX:**
   - **Mã nguồn:**
     - `src/05_multidim_var/config_p5.py`: Định nghĩa 3 hệ mô hình & thứ tự Cholesky:
       1. `daily_market` (`DAILY`, 6 biến nội sinh: `OIL_WTI → US10Y → DXY → SP500 → USDVND → VNINDEX`, `maxlags=10`, `horizon=12`, chỉ ngày giao dịch VN).
       2. `monthly_macro` (`MONTHLY`, 11 biến nội sinh: `FEDFUNDS → CPI → INDPRO → US10Y → OIL_WTI → DXY → SP500 → USDVND → VN_RATE → VN_CPI → VNINDEX`, `maxlags=3`, khóa lag BIC).
       3. `monthly_varx` (`MONTHLY_VARX`, 8 biến nội sinh + 3 ngoại sinh `FEDFUNDS, CPI, INDPRO`, `maxlags=4`).
     - `src/05_multidim_var/data_prep.py` (`[P5-NO-FFILL-RET]` lọc giao ngày giao dịch, không `ffill` lợi suất).
     - `src/05_multidim_var/var_model.py` (`[P5-LAG-PORTMANTEAU]` chọn lag từ BIC tăng dần tới khi đạt nhiễu trắng Portmanteau; `[P5-STABILITY-ROOTS]` kiểm tra `max|λ| < 1`).
     - `src/05_multidim_var/analytics.py` (`[P5-FEVD-FANCHART]` tính Granger, IRF, FEVD và Fan Chart 50%/80%/95% kèm quy đổi ngược mức điểm chỉ số `forecast_level`).
     - `src/05_multidim_var/gold_writer.py`: Ghi nguyên tử (atomic transaction có rollback) 4 bảng `fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf` vào Gold DuckDB.
8. **`p6_market_viz` — Trực Quan Hóa Thị Trường & 5 Ngành (Market EDA):**
   - **Mã nguồn:** `src/06_market_viz/candlestick.py` (OHLCV), `sector_performance.py` (Base-100/Excess Return, `[P6-BETA-DUAL]` Market/FX Beta, `[P6-LABEL-RESOLVE]` chống đè nhãn), `correlation.py` (`[P6-ROLLING-CORR]` tương quan lăn 60 phiên có lookback buffer & dung sai 30% ngày nghỉ), `distribution.py` (`[P6-VIOLIN-TAIL]` Violin 4 chu kỳ & Kurtosis), `market_explorer.py` (`[P6-FRAGMENT-OHLCV]` dùng `@st.fragment`).
   - **Đầu ra:** Hiển thị trực tiếp tại **Tab 1** của Web Dashboard.
9. **`p7_scenario` — Động Cơ Mô Phỏng Kịch Bản What-if (<35ms):**
   - **Mã nguồn:** `src/07_scenario_sim_viz/whatif_engine.py` (`[P7-WHATIF-RAM]` nhân ma trận IRF đã tính sẵn ngay trên RAM; `[P7-CHOLESKY-SOLVE]` giải hệ tam giác dưới `Theta_0[S, S] * eps = d` chống nhiễu Cholesky khi kích hoạt đa cú sốc đồng thời; `[P7-GUARD-3X]` phanh cảnh báo khi cú sốc vượt `3×` độ lệch chuẩn lịch sử), `network_graph.py` (`[P7-PYVIS-FILTER]` đồ thị mạng PyVis lọc `p <= 0.05` sinh HTML in-memory), `sankey_diagram.py` (`[P7-SANKEY-FEVD]` dòng chảy phương sai rủi ro FEVD).
   - **Đầu ra:** Hiển thị trực tiếp tại **Tab 4** của Web Dashboard.

#### Giai đoạn 3 — Web Dashboard & Chuyển Chế Độ (P8)
10. **`p8_governance` — Không Gian Quản Trị Kỹ Thuật (Tab 5–6, Chế Độ Batch Chỉ Đọc):**
    - **Mã nguồn:** `src/08_web_dashboard/tabs_governance.py` (L69–229).
    - **Hành vi ở Chế độ Batch:** Hiển thị Watermark cố định, báo cáo Pandera (Tab 5) và ma trận chẩn đoán ADF/KPSS + ACF/PACF (Tab 6). **Tự động ẩn hoàn toàn** nút bấm Retrain VAR và bảng điều khiển Speed Layer để bảo vệ kho bất biến `2015–2024`.
11. **`p8_business` — Không Gian Nghiệp Vụ Storytelling (KPI & Tab 1–4):**
    - **Mã nguồn:** `src/08_web_dashboard/app.py` (`[P8-DUAL-MODE]`), `tabs_business.py`, `data_backend.py` (`@st.cache_resource`, `@st.cache_data`, `[P8-KPI-SQL]` SQL Pushdown cho 4 thẻ Executive KPI).
    - **Hành vi:** Ẩn toàn bộ công cụ kỹ thuật; dẫn dắt người dùng nghiệp vụ (nhà đầu tư / Anh Minh) qua 4 Tab: Tab 1 (Market EDA P6) → Tab 2 (STL & Chow P4) → Tab 3 (VAR & Fan Chart P5) → Tab 4 (What-if Simulator P7).
12. **`speed_portal` — Điểm Chuyển Chế Độ Sang Lambda Live:**
    - Chọn radio `Luồng Thời Gian Thực (Lambda Live 2025–2026)` tại Tab 5 (`st.session_state["timeline_mode"] = "lambda_live"`). `DashboardBackend` lập tức gọi `ensure_live_db_clone()` và chuyển `self.db_path` sang `financial_macro_live.duckdb`.

### 3.3. Phân Tích Chi Tiết 14 Mối Liên Kết (Edges — `candidate.json`)

| Mã Cạnh (Archify) | Liên Kết (`From → To`) | Nhãn & Kiểu (`variant/role`) | Hợp Đồng Dữ Liệu Truyền Qua (Payload / Artifact / Bảng) | Cơ Chế Thực Thi & Điểm Neo Mã Nguồn |
| :--- | :--- | :--- | :--- | :--- |
| `e-src-etl` | `sources → bronze_silver` | `CSV thô` (`default`) | Tệp CSV nguyên trạng của 11 chỉ số và 5 Bluechips tại `data/01_bronze/*.csv` (giữ nguyên giá gốc, kể cả WTI âm). | Gọi API `vnstock`, `yfinance`, `FRED CSV` và seed GSO/SBV qua `src/01_data_engineering/ingest_raw.py` & `seed_macro_data.py`. |
| `e-etl-gold` | `bronze_silver → gold_batch` | `Parquet + ffill` (`default`) | Các tệp `data/02_silver/<KEY>_clean.parquet`, `aligned_market_daily.parquet`, `vn_bluechips_clean.parquet` và phân vùng Hive theo năm. | Làm sạch WTI (`+0.01`), chặn volume 200x, `ffill` Mon–Fri (`clean_transform.py`) rồi nạp vào Star Schema trong `build_lakehouse.py`. |
| `e-gold-p2` | `gold_batch → p2_governance` | `kiểm toán` (`security`) | 11 bảng Silver Parquet & Gold DuckDB (`fact_timeseries`, `fact_vn_bluechips`, `dim_*`). | Chạy 7 hợp đồng Pandera `strict=True` và Rolling Hampel `3×MAD` (`quality_check.py`, `outlier_detector.py`); ghi cờ `outlier_flag` & xuất `data_health_report.json`. |
| `e-gold-p4` | `gold_batch → p4_decomp` | `chuỗi & sự kiện` (`default`) | `fact_timeseries` (`raw_value`, `daily_return`, `log_return`) + `dim_date` + `dim_events` (3 mốc sự kiện Chow). | Đọc qua `src/04_decomposition/data_access.py` (`GoldRepository`), chạy Robust STL & 33 Chow Test AR(1), ghi ngược `fact_decomposition` & `fact_chow_test`. |
| `e-gold-p6` | `gold_batch → p6_market_viz` | `OHLCV & sự kiện` (`default`) | `fact_vn_bluechips` (OHLCV 5 mã), `fact_timeseries` (`VNINDEX`, `USDVND`...), `v_sector_relative_strength`, `dim_events`. | Truy xuất `read_only` qua `DataLoader` (`data_loader.py`) và `DashboardBackend` (`data_backend.py`) để dựng nến, Beta, tương quan lăn & Violin. |
| `e-p2-p3` | `p2_governance → p3_stationarity` | `đạt 7 schemas` (`default`) | Dữ liệu Gold đã vượt cổng kiểm toán 100% Pass, 0% Null, có gắn cờ `outlier_flag` sạch sẽ. | Cổng điều kiện chất lượng (Quality Gate): chỉ chạy `src/03_stationarity/run_pipeline.py` sau khi P2 xác nhận toàn vẹn để tránh nhiễu kiểm định ADF/KPSS. |
| `e-p2-gov` | `p2_governance → p8_governance` | `Tab 5: Health` (`dashed/branch`) | Chứng chỉ sức khỏe dữ liệu `deliverables/docs/02_p02/data_health_report.json` và thống kê ngoại lai Hampel. | Nhánh hiển thị giám sát: `tabs_governance.py` đọc trực tiếp báo cáo P2 để render bảng kiểm toán DAMA-DMBOK trên Tab 5. |
| `e-gov-live` | `p8_governance → speed_portal` | `chuyển Live` (`dashed/async`) | Trạng thái phiên Streamlit `st.session_state["timeline_mode"] = "lambda_live"`. | Tương tác người dùng tại radio Tab 5 (`tabs_governance.py` L105–125) kích hoạt `DashboardBackend.ensure_live_db_clone()` và chuyển toàn bộ hệ thống sang Luồng 2. |
| `e-p3-var` | `p3_stationarity → p5_var` | `chuỗi dừng I(0)` (`emphasis`) | Cột `stationary_value` trong `fact_timeseries` (chỉ có giá trị khi đạt I(0)) + `p3_stationarity_diagnostics` (chính sách `FEDFUNDS`). | **Trục xương sống kinh tế lượng:** `src/05_multidim_var/data_prep.py` đọc chuỗi dừng I(0) chuẩn từ P3 (không `ffill` lợi suất) để ước lượng VAR/VARX không bị hồi quy giả mạo. |
| `e-p4-biz` | `p4_decomp → p8_business` | `Tab 2: STL & Chow` (`default`) | Bảng `fact_decomposition` (Trend, Seasonal, Residual) và `fact_chow_test` (33 giá trị `f_stat`, `p_value`). | `tabs_business.py` truy vấn `read_only` từ Gold và gọi hàm vẽ của `src/04_decomposition/visualizations.py` để render Tab 2. |
| `e-p5-p7` | `p5_var → p7_scenario` | `IRF · FEVD · Granger` (`emphasis`) | 3 bảng ma trận kết quả tính sẵn: `fact_irf`, `fact_fevd`, `fact_granger_causality` (cả khung Ngày & Tháng). | `src/07_scenario_sim_viz/data_access.py` nạp ma trận vào RAM để `whatif_engine.py` tính cú sốc `<35ms`, `network_graph.py` lọc `p <= 0.05` và `sankey_diagram.py` vẽ dòng FEVD. |
| `e-p5-biz` | `p5_var → p8_business` | `Tab 3: VAR & Fan` (`default`) | Bảng `fact_var_forecast` (điểm dự báo & dải quạt 50/80/95% đã quy đổi `forecast_level`), `fact_fevd`, `fact_granger_causality`. | `tabs_business.py` kết nối `src/05_multidim_var/visualizations.py` hiển thị Fan Chart 12 bước và ma trận nhân quả trên Tab 3. |
| `e-p6-biz` | `p6_market_viz → p8_business` | `Tab 1: EDA` (`default`) | Các biểu đồ Plotly tương tác (nến OHLCV `@st.fragment`, Base-100/Excess Return, Market/FX Beta, Rolling Corr 60p, Violin). | `tabs_business.py` gọi các module trong `src/06_market_viz/` (đặc biệt `market_explorer.py`) để render Tab 1. |
| `e-p7-biz` | `p7_scenario → p8_business` | `Tab 4: What-if` (`emphasis`) | Kết quả mô phỏng cú sốc tức thì trên RAM, cảnh báo phanh `>3×σ`, đồ thị HTML PyVis in-memory và Sankey Plotly. | `tabs_business.py` tích hợp `src/07_scenario_sim_viz/scenario_simulator.py` để người dùng nghiệp vụ kéo thanh trượt kịch bản vĩ mô tại Tab 4. |

> **Lưu ý về cơ chế ghi ngược (Write-back Loop):** Trên sơ đồ, các nút `p3_stationarity`, `p4_decomp` và `p5_var` nằm trong nhóm *Kinh tế lượng (Ghi ngược Gold)* — mỗi phân hệ đều ghi kết quả tính sẵn vào `financial_macro.duckdb` theo nguyên tắc cô lập bảng (`p3_*`, `fact_decomposition`/`fact_chow_test`, `fact_var_*`) để tầng Serving (P6–P8) chỉ việc đọc `read_only` với độ trễ thấp.

---

## 4. Luồng 2: Chế Độ Lambda Live (2025–2026) — Live Sandbox & Retrain

> **Tệp DuckDB hoạt động:** `data/03_gold/financial_macro_live.duckdb` (`timeline_mode = "lambda_live"`, là **mặc định** khi khởi chạy `app.py`)  
> **Mục tiêu:** Mô phỏng và vận hành luồng dữ liệu thời gian thực 2025–2026 trên một bản sao cô lập hoàn toàn, kiểm toán delta qua Pandera Speed Gate, tự động cập nhật P3, giám sát Model Drift 2 lớp (MAD + KS-test) và hỗ trợ Retrain VAR hoặc Reset về 2024 tức thì.

### 4.1. Sơ Đồ Luồng Lambda Live (Tương Đương `candidate-live.json`)

```mermaid
flowchart LR
    subgraph SPEED["P1 · Lambda Speed Layer (2025–2026 · Không đè kho gốc)"]
        direction LR
        api_replay["API & Replay Buffer<br/>vnstock · yfinance · Parquet<br/>(stream_replay_buffer)"]
        p2_pandera_gate["P2 · Pandera Gate<br/>Speed Delta Validation<br/>(validate_speed_delta + Quarantine)"]
        live_db[("P1 · Live Sandbox<br/>financial_macro_live.duckdb<br/>(2015–2026 · Làm sạch VCB)")]
        p8_governance["P8 · Quản Trị (Tab 5–6)<br/>Watermark · Drift MAD+KS<br/>(Retrain VAR · Reset 2024)"]
        gold_clone[("P1 · Gold Batch<br/>financial_macro.duckdb<br/>(← Quay lại Batch 2024)")]
    end

    subgraph ECON_LIVE["Trụ Cột II · Kinh Tế Lượng (Đọc & Ghi trên Live DuckDB)"]
        direction LR
        p3_stationarity["P3 · Tính Dừng<br/>Auto-refresh ADF/KPSS<br/>(Cập nhật p3_* Live)"]
        p5_var["P5 · VAR / VARX<br/>Retrain 2015–2026<br/>(Ghi fact_var_* Live)"]
        p4_decomp["P4 · STL & Chow<br/>Robust STL · 33 Chow test<br/>(Đọc từ Live DB)"]
    end

    subgraph VIZ_LIVE["Trụ Cột III · Web Dashboard (Live 2026)"]
        direction LR
        p6_market_viz["P6 · Market EDA<br/>Nến & 5 Ngành (2015–2026)<br/>(Tab 1 Live)"]
        p7_scenario["P7 · What-if Sim<br/>Shock Engine (dưới 35ms Live)<br/>(Tab 4 · IRF sau Retrain)"]
        p8_business["P8 · Nghiệp Vụ<br/>Anh Minh · KPI Live & Tab 1–4<br/>(Cache theo db_mtime)"]
    end

    %% 14 cạnh khớp candidate-live.json
    api_replay -.->|"delta 2025–2026"| p2_pandera_gate
    p2_pandera_gate ==>|"100% Pass"| live_db
    gold_clone -.->|"clone / reset 2024"| live_db
    live_db -.->|"Watermark & Drift"| p8_governance
    live_db -->|"auto-refresh P3"| p3_stationarity
    live_db -->|"chuỗi & sự kiện"| p4_decomp
    live_db -->|"OHLCV & sự kiện"| p6_market_viz
    p8_governance -.->|"Retrain VAR"| p5_var
    p3_stationarity ==>|"chuỗi dừng I(0)"| p5_var
    p4_decomp -->|"Tab 2: STL & Chow"| p8_business
    p5_var ==>|"IRF · FEVD · Granger"| p7_scenario
    p5_var -->|"Tab 3: VAR & Fan"| p8_business
    p6_market_viz -->|"Tab 1: EDA Live"| p8_business
    p7_scenario ==>|"Tab 4: What-if"| p8_business
```

**Đường dẫn chính (`mainPath`):** `api_replay` → `p2_pandera_gate` → `live_db` → `p3_stationarity` → `p5_var` → `p7_scenario` → `p8_business`.

### 4.2. Phân Rã Chi Tiết Từng Nút Trong Luồng 2

#### Giai đoạn 1 — Nạp Vi Sai & Cổng Kiểm Toán Pandera (P1–P2)
1. **`api_replay` — API Vi Sai & Bộ Đệm Phát Lại (`stream_replay_buffer.parquet`):**
   - **Mã nguồn:** `src/01_data_engineering/ingest_incremental.py` (`SYMBOL_TIMEZONES` L46–78; `get_market_eod_cutoff_date` tách giờ đóng cửa sàn VN `15:00 Asia/Ho_Chi_Minh` và sàn Mỹ `16:00 America/New_York`; `[P1-REPLAY-BUFFER]` L222; `[P1-WATERMARK]` `get_watermark()` & `get_bluechip_watermark()` L395–424; `sync_online_delta_to_replay_buffer()`, `step_streaming_replay()`).
   - **Cơ chế:**
     - Chỉ gửi request kéo phần delta mới hơn High-Water Mark (`MAX(full_date)`) cho từng mã.
     - Mọi bản ghi delta từ `vnstock` & `yfinance` được lưu vào `data/02_silver/stream_replay_buffer.parquet` để vừa dự phòng mất mạng/lỗi API, vừa cho phép tua tiến (nạp thêm phiên) hoặc tua lùi (thu hồi sandbox) theo mốc ngày giờ VN cụ thể.
2. **`p2_pandera_gate` — Cổng Kiểm Toán Pandera Đường Nhanh:**
   - **Mã nguồn:** `src/02_data_governance/schemas.py` (`SpeedIndicatorDeltaSchema` L309, `SpeedBluechipDeltaSchema` L325, `[P2-SPEED-GATE]` `validate_speed_delta()` L351–376) và `src/01_data_engineering/ingest_incremental.py` (`_run_pandera_speed_gate()` L377–394).
   - **Cơ chế Quarantine:** Chạy Pandera với `coerce=True, lazy=True`, chặn Null, giá `<= 0`, `volume < 0` và vi phạm OHLC (`high < low`). Các dòng vi phạm bị tách cách ly (`quarantined_count`) và ghi log mà không làm gián đoạn quá trình nạp các mã sạch khác.
3. **`live_db` — Kho Trung Tâm Live Sandbox (`financial_macro_live.duckdb`):**
   - **Mã nguồn:** `src/08_web_dashboard/data_backend.py` (`ensure_live_db_clone()` L60–65, khởi tạo `DashboardBackend(live_mode=True)` L76–85), `src/01_data_engineering/ingest_incremental.py` (`[P1-VCB-SPLIT]` L208 hồi tố chia tách cổ phiếu VCB ngày `03/03/2025` & quét bước nhảy `>10%`, `sync_monthly_macro_to_live_db()`), `src/08_web_dashboard/live_stream_engine.py` (L123–183).
   - **Cơ chế:** Upsert lũy nghiệm (`INSERT OR REPLACE INTO`) vào `fact_timeseries` và `fact_vn_bluechips`, nối tiếp tính lợi suất `daily_return` / `log_return` từ phiên chốt liền trước. Toàn bộ P3–P8 khi ở chế độ Live đều trỏ `db_path` vào tệp này.

#### Giai đoạn 2 — Quản Trị Vòng Đời Lambda, Auto-Refresh P3 & Retrain VAR (P3–P8)
4. **`p8_governance` — Bảng Điều Khiển Lambda, Drift Monitor & Retrain (Tab 5–6 Live):**
   - **Mã nguồn:** `src/08_web_dashboard/tabs_governance.py` (`[P8-RETRAIN-TRIGGER]` L68–228), `src/08_web_dashboard/live_stream_engine.py` (`render_speed_layer_controls()` L60–210), `src/08_web_dashboard/data_backend.py` (`[P8-DRIFT-MAD-KS]` `compute_speed_layer_drift()` L188–260).
   - **3 Chức năng lõi:**
     - *Theo dõi Watermark:* Đối chiếu `batch_watermark` (`MAX(origin_date)` từ `fact_var_forecast`) với `speed_watermark` (`VNINDEX`) và `us_watermark` (`SP500`) để tính `pending_delta_sessions`.
     - *Phát hiện Model Drift 2 lớp (trượt theo `batch_wm`):*
       1. **Lớp 1 (Biên độ ngắn hạn — Robust MAD):** Tính `Z-MAD` trên lợi suất 30 phiên (`ret_30d`) và Drawdown 90 phiên (`dd_90d`) so với phân phối Baseline `<= batch_wm`. Kích hoạt khi `|Z-MAD| > 2.5` (hoặc `dd_90d` Bluechip `< -2.5`; mức `CRITICAL` nếu `< -3.5`).
       2. **Lớp 2 (Dịch chuyển phân phối — KS-test 2 mẫu):** Chạy `scipy.stats.ks_2samp` trên lợi suất ngày khi luồng Live tích lũy đủ `>= 60` phiên. Kích hoạt khi `p < 0.01` và `KS_stat >= 0.08`.
     - *Điều khiển thực nghiệm:* Tua nạp theo ngày & giờ VN (`step_streaming_replay(target_datetime=...)`), kéo API mới nhất (`sync_online_delta_to_replay_buffer` + `step_streaming_replay` + `sync_monthly_macro_to_live_db`), kích hoạt **Retrain VAR**, hoặc **Reset Sandbox về 2024**.
5. **`p3_stationarity` — Tự Động Làm Mới Kiểm Định Tính Dừng (Auto-Refresh):**
   - **Mã nguồn:** `src/08_web_dashboard/live_stream_engine.py` (`_refresh_part3_stationarity(db_path)` L48–57) gọi `src/03_stationarity/data_transformation.py::run_pipeline(db_path=...)`.
   - **Cơ chế:** Chạy tự động mỗi khi có phiên mới được nạp hoặc thu hồi trên Live DB, đảm bảo số quan sát `nobs` trên Tab 6 luôn khớp 100% với dữ liệu Fact hiện hành và chuỗi dừng `stationary_value` sẵn sàng cho Retrain VAR.
6. **`p5_var` — Tái Huấn Luyện VAR / VARX Có Kiểm Soát (2015–2026):**
   - **Mã nguồn:** Kích hoạt từ nút `Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)` tại `tabs_governance.py` (L190–212) theo chuỗi 3 bước tuần tự trên `backend.db_path` (`financial_macro_live.duckdb`):
     1. `IncrementalIngestionPipeline(db_path).sync_monthly_macro_to_live_db(target_db_path=db_path)`
     2. `run_p3_pipeline(db_path=db_path)`
     3. `for _mkey in ["daily_market", "monthly_macro", "monthly_varx"]: run_model(_mkey, write=True, figures=False, db_path=db_path)` (`[P5-RETRAIN-ENTRY]`).
   - **Đầu ra:** Cập nhật nguyên tử 4 bảng `fact_var_*` trên Live DB, đồng bộ `batch_watermark` lên mốc mới nhất và xóa `st.cache_data`.
7. **`p4_decomp` — Đọc Phân Rã STL & Chow Trên Live DB (Giữ Nguyên Bản Chụp 2015–2024):**
   - Truy vấn `read_only` hai bảng `fact_decomposition` (mốc cuối `2024-12-31`) và `fact_chow_test` (3 sự kiện lịch sử 2020–2022) vốn được sao chép từ Gold Batch sang `financial_macro_live.duckdb` để hiển thị trên Tab 2.
   - **Không chạy lại trong Speed Layer hay Retrain VAR** nhằm tránh *end-point bias* của Robust STL trên chu kỳ năm chưa khép kín và giữ nguyên tính khách quan lịch sử của Chow Test.

#### Giai đoạn 3 — Serving Live & Điểm Khôi Phục Baseline (P6–P8 & Gold Batch)
8. **`p6_market_viz` — Market EDA Live (2015–2026):** Đọc chuỗi mở rộng từ Live Sandbox (qua `DataLoader` gộp Silver Parquet + các phiên `> max_silver` từ DuckDB Live) để vẽ nến OHLCV, Base-100/Excess Return, Beta, Rolling Correlation 60p và Violin trên **Tab 1**.
9. **`p7_scenario` — What-if Simulator Live:** Đọc trực tiếp `fact_irf`, `fact_fevd`, `fact_granger_causality` mới nhất sau Retrain VAR để chạy mô phỏng `<35ms` trên RAM, vẽ mạng PyVis và Sankey FEVD trên **Tab 4**; hỗ trợ nạp trực tiếp cú sốc 30 phiên gần nhất.
10. **`p8_business` — Không Gian Nghiệp Vụ Live:** Khởi chạy mặc định ở chế độ Lambda Live (`app.py` L90–93). `DashboardBackend` tự kiểm tra `db_mtime` (thời điểm sửa tệp DuckDB) để tự làm mới bộ đệm KPI khi Live DB thay đổi, đồng thời giữ Dual-Mode UX (ẩn hoàn toàn nút kỹ thuật khỏi người dùng nghiệp vụ).
11. **`gold_clone` — Khôi Phục Về Gold Batch 2024:** Bấm `Reset Sandbox về 2024` gọi `DashboardBackend.reset_live_db_to_baseline()` (`[P8-RESET-SANDBOX]` L69–74) dùng `shutil.copy2` sao chép nguyên trạng `financial_macro.duckdb` đè lên `financial_macro_live.duckdb`, xóa toàn bộ cache và `st.rerun()`.

### 4.3. Tự Động Hóa Luồng 2 Cho Production (CLI & Apache Airflow)

Ngoài giao diện bấm tay trên Streamlit Tab 5, Luồng 2 đã có sẵn 2 kịch bản điều phối tự động (hiện **chưa bật lịch mặc định** để giữ ổn định môi trường cục bộ):

- **CLI Scheduled Sync (`src/01_data_engineering/run_daily_sync.py`, `[P1-SCHEDULED-SYNC]`):**
  - Chạy trọn 1 chu kỳ: `ensure_live_sandbox_exists` → `sync_online_delta_to_replay_buffer` → `step_streaming_replay` → `sync_monthly_macro_to_live_db` → `run_p3_pipeline`.
  - Hỗ trợ `--dry-run`, `--skip-online-api`, cơ chế retry khóa tệp DuckDB (`max_retries=3`, `retry_delay_sec=5.0`) và ghi log vào `logs/daily_sync.log`.
  - Gợi ý lịch cron / Task Scheduler: `15:15` T2–T6 (sau đóng cửa HOSE) và `04:15` T3–T7 (sau đóng cửa NYSE).
- **Apache Airflow 2.x Blueprint (`dags/it5425_lambda_dag.py`, `[P1-AIRFLOW-DAG]`):**
  - DAG `it5425_lambda_speed_layer_daily` với chuỗi phụ thuộc tuần tự:
    `p1_sync_speed_layer >> p2_pandera_quality_gate >> p3_refresh_stationarity >> p8_check_model_drift`.
  - Nếu `p2_pandera_quality_gate` trả `FAILED`, DAG dừng ngay lập tức (chặn nhánh sau). Bước `p8_check_model_drift` chỉ phát cảnh báo để quản trị viên duyệt Retrain (Human-in-the-loop).

### 4.4. Phân Tích Chi Tiết 14 Mối Liên Kết (Edges — `candidate-live.json`)

| Mã Cạnh (Archify) | Liên Kết (`From → To`) | Nhãn & Kiểu (`variant/role`) | Hợp Đồng Dữ Liệu Truyền Qua (Payload / Artifact / Bảng) | Cơ Chế Thực Thi & Điểm Neo Mã Nguồn |
| :--- | :--- | :--- | :--- | :--- |
| `e-api-p2` | `api_replay → p2_pandera_gate` | `delta 2025–2026` (`dashed/async`) | DataFrame lô bản ghi vi sai (`df_delta`, `kind="indicator"` hoặc `"bluechip"`) mới hơn High-Water Mark từ API `vnstock`/`yfinance` hoặc `stream_replay_buffer.parquet`. | Kích hoạt bất đồng bộ khi bấm *Kéo dữ liệu mới nhất* / *Nạp đến mốc thời gian* trên Tab 5 (`live_stream_engine.py`) hoặc CLI (`run_daily_sync.py`) gọi `_run_pandera_speed_gate()` trong `ingest_incremental.py`. |
| `e-p2-live` | `p2_pandera_gate → live_db` | `100% Pass` (`emphasis`) | `df_clean` đã vượt kiểm toán `SpeedIndicatorDeltaSchema` / `SpeedBluechipDeltaSchema` (`coerce=True, lazy=True`); các dòng lỗi đã bị tách Quarantine (`quarantined_count`). | Upsert lũy nghiệm (`INSERT OR REPLACE INTO`) vào `fact_timeseries` & `fact_vn_bluechips` trên `financial_macro_live.duckdb`, kèm hồi tố chia tách cổ phiếu VCB (`[P1-VCB-SPLIT]`). |
| `e-clone-live` | `gold_clone → live_db` | `clone / reset 2024` (`dashed/return`) | Bản sao nhị phân nguyên vẹn của `data/03_gold/financial_macro.duckdb` (mốc `2015–2024`). | Thực thi bởi `DashboardBackend.ensure_live_db_clone()` (khởi tạo lần đầu) hoặc `reset_live_db_to_baseline()` (`[P8-RESET-SANDBOX]`, khi bấm *Reset Sandbox về 2024*) qua `shutil.copy2`. |
| `e-live-gov` | `live_db → p8_governance` | `Watermark & Drift` (`dashed/branch`) | `batch_watermark`, `speed_watermark` (VN), `us_watermark` (US), `pending_delta_sessions`, và danh sách cảnh báo Drift 2 lớp (`Z-MAD`, `KS-test p-value`). | `DashboardBackend.get_lambda_status_summary()` & `compute_speed_layer_drift()` (`[P8-DRIFT-MAD-KS]`) truy vấn `read_only` trên Live DB để hiển thị lên Tab 5. |
| `e-live-p3` | `live_db → p3_stationarity` | `auto-refresh P3` (`default`) | Chuỗi mở rộng `2015–2026` trong `fact_timeseries` của `financial_macro_live.duckdb`. | Tự động gọi `_refresh_part3_stationarity(backend.db_path)` ngay sau mỗi lần nạp/tua phiên (`live_stream_engine.py` L48–57, L135, L168) để cập nhật `p3_stationarity_diagnostics`, `p3_acf_pacf` & `stationary_value`. |
| `e-live-p4` | `live_db → p4_decomp` | `chuỗi & sự kiện` (`default`) | Bản chụp `fact_decomposition` (tới `2024-12-31`) và `fact_chow_test` (3 sự kiện 2020–2022) đã có sẵn trong `financial_macro_live.duckdb` (clone từ Gold Batch, **không tính lại trên 2025–2026**). | Kết nối `read_only` qua `backend.db_path` (`tabs_business.py` L171–195) để đọc trực tiếp kết quả STL & 33 kiểm định Chow mà không chạy lại P4 (tránh *end-point bias* của STL). |
| `e-live-p6` | `live_db → p6_market_viz` | `OHLCV & sự kiện` (`default`) | Gộp Silver Parquet (`2015–2024`) + các phiên mới hơn `max_silver` trong `financial_macro_live.duckdb` (`fact_timeseries`, `fact_vn_bluechips`). | `DataLoader.get_indicator()` (`data_loader.py` L104–120) và `DashboardBackend` tự nối liền mạch chuỗi 2015–2026 cho P6 vẽ Market EDA Live. |
| `e-gov-var` | `p8_governance → p5_var` | `Retrain VAR` (`dashed/return`) | Lệnh kích hoạt có kiểm soát (Human-in-the-loop) truyền `db_path = backend.db_path` (`financial_macro_live.duckdb`). | Nút *Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)* tại `tabs_governance.py` L190–212 chạy tuần tự: `sync_monthly_macro_to_live_db` → `run_p3_pipeline` → `run_model` cho 3 cấu hình VAR/VARX. |
| `e-p3-var` | `p3_stationarity → p5_var` | `chuỗi dừng I(0)` (`emphasis`) | Chuỗi dừng `stationary_value` đã được làm mới tới mốc Live `2025–2026` trong `financial_macro_live.duckdb`. | Đầu vào bắt buộc cho quá trình Retrain VAR (`data_prep.py` đọc trên `db_path` Live) nhằm đảm bảo mô hình tái huấn luyện đạt điều kiện ổn định vòng tròn đơn vị. |
| `e-p4-biz` | `p4_decomp → p8_business` | `Tab 2: STL & Chow` (`default`) | Kết quả Robust STL & bảng xếp hạng Chow Test (bản chụp lịch sử 2015–2024 đọc từ Live DB). | `tabs_business.py` render Tab 2 từ `fact_decomposition` & `fact_chow_test` trên `backend.db_path` (cố định mốc 2024, không thay đổi khi Speed Layer nạp 2025–2026). |
| `e-p5-p7` | `p5_var → p7_scenario` | `IRF · FEVD · Granger` (`emphasis`) | Ma trận `fact_irf`, `fact_fevd`, `fact_granger_causality` của nhánh **`monthly_macro` (`model_frequency="MONTHLY"`, 11 biến)** phiên bản mới sau khi Retrain trên Live DB. | `ScenarioSimulatorComponent(..., model_frequency="MONTHLY")` (`tabs_business.py` L317) đọc từ Live DB qua `src/07_scenario_sim_viz/data_access.py` để động cơ What-if tính tác động theo cấu trúc thị trường 2025–2026 mới nhất. |
| `e-p5-biz` | `p5_var → p8_business` | `Tab 3: VAR & Fan` (`default`) | `fact_var_forecast` (với `origin_date` mới sau Retrain), Fan Chart 12 bước và ma trận Granger Live. | `tabs_business.py` hiển thị dự báo cập nhật tại Tab 3 sau khi cache được xóa (`st.cache_data.clear()`). |
| `e-p6-biz` | `p6_market_viz → p8_business` | `Tab 1: EDA Live` (`default`) | Nến OHLCV 2015–2026, Base-100/Excess Return, Beta, Rolling Corr 60p & Violin đuôi béo phản ánh cú sốc mới nhất. | `tabs_business.py` render Tab 1 Live (tự làm mới theo `db_mtime` của `financial_macro_live.duckdb`). |
| `e-p7-biz` | `p7_scenario → p8_business` | `Tab 4: What-if` (`emphasis`) | Phản ứng xung tức thì `<35ms` trên RAM, mạng PyVis Live, Sankey FEVD và nút nạp cú sốc 30 phiên thực tế gần nhất. | `tabs_business.py` phục vụ người dùng nghiệp vụ stress-test danh mục trên Tab 4 trong trạng thái Dual-Mode an toàn (ẩn toàn bộ nút kỹ thuật). |

---

## 5. So Sánh Đối Chiếu Hai Luồng & Cơ Chế Chuyển Đổi

| Tiêu chí | Luồng 1 — Batch Baseline (2015–2024) | Luồng 2 — Lambda Live (2025–2026) |
| :--- | :--- | :--- |
| **Giá trị `timeline_mode`** | `"snapshot_2024"` | `"lambda_live"` *(mặc định khi chạy `app.py`)* |
| **Tệp DuckDB đích** | `data/03_gold/financial_macro.duckdb` | `data/03_gold/financial_macro_live.duckdb` |
| **Tính bất biến** | Đóng băng tuyệt đối (Immutable Master Storage) | Sandbox có thể nạp delta, tua thời gian, Retrain & Reset |
| **Nguồn dữ liệu mới** | Không (chỉ đọc bản chốt 2015–2024) | `vnstock` + `yfinance` → `stream_replay_buffer.parquet` → Live DB |
| **Kiểm toán P2** | 7 Pandera Batch/Gold Schemas + Rolling Hampel (`3×MAD`) | `validate_speed_delta()` (Pandera Speed Gate + Quarantine dòng lỗi) |
| **P3 Tính dừng** | Tính sẵn trong Batch & ghi vào Gold gốc | Tự động chạy lại (`_refresh_part3_stationarity`) mỗi khi nạp/tua delta |
| **P4 STL & Chow** | Tính sẵn trong Batch (`fact_decomposition`, `fact_chow_test`) | Đọc `read_only` bản chụp 2015–2024 từ Live DB (**không chạy lại** để tránh *end-point bias* của STL) |
| **P5 VAR / VARX** | Khóa cố định khớp 100% Báo cáo LaTeX & Slide | Hỗ trợ Retrain 3 cấu hình (`daily_market`, `monthly_macro`, `monthly_varx`) chỉ ghi vào Live DB |
| **Tab 5–6 (P8 Quản trị)** | Chế độ chỉ đọc; **ẩn** nút kéo API, tua ngày & Retrain | Mở đầy đủ: Watermark, Drift Monitor (MAD + KS-test), Speed Layer Controls, Retrain VAR, Reset 2024 |
| **Làm mới Cache Web** | Cố định theo snapshot | Tự vô hiệu hóa cache KPI theo `db_mtime` + `st.cache_data.clear()` khi nạp/retrain/reset |

### Cơ Chế Hai Tầng Chuyển Đổi Trong Web Dashboard (`src/08_web_dashboard/`)
1. **Tầng UX (`mode` ở Sidebar — `app.py`):**
   - `business` (Nghiệp vụ): Hiển thị 4 thẻ Executive KPI + 4 Tab Storytelling (Tab 1 P6, Tab 2 P4, Tab 3 P5, Tab 4 P7).
   - `governance` (Quản trị Kỹ thuật): Hiển thị Tab 5 (Data Health, Lambda Watermark, Drift, Speed Controls, Retrain) & Tab 6 (ADF/KPSS, Bartlett ACF/PACF).
2. **Tầng Dữ liệu (`timeline_mode` ở Tab 5 — `tabs_governance.py`):**
   - Chuyển đổi trực tiếp giữa `lambda_live` (Luồng 2) và `snapshot_2024` (Luồng 1) trên toàn bộ 6 Tab.

---

## 6. Hướng Dẫn Thực Thi & Lưu Ý Kỹ Thuật Cho AI Agents

### 6.1. Các Lệnh Thực Thi Chính (Chạy Từ Thư Mục `IT5425-Project-TimeSeries/`)

```bash
# --- LUỒNG 1: XÂY DỰNG LẠI BATCH BASELINE (2015–2024) ---
python src/01_data_engineering/ingest_raw.py
python src/01_data_engineering/clean_transform.py
python src/01_data_engineering/build_lakehouse.py
python src/02_data_governance/quality_check.py
python src/03_stationarity/run_pipeline.py
python src/04_decomposition/main.py
python src/05_multidim_var/run_pipeline.py

# --- LUỒNG 2: ĐỒNG BỘ SPEED LAYER QUA CLI (KHÔNG ĐỤNG GOLD GỐC) ---
python src/01_data_engineering/run_daily_sync.py --dry-run
python src/01_data_engineering/run_daily_sync.py

# --- KHỞI CHẠY WEB DASHBOARD (MẶC ĐỊNH LAMBDA LIVE) ---
streamlit run src/08_web_dashboard/app.py

# --- CHẠY BỘ KIỂM THỬ TỰ ĐỘNG ---
pytest tests/
```

### 6.2. Lưu Ý Quan Trọng Khi AI Agent Đọc/Sửa Mã Nguồn

1. **Cách import giữa các phân hệ `01_*` → `08_*`:** Tên thư mục bắt đầu bằng chữ số nên không import trực tiếp theo kiểu package Python thông thường; các module tự chèn đường dẫn thư mục đích vào `sys.path` hoặc dùng `importlib.util.spec_from_file_location`. Đặc biệt chú ý tránh xung đột tên tệp `constants.py` (có mặt ở cả `06_market_viz`, `07_scenario_sim_viz`, `08_web_dashboard`).
2. **Khóa tệp DuckDB trên Windows:** Một tệp `.duckdb` không thể vừa mở `read_only=False` vừa có tiến trình khác giữ kết nối mở. Mọi truy vấn đọc phải dùng `read_only=True` và đóng kết nối sạch (`with DataLoader(...) as loader:` hoặc `con.close()`). Khi ghi ở P5 (`gold_writer.py`), luôn dùng transaction `BEGIN TRANSACTION ... COMMIT / ROLLBACK`.
3. **Đảm bảo tách biệt 2 luồng khi viết tính năng/test mới:**
   - Truyền tường minh tham số `db_path` (hoặc dùng bản sao tạm trong `pytest` `tmp_path`) khi kiểm thử ghi P1/P3/P4/P5 để không bao giờ làm thay đổi `data/03_gold/financial_macro.duckdb`.
4. **Tra cứu nhanh bằng Tag:** Toàn bộ 41 điểm neo logic cốt lõi đã được gắn tag dạng `[P1-VCB-SPLIT]`, `[P2-SPEED-GATE]`, `[P5-RETRAIN-ENTRY]`, `[P7-CHOLESKY-SOLVE]`, `[P8-DRIFT-MAD-KS]`... — xem bảng chỉ mục đầy đủ tại `src/CODE_MAP.md`.
