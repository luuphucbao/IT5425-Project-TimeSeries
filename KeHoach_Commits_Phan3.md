# KẾ HOẠCH CHI TIẾT CÁC COMMIT HOÀN THIỆN MẢNG CHUYÊN MÔN 3 (PHẦN 3 — DATA TRANSFORMATION, UNIT ROOT DIAGNOSTICS & VISUAL CORRELOGRAM)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Phân hệ:** Phần 3 — Biến đổi Dữ liệu, Kiểm định Nghiệm đơn vị Đối ngẫu (ADF vs KPSS) & Trực quan hóa Chẩn đoán Tính dừng (Bartlett Bands Correlogram)  
> **Người phụ trách:** Vũ Hoàng Dương (MSSV: 202416175 — Thành viên 3)  
> **Nhánh phát triển đề xuất:** `feature/p03-stationarity-diagnostics-v2` (hoặc commit trực tiếp theo yêu cầu)

---

## 1. ĐÁNH GIÁ HIỆN TRẠNG & KHOẢNG TRỐNG KỸ THUẬT (GAP ANALYSIS)

Đối chiếu giữa bản đặc tả trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) (Mục Phần 3, dòng 467–502) và hiện trạng mã nguồn tại [`src/03_stationarity/`](src/03_stationarity/) sau khi Phần 1 và Phần 2 đã nâng cấp kho dữ liệu DuckDB Gold lên **11 chỉ số vĩ mô – thị trường + 5 cổ phiếu Bluechips**, tình trạng của **Mảng chuyên môn 3** như sau:

