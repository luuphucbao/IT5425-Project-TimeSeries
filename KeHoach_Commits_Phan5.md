# KẾ HOẠCH CHI TIẾT CÁC COMMIT HOÀN THIỆN MẢNG CHUYÊN MÔN 5 (PHẦN 5 — MULTIVARIATE VAR/VARX MODELING SERVICE, FORECAST SCHEMA MANAGEMENT & UNCERTAINTY VISUALIZATION)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Phân hệ:** Phần 5 — Dịch vụ Mô hình hóa Đa biến VAR/VARX, Quản lý Lược đồ Dự báo & Trực quan hóa Sự Không Chắc Chắn  
> **Người phụ trách:** Đỗ Hồng Đức (MSSV: 20235040 — Thành viên 5)  
> **Nhánh phát triển đề xuất:** `feature/p05-multidim-var-v2` (hoặc commit trực tiếp theo yêu cầu)

---

## 1. ĐÁNH GIÁ HIỆN TRẠNG & KHOẢNG TRỐNG KỸ THUẬT (GAP ANALYSIS)

Đối chiếu giữa bản đặc tả trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) (Mục Phần 5, dòng 251–258, 552–631, cùng mối liên hệ với Phần 7 tại dòng 673–720) và hiện trạng mã nguồn tại [`src/05_multidim_var/`](src/05_multidim_var/) sau khi Phần 1, Phần 2, Phần 3 và Phần 4 đã nâng cấp kho dữ liệu DuckDB Gold lên **11 chỉ số vĩ mô – thị trường + 5 cổ phiếu Bluechips**, tình trạng của **Mảng chuyên môn 5** như sau:

