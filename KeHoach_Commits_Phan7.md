# Kế Hoạch Chi Tiết Các Commit Hoàn Thiện Mảng Chuyên Môn 7 (Trực Quan Hóa Mô Phỏng Kịch Bản Chính Sách What-If & Mạng Lưới Rủi Ro Lan Truyền)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Mảng chuyên môn:** Phần 7 — Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền (*Interactive Policy What-if Simulation Engine, Prescriptive Visualization & Dynamic PyVis Risk Network*)  
> **Người phụ trách:** Trần Quang Huy (MSSV: 20235112 — Thành viên 6, Trọng số: 12%)  
> **Thư mục trọng tâm:** `src/07_scenario_sim_viz/`, `tests/test_simulation.py`, `deliverables/figures/07_scenario_sim_viz/`, `deliverables/docs/07_p07/`, `deliverables/chapters/07_scenario_sim_viz.tex`  
> **Cơ sở đối chiếu:** Bản đặc tả kỹ thuật tại `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 672–731, 866) so với hiện trạng repository `IT5425-Project-TimeSeries/`.

---

## 1. Đánh giá Hiện trạng & Khoảng trống Kỹ thuật (Gap Analysis)

### 1.1. Những gì đã có sẵn (Baseline hiện tại)
Qua rà soát hệ thống Lakehouse và các phân hệ đã hoàn tất từ Phần 1 đến Phần 6:
- **Hạ tầng Dữ liệu DuckDB Gold (`financial_macro.duckdb`)**:
  - Đã lưu trữ đầy đủ 4 bảng kết quả kinh tế lượng đa biến từ **Phần 5**: `fact_var_forecast` (300 dòng), `fact_granger_causality` (196 dòng cho 14 cặp quan hệ $\times$ độ trễ), `fact_fevd` (2.652 dòng), `fact_irf` (2.873 dòng) hỗ trợ cả tần suất Tháng (`MONTHLY` 11 biến) và tần suất Ngày (`DAILY` 6 biến).
  - Đã có bảng kiểm định điểm gãy cấu trúc `fact_chow_test` (33 dòng = 11 biến $\times$ 3 sự kiện lớn) và bảng danh mục sự kiện lịch sử `dim_historical_events` từ **Phần 4**.
  - Đã có bảng `fact_vn_bluechips` và `v_sector_relative_strength` từ **Phần 1 & Phần 6**.
- **SDK Dịch vụ Kinh tế lượng (`src/05_multidim_var/var_service.py`)**:
  - Class `VARAnalyticsService` đã cài đặt sẵn thuật toán nhân ma trận Cholesky trực giao và chuẩn hóa cú sốc $\Delta \boldsymbol{Y}_{t+h} = \boldsymbol{\Psi}_h \cdot \boldsymbol{e}_j \left(\frac{\delta_j}{P_{jj}}\right)$, kèm cơ chế chuyển đổi phi tuyến phần trăm sang log-return $\ln(1 + \delta)$ cho các biến lợi suất (`OIL_WTI`, `USDVND`, `VNINDEX`, `SP500`) và giữ nguyên sai phân trực tiếp cho lãi suất (`FEDFUNDS`, `VN_RATE`, `US10Y`).
- **Thư viện cài đặt sẵn**: Đã có `networkx` 3.5 và `pyvis` 0.3.2, `plotly` 6.x, `kaleido` 1.5.0 trong môi trường Python 3.12.

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)

| Mã Gap | Yêu cầu trong `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 672–731) | Hiện trạng trong Repository | Hành động cần thực hiện |
| :---: | :--- | :--- | :--- |
| **G1** | **Khởi tạo Phân hệ `src/07_scenario_sim_viz/` & Cấu hình Kịch bản Stress-Testing**: Định nghĩa các hằng số tham số cú sốc, ngưỡng lọc $p$-value, kịch bản lịch sử đối ứng điểm gãy Chow test và lớp truy xuất dữ liệu `data_access.py`. | Thư mục `src/07_scenario_sim_viz/` chưa tồn tại trong repo; chưa có hệ hằng số `constants.py` và lớp kết nối `data_access.py` để đọc 4 bảng Gold VAR và 33 kết quả Chow test. | Khởi tạo thư mục `src/07_scenario_sim_viz/`, tạo `constants.py` định nghĩa biên độ thanh trượt cú sốc ($\Delta \text{FEDFUNDS}, \Delta \text{VN\_RATE}, \Delta \text{OIL\_WTI}, \Delta \text{USDVND}, \Delta \text{DXY}$), 4 kịch bản Stress-testing chuẩn hóa (`Hawkish Fed`, `Covid Shock`, `Bond/Liquidity Shock`, `Baseline`), và `data_access.py` tích hợp `DataLoader` SDK. |
| **G2** | **Trực quan hóa Đồ thị Mạng lưới Tương tác PyVis & NetworkX (Chương 7 IT5425)**: Bố trí lực đàn hồi (Force-Directed), giải quyết triệt để vấn đề Hairball bằng thanh trượt lọc $p$-value ($p < 0.05, p < 0.01$), mã hóa kích thước nút theo Out-degree centrality (phát tán rủi ro), màu sắc nút phân cụm vĩ mô vs thị trường, màu cạnh phân kỳ theo chiều tác động. Sinh HTML trực tiếp trong RAM qua `net.generate_html()` không ghi đĩa, đồng bộ Dark/Light mode theme. | Chưa có module dựng đồ thị mạng lưới nhân quả Granger bằng PyVis và NetworkX; chưa có cơ chế sinh HTML trong bộ nhớ RAM cho Streamlit. | Xây dựng `src/07_scenario_sim_viz/network_graph.py`: Cài đặt hàm `build_granger_network()` chuyển đổi bảng `fact_granger_causality` thành đồ thị có hướng `networkx.DiGraph`, tính toán bậc phát tán (Out-degree) và Betweenness Centrality, cấu hình PyVis với bộ lọc tương tác $p$-value, sinh HTML trực tiếp trong RAM không ghi đĩa, nhận `bgcolor`/`font_color` từ theme, và hỗ trợ xuất ảnh tĩnh PNG 300 DPI. |
| **G3** | **Sơ đồ Dòng chảy Lan truyền Rủi ro FEVD Sankey Diagram**: Minh họa định lượng luồng phân bổ rủi ro từ nguồn cú sốc vĩ mô (Lãi suất, Giá dầu, DXY) vào các biến tài sản thị trường (VN-Index, S&P 500, USD/VND) dựa trên ma trận phân rã phương sai FEVD ở bước $h=12$. | Chưa có module/hàm trực quan hóa sơ đồ Sankey luồng lan truyền rủi ro từ bảng `fact_fevd`. | Xây dựng `src/07_scenario_sim_viz/sankey_diagram.py`: Cài đặt `build_fevd_sankey()` lọc tỷ lệ đóng góp phương sai $\ge 3\%$ tại kỳ hạn $h=12$ tháng, nhóm nguồn cú sốc bên trái $\to$ biến chịu tác động bên phải với bảng màu phân kỳ chuẩn mực. |
| **G4** | **Động cơ Tính toán lại Phản hồi Nhanh What-if Engine & Dynamic Fan Chart**: Tái tính toán quỹ đạo dự báo trong RAM đạt tốc độ $< 100$ms khi kéo thanh trượt nhiều cú sốc đồng thời (Superposition), tích hợp dải tin cậy $80\%$ và $95\%$, và Khung nhìn Đối chiếu Đa kịch bản (Scenario Comparator). | Chưa có module mô phỏng kịch bản What-if đa biến kết hợp từ `VARAnalyticsService`; chưa có hàm vẽ Fan Chart động khi kết hợp đồng thời nhiều cú sốc chính sách. | Xây dựng `src/07_scenario_sim_viz/whatif_engine.py`: Cài đặt `run_whatif_simulation()` tích chập ma trận phản ứng trực giao $\boldsymbol{\Psi}_h$ trong RAM ($< 50$ms), quy đổi phi tuyến $\ln(1 + \delta)$ cho biến tỷ suất sinh lời, hàm `build_scenario_fan_chart()` hiển thị đường cơ sở vs kịch bản cú sốc kèm dải tin cậy 80%/95%, và hàm `build_scenario_comparator()` so sánh 4 kịch bản cùng lúc. |
| **G5** | **Đóng gói Component Streamlit `scenario_simulator.py` Sẵn sàng Nhúng Tab 4 Dashboard (Phần 8)**: Giao diện chuẩn mực với 3 tab chuyên sâu (What-if Fan Chart, PyVis Network, FEVD Sankey) và Sidebar điều khiển thanh trượt mượt mà. | Chưa có component `scenario_simulator.py` để Phần 8 (`08_dashboard`) gọi trực tiếp qua `render_scenario_simulator()`. | Xây dựng `src/07_scenario_sim_viz/scenario_simulator.py` đóng gói class `ScenarioSimulatorComponent` và hàm `render_scenario_simulator()`, tích hợp bộ đệm `@st.cache_data` và kết nối liền mạch với session state. |
| **G6** | **Xuất trọn bộ 5 Biểu đồ Mẫu 300 DPI (`export_figures.py`) & Mở rộng Bộ Kiểm thử Tự động (`tests/test_simulation.py`)**: Đảm bảo hình ảnh sắc nét cho báo cáo LaTeX và kiểm thử tự động toàn diện $\ge 20$ unit & integration tests. | Chưa có thư mục `deliverables/figures/07_scenario_sim_viz/` và chưa có tệp kiểm thử `tests/test_simulation.py`. | Viết `src/07_scenario_sim_viz/export_figures.py` xuất 5 hình ảnh chất lượng cao vào `deliverables/figures/07_scenario_sim_viz/`. Viết `tests/test_simulation.py` bao phủ toàn diện 100% tính năng với thời gian chạy nhanh. |
| **G7** | **Tài liệu Bàn giao P07 (`deliverables/docs/07_p07/README.md`) & Chương 7 Báo cáo LaTeX (`deliverables/chapters/07_scenario_sim_viz.tex`)**: Hoàn thiện tài liệu tiêu thụ và chương báo cáo học thuật bằng tiếng Việt chuẩn mực kèm bộ 5 câu hỏi vấn đáp cá nhân chuyên sâu của Trần Quang Huy. | `deliverables/chapters/07_scenario_sim_viz.tex` mới chỉ là bản nháp ngắn (36 dòng); `deliverables/docs/07_p07/README.md` chưa cập nhật theo hệ 11 biến và DuckDB Gold Star Schema. | Cập nhật đầy đủ `deliverables/docs/07_p07/README.md` và viết hoàn chỉnh Chương 7 trong `deliverables/chapters/07_scenario_sim_viz.tex` nhúng 5 hình ảnh 300 DPI và bảng câu hỏi vấn đáp cá nhân, kiểm tra biên dịch `pdflatex`. |

