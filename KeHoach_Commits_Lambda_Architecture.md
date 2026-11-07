# KẾ HOẠCH CHI TIẾT CÁC COMMIT NÂNG CẤP KIẾN TRÚC LAMBDA (LAMBDA ARCHITECTURE: BATCH, SPEED & SERVING LAYERS)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425) — SoICT, Đại học Bách khoa Hà Nội  
> **Đề tài:** *Hệ thống Quản trị Hồ Dữ liệu Đa tầng (Time-Series Medallion Lakehouse) và Phân tích Kinh tế lượng Chuỗi Thời gian Đa biến cho Thị trường Tài chính Việt Nam*  
> **Mục tiêu nâng cấp:** Chuyển đổi hệ thống từ mô hình **Static Snapshot (2015–2024)** sang mô hình **Lambda Architecture (Batch Layer + Speed Layer + Serving Layer)** — đáp ứng kỳ vọng của giảng viên về khả năng *"Mô phỏng kéo dữ liệu thực thời gian thực (Real-time / Incremental Stream)"* đồng thời **bảo toàn 100% tính nhất quán số liệu của Báo cáo LaTeX (2015–2024)** và toàn bộ bộ kiểm thử `pytest` hiện có.  
> **Nhánh phát triển đề xuất:** `feature/lambda-architecture-realtime`

---

## 1. TỔNG QUAN KIẾN TRÚC LAMBDA & KHOẢNG TRỐNG KỸ THUẬT HIỆN TẠI (GAP ANALYSIS)

### 1.1. Sơ đồ vận hành Kiến trúc Lambda trong Dự án IT5425

```mermaid
flowchart TD
    subgraph Sources ["Nguồn Dữ Liệu Thực (2015–2026)"]
        S_HIST["Dữ liệu Chuẩn Báo cáo<br/>(01/01/2015 – 31/12/2024)"]
        S_LIVE["Nguồn Kéo Thực Tế (2025–2026)<br/>vnstock / yfinance + Replay Buffer"]
    end

    subgraph BatchLayer ["1. BATCH LAYER (Kinh tế lượng & Hồ Dữ liệu Chuẩn)"]
        B_DB[("financial_macro.duckdb<br/>(Immutable Gold 2015–2024)")]
        B_MODEL["Mô hình Nặng (Batch Estimation):<br/>- Phân rã Robust STL (P04)<br/>- Điểm gãy Chow Test (P04)<br/>- Ma trận VAR/VARX, IRF, FEVD (P05)"]
        S_HIST --> B_DB --> B_MODEL
    end

    subgraph SpeedLayer ["2. SPEED LAYER (Incremental Pull & Streaming Replay)"]
        SP_PIPE["IncrementalIngestionPipeline<br/>(High-Water Mark + Delta Extraction)"]
        SP_DB[("financial_macro_live.duckdb<br/>(Session Clone + Real-time Delta)")]
        SP_STREAM["Streaming Replay Engine<br/>(@st.fragment 1.5s tick-by-tick)"]
        S_LIVE --> SP_PIPE --> SP_DB
        SP_PIPE --> SP_STREAM --> SP_DB
    end

    subgraph ServingLayer ["3. SERVING LAYER (Streamlit 6 Tabs + What-if RAM Engine)"]
        SV_KPI["4 Thẻ KPI Động + Nến Tab 1<br/>(Phản ánh tức thì cú sập FPT / VN-Index 2026)"]
        SV_WHATIF["Tab 4: Live Shock -> What-if Engine<br/>(Lấy cú sốc 2026 nhân ma trận Batch IRF < 35ms)"]
        SV_GOV["Tab 5: Drift Monitor & Batch Retrain<br/>(Phát hiện lệch pha > 3σ & Kích hoạt Re-fit VAR)"]
    end

    B_MODEL --> SV_WHATIF
    SP_DB --> SV_KPI
    SP_DB --> SV_WHATIF
    SP_DB --> SV_GOV
    SV_GOV -.->|"Periodic / On-demand Reconciliation"| B_MODEL
```

---

### 1.2. Đánh giá 6 Khoảng trống Kỹ thuật trong Codebase hiện tại (6 Gaps)