### 1.1. Những hạng mục đã có sẵn (Baseline hiện tại)
1. **Khung pipeline mô hình VAR cơ bản (`config_p5.py`, `data_prep.py`, `var_model.py`, `analytics.py`):** Đã cài đặt quy trình nạp chuỗi dừng $I(0)$ từ Phần 3 qua `DataLoader`, tích hợp biến giả sự kiện (Dummy Impulse) từ kết quả kiểm định Chow của Phần 4, ước lượng $\text{VAR}(p)$ bằng `statsmodels`, kiểm tra tính ổn định nghiệm đơn vị (Unit Circle), kiểm định nhân quả Granger 2 chiều, tính hàm phản ứng xung lực trực giao Cholesky (OIRF), phân rã phương sai sai số dự báo (FEVD) và kiểm tra độ nhạy thứ tự biến (`ordering_sensitivity`).
2. **Tầng lưu trữ DuckDB Gold & SDK cơ bản (`gold_writer.py`, `var_service.py`, `visualizations.py`, `run_pipeline.py`):** Đã xây dựng cơ chế ghi idempotent trong giao dịch (Transaction) vào 4 bảng (`fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf`), lớp `VARAnalyticsService` hỗ trợ mô phỏng cú sốc tuyến tính trong RAM, và bộ hàm vẽ biểu đồ tĩnh 300 DPI bằng Matplotlib.
3. **Bộ kiểm thử tự động ban đầu (`tests/test_multidim_var.py`):** Đã có 22 ca kiểm thử kiểm tra logic nạp dữ liệu, khôi phục tham số $\text{VAR}(1)$ giả lập, kiểm định Granger, Cholesky IRF, FEVD và ghi CSDL idempotent.

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)
| Mã Gap | Hạng mục kỹ thuật trong `KeHoach_BTL_IT5425_Nhom7.tex` | Hiện trạng trong Codebase (`src/05_multidim_var/`) | Tác động nếu không xử lý |
|:---:|:---|:---|:---|
| **G1** | Mở rộng lên **11 chỉ số** (bổ sung `USDVND`, `VN_CPI`, `VN_RATE`) & Thiết kế chuẩn cấu hình **Hệ VAR Ngày 6 biến** và **Hệ VAR/VARX Tháng 11 biến** (xử lý bẫy *Curse of Dimensionality*) | `MODEL_CONFIGS` trong `config_p5.py` (dòng 17–35) mới chỉ cấu hình 5 biến ngày (`US10Y, OIL_WTI, DXY, SP500, VNINDEX` — thiếu `USDVND` và ngược vị trí `OIL_WTI`/`US10Y`) và 4 biến nội sinh tháng (`CPI, INDPRO, SP500, VNINDEX` + ngoại sinh `FEDFUNDS`), bỏ sót hoàn toàn kênh truyền dẫn nội địa Việt Nam (`USDVND`, `VN_CPI`, `VN_RATE`) và hàng hóa/tiền tệ quốc tế (`OIL_WTI`, `US10Y`, `DXY`) ở mô hình tháng. Đồng thời mô hình ngày chưa lọc nghiêm ngặt theo ngày giao dịch thực tế của HOSE (`is_trading_day_vn = True`). | Thiếu kênh truyền dẫn tỷ giá `USDVND`, lãi suất `VN_RATE` và lạm phát `VN_CPI`; Phần 7 không thể mô phỏng cú sốc từ `FEDFUNDS`, `OIL_WTI`, `DXY`, `USDVND`, `VN_RATE` trên hệ tháng. |
| **G2** | Giải quyết triệt để bài toán bậc tự do trên mẫu $T=120$ tháng: **Phương án A (VARX Block Exogeneity)** vs **Phương án B (Hệ 11 biến nội sinh khóa bậc trễ $p^* = 1$ theo BIC)** & Chính sách biến đổi $\Delta$ bậc 1 cho lãi suất | `var_model.py` (`fit_best_var`, dòng 59–76) đang tự động tăng bậc trễ $p$ vượt qua bậc BIC cho tới khi qua kiểm định Portmanteau (`monthly_macro` đang nhảy lên $p=3$). Nếu áp dụng cơ chế tăng $p$ này cho hệ 11 biến tháng sẽ gây bùng nổ tham số ($11 \times 3 + 1 = 34$ tham số/phương trình trên 117 tháng) và quá khớp nghiêm trọng. Ngoài ra, `CPI` đang dùng sai phân bậc 2 (`log_diff2_value`) làm mất tính trực quan khi mô phỏng cú sốc lạm phát tháng. | Hệ VAR 11 biến tháng bị suy biến bậc tự do; không thể xuất bản đồng thời mô hình VARX tinh gọn (Phương án A) và đồ thị mạng lưới Granger/IRF toàn diện 11 biến (Phương án B khóa $p^*=1$ BIC) như đề cương (dòng 578–586). |
| **G3** | Quy đổi ngược từ chuỗi lợi suất dừng về **Mức điểm chỉ số (`reconstruct_index_level`)** bằng **Ma trận Phương sai Sai số Tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h)$** | `analytics.py` và `var_service.py` mới chỉ dừng ở dự báo lợi suất dừng (`point_forecast`), **chưa cài đặt hàm `reconstruct_index_level(forecast_returns, baseline_level)`** và **chưa tính Ma trận Phương sai Sai số Tích lũy** $\boldsymbol{\Omega}_{\text{cum}}(h) = \sum_{k=0}^{h-1} \boldsymbol{\Xi}_k \boldsymbol{\Sigma}_u \boldsymbol{\Xi}_k'$ (với $\boldsymbol{\Xi}_k = \sum_{j=0}^k \boldsymbol{\Psi}_j$) theo yêu cầu tại dòng 567 & 605 `KeHoach_BTL_IT5425_Nhom7.tex`. | Không có dự báo mức điểm tuyệt đối của `VNINDEX` (ví dụ: 1.250 $\to$ 1.310 điểm kèm biên 95%) trên Fan Chart; thiếu câu trả lời cốt lõi cho Câu hỏi vấn đáp số 2 & 3 trước Giảng viên. |
| **G4** | Đồng bộ Lược đồ 4 bảng kết quả trong DuckDB Gold (`model_frequency`, cột mức giá `forecast_level`, `lower_level_95`, `upper_level_95`, `target_key`, `lag_p`) | `P5_DDL` trong `gold_writer.py` (dòng 17–62) hiện thiếu trường `model_frequency` (`'DAILY'` / `'MONTHLY'` / `'MONTHLY_VARX'`), bảng `fact_var_forecast` thiếu các cột `forecast_return`, `baseline_level`, `forecast_level`, `lower_level_50/80/95`, `upper_level_50/80/95`; bảng `fact_fevd` thiếu cột `target_key`; bảng `fact_granger_causality` thiếu cột `lag_p`. | Lược đồ DuckDB Gold chưa khớp với đặc tả kiến trúc tại dòng 251–258 và 591–598 của `KeHoach_BTL_IT5425_Nhom7.tex`. |
| **G5** | Nâng cấp SDK `VARAnalyticsService` (`var_service.py`) phục vụ trực tiếp Phần 7 (What-If Scenario Engine) & Shim tương thích SciPy 1.15+ | `VARAnalyticsService` hiện mặc định nạp `daily_market` (5 biến), chưa hỗ trợ định danh `'MONTHLY'` (11 biến) / `'DAILY'` (6 biến), chưa có phương thức `reconstruct_index_level()`, chưa hỗ trợ quy đổi cú sốc phần trăm sang log-return $\ln(1+\delta)$ và tính quỹ đạo phản ứng tích lũy (`cumulative_response`, `shocked_level`) cho Phần 7. Ngoài ra, `var_model.py` chưa có shim `scipy._lib._util._lazywhere` cho Python 3.12 + SciPy $\ge 1.15$. | Phần 7 không thể gọi `simulate_shock("FEDFUNDS", 0.50)` hay `simulate_shock("USDVND", 0.02)` trên hệ 11 biến tháng; lỗi `ImportError: _lazywhere` khi import độc lập `var_model.py`. |
| **G6** | Mở rộng Bảng màu 11 biến, Fan Chart 2 Chế độ (*Index Level* vs *Stationary Return %*) & API Đồ thị Tương tác Plotly cho Phần 8 | Trong `visualizations.py`, danh sách `QUALITATIVE` (dòng 16) chỉ có **5 màu**, gây thiếu màu khi vẽ `plot_fevd_stacked_area` cho hệ 6 biến ngày hoặc 8–11 biến tháng. Chưa có biểu đồ Fan Chart trên thang mức điểm chỉ số (`Index Level`) và chưa có API trả về đối tượng `plotly.graph_objects.Figure` kèm nút gạt chuyển đổi 2 chế độ (*Index Level* $\leftrightarrow$ *Stationary Return %*) cho Dashboard Phần 8 (dòng 610–611). | Biểu đồ FEVD bị cắt/lặp màu khi số biến $>5$; Dashboard Phần 8 thiếu nút gạt chuyển đổi chế độ xem trên Fan Chart. |
| **G7** | Cập nhật Bộ Kiểm thử (`test_multidim_var.py`, `test_data_governance.py`), Tài liệu bàn giao P05 (`README.md`) & Chương 5 LaTeX (`05_multidim_var.tex`, `BaoCao.tex`) | Tài liệu và báo cáo hiện tại vẫn ghi số liệu của 5 biến ngày & 4 biến tháng cũ (`108 dòng dự báo, 32 kiểm định Granger, 17 ảnh PNG`). | Số liệu báo cáo LaTeX và tài liệu bàn giao không khớp với CSDL DuckDB Gold 11 chỉ số mới. |