---

## 2. Lộ trình các Commit Nguyên tử (Atomic Commits Plan)

Toàn bộ công việc hoàn thiện Mảng chuyên môn 7 được chia thành **6 commits nguyên tử (atomic commits)** theo đúng quy ước **Conventional Commits (tiếng Việt không dấu)**:

```
Commit 1: feat(p07-config)    --> Khoi tao module 07_scenario_sim_viz, he hang so constants va tang truy van data_access
   │
   ▼
Commit 2: feat(p07-network)   --> Xay dung do thi mang luoi tuong tac PyVis va NetworkX chong Hairball
   │
   ▼
Commit 3: feat(p07-sankey)    --> Xay dung so do dong chay lan truyen rui ro FEVD Sankey Diagram
   │
   ▼
Commit 4: feat(p07-whatif)    --> Cai dat dong co tinh toan lai What-if Engine, Dynamic Fan Chart va Scenario Comparator
   │
   ▼
Commit 5: feat(p07-simulator) --> Dong goi component Streamlit scenario_simulator va xuat 5 bieu do mau 300 DPI
   │
   ▼
Commit 6: test-docs(p07)      --> Bo kiem thu test_simulation.py, tai lieu ban giao README va chuong 7 bao cao LaTeX
```

---

## 3. Đặc tả Chi tiết Từng Commit

