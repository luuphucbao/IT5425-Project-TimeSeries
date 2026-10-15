# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P03

> **Chuyên đề:** Biến Đổi Dữ Liệu, Kiểm Định Tính Dừng Đối Ứng (ADF vs KPSS) & Ngưỡng Tiệm Cận Bartlett  
> **Phụ trách:** Vũ Hoàng Dương (MSSV: 202416175)  
> **Trạng thái:** ✅ Đã hoàn thành 100% (8/8 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Dữ liệu Chuỗi Dừng $I(0)$ Đã Kiểm Định Chéo:**
  * Bổ sung 2 cột `diff_value` và `stationary_value` vào bảng `fact_timeseries` trong DuckDB Gold.
  * Bảng `p3_stationarity_diagnostics` (23 dòng): Lưu kết quả kiểm định ADF, KPSS, p-value và trạng thái kết luận.
  * Bảng `p3_acf_pacf` (147 dòng): Lưu hệ số tự tương quan và dải tin cậy Bartlett theo từng độ trễ.
  * **7/8 chuỗi đạt chuẩn $I(0)$:** VNINDEX, SP500, OIL_WTI, US10Y, DXY, CPI, INDPRO.
- **Tài nguyên thị giác học thuật:**
  * `reports/figures/p03_stationarity/`: 7 biểu đồ Correlogram ACF/PACF độ phân giải cao có dải ngưỡng Bartlett $\pm 1.96/\sqrt{T}$.
- **Giao diện tương tác:**
  * Component Streamlit: `src/03_stationarity/stationarity_dashboard.py` (`render_stationarity_dashboard`).
- **Bộ kiểm thử tự động:** `tests/test_stationarity.py` & `tests/test_stationarity_visualization.py` (8 ca kiểm thử, 100% pass).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

### A. Dành cho Thành viên 5 (Mô hình VAR):
Lấy trực tiếp ma trận dừng đa biến sẵn sàng nạp vào statsmodels VAR:

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/01_data_engineering")

from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Truy vấn chuỗi dừng I(0) dài ngày đã kiểm định chéo
    df_stationary = loader.get_stationary_series(["VNINDEX", "SP500", "US10Y", "OIL_WTI", "DXY"])
    
    # 2. Xoay trục sang dạng ma trận đa biến (Wide format)
    var_matrix = df_stationary.pivot(index="date", columns="indicator_key", values="stationary_value").dropna()
    print("Ma trận sẵn sàng chạy VAR(p):", var_matrix.shape)
```

### B. Dành cho Thành viên 8 (Web Dashboard):
Nhúng trực tiếp Lab chẩn đoán tính dừng vào Tab của Streamlit:

```python
import streamlit as st
import sys
sys.path.insert(0, "src/03_stationarity")
from stationarity_dashboard import render_stationarity_dashboard

with st.tab("Chẩn đoán Tính Dừng"):
    render_stationarity_dashboard(in_tab=True)
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Cơ Sở Lý Thuyết & Quy Chuẩn Kiểm Định Chéo (ADF vs KPSS)
* **Nguy cơ của chuỗi không dừng:** Chuỗi có xu thế trôi dạt (Stochastic Drift / Unit Root) làm mất tính ổn định của kỳ vọng và hiệp phương sai theo thời gian, khiến hai chuỗi độc lập hoàn toàn vẫn có hệ số tương quan ảo rất cao ($R^2 \approx 1$).
* **Quy tắc biến đổi có kiểm soát:** Không áp dụng máy móc phép biến đổi cho mọi chuỗi. Phân hệ định nghĩa chính sách biến đổi phù hợp (`src/03_stationarity/transformation_policy.md`):
  - Chuỗi mức giá dương (`VNINDEX`, `SP500`, `OIL_WTI`, `DXY`): Áp dụng sai phân log (`log_diff_value` tương đương log return).
  - Chuỗi lãi suất, điểm phần trăm (`US10Y`, `FEDFUNDS`): Áp dụng sai phân thường theo đơn vị gốc (`diff_value = X_t - X_{t-1}`).
  - Chuỗi vĩ mô lạm phát (`CPI`): Áp dụng sai phân log bậc 2 (`log_diff2_value`).
* **Chiến lược kiểm định chéo đối ngẫu (Dual Hypothesis Testing):**
  - **ADF test:** $H_0$: Chuỗi có nghiệm đơn vị (không dừng) $\to$ Đạt tính dừng khi $p < \alpha$ ($\alpha = 0.05$).
  - **KPSS test:** $H_0$: Chuỗi dừng quanh một hằng số $\to$ Đạt tính dừng khi $p \ge \alpha$.
  - **Nguyên tắc phân loại:** Chỉ xác nhận `stationary` khi **cả hai kiểm định cùng đồng thuận**. Nếu kết quả mâu thuẫn hoặc không đủ độ tin cậy thống kê (như chuỗi `FEDFUNDS`), hệ thống ghi nhận trung thực là `inconclusive`, kiên quyết không ép chuỗi vào danh sách đầu vào $I(0)$ của Phần 5.

### 3.2. Ý Nghĩa Tiệm Cận Của Công Thức Bartlett ($\pm 1.96 / \sqrt{T}$)
* Với giả thiết chuỗi là nhiễu trắng thuần túy (White Noise), các hệ số tự tương quan mẫu $\hat{\rho}_k$ tuân theo phân phối chuẩn tiệm cận: $\hat{\rho}_k \sim \mathcal{N}(0, 1/T)$.
* Khoảng tin cậy 95% tiệm cận Bartlett đóng vai trò là **ngưỡng chẩn đoán trực quan (Diagnostic Threshold)**:
  $$\text{Bartlett Band} = \left[ -\frac{1.96}{\sqrt{T}}, +\frac{1.96}{\sqrt{T}} \right]$$
* Bất kỳ độ trễ nào ($k \ge 1$) có cột tự tương quan vượt ra ngoài dải này được highlight cảnh báo màu cam (Amber), chứng minh chuỗi vẫn còn phụ thuộc thời gian (Autocorrelation) cần tiếp tục xử lý.

### 3.3. Bộ Ba Trực Quan Hóa Chẩn Đoán Tính Dừng (Plotly Interactive)
1. **Biểu đồ Trước ↔ Sau Biến đổi (`build_before_after_chart`):** Hai đồ thị con liên kết đồng bộ trục thời gian (`shared_xaxes=True`), giữ nguyên trục tung riêng biệt. Đường nét đứt màu hổ phách biểu diễn mốc 0 (đối với chuỗi sai phân) hoặc trung bình mẫu (đối với chuỗi mức), làm nổi bật sự chuyển đổi từ chuỗi trôi dạt sang chuỗi dao động dừng quanh 0.
2. **Interactive Correlogram ACF/PACF (`build_correlogram_chart`):** Hiển thị song song hàm tự tương quan (ACF) và tự tương quan riêng phần (PACF). Tích hợp dải bóng mờ trong suốt và đường nét đứt biểu diễn ngưỡng Bartlett $\pm 1.96/\sqrt{T}$. Tự động ẩn độ trễ $k=0$ để tối đa hóa tỷ lệ Data-to-Ink (Edward Tufte).
3. **Ma trận nhiệt p-value ADF vs KPSS (`build_pvalue_heatmap`):** Trực quan hóa chẩn đoán chéo theo bảng màu phân kỳ 3 trạng thái: Xanh lá (Đạt tiêu chuẩn), Đỏ nhạt (Chưa đạt), Xám (Thiếu dữ liệu). Mỗi ô hiển thị giá trị p-value thực tế kèm ký hiệu $\bigstar$ tại hàng được chọn bàn giao cho Phần 5.

---

## 4. Hướng Dẫn Vận Hành & Tài Liệu Nghiên Cứu Chi Tiết (Runbook & References)

### 4.1. Lệnh Thực Thi Pipeline & Dashboard Độc Lập
```bash
# 1. Chạy pipeline biến đổi dữ liệu, kiểm định ADF/KPSS và lưu kết quả vào DuckDB
python src/03_stationarity/run_pipeline.py

# 2. Khởi chạy giao diện Stationarity Lab tương tác (Streamlit + Plotly)
streamlit run src/03_stationarity/stationarity_dashboard.py

# 3. Chạy toàn bộ 8 bài Unit Test của Phần 3
python -m pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v
```

### 4.2. Tham Khảo Tài Liệu Chi Tiết
- Chính sách biến đổi dữ liệu có kiểm soát: `src/03_stationarity/transformation_policy.md`.
- Pipeline thực thi tự động: `src/03_stationarity/run_pipeline.py`.
- Báo cáo học thuật chung: Chương 4 của `BaoCao.tex` (kèm Bộ 5 câu hỏi vấn đáp cá nhân chuyên sâu).