---

## 2. LỘ TRÌNH 6 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Mỗi commit dưới đây được thiết kế theo chuẩn **Conventional Commits** với **message tiếng Việt không dấu**, độc lập, rõ ràng và có bước kiểm thử xác nhận ngay sau khi thực hiện:

```
Commit 1: feat(p05): mo rong cau hinh 11 chi so voi 3 mo hinh daily, monthly var 11 bien va monthly varx
   │
   ▼
Commit 2: feat(p05): cai dat ma tran phuong sai tich luy omega_cum, quy doi muc diem chi so va nang cap schema gold
   │
   ▼
Commit 3: feat(p05): nang cap sdk var_service ho tro mo phong cu soc 11 bien va visualizations fan chart 2 che do
   │
   ▼
Commit 4: feat(p05): cap nhat va thuc thi run_pipeline ghi 4 bang gold moi va xuat bo bieu do 300 dpi + plotly
   │
   ▼
Commit 5: test(p05): mo rong unit test phan 5 cho he 11 bien, reconstruct_index_level, simulate_shock va plotly api
   │
   ▼
Commit 6: docs(p05): cap nhat tai lieu ban giao p05, chuong 5 bao cao latex va dong bo baocao.tex
```

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Mở rộng Cấu hình 11 Chỉ số (`config_p5.py`), Chuẩn hóa Ma trận Đầu vào (`data_prep.py`) & Cơ chế Khóa Bậc trễ BIC (`var_model.py`)
- **Commit Message:**
  ```text
  feat(p05): mo rong cau hinh 11 chi so voi 3 mo hinh daily, monthly var 11 bien va monthly varx
  ```
