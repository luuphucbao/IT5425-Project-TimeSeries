# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P07

> **Chuyên đề:** Mô Phỏng Kịch Bản Cú Sốc (What-if Scenario Engine), Mạng Lưới Lan Truyền Rủi Ro PyVis & Sơ Đồ Sankey FEVD  
> **Phụ trách:** Trần Quang Huy (MSSV: 20235112)  
> **Trạng thái:** ✅ Sẵn sàng bàn giao cho Phần 8 (34/34 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)

### 1.1. Component nhúng Tab 6 của Web Dashboard

`render_scenario_simulator()` trong `src/07_scenario_sim_viz/scenario_simulator.py` vẽ toàn bộ Phần 7 trong một lần gọi, gồm 4 tab con:

| Tab con | Nội dung | Nguồn dữ liệu |
| :--- | :--- | :--- |
| Mô phỏng cú sốc | Thanh trượt cú sốc, 3 thẻ KPI (tác động lũy kế, phản ứng mạnh nhất, thời gian hấp thụ), biểu đồ tác động lũy kế, Fan Chart động 80/95%; kịch bản Fed ở khung tháng | `fact_irf`, `fact_var_forecast`; mô hình tháng của Phần 5 |
| So sánh kịch bản | 4 kịch bản: Đường cơ sở, Fed diều hâu, Khủng hoảng năng lượng, Suy thoái kép | `fact_irf` |
| Mạng lưới lan truyền | Đồ thị PyVis có hướng, lọc p < 0.05 / p < 0.01, nhấp nút để làm nổi lân cận, bật/tắt vật lý | `fact_granger_causality`, `fact_irf` |
| Dòng rủi ro (Sankey) | Tỷ lệ % biến động dự báo của VN-Index, S&P 500 theo nguồn cú sốc tại h = 12 | `fact_fevd` |

Có 2 khung thời gian: **Ngắn hạn** (mô hình `daily_market`, tính theo phiên) và **Trung hạn** (mô hình `monthly_macro`, tính theo tháng).

### 1.2. Mã nguồn `src/07_scenario_sim_viz/`

| Tệp | Vai trò |
| :--- | :--- |
| `config_p7.py` | Đường dẫn, biên độ thanh trượt và đơn vị, 4 kịch bản mẫu, bảng màu |
| `scenario_engine.py` | `ScenarioEngine` (mô phỏng cú sốc từ IRF), `FedPathSimulator` (kịch bản ΔFEDFUNDS), `absorption_horizon` |
| `risk_network.py` | Cạnh, chỉ số nút, HTML PyVis tự chứa, bản PNG |
| `risk_sankey.py` | Liên kết FEVD, Sankey Plotly, bản PNG |
| `scenario_charts.py` | Fan Chart động, tác động lũy kế, so sánh kịch bản (Plotly và PNG) |
| `scenario_simulator.py` | Component Streamlit `render_scenario_simulator()` |
| `run_scenario_pipeline.py` | CLI xuất toàn bộ hình và bảng tóm tắt |

Tên tệp không trùng với module của Phần 3, 4, 5 (`run_pipeline.py`, `visualizations.py`), nên có thể đưa nhiều thư mục `src/0X_*` vào `sys.path` cùng lúc.

### 1.3. Hình và dữ liệu đã xuất

`deliverables/figures/07_scenario_sim_viz/` (sinh bằng `run_scenario_pipeline.py`):

| Tệp | Nội dung |
| :--- | :--- |
| `granger_network_daily_market.html`, `granger_network_monthly_macro.html` | Mạng lưới PyVis tương tác, tự chứa (mở offline được, không gọi CDN) |
| `granger_network_{model}.png` | Bản tĩnh 300 DPI của mạng lưới |
| `fevd_sankey_{model}.png` | Sankey FEVD 300 DPI |
| `whatif_stress_test.png` | So sánh 4 kịch bản trên VN-Index |
| `whatif_fan_{hawkish_fed, energy_crisis, double_dip}.png` | Fan Chart động từng kịch bản |
| `whatif_fed_path.png` | Tác động lũy kế khi Fed tăng 1 điểm % trong 4 tháng |

`deliverables/docs/07_p07/scenario_summary.json`: các con số chính (cạnh Granger, kịch bản, Fed path, nguồn FEVD lớn nhất) để dẫn vào báo cáo.

### 1.4. Kết quả chính (dữ liệu 2015–2024)

| Kịch bản | Cú sốc tại kỳ đầu | VN-Index lũy kế | Hấp thụ sau |
| :--- | :--- | :---: | :---: |
| Fed diều hâu (ngày) | US10Y +0,25 điểm %, DXY +1,5% | +0,49% | 3 phiên |
| Khủng hoảng năng lượng (ngày) | Dầu WTI +35% | +2,10% | 3 phiên |
| Suy thoái kép (ngày) | US10Y −0,30 điểm %, dầu −25%, S&P 500 −10% | −4,82% | 3 phiên |
| Fed tăng lãi suất (tháng) | ΔFEDFUNDS tổng +1 điểm %, chia đều 4 tháng | −8,66% sau 12 tháng | chưa tắt trong 12 tháng |

