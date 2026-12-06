# Hệ thống Quản trị Hồ dữ liệu Đa tầng và Trực quan hóa Chuỗi thời gian: Phân tích Kinh tế lượng Đa biến & Mô phỏng Lan truyền Cú sốc Vĩ mô – Tài chính

> **Học phần:** Quản trị Dữ liệu và Trực quan hóa (**IT5425**) — Kỳ 2026.1  
> **Đơn vị:** Trường Công nghệ Thông tin và Truyền thông — Đại học Bách khoa Hà Nội (HUST)  
> **Giảng viên hướng dẫn:** TS. Nguyễn Văn Sơn  
> **Nhóm thực hiện:** Nhóm 8 (7 thành viên — 8 phân hệ kỹ thuật)

Hệ thống kết hợp **Hồ dữ liệu 3 tầng (Medallion Lakehouse)** trên DuckDB/Parquet, biến thể **Kiến trúc Lambda** (tách tập nền học thuật 2015–2024 và luồng cập nhật 2025–2026), chuỗi mô hình **kinh tế lượng đa biến** (ADF/KPSS, Robust STL, Chow Test, VAR/VARX, FEVD) và **Web Dashboard Streamlit phân quyền Dual-Mode** phục vụ giám sát thị trường và mô phỏng rủi ro *What-if*.

> **Phạm vi học thuật:** Dự án không nhằm dự đoán giá chứng khoán ngắn hạn theo từng phiên (chuỗi giá là bước đi ngẫu nhiên $I(1)$), mà tập trung vào (1) quản trị & giám sát thị trường Việt Nam cùng 5 nhóm ngành trụ cột và (2) định lượng cơ chế lan truyền cú sốc vĩ mô – tài chính phục vụ quản trị rủi ro.

---

## 1. Thành viên Nhóm & Phân công 8 Phân hệ

| Phân hệ | Chuyên đề kỹ thuật | Phụ trách | MSSV | Mã nguồn |
| :---: | :--- | :--- | :---: | :--- |
| **Phần 1** | Kỹ nghệ dữ liệu, Medallion Lakehouse, Kiến trúc Lambda & `DataLoader` SDK | **Lưu Phúc Bảo** *(Nhóm trưởng)* | 202416131 | [src/01_data_engineering/](src/01_data_engineering/) |
| **Phần 2** | Quản trị chất lượng dữ liệu, Hợp đồng Pandera & Rolling Hampel Filter | **Nguyễn Thành Long** | 20235142 | [src/02_data_governance/](src/02_data_governance/) |
| **Phần 3** | Biến đổi chuỗi dừng $I(0)$, Kiểm định song song ADF/KPSS & Dải Bartlett | **Vũ Hoàng Dương** | 202416175 | [src/03_stationarity/](src/03_stationarity/) |
| **Phần 4** | Phân rã Robust STL, Small Multiples & Kiểm định điểm gãy Chow Test | **Nguyễn Minh Tuấn** | 20232356 | [src/04_decomposition/](src/04_decomposition/) |
| **Phần 5** | Mô hình VAR/VARX đa biến, Nhân quả Granger, FEVD & Fan Chart | **Đỗ Hồng Đức** | 20235040 | [src/05_multidim_var/](src/05_multidim_var/) |
| **Phần 6** | Phân tích thị giác tương tác (`Market Explorer` — Tab 1) & 5 ngành Bluechip | **Lưu Phúc Bảo** *(Nhóm trưởng)* | 202416131 | [src/06_market_viz/](src/06_market_viz/) |
| **Phần 7** | Mô phỏng kịch bản What-if ($<35\text{ms}$), Mạng lưới PyVis & Sankey FEVD | **Trần Quang Huy** | 20235112 | [src/07_scenario_sim_viz/](src/07_scenario_sim_viz/) |
| **Phần 8** | Web Dashboard Streamlit tập trung, Đăng nhập RBAC, Caching & Storytelling | **Nguyễn Hữu Dũng** | 20235052 | [src/08_web_dashboard/](src/08_web_dashboard/) |

> Chi tiết kỹ thuật và kết quả thực nghiệm đầy đủ xem tại [BaoCao.pdf](BaoCao.pdf) và bản đồ tra cứu nhanh theo Tag tại [src/CODE_MAP.md](src/CODE_MAP.md).