- **Các tệp thay đổi:**
  - [`src/05_multidim_var/config_p5.py`](src/05_multidim_var/config_p5.py)
  - [`src/05_multidim_var/data_prep.py`](src/05_multidim_var/data_prep.py)
  - [`src/05_multidim_var/var_model.py`](src/05_multidim_var/var_model.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `config_p5.py`**:
     - Thiết kế chuẩn mực 3 cấu hình mô hình trong `MODEL_CONFIGS` (kèm ánh xạ bí danh `MODEL_FREQUENCY_ALIASES = {"DAILY": "daily_market", "MONTHLY": "monthly_macro", "MONTHLY_VARX": "monthly_varx"}`):
       - **`"daily_market"` (`model_frequency = "DAILY"`) — Hệ VAR 6 biến tài sản thị trường & tỷ giá hàng ngày thuần túy $I(0)$**:
         - Thứ tự Cholesky chuẩn kinh tế vĩ mô quốc tế $\to$ tỷ giá $\to$ nội địa:
           `endog = ["OIL_WTI", "US10Y", "DXY", "SP500", "USDVND", "VNINDEX"]`
         - `only_vn_trading_days = True`, `event_dummies = True`, `maxlags = 10`, `horizon = 12`, `lock_bic_lag = False`.
       - **`"monthly_macro"` (`model_frequency = "MONTHLY"`) — Hệ VAR 11 biến nội sinh toàn phần (Phương án B trong đề cương, phục vụ mạng lưới Granger 2 chiều, Cholesky IRF & What-if 11 biến của Phần 7)**:
         - Thứ tự Cholesky từ khối vĩ mô Mỹ $\to$ tài sản quốc tế $\to$ kênh truyền dẫn tỷ giá & vĩ mô Việt Nam $\to$ `VNINDEX`:
           `endog = ["FEDFUNDS", "CPI", "INDPRO", "US10Y", "OIL_WTI", "DXY", "SP500", "USDVND", "VN_RATE", "VN_CPI", "VNINDEX"]`
         - `exog = []`, `event_dummies = True`, `maxlags = 3`, `horizon = 12`, **`lock_bic_lag = True` (khóa bậc trễ tối ưu ở $p^* = 1$ theo tiêu chuẩn BIC để bảo toàn bậc tự do trên mẫu $T \approx 118$ tháng)**.
       - **`"monthly_varx"` (`model_frequency = "MONTHLY_VARX"`) — Hệ VARX Khối Ngoại sinh Mở Nhỏ (Phương án A — Small Open Economy Block Exogeneity)**:
         - Khối biến nội sinh ($K = 8$): `endog = ["OIL_WTI", "US10Y", "DXY", "SP500", "USDVND", "VN_RATE", "VN_CPI", "VNINDEX"]`
         - Khối biến vĩ mô Mỹ ngoại sinh dẫn dắt: `exog = ["FEDFUNDS", "CPI", "INDPRO"]`, `exog_transform = "stationary"` (lấy $\Delta\text{FEDFUNDS}$, $\Delta\ln\text{CPI}$, $\Delta\ln\text{INDPRO}$), `event_dummies = True`, `maxlags = 4`, `horizon = 12`, `lock_bic_lag = True`.
     - Khai báo bảng ánh xạ phép biến đổi quy đổi ngược mức điểm chỉ số `LEVEL_RECONSTRUCTION_MODE`:
       - `"log_return"`: `("VNINDEX", "SP500", "OIL_WTI", "DXY", "USDVND", "CPI", "INDPRO", "VN_CPI")` — quy đổi qua hàm mũ $\text{Level}_T \cdot \exp(\sum \hat{r}_{T+i})$.
       - `"diff"`: `("US10Y", "FEDFUNDS", "VN_RATE")` — quy đổi qua tổng cộng dồn $\text{Level}_T + \sum \Delta \hat{y}_{T+i}$.
  2. **Trong `data_prep.py`**:
     - Nâng cấp `load_stationary_matrix(indicator_keys, frequency, loader, only_vn_trading_days=False, allow_first_diff_override=True)`:
       - Với mô hình `'Daily'`, hỗ trợ lọc theo ngày giao dịch thực tế của sàn HOSE (`only_vn_trading_days=True`: chỉ giữ các phiên `VNINDEX` thực sự khớp lệnh và giao với lịch quốc tế, loại bỏ hoàn toàn chuỗi lợi suất `0.0` giả tạo trong kỳ nghỉ Tết Nguyên Đán).
       - Với mô hình `'Monthly'`, cho phép nạp $\Delta\text{FEDFUNDS}$ (`diff_value`) và $\Delta\ln\text{CPI}$ (`log_diff_value` — tỷ lệ lạm phát theo tháng MoM có ý nghĩa kinh tế trực tiếp, bên cạnh `stationary_value` của Phần 3) kết hợp biến giả chế độ/sự kiện từ Phần 4 theo đúng quy tắc chống lấy sai phân bậc 2 cho lãi suất trong `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 585–586).
     - Bổ sung hàm `load_baseline_levels(indicator_keys, as_of_date=None, loader=None) -> dict[str, float]` để truy xuất giá trị gốc `raw_value` tại thời điểm cuối mẫu $T$ ($\text{Level}_T$) của từng chỉ số phục vụ quy đổi ngược mức điểm dự báo.
  3. **Trong `var_model.py`**:
     - Bổ sung shim tương thích `scipy._lib._util._lazywhere` ở đầu tệp để hoạt động ổn định trên Python 3.12 + SciPy $\ge 1.15$.
     - Cập nhật `fit_best_var(endog, maxlags, exog=None, lock_bic_lag=False)`:
       - Khi `lock_bic_lag=True` (như ở hệ 11 biến tháng), khóa ngay bậc trễ tối ưu theo tiêu chuẩn BIC ($p^* = \max(\text{BIC}, 1) = 1$) với `reason = "locked_bic_to_preserve_dof"` để ngăn chặn hiện tượng quá khớp (Overfitting).
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy kiểm tra `build_model_input` và `fit_best_var` cho cả 3 cấu hình (`daily_market`, `monthly_macro`, `monthly_varx`) trên DuckDB Gold thành công, mọi mô hình đều thỏa mãn điều kiện ổn định nghiệm đơn vị ($\max|\lambda| < 1$).

---

### 🔹 Commit 2: Cài đặt Ma trận Phương sai Tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h)$, Hàm `reconstruct_index_level` (`analytics.py`) & Nâng cấp Lược đồ Gold (`gold_writer.py`)
- **Commit Message:**
  ```text
  feat(p05): cai dat ma tran phuong sai tich luy omega_cum, quy doi muc diem chi so va nang cap schema gold
  ```
- **Các tệp thay đổi:**
  - [`src/05_multidim_var/analytics.py`](src/05_multidim_var/analytics.py)
  - [`src/05_multidim_var/gold_writer.py`](src/05_multidim_var/gold_writer.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `analytics.py`**:
     - Cài đặt hàm `cumulative_forecast_error_std(results: VARResults, horizon: int) -> np.ndarray`:
       - Tính chuỗi ma trận hệ số trung bình trượt $\boldsymbol{\Psi}_0, \boldsymbol{\Psi}_1, \dots, \boldsymbol{\Psi}_{h-1}$ từ `results.ma_rep(horizon)`.
       - Tính ma trận nhân tử tích lũy $\boldsymbol{\Xi}_k = \sum_{j=0}^k \boldsymbol{\Psi}_j$ cho từng bước $k = 0, \dots, h-1$.
       - Tính **Ma trận Phương sai Sai số Tích lũy**:
         $$\boldsymbol{\Omega}_{\text{cum}}(s) = \sum_{k=0}^{s-1} \boldsymbol{\Xi}_k \boldsymbol{\Sigma}_u \boldsymbol{\Xi}_k', \qquad s = 1, \dots, \text{horizon}$$
       - Trả về mảng độ lệch chuẩn sai số tích lũy $\sigma_{\text{cum}}[s, i] = \sqrt{[\boldsymbol{\Omega}_{\text{cum}}(s)]_{ii}}$ có kích thước `(horizon, K)`.
     - Cài đặt hàm `reconstruct_index_level(forecast_df: pd.DataFrame, baseline_levels: dict[str, float], cum_std_matrix: np.ndarray | None = None, ci_levels: tuple[float, ...] = (0.50, 0.80, 0.95), reconstruction_modes: dict[str, str] | None = None) -> pd.DataFrame`:
       - Với từng chỉ số `indicator_key`:
         - Nếu chế độ là `"log_return"` (ví dụ `VNINDEX`, `SP500`, `OIL_WTI`, `DXY`, `USDVND`):
           $$\widehat{\text{Level}}_{T+h} = \text{Level}_T \cdot \exp\left(\sum_{s=1}^h \hat{r}_{T+s}\right), \qquad \text{Level}_{T+h}^{(\text{upper/lower}, 1-\alpha)} = \text{Level}_T \cdot \exp\left(\sum_{s=1}^h \hat{r}_{T+s} \pm z_{1-\alpha/2} \cdot \sigma_{\text{cum}, i}(h)\right)$$
         - Nếu chế độ là `"diff"` (ví dụ `US10Y`, `FEDFUNDS`, `VN_RATE`):
           $$\widehat{\text{Level}}_{T+h} = \text{Level}_T + \sum_{s=1}^h \Delta \hat{y}_{T+s}, \qquad \text{Level}_{T+h}^{(\text{upper/lower}, 1-\alpha)} = \widehat{\text{Level}}_{T+h} \pm z_{1-\alpha/2} \cdot \sigma_{\text{cum}, i}(h)$$
       - Bổ sung đầy đủ các cột vào bảng dự báo: `model_frequency`, `forecast_return` (đồng bộ với `point_forecast`), `baseline_level`, `forecast_level`, `lower_level_50`, `upper_level_50`, `lower_level_80`, `upper_level_80`, `lower_level_95`, `upper_level_95`.
     - Cập nhật `granger_matrix`, `fevd_table`, `irf_table`:
       - Bổ sung cột `model_frequency` (`'DAILY'`, `'MONTHLY'`, `'MONTHLY_VARX'`) bên cạnh `model_key` ở cả 4 bảng.
       - Trong `granger_matrix`: thêm cột `lag_p` (đồng nghĩa với `lag_order`).
       - Trong `fevd_table`: thêm cột `target_key` (đồng nghĩa với `response_key`).
  2. **Trong `gold_writer.py`**:
     - Cập nhật `P5_DDL` và hàm `ensure_schema(connection)` hỗ trợ tự động nâng cấp lược đồ (`DROP TABLE IF EXISTS ...` khi thiếu cột mới hoặc `CREATE TABLE IF NOT EXISTS`) với đầy đủ các trường chuẩn của `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 254–258 & 594–598) đồng thời giữ nguyên tất cả tên cột cũ (`model_key`, `point_forecast`, `lag_order`, `response_key`) để đảm bảo **tương thích ngược 100%** với mọi truy vấn hiện có.