- **Ngắn hạn:** VN-Index hấp thụ cú sốc quốc tế trong khoảng 3 phiên. Lợi suất Mỹ tăng trong ngày đi cùng VN-Index tăng nhẹ, vì trong dữ liệu ngày, lợi suất tăng thường trùng các phiên thị trường lạc quan. Đây là quan hệ thống kê ngắn hạn, không phải tác động của chính sách.
- **Trung hạn:** chu kỳ Fed tăng lãi suất kéo VN-Index giảm dần và chưa phục hồi sau 12 tháng.
- **Mạng lưới ngày:** S&P 500 là nút phát tán mạnh nhất (tới VN-Index, DXY, US10Y); SP500 → VNINDEX có F = 113,85.
- **Sankey:** sau 12 phiên, S&P 500 giải thích 6,2% biến động dự báo của VN-Index; sau 12 tháng con số này là 32,3% (cận trên, xem mục 3.4).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

### 2.1. Điều kiện trước khi chạy

CSDL Gold phải có 4 bảng của Phần 5. Bản `data.zip` ngày 15/10 chưa có, nên chạy một lần:

```bash
python src/05_multidim_var/run_pipeline.py --no-figures
```

### 2.2. Nhúng vào Web Dashboard (Phần 8 · Tab 6)

```python
import sys
sys.path.insert(0, "src/07_scenario_sim_viz")
from scenario_simulator import render_scenario_simulator

with tab6:
    render_scenario_simulator(in_tab=True)          # tùy chọn: db_path="data/03_gold/financial_macro.duckdb"
```

- Mọi widget có `key` bắt đầu bằng `p07_` và nằm trong vùng nội dung, không dùng `st.sidebar`.
- Mô hình được cache bằng `st.cache_resource`; kéo thanh trượt chỉ chạy lại phép tính mô phỏng. Đo trung vị trên máy kiểm thử: mô phỏng + Fan Chart mô hình ngày khoảng 3 ms, kịch bản Fed dưới 1 ms, cộng dựng 2 hình Plotly khoảng 15 ms; có test giới hạn 100 ms cho phần tính toán. Chưa đo thời gian trình duyệt vẽ hình.
- Không gọi `st.set_page_config` khi nhúng (chỉ gọi khi chạy độc lập).

Chạy độc lập để xem thử:

```bash
streamlit run src/07_scenario_sim_viz/scenario_simulator.py
```

### 2.3. Dùng động cơ mô phỏng trong code khác

```python
import sys
sys.path.insert(0, "src/07_scenario_sim_viz")
from scenario_engine import ScenarioEngine, FedPathSimulator

engine = ScenarioEngine("daily_market")
result = engine.simulate({"OIL_WTI": 35.0, "US10Y": 0.25})   # đơn vị thanh trượt: % giá, điểm % lợi suất
# -> DataFrame [horizon, indicator_key, response, cumulative, cumulative_pct]
fan = engine.scenario_forecast({"OIL_WTI": 35.0})             # Fan Chart động cho VNINDEX
engine.out_of_history({"OIL_WTI": 50.0})                      # ['OIL_WTI']: vượt mọi phiên từng quan sát

fed = FedPathSimulator().simulate(total_pp=1.0, months=4)     # kịch bản Fed trên mô hình tháng
```

### 2.4. Lấy riêng từng hình

```python
import risk_network, risk_sankey, scenario_charts
service = engine.service                                      # VARAnalyticsService của Phần 5
html = risk_network.render_network_html(engine.variables, service.granger, service.irf)
sankey = risk_sankey.build_sankey_figure(service.fevd, "daily_market", unit="phiên")   # plotly Figure
```

### 2.5. Xuất lại toàn bộ hình và chạy test

