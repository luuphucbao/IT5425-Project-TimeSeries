# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P07

> **Chuyên đề:** Mô Phỏng Kịch Bản Cú Sốc Kinh Tế (What-if Scenario Engine) & Trực Quan Hóa Đồ Thị Mạng Lưới Rủi Ro PyVis  
> **Phụ trách:** Trần Quang Huy (MSSV: 20235112)  
> **Trạng thái:** 🚀 Đang triển khai (Sprint 3)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Engine Mô phỏng What-if (`src/07_scenario_sim_viz/`):**
  * Công cụ tính toán lan truyền cú sốc tức thời ($< 0.1$ giây) khi người dùng kéo thanh trượt (Sliders) can thiệp lãi suất hoặc giá dầu.
  * Tái tính toán động Fan Chart dự báo tương tác dựa trên hệ phương trình VAR từ Phần 5.
- **Đồ thị Mạng lưới Tương tác PyVis:**
  * File HTML tương tác mạng lưới quan hệ nhân quả Granger (Force-directed Graph).
  * Nút (Nodes): Đại diện cho 8 chỉ số kinh tế - tài chính, kích thước tỷ lệ thuận với mức độ ảnh hưởng trung tâm (Betweenness Centrality).
  * Cạnh (Edges): Hướng mũi tên chỉ chiều tác động nhân quả, độ dày tỷ lệ thuận với thống kê $F$, màu sắc biểu thị mức $p$-value.
- **Biểu đồ dòng chảy Sankey:** Minh họa tỷ lệ phân rã phương sai sai số dự báo (FEVD) lan truyền từ cú sốc nguồn đến các biến chịu ảnh hưởng.
- **Bộ kiểm thử tự động:** `tests/test_scenario_sim_viz.py`.

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

Thành viên phụ trách Web Dashboard (Phần 8) nhúng mô phỏng và đồ thị mạng lưới vào Tab 6:

```python
import streamlit as st
import streamlit.components.v1 as components

# 1. Nhúng module mô phỏng kịch bản What-if
# from src.07_scenario_sim_viz import render_scenario_simulator
# render_scenario_simulator()

# 2. Nhúng đồ thị mạng lưới PyVis tương tác
# with open("reports/figures/07_scenario_sim_viz/granger_network.html", "r", encoding="utf-8") as f:
#     network_html = f.read()
# components.html(network_html, height=600, scrolling=False)
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Tiêu Thụ Dữ Liệu Từ Các Phần Trước
* **Nhận ma trận nhân quả & FEVD (Phần 5):** Đọc các giá trị $F\text{-statistic}$, $p\text{-value}$ từ bảng `fact_granger_causality` và tỷ lệ đóng góp từ bảng `fact_fevd`.
* **Nhận mốc sự kiện & điểm gãy cấu trúc (Phần 1 & Phần 4):** Sử dụng các mốc chu kỳ kinh tế từ `dim_events` và kết quả kiểm định Chow test (`fact_chow_test`) để thiết lập biên độ kịch bản cú sốc.

### 3.2. Kiến Trúc Mạng Lưới Rủi Ro PyVis & Tối Ưu Tỷ Lệ Data-to-Ink
* **Đồ thị mạng lực (Force-directed Graph):** 
  - Nút (Nodes): 8 chỉ số kinh tế - tài chính, kích thước tỷ lệ thuận với mức độ ảnh hưởng trung tâm (*Betweenness Centrality*).
  - Cạnh (Edges): Hướng mũi tên chỉ chiều lan truyền tác động nhân quả, độ dày tỷ lệ thuận với độ lớn thống kê $F$, màu sắc biểu thị mức ý nghĩa $p$-value.
* **Bộ lọc tương tác động:** Cho phép người dùng tùy chỉnh ngưỡng lọc $p\text{-value} \le 0.05$ hoặc $\le 0.01$ để loại bỏ các cạnh tác động nhiễu không có ý nghĩa thống kê, đảm bảo triệt để nguyên lý Data-to-Ink của Edward Tufte.

### 3.3. Cơ Chế Tính Toán Lan Truyền Cú Sốc Tức Thời (What-if Engine)
* Phản hồi trễ $< 0.1$ giây khi người dùng can thiệp thanh trượt (Sliders) lãi suất hoặc giá dầu bằng cách tận dụng ma trận hệ số VAR đã ước lượng sẵn, tính toán trực tiếp bước lan truyền động qua các chu kỳ tiếp theo mà không cần huấn luyện lại mô hình.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)
- Kế hoạch BTL IT5425: Mục 3.7 (Đặc tả chuyên môn Phần 7).
- Báo cáo chương LaTeX: `reports/chapters/07_scenario_sim_viz.tex` (được `\input` vào `BaoCao.tex`).
