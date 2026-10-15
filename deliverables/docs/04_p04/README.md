# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P04

> **Chuyên đề:** Phân Rã Robust STL, Mô Hình Tham Số Đối Chứng, Kiểm Định Điểm Gãy Chow Test & Trực Quan Mùa Vụ Small Multiples  
> **Phụ trách:** Nguyễn Minh Tuấn (MSSV: 20232356)  
> **Trạng thái:** ✅ Đã hoàn thành Code & Data 100% (11/11 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Cơ sở dữ liệu DuckDB Gold (`financial_macro.duckdb`):**
  * Bảng `fact_decomposition` (12.914 dòng): Lưu trữ 3 thành phần phân rã `trend_component`, `seasonal_component`, `residual_component` và chuỗi đã hiệu chỉnh mùa vụ `seasonally_adjusted` trên toàn bộ 8 chỉ số.
  * Bảng `fact_chow_test` (21 bản ghi): Lưu thống kê kiểm định Chow test ($F$, $p\text{-value}$, bậc tự do, kết luận) tại 3 mốc sự kiện lớn (`EVT_COVID19_CRASH`, `EVT_FED_RATE_HIKE_2022`, `EVT_VN_BOND_CRUNCH_2022`).
- **Bộ 32 Biểu đồ Tương tác Plotly (Offline Runtime):**
  * Thư mục `deliverables/figures/04_decomposition/`: 8 thư mục con cho 8 chỉ số, mỗi chỉ số gồm 4 biểu đồ tương tác:
    1. `stl_4panel.html`: Phân rã 4 tầng liên kết chung trục thời gian.
    2. `seasonal_subseries.html`: Phân rã từng tháng/quý theo kỹ thuật Small Multiples (Claus Wilke).
    3. `cycle_plot.html`: Chu kỳ biến động mùa vụ trung bình kèm dải tin cậy.
    4. `trend_events.html`: Xu thế LOESS tích hợp nhãn chú thích sự kiện vĩ mô.
- **Mô hình đối chứng:** `src/04_decomposition/parametric.py` đo lường sai số RMSE/MAE đối chứng với mô hình tham số đa thức bậc 2.
- **Bộ kiểm thử tự động:** 11 ca kiểm thử trong `tests/test_chow_test.py`, `tests/test_decomposition.py`, `tests/test_decomposition_integration.py`, `tests/test_p4_idempotency_hash.py` (100% pass).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

### A. Dành cho Thành viên 5 (Mô hình VAR):
Lấy chuỗi đã khử mùa vụ (`seasonally_adjusted`) để mô hình hóa:

```python
from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Lấy chuỗi phân rã Robust STL và chuỗi đã khử mùa vụ
    df_decomp = loader.get_decomposition_series("VNINDEX", start="2020-01-01")
    series_sa = df_decomp[["date", "seasonally_adjusted"]].set_index("date")

    # 2. Lấy kết quả kiểm định Chow test
    df_chow = loader.get_chow_test_results("VNINDEX")
    print("Mốc sự kiện gây gãy cấu trúc có ý nghĩa thống kê:", df_chow[df_chow["significant_05"] == True])
```

### B. Dành cho Thành viên 8 (Web Dashboard):
Nhúng trực tiếp các file HTML Plotly offline vào Tab Phân rã của Streamlit:

```python
import streamlit as st
import streamlit.components.v1 as components

# Đọc file HTML Plotly offline cục bộ
with open("reports/figures/04_decomposition/VNINDEX/stl_4panel.html", "r", encoding="utf-8") as f:
    html_content = f.read()
components.html(html_content, height=650, scrolling=True)
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Thuật Toán Phân Rã Robust STL & Đối Chứng Mô Hình Tham Số
* **Robust STL (LOESS Smoothing):** Áp dụng thuật toán LOESS kháng ngoại lai từ `statsmodels.tsa.seasonal` để phân rã 8 chuỗi chỉ số thành 3 thành phần cộng tính:
  $$Y_t = T_t + S_t + R_t$$
  - Chu kỳ mùa vụ: $s = 252$ phiên cho dữ liệu ngày giao dịch, $s = 12$ tháng cho dữ liệu vĩ mô.
  - Chuỗi đã hiệu chỉnh mùa vụ: $\text{Seasonally Adjusted} = Y_t - S_t$.
  - Sai số tái dựng cực tiểu ($\max |Y_t - (T_t + S_t + R_t)| \le 9.09 \times 10^{-13}$), bảo toàn toàn vẹn $100\%$ dữ liệu gốc.
* **Đối chứng Mô hình Tham số (Parametric Baseline):** Xây dựng baseline kết hợp xu thế đa thức bậc hai ($t + t^2$) và biến giả mùa vụ (11 biến giả tháng cho chuỗi ngày). Sai số RMSE và MAE của STL vượt trội hoàn toàn mô hình tham số cứng.

### 3.2. Kiểm Định Điểm Gãy Cấu Trúc Chow Test Trên Mô Hình AR(1)
Thực hiện kiểm định Chow Test trên chuỗi tỷ suất sinh lời ($r_t$) nhằm phát hiện sự thay đổi cấu trúc mang tính thống kê tại 3 mốc sự kiện vĩ mô lớn:
1. `EVT_COVID19_CRASH` (11/03/2020)
2. `EVT_FED_RATE_HIKE_2022` (16/03/2022)
3. `EVT_VN_BOND_CRUNCH_2022` (06/10/2022)

Kết quả chỉ ra biến cố Covid-19 và chu kỳ tăng lãi suất Fed 2022 gây ra gãy cấu trúc có ý nghĩa thống kê cao ($p < 0.01$) trên các tài sản quốc tế (S&P 500, US10Y, CPI), trong khi VN-Index thể hiện tính trễ và biến động nội tại riêng biệt.

### 3.3. Cạm Bẫy Look-Ahead Bias Của Thuật Toán STL
* Thuật toán Robust STL phân rã chuỗi hai chiều (Two-sided smoothing) trên toàn bộ mẫu lịch sử. Vì vậy, thành phần xu thế $T_t$ của STL toàn mẫu chỉ có giá trị mô tả phân tích lịch sử, **TUYỆT ĐỐI KHÔNG dùng làm đặc trưng dự báo ngoài mẫu**.

---

## 4. Hướng Dẫn Vận Hành & Tài Liệu Nghiên Cứu Chi Tiết (Runbook & References)

### 4.1. Lệnh Thực Thi & Chạy Kiểm Thử Phần 4
```bash
# Thực thi pipeline phân rã, tính Chow test, cập nhật DuckDB và xuất biểu đồ
python src/04_decomposition/main.py

# Chạy toàn bộ 11 ca kiểm thử Phần 4
python -m pytest tests/test_chow_test.py tests/test_decomposition.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py -v
```

### 4.2. Tham Khảo Tài Liệu Chi Tiết
- Pipeline thực thi tự động: `src/04_decomposition/main.py`.
- Báo cáo chi tiết kỹ thuật: `deliverables/docs/04_p04/04_decomposition_implementation_report.md`.
- Chương báo cáo LaTeX: `deliverables/chapters/04_decomposition.tex` (được `\input` vào `BaoCao.tex`).