### Commit 1: Khởi tạo module `07_scenario_sim_viz`, hệ hằng số `constants.py` và tầng truy vấn `data_access.py`

- **Commit message**:
  ```text
  feat(p07-config): khoi tao module 07_scenario_sim_viz, he hang so constants va tang truy van data_access
  ```
- **Các tệp thay đổi**:
  - `src/07_scenario_sim_viz/__init__.py` *(tạo mới)*
  - `src/07_scenario_sim_viz/constants.py` *(tạo mới)*
  - `src/07_scenario_sim_viz/data_access.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Khởi tạo `src/07_scenario_sim_viz/constants.py`**:
     - Định nghĩa các hằng số tham số cú sốc vĩ mô chuẩn mực:
       - $\Delta \text{FEDFUNDS} \in [+0.25\%, +2.0\%]$ (bước nhảy $0.25\%$).
       - $\Delta \text{VN\_RATE} \in [+0.50\%, +2.0\%]$ (bước nhảy $0.25\%$).
       - $\Delta \text{OIL\_WTI} \in [-30\%, +50\%]$ (bước nhảy $5\%$).
       - $\Delta \text{USDVND} \in [-3\%, +5\%]$ (bước nhảy $0.5\%$).
       - $\Delta \text{DXY} \in [-10\%, +10\%]$ (bước nhảy $1\%$).
     - Định nghĩa từ điển 4 kịch bản Stress-Testing lịch sử (`HISTORICAL_SCENARIOS`):
       1. `Hawkish Fed (03/2022)`: $\Delta \text{FEDFUNDS} = +1.0\%$, $\Delta \text{DXY} = +5\%$, $\Delta \text{USDVND} = +3\%$, $\Delta \text{VN\_RATE} = +1.0\%$.
       2. `Covid-19 Lockdowns (03/2020)`: $\Delta \text{OIL\_WTI} = -30\%$, $\Delta \text{FEDFUNDS} = -1.5\%$, $\Delta \text{VN\_RATE} = -1.0\%$, $\Delta \text{SP500} = -20\%$.
       3. `Bond & Liquidity Shock (10/2022)`: $\Delta \text{VN\_RATE} = +1.0\%$, $\Delta \text{USDVND} = +4\%$, $\Delta \text{VNINDEX} = -15\%$.
       4. `Baseline (Policy Neutral)`: Toàn bộ cú sốc $= 0.0$.
     - Thiết lập bảng màu mạng lưới (Color tokens):
       - Nhóm Vĩ mô (`Macro Policy`): `#0284C7` (Sky Blue).
       - Nhóm Thị trường (`Financial Market`): `#102C57` (Navy Blue).
       - Cạnh tác động cùng chiều: `#059669` (Green), ngược chiều: `#DC2626` (Red).
     - Định nghĩa các ngưỡng lọc $p$-value (`0.01`, `0.05`, `0.10`).
  2. **Xây dựng `src/07_scenario_sim_viz/data_access.py`**:
     - Cài đặt class `ScenarioDataAccessor` kết nối trực tiếp `DataLoader` và CSDL DuckDB Gold:
       - `load_granger_causality(model_frequency='MONTHLY', max_p_value=0.05)`: Đọc bảng `fact_granger_causality`.
       - `load_fevd_matrix(model_frequency='MONTHLY', horizon=12)`: Đọc bảng `fact_fevd`.
       - `load_irf_curves(model_frequency='MONTHLY')`: Đọc bảng `fact_irf`.
       - `load_historical_breaks()`: Đọc bảng `fact_chow_test` và `dim_historical_events`.
       - `get_var_service(model_frequency='MONTHLY')`: Khởi tạo và nạp sẵn `VARAnalyticsService` từ `src/05_multidim_var/var_service.py`.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy script kiểm tra `data_access.py` nạp thành công 196 dòng Granger causality, 2.652 dòng FEVD và khởi tạo thành công `VARAnalyticsService` không phát sinh lỗi.