### 1.1. Những hạng mục đã có sẵn (Baseline hiện tại)
1. **Động cơ biến đổi & kiểm định cơ bản (`data_transformation.py`, `run_pipeline.py`):** Đã cài đặt các hàm tính biến đổi (`raw_value`, `log_value`, `diff_value`, `log_diff_value`, `diff2_value`, `log_diff2_value`), kiểm định chéo đối ngẫu `adfuller` ($H_0$: có nghiệm đơn vị) và `kpss` ($H_0$: chuỗi dừng) từ `statsmodels.tsa.stattools`, tính ACF/PACF kèm dải Bartlett $\pm 1.96/\sqrt{T}$ và ghi vào bảng `p3_stationarity_diagnostics`, `p3_acf_pacf` trong DuckDB.
2. **Module trực quan hóa Plotly & Streamlit (`stationarity_visualization.py`, `stationarity_dashboard.py`):** Đã xây dựng 3 hàm dựng biểu đồ Plotly tương tác (`build_before_after_chart`, `build_correlogram_chart`, `build_pvalue_heatmap`) và component `render_stationarity_dashboard` để nhúng vào Phần 8.
3. **Bộ kiểm thử đơn vị trên dữ liệu giả lập (`tests/test_stationarity.py`, `tests/test_stationarity_visualization.py`):** Có 8 ca kiểm thử nhưng chỉ chạy trên CSDL tạm (`tmp_path`) với chuỗi sinh ngẫu nhiên (`SYNTH`, `TEST`), chưa kiểm thử trực tiếp trên CSDL DuckDB Gold thực tế (`data/03_gold/financial_macro.duckdb`).

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)
| Mã Gap | Hạng mục kỹ thuật trong `KeHoach_BTL_IT5425_Nhom7.tex` | Hiện trạng trong Codebase (`src/03_stationarity/`) | Tác động nếu không xử lý |
|:---:|:---|:---|:---|
| **G1** | Mở rộng danh mục biến đổi & kiểm định từ 8 lên **11 chỉ số** (bổ sung `USDVND`, `VN_CPI`, `VN_RATE`) | `TRANSFORM_CANDIDATES` trong `data_transformation.py` (dòng 37–46) mới chỉ khai báo 8 chỉ số cũ; thiếu cấu hình ứng viên chuẩn cho `USDVND` (`log_diff_value`), `VN_CPI` (`log_diff_value` / `log_diff2_value`) và `VN_RATE` (`diff_value`). | Bảng `p3_stationarity_diagnostics` và `p3_acf_pacf` thiếu 3 chỉ số kênh truyền dẫn nội địa Việt Nam; Phần 5 không thể lấy `stationary_value` của `USDVND`, `VN_CPI`, `VN_RATE` qua `loader.get_stationary_series()`. |
| **G2** | Đồng bộ lại dữ liệu thực tế trong `financial_macro.duckdb` sau khi Phần 1 tái tạo `fact_timeseries` | Khi Phần 1 chạy `build_lakehouse.py` cho 11 chỉ số (15.762 dòng) và khôi phục phiên cắt sàn WTI `2020-04-20` (`nobs = 2513`), hai cột `diff_value` và `stationary_value` trong `fact_timeseries` đang bị `NULL`, khiến `load_dashboard_data()` báo lỗi **`RuntimeError: Chuỗi I(0) của CPI chưa được ghi đầy đủ vào Fact`**. | Dashboard Phần 3 và Phần 8 bị **CRASH ngay khi khởi động** trên CSDL thật; bảng `fact_timeseries` thiếu dữ liệu dừng $I(0)$ bàn giao cho Phần 5. |
| **G3** | Chuẩn hóa chính sách chọn biến đổi dừng $I(0)$ cho `INDPRO` đồng nhất với bản chất kinh tế và `BaoCao.tex` | Do cú sập và hồi phục đột ngột năm 2020 (COVID-19), `raw_value` của `INDPRO` có ADF $p = 0.0285 < 0.05$, khiến vòng lặp `next(...)` chọn nhầm mức chỉ số gốc `raw_value` thay vì tốc độ tăng trưởng `log_diff_value` (dù `transformation_policy.md` dòng 29 và `BaoCao.tex` Bảng 3.3 dòng 1536 đều quy định `INDPRO` dùng `log_diff_value`). | Mâu thuẫn số liệu trực tiếp giữa CSDL DuckDB (`raw_value`) với bảng kết quả trong `BaoCao.tex` (`log_diff_value`, $T=119$, ADF $p < 0.0001$) và làm lệch đơn vị biến khi đưa vào mô hình VAR ở Phần 5. |
| **G4** | Kiểm chứng an toàn toán học chuỗi `OIL_WTI` sau khi cắt sàn dương kỹ thuật (`+0.01 USD` ngày `2020-04-20`) | Chưa có kiểm tra chuyên biệt xác nhận chuỗi `OIL_WTI` (2.513 phiên, bao gồm phiên cắt sàn `+0.01 USD` ngày `2020-04-20`) khi qua `calculate_transformations` không phát sinh bất kỳ `NaN` hay `±inf` nào ở `log_value` và đạt chuẩn dừng $I(0)$ ở `log_diff_value` ($T = 2.512$). | Thiếu bằng chứng thực nghiệm chứng minh sự phối hợp liên hoàn giữa Phần 1 (Flooring), Phần 2 (Pandera) và Phần 3 (Log-transform & Differencing). |
| **G5** | Nâng cấp hàm xuất biểu đồ tĩnh Matplotlib chuẩn **300 DPI** (ẩn lag 0, tô vùng Bartlett, bổ sung biểu đồ Trước/Sau & Heatmap) | Hàm `plot_acf_pacf` trong `data_transformation.py` (dòng 473–515) đang xuất ảnh ở `dpi=160`, vẫn vẽ cả cột `lag = 0` ($\rho(0)=1$) làm co cụm trục tung (trái với mô tả ở dòng 1645 `BaoCao.tex`), chưa tô dải mờ Bartlett và chưa highlight màu cam cho cột vượt ngưỡng; đồng thời thiếu ảnh tĩnh 300 DPI cho biểu đồ Trước ↔ Sau biến đổi và Ma trận nhiệt $p$-value ADF/KPSS. | Hình vẽ nhúng trong báo cáo LaTeX có độ phân giải thấp (160 DPI), còn dính cột `lag = 0` không khớp lời bình trong báo cáo, và thiếu hình minh họa cho 3 chỉ số mới (`USDVND`, `VN_CPI`, `VN_RATE`). |
| **G6** | Mở rộng Bộ Kiểm thử Tự động (`test_stationarity.py` & `test_stationarity_visualization.py`) kiểm định trực tiếp CSDL Gold thật | Bộ 8 unit tests hiện tại chỉ kiểm tra trên `tmp_path` giả lập nên không phát hiện được lỗi `RuntimeError` khi `fact_timeseries` thật bị thiếu `stationary_value` hoặc thiếu 3 chỉ số mới. | Rủi ro lỗi tích hợp âm thầm giữa Phần 1, Phần 3, Phần 5 và Phần 8 mà `pytest` không cảnh báo. |
| **G7** | Cập nhật Chính sách biến đổi (`transformation_policy.md`), Tài liệu bàn giao (`deliverables/docs/03_p03/README.md`) & Báo cáo LaTeX | `transformation_policy.md` và `deliverables/docs/03_p03/README.md` vẫn ghi 8 chỉ số (7/8 đạt $I(0)$) thay vì **11 chỉ số (10/11 đạt $I(0)$, duy nhất `FEDFUNDS` là `inconclusive`)**. | Tài liệu bàn giao cho Phần 5, Phần 8 và Chương 4 của `BaoCao.tex` chưa đồng bộ với quy mô 11 chỉ số của dự án. |

