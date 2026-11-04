# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P07

> **Chuyên đề:** Mô Phỏng Kịch Bản Cú Sốc (What-if), Mạng Lưới Rủi Ro PyVis & Sơ Đồ Sankey FEVD  
> **Phụ trách:** Trần Quang Huy (MSSV: 20235112)  
> **Trạng thái:** ✅ Sẵn sàng bàn giao cho Phần 8 (50/50 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)

### 1.1. Component Tab 4 của Web Dashboard

`ScenarioSimulatorComponent` trong `src/07_scenario_sim_viz/scenario_simulator.py` vẽ toàn bộ Phần 7, gồm bảng điều khiển cú sốc đặt ngay trong tab, 4 thẻ KPI và 3 tab con:

| Tab con | Nội dung | Nguồn dữ liệu |
| :--- | :--- | :--- |
| What-if & Fan Chart | Fan Chart 80%/95% theo kịch bản, đối chiếu các kịch bản | `fact_irf`, `fact_var_forecast` |
| Mạng lưới rủi ro | Đồ thị PyVis có hướng, lọc theo p-value, bật/tắt vật lý, bảng xếp hạng nút | `fact_granger_causality`, `fact_irf` |
| Dòng rủi ro (Sankey) | Tỷ lệ % phương sai sai số dự báo theo nguồn cú sốc | `fact_fevd` |

### 1.2. Mã nguồn `src/07_scenario_sim_viz/`

| Tệp | Vai trò |
| :--- | :--- |
| `constants.py` | Thanh trượt, kịch bản mẫu, màu và bố cục biểu đồ |
| `data_access.py` | `ScenarioDataAccessor`: đọc 4 bảng Phần 5 từ Gold |
| `whatif_engine.py` | Quy đổi đơn vị, tính cú sốc, thời gian hấp thụ, cảnh báo cú sốc lớn, Fan Chart, đối chiếu kịch bản |
| `network_graph.py` | Đồ thị NetworkX, HTML PyVis chạy offline, ảnh tĩnh |
| `sankey_diagram.py` | Dữ liệu và biểu đồ Sankey từ FEVD |
| `scenario_simulator.py` | Component Streamlit cho Tab 4 |
| `export_figures.py` | Xuất 5 hình PNG cho báo cáo |

### 1.3. Hình đã xuất

`deliverables/figures/07_scenario_sim_viz/`: `p07_granger_risk_network.png`, `p07_fevd_impact_sankey.png`, `p07_whatif_fan_chart_hawkish.png`, `p07_whatif_fan_chart_oil_shock.png`, `p07_scenario_comparison_grid.png`.

### 1.4. Kết quả chính (mô hình tháng 11 biến, dữ liệu 2015–2024)

| Kịch bản | Cú sốc tại kỳ đầu | VN-Index sau 12 tháng | Hấp thụ |
| :--- | :--- | ---: | ---: |
| Fed diều hâu | FEDFUNDS +1 điểm %, VN_RATE +1 điểm %, DXY +5%, USD/VND +3% | −25,77% | Tháng 8 |
| Phong tỏa Covid-19 | FEDFUNDS −1,5 điểm %, VN_RATE −1 điểm %, dầu −30%, S&P 500 −20% | +15,99% | Tháng 9 |
| Trái phiếu & tỷ giá | VN_RATE +1 điểm %, USD/VND +4%, VN-Index −15% | −17,03% | Tháng 5 |
| Khủng hoảng năng lượng | Dầu +35%, FEDFUNDS +0,5 điểm %, CPI Mỹ +1% | −7,35% | Tháng 8 |

- **Đọc thận trọng:** FEDFUNDS +1 điểm % gấp khoảng 10,4 lần mức bất ngờ thường gặp trong một tháng (độ lệch chuẩn phần dư của mô hình). Mô hình tuyến tính không được thiết kế cho mức này, nên app cảnh báo khi cú sốc vượt 3 lần. Xem mục 3.3.
- **Mạng lưới:** 19/110 cặp đạt p ≤ 0,05, 8 cặp đạt p ≤ 0,01. Tới VN-Index ở mức 5% có FEDFUNDS (F = 4,62) và CPI Mỹ (F = 4,14), đều ngược chiều.
- **Sankey (12 tháng):** VN-Index 53,2% từ chính nó, S&P 500 20,0%, DXY 9,1%, dầu 8,2%.

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