---

### Commit 2: Xây dựng đồ thị mạng lưới tương tác PyVis và NetworkX giải quyết triệt để vấn đề Hairball

- **Commit message**:
  ```text
  feat(p07-network): xay dung do thi mang luoi tuong tac PyVis va NetworkX chong Hairball
  ```
- **Các tệp thay đổi**:
  - `src/07_scenario_sim_viz/network_graph.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Mô hình hóa Đồ thị mạng lưới bằng NetworkX (`networkx.DiGraph`)**:
     - Đỉnh ($\mathcal{V}$): 11 biến vĩ mô & thị trường. Kích thước nút tỷ lệ thuận với bậc phát tán rủi ro (*Out-degree Centrality*) hoặc *Betweenness Centrality*.
     - Cạnh có hướng ($\mathcal{E}$): Hướng mũi tên chỉ chiều quan hệ nhân quả Granger ($X \to Y$). Độ dày nét cạnh tỷ lệ thuận với giá trị thống kê $F$ và tỷ lệ nghịch với $p$-value.
     - Màu sắc cạnh: Xanh lá/Dương cho tác động dương, Đỏ cho tác động âm (trích xuất từ dấu của hệ số IRF tại bước $h=1$).
  2. **Giải quyết triệt để hiện tượng mạng "Mớ bòng bong" (Hairball Problem)**:
     - Cơ chế 1: Bộ lọc động ngưỡng ý nghĩa thống kê $p$-value ($p < 0.05$ hoặc $p < 0.01$) loại bỏ các liên kết nhiễu mờ nhạt.
     - Cơ chế 2: Bật/Tắt mô phỏng vật lý (*Physics toggle: Barnes-Hut*) giúp ổn định cấu hình mạng sau khi đạt cân bằng năng lượng tối thiểu.
     - Cơ chế 3: Tích hợp tính năng *Ego Network Focus* (nhấp chọn nút làm nổi bật các cạnh nối trực tiếp và làm mờ các nút không liên quan).
  3. **Tối ưu hóa hiệu năng & Đồng bộ giao diện (Zero Disk I/O)**:
     - Tạo hàm `build_pyvis_network_html(df_granger, p_threshold=0.05, height="550px", bgcolor="#FFFFFF", font_color="#1E293B")`:
       - Sử dụng phương thức `net.generate_html()` sinh chuỗi HTML trực tiếp trong bộ nhớ RAM và truyền thẳng vào `st.components.v1.html()`, **tuyệt đối không ghi tệp tạm ra đĩa cứng**.
       - Nhận động tham số `bgcolor` và `font_color` từ theme Streamlit để tương thích hoàn hảo cả Light Mode và Dark Mode.
  4. **Hàm xuất ảnh mạng lưới tĩnh (`plot_static_network_graph`)**:
     - Sử dụng `matplotlib` và `networkx.draw_networkx` để xuất đồ thị tĩnh độ phân giải cao 300 DPI phục vụ chèn báo cáo LaTeX.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - `build_pyvis_network_html()` trả về chuỗi HTML hợp lệ trong thời gian $< 50$ms; đồ thị mạng lưới hiển thị rõ ràng 11 nút, các liên kết Granger quan trọng (ví dụ `FEDFUNDS -> US10Y`, `OIL_WTI -> CPI`, `USDVND -> VNINDEX`) và loại bỏ hoàn toàn các liên kết nhiễu khi lọc $p < 0.01$.

---

### Commit 3: Xây dựng sơ đồ dòng chảy lan truyền rủi ro FEVD Sankey Diagram

- **Commit message**:
  ```text
  feat(p07-sankey): xay dung so do dong chay lan truyen rui ro FEVD Sankey Diagram
  ```
- **Các tệp thay đổi**:
  - `src/07_scenario_sim_viz/sankey_diagram.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Xử lý dữ liệu luồng phân bổ rủi ro từ FEVD**:
     - Hàm `prepare_sankey_data(df_fevd, horizon=12, min_share=0.03, target_vars=None)`:
       - Trích xuất ma trận tỷ lệ phân rã phương sai tại kỳ hạn $h=12$ tháng từ bảng `fact_fevd`.
       - Lọc các nguồn cú sốc vĩ mô toàn cầu & trong nước: `FEDFUNDS`, `OIL_WTI`, `DXY`, `US10Y`, `VN_RATE`, `USDVND`.
       - Lọc các biến tài sản đích: `VNINDEX`, `SP500`, `USDVND`.
       - Triệt tiêu các luồng đóng góp nhỏ hơn ngưỡng `min_share` ($< 3\%$) để tối ưu tỷ lệ Data-to-Ink theo Edward Tufte.
  2. **Dựng biểu đồ Sankey tương tác (`build_fevd_sankey_chart`)**:
     - Sử dụng `go.Sankey` của Plotly với 2 tầng phân cấp:
       - Nút nguồn (Trái): Các nhân tố cú sốc vĩ mô được mã hóa màu sắc đồng bộ với `constants.py`.
       - Nút đích (Phải): Các tài sản thị trường chịu rủi ro lan truyền.
       - Dải băng kết nối (Links): Độ rộng tỷ lệ thuận với phần trăm đóng góp biến động sai số dự báo (`variance_share`), độ mờ bán trong suốt (`rgba`) tránh che khuất thông tin.
     - Hover template chi tiết: Hiển thị rõ nguồn, đích và tỷ lệ phần trăm đóng góp rủi ro (ví dụ: *"Cú sốc Lãi suất Fed đóng góp 18.4% phương sai sai số VN-Index ở kỳ hạn 12 tháng"*).
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - `build_fevd_sankey_chart()` tạo đối tượng `go.Figure` chuẩn mực, tổng tỷ lệ dòng chảy đến mỗi nút đích không vượt quá 100%, hiển thị sắc nét trên cả Web và xuất ảnh tĩnh PNG.

---

### Commit 4: Cài đặt động cơ What-if Engine phản hồi nhanh, Dynamic Fan Chart và Scenario Comparator

- **Commit message**:
  ```text
  feat(p07-whatif): cai dat dong co tinh toan lai What-if Engine, Dynamic Fan Chart va Scenario Comparator
  ```
- **Các tệp thay đổi**:
  - `src/07_scenario_sim_viz/whatif_engine.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Động cơ Tái tính toán tức thời What-if Engine (`run_whatif_simulation`)**:
     - Nhận đầu vào: Đối tượng `VARAnalyticsService`, từ điển cú sốc đồng thời `shock_dict` (ví dụ `{"FEDFUNDS": 1.0, "OIL_WTI": 20.0, "USDVND": 2.0}`), biến đích `target_var` (mặc định `VNINDEX`), kỳ hạn $h=12$.
     - Áp dụng nguyên lý xếp chồng tuyến tính (Superposition of Orthogonal Shocks):
       $$\Delta \boldsymbol{Y}_{t+h}^{\text{sim}} = \sum_j \boldsymbol{\Psi}_h \cdot \boldsymbol{e}_j \left(\frac{\delta_j}{P_{jj}}\right)$$
     - Áp dụng chuyển đổi phi tuyến cho các biến lợi suất: $\delta_{\text{model}} = \ln(1 + \delta_{\text{pct}} / 100)$, giữ nguyên sai phân trực tiếp cho lãi suất.
     - Thực hiện toàn bộ phép nhân ma trận trên mảng NumPy trong bộ nhớ RAM, đảm bảo thời gian chạy **dưới 50ms**.
     - Tái tạo chuỗi dự báo ở cả 2 không gian:
       - Không gian sai phân / lợi suất: $\Delta y_{t+h}$.
       - Không gian mức điểm chuẩn hóa: $\text{Level}_{t+h} = \text{Level}_t \times \exp(\sum_{\tau=1}^h \Delta y_{t+\tau})$.
  2. **Biểu đồ Dynamic Fan Chart (`build_scenario_fan_chart`)**:
     - Hiển thị song song: Đường dự báo cơ sở (Baseline Path — nét đứt xám) và Đường dự báo sau cú sốc chính sách (What-if Shocked Path — nét liền đậm màu đỏ/xanh tùy theo chiều tác động).
     - Dải bóng mờ tin cậy lồng nhau: $80\%$ và $95\%$ dựa trên ma trận phương sai sai số tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h)$.
     - Hộp chú thích động (Dynamic Delta Callout): Hiển thị phần trăm chênh lệch điểm số cực đại và thời điểm tạo đáy/đỉnh của thị trường sau cú sốc.
  3. **Khung nhìn Đối chiếu Đa kịch bản (`build_scenario_comparator`)**:
     - Biểu đồ Small Multiples hoặc đường chập so sánh đồng thời 4 kịch bản: `Baseline`, `Hawkish Fed`, `Covid Shock`, `Bond Shock` trên cùng một thang đo chuẩn hóa.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Thời gian thực thi `run_whatif_simulation()` đạt $< 50$ms trên máy cá nhân; quỹ đạo kịch bản `Hawkish Fed` làm VN-Index giảm điểm và phục hồi chậm theo đúng lý thuyết kinh tế và khớp $100\%$ với xung lực IRF của Phần 5.

---

### Commit 5: Đóng gói component Streamlit `scenario_simulator.py` và xuất trọn bộ 5 biểu đồ mẫu trong `export_figures.py`

- **Commit message**:
  ```text
  feat(p07-simulator): dong goi component Streamlit scenario_simulator va xuat 5 bieu do mau 300 DPI
  ```
- **Các tệp thay đổi**:
  - `src/07_scenario_sim_viz/__init__.py` *(chỉnh sửa)*
  - `src/07_scenario_sim_viz/scenario_simulator.py` *(tạo mới)*
  - `src/07_scenario_sim_viz/export_figures.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Đóng gói component `scenario_simulator.py`**:
     - Cài đặt class `ScenarioSimulatorComponent` và hàm giao diện chuẩn hóa:
       ```python
       def render_scenario_simulator(db_path=None, model_frequency="MONTHLY") -> None:
       ```
     - Bố cục giao diện theo nguyên lý Stephen Few:
       - **Sidebar Điều khiển Thông minh:**
         - Hộp chọn Kịch bản Mẫu có sẵn (Preset dropdown: Hawkish Fed, Covid Shock, Bond Shock, Baseline) giúp người dùng nạp nhanh tham số chỉ với 1 click.
         - 5 thanh trượt can thiệp cú sốc: Lãi suất Fed, Lãi suất Việt Nam, Giá dầu thế giới, Tỷ giá USD/VND, Chỉ số DXY.
         - Nút đặt lại (Reset về 0).
       - **Khu vực Nội dung Chính gồm 3 Subtabs Chuyên sâu:**
         1. `📈 Giả lập Cú sốc What-if & Fan Chart Dự báo`: Hiển thị 4 thẻ KPI tóm tắt tác động cực đại $\Delta_{\max}\%$, Fan Chart động 12 tháng và bảng đối chiếu 4 kịch bản.
         2. `🕸️ Mạng lưới Rủi ro Lan truyền PyVis (Force-Directed Graph)`: Nhúng chuỗi HTML PyVis trực tiếp qua `st.components.v1.html()`, có thanh trượt lọc $p$-value ($0.01 \div 0.05$) và công tắc bật/tắt vật lý đàn hồi.
         3. `🌊 Sơ đồ Dòng chảy Tác động FEVD (Sankey Diagram)`: Biểu đồ Sankey trực quan hóa nguồn cơn lan truyền rủi ro.
  2. **Cập nhật `src/07_scenario_sim_viz/__init__.py`**:
     - Export toàn bộ API công khai của phân hệ: `render_scenario_simulator`, `ScenarioSimulatorComponent`, `run_whatif_simulation`, `build_granger_network`, `build_fevd_sankey`, v.v.
  3. **Xây dựng script xuất ảnh chất lượng cao `export_figures.py`**:
     - Xuất 5 tệp hình ảnh tĩnh chuẩn 300 DPI vào `deliverables/figures/07_scenario_sim_viz/`:
       1. `p07_granger_risk_network.png`: Đồ thị mạng lưới lan truyền rủi ro Granger causality.
       2. `p07_fevd_impact_sankey.png`: Sơ đồ dòng chảy rủi ro FEVD Sankey Diagram.
       3. `p07_whatif_fan_chart_hawkish.png`: Fan Chart kịch bản Fed thắt chặt tiền tệ quyết liệt (+100 bps).
       4. `p07_whatif_fan_chart_oil_shock.png`: Fan Chart kịch bản cú sốc giá dầu tăng vọt (+30%).
       5. `p07_scenario_comparison_grid.png`: Khung nhìn so sánh 4 kịch bản chính sách đối chiếu trực diện.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `py -3.12 src/07_scenario_sim_viz/export_figures.py` sinh trọn vẹn 5 tệp PNG trong `deliverables/figures/07_scenario_sim_viz/`, mỗi tệp $> 50$ KB và sắc nét.

---

### Commit 6: Bộ kiểm thử tự động `tests/test_simulation.py`, tài liệu bàn giao README.md và chương 7 báo cáo LaTeX

- **Commit message**:
  ```text
  docs(p07-report): bo kiem thu test_simulation.py, tai lieu ban giao README va chuong 7 bao cao LaTeX
  ```
- **Các tệp thay đổi**:
  - `tests/test_simulation.py` *(tạo mới)*
  - `deliverables/docs/07_p07/README.md` *(cập nhật)*
  - `deliverables/chapters/07_scenario_sim_viz.tex` *(cập nhật)*
  - `deliverables/report/BaoCao.tex` *(chỉnh sửa — nhúng `\input{../chapters/07_scenario_sim_viz.tex}`)*
- **Nội dung công việc chi tiết**:
  1. **Xây dựng bộ kiểm thử tự động `tests/test_simulation.py`**:
     - Thiết kế $\ge 20$ bài kiểm thử bao phủ toàn bộ 5 phân hệ kỹ thuật:
       - `test_constants_and_preset_scenarios`: Kiểm tra các biên độ cú sốc và cấu hình kịch bản.
       - `test_data_accessor_gold_queries`: Kiểm tra nạp bảng `fact_granger_causality`, `fact_fevd`, `fact_chow_test` qua SDK.
       - `test_networkx_graph_construction_and_centrality`: Kiểm tra đồ thị có hướng, tính Out-degree và Betweenness centrality.
       - `test_pyvis_html_generation_in_ram`: Kiểm tra `build_pyvis_network_html()` tạo chuỗi HTML hợp lệ trong RAM mà không ghi file đĩa.
       - `test_hairball_filtering_p_value`: Kiểm tra lọc $p < 0.01$ loại bỏ các cạnh yếu, giữ vững các cạnh chủ chốt.
       - `test_sankey_data_preparation_and_figure`: Kiểm tra cấu trúc nodes/links Sankey và tổng tỷ lệ $\le 1.0$.
       - `test_whatif_engine_latency_under_100ms`: Đo lường thời gian thực thi `run_whatif_simulation()` đảm bảo $< 100$ms.
       - `test_whatif_nonlinear_log_conversion`: Kiểm tra chuyển đổi $\ln(1 + \delta)$ cho giá dầu/tỷ giá và sai phân cho lãi suất.
       - `test_scenario_fan_chart_nested_bands`: Kiểm tra dải tin cậy 80% nằm lọt trong 95% trên Fan Chart.
       - `test_scenario_comparator_multiples`: Kiểm tra đối chiếu 4 kịch bản.
       - `test_component_class_interface`: Kiểm tra class `ScenarioSimulatorComponent` có phương thức `render()`.
       - `test_export_all_five_figures_exist`: Kiểm tra sự tồn tại và dung lượng của 5 ảnh PNG xuất bản.
  2. **Cập nhật tài liệu bàn giao `deliverables/docs/07_p07/README.md`**:
     - Cập nhật tài liệu chi tiết: Kiến trúc phân hệ, hướng dẫn tích hợp cho Phần 8 Web Dashboard, cơ sở toán học chuyển đổi đơn vị cú sốc, nguyên lý giải quyết Hairball bằng PyVis.
  3. **Hoàn thiện Chương 7 Báo cáo LaTeX (`deliverables/chapters/07_scenario_sim_viz.tex`)**:
     - Viết chi tiết toàn bộ nội dung Chương 7 bằng tiếng Việt học thuật chuẩn mực: Bối cảnh, cơ sở lý thuyết đồ thị mạng lưới và phân tích kịch bản What-if, kiến trúc kỹ thuật tối ưu hóa trong RAM, kết quả thực nghiệm với 5 hình ảnh 300 DPI, và trọn bộ 5 câu hỏi vấn đáp cá nhân chuyên sâu của Trần Quang Huy.
     - Kiểm tra biên dịch `pdflatex` đảm bảo 0 lỗi LaTeX và 0 cảnh báo `Overfull \hbox`.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Toàn bộ bài kiểm thử `pytest tests/test_simulation.py` đạt **100% PASSED** (0 warning, 0 error).
  - Toàn bộ test suite dự án đạt $\ge 134$ tests PASSED.
  - Báo cáo PDF biên dịch hoàn hảo, đầy đủ hình ảnh và bảng biểu Chương 7.