Qua rà soát trực tiếp mã nguồn tại `src/01_data_engineering/`, `src/05_multidim_var/`, `src/06_market_viz/`, `src/07_scenario_sim_viz/` và `src/08_web_dashboard/`, hệ thống hiện có các khoảng trống sau cần tinh chỉnh để hoàn thiện Kiến trúc Lambda:

| Mã Gap | Phân hệ liên quan | Hiện trạng trong Codebase | Giải pháp Tinh chỉnh theo Kiến trúc Lambda |
| :---: | :--- | :--- | :--- |
| **G1** | **Speed Layer Ingestion**<br/>(`src/01_data_engineering/ingest_incremental.py`) | 1. Đã có `get_bluechip_watermark()` (dòng 50) nhưng **chưa có hàm kéo và merge delta cho bảng `fact_vn_bluechips`** (5 mã `FPT`, `VCB`, `HPG`, `VIC`, `MWG`).<br/>2. Hàm `merge_delta_into_duckdb()` (dòng 175) đang gán cứng `daily_return = NULL, log_return = NULL`.<br/>3. Chưa có tệp **Offline Replay Buffer** lưu sẵn dữ liệu thực 2025–2026 phòng khi phòng bảo vệ mất mạng hoặc demo ngoài giờ giao dịch. | 1. Bổ sung `fetch_bluechip_delta()` và `merge_bluechip_delta_into_duckdb()`.<br/>2. Tự động tính nối tiếp `daily_return` và `log_return` từ phiên liền trước tại điểm Watermark khi merge.<br/>3. Tạo script/buffer `data/02_silver/stream_replay_2025_2026.parquet` chứa dữ liệu thực 2025–2026 (bao gồm nhịp giảm của FPT và biến động tỷ giá) để làm nguồn phát lại (Replay) ổn định 100%. |
| **G2** | **Serving Backend Isolation**<br/>(`src/08_web_dashboard/data_backend.py`) | `DashboardBackend` đang mở trực tiếp `data/03_gold/financial_macro.duckdb` ở chế độ `read_only=True`. Nếu ghi trực tiếp dữ liệu 2025–2026 vào tệp này sẽ làm lệch số liệu 2015–2024 trong cuốn `BaoCao.pdf` và làm hỏng các bài test cố định mốc 2024. | Cài đặt cơ chế **Dual-Timeline DB Routing**:<br/>- Chế độ `snapshot_2024`: Đọc nguyên bản `financial_macro.duckdb` (`read_only=True`).<br/>- Chế độ `lambda_live`: Tự động clone sang `financial_macro_live.duckdb` để phục vụ Speed Layer ghi/đọc vi sai và Batch Retraining mà không chạm vào DB gốc. |
| **G3** | **UI Shell & Streaming Engine**<br/>(`src/08_web_dashboard/ui_components.py`, `live_stream_engine.py`) | 1. 4 thẻ KPI trong `ui_components.py` (dòng 110–145) đang đóng cứng chuỗi văn bản tĩnh `(Chốt kỳ 31/12/2024)`.<br/>2. Chưa có bảng điều khiển Speed Layer trên Sidebar và chưa có cơ chế `@st.fragment` để mô phỏng kéo dữ liệu nhảy nến theo thời gian thực. | 1. Cập nhật nhãn 4 thẻ KPI động theo `max_date` thực tế trong DB kèm badge `[📌 BATCH 2024]` hoặc `[🔴 LIVE STREAM]`.<br/>2. Xây dựng `live_stream_engine.py` cung cấp 3 thao tác: **Pull API Delta**, **Start/Stop Streaming Replay (`@st.fragment`)**, và **Reset về Mốc 2024**. |
| **G4** | **Tab 1 & Tab 4 Reconciliation**<br/>(`src/06_market_viz/market_explorer.py`, `src/07_scenario_sim_viz/scenario_simulator.py`) | 1. Tab 1 (`candlestick.py`, `sector_performance.py`) đang đọc từ tệp Parquet tĩnh `data/02_silver/` thay vì hợp nhất phần dữ liệu mới trong DuckDB live.<br/>2. Tab 4 (`scenario_simulator.py`) mới chỉ có thanh trượt thủ công và kịch bản lịch sử (2008, 2020, 2022), chưa kết nối với cú sốc thực tế từ Speed Layer. | 1. Nâng cấp hàm nạp dữ liệu của Tab 1 để tự động nối (append/reconcile) các phiên giao dịch mới từ `financial_macro_live.duckdb`, giúp biểu đồ nến và đường sức mạnh ngành (FPT, VCB...) vẽ tiếp sang năm 2025–2026.<br/>2. Thêm nút **"⚡ Nạp Cú Sốc Thực Tế Từ Speed Layer (Live Shock Injection)"** trên Tab 4 để đẩy biến động mới nhất vào ma trận VAR trong $< 35\text{ms}$. |
| **G5** | **Tab 5 Drift Monitor & Periodic Batch Retraining**<br/>(`src/08_web_dashboard/tabs_governance.py`, `src/05_multidim_var/run_pipeline.py`) | Tab 5 mới hiển thị kiểm toán tĩnh Pandera; chưa có bảng đối chiếu độ lệch giữa `Batch Watermark` và `Speed Watermark`, chưa có cảnh báo **Model Drift** và nút kích hoạt **Batch Retraining**. | Bổ sung панель **"🔄 Quản trị Vòng đời Lambda: Watermark, Drift Detection & Batch Retraining"** tại Tab 5: phát hiện cổ phiếu/chỉ số biến động vượt ngưỡng $2.5\sigma$, cho phép bấm nút chạy lại pipeline ước lượng VAR (`run_model`) trên mẫu mở rộng và xả bộ đệm Speed Layer. |
| **G6** | **Kiểm thử Tự động & Kịch bản Bảo vệ**<br/>(`tests/test_lambda_architecture.py`, `Kich_Ban_Demo_Dashboard.md`) | Chưa có bài kiểm thử tự động cho luồng Speed Layer, Dual-DB isolation và Batch Retraining; kịch bản bảo vệ chưa có phân cảnh trả lời thầy về Real-time & Lambda Architecture. | Viết mới `tests/test_lambda_architecture.py` ($\ge 10$ test cases) đảm bảo 100% test cũ + mới đều pass; cập nhật `Kich_Ban_Demo_Dashboard.md` thêm phân cảnh demo trực tiếp kéo dữ liệu thực & giải thích kiến trúc Lambda. |

---

## 2. LỘ TRÌNH 6 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Chuỗi commit tuân thủ đúng chuẩn **Conventional Commits (tiếng Việt không dấu)** đồng nhất với lịch sử Git của dự án:

```text
Commit 1: feat(p01-speed): hoan thien incremental ingestion cho bluechips, tinh log return vi sai va bo dem replay 2025-2026
   │
   ▼
Commit 2: feat(p08-backend): nang cap DashboardBackend ho tro dual-db isolation, watermark tracking va phat hien model drift
   │
   ▼
Commit 3: feat(p08-stream): xay dung live_stream_engine voi st.fragment replay va cap nhat dong KPI header, sidebar lambda
   │
   ▼
Commit 4: feat(p06-p07-serving): dong bo bieu do nen tab 1 voi speed layer va tich hop live shock injection vao tab 4 what-if
   │
   ▼
Commit 5: feat(p08-governance): tich hop bang giam sat concept drift va nut kich hoat periodic batch retraining tren tab 5
   │
   ▼
Commit 6: test-docs(lambda): bo sung unit test kien truc lambda va cap nhat kich ban demo bao ve truoc hoi dong
```

---

## 3. ĐẶC TẢ KỸ THUẬT CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Hoàn thiện Speed Layer Ingestion (`ingest_incremental.py`) & Bộ đệm Dữ liệu Thực 2025–2026
- **Commit Message:**
  ```text
  feat(p01-speed): hoan thien incremental ingestion cho bluechips, tinh log return vi sai va bo dem replay 2025-2026
  ```
- **Các tệp thay đổi / tạo mới:**
  - [`src/01_data_engineering/ingest_incremental.py`](src/01_data_engineering/ingest_incremental.py) *(cập nhật)*
  - `data/02_silver/stream_replay_buffer.parquet` *(tạo mới — bộ đệm dữ liệu giao dịch thực tế sau 2024)*
- **Nội dung công việc chi tiết:**
  1. **Khắc phục việc thiếu `daily_return` và `log_return` khi nạp vi sai (`merge_delta_into_duckdb`)**:
     - Trước khi insert chuỗi delta mới của `indicator_key`, truy vấn giá đóng cửa cuối cùng (`prev_close`) tại ngày `watermark` trong bảng `fact_timeseries`.
     - Tính toán đầy đủ `daily_return = (close_t - close_{t-1}) / close_{t-1}` và `log_return = np.log(close_t / close_{t-1})` cho toàn bộ các phiên trong lô delta, đảm bảo không phát sinh giá trị `NULL`.
  2. **Mở rộng Incremental Ingestion cho 5 mã cổ phiếu trụ (`fact_vn_bluechips`)**:
     - Cài đặt phương thức `fetch_bluechip_delta(ticker, start_date, end_date)` lấy dữ liệu OHLCV thực tế từ `vnstock` / `yfinance` (hoặc từ `stream_replay_buffer.parquet` khi offline).
     - Cài đặt phương thức `merge_bluechip_delta_into_duckdb(con, ticker, df_delta)` cập nhật vào bảng `fact_vn_bluechips` kèm `sector_name`, `daily_return`, `log_return` theo cơ chế lũy đẳng `INSERT OR REPLACE INTO`.
  3. **Hàm mô phỏng kéo từng bước (`step_streaming_replay(n_sessions=1)`)**:
     - Cho phép lấy đúng `n_sessions` phiên giao dịch kế tiếp sau mốc Watermark hiện tại từ bộ đệm dữ liệu thực 2025–2026 (trong đó phản ánh sát thực tế biến động thị trường 2025–2026, bao gồm nhịp điều chỉnh sâu của cổ phiếu `FPT`, biến động `VNINDEX` và tỷ giá `USDVND`) để phục vụ chế độ phát lại thời gian thực (Streaming Replay) trên UI.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy thử nghiệm trên bản sao DB tạm: sau khi gọi `step_streaming_replay(5)`, cả `fact_timeseries` và `fact_vn_bluechips` đều tăng thêm 5 phiên mới sau `2024-12-31`, với 0 giá trị `NULL` ở cột `log_return`.

---

### 🔹 Commit 2: Nâng cấp `DashboardBackend` hỗ trợ Dual-DB Isolation, Watermark Tracking & Drift Detection
- **Commit Message:**
  ```text
  feat(p08-backend): nang cap DashboardBackend ho tro dual-db isolation, watermark tracking va phat hien model drift
  ```
- **Các tệp thay đổi:**
  - [`src/08_web_dashboard/constants.py`](src/08_web_dashboard/constants.py) *(cập nhật)*
  - [`src/08_web_dashboard/data_backend.py`](src/08_web_dashboard/data_backend.py) *(cập nhật)*
- **Nội dung công việc chi tiết:**
  1. **Cơ chế cách ly 2 môi trường dữ liệu (Dual-Timeline Isolation)**:
     - Giữ tệp gốc `data/03_gold/financial_macro.duckdb` tuyệt đối bất biến (`Immutable Batch Baseline 2015–2024`).
     - Thêm phương thức `ensure_live_db_clone() -> Path` trong `DashboardBackend`: Tự động sao chép tệp gốc sang `data/03_gold/financial_macro_live.duckdb` nếu chưa tồn tại, và phương thức `reset_live_db_to_baseline()` để khôi phục tức thì về trạng thái `2024-12-31`.
  2. **Truy vấn trạng thái Kiến trúc Lambda (`get_lambda_status_summary()`)**:
     - Trả về từ điển gồm:
       - `batch_watermark`: Ngày cuối cùng được dùng để huấn luyện mô hình VAR trong bảng `fact_var_forecast` / cấu hình Batch (`2024-12-31` hoặc ngày vừa retrain).
       - `speed_watermark`: Ngày mới nhất (`MAX(full_date)`) hiện có trong `fact_timeseries` của Speed Layer.
       - `delta_sessions_count`: Số phiên giao dịch mới ở Speed Layer chưa được hợp nhất vào Batch Model.
  3. **Cơ chế phát hiện Lệch pha / Cú sốc Ngoại mẫu (`compute_speed_layer_drift()`)**:
     - So sánh lợi suất lũy kế 30 phiên gần nhất trên Speed Layer của từng chỉ số (`VNINDEX`, `USDVND`, `OIL_WTI`...) và 5 cổ phiếu Bluechips (`FPT`, `VCB`, `HPG`, `VIC`, `MWG`) với phân phối lịch sử 2015–2024 ($\mu \pm 2.5\sigma$).
     - Trả về danh sách các biến đang có cú sốc lớn (ví dụ: `FPT` giảm mạnh năm 2026 vượt ngưỡng $-2.5\sigma$) để hiển thị cảnh báo Drift và gợi ý nạp vào What-if Engine hoặc chạy Batch Retraining.
- **Tiêu chí nghiệm thu (Verification):**
  - Kiểm tra `pytest tests/test_dashboard.py` vẫn pass 100% ở chế độ mặc định; kiểm tra `ensure_live_db_clone()` tạo bản sao độc lập không khóa tệp gốc.

---

### 🔹 Commit 3: Xây dựng `live_stream_engine.py`, Điều khiển Lambda trên Sidebar & KPI Header Động
- **Commit Message:**
  ```text
  feat(p08-stream): xay dung live_stream_engine voi st.fragment replay va cap nhat dong KPI header, sidebar lambda
  ```
- **Các tệp thay đổi / tạo mới:**
  - `src/08_web_dashboard/live_stream_engine.py` *(tạo mới)*
  - [`src/08_web_dashboard/ui_components.py`](src/08_web_dashboard/ui_components.py) *(cập nhật)*
  - [`src/08_web_dashboard/app.py`](src/08_web_dashboard/app.py) *(cập nhật)*
- **Nội dung công việc chi tiết:**
  1. **Xây dựng `src/08_web_dashboard/live_stream_engine.py`**:
     - Đóng gói component điều khiển Speed Layer với 2 chế độ vận hành:
       - **Chế độ Kéo theo Lô (Manual / On-demand Incremental Pull)**: Nút `"🔄 Kéo Dữ liệu Thực (Incremental Sync)"` cho phép chọn bước nhảy (+5 phiên, +20 phiên, hoặc kéo thẳng tới hiện tại 2026), hiển thị log trực quan: `Watermark cũ -> Đang kéo API vnstock/yfinance -> Kiểm định Pandera -> Merge vào DuckDB`.
       - **Chế độ Luồng Thời gian thực (Auto-Streaming Replay với `@st.fragment(run_every="1.5s")`)**: Khi bật công tắc `"🔴 Bật Luồng Mô phỏng Real-Time (1.5s/phiên)"`, fragment tự động kéo thêm 1 phiên giao dịch mới sau mỗi 1.5 giây và làm tươi trực tiếp dải KPI Cards + biểu đồ giám sát nhanh mà không gây reload toàn trang.
  2. **Cập nhật `render_executive_kpi_header()` trong `ui_components.py`**:
     - Thay thế chuỗi tĩnh `"(Chốt kỳ 31/12/2024)"` bằng ngày Watermark thực tế lấy từ `kpi_data["watermark_date"]` (ví dụ: `📊 VN-Index (Phiên 07/11/2026)` khi ở chế độ Live, và `📊 VN-Index (Chốt kỳ 31/12/2024)` khi ở chế độ Snapshot).
     - Hiển thị thêm thông tin cổ phiếu biến động mạnh nhất ở chiều giảm (Top Drawdown/Shock, ví dụ `FPT` khi đang điều chỉnh mạnh) bên cạnh cổ phiếu dẫn dắt.
  3. **Cập nhật `render_sidebar_controls()` trong `ui_components.py`**:
     - Bổ sung hộp điều khiển **"⚡ Tầng Dữ Liệu Lambda (Timeline Mode)"**:
       - `📌 Chốt kỳ Báo cáo (Batch 2015–2024)` (Mặc định khi khởi động để khớp báo cáo).
       - `🔴 Luồng Thời gian thực (Lambda Live 2025–2026)` (Kích hoạt Speed Layer & Live DB).
- **Tiêu chí nghiệm thu (Verification):**
  - Khởi chạy Dashboard, chuyển công tắc sang `🔴 Luồng Thời gian thực`, bấm kéo dữ liệu hoặc bật Auto-Stream: 4 thẻ KPI trên đỉnh trang tự động nhảy số và cập nhật ngày tháng sang năm 2025–2026 mượt mà.

---

### 🔹 Commit 4: Đồng bộ Biểu đồ Nến Tab 1 với Speed Layer & Tích hợp "Live Shock Injection" vào Tab 4 What-if
- **Commit Message:**
  ```text
  feat(p06-p07-serving): dong bo bieu do nen tab 1 voi speed layer va tich hop live shock injection vao tab 4 what-if
  ```