### 2.1. Nhúng vào Web Dashboard (Phần 8 · Tab 4)

```python
from scenario_simulator import ScenarioSimulatorComponent

ScenarioSimulatorComponent(db_path=str(db_path), model_frequency="MONTHLY").render()
```

Bảng điều khiển nằm trong tab, không dùng thanh bên chung của Dashboard. Component không gọi `st.set_page_config`. Biểu đồ đối chiếu và HTML mạng lưới được cache vì không phụ thuộc thanh trượt. Component thiết kế cho `MONTHLY`; với mô hình khác, cú sốc ngoài mô hình được bỏ qua nhưng nhãn kỳ vẫn tính theo tháng.

### 2.2. Tính kịch bản không cần giao diện

```python
from data_access import ScenarioDataAccessor
from whatif_engine import run_whatif_simulation, absorption_horizon

service = ScenarioDataAccessor().get_var_service(frequency="MONTHLY")
sim = run_whatif_simulation(service, {"FEDFUNDS": 1.0, "OIL_WTI": 25.0}, target_var="VNINDEX", horizon=12)
print(sim["delta_level_pct"].iloc[-1], absorption_horizon(sim))
```

### 2.3. Xuất lại hình và chạy test

```bash
python src/07_scenario_sim_viz/export_figures.py
python -m pytest tests/test_simulation.py -q
```

Xuất PNG cần `kaleido` (đã có trong `requirements.txt`) và trình duyệt Chrome trên máy.

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Đầu vào

Đọc `fact_irf`, `fact_var_forecast`, `fact_granger_causality`, `fact_fevd` trong `data/03_gold/financial_macro.duckdb`, dùng bản dữ liệu 11 chỉ số từ Drive nhóm. Phần 7 không ghi vào Gold và không cào dữ liệu.

### 3.2. Đơn vị thanh trượt

| Nhóm biến | Nhập | Quy đổi |
| :--- | :--- | :--- |
| VNINDEX, SP500, OIL_WTI, DXY, USDVND, CPI, INDPRO, VN_CPI | % | `ln(1 + x/100)` |
| FEDFUNDS, VN_RATE, US10Y | điểm % | giữ nguyên |

### 3.3. Ràng buộc khi diễn giải

- Nhiều cú sốc được tính bằng cách giải hệ tam giác Cholesky để mỗi biến giữ đúng giá trị đã chọn, không cộng đơn thuần từng cú sốc.
- Kết quả phụ thuộc thứ tự Cholesky trong `MODEL_CONFIGS` của Phần 5.
- Kịch bản đặt toàn bộ cú sốc vào một tháng. Một số kết quả ngược trực giác (Covid cho VN-Index cao hơn đường cơ sở; FEDFUNDS +1 đi cùng USD/VND −1,31%) là quan hệ thống kê trong mẫu, không phải dự báo.
- Kỳ hạn mô phỏng tối đa 12 tháng, đúng với bảng IRF và dự báo.
- Màu cạnh mạng lưới lấy theo dấu tổng IRF các kỳ trễ (h ≥ 1).

### 3.4. Bộ kiểm thử

`tests/test_simulation.py`: 50 test. 6 test cần Gold bản 11 chỉ số, các test động cơ và Tab 4 dùng dữ liệu giả lập nên chạy được không cần Gold.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)
- Chương báo cáo: `deliverables/chapters/07_scenario_sim_viz.tex`.
- Kế hoạch BTL IT5425: Mục 3.7 (Đặc tả chuyên môn Phần 7) và `KeHoach_Commits_Phan7.md`.
- Kịch bản demo: `deliverables/docs/08_p08/Kich_Ban_Demo_Dashboard.md`.
