# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P05

> **Chuyên đề:** Dịch Vụ Phân Tích Mô Hình VAR Đa Chiều, Quản Lý Lược Đồ Dự Báo & Trực Quan Hóa Sự Không Chắc Chắn  
> **Phụ trách:** Đỗ Hồng Đức (MSSV: 20235040)  
> **Trạng thái:** ✅ Sẵn sàng bàn giao (22/22 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)

### 1.1. Bốn bảng kết quả trong DuckDB Gold (`data/03_gold/financial_macro.duckdb`)

| Bảng | Nội dung | Số dòng (`daily_market` + `monthly_macro`) |
| :--- | :--- | :---: |
| `fact_var_forecast` | Dự báo $h=1\dots12$ kèm dải tin cậy 50/80/95% | 60 + 48 = 108 |
| `fact_granger_causality` | Ma trận nhân quả Granger 2 chiều (F-stat, p-value, cờ ý nghĩa) | 20 + 12 = 32 |
| `fact_fevd` | Tỷ lệ phân rã phương sai sai số dự báo theo $h=1\dots12$ | 300 + 192 = 492 |
| `fact_irf` | Hàm phản ứng xung lực trực giao Cholesky $h=0\dots12$ kèm dải 95% | 325 + 208 = 533 |

### 1.2. Hai cấu hình mô hình (`src/05_multidim_var/config_p5.py`)

| `model_key` | Tần suất | Biến nội sinh (= thứ tự Cholesky) | Ngoại sinh | Mô hình chọn | Mẫu ước lượng |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `daily_market` | Ngày | US10Y → OIL_WTI → DXY → SP500 → VNINDEX | 3 biến giả sự kiện | VAR(1) | 07/01/2015 – 30/12/2024 (2.417 phiên) |
| `monthly_macro` | Tháng | CPI → INDPRO → SP500 → VNINDEX | ΔFEDFUNDS + 3 biến giả sự kiện | VAR(3) | 06/2015 – 12/2024 (115 tháng) |

Biến giả sự kiện (Dummy Impulse) lấy từ `dim_events` và `fact_chow_test` của Phần 4: chỉ chọn sự kiện có điểm gãy Chow ở mức 5% tại ít nhất một biến nội sinh của mô hình. Với dữ liệu hiện tại cả 3 sự kiện đều được chọn: `EVT_COVID19_CRASH` (CPI, SP500, US10Y), `EVT_FED_RATE_HIKE_2022` (CPI, SP500), `EVT_VN_BOND_CRUNCH_2022` (SP500).

### 1.3. Mã nguồn, kiểm thử và tài nguyên thị giác

- **Mã nguồn:** `src/05_multidim_var/`
  - `config_p5.py` — cấu hình mô hình, thứ tự Cholesky, mức tin cậy.
  - `data_prep.py` — nạp chuỗi $I(0)$ từ Phần 3 qua `DataLoader`, gộp ngày → tháng, biến ngoại sinh, biến giả sự kiện từ Phần 4.
  - `var_model.py` — chọn bậc trễ (BIC + Portmanteau), fit, kiểm tra ổn định, chẩn đoán phần dư.
  - `analytics.py` — Granger, IRF, FEVD, dự báo kèm dải tin cậy, kiểm tra độ nhạy thứ tự Cholesky.
  - `gold_writer.py` — lược đồ 4 bảng và ghi idempotent trong transaction.
  - `var_service.py` — SDK `VARAnalyticsService` truy vấn kết quả và mô phỏng cú sốc.
  - `visualizations.py` — Fan Chart, FEVD, Granger Heatmap, IRF, Unit Circle (matplotlib).
  - `run_pipeline.py` — CLI chạy toàn bộ pipeline.
- **Kiểm thử:** `tests/test_multidim_var.py` (22 test).
- **Biểu đồ PNG 300 DPI:** `deliverables/figures/05_multidim_var/` (17 ảnh):
  - `var_fan_chart_{INDICATOR}_{model_key}.png` — 9 Fan Chart (mỗi biến nội sinh của mỗi mô hình).
  - `fevd_stacked_area_{model_key}.png` — FEVD 100% của VN-Index.
  - `granger_heatmap_{model_key}.png` — ma trận p-value Granger.
  - `irf_impulse_response_{model_key}.png` — phản ứng của VN-Index trước cú sốc từ từng biến.
  - `unit_circle_{model_key}.png` — trị riêng ma trận đồng hành và vòng tròn đơn vị.
