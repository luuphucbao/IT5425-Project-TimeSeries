# Kế Hoạch Chi Tiết Các Commit Hoàn Thiện Mảng Chuyên Môn 8 (Kiến Trúc Web Dashboard Tập Trung 6 Tabs, Tối Ưu Caching, Visual Storytelling & Bộ Slide Thuyết Trình Nhóm)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Mảng chuyên môn:** Phần 8 — Kiến trúc Web Dashboard Tập trung, Tối ưu Hiệu năng Truy vấn, Kể chuyện Dữ liệu & Chiến lược Thuyết trình Nhóm (*Central Dashboard Architecture, UX/UI Performance, Data Storytelling & Master Presentation*)  
> **Người phụ trách:** Nguyễn Hữu Dũng (MSSV: 20235052 — Thành viên 7, Trọng số: 12.5%)  
> **Thư mục trọng tâm:** `src/08_web_dashboard/`, `tests/test_dashboard.py`, `deliverables/figures/08_web_dashboard/`, `deliverables/presentation/`, `deliverables/docs/08_p08/`, `deliverables/chapters/08_web_dashboard.tex`  
> **Cơ sở đối chiếu:** Bản đặc tả kỹ thuật tại [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) (dòng 735–797, 826, 871) so với hiện trạng repository [`IT5425-Project-TimeSeries/`](./).

---

## 1. Đánh giá Hiện trạng & Khoảng trống Kỹ thuật (Gap Analysis)

### 1.1. Những gì đã có sẵn (Baseline hiện tại)
Nhờ sự hoàn tất chuẩn mực của 7 phân hệ chuyên môn từ Phần 1 đến Phần 7, toàn bộ các thành phần lõi cần thiết cho Dashboard đã sẵn sàng:
- **Hạ tầng Dữ liệu Lakehouse DuckDB Gold (`data/03_gold/financial_macro.duckdb`)**:
  - Đã có đầy đủ các bảng dữ liệu thị trường và vĩ mô: `dim_calendar`, `dim_indicator`, `dim_historical_events`, `fact_timeseries` (11 chỉ số, 10 năm 2015–2024), `fact_vn_bluechips` (5 cổ phiếu đầu ngành `VCB`, `FPT`, `HPG`, `VIC`, `MWG`), view `v_market_macro_asof` (cộng bù độ trễ công bố `release_lag_days`), và view `v_sector_relative_strength` từ **Phần 1**.
  - Đã có chứng nhận kiểm định chất lượng dữ liệu sạch [`data_health_report.json`](deliverables/docs/02_p02/data_health_report.json) với 100% hợp đồng Pandera vượt qua từ **Phần 2**.
  - Đã có bảng `fact_stationarity_test` lưu trữ kết quả kiểm định ADF và KPSS từ **Phần 3**.
  - Đã có các bảng kết quả phân rã chuỗi thời gian `fact_decomposition` (15.762 dòng phân rã Robust STL) và bảng kiểm định điểm gãy cấu trúc `fact_chow_test` (33 dòng cho 3 sự kiện lớn) từ **Phần 4**.
  - Đã có 4 bảng kết quả kinh tế lượng đa biến VAR/VARX: `fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf` từ **Phần 5**.
- **Các UI Components độc lập từ các thành viên**:
  - **Phần 6 (Nhóm trưởng Lưu Phúc Bảo)**: Module [`src/06_market_viz/market_explorer.py`](src/06_market_viz/market_explorer.py) với component `MarketExplorerComponent` (Nến OHLCV, tương quan lăn, phân phối lợi suất, sức mạnh tương đối 5 ngành Bluechips).
  - **Phần 4 (Nguyễn Minh Tuấn)**: Hàm [`build_p4_figure_from_duckdb()`](src/04_decomposition/visualizations.py) và `get_all_p4_figures_for_dashboard()` trả về trực tiếp đối tượng Plotly Figure từ DuckDB Gold (STL 4 panels, Seasonal Subseries, Cycle Plot, Chow test summary).
  - **Phần 5 (Đỗ Hồng Đức)**: Module [`src/05_multidim_var/var_service.py`](src/05_multidim_var/var_service.py) (`VARAnalyticsService`) và hàm `build_p5_dashboard_figures()` (Fan Chart dự báo đa biến với dải tin cậy 80%/95%, ma trận Granger heatmap, sơ đồ phân rã phương sai FEVD 100% stacked area).
  - **Phần 7 (Trần Quang Huy)**: Module [`src/07_scenario_sim_viz/scenario_simulator.py`](src/07_scenario_sim_viz/scenario_simulator.py) (`render_scenario_simulator`, `ScenarioSimulatorComponent`) tích hợp thanh trượt 5 cú sốc vĩ mô What-if engine ($< 50$ms), đồ thị mạng lưới rủi ro PyVis in-memory và sơ đồ Sankey FEVD.
  - **Phần 2 (Nguyễn Thành Long)**: Module [`src/02_data_governance/visualize_data_health.py`](src/02_data_governance/visualize_data_health.py) (Ma trận khuyết thiếu, phân phối lợi suất năm, ngưỡng bất thường Hampel 3-sigma).
  - **Phần 3 (Vũ Hoàng Dương)**: Module [`src/03_stationarity/stationarity_dashboard.py`](src/03_stationarity/stationarity_dashboard.py) (`render_stationarity_dashboard`, `StationarityDashboardComponent` chẩn đoán tính dừng ADF/KPSS và Correlogram Bartlett).

---

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (6 Gaps cốt lõi)