```bash
python src/07_scenario_sim_viz/run_scenario_pipeline.py            # ghi vào deliverables/
python src/07_scenario_sim_viz/run_scenario_pipeline.py --fed-total 0.5 --out-dir /tmp/p07
python -m pytest tests/test_scenario_sim_viz.py -v                 # test ghi ra thư mục tạm, không đụng deliverables/
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Đầu vào (chỉ đọc, Phần 7 không ghi gì vào CSDL)

| Nguồn | Cột dùng | Dùng để |
| :--- | :--- | :--- |
| `fact_irf` (Phần 5) | `model_key, impulse_key, response_key, horizon, irf_value` | Khối Θ_h cho mô phỏng; dấu cạnh mạng lưới |
| `fact_var_forecast` (Phần 5) | `point_forecast, lower_80, upper_80, lower_95, upper_95` | Fan Chart động |
| `fact_granger_causality` (Phần 5) | `cause_key, effect_key, f_stat, p_value` | Cạnh mạng lưới |
| `fact_fevd` (Phần 5) | `response_key, shock_key, horizon, variance_share` | Sankey |
| `data_prep.build_model_input("monthly_macro")` + `var_model.fit_best_var` (Phần 5) | ma trận nội sinh, ΔFEDFUNDS, biến giả sự kiện | Kịch bản Fed; vùng biến động lịch sử cho cảnh báo |
| `dim_events`, `fact_chow_test` (Phần 1, 4) | gián tiếp qua biến giả sự kiện của Phần 5 | Mô hình tháng đã khử 3 cú sốc lịch sử |

### 3.2. Đơn vị

| Thanh trượt | Người dùng nhập | Đổi sang đơn vị mô hình |
| :--- | :--- | :--- |
| VNINDEX, SP500, OIL_WTI, DXY | % thay đổi giá | log return `ln(1 + x/100)` |
| US10Y, FEDFUNDS | điểm % | sai phân bậc 1, giữ nguyên |
| CPI | điểm % gia tốc lạm phát tháng | `x / 100` (sai phân log bậc 2) |
| INDPRO | điểm chỉ số | giữ nguyên (Phần 3 giữ mức gốc) |

Kết quả `response` ở đơn vị chuỗi dừng của Phần 3. `cumulative_pct = (exp(Σ response) − 1) × 100` là tác động lũy kế lên mức giá, chỉ có nghĩa với chuỗi log return. `horizon` của mô hình ngày tính theo **phiên**, của mô hình tháng tính theo **tháng**, tối đa 12.

### 3.3. Cách tính

- **Cú sốc nhiều biến:** tìm véc-tơ cú sốc cấu trúc ε sao cho Θ_0[S, S] · ε_S = mục tiêu; mỗi biến được kéo thay đổi **đúng** bằng giá trị trên thanh trượt ở kỳ 0. Với một biến, công thức trùng `VARAnalyticsService.simulate_shock` (có test đối chiếu trên Gold).
- **Thứ tự Cholesky** (`US10Y → OIL_WTI → DXY → SP500 → VNINDEX`): biến đứng trước biến bị sốc không phản ứng ở kỳ 0. Ví dụ sốc SP500 thì US10Y, dầu, DXY đứng yên ở kỳ 0.
- **Fan Chart động:** cú sốc xảy ra ở kỳ dự báo đầu tiên; dự báo cơ sở và hai dải tin cậy cùng dịch đi phản ứng IRF (mô hình tuyến tính nên độ rộng dải không đổi).
- **Kịch bản Fed:** ước lượng lại đúng mô hình tháng của Phần 5 (cùng hàm, cùng quy tắc chọn bậc trễ, ra VAR(3)), tác động = dự báo với đường ΔFEDFUNDS − dự báo với ΔFEDFUNDS = 0. Biến giả sự kiện là dạng xung nên bằng 0 trong tương lai.
- **Dấu cạnh mạng lưới:** dấu của tổng IRF trực giao ở các kỳ trễ h = 1..12 (cùng tinh thần với Granger, bỏ kỳ đồng thời).
- **Kích thước nút:** Out-degree Centrality (số biến mà nút phát tán tới / (n − 1)).

### 3.4. Cảnh báo khi diễn giải

- **Không phải quan hệ nhân quả đã nhận dạng.** Granger chỉ là khả năng dự báo; hệ số ΔFEDFUNDS là quan hệ dạng rút gọn trong mẫu.
- **Ngoại suy:** cú sốc vượt mọi biến động một kỳ từng quan sát (ví dụ US10Y > 0,27 điểm %/phiên, dầu > +37%/phiên) được cảnh báo trên giao diện; 4 kịch bản mẫu đều nằm trong vùng lịch sử.
- **Sankey mô hình tháng nhạy thứ tự Cholesky:** tỷ trọng S&P 500 trong FEVD của VN-Index là 32,3% với thứ tự gốc nhưng 2,2% khi đảo thứ tự (Phần 5, mục 3.4). Hình ghi rõ đây là cận trên. Mô hình ngày vững với thứ tự.
- **Phần dư mô hình ngày** còn tự tương quan (Portmanteau p < 0,001, Phần 5) nên kết quả ngắn hạn nên đọc như xu hướng.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)

- Chương báo cáo LaTeX: `deliverables/chapters/07_scenario_sim_viz.tex`.
- Đầu vào từ Phần 5: `deliverables/docs/05_p05/README.md` (lược đồ 4 bảng, thứ tự Cholesky, kiểm tra độ nhạy).
- Kế hoạch BTL IT5425: mục Phần 7 (What-if Engine, PyVis, Sankey).
- Bộ kiểm thử: `tests/test_scenario_sim_viz.py`.