- **Tiêu chí nghiệm thu (Verification):**
  - Kiểm tra trên dữ liệu thực và dữ liệu giả lập: các dải tin cậy mức điểm chỉ số thỏa mãn bất đẳng thức lồng nhau nghiêm ngặt `lower_level_95 <= lower_level_80 <= lower_level_50 <= forecast_level <= upper_level_50 <= upper_level_80 <= upper_level_95`.

---

### 🔹 Commit 3: Nâng cấp SDK `VARAnalyticsService` (`var_service.py`) & Hệ thống Biểu đồ Fan Chart 2 Chế độ + Plotly API (`visualizations.py`)
- **Commit Message:**
  ```text
  feat(p05): nang cap sdk var_service ho tro mo phong cu soc 11 bien va visualizations fan chart 2 che do
  ```
- **Các tệp thay đổi:**
  - [`src/05_multidim_var/var_service.py`](src/05_multidim_var/var_service.py)
  - [`src/05_multidim_var/visualizations.py`](src/05_multidim_var/visualizations.py)
  - [`src/05_multidim_var/__init__.py`](src/05_multidim_var/__init__.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `var_service.py` (`class VARAnalyticsService`)**:
     - Hỗ trợ khởi tạo linh hoạt bằng cả `model_key` (`"daily_market"`, `"monthly_macro"`, `"monthly_varx"`) lẫn mã tần suất chuẩn trong báo cáo (`"DAILY"`, `"MONTHLY"`, `"MONTHLY_VARX"`).
     - Nâng cấp phương thức `simulate_shock(shock_variable: str, delta_shock: float, horizon: int = 12, input_unit: str = "stationary", baseline_levels: dict[str, float] | None = None) -> pd.DataFrame`:
       - Giữ nguyên hành vi mặc định `input_unit="stationary"` (cú sốc $\delta_j$ tác động trực tiếp lên biến thứ $j$ theo công thức chuẩn hóa đường chéo Cholesky $\Delta \boldsymbol{Y}_{t+h} = \boldsymbol{\Theta}_h \boldsymbol{e}_j \cdot (\delta_j / \Theta_{0, jj})$).
       - Khi `input_unit="percent"` (dành cho thanh trượt phần trăm của Phần 7 đối với các biến giá tài sản như `OIL_WTI`, `SP500`, `DXY`, `USDVND`, `VNINDEX`), tự động quy đổi chuẩn xác sang log-return $\delta_{\text{log}} = \ln(1 + \delta_{\text{pct}})$ theo đúng đặc tả tại dòng 604 `KeHoach_BTL_IT5425_Nhom7.tex`.
       - Trả về DataFrame chứa `horizon`, `indicator_key`, `response`, kèm thêm `cumulative_response` ($\sum_{s=0}^h \text{response}_s$) và `shocked_level` (nếu có `baseline_levels`) trong thời gian $< 15\text{ms}$.
     - Bổ sung phương thức `reconstruct_index_level(forecast_returns, baseline_level, indicator_key="VNINDEX", cum_std=None)` trực tiếp trên `VARAnalyticsService` (đúng giao diện hàm tại dòng 605 `KeHoach_BTL_IT5425_Nhom7.tex`).
  2. **Trong `visualizations.py`**:
     - Mở rộng bảng màu `QUALITATIVE` từ 5 lên **12 màu chuẩn học thuật (Okabe-Ito / Claus Wilke mở rộng)** để vẽ biểu đồ `plot_fevd_stacked_area` cho hệ 6 biến ngày, 8 biến VARX và 11 biến tháng không bị thiếu hay trùng màu.
     - Nâng cấp `plot_fan_chart(history, forecast, indicator_key, unit, mode="stationary")` và bổ sung `plot_fan_chart_dual_mode(history_return, history_level, forecast, indicator_key)`:
       - Hỗ trợ vẽ Fan Chart cả trên thang **Tỷ suất sinh lời dừng (`mode="stationary"`)** lẫn thang **Mức điểm chỉ số thực tế (`mode="level"`)** với 3 dải màu quạt $50\%, 80\%, 95\%$ đậm dần vào tâm theo chuẩn Bank of England.
     - Bổ sung bộ hàm **Plotly Interactive API cho Phần 8 (Dashboard)**:
       - `build_interactive_fan_chart_plotly(history_return, history_level, forecast_df, indicator_key="VNINDEX", dark_mode=False) -> go.Figure`: Tích hợp **nút gạt (`updatemenus`) chuyển đổi trực tiếp giữa 2 chế độ: *Xem theo Mức điểm chỉ số (Index Level)* và *Xem theo Tỷ suất sinh lời dừng (Stationary Return %)** ngay trên biểu đồ theo đúng yêu cầu tại dòng 610–611 `KeHoach_BTL_IT5425_Nhom7.tex`.
       - `build_p5_dashboard_figures(model_key="daily_market", target_key="VNINDEX", db_path=None, dark_mode=False) -> dict[str, go.Figure]`: Trả về trọn bộ 4 biểu đồ tương tác Plotly (`fan_chart`, `fevd_stacked_area`, `granger_heatmap`, `irf_grid`) cho Tab 3 của Phần 8.
  3. **Trong `src/05_multidim_var/__init__.py`**:
     - Export sạch `VARAnalyticsService`, `MODEL_CONFIGS`, `reconstruct_index_level`, `build_interactive_fan_chart_plotly`, `build_p5_dashboard_figures` để Phần 7 và Phần 8 import trực tiếp.
- **Tiêu chí nghiệm thu (Verification):**
  - Khởi tạo `VARAnalyticsService("MONTHLY")` và gọi `simulate_shock("FEDFUNDS", 0.25, horizon=12)`, `simulate_shock("OIL_WTI", 0.10, horizon=12, input_unit="percent")` chạy dưới $15\text{ms}$ và trả về kết quả chính xác.

---

### 🔹 Commit 4: Cập nhật & Thực thi `run_pipeline.py`, Ghi 4 Bảng Gold Mới & Xuất Bộ Biểu đồ 300 DPI
- **Commit Message:**
  ```text
  feat(p05): cap nhat va thuc thi run_pipeline ghi 4 bang gold moi va xuat bo bieu do 300 dpi + plotly
  ```
- **Các tệp thay đổi:**
  - [`src/05_multidim_var/run_pipeline.py`](src/05_multidim_var/run_pipeline.py)
  - [`data/03_gold/financial_macro.duckdb`](data/03_gold/financial_macro.duckdb) *(cập nhật 4 bảng `fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf`)*
  - [`deliverables/figures/05_multidim_var/`](deliverables/figures/05_multidim_var/) *(cập nhật bộ biểu đồ PNG 300 DPI + biểu đồ Fan Chart mức điểm chỉ số)*
- **Nội dung công việc chi tiết:**
  1. **Trong `run_pipeline.py`**:
     - Cập nhật `run_model()` để tự động nạp `baseline_levels` từ `data_prep.load_baseline_levels()`, truyền vào `forecast_table()` nhằm tính toán đầy đủ các cột mức điểm chỉ số quy đổi ngược (`forecast_level`, `lower_level_50/80/95`, `upper_level_50/80/95`) thông qua $\boldsymbol{\Omega}_{\text{cum}}(h)$.
     - Cập nhật `export_figures()` xuất đầy đủ bộ biểu đồ PNG 300 DPI cho các cấu hình mô hình, bao gồm thêm biểu đồ Fan Chart chế độ Mức điểm chỉ số (`var_fan_chart_level_VNINDEX_daily_market.png`, `var_fan_chart_level_VNINDEX_monthly_macro.png`) và biểu đồ so sánh 2 chế độ (Dual-Mode Fan Chart).
  2. **Thực thi `py -3.12 src/05_multidim_var/run_pipeline.py`**:
     - Chạy toàn bộ các cấu hình (`daily_market` 6 biến ngày, `monthly_macro` 11 biến tháng khóa $p^*=1$ BIC, và `monthly_varx` Phương án A), ghi kết quả idempotent vào 4 bảng trong `data/03_gold/financial_macro.duckdb`.
     - Xuất toàn bộ biểu đồ tĩnh chuẩn **300 DPI** vào `deliverables/figures/05_multidim_var/`.
- **Tiêu chí nghiệm thu (Verification):**
  - Kiểm tra 4 bảng trong `financial_macro.duckdb` có đầy đủ dữ liệu của cả mô hình ngày (6 biến) và mô hình tháng (11 biến & VARX), không có bất kỳ giá trị `NaN`/`NULL` nào ở các cột bắt buộc.

---

### 🔹 Commit 5: Mở rộng Bộ Kiểm thử Tự động Phần 5 (`tests/test_multidim_var.py`)
- **Commit Message:**
  ```text
  test(p05): mo rong unit test phan 5 cho he 11 bien, reconstruct_index_level, simulate_shock va plotly api
  ```
- **Các tệp thay đổi:**
  - [`tests/test_multidim_var.py`](tests/test_multidim_var.py)
- **Nội dung công việc chi tiết:**
  1. Giữ nguyên và đảm bảo toàn bộ 22 ca kiểm thử hiện có trong `tests/test_multidim_var.py` đều PASSED.
  2. Bổ sung **6 ca kiểm thử mới** (nâng tổng số từ 22 lên **28 unit tests** cho Phần 5):
     - `test_daily_6_vars_and_monthly_11_vars_configs`: Kiểm tra cấu hình `daily_market` có đúng 6 biến theo thứ tự Cholesky `["OIL_WTI", "US10Y", "DXY", "SP500", "USDVND", "VNINDEX"]`, `monthly_macro` có đủ 11 biến khóa $p^*=1$ theo BIC, và `monthly_varx` tách đúng khối ngoại sinh Mỹ (`FEDFUNDS, CPI, INDPRO`).
     - `test_cumulative_error_variance_and_reconstruct_index_level`: Kiểm chứng toán học của $\boldsymbol{\Omega}_{\text{cum}}(h) = \sum_{k=0}^{h-1} \boldsymbol{\Xi}_k \boldsymbol{\Sigma}_u \boldsymbol{\Xi}_k'$ và hàm `reconstruct_index_level()`, đảm bảo dải tin cậy mức điểm lồng nhau nghiêm ngặt và tại $h=1$ khớp với sai số 1 bước.
     - `test_service_supports_model_frequency_aliases_and_11_vars_shock`: Kiểm tra khởi tạo `VARAnalyticsService("MONTHLY")` và `VARAnalyticsService("DAILY")` trên Gold DB, mô phỏng cú sốc từ `FEDFUNDS`, `OIL_WTI`, `USDVND`, `VN_RATE`, `SP500` với thời gian thực thi $< 100\text{ms}$.
     - `test_simulate_shock_percent_unit_log_conversion`: Kiểm chứng `simulate_shock(..., input_unit="percent")` quy đổi chính xác $\delta_{\text{log}} = \ln(1 + \delta_{\text{pct}})$.
     - `test_fevd_plot_handles_11_variables_without_color_truncation`: Kiểm tra `plot_fevd_stacked_area` với hệ 11 biến hiển thị đầy đủ 11 lớp màu phân biệt.
     - `test_plotly_interactive_fan_chart_dual_mode_toggle`: Kiểm tra hàm `build_interactive_fan_chart_plotly` trả về đối tượng `plotly.graph_objects.Figure` có nút gạt `updatemenus` chuyển đổi giữa *Index Level* và *Stationary Return %*.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `py -3.12 -m pytest tests/test_multidim_var.py -v` đạt **28/28 PASSED (100%)**.
  - Chạy toàn bộ test suite từ Phần 1 đến Phần 5 đạt **100% PASSED**.

---

### 🔹 Commit 6: Cập nhật Tài liệu Bàn giao P05 (`README.md`), Chương 5 LaTeX (`05_multidim_var.tex`) & `BaoCao.tex`
- **Commit Message:**
  ```text
  docs(p05): cap nhat tai lieu ban giao p05, chuong 5 bao cao latex va dong bo baocao.tex
  ```
- **Các tệp thay đổi:**
  - [`deliverables/docs/05_p05/README.md`](deliverables/docs/05_p05/README.md)
  - [`deliverables/chapters/05_multidim_var.tex`](deliverables/chapters/05_multidim_var.tex)
  - [`BaoCao.tex`](BaoCao.tex)
- **Nội dung công việc chi tiết:**
  1. **Cập nhật [`deliverables/docs/05_p05/README.md`](deliverables/docs/05_p05/README.md)**:
     - Cập nhật quy mô 4 bảng DuckDB Gold theo bộ 11 chỉ số mới (`daily_market` 6 biến, `monthly_macro` 11 biến khóa $p^*=1$ BIC, `monthly_varx` Phương án A).
     - Hướng dẫn chi tiết cho **Thành viên 7 (What-If Scenario Engine)** cách gọi `VARAnalyticsService("MONTHLY").simulate_shock()` và `reconstruct_index_level()`.
     - Hướng dẫn cho **Thành viên 8 (Web Dashboard)** cách gọi `build_interactive_fan_chart_plotly()` (nút gạt *Index Level* $\leftrightarrow$ *Stationary Return %*) và `build_p5_dashboard_figures()`.
  2. **Cập nhật [`deliverables/chapters/05_multidim_var.tex`](deliverables/chapters/05_multidim_var.tex) và [`BaoCao.tex`](BaoCao.tex)**:
     - Bổ sung cơ sở lý thuyết và công thức tường minh của **Ma trận Phương sai Sai số Tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h)$** khi quy đổi từ lợi suất dừng sang mức điểm chỉ số.
     - Trình bày kết quả thực nghiệm mới với đủ 11 chỉ số (vai trò của kênh tỷ giá `USDVND` ở tần suất ngày và kênh lãi suất `VN_RATE` / lạm phát `VN_CPI` ở tần suất tháng; đối sánh Phương án A VARX và Phương án B khóa $p^*=1$ BIC).
     - Biên dịch `pdflatex BaoCao.tex` và kiểm tra không có lỗi LaTeX hay cảnh báo `Overfull \hbox`.