| Mã Gap | Yêu cầu trong `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 735–797) | Hiện trạng trong Repository | Hành động cần thực hiện |
| :---: | :--- | :--- | :--- |
| **G1** | **Khởi tạo Phân hệ `src/08_web_dashboard/`, Design Tokens & Tầng Caching Đa tầng**: Xây dựng cấu trúc module, định nghĩa Design Tokens chuẩn Stephen Few/Tufte/Wilke, và lớp `data_backend.py` quản lý kết nối DuckDB an toàn `read_only=True` qua `@st.cache_resource`, cơ chế băm tham số `@st.cache_data`. | Thư mục `src/08_web_dashboard/` chưa tồn tại trong repo; chưa có hệ hằng số tokens và tầng kết nối tập trung tối ưu Caching. | Khởi tạo thư mục `src/08_web_dashboard/`, tạo `constants.py` (Tokens màu sắc, typography, kích thước, mapping nhãn), và `data_backend.py` (Lớp `DashboardBackend` kết nối DuckDB, pushdown SQL query, nạp KPI cards, kiểm tra `data_health_report.json`). |
| **G2** | **UI Shell: Sidebar Điều hướng Thông minh & Executive KPI Header (Stephen Few)**: Thiết kế Header với 4 KPI Cards tóm tắt sức khỏe thị trường; Sidebar thông minh chứa bộ chuyển đổi Chế độ hiển thị (Dual-Mode UX Toggle), bộ chọn khoảng thời gian nhanh (Quick Range: 1M, 6M, 1Y, 5Y, 10Y), bộ chuyển đổi Theme Dark/Light, và Huy hiệu Kiểm định Chất lượng Dữ liệu (Data Health Badge). | Chưa có module dựng UI Shell, chưa có hàm render KPI cards và thanh Sidebar điều hướng phân tách 2 chế độ. | Xây dựng `src/08_web_dashboard/ui_components.py`: Cài đặt `render_executive_kpi_header()`, `render_sidebar_controls()`, `render_data_health_badge()`, quản lý trạng thái phiên `st.session_state` mượt mà. |
| **G3** | **Cài đặt Chế độ 1 — Phân tích Nghiệp vụ & Kể chuyện Kinh tế 4 Tabs (Business Storytelling Mode)**: Triển khai luồng kể chuyện dữ liệu 3 hồi (Cole Knaflic): Hồi 1 (Bối cảnh & Phân hóa ngành — Tab 1), Hồi 2 (Cú sốc đứt gãy lịch sử — Tab 2), Hồi 3 (Mô hình hóa VAR — Tab 3 & Giả lập chính sách What-if — Tab 4). | Các UI components từ P04, P05, P06, P07 nằm rải rác ở các thư mục riêng lẻ, chưa được xâu chuỗi thành một mạch phân tích kinh tế thống nhất. | Xây dựng `src/08_web_dashboard/tabs_business.py`: Cài đặt `render_business_storytelling_tabs()` tích hợp nhịp nhàng Tab 1 (`MarketExplorerComponent`), Tab 2 (`build_p4_figure_from_duckdb`), Tab 3 (`build_p5_dashboard_figures`), và Tab 4 (`ScenarioSimulatorComponent`). |
| **G4** | **Cài đặt Chế độ 2 — Quản trị Kỹ thuật & Kiểm định Thống kê 2 Tabs (Technical Governance Mode)**: Tách biệt các nội dung kỹ thuật chuyên sâu (Tab 5: Hồ Dữ liệu Lakehouse & Pandera Contracts; Tab 6: Chẩn đoán Tính dừng ADF/KPSS & Correlogram Bartlett) khỏi mạch kể chuyện kinh tế để phục vụ chuyên gia kiểm toán dữ liệu và hội đồng chấm thi. | Chưa có module gom cụm các công cụ chẩn đoán kỹ thuật của P02 và P03 thành giao diện Quản trị Hồ dữ liệu độc lập. | Xây dựng `src/08_web_dashboard/tabs_governance.py`: Cài đặt `render_technical_governance_tabs()` tích hợp Tab 5 (`visualize_data_health.py` + tổng hợp Star Schema) và Tab 6 (`StationarityDashboardComponent`). |
| **G5** | **Điểm vào Tập trung `app.py`, Cơ chế Lazy Loading & Xuất trọn bộ 5 Biểu đồ Minh chứng 300 DPI (`export_figures.py`)**: Đảm bảo thời gian khởi động ban đầu $< 1.5$s và thời gian chuyển tab tức thì dưới $0.5$s bằng cơ chế Tải trễ (Lazy Loading) và Pushdown Computation; đồng bộ theme Dark/Light in-memory cho PyVis; xuất 5 ảnh mẫu 300 DPI cho báo cáo. | Chưa có tệp chạy `app.py`; chưa có cơ chế Lazy Loading cho từng tab; chưa có thư mục `deliverables/figures/08_web_dashboard/`. | Xây dựng `src/08_web_dashboard/app.py` với layout wide Stephen Few; viết `export_figures.py` sinh trọn bộ 5 ảnh PNG độ nét cao (300 DPI) đại diện cho kiến trúc dashboard và các khung nhìn trực quan. |
| **G6** | **Bộ Slide Master 16:9, Bộ Kiểm thử Tự động `tests/test_dashboard.py`, Tài liệu Bàn giao README & Chương 6 (Mục 6.3) Báo cáo LaTeX**: Thiết kế cấu trúc slide thuyết trình chuẩn 16:9 đồng bộ cho 7 thành viên (3 phút/người); xây dựng $\ge 15$ bài kiểm thử tự động; cập nhật `README.md` và hoàn thiện Chương 6 Mục 6.3 trong `BaoCao.tex`. | `deliverables/chapters/08_web_dashboard.tex` mới chỉ là bản nháp ngắn (81 dòng); chưa có `tests/test_dashboard.py`; chưa có slide master template cho nhóm. | Viết `tests/test_dashboard.py` (bao phủ backend, caching, lazy loading, render 6 tabs); biên soạn `deliverables/presentation/Master_Presentation_Nhom7.md` (kịch bản slide 16:9 + câu hỏi vấn đáp cá nhân Dũng); cập nhật `deliverables/docs/08_p08/README.md` và hoàn thiện `08_web_dashboard.tex`. |

---

## 2. Lộ trình các Commit Nguyên tử (Atomic Commits Plan)

Toàn bộ công việc hoàn thiện Mảng chuyên môn 8 được chia thành **6 commits nguyên tử (atomic commits)** theo đúng quy ước **Conventional Commits (tiếng Việt không dấu)**:

```
Commit 1: feat(p08-config)     --> Khoi tao module 08_web_dashboard, Design Tokens va backend DuckDB caching da tang
   │
   ▼
Commit 2: feat(p08-shell)      --> Xay dung Sidebar dieu huong thong minh, Executive KPI Header va kien truc Dual-Mode UX
   │
   ▼
Commit 3: feat(p08-business)   --> Tich hop 4 Tabs Che do Nghiep vu theo luong Visual Storytelling 3 hoi (Thi truong, STL, VAR, What-if)
   │
   ▼
Commit 4: feat(p08-governance) --> Tich hop 2 Tabs Che do Quan tri Ky thuat (Data Health Lakehouse, Tinh dung ADF/KPSS)
   │
   ▼
Commit 5: feat(p08-app)        --> Hoan thien app.py tap trung, toi uu Lazy Loading va xuat 5 anh minh chung Dashboard 300 DPI
   │
   ▼
Commit 6: test-docs(p08)       --> Bo kiem thu test_dashboard.py, Master Slide 16:9, tai lieu README va chuong 8 bao cao LaTeX
```

---

## 3. Đặc tả Chi tiết Từng Commit

### Commit 1: Khởi tạo module `08_web_dashboard`, Design Tokens và Tầng Caching Đa tầng `data_backend.py`

- **Commit message**:
  ```text
  feat(p08-config): khoi tao module 08_web_dashboard, Design Tokens va backend DuckDB caching da tang
  ```
- **Các tệp thay đổi**:
  - `src/08_web_dashboard/__init__.py` *(tạo mới)*
  - `src/08_web_dashboard/constants.py` *(tạo mới)*
  - `src/08_web_dashboard/data_backend.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Khởi tạo `src/08_web_dashboard/constants.py`**:
     - Định nghĩa hệ thống Design Tokens màu sắc chuẩn Stephen Few & Edward Tufte:
       - Màu sắc thương hiệu chủ đạo: `COLOR_PRIMARY = "#102C57"` (Navy Blue), `COLOR_SECONDARY = "#0284C7"` (Sky Blue), `COLOR_ACCENT = "#D97706"` (Amber/Gold).
       - Màu sắc trạng thái kinh tế & tài chính: `COLOR_BULLISH = "#059669"` (Xanh ngọc lục bảo), `COLOR_BEARISH = "#DC2626"` (Đỏ thẫm Crimson), `COLOR_NEUTRAL = "#64748B"` (Xám Slate).
       - Bảng màu nền & lưới Tufte (Data-to-Ink ratio cao nhất): `COLOR_BG = "#FFFFFF"`, `COLOR_CARD_BG = "#F8FAFC"`, `COLOR_GRID = "rgba(0, 0, 0, 0.06)"`, `COLOR_TEXT = "#0F172A"`, `COLOR_SUBTEXT = "#64748B"`.
       - Dark mode tokens tương ứng: `COLOR_DARK_BG = "#0E1117"`, `COLOR_DARK_CARD = "#1E293B"`, `COLOR_DARK_TEXT = "#F8FAFC"`.
     - Cấu hình danh mục 6 Tabs và 2 Chế độ Khung nhìn (Dual-Mode UX):
       ```python
       MODES_CONFIG = {
           "business": {
               "label": "📊 Phân tích Nghiệp vụ (Storytelling)",
               "tabs": ["Tab 1: Thị Trường & 5 Ngành", "Tab 2: Phân Rã STL & Cú Sốc", "Tab 3: Mô Hình VAR & Fan Chart", "Tab 4: Giả Lập What-if & PyVis"],
           },
           "governance": {
               "label": "🛠️ Quản trị Kỹ thuật (Governance)",
               "tabs": ["Tab 5: Hồ Dữ Liệu & Data Health", "Tab 6: Chẩn Đoán Tính Dừng ADF/KPSS"],
           },
       }
       ```
     - Cấu hình các mốc thời gian nhanh (Quick Date Ranges): `1M` (30 ngày), `6M` (180 ngày), `1Y` (365 ngày), `5Y` (1825 ngày), `10Y / ALL` (Toàn mẫu 2015–2024).
  2. **Xây dựng `src/08_web_dashboard/data_backend.py`**:
     - Cài đặt class `DashboardBackend` tích hợp hạ tầng Caching đa tầng (Multi-tier Caching):
       - `@st.cache_resource`: Kết nối DuckDB an toàn `read_only=True` dùng chung giữa các phiên làm việc, loại bỏ hoàn toàn hiện tượng khóa tệp CSDL.
       - `@st.cache_data`: Lưu trữ kết quả truy vấn SQL nặng vào RAM với cơ chế băm tham số (Parameter hashing).
       - `get_executive_kpis()`: Đẩy tính toán (Pushdown Computation) trực tiếp xuống DuckDB SQL:
         - VN-Index: Giá trị phiên gần nhất và phần trăm thay đổi so với phiên trước ($\Delta\%$).
         - USD/VND: Tỷ giá mới nhất và tỷ lệ biến động từ đầu năm (YTD change).
         - Top Bluechip: Cổ phiếu dẫn dắt có tỷ suất sinh lời 30 phiên cao nhất trong 5 mã (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`).
         - Data Health: Tỷ lệ hợp đồng dữ liệu sạch kiểm định thành công từ `data_health_report.json` (100% Passed).
       - `get_dataset_date_bounds()`: Truy vấn `MIN(full_date)` và `MAX(full_date)` từ CSDL.
       - `get_gold_table_statistics()`: Thống kê số lượng dòng, cột của toàn bộ 10 bảng trong Star Schema DuckDB Gold.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `python -c "from src.08_web_dashboard.data_backend import DashboardBackend; b = DashboardBackend(); kpis = b.get_executive_kpis(); assert 'vnindex' in kpis and kpis['data_health_pass_pct'] == 100.0"` thực thi tức thì dưới $100$ms mà không gặp bất kỳ ngoại lệ nào.

---

### Commit 2: Xây dựng UI Shell: Sidebar điều hướng thông minh, Executive KPI Header và Kiến trúc Dual-Mode UX

- **Commit message**:
  ```text
  feat(p08-shell): xay dung Sidebar dieu huong thong minh, Executive KPI Header va kien truc Dual-Mode UX
  ```
- **Các tệp thay đổi**:
  - `src/08_web_dashboard/ui_components.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Khung nhìn Executive KPI Header (chuẩn Stephen Few)**:
     - Hàm `render_executive_kpi_header(kpi_data)`:
       - Hiển thị 4 thẻ KPI Metric Cards đồng nhất trên đỉnh trang (Top-level visual hierarchy):
         - **Thẻ 1 — Chỉ số VN-Index**: Điểm số hiện tại, mũi tên $\pm$ xanh/đỏ và chênh lệch phiên gần nhất (+bps/pts).
         - **Thẻ 2 — Tỷ giá USD/VND**: Mức tỷ giá hối đoái, chênh lệch YTD (%) phản ánh áp lực tỷ giá.
         - **Thẻ 3 — Cổ phiếu Trụ Dẫn dắt**: Mã cổ phiếu mạnh nhất rổ Bluechips (VD: `FPT` / `VCB`) kèm tỷ suất sinh lời tháng.
         - **Thẻ 4 — Trạng thái Hồ Dữ liệu (Lakehouse Status)**: Badge xanh `100% Pandera Passed` (11/11 chuỗi + 5 cổ phiếu sạch).
       - Thiết kế CSS tùy biến với bóng đổ mờ (soft shadow), bo tròn viền nhẹ (rounded 8px) và độ tương phản cao, tuân thủ nguyên lý Gestalt về gom nhóm thông tin.
  2. **Thanh Sidebar Điều hướng Thông minh (Smart Sidebar Navigation)**:
     - Hàm `render_sidebar_controls(date_bounds)`:
       - **Bộ chuyển đổi Chế độ Khung nhìn (Dual-Mode UX)**:
         - Sử dụng `st.sidebar.radio` với 2 tùy chọn rõ ràng:
           1. `📊 Phân tích Nghiệp vụ (Storytelling)` (Mặc định — dành cho nhà phân tích kinh tế, ban giám đốc).
           2. `🛠️ Quản trị Kỹ thuật (Governance)` (Dành cho kỹ sư dữ liệu, kiểm toán viên và hội đồng chấm thi).
       - **Bộ lọc Khoảng thời gian Nhanh (Quick Range Selector)**:
         - Các nút bấm tiện lợi: `1M`, `6M`, `1Y`, `5Y`, `Toàn mẫu (10Y)` tự động cập nhật ngày bắt đầu và ngày kết thúc trên thanh trượt `date_input`.
       - **Công tắc Giao diện Dark / Light Mode**:
         - Lưu trạng thái vào `st.session_state["theme_mode"]` (`light` hoặc `dark`), tự động áp dụng biến màu CSS toàn trang và truyền tham số theme sang component PyVis (Phần 7).
       - **Huy hiệu Sức khỏe Dữ liệu (Data Health Badge)**:
         - Khung thông tin thu nhỏ hiển thị số lượng bản ghi thô ($28.000+$ dòng), kích thước CSDL DuckDB Gold (~12 MB), và xác nhận kiểm định DAMA-DMBOK không lỗi.
       - **Thông tin Tác giả & Đồ án IT5425**:
         - Danh sách phân công 7 thành viên Nhóm 7 kèm liên kết tải nhanh Báo cáo PDF và Data Catalog.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Hàm `render_executive_kpi_header()` và `render_sidebar_controls()` chạy trơn tru trong ngữ cảnh Streamlit, cập nhật chính xác các biến trạng thái trong `st.session_state` mà không gây hiện tượng tải lại toàn trang lặp vô tận (infinite rerun).

---

### Commit 3: Cài đặt 4 Tabs Chế độ Nghiệp vụ theo luồng Visual Storytelling 3 hồi (Cole Knaflic)

- **Commit message**:
  ```text
  feat(p08-business): tich hop 4 Tabs Che do Nghiep vu theo luong Visual Storytelling 3 hoi (Thi truong, STL, VAR, What-if)
  ```
- **Các tệp thay đổi**:
  - `src/08_web_dashboard/tabs_business.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Cấu trúc Kể chuyện Dữ liệu 3 Hồi (Three-Act Storytelling Framework theo Cole Knaflic)**:
     - **Hồi 1 (Thiết lập bối cảnh bình thường mới & Phân hóa ngành):**
       - **Tab 1 — Giám sát Thị trường, Tỷ giá `USDVND` & Phân hóa 5 Ngành Bluechips**:
         - Nhúng component `market_explorer.py` từ Phần 6: Biểu đồ nến OHLCV tương tác đa khung thời gian (Hỗ trợ VN-Index, S&P 500, Giá dầu WTI, Tỷ giá USD/VND); ma trận tương quan lăn 6 tài sản (Rolling Correlation); biểu đồ sức mạnh tương đối (Relative Performance) và độ nhạy Beta của 5 ngành Bluechips (`v_sector_relative_strength`); phân phối lợi suất Violin/Ridgeline theo 4 chế độ kinh tế.
     - **Hồi 2 (Cú sốc đứt gãy cấu trúc lịch sử, biến động chu kỳ & mùa vụ):**
       - **Tab 2 — Phân rã Xu hướng, Mùa vụ Robust STL & Điểm gãy Lịch sử Chow Test**:
         - Nhúng trực tiếp đối tượng Plotly Figure từ Phần 4 (`src/04_decomposition/visualizations.py`):
           1. Biểu đồ 4 panels phân rã Robust STL ($Y_t = T_t + S_t + R_t$ hoặc log-additive) cho 11 chỉ số kinh tế.
           2. Biểu đồ mùa vụ từng tháng (Seasonal Subseries Plot) chỉ ra hiệu ứng tháng 1 (January Effect) và biến động CPI dịp Tết.
           3. Biểu đồ chu kỳ kinh doanh (Cycle Plot) đối chiếu với dải bóng suy thoái NBER.
           4. Bảng tổng hợp kiểm định điểm gãy cấu trúc Chow test (`fact_chow_test`) liên kết trực tiếp với 3 sự kiện lớn: Đại dịch COVID-19 (03/2020), Chu kỳ Fed tăng lãi suất (03/2022), và Biến cố SCB / Khủng hoảng Trái phiếu (10/2022).
     - **Hồi 3 (Mô hình hóa kinh tế lượng, dự báo tương lai & Quyết sách hành động):**
       - **Tab 3 — Mô hình VAR/VARX Đa biến, Dự báo Fan Chart & Phân rã Rủi ro FEVD**:
         - Nhúng các kết quả kinh tế lượng từ Phần 5 (`src/05_multidim_var/`):
           1. Dynamic Fan Chart dự báo 12 tháng với dải tin cậy $80\%$ và $95\%$ lồng nhau chuẩn xác.
           2. Ma trận $p$-value kiểm định nhân quả Granger đa biến (Heatmap đối xứng).
           3. Biểu đồ phân rã phương sai sai số dự báo FEVD (100% Stacked Area) xác định nguồn cơn rủi ro vĩ mô lan truyền sang thị trường tài chính.
           4. Đường phản ứng xung lực Cholesky IRF qua các bước trễ.
       - **Tab 4 — Giả lập Kịch bản Chính sách What-if & Mạng lưới Rủi ro PyVis**:
         - Nhúng component `scenario_simulator.py` từ Phần 7:
           1. 4 thẻ KPI tóm tắt tác động cực đại $\Delta_{\max}\%$ và thời điểm tạo đáy/đỉnh.
           2. Sidebar 5 thanh trượt can thiệp cú sốc vĩ mô (Lãi suất Fed, Lãi suất VN, Giá dầu thế giới, Tỷ giá USD/VND, Chỉ số DXY) tái tính toán trong RAM $< 50$ms.
           3. Dynamic Fan Chart kịch bản đối chiếu với đường cơ sở Baseline.
           4. Đồ thị mạng lưới rủi ro tương tác PyVis Force-Directed in-memory đồng bộ Dark/Light theme.
           5. Sơ đồ dòng chảy lan truyền rủi ro FEVD Sankey Diagram ở kỳ hạn $h=12$.
  2. **Cơ chế Lazy Rendering**:
     - Sử dụng cấu trúc rẽ nhánh điều kiện: Chỉ khởi tạo dữ liệu và render nội dung của Tab khi người dùng bấm chọn Tab đó trong giao diện Streamlit, tránh tình trạng tính toán trước các biểu đồ nặng ở các Tab ẩn.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Khi kích hoạt Chế độ Nghiệp vụ, 4 Tabs hiển thị tuần tự, trực quan và đúng mạch kể chuyện 3 hồi; không có lỗi xung đột thư viện giữa Plotly, Matplotlib và PyVis HTML.

---

### Commit 4: Cài đặt 2 Tabs Chế độ Quản trị Kỹ thuật & Kiểm định Thống kê (Technical Governance Mode)

- **Commit message**:
  ```text
  feat(p08-governance): tich hop 2 Tabs Che do Quan tri Ky thuat (Data Health Lakehouse, Tinh dung ADF/KPSS)
  ```
- **Các tệp thay đổi**:
  - `src/08_web_dashboard/tabs_governance.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Tab 5 — Quản trị Hồ Dữ liệu Lakehouse, Hợp đồng Pandera & Sức khỏe Dữ liệu (Phần 2)**:
     - Hiển thị bảng tổng hợp chứng nhận chất lượng dữ liệu sạch từ `data_health_report.json`:
       - Thống kê tỷ lệ khuyết thiếu (Missing values $= 0.0\%$ sau khi xử lý Forward-fill).
       - Ma trận khuyết thiếu trực quan (Missing Data Matrix) chứng minh tính toàn vẹn của chuỗi 10 năm.
       - Biểu đồ phân phối lợi suất hàng năm 2015–2024 chỉ ra hiện tượng đuôi dày (Fat tails) và biến động cực đoan năm 2020, 2022.
       - Biểu đồ kiểm định ngoại lai Hampel Filter 3-sigma chứng minh quy tắc quản trị giá dầu WTI âm ngày 20/04/2020 (cắt sàn $+0.01$ USD và gắn cờ cảnh báo `outlier_flag` theo đúng DAMA-DMBOK).
       - Bảng thống kê chi tiết các bảng trong Star Schema DuckDB Gold (Số lượng bản ghi, dung lượng lưu trữ Parquet/DuckDB, chiến lược phân vùng Hive).
  2. **Tab 6 — Chẩn đoán Tính dừng ADF/KPSS & Tự tương quan Bartlett (Phần 3)**:
     - Nhúng trực tiếp component từ `src/03_stationarity/stationarity_dashboard.py`:
       - Ma trận nhiệt Heatmap đối chiếu song song hai kiểm định ngược chiều: ADF (Bác bỏ nghiệm đơn vị $H_0$) vs KPSS (Không bác bỏ tính dừng $H_0$) cho 11 chỉ số kinh tế.
       - Biểu đồ so sánh trực quan Trước và Sau biến đổi (Before-After Comparison): Chuỗi giá gốc $I(1)$ với xu hướng trôi $\to$ Chuỗi sai phân / Lợi suất $I(0)$ có kỳ vọng cố định quanh 0.
       - Đồ thị hàm tự tương quan (ACF) và tự tương quan riêng phần (PACF) kèm dải băng tin cậy Bartlett $\pm 1.96/\sqrt{N}$, chứng minh chuỗi đã triệt tiêu hoàn toàn tương quan trễ bậc cao trước khi nạp vào mô hình VAR ở Phần 5.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Khi chuyển sang Chế độ Quản trị Kỹ thuật trên Sidebar, Dashboard hiển thị trọn vẹn Tab 5 và Tab 6; các số liệu kiểm định chất lượng dữ liệu và tính dừng khớp $100\%$ với các bảng thực tế trong DuckDB Gold.

---

### Commit 5: Hoàn thiện ứng dụng tập trung `app.py`, tối ưu Lazy Loading và xuất trọn bộ 5 biểu đồ mẫu 300 DPI

- **Commit message**:
  ```text
  feat(p08-app): hoan thien app.py tap trung, toi uu Lazy Loading va xuat 5 anh minh chung Dashboard 300 DPI
  ```
- **Các tệp thay đổi**:
  - `src/08_web_dashboard/app.py` *(tạo mới)*
  - `src/08_web_dashboard/export_figures.py` *(tạo mới)*
  - `src/08_web_dashboard/__init__.py` *(chỉnh sửa)*
- **Nội dung công việc chi tiết**:
  1. **Xây dựng điểm vào ứng dụng Streamlit tập trung `src/08_web_dashboard/app.py`**:
     - Thiết lập cấu hình trang chuẩn mực:
       ```python
       st.set_page_config(
           page_title="Hệ Thống Phân Tích & Dự Báo Vĩ Mô - Thị Trường Tài Chính | IT5425 - Nhóm 7",
           page_icon="📈",
           layout="wide",
           initial_sidebar_state="expanded",
       )
       ```
     - Tích hợp toàn diện luồng điều khiển:
       1. Khởi tạo `DashboardBackend` với kết nối DuckDB an toàn.
       2. Gọi `render_sidebar_controls()` nhận diện chế độ xem và khoảng thời gian.
       3. Gọi `render_executive_kpi_header()` hiển thị 4 KPI Cards ở vị trí cao nhất.
       4. Điều hướng hiển thị theo chế độ:
          - Nếu `mode == "business"`: Gọi `render_business_storytelling_tabs()`.
          - Nếu `mode == "governance"`: Gọi `render_technical_governance_tabs()`.
       5. Render Footer bản quyền: Nhóm 7 - IT5425, Viện CNTT&TT - Đại học Bách khoa Hà Nội.
  2. **Tối ưu hóa Hiệu năng (Performance Engineering)**:
     - Kỹ thuật Lazy Loading: Chỉ import và khởi chạy code của từng Tab khi người dùng kích hoạt Tab đó.
     - Triệt tiêu hoàn toàn I/O đĩa cứng trong quá trình nhúng đồ thị mạng lưới PyVis bằng cách truyền chuỗi HTML trực tiếp từ RAM vào `st.components.v1.html()`.
     - Đo lường và đảm bảo thời gian khởi động ban đầu $< 1.5$s và chuyển Tab tức thì $< 0.5$s.
  3. **Xây dựng script xuất ảnh chất lượng cao `export_figures.py`**:
     - Xuất 5 tệp hình ảnh tĩnh chuẩn 300 DPI vào `deliverables/figures/08_web_dashboard/`:
       1. `p08_dashboard_executive_overview.png`: Khung nhìn toàn cảnh Executive Dashboard với 4 thẻ KPI Stephen Few và giao diện Chế độ Nghiệp vụ.
       2. `p08_storytelling_flow_architecture.png`: Sơ đồ kiến trúc luồng kể chuyện dữ liệu 3 hồi (Cole Knaflic) và Dual-Mode UX.
       3. `p08_multi_tier_caching_latency.png`: Biểu đồ thực nghiệm chứng minh hiệu quả Caching đa tầng và Lazy Loading (giảm độ trễ chuyển tab từ 3.2s xuống $< 0.3$s).
       4. `p08_tab_market_and_macro_view.png`: Giao diện Tab 1 Giám sát Thị trường & Phân hóa 5 Ngành Bluechips.
       5. `p08_governance_and_diagnostics_view.png`: Giao diện Chế độ Quản trị Kỹ thuật (Tab 5 Lakehouse Health & Tab 6 Tính dừng).
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Khởi chạy `streamlit run src/08_web_dashboard/app.py` hoạt động mượt mà, không phát sinh cảnh báo lỗi; chạy `python src/08_web_dashboard/export_figures.py` sinh trọn vẹn 5 tệp PNG $> 50$ KB trong `deliverables/figures/08_web_dashboard/`.

---

### Commit 6: Bộ kiểm thử tự động `tests/test_dashboard.py`, Master Slide 16:9, tài liệu bàn giao README và Chương 6 (Mục 6.3) báo cáo LaTeX

- **Commit message**:
  ```text
  docs(p08-report): bo kiem thu test_dashboard.py, Master Slide 16:9, tai lieu README va chuong 8 bao cao LaTeX
  ```
- **Các tệp thay đổi**:
  - `tests/test_dashboard.py` *(tạo mới)*
  - `deliverables/presentation/Master_Presentation_Nhom7.md` *(tạo mới)*
  - `deliverables/docs/08_p08/README.md` *(cập nhật)*
  - `deliverables/chapters/08_web_dashboard.tex` *(cập nhật hoàn thiện)*
  - `BaoCao.tex` *(chỉnh sửa — tích hợp `\input{deliverables/chapters/08_web_dashboard.tex}`)*
- **Nội dung công việc chi tiết**:
  1. **Xây dựng bộ kiểm thử tự động `tests/test_dashboard.py`**:
     - Thiết kế $\ge 15$ bài kiểm thử bao phủ toàn diện hệ thống:
       - `test_constants_and_mode_configs`: Kiểm tra các Design Tokens màu sắc, danh mục 6 Tabs và 2 chế độ hiển thị.
       - `test_dashboard_backend_duckdb_connection`: Kiểm tra kết nối DuckDB an toàn và cơ chế caching `@st.cache_resource`.
       - `test_executive_kpis_computation`: Kiểm tra tính toán 4 chỉ số KPI không bị NaN/Null và khớp với số liệu CSDL.
       - `test_date_bounds_and_quick_ranges`: Kiểm tra truy vấn ngày biên và tính toán khoảng ngày 1M, 6M, 1Y, 5Y, 10Y.
       - `test_gold_table_statistics`: Kiểm tra thống kê 10 bảng Star Schema trong DuckDB Gold.
       - `test_ui_components_rendering_helpers`: Kiểm tra các hàm trợ giúp định dạng số liệu, tính chênh lệch phần trăm và màu sắc badge.
       - `test_business_tabs_data_integration`: Kiểm tra việc nạp dữ liệu và đối tượng biểu đồ cho Tab 1, 2, 3, 4.
       - `test_governance_tabs_data_integration`: Kiểm tra việc nạp dữ liệu cho Tab 5 (Data Health) và Tab 6 (Tính dừng).
       - `test_multi_tier_caching_latency`: Đo lường thời gian truy xuất lại từ bộ đệm RAM đảm bảo $< 50$ms.
       - `test_exported_figures_exist_and_valid`: Kiểm tra sự tồn tại và kích thước hợp lệ ($> 50$ KB) của 5 hình ảnh xuất bản.
  2. **Biên soạn Master Slide Template 16:9 & Kịch bản Visual Storytelling (`deliverables/presentation/Master_Presentation_Nhom7.md`)**:
     - Thiết kế cấu trúc slide thuyết trình chuẩn tỉ lệ 16:9 đồng bộ nhận diện cho 7 thành viên:
       - Hệ thống font chữ: Tiêu đề dùng Inter/Segoe UI Semibold, nội dung dùng Regular, công thức LaTeX đồng bộ.
       - Phân bổ khung thời gian 21 phút: Mỗi thành viên đúng 3 phút theo cấu trúc: 1 phút nói về Quản trị Dữ liệu Lakehouse và 2 phút nói về Quyết định Thiết kế Thị giác & Phát hiện Nghiệp vụ.
       - Kịch bản kể chuyện 3 hồi kịch tính (Cole Knaflic): Bối cảnh $\to$ Cú sốc $\to$ Quyết sách.
       - Bộ câu hỏi vấn đáp giả lập (Mock Defense) chuyên sâu cho từng thành viên.
  3. **Cập nhật tài liệu bàn giao `deliverables/docs/08_p08/README.md`**:
     - Hướng dẫn vận hành ứng dụng Streamlit, cấu trúc thư mục, quy cách lược đồ, hướng dẫn kiểm thử và các lưu ý tối ưu hiệu năng.
  4. **Hoàn thiện Chương 6 (Mục 6.3) Báo cáo LaTeX (`deliverables/chapters/08_web_dashboard.tex`)**:
     - Viết đầy đủ lý thuyết kiến trúc Dashboard (Stephen Few, Claus Wilke, Edward Tufte).
     - Mô tả chi tiết kỹ thuật Caching đa tầng, Lazy Loading, và Pushdown Computation xuống DuckDB.
     - Trình bày kiến trúc 2 chế độ hiển thị (Dual-Mode UX) và luồng Visual Storytelling 3 hồi (Cole Knaflic).
     - Nhúng 5 hình ảnh 300 DPI với chú thích khoa học rõ ràng.
     - Bổ sung bảng 5 câu hỏi vấn đáp cá nhân chuyên sâu của Nguyễn Hữu Dũng kèm câu trả lời chuẩn xác.
     - Kiểm tra biên dịch `pdflatex` báo cáo `BaoCao.tex` đảm bảo không có lỗi và không bị tràn lề (`Overfull \hbox`).
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `pytest tests/test_dashboard.py -v` đạt **100% PASSED**; biên dịch báo cáo LaTeX sinh tệp `BaoCao.pdf` hoàn chỉnh, sắc nét và đúng chuẩn học thuật.

---

## 4. Kế Hoạch Kiểm Thử Tự Động & Tiêu Chí Nghiệm Thu Phân Hệ (Acceptance Checklist)

### 4.1. Bảng Ma trận Kiểm thử `tests/test_dashboard.py`

| STT | Tên bài kiểm thử (`test case`) | Phân hệ kiểm tra | Kết quả kỳ vọng |
| :---: | :--- | :--- | :--- |
| 1 | `test_constants_and_mode_configs` | `constants.py` | 11 biến, 2 chế độ Dual-Mode và 6 tabs được định nghĩa chính xác. |
| 2 | `test_dashboard_backend_duckdb_connection` | `data_backend.py` | Kết nối DuckDB `read_only=True` thành công, không bị khóa tệp. |
| 3 | `test_executive_kpis_computation` | `data_backend.py` | 4 chỉ số KPI (VNINDEX, USDVND, Top Bluechip, Health Pass) không bị NaN. |
| 4 | `test_dataset_date_bounds_and_ranges` | `data_backend.py` | Ngày bắt đầu $\le 2015-01-01$ và ngày kết thúc $\ge 2024-12-31$. |
| 5 | `test_gold_table_statistics_integrity` | `data_backend.py` | Thống kê đủ 10 bảng Star Schema trong CSDL Gold. |
| 6 | `test_ui_formatting_helpers` | `ui_components.py` | Định dạng tiền tệ, tỷ lệ phần trăm và màu sắc mũi tên chính xác. |
| 7 | `test_tab1_market_explorer_integration` | `tabs_business.py` | `MarketExplorerComponent` nạp dữ liệu từ DuckDB không lỗi. |
| 8 | `test_tab2_decomposition_plotly_figures` | `tabs_business.py` | `build_p4_figure_from_duckdb()` trả về các đối tượng `go.Figure` hợp lệ. |
| 9 | `test_tab3_var_model_analytics_service` | `tabs_business.py` | `build_p5_dashboard_figures()` sinh đủ Fan Chart, FEVD, Granger heatmap. |
| 10 | `test_tab4_scenario_simulator_component` | `tabs_business.py` | `ScenarioSimulatorComponent` khởi tạo thành công và sẵn sàng render. |
| 11 | `test_tab5_data_governance_report_json` | `tabs_governance.py` | Đọc thành công `data_health_report.json` với 100% checks passed. |
| 12 | `test_tab6_stationarity_dashboard_data` | `tabs_governance.py` | Bảng `fact_stationarity_test` có đủ 11 chỉ số kinh tế. |
| 13 | `test_caching_latency_under_50ms` | `data_backend.py` | Truy vấn lại từ bộ đệm RAM đạt thời gian phản hồi $< 50$ms. |
| 14 | `test_exported_figures_exist_and_valid` | `export_figures.py` | Đủ 5 tệp PNG trong `deliverables/figures/08_web_dashboard/`, mỗi tệp $> 50$ KB. |
| 15 | `test_dual_mode_tab_routing_logic` | `app.py` | Chế độ Business ánh xạ đúng 4 tabs; Chế độ Governance ánh xạ đúng 2 tabs. |

---

### 4.2. Tiêu chí Nghiệm thu Kỹ thuật & Trải nghiệm Người dùng (UX/UI Metrics)
- **Hiệu năng Truy vấn & Bộ nhớ**:
  - Thời gian khởi động ứng dụng ban đầu (Cold Start): $< 1.5$ giây.
  - Thời gian chuyển đổi giữa các Tab (Tab Switching Latency): $< 0.5$ giây (nhờ Lazy Loading và DuckDB Pushdown).
  - Dung lượng chiếm dụng bộ nhớ RAM máy khách: $< 500$ MB.
- **Tính Chuẩn mực Trực quan (Data Visualization Standards)**:
  - Tối ưu tỷ lệ Data-to-Ink (Edward Tufte): Loại bỏ toàn bộ Chartjunk, đường viền và đường lưới phụ được làm mờ ($rgba(0, 0, 0, 0.06)$).
  - Bố cục phân cấp thị giác (Stephen Few): Hàng trên cùng là KPI Metric Cards, trung tâm là biểu đồ phân tích tương tác, đáy trang là bảng số liệu chi tiết.
  - Mạch kể chuyện dữ liệu (Cole Knaflic): Đi đúng cấu trúc 3 hồi (Bối cảnh $\to$ Cú sốc $\to$ Quyết sách) giúp hội đồng chấm thi nắm bắt toàn cảnh bức tranh kinh tế tài chính Việt Nam trong 10 năm chuyển động.