- **Chương báo cáo:** `deliverables/chapters/05_multidim_var.tex`.

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

### 2.1. Chạy lại pipeline Phần 5

```bash
# Chạy cả 2 mô hình, ghi 4 bảng vào Gold, xuất 17 biểu đồ PNG và in bảng độ nhạy Cholesky
python src/05_multidim_var/run_pipeline.py

# Chỉ chạy mô hình tháng, không ghi DB, không xuất ảnh (kiểm tra nhanh)
python src/05_multidim_var/run_pipeline.py --models monthly_macro --no-write --no-figures

# Chạy bộ kiểm thử của Phần 5 (không ghi đè Gold hay deliverables)
python -m pytest tests/test_multidim_var.py -v
```

### 2.2. Sử dụng SDK `VARAnalyticsService`

```python
import sys
sys.path.insert(0, "src/05_multidim_var")
from var_service import VARAnalyticsService

service = VARAnalyticsService("daily_market")      # hoặc "monthly_macro"

forecast = service.get_forecast_table("VNINDEX")   # dự báo h = 1..12 kèm dải 50/80/95%
granger = service.get_granger_matrix()             # bảng long; as_matrix=True -> ma trận p-value
fevd = service.get_fevd_table("VNINDEX")           # tỷ lệ FEVD theo h

# Mô phỏng cú sốc: S&P 500 tăng 1% (log return +0.01) ngay kỳ 0
shock = service.simulate_shock("SP500", delta_shock=0.01, horizon=12)
# -> DataFrame [horizon, indicator_key, response], chạy trong RAM (< 15 ms)
```

### 2.3. Truy vấn trực tiếp qua SDK `DataLoader` của Phần 1