---

## 2. Kiến trúc Hệ thống

Hệ thống thu thập **16 chuỗi thời gian** (**11 chỉ số thị trường – vĩ mô** và **5 cổ phiếu Bluechip đại diện 5 ngành**: `VCB`, `FPT`, `HPG`, `VIC`, `MWG`) từ **4 nguồn dữ liệu** (`vnstock`, `yfinance`, FRED CSV API, GSO/SBV/IMF), tổ chức theo mô hình **Medallion 3 tầng** kết hợp **Kiến trúc Lambda thu gọn (`Immutable Baseline + Live Sandbox Clone`)**:

```text
[4 Nguồn Dữ Liệu: vnstock | yfinance | FRED CSV API | GSO/SBV/IMF]
      │
      ▼
[01_Bronze]  CSV thô bất biến (Audit Trail)
      │  • Chuẩn hóa lịch Mon–Fri (ffill, tuyệt đối không bfill)
      │  • Vá lỗi chia tách VCB, chặn volume ảo 200x, cắt sàn WTI +0.01 USD
      ▼
[02_Silver]  Apache Parquet (Snappy) phân vùng Hive: indicator={key}/year={YYYY}/
      │  • Cổng kiểm toán Pandera (24+ quy tắc) + Rolling Hampel (3×MAD, gắn cờ không xóa)
      ▼
[03_Gold — Kiến trúc Lambda 2 phân vùng cô lập]
   ├── Batch Layer (Bất biến 2015–2024): data/03_gold/financial_macro.duckdb
   │      • Star Schema: dim_date, dim_indicator, dim_events, fact_timeseries, fact_vn_bluechips
   │      • View v_market_macro_asof (ASOF LEFT JOIN theo release_date chống Look-ahead Bias)
   │      • Kết quả phân tích pre-computed của P3 (dừng), P4 (STL/Chow), P5 (VAR/IRF/FEVD)
   └── Speed Layer (Trực tuyến 2025–2026): data/03_gold/financial_macro_live.duckdb
          • High-Water Mark theo múi giờ VN/Mỹ + stream_replay_buffer.parquet
          • Cổng Pandera Quarantine + Phát hiện Drift (MAD > 2.5 & KS-test)
          • Tái huấn luyện khép vòng (Retrain P3 → P5 trên bản sao Live) & Reset tức thì về 2024
      │
      ▼  (DataLoader SDK: read_only=True + Zero-copy Arrow)
[Web Dashboard Streamlit Dual-Mode 6 Tabs — Đăng nhập phân quyền RBAC]
   ├── Chế độ Nghiệp vụ (analyst / admin):
   │      Tab 1: Thị trường & 5 Ngành (P6)   │ Tab 2: Robust STL & Chow Test (P4)
   │      Tab 3: Mô hình VAR & Fan Chart (P5)│ Tab 4: What-if (<35ms), PyVis & Sankey (P7)
   └── Chế độ Quản trị Kỹ thuật (chỉ admin):
          Tab 5: Hồ dữ liệu, Pandera & Lambda│ Tab 6: Chẩn đoán dừng ADF/KPSS & Bartlett (P3)
```

---

## 3. Điểm nổi bật Kỹ thuật