- **Các tệp thay đổi:**
  - [`src/06_market_viz/candlestick.py`](src/06_market_viz/candlestick.py) & [`src/06_market_viz/sector_performance.py`](src/06_market_viz/sector_performance.py) & [`src/06_market_viz/market_explorer.py`](src/06_market_viz/market_explorer.py) *(cập nhật)*
  - [`src/07_scenario_sim_viz/scenario_simulator.py`](src/07_scenario_sim_viz/scenario_simulator.py) *(cập nhật)*
  - [`src/08_web_dashboard/tabs_business.py`](src/08_web_dashboard/tabs_business.py) *(cập nhật)*
- **Nội dung công việc chi tiết:**
  1. **Hợp nhất khung nhìn (Serving Layer Reconciliation) trên Tab 1**:
     - Trong `load_candlestick_data()` và `load_sector_data()`: Sau khi đọc dữ liệu lịch sử 2015–2024 từ Parquet Silver, nếu hệ thống đang chạy ở chế độ `Lambda Live` và có các bản ghi mới hơn `2024-12-31` trong `financial_macro_live.duckdb` (`fact_timeseries` và `fact_vn_bluechips`), tự động nối (append) phần vi sai này vào DataFrame trước khi tính SMA-20, SMA-50, Bollinger Bands và Sức mạnh tương đối 5 ngành (Normalized Base 100).
     - Nhờ đó, khi người dùng kéo dữ liệu năm 2025–2026, biểu đồ Nến và đường biến động của 5 mã (`FPT`, `VCB`, `HPG`, `VIC`, `MWG`) trên Tab 1 lập tức vẽ nối dài sang năm 2026, phản ánh trực quan nhịp sụt giảm của `FPT` hay biến động của `VNINDEX`.
  2. **Cầu nối Speed Layer $\to$ Batch Layer trên Tab 4 ("⚡ Live Shock Injection")**:
     - Tại đầu Tab 4 (`scenario_simulator.py`), bổ sung thanh công cụ **"📡 Nạp Cú Sốc Thực Tế Từ Speed Layer (Lambda Real-Time Shock)"**:
       - Tự động đọc biến động thực tế 30 phiên gần nhất từ Speed Layer (ví dụ: biến động tỷ giá `USDVND`, giá dầu `OIL_WTI`, chỉ số `SP500`, lãi suất...).
       - Khi bấm nút **"⚡ Áp dụng Cú sốc Hiện tại (2026) vào Mô hình VAR"**, các thanh trượt (Sliders) tự động nhảy về đúng biên độ biến động thực tế vừa diễn ra và kích hoạt `run_whatif_simulation()` trong $< 35\text{ms}$ để dự báo phản ứng của `VNINDEX` trong 12 kỳ tới!
- **Tiêu chí nghiệm thu (Verification):**
  - Sau khi kéo dữ liệu sang năm 2026, mở Tab 1 thấy trục thời gian của biểu đồ Nến và 5 ngành kéo dài đến năm 2026; mở Tab 4 bấm nút *Nạp Cú Sốc Thực Tế* thấy đường dự báo What-if cập nhật tức thì dưới 50ms.

---

### 🔹 Commit 5: Tích hợp Bảng Giám sát Concept Drift & Nút Kích hoạt Periodic Batch Retraining trên Tab 5
- **Commit Message:**
  ```text
  feat(p08-governance): tich hop bang giam sat concept drift va nut kich hoat periodic batch retraining tren tab 5
  ```
- **Các tệp thay đổi:**
  - [`src/08_web_dashboard/tabs_governance.py`](src/08_web_dashboard/tabs_governance.py) *(cập nhật)*