- **Tiêu chí nghiệm thu (Verification):**
  - Biên dịch `BaoCao.tex` thành công ra `BaoCao.pdf` và toàn bộ kiểm thử tự động đạt 100% pass.

---

## 4. BẢNG TỔNG HỢP LỘ TRÌNH THỰC THI NHANH

| Thứ tự | Mã Commit (Tiếng Việt Không Dấu) | Tệp tác động chính | Lệnh kiểm tra nhanh (Verification Command) |
|:---:|:---|:---|:---|
| **1** | `feat(p05): mo rong cau hinh 11 chi so voi 3 mo hinh daily, monthly var 11 bien va monthly varx` | `config_p5.py`, `data_prep.py`, `var_model.py` | `py -3.12 -m pytest tests/test_multidim_var.py -k "data_prep or var_model" -v` |
| **2** | `feat(p05): cai dat ma tran phuong sai tich luy omega_cum, quy doi muc diem chi so va nang cap schema gold` | `analytics.py`, `gold_writer.py` | `py -3.12 -m pytest tests/test_multidim_var.py -k "forecast or gold_writer" -v` |
| **3** | `feat(p05): nang cap sdk var_service ho tro mo phong cu soc 11 bien va visualizations fan chart 2 che do` | `var_service.py`, `visualizations.py`, `__init__.py` | `py -3.12 -m pytest tests/test_multidim_var.py -k "service or plot" -v` |
| **4** | `feat(p05): cap nhat va thuc thi run_pipeline ghi 4 bang gold moi va xuat bo bieu do 300 dpi + plotly` | `run_pipeline.py`, `financial_macro.duckdb`, `deliverables/figures/05_multidim_var/` | `py -3.12 src/05_multidim_var/run_pipeline.py` |
| **5** | `test(p05): mo rong unit test phan 5 cho he 11 bien, reconstruct_index_level, simulate_shock va plotly api` | `tests/test_multidim_var.py` | `py -3.12 -m pytest tests/test_multidim_var.py -v` |
| **6** | `docs(p05): cap nhat tai lieu ban giao p05, chuong 5 bao cao latex va dong bo baocao.tex` | `deliverables/docs/05_p05/README.md`, `deliverables/chapters/05_multidim_var.tex`, `BaoCao.tex` | `py -3.12 -m pytest -v` |