---

## 2. LỘ TRÌNH 6 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Mỗi commit dưới đây được thiết kế theo chuẩn **Conventional Commits** với **message tiếng Việt không dấu**, độc lập, rõ ràng và có bước kiểm thử xác nhận ngay sau khi thực hiện:

```
Commit 1: feat(p03): mo rong chinh sach bien doi va kiem dinh adf kpss cho 11 chi so tren duckdb gold
   │
   ▼
Commit 2: feat(p03): nang cap bo bieu do chan doan acf pacf bartlett, truoc sau va heatmap chuan 300 dpi
   │
   ▼
Commit 3: feat(p03): dong bo hoa stationarity visualization va streamlit dashboard cho 11 chi so
   │
   ▼
Commit 4: feat(p03): thuc thi pipeline phan 3 cap nhat bang fact_timeseries va bang chan doan trong duckdb
   │
   ▼
Commit 5: test(p03): mo rong bo unit test kiem chung 11 chi so, san duong wti va toan ven duckdb gold
   │
   ▼
Commit 6: docs(p03): cap nhat chinh sach transformation_policy, tai lieu ban giao p03 va bao cao latex
```

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Mở rộng Động cơ Biến đổi & Kiểm định Tính dừng (`data_transformation.py`) lên 11 Chỉ số
- **Commit Message:**
  ```text
  feat(p03): mo rong chinh sach bien doi va kiem dinh adf kpss cho 11 chi so tren duckdb gold
  ```
- **Các tệp thay đổi:**
  - [`src/03_stationarity/data_transformation.py`](src/03_stationarity/data_transformation.py)