- **Hiệu năng OLAP & Zero-copy Arrow (P1):** Truy vấn lọc và tổng hợp chuỗi dài hạn trên DuckDB nhanh gấp **164,4 lần** SQLite (Q3), phân vùng Hive giảm **32,6%** thời gian quét đĩa và Peak RAM chỉ **0,05 MB**.
- **Quản trị dữ liệu kháng nhiễu (P2):** Hơn **24 quy tắc Pandera** (cả Batch và Speed Quarantine) cùng **Rolling Hampel Filter** ($3\times\text{MAD}$, điểm đổ vỡ $50\%$) gắn cờ giữ vết các biến cố lịch sử (dầu WTI âm 20/04/2020, Covid-19, chu kỳ tăng lãi suất 2022) thay vì xóa dữ liệu.
- **Kinh tế lượng nghiêm ngặt (P3–P5):** Kiểm định song song ADF & KPSS chọn **10/11 chuỗi dừng $I(0)$** (ghi nhận trung thực *chưa kết luận* với `FEDFUNDS`), phân rã Robust STL (sai số tái dựng $\approx 3{,}64\times 10^{-12}$), 33 cặp kiểm định Chow và mô hình VAR/VARX chọn bậc trễ theo BIC + Portmanteau kiểm chứng ổn định $\max|\lambda| < 1$.
- **Mô phỏng tức thì & Trực quan hóa tương tác (P6–P7):** Biểu đồ nến OHLCV cô lập bằng `@st.fragment`, thuật toán chống đè nhãn 5 ngành, động cơ What-if giải hệ Cholesky trong RAM (**$<35\text{ms}$**) tích hợp nút nạp cú sốc thực tế 30 phiên gần nhất từ Speed Layer.
- **Dashboard phân quyền & Tối ưu 4 lớp (P8):** Cổng đăng nhập băm mật khẩu `PBKDF2-HMAC-SHA256 + salt`, kiểm tra quyền phía máy chủ, khóa tạm sau 5 lần sai, điều hướng lazy `st.segmented_control`, `@st.cache_data` tự làm mới theo `(db_path, mtime)` và hỗ trợ giao diện **Sáng/Tối** đồng bộ biểu đồ Plotly.

---

## 4. Cài đặt, Khởi chạy & Hướng dẫn Sử dụng Nhanh

### Yêu cầu môi trường
- **Python 3.11+** (khuyên dùng **3.11** hoặc **3.12**; cần `streamlit>=1.50.0` cho theme Sáng/Tối và `segmented_control`) và **Git**.

### Bước 1: Tải mã nguồn, tạo môi trường ảo và cài thư viện
```bash
git clone https://github.com/luuphucbao/IT5425-Project-TimeSeries.git
cd IT5425-Project-TimeSeries
python -m venv .venv
```
Kích hoạt môi trường ảo và cài gói phụ thuộc:
```powershell
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Nếu PowerShell chặn chạy script, chạy trước:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process

# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### Bước 2: Chuẩn bị Kho dữ liệu (`data/`) & CSDL Gold (`financial_macro.duckdb`)
Do thư mục dữ liệu và tệp DuckDB không lưu trên Git (`.gitignore`), chọn **1 trong 2 cách**:
- **Cách 1 (Khuyên dùng — nhanh nhất, 30 giây):**
  1. Tải bộ dữ liệu chuẩn của nhóm tại [**Google Drive — Dữ liệu chuẩn IT5425**](https://drive.google.com/drive/folders/1E9HMof7rnXy5AqDNrPnmWu2BCbGFw2gg?hl=vi).
  2. Giải nén vào thư mục gốc `IT5425-Project-TimeSeries/` sao cho có đủ 3 tầng `data/01_bronze/`, `data/02_silver/` và `data/03_gold/financial_macro.duckdb`.
- **Cách 2 (Tự tái lập toàn bộ dữ liệu & mô hình từ mã nguồn):**
```bash
python src/01_data_engineering/ingest_raw.py          # P1: Tải dữ liệu thô Bronze (4 nguồn)
python src/01_data_engineering/clean_transform.py     # P1: Làm sạch & xuất Silver Parquet (Hive)
python src/01_data_engineering/build_lakehouse.py     # P1: Khởi tạo DuckDB Gold Star Schema
python src/01_data_engineering/ingest_incremental.py  # P1: Tạo Replay Buffer 2025–2026 (Lambda)
python src/02_data_governance/quality_check.py        # P2: Kiểm toán Pandera & xuất báo cáo sức khỏe
python src/03_stationarity/run_pipeline.py            # P3: Biến đổi dừng I(0) & ADF/KPSS
python src/04_decomposition/main.py                   # P4: Phân rã Robust STL & Chow Test
python src/05_multidim_var/run_pipeline.py            # P5: Ước lượng VAR/VARX, IRF, FEVD & Fan Chart
```

### Bước 3: Khởi chạy Web Dashboard và Đăng nhập
```bash
streamlit run src/08_web_dashboard/app.py
```
Mở trình duyệt tại `http://localhost:8501` và đăng nhập bằng 1 trong 2 tài khoản DEMO mặc định (khi chưa cấu hình `.streamlit/secrets.toml`):