- **Nội dung công việc chi tiết:**
  1. **Bổ sung Khu vực "🔄 Quản Trị Vòng Đời Kiến Trúc Lambda (Watermark & Concept Drift)" trên Tab 5**:
     - Hiển thị 3 thẻ trạng thái đồng bộ:
       - `Mốc Huấn luyện Batch (Batch Watermark)`: Mặc định `2024-12-31`.
       - `Mốc Dữ liệu Luồng (Speed Watermark)`: Ngày mới nhất vừa kéo về (ví dụ `2026-11-07`).
       - `Độ trễ Hợp nhất (Pending Delta)`: Số bản ghi mới trên Speed Layer đang chờ Batch Layer tái huấn luyện.
     - Hiển thị bảng **Giám sát Trôi dạt Mô hình & Cú sốc Cổ phiếu Trụ (Drift & Anomaly Monitor)**: Chỉ rõ mã nào trong năm 2025–2026 đang có biên độ lệch vượt ngưỡng lịch sử (ví dụ: cảnh báo `FPT` giảm sâu vượt ngưỡng $-2.5\sigma$, khuyến nghị tái ước lượng).
  2. **Nút bấm "⚙️ Chạy Chu Trình Hợp Nhất & Tái Huấn Luyện Mô Hình VAR (Run Batch Retraining)"**:
     - Khi người dùng bấm nút trên Tab 5:
       1. Thực thi kiểm định hợp đồng dữ liệu Pandera trên tập dữ liệu mở rộng trong `financial_macro_live.duckdb`.
       2. Gọi trực tiếp `run_model("daily_market", write=True, figures=False, db_path=live_db_path)` từ [`src/05_multidim_var/run_pipeline.py`](src/05_multidim_var/run_pipeline.py) để ước lượng lại ma trận hệ số VAR, IRF, FEVD và Granger trên toàn bộ chuỗi thời gian mở rộng.
       3. Cập nhật `Batch Watermark = Speed Watermark` (đưa `Pending Delta` về `0`), xóa cache `@st.cache_data.clear()` và hiển thị thông báo hoàn tất kèm thời gian chạy thực tế (~1.5 – 2.5 giây).
- **Tiêu chí nghiệm thu (Verification):**
  - Bấm nút *Run Batch Retraining* trên Tab 5: tiến trình chạy thành công không lỗi, bảng `fact_var_forecast` và `fact_irf` trong `financial_macro_live.duckdb` được cập nhật bộ hệ số mới, `Pending Delta` trở về 0.

---

### 🔹 Commit 6: Bộ Kiểm thử Tự động `test_lambda_architecture.py` & Cập nhật Kịch bản Bảo vệ
- **Commit Message:**
  ```text
  test-docs(lambda): bo sung unit test kien truc lambda va cap nhat kich ban demo bao ve truoc hoi dong
  ```
- **Các tệp thay đổi / tạo mới:**
  - `tests/test_lambda_architecture.py` *(tạo mới)*
  - [`Kich_Ban_Demo_Dashboard.md`](Kich_Ban_Demo_Dashboard.md) *(cập nhật)*
  - [`deliverables/docs/08_p08/README.md`](deliverables/docs/08_p08/README.md) *(cập nhật)*
- **Nội dung công việc chi tiết:**
  1. **Xây dựng `tests/test_lambda_architecture.py` gồm 10 bài kiểm thử tự động**:
     - `test_immutable_baseline_duckdb_preserved`: Đảm bảo tệp gốc `financial_macro.duckdb` luôn giữ đúng mốc `2024-12-31` sau mọi thao tác trên Speed Layer.
     - `test_incremental_bluechips_and_log_return_computation`: Kiểm tra nạp delta cho cả `VNINDEX` và `FPT` tính đúng `daily_return` và `log_return` (không có `NULL`).
     - `test_streaming_replay_step_advances_watermark`: Kiểm tra mỗi bước replay đẩy High-Water Mark tiến lên đúng số phiên chỉ định.
     - `test_drift_detection_identifies_fpt_shock`: Kiểm tra hàm phát hiện drift bắt đúng tín hiệu khi `FPT` sụt giảm mạnh trong dữ liệu 2025–2026.
     - `test_batch_retraining_reconciliation_updates_gold_tables`: Kiểm tra chu trình Retrain cập nhật thành công `fact_var_forecast` và `fact_irf` trên DB tạm.
  2. **Cập nhật `Kich_Ban_Demo_Dashboard.md`**:
     - Bổ sung lời thoại và thao tác thực chiến khi TS. Nguyễn Văn Sơn hỏi: *"Chứng khoán là phải real-time, các em mô phỏng kéo dữ liệu thực và giải quyết độ trễ của mô hình kinh tế lượng như thế nào?"* (Thao tác bật công tắc Lambda Live $\to$ chạy Streaming Replay nhảy nến $\to$ nạp Live Shock vào What-if $\to$ bấm Batch Retrain ở Tab 5).
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy toàn bộ `pytest` trên toàn dự án: 100% test suites cũ và mới đều `PASSED`.