- **Nội dung công việc chi tiết:**
  1. **Mở rộng `TRANSFORM_CANDIDATES` bao quát đầy đủ 11 chỉ số**:
     - Nhóm 6 chỉ số thị trường & tỷ giá ngày:
       - `"VNINDEX"`: `("raw_value", "log_value", "log_diff_value")`
       - `"SP500"`: `("raw_value", "log_value", "log_diff_value")`
       - `"OIL_WTI"`: `("raw_value", "log_value", "log_diff_value")`
       - `"US10Y"`: `("raw_value", "diff_value")`
       - `"DXY"`: `("raw_value", "log_value", "log_diff_value")`
       - `"USDVND"`: `("raw_value", "log_value", "log_diff_value")` *(Mới)*
     - Nhóm 5 chỉ số vĩ mô tháng (Mỹ & Việt Nam):
       - `"CPI"`: `("raw_value", "log_value", "log_diff_value", "log_diff2_value")`
       - `"FEDFUNDS"`: `("raw_value", "diff_value")`
       - `"INDPRO"`: `("raw_value", "log_value", "log_diff_value")`
       - `"VN_CPI"`: `("raw_value", "log_value", "log_diff_value", "log_diff2_value")` *(Mới)*
       - `"VN_RATE"`: `("raw_value", "diff_value")` *(Mới)*
  2. **Chuẩn hóa cơ chế chọn phép biến đổi bàn giao (`PREFERRED_P5_TRANSFORMS`)**:
     - Vẫn chạy kiểm định ADF và KPSS trên **tất cả** các phép biến đổi ứng viên trong `TRANSFORM_CANDIDATES` (để bảng `p3_stationarity_diagnostics` lưu đầy đủ kết quả của cả chuỗi gốc `raw_value`, `log_value` và chuỗi sai phân phục vụ vẽ Heatmap so sánh).
     - Khi chọn biến đổi tối ưu đánh dấu `selected_for_p5 = True` để ghi vào cột `stationary_value`: Đối với các chỉ số có quy chuẩn kinh tế lượng rõ ràng (như `INDPRO` phải dùng tốc độ tăng trưởng `log_diff_value` thay vì mức `raw_value`), ưu tiên chọn phép biến đổi chuẩn kinh tế lượng nếu phép biến đổi đó đã đạt đồng thuận `stationarity_status == "stationary"` (ADF $p < 0.05$ và KPSS $p \ge 0.05$).
  3. **Bảo toàn tính toàn vẹn cho các chuỗi lãi suất (`FEDFUNDS`, `VN_RATE`) và `OIL_WTI`**:
     - Đảm bảo `OIL_WTI` sau khi cắt sàn dương `+0.01 USD` có `log_value` hợp lệ 100% trên cả 2.513 phiên và `log_diff_value` đạt chuẩn dừng $I(0)$ trên 2.512 phiên.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy kiểm tra phân tích 11 chỉ số: **10/11 chỉ số được xác nhận đạt chuẩn $I(0)$** (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`, `CPI`, `INDPRO`, `VN_CPI`, `VN_RATE`) và duy nhất `FEDFUNDS` được gắn nhãn trung thực là `inconclusive` (ADF $p = 0.0651 > 0.05$).

---

### 🔹 Commit 2: Nâng cấp Bộ Biểu đồ Tĩnh Học thuật 300 DPI (`plot_acf_pacf`, Trước ↔ Sau & Heatmap)
- **Commit Message:**
  ```text
  feat(p03): nang cap bo bieu do chan doan acf pacf bartlett, truoc sau va heatmap chuan 300 dpi
  ```
- **Các tệp thay đổi:**
  - [`src/03_stationarity/data_transformation.py`](src/03_stationarity/data_transformation.py)
  - [`src/03_stationarity/run_pipeline.py`](src/03_stationarity/run_pipeline.py)
- **Nội dung công việc chi tiết:**
  1. **Nâng cấp `plot_acf_pacf` trong `data_transformation.py` lên chuẩn xuất bản 300 DPI (Edward Tufte & Claus Wilke)**:
     - **Ẩn độ trễ $k = 0$** (`displayed = group[group["lag"] >= 1]`): Loại bỏ cột $\rho(0) = 1.0$ hiển nhiên để tránh co cụm trục tung, dành toàn bộ không gian thị giác cho các độ trễ $k = 1 \dots 20$ (đúng như mô tả trong Chương 4 `BaoCao.tex`).
     - **Tô vùng bóng mờ dải Bartlett (`fill_between` / `axhspan`)** kết hợp đường nét đứt `±1.96/√T`.
     - **Highlight màu cam (`#D97706`)** cho các cột có $|\hat{\rho}_k| > 1.96/\sqrt{T}$ và màu xanh đậm (`#102C57`) cho các cột nằm trong dải tin cậy.
     - Nâng độ phân giải xuất ảnh từ `dpi=160` lên **`dpi=300`**.
  2. **Bổ sung 2 hàm xuất biểu đồ tổng hợp tĩnh 300 DPI phục vụ Báo cáo LaTeX**:
     - `plot_before_after_grid(transformed_df, diagnostics_df, output_dir)`: Xuất biểu đồ so sánh trực quan Trước biến đổi (`raw_value` có xu thế trôi dạt) vs Sau biến đổi (`stationary_value` dao động dừng quanh mốc 0) tại `deliverables/figures/03_stationarity/p3_before_after_comparison.png` (300 DPI).
     - `plot_pvalue_heatmap_static(diagnostics_df, output_dir)`: Xuất biểu đồ Ma trận nhiệt chẩn đoán chéo $p$-value ADF vs KPSS cho toàn bộ 11 chỉ số tại `deliverables/figures/03_stationarity/p3_adf_kpss_heatmap.png` (300 DPI).
- **Tiêu chí nghiệm thu (Verification):**
  - Các hàm vẽ xuất đủ 10 biểu đồ `p3_acf_pacf_{key}.png` (cho 10 chỉ số đạt $I(0)$) + `p3_before_after_comparison.png` + `p3_adf_kpss_heatmap.png` đạt chuẩn 300 DPI sắc nét.

---

### 🔹 Commit 3: Đồng bộ hóa Module Trực quan hóa Plotly & Streamlit Dashboard (`stationarity_visualization.py`, `stationarity_dashboard.py`)
- **Commit Message:**
  ```text
  feat(p03): dong bo hoa stationarity visualization va streamlit dashboard cho 11 chi so
  ```
- **Các tệp thay đổi:**
  - [`src/03_stationarity/stationarity_visualization.py`](src/03_stationarity/stationarity_visualization.py)
  - [`src/03_stationarity/stationarity_dashboard.py`](src/03_stationarity/stationarity_dashboard.py)
- **Nội dung công việc chi tiết:**
  1. Trong `stationarity_visualization.py`:
     - Đảm bảo `load_dashboard_data()` hỗ trợ đầy đủ 11 chỉ số (6 chuỗi Ngày + 5 chuỗi Tháng), kiểm tra tính đồng bộ giữa `fact_timeseries` (`stationary_value`) và `p3_stationarity_diagnostics`.
     - Tối ưu chiều cao và khoảng cách dòng của `build_pvalue_heatmap` khi số dòng ứng viên tăng từ 23 dòng (8 chỉ số) lên **32 dòng (11 chỉ số)** để không bị chồng lấp nhãn trục tung.
  2. Trong `stationarity_dashboard.py`:
     - Hiển thị rõ thông tin phân nhóm chỉ số (Quốc tế vs Nội địa Việt Nam) và trạng thái bàn giao sang Phần 5 (10/11 chuỗi đạt $I(0)$).
- **Tiêu chí nghiệm thu (Verification):**
  - Gọi `load_dashboard_data()` và dựng cả 3 biểu đồ Plotly (`build_before_after_chart`, `build_correlogram_chart`, `build_pvalue_heatmap`) trên dữ liệu thật của 11 chỉ số thành công 100%.

---

### 🔹 Commit 4: Thực thi Pipeline Phần 3, Làm giàu DuckDB Gold & Xuất Bộ Hình 300 DPI
- **Commit Message:**
  ```text
  feat(p03): thuc thi pipeline phan 3 cap nhat bang fact_timeseries va bang chan doan trong duckdb
  ```
- **Các tệp thay đổi:**
  - [`data/03_gold/financial_macro.duckdb`](data/03_gold/financial_macro.duckdb)
  - [`deliverables/figures/03_stationarity/*.png`](deliverables/figures/03_stationarity/)
- **Nội dung công việc chi tiết:**
  1. Chạy `python src/03_stationarity/run_pipeline.py` để:
     - Ghi đầy đủ cột `log_value`, `diff_value` và `stationary_value` vào toàn bộ 15.762 bản ghi của bảng `fact_timeseries` trong `financial_macro.duckdb`.
     - Cập nhật bảng `p3_stationarity_diagnostics` (32 dòng ứng viên cho 11 chỉ số, trong đó 10 chỉ số có `selected_for_p5 = True`).
     - Cập nhật bảng `p3_acf_pacf` (210 dòng hệ số ACF/PACF từ độ trễ $0 \dots 20$ cho 10 chỉ số đạt $I(0)$).
     - Xuất toàn bộ 12 tệp ảnh PNG chuẩn 300 DPI vào `deliverables/figures/03_stationarity/`.
  2. Kiểm tra lại tương thích ngược với Phần 2 (`pytest tests/test_data_governance.py`) để chắc chắn việc cập nhật `diff_value` và `stationary_value` trong `fact_timeseries` hoàn toàn tuân thủ `FactTimeseriesSchema` (`strict=True`).
- **Tiêu chí nghiệm thu (Verification):**
  - Truy vấn `loader.get_stationary_series()` trả về đúng 10 chỉ số đạt $I(0)$; `load_dashboard_data()` chạy mượt mà không còn lỗi `RuntimeError`.

---

### 🔹 Commit 5: Mở rộng Bộ Kiểm thử Tự động (`tests/test_stationarity.py` & `tests/test_stationarity_visualization.py`)
- **Commit Message:**
  ```text
  test(p03): mo rong bo unit test kiem chung 11 chi so, san duong wti va toan ven duckdb gold
  ```
- **Các tệp thay đổi:**
  - [`tests/test_stationarity.py`](tests/test_stationarity.py)
  - [`tests/test_stationarity_visualization.py`](tests/test_stationarity_visualization.py)
- **Nội dung công việc chi tiết:**
  1. Giữ nguyên 8 ca kiểm thử đơn vị hiện có trên dữ liệu tổng hợp (`tmp_path`).
  2. Bổ sung **4 ca kiểm thử tích hợp mới** trực tiếp trên CSDL DuckDB Gold thực tế (`financial_macro.duckdb`) và bộ biểu đồ 300 DPI:
     - `test_gold_database_all_11_indicators_analyzed`: Kiểm tra bảng `p3_stationarity_diagnostics` trong `financial_macro.duckdb` có đủ 11 chỉ số (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`, `CPI`, `FEDFUNDS`, `INDPRO`, `VN_CPI`, `VN_RATE`), trong đó đúng 10 chỉ số đạt `stationary` (`selected_for_p5 == True`) và `FEDFUNDS` là `inconclusive`.
     - `test_wti_floored_series_transformation_no_nan_or_inf`: Kiểm chứng chuỗi `OIL_WTI` trong `fact_timeseries` sau khi Phần 1 cắt sàn `+0.01 USD` ngày `2020-04-20` có đủ 2.513 giá trị `log_value` hữu hạn và 2.512 giá trị `stationary_value` (`log_diff_value`) không chứa `NaN`/`±inf`.
     - `test_production_dashboard_data_and_p5_handoff`: Kiểm tra `load_dashboard_data()` và `loader.get_stationary_series()` trên CSDL thật chạy thành công, trả về đúng các biến đổi chuẩn kinh tế lượng (`INDPRO` là `log_diff_value`, `CPI` là `log_diff2_value`, `USDVND` và `VN_CPI` là `log_diff_value`, `VN_RATE` là `diff_value`).
     - `test_stationarity_300dpi_figures_exist`: Kiểm tra sự tồn tại của đủ 10 biểu đồ `p3_acf_pacf_*.png`, `p3_before_after_comparison.png` và `p3_adf_kpss_heatmap.png` trong `deliverables/figures/03_stationarity/`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v` đạt **12/12 tests PASSED (100%)**.
  - Chạy toàn bộ test Phần 1 + Phần 2 + Phần 3 đạt **100% PASSED**.

---

### 🔹 Commit 6: Cập nhật Chính sách Biến đổi (`transformation_policy.md`), Tài liệu Bàn giao P03 & Báo cáo LaTeX
- **Commit Message:**
  ```text
  docs(p03): cap nhat chinh sach transformation_policy, tai lieu ban giao p03 va bao cao latex
  ```
- **Các tệp thay đổi:**
  - [`src/03_stationarity/transformation_policy.md`](src/03_stationarity/transformation_policy.md)
  - [`src/03_stationarity/README.md`](src/03_stationarity/README.md)
  - [`deliverables/docs/03_p03/README.md`](deliverables/docs/03_p03/README.md)
  - [`BaoCao.tex`](BaoCao.tex)
- **Nội dung công việc chi tiết:**
  1. Cập nhật [`src/03_stationarity/transformation_policy.md`](src/03_stationarity/transformation_policy.md):
     - Mở rộng bảng chính sách ứng viên từ 8 lên **11 chỉ số** (bổ sung `USDVND`, `VN_CPI`, `VN_RATE`) và ghi chú rõ cơ chế tiếp nhận giá dầu `OIL_WTI` đã cắt sàn dương kỹ thuật `+0.01 USD`.
  2. Cập nhật [`deliverables/docs/03_p03/README.md`](deliverables/docs/03_p03/README.md):
     - Cập nhật số liệu thực nghiệm: 32 dòng trong `p3_stationarity_diagnostics`, 210 dòng trong `p3_acf_pacf`, **10/11 chuỗi đạt chuẩn $I(0)$**, bộ 12 biểu đồ tĩnh 300 DPI và 12/12 unit tests passed.
  3. Cập nhật Chương 4 (Chi tiết chuyên môn Phần 3) trong [`BaoCao.tex`](BaoCao.tex):
     - Mở rộng Bảng kết quả kiểm định ADF & KPSS lên đủ 11 chỉ số và nhúng các biểu đồ 300 DPI mới.
- **Tiêu chí nghiệm thu (Verification):**
  - Biên dịch `BaoCao.tex` thành công và toàn bộ unit tests đạt 100% pass.

---

## 4. BẢNG TỔNG HỢP LỘ TRÌNH THỰC THI NHANH

| Thứ tự | Mã Commit (Tiếng Việt Không Dấu) | Tệp tác động chính | Lệnh kiểm tra nhanh (Verification Command) |
|:---:|:---|:---|:---|
| **1** | `feat(p03): mo rong chinh sach bien doi va kiem dinh adf kpss cho 11 chi so tren duckdb gold` | `src/03_stationarity/data_transformation.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/03_stationarity'); import data_transformation"` |
| **2** | `feat(p03): nang cap bo bieu do chan doan acf pacf bartlett, truoc sau va heatmap chuan 300 dpi` | `src/03_stationarity/data_transformation.py`, `src/03_stationarity/run_pipeline.py` | `py -3.12 src/03_stationarity/run_pipeline.py` |
| **3** | `feat(p03): dong bo hoa stationarity visualization va streamlit dashboard cho 11 chi so` | `src/03_stationarity/stationarity_visualization.py`, `src/03_stationarity/stationarity_dashboard.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/03_stationarity'); from stationarity_visualization import load_dashboard_data; load_dashboard_data()"` |
| **4** | `feat(p03): thuc thi pipeline phan 3 cap nhat bang fact_timeseries va bang chan doan trong duckdb` | `data/03_gold/financial_macro.duckdb`, `deliverables/figures/03_stationarity/` | `py -3.12 src/03_stationarity/run_pipeline.py` |
| **5** | `test(p03): mo rong bo unit test kiem chung 11 chi so, san duong wti va toan ven duckdb gold` | `tests/test_stationarity.py`, `tests/test_stationarity_visualization.py` | `py -3.12 -m pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v` |
| **6** | `docs(p03): cap nhat chinh sach transformation_policy, tai lieu ban giao p03 va bao cao latex` | `src/03_stationarity/transformation_policy.md`, `deliverables/docs/03_p03/README.md`, `BaoCao.tex` | `py -3.12 -m pytest tests/test_stationarity.py tests/test_stationarity_visualization.py -v` |