| Tài khoản | Mật khẩu | Vai trò & Quyền truy cập |
| :--- | :--- | :--- |
| `analyst` | `analyst@2026` | **Chế độ Nghiệp vụ** (Tab 1–4, chỉ đọc) |
| `admin` | `admin@2026` | **Nghiệp vụ + Quản trị Kỹ thuật** (Tab 1–6: Lambda Live, nạp API, Retrain VAR, Reset Sandbox) |

*(Ghi chú bảo mật: sai mật khẩu 5 lần sẽ khóa tạm 60 giây; phiên tự hết hạn sau 30 phút không thao tác.)*

### Bước 4: Hướng dẫn trải nghiệm nhanh trên Dashboard (3 phút)
1. **Chế độ Nghiệp vụ (Tab 1–4 — đăng nhập `analyst` hoặc `admin`):**
   - Quan sát **4 thẻ Executive KPI** đầu trang (truy vấn trực tiếp từ DuckDB), chọn khung thời gian ở Sidebar (`1M`, `6M`, `1Y`, `5Y`, `ALL`) và chuyển giữa 4 Tab bằng thanh điều hướng (hoặc nút *Tiếp theo* cuối mỗi Tab):
   - **Tab 1 (Thị trường & 5 Ngành):** Xem nến OHLCV (bật/tắt chỉ báo kỹ thuật không tải lại trang), so sánh sức mạnh tương đối Base-100/Excess Return & Market/FX Beta của 5 Bluechip (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`), Linked Views sự kiện vĩ mô, tương quan lăn và Violin đuôi dày.
   - **Tab 2 (Phân rã STL & Chow):** Xem 3 thành phần Xu thế – Mùa vụ – Phần dư cùng bảng kiểm định điểm gãy cấu trúc Chow Test tại 3 sự kiện lớn.
   - **Tab 3 (VAR & Fan Chart):** Xem dải dự báo bất định (50%, 80%, 95%), ma trận nhân quả Granger và phân rã phương sai FEVD.
   - **Tab 4 (What-if & PyVis):** Kéo thanh trượt cú sốc (Fed, USD/VND, dầu WTI, S&P 500) để xem phản ứng tức thì ($<35\text{ms}$), thử nút **Nạp Cú Sốc Thực Tế (Speed Layer)** và tương tác mạng lưới rủi ro PyVis / Sankey FEVD.
2. **Chế độ Quản trị Kỹ thuật (Tab 5–6 — chọn trên Sidebar khi đăng nhập `admin`):**
   - **Tab 5 (Hồ dữ liệu & Kiến trúc Lambda):** Chuyển qua lại giữa **Batch Baseline (2015–2024)** và **Lambda Live (2025–2026)**; bấm **`+5 phiên`**, **`+20 phiên`** hoặc bật **Auto Streaming** để thấy mốc Watermark và 4 thẻ KPI tự động cập nhật; xem chứng nhận Pandera, cảnh báo Drift (`MAD` & `KS-test`), chạy thử **Retrain VAR** trên bản sao cô lập hoặc bấm **Reset về 2024**.
   - **Tab 6 (Chẩn đoán Dừng & Bartlett):** Đối chiếu song song kết quả ADF/KPSS và biểu đồ ACF/PACF kèm dải tiệm cận Bartlett.
3. **Đổi giao diện Sáng / Tối:** Mở menu `⋮` góc trên phải $\to$ *Settings* $\to$ *Theme* (*Light* / *Dark* / *System*) — toàn bộ biểu đồ Plotly và thẻ KPI tự động đồng bộ màu nền.

### Xử lý nhanh sự cố thường gặp
- **Báo thiếu `financial_macro.duckdb`:** Chưa thực hiện **Bước 2** (chưa copy tệp vào `data/03_gold/` hoặc chưa chạy pipeline dựng kho).
- **Trùng cổng `8501`:** Chạy `streamlit run src/08_web_dashboard/app.py --server.port 8502`.
- Xem thêm hướng dẫn chi tiết từng thao tác tại [HuongDan_Chay_Dashboard.md](HuongDan_Chay_Dashboard.md).

---

## 5. Kiểm thử Tự động (`pytest`)

Dự án có **210 ca kiểm thử tự động** phủ toàn bộ 8 phân hệ trong thư mục `tests/`:

```powershell
# Chạy toàn bộ bộ kiểm thử
python -m pytest tests/ -q

# Hoặc chạy từng phân hệ tiêu biểu
python -m pytest tests/test_data_engineering.py tests/test_lambda_architecture.py -v
python -m pytest tests/test_data_governance.py tests/test_stationarity.py -v
python -m pytest tests/test_decomposition.py tests/test_multidim_var.py -v
python -m pytest tests/test_market_viz.py tests/test_simulation.py -v
python -m pytest tests/test_dashboard.py tests/test_dashboard_auth.py -v
```

---

## 6. Cấu trúc Thư mục & Tài liệu Trọng tâm

```text
IT5425-Project-TimeSeries/
├── .streamlit/                              # Cấu hình Streamlit & bảng màu [theme.light] / [theme.dark]
├── dags/                                    # DAG Apache Airflow mẫu cho Production (it5425_lambda_dag.py)
├── data/                                    # Hồ dữ liệu 3 tầng (01_bronze, 02_silver, 03_gold)
├── src/                                     # Mã nguồn 8 phân hệ (01_data_engineering -> 08_web_dashboard)
│   └── CODE_MAP.md                          # Bản đồ tra cứu nhanh mã nguồn theo Tag phản biện (<3s)
├── deliverables/
│   ├── chapters/                            # Các chương LaTeX thành phần (\input vào BaoCao.tex)
│   ├── docs/                                # Báo cáo sức khỏe dữ liệu (JSON), benchmark độ trễ & ghi chú từng phần
│   └── figures/                             # Biểu đồ 300 DPI & HTML Plotly offline cho báo cáo
├── tests/                                   # 14 tệp kiểm thử tự động (210 ca pytest)
├── BaoCao.tex / BaoCao.pdf                  # Báo cáo học thuật tổng hợp của Nhóm 8 (75 trang)
├── Slide_ThuyetTrinh_Nhom8.tex / .pdf       # Slide thuyết trình Beamer (13 trang, biên dịch XeLaTeX)
├── KichBan_ThuyetTrinh_Storytelling_Nhom8.md# Kịch bản thuyết trình storytelling & bộ câu hỏi phản biện
├── HuongDan_Chay_Dashboard.md               # Hướng dẫn cài đặt, chạy và demo Dashboard từ số 0
├── PROJECT_WORKFLOWS.md                     # Đặc tả luồng vận hành toàn hệ thống
└── requirements.txt                         # Danh sách thư viện phụ thuộc chuẩn hóa
```

### Cấu trúc Báo cáo LaTeX ([BaoCao.tex](BaoCao.tex) $\to$ [BaoCao.pdf](BaoCao.pdf))

| Chương | Nội dung chính | Nguồn LaTeX |
| :---: | :--- | :--- |
| **Chương 1** | Tổng quan hệ thống, phân tích nghiệp vụ & Hồ sơ đóng góp 7 thành viên (Mục 1.2) | `BaoCao.tex` |
| **Chương 2** | Phần 1: Kỹ thuật dữ liệu, Kiến trúc Lambda & Thực nghiệm OLAP | `BaoCao.tex` |
| **Chương 3** | Phần 2: Quản trị & Kiểm soát chất lượng dữ liệu (Pandera, Hampel) | `deliverables/chapters/02_data_governance.tex` |
| **Chương 4** | Phần 3: Biến đổi & Chẩn đoán tính dừng (ADF/KPSS, Bartlett) | `deliverables/chapters/03_stationarity.tex` |
| **Chương 5** | Phần 4: Phân rã Robust STL & Kiểm định điểm gãy Chow Test | `deliverables/chapters/04_decomposition.tex` |
| **Chương 6** | Phần 5: Mô hình VAR/VARX đa biến, Granger, FEVD & Fan Chart | `deliverables/chapters/05_multidim_var.tex` |
| **Chương 7** | Phần 6: Phân tích thị giác tương tác & Giám sát thị trường 5 ngành | `BaoCao.tex` |
| **Chương 8** | Phần 7: Mô phỏng kịch bản What-if, Mạng lưới PyVis & Sankey | `deliverables/chapters/07_scenario_sim_viz.tex` |
| **Chương 9** | Phần 8: Kiến trúc Web Dashboard tập trung, RBAC, Caching & Storytelling | `deliverables/chapters/08_web_dashboard.tex` |
