# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P05

> **Chuyên đề:** Mô Hình VAR Đa Chiều, Kiểm Định Nhân Quả Granger, Dự Báo Fan Chart & Phân Rã Phương Sai FEVD  
> **Phụ trách:** Đỗ Hồng Đức (MSSV: 20235040)  
> **Trạng thái:** 🚀 Đang triển khai (Sprint 3)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Lược đồ CSDL DuckDB Gold (`financial_macro.duckdb`):**
  * `fact_var_forecast`: Bảng dự báo $h=1\dots 12$ bước cho các tài sản kèm các dải tin cậy $50\%$, $80\%$, $95\%$.
  * `fact_granger_causality`: Ma trận kiểm định quan hệ nhân quả Granger ($F\text{-stat}$, $p\text{-value}$, cờ ý nghĩa).
  * `fact_fevd`: Tỷ lệ phần trăm giải thích phương sai sai số dự báo giữa các biến số.
  * `fact_irf`: Hàm phản ứng xung lực mô phỏng mức độ và thời gian hấp thụ cú sốc.
- **Tài nguyên thị giác:**
  * Fan Chart dự báo đa tầng dải tin cậy theo chuẩn Bank of England.
  * Biểu đồ diện tích xếp chồng 100% Stacked Area FEVD.
  * Đồ thị đa khung nhìn hàm phản ứng đẩy IRF.
- **Module SDK Dịch vụ:** `src/05_multidim_var/var_service.py`.
- **Bộ kiểm thử tự động:** `tests/test_multidim_var.py`.

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/01_data_engineering")

from data_loader import DataLoader

# Nhận dữ liệu dừng chuẩn hóa I(0) từ Phần 3 để huấn luyện VAR:
with DataLoader() as loader:
    df_stationary = loader.get_stationary_series(["VNINDEX", "SP500", "US10Y", "OIL_WTI", "DXY"])
    var_matrix = df_stationary.pivot(index="date", columns="indicator_key", values="stationary_value").dropna()

# Sử dụng dịch vụ phân tích VAR cho Phần 7 (What-if) và Phần 8 (Dashboard):
# from src.05_multidim_var import VARAnalyticsService
# service = VARAnalyticsService()
# forecast_df = service.get_fan_forecast("VNINDEX", horizon=12)
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Ràng Buộc Dữ Liệu Đầu Vào & Chống Hồi Quy Giả Mạo
- **Tính dừng tuyệt đối:** BẮT BUỘC sử dụng chuỗi dừng $I(0)$ chuẩn hóa lấy qua `DataLoader.get_stationary_series(...)` từ Phần 3. Tuyệt đối không nạp chuỗi giá gốc $I(1)$ vào hệ phương trình VAR để ngăn chặn hiện tượng Hồi quy giả mạo (*Spurious Regression*).
- **Chuỗi đã khử mùa vụ:** Có thể kết hợp sử dụng cột `seasonally_adjusted` từ bảng `fact_decomposition` (Phần 4).

### 3.2. Tiêu Chí Lựa Chọn Bậc Trễ (Lag Order Selection) & Ổn Định Hệ Thống
- **Lựa chọn bậc trễ tối ưu $p^*$:** Dựa trên các tiêu chí thông tin thống kê: AIC (Akaike), BIC/SC (Schwarz-Bayesian), HQIC (Hannan-Quinn). Ưu tiên BIC để mô hình có cấu trúc gọn gàng, tránh quá khớp (Overfitting).
- **Kiểm định phần dư:** Phần dư của mô hình $\mathbf{u}_t$ phải vượt qua kiểm định tự tương quan Portmanteau ($Q$-test) hoặc Breusch-Godfrey Lagrange Multiplier.
- **Điều kiện ổn định hệ thống (Stability Condition):** Tất cả các nghiệm của đa thức định thức:
  $$\det\left( \mathbf{I}_K - \mathbf{A}_1 z - \mathbf{A}_2 z^2 - \dots - \mathbf{A}_p z^p \right) = 0$$
  phải nằm ngoài vòng tròn đơn vị $|z| > 1$ (tương đương toàn bộ trị riêng của ma trận đồng hành Companion Matrix có độ lớn tuyệt đối $< 1$).

### 3.3. Nhận Dạng Cú Sốc & Trực Quan Hóa (IRF, FEVD, Fan Chart)
- **Cholesky Orthogonalization:** Áp dụng phân rã Cholesky theo thứ tự biến từ ngoại sinh vĩ mô sang nội sinh tài chính (Vĩ mô toàn cầu $\to$ Lợi suất trái phiếu/tỷ giá $\to$ Thị trường chứng khoán).
- **Phân rã phương sai FEVD:** Thể hiện tỷ lệ phần trăm sai số dự báo được giải thích bởi cú sốc của từng biến theo các bước chân trời $h=1\dots 12$.
- **Fan Chart đa tầng:** Trực quan hóa dự báo kèm các khoảng tin cậy $50\%$, $80\%$, $95\%$ theo chuẩn Bank of England.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)
- Kế hoạch BTL IT5425: Mục 3.5 (Đặc tả chuyên môn Phần 5).
- Ma trận phụ thuộc: Tiếp nhận chuỗi $I(0)$ từ Phần 3, bàn giao ma trận Granger/FEVD cho Phần 7 và Phần 8.
- Báo cáo chương LaTeX: `reports/chapters/05_multidim_var.tex` (được `\input` vào `BaoCao.tex`).