---

## 4. Bảng Tổng Hợp Lộ Trình Thực Thi Nhanh

| STT | Commit Message | Tệp tác động chính | Lệnh kiểm tra nhanh |
| :-: | :--- | :--- | :--- |
| **1** | `feat(p07-config): khoi tao module 07_scenario_sim_viz, he hang so constants va tang truy van data_access` | `src/07_scenario_sim_viz/constants.py`, `src/07_scenario_sim_viz/data_access.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/07_scenario_sim_viz'); from data_access import ScenarioDataAccessor; da = ScenarioDataAccessor(); print(len(da.load_granger_causality()))"` |
| **2** | `feat(p07-network): xay dung do thi mang luoi tuong tac PyVis va NetworkX chong Hairball` | `src/07_scenario_sim_viz/network_graph.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/07_scenario_sim_viz'); import network_graph"` |
| **3** | `feat(p07-sankey): xay dung so do dong chay lan truyen rui ro FEVD Sankey Diagram` | `src/07_scenario_sim_viz/sankey_diagram.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/07_scenario_sim_viz'); import sankey_diagram"` |
| **4** | `feat(p07-whatif): cai dat dong co tinh toan lai What-if Engine, Dynamic Fan Chart va Scenario Comparator` | `src/07_scenario_sim_viz/whatif_engine.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/07_scenario_sim_viz'); import whatif_engine"` |
| **5** | `feat(p07-simulator): dong goi component Streamlit scenario_simulator va xuat 5 bieu do mau 300 DPI` | `src/07_scenario_sim_viz/scenario_simulator.py`, `src/07_scenario_sim_viz/export_figures.py` | `py -3.12 src/07_scenario_sim_viz/export_figures.py` |
| **6** | `docs(p07-report): bo kiem thu test_simulation.py, tai lieu ban giao README va chuong 7 bao cao LaTeX` | `tests/test_simulation.py`, `deliverables/docs/07_p07/README.md`, `deliverables/chapters/07_scenario_sim_viz.tex` | `py -3.12 -m pytest tests/test_simulation.py -v` |