```python
import sys
sys.path.insert(0, "src/01_data_engineering")
from data_loader import DataLoader

with DataLoader() as loader:
    fevd = loader.query(
        "SELECT * FROM fact_fevd WHERE model_key = ? AND response_key = ?",
        ["monthly_macro", "VNINDEX"],
    )
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Lược đồ 4 bảng

Mọi bảng đều có cột `model_key` làm phần đầu khóa chính để hai mô hình dùng chung một bảng.

| Bảng | Khóa chính | Cột giá trị |
| :--- | :--- | :--- |
| `fact_var_forecast` | `(model_key, indicator_key, horizon)` | `origin_date DATE`, `point_forecast`, `lower_50/upper_50`, `lower_80/upper_80`, `lower_95/upper_95` |
| `fact_granger_causality` | `(model_key, cause_key, effect_key)` | `lag_order`, `f_stat`, `p_value`, `df_num`, `df_denom`, `is_significant` ($p<0.05$) |
| `fact_fevd` | `(model_key, response_key, shock_key, horizon)` | `variance_share` ∈ [0, 1]; tổng theo `(response_key, horizon)` = 1 |
| `fact_irf` | `(model_key, impulse_key, response_key, horizon)` | `irf_value`, `lower_ci`, `upper_ci` (±1.96·SE tiệm cận) |

### 3.2. Ràng buộc và lưu ý khi tiêu thụ

- **Đơn vị:** dự báo và IRF nằm trên **thang chuỗi dừng** của Phần 3 (log return cho VNINDEX/SP500/OIL_WTI/DXY, sai phân điểm % cho US10Y, sai phân log bậc 2 cho CPI, mức gốc cho INDPRO), **không phải mức giá**. Với mô hình tháng, VNINDEX/SP500 là tổng log return trong tháng.
- **Chân trời:** `horizon` của `daily_market` là **phiên giao dịch**, của `monthly_macro` là **tháng**.
- **IRF:** cú sốc 1 độ lệch chuẩn trực giao hóa Cholesky theo đúng thứ tự cột ở mục 1.2. `horizon = 0` là tác động tức thời; FEVD bắt đầu từ `horizon = 1`.
- **`simulate_shock`:** cú sốc Cholesky của biến j được co giãn để chính biến j thay đổi đúng `delta_shock` tại kỳ 0. Biến đứng **trước** j trong thứ tự Cholesky không phản ứng tức thời. `horizon` tối đa = 12.
- **Kịch bản cơ sở của dự báo:** mọi biến ngoại sinh tương lai = 0 — ΔFEDFUNDS = 0 (Fed giữ nguyên lãi suất) và không có sự kiện mới.
- **Chống hồi quy giả mạo:** chỉ dùng chuỗi Phần 3 xác nhận $I(0)$ qua `DataLoader.get_stationary_series()`. FEDFUNDS (trạng thái `inconclusive` ở Phần 3) chỉ vào mô hình tháng dưới dạng biến ngoại sinh ΔFEDFUNDS.
- **Không rò rỉ tương lai:** lịch HOSE/NYSE lệch nhau được xử lý bằng cách **chỉ giữ ngày cả 5 chuỗi đều có quan sát** (2.418/2.591 ngày); không `ffill`/`bfill` giá trị return. Vì vậy số quan sát khác số dòng bảng Silver `market_daily` (bảng này `ffill` mức giá để trực quan hóa; `ffill` giá sẽ sinh lợi suất bằng 0 giả tạo).
- **Không dùng `seasonally_adjusted` của Phần 4:** CPI (`CPIAUCSL`) và INDPRO đã được BLS/Fed khử mùa vụ từ nguồn; STL làm trơn hai phía trên toàn mẫu nên dùng cho mô hình dự báo sẽ gây look-ahead bias.
- **Ghi idempotent:** chạy lại pipeline xóa và ghi lại đúng các dòng của `model_key` đó trong một transaction; `gold_writer` chỉ được ghi vào 4 bảng trên.

### 3.3. Chẩn đoán mô hình (ghi nhận trung thực)

| Chẩn đoán | `daily_market` | `monthly_macro` |
| :--- | :--- | :--- |
| Bậc trễ AIC / BIC / HQIC | 10 / 1 / 2 | 4 / 1 / 2 |
| Bậc chọn cuối & lý do | 1 — không bậc nào qua Portmanteau, giữ BIC | 3 — bậc nhỏ nhất có phần dư nhiễu trắng |
| Ổn định (max \|λ\|) | ✅ 0.167 | ✅ 0.806 |
| Portmanteau (p-value) | < 0.001 (còn tự tương quan) | 0.088 (nhiễu trắng) |
| Jarque-Bera đa biến | Bác bỏ chuẩn (đuôi dày) | Bác bỏ chuẩn (đuôi dày) |

Quy tắc chọn bậc trễ: bắt đầu từ BIC (theo kế hoạch), tăng $p$ tới bậc nhỏ nhất có phần dư nhiễu trắng (Portmanteau, $\alpha=5\%$); nếu không bậc nào đạt trong `maxlags` thì giữ bậc BIC và ghi `reason = no_lag_passed_whiteness`.

### 3.4. Độ nhạy thứ tự Cholesky (FEVD của VN-Index tại h = 12, %)

| Mô hình | Nguồn sốc | Thứ tự gốc | Thứ tự đảo | Chênh lệch |
| :--- | :--- | ---: | ---: | ---: |
| `daily_market` | SP500 | 6.2 | 5.2 | −1.0 |
| `daily_market` | VNINDEX | 90.7 | 94.5 | +3.8 |
| `monthly_macro` | SP500 | 32.3 | 2.2 | −30.0 |
| `monthly_macro` | VNINDEX | 50.7 | 81.7 | +31.0 |

Mô hình ngày vững với thứ tự biến; FEVD mô hình tháng rất nhạy (lợi suất tháng S&P 500 và VN-Index tương quan đồng thời cao), nên tỷ trọng S&P 500 ở mô hình tháng cần được hiểu là **cận trên** dưới giả định thị trường Mỹ đi trước. Bảng đầy đủ được `run_pipeline.py` in ra mỗi lần chạy.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)

- Chương báo cáo LaTeX: `deliverables/chapters/05_multidim_var.tex`.
- Kế hoạch BTL IT5425: Mục 3.2 — Đặc tả chuyên môn Phần 5.
- Đầu vào: `deliverables/docs/03_p03/README.md` (chuỗi $I(0)$), `src/03_stationarity/transformation_policy.md` (phép biến đổi từng chuỗi).