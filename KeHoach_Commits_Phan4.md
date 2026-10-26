# KẾ HOẠCH CHI TIẾT CÁC COMMIT HOÀN THIỆN MẢNG CHUYÊN MÔN 4 (PHẦN 4 — DATA DECOMPOSITION, FEATURE EXTRACTION & MULTI-TEMPORAL SEASONALITY VISUALIZATION)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425)  
> **Phân hệ:** Phần 4 — Phân rã Dữ liệu thành các Chiều Phân tích (Robust STL), Kiểm định Điểm gãy Cấu trúc (Chow Test) & Trực quan hóa Mùa vụ Đa Khung Thời Gian (Small Multiples)  
> **Người phụ trách:** Nguyễn Minh Tuấn (MSSV: 20232356 — Thành viên 4)  
> **Nhánh phát triển đề xuất:** `feature/p04-decomposition-chow-v2` (hoặc commit trực tiếp theo yêu cầu)

---

## 1. ĐÁNH GIÁ HIỆN TRẠNG & KHOẢNG TRỐNG KỸ THUẬT (GAP ANALYSIS)

Đối chiếu giữa bản đặc tả trong [`KeHoach_BTL_IT5425_Nhom7.tex`](../KeHoach_BTL_IT5425_Nhom7.tex) (Mục Phần 4, dòng 216, 247–248, 370, 507–548) và hiện trạng mã nguồn tại [`src/04_decomposition/`](src/04_decomposition/) sau khi Phần 1, Phần 2 và Phần 3 đã nâng cấp kho dữ liệu DuckDB Gold lên **11 chỉ số vĩ mô – thị trường + 5 cổ phiếu Bluechips**, tình trạng của **Mảng chuyên môn 4** như sau:

### 1.1. Những hạng mục đã có sẵn (Baseline hiện tại)
1. **Động cơ phân rã & kiểm định cơ bản (`decomposition.py`, `parametric.py`, `chow_test.py`):** Đã cài đặt thuật toán phân rã cộng gộp `robust_stl` (`statsmodels.tsa.seasonal.STL` với `robust=True`), mô hình đối chứng tham số `polynomial_seasonal_dummy` (xu thế đa thức bậc 2 + biến giả mùa vụ) và kiểm định điểm gãy cấu trúc `chow_test` trên mô hình $\text{AR}(1)$.
2. **Pipeline thực thi & lưu trữ DuckDB (`main.py`, `data_access.py`, `config_p4.py`):** Đã xây dựng quy trình ghi kết quả vào 2 bảng `fact_decomposition` và `fact_chow_test` trong `financial_macro.duckdb`, xuất các tệp HTML tương tác dùng chung runtime cục bộ `plotly.min.js`, đồng thời tự động sinh báo cáo Markdown (`04_decomposition_implementation_report.md`) và chương LaTeX (`deliverables/chapters/04_decomposition.tex`).
3. **Bộ kiểm thử tự động ban đầu (`tests/test_decomposition.py`, `tests/test_chow_test.py`, `tests/test_decomposition_integration.py`, `tests/test_p4_idempotency_hash.py`):** Đã có 11 ca kiểm thử kiểm tra sai số tái dựng STL, kiểm định Chow trên dữ liệu tổng hợp và kiểm tra tính tất định (Idempotency hash) của pipeline.

### 1.2. Các khoảng trống kỹ thuật cần hoàn thiện (7 Gaps cốt lõi)
| Mã Gap | Hạng mục kỹ thuật trong `KeHoach_BTL_IT5425_Nhom7.tex` | Hiện trạng trong Codebase (`src/04_decomposition/`) | Tác động nếu không xử lý |
|:---:|:---|:---|:---|
| **G1** | Mở rộng danh mục phân rã & kiểm định điểm gãy từ 8 lên **11 chỉ số** (bổ sung `USDVND`, `VN_CPI`, `VN_RATE`) | `EXPECTED_INDICATOR_KEYS` trong `config_p4.py` (dòng 5–14) mới chỉ khai báo 8 chỉ số cũ; bảng `fact_decomposition` (12.914 dòng) và `fact_chow_test` (21 dòng) trong `financial_macro.duckdb` hiện đang thiếu hoàn toàn 3 chỉ số kênh truyền dẫn nội địa Việt Nam (`USDVND`, `VN_CPI`, `VN_RATE`) và chưa cập nhật phiên cắt sàn dương `+0.01 USD` ngày `2020-04-20` của `OIL_WTI` (2.513 dòng). | Phần 5 và Phần 8 không có dữ liệu phân rã `seasonally_adjusted` và kết quả Chow test cho `USDVND`, `VN_CPI`, `VN_RATE`; nếu chạy `main.py` hiện tại sẽ báo độ phủ lệch `11/8`. |
| **G2** | Phân rã trên không gian Logarit ($\ln Y_t = T_t + S_t + I_t$) cho chuỗi tăng trưởng cấp số nhân & Công thức khử mùa vụ $\exp(\text{log\_value} - S_t)$ | `decomposition.py` (dòng 49) mới chỉ tính cộng gộp giản đơn `seasonally_adjusted = raw_value - seasonal_component` cho mọi chỉ số; chưa có hàm/chế độ phân rã trên thang logarit (`robust_stl_log`) và quy đổi ngược $\text{seasonally\_adjusted} = \exp(\text{log\_value} - \text{seasonal\_component})$ cho các chuỗi tăng trưởng lũy thừa (`VNINDEX`, `SP500`) theo đúng Mục Cơ sở lý thuyết và Câu hỏi vấn đáp số 3 trong đề cương (dòng 519, 531, 545). | Biên độ mùa vụ của `VNINDEX` và `SP500` bị phóng đại sai lệch theo quy mô điểm số 10 năm; thiếu cơ sở thực nghiệm để trả lời câu hỏi vấn đáp trọng tâm của Giảng viên. |
| **G3** | Chuẩn hóa tham số chu kỳ mùa vụ đa khung thời gian (`period=12`, `period=252`, `period=21`) | `choose_period()` trong `main.py` mới cố định `252` và `12`, chưa hỗ trợ tùy chọn chu kỳ tháng giao dịch `period=21` hoặc tổng hợp trung bình tháng khi phân tích đa khung thời gian như đặc tả tại dòng 520–524 `KeHoach_BTL_IT5425_Nhom7.tex`. | Thiếu tính linh hoạt khi phân tích chu kỳ ngắn hạn (21 phiên/tháng giao dịch) so với chu kỳ năm giao dịch (252 phiên). |
| **G4** | Cung cấp API Python trả về trực tiếp đối tượng `plotly.graph_objects.Figure` từ DuckDB cho Phần 8 (Thay thế `iframe` tĩnh) | `visualizations.py` mới chỉ có 4 hàm vẽ nội bộ nhận `df` trong lúc chạy batch; tài liệu bàn giao đang hướng dẫn Phần 8 đọc file HTML tĩnh qua `components.html(..., iframe)` (trái với chỉ đạo tại dòng 216 & 514 `KeHoach_BTL_IT5425_Nhom7.tex` yêu cầu trả về trực tiếp `plotly.graph_objects.Figure` từ DuckDB để đồng bộ bộ lọc Sidebar và Dark/Light mode). | Giao diện Tab 2 trên Dashboard Phần 8 bị đóng khung cứng nhắc trong `iframe`, không thể lọc khoảng thời gian động theo Sidebar và không đồng bộ theme. |
| **G5** | Mở rộng kho biểu đồ HTML tương tác lên **44 tệp** (`11 chỉ số × 4 biểu đồ`) & Bổ sung biểu đồ tĩnh **300 DPI** cho Báo cáo LaTeX | Thư mục `deliverables/figures/04_decomposition/` mới có 8 thư mục con (32 tệp HTML), thiếu 12 tệp HTML của `USDVND`, `VN_CPI`, `VN_RATE`; đồng thời chưa có ảnh tĩnh 300 DPI minh họa trực tiếp trong Chương 4 `BaoCao.tex`. | Thiếu 12 biểu đồ tương tác của 3 chỉ số Việt Nam; chương báo cáo LaTeX chỉ có bảng số liệu mà thiếu hình vẽ trực quan 300 DPI. |
| **G6** | Đồng bộ hóa ràng buộc kiểm thử liên thông giữa Phần 4 (`test_decomposition*.py`) và Phần 2 (`test_data_governance.py`) | Trong `tests/test_data_governance.py` (dòng 267, 272), ca kiểm thử `test_decomposition_and_chow_schemas` đang gán cứng số dòng của 8 chỉ số cũ (`len(df_decomp) == 12914` và `len(df_chow) == 21`). Khi Phần 4 cập nhật lên 11 chỉ số (**15.762 dòng** phân rã và **28 dòng** Chow test), test của Phần 2 sẽ báo lỗi nếu không đồng bộ. | Gây xung đột kiểm thử hồi quy (Regression failure) giữa Phần 2 và Phần 4 khi chạy toàn bộ test suite của dự án. |
| **G7** | Cập nhật Báo cáo triển khai (`04_decomposition_implementation_report.md`), Tài liệu bàn giao P04 (`README.md`) & Chương LaTeX (`04_decomposition.tex`) | Các tài liệu hiện tại vẫn ghi độ phủ `8/8 chỉ số (12.914 dòng, 21 kết quả Chow)` và hướng dẫn nhúng `iframe` cũ. | Số liệu báo cáo và tài liệu bàn giao không khớp với CSDL DuckDB Gold 11 chỉ số thực tế. |

---

## 2. LỘ TRÌNH 6 COMMIT NGUYÊN TỬ (ATOMIC COMMITS PLAN)

Mỗi commit dưới đây được thiết kế theo chuẩn **Conventional Commits** với **message tiếng Việt không dấu**, độc lập, rõ ràng và có bước kiểm thử xác nhận ngay sau khi thực hiện:

```
Commit 1: feat(p04): mo rong cau hinh 11 chi so va bo sung phan ra robust stl tren khong gian logarit
   │
   ▼
Commit 2: feat(p04): nang cap visualizations va cung cap api tra ve truc tiep plotly figure tu duckdb cho phan 8
   │
   ▼
Commit 3: feat(p04): cap nhat pipeline main ho tro 11 chi so, xuat 44 bieu do html va anh tinh 300 dpi
   │
   ▼
Commit 4: feat(p04): thuc thi pipeline phan 4 cap nhat bang fact_decomposition va fact_chow_test trong duckdb
   │
   ▼
Commit 5: test(p04): mo rong unit test phan 4 cho 11 chi so, log stl, plotly api va dong bo test governance
   │
   ▼
Commit 6: docs(p04): cap nhat tai lieu ban giao p04, bao cao trien khai va chuong 4 bao cao latex
```

---

## 3. ĐẶC TẢ CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Mở rộng Cấu hình 11 Chỉ số (`config_p4.py`) & Bổ sung Phân rã Log-STL (`decomposition.py`)
- **Commit Message:**
  ```text
  feat(p04): mo rong cau hinh 11 chi so va bo sung phan ra robust stl tren khong gian logarit
  ```
- **Các tệp thay đổi:**
  - [`src/04_decomposition/config_p4.py`](src/04_decomposition/config_p4.py)
  - [`src/04_decomposition/decomposition.py`](src/04_decomposition/decomposition.py)
  - [`src/04_decomposition/data_access.py`](src/04_decomposition/data_access.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `config_p4.py`**:
     - Mở rộng `EXPECTED_INDICATOR_KEYS` từ 8 lên đủ **11 chỉ số** chuẩn của dự án:
       ```python
       EXPECTED_INDICATOR_KEYS = (
           "VNINDEX",
           "SP500",
           "OIL_WTI",
           "US10Y",
           "DXY",
           "USDVND",
           "CPI",
           "FEDFUNDS",
           "INDPRO",
           "VN_CPI",
           "VN_RATE",
       )
       ```
     - Bổ sung danh mục phân nhóm mô hình phân rã theo bản chất kinh tế:
       - `LOG_MULTIPLICATIVE_INDICATORS = ("VNINDEX", "SP500", "USDVND", "CPI", "INDPRO", "VN_CPI")`: Các chuỗi giá tài sản và chỉ số giá/sản lượng có xu thế tăng trưởng tích lũy dài hạn.
       - `ADDITIVE_INDICATORS = ("OIL_WTI", "US10Y", "DXY", "FEDFUNDS", "VN_RATE")`: Các chuỗi lãi suất điều hành/lợi suất hoặc hàng hóa dao động theo chu kỳ.
     - Định nghĩa hằng số chu kỳ đa khung thời gian: `SUPPORTED_DAILY_PERIODS = (252, 21)` và `SUPPORTED_MONTHLY_PERIODS = (12,)`.
  2. **Trong `decomposition.py`**:
     - Giữ nguyên chữ ký và hành vi mặc định của hàm `robust_stl(df, period, value_col="raw_value")` để bảo toàn 100% tính tương thích với `DecompositionSchema` (`reconstruction_error <= 1e-10`) và các unit tests hiện có.
     - Bổ sung hàm `robust_stl_log(df: pd.DataFrame, period: int) -> pd.DataFrame`:
       - Thực hiện phân rã Robust STL trên không gian logarit $\ln(Y_t) = T_t^{(\ln)} + S_t^{(\ln)} + I_t^{(\ln)}$ (tự động lấy cột `log_value` hoặc `np.log(raw_value)` đã qua xử lý sàn dương `+0.01 USD` cho `OIL_WTI`).
       - Tính chuỗi hiệu chỉnh mùa vụ quy đổi chuẩn xác về thang giá gốc theo đúng công thức trong `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 519 & 531):
         $$\text{seasonally\_adjusted} = \exp(\text{log\_value} - \text{seasonal\_component})$$
       - Cung cấp thêm hàm đối chiếu `compare_additive_vs_multiplicative_stl(df, period)` để định lượng sự ổn định biên độ mùa vụ giữa mô hình cộng gộp và mô hình nhân logarit trên `VNINDEX` và `SP500`.
  3. **Trong `data_access.py`**:
     - Bổ sung các phương thức truy vấn nhanh kết quả đã lưu trong DuckDB (`fetch_decomposition(indicator_key, start_date, end_date)` và `fetch_chow_tests(indicator_key)`) phục vụ trực tiếp cho tầng API đồ thị động.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy kiểm tra import và thử nghiệm `robust_stl` & `robust_stl_log` trên chuỗi `VNINDEX` và `OIL_WTI` (bao gồm phiên `2020-04-20`) không phát sinh `NaN`/`±inf`, sai số tái dựng $\le 10^{-12}$.

---

### 🔹 Commit 2: Nâng cấp `visualizations.py` & Cung cấp API Trả về Trực tiếp `plotly.graph_objects.Figure` từ DuckDB cho Phần 8
- **Commit Message:**
  ```text
  feat(p04): nang cap visualizations va cung cap api tra ve truc tiep plotly figure tu duckdb cho phan 8
  ```
- **Các tệp thay đổi:**
  - [`src/04_decomposition/visualizations.py`](src/04_decomposition/visualizations.py)
  - [`src/04_decomposition/__init__.py`](src/04_decomposition/__init__.py)
- **Nội dung công việc chi tiết:**
  1. **Nâng cấp chất lượng thị giác của 4 hàm dựng biểu đồ Plotly (`visualizations.py`) theo nguyên lý Claus Wilke & Edward Tufte**:
     - `plot_stl_4panel(df, indicator_key, template="plotly_white")`: Biểu đồ 4 tầng (Observed, Trend, Seasonal, Residual) liên kết trục thời gian (`shared_xaxes=True`), bổ sung đường tham chiếu 0 cho thành phần Seasonal & Residual và hiển thị rõ chuỗi `seasonally_adjusted`.
     - `plot_seasonal_subseries(df, indicator_key, period, template="plotly_white")`: Kỹ thuật **Small Multiples** chia 12 khung nhìn con từ Tháng 1 $\to$ Tháng 12 kèm đường trung bình ngang (Mean line) của từng tháng để nhận diện ngay tháng cao điểm/thấp điểm mùa vụ.
     - `plot_cycle_plot(df, indicator_key, period, template="plotly_white")`: Biểu đồ chu kỳ mùa vụ qua các năm kèm dải phân vị/trung bình lịch sử.
     - `plot_trend_events(df, indicator_key, events_df, chow_results, template="plotly_white")`: Biểu đồ xu thế LOESS kết hợp vạch dọc đánh dấu 3 sự kiện lịch sử (`EVT_COVID19_CRASH`, `EVT_FED_RATE_HIKE_2022`, `EVT_VN_BOND_CRUNCH_2022`) và hộp chú thích kết quả kiểm định Chow ($F$-stat, $p$-value, mức ý nghĩa).
  2. **Bổ sung bộ API dịch vụ trả về trực tiếp `plotly.graph_objects.Figure` từ DuckDB cho Phần 8 (Dual-Mode Dashboard)**:
     - `build_p4_figure_from_duckdb(indicator_key: str, chart_type: str = "stl_4panel", db_path: Path | str | None = None, start_date: str | None = None, end_date: str | None = None, dark_mode: bool = False) -> go.Figure`:
       - Đọc trực tiếp bảng `fact_decomposition`, `fact_chow_test` và `dim_events` từ DuckDB Gold.
       - Hỗ trợ lọc động theo khoảng thời gian `(start_date, end_date)` từ Sidebar của Streamlit và tự động chuyển đổi bảng màu theo chế độ `dark_mode` (`plotly_dark` vs `plotly_white`).
       - Hỗ trợ đầy đủ 4 loại biểu đồ: `"stl_4panel"`, `"seasonal_subseries"`, `"cycle_plot"`, `"trend_events"`.
     - `get_all_p4_figures_for_dashboard(indicator_key: str, ...) -> dict[str, go.Figure]`: Trả về trọn bộ 4 đối tượng `go.Figure` cho Tab 2 của Phần 8 mà không cần đọc qua `iframe` HTML.
  3. **Bổ sung hàm xuất biểu đồ tĩnh học thuật 300 DPI (`export_static_publication_figures`)**:
     - Sử dụng Matplotlib/Seaborn xuất 3 biểu đồ tĩnh chuẩn **300 DPI** vào `deliverables/figures/04_decomposition/`:
       - `p4_stl_4panel_vnindex.png`: Phân rã 4 tầng Robust STL & chuỗi khử mùa vụ của `VNINDEX`.
       - `p4_seasonal_subseries_vn_cpi.png`: Biểu đồ Small Multiples 12 tháng của lạm phát Việt Nam `VN_CPI`.
       - `p4_chow_structural_breaks_summary.png`: Biểu đồ tổng hợp thống kê $F$-stat và $-\log_{10}(p\text{-value})$ của kiểm định Chow cho 11 chỉ số qua 3 sự kiện lớn.
  4. **Xuất khẩu API sạch qua `src/04_decomposition/__init__.py`**:
     - Export `robust_stl`, `robust_stl_log`, `chow_test`, `build_p4_figure_from_duckdb`, `get_all_p4_figures_for_dashboard` để Phần 5 và Phần 8 import trực tiếp.
- **Tiêu chí nghiệm thu (Verification):**
  - Gọi `build_p4_figure_from_duckdb("VNINDEX", "stl_4panel")` trả về đối tượng `plotly.graph_objects.Figure` hợp lệ.

---

### 🔹 Commit 3: Cập nhật Pipeline `main.py` Hỗ trợ Đa khung Chu kỳ, 11 Chỉ số & Xuất Báo cáo Tự động
- **Commit Message:**
  ```text
  feat(p04): cap nhat pipeline main ho tro 11 chi so, xuat 44 bieu do html va anh tinh 300 dpi
  ```
- **Các tệp thay đổi:**
  - [`src/04_decomposition/main.py`](src/04_decomposition/main.py)
- **Nội dung công việc chi tiết:**
  1. **Mở rộng `choose_period(indicator_key, frequency, mode="annual")` trong `main.py`**:
     - Chuỗi Tháng (`frequency == "monthly"`): trả về `12`.
     - Chuỗi Ngày (`frequency == "daily"`): mặc định trả về `252` (chu kỳ năm giao dịch chuẩn cho bảng `fact_decomposition`), đồng thời hỗ trợ `mode="monthly_trading"` trả về `21` (chu kỳ tháng giao dịch) khi phân tích đa khung thời gian.
  2. **Tích hợp tính toán song song Additive STL và Log-Multiplicative STL trong `main.py`**:
     - Lưu kết quả phân rã chuẩn của toàn bộ **11 chỉ số** vào bảng `fact_decomposition` (15.762 dòng) và kết quả kiểm định Chow AR(1) vào bảng `fact_chow_test` (28 dòng).
     - Tính thêm các chỉ số chẩn đoán so sánh mô hình Cộng gộp vs Nhân Logarit (`Log-STL Seasonality Ratio`) đưa vào báo cáo triển khai.
  3. **Cập nhật `build_markdown_report` và `build_latex_chapter`**:
     - Cập nhật độ phủ lên **11/11 chỉ số kỳ vọng (`COMPLETE`)**.
     - Bổ sung mục phân tích chuyên sâu về:
       1. Lý do sử dụng phân rã trên không gian logarit $\ln(Y_t) = T_t + S_t + I_t$ và công thức khử mùa vụ $\text{seasonally\_adjusted} = \exp(\text{log\_value} - S_t)$ cho các chuỗi tăng trưởng lũy thừa (`VNINDEX`, `SP500`).
       2. Phân tích kết quả kiểm định điểm gãy cấu trúc Chow test trên 3 chỉ số mới của Việt Nam (`USDVND`, `VN_CPI`, `VN_RATE`), nổi bật là cú sốc tỷ giá `USDVND` tại sự kiện Fed tăng lãi suất 2022 (`EVT_FED_RATE_HIKE_2022`, $p < 0.001$) và khủng hoảng trái phiếu nội địa (`EVT_VN_BOND_CRUNCH_2022`, $p < 0.0001$).
     - Đảm bảo toàn bộ quá trình ghi tệp HTML, Markdown và LaTeX hoàn toàn **tất định (deterministic)** để vượt qua kiểm thử băm `test_p4_idempotency_hash.py`.
- **Tiêu chí nghiệm thu (Verification):**
  - Kiểm tra cú pháp và logic của `src/04_decomposition/main.py` hoạt động trơn tru, không phát sinh cảnh báo.

---

### 🔹 Commit 4: Thực thi Pipeline Phần 4, Cập nhật DuckDB Gold (11 Chỉ số) & Sinh Bộ 44 HTML + 3 Ảnh 300 DPI
- **Commit Message:**
  ```text
  feat(p04): thuc thi pipeline phan 4 cap nhat bang fact_decomposition va fact_chow_test trong duckdb
  ```
- **Các tệp thay đổi:**
  - [`data/03_gold/financial_macro.duckdb`](data/03_gold/financial_macro.duckdb) *(cập nhật bảng `fact_decomposition` và `fact_chow_test`)*
  - [`deliverables/figures/04_decomposition/`](deliverables/figures/04_decomposition/) *(11 thư mục chỉ số × 4 file HTML = 44 file HTML + `plotly.min.js` + 3 ảnh PNG 300 DPI)*
  - [`deliverables/docs/04_p04/04_decomposition_implementation_report.md`](deliverables/docs/04_p04/04_decomposition_implementation_report.md)
  - [`deliverables/chapters/04_decomposition.tex`](deliverables/chapters/04_decomposition.tex)
- **Nội dung công việc chi tiết:**
  1. Chạy `py -3.12 src/04_decomposition/main.py` để:
     - Nạp đủ **15.762 bản ghi** phân rã của 11 chỉ số vào bảng `fact_decomposition` trong `financial_macro.duckdb` (`VNINDEX`: 2.499, `SP500`: 2.515, `OIL_WTI`: 2.513, `US10Y`: 2.514, `DXY`: 2.514, `USDVND`: 2.607, `CPI`: 120, `FEDFUNDS`: 120, `INDPRO`: 120, `VN_CPI`: 120, `VN_RATE`: 120).
     - Nạp đủ **28 bản ghi** kiểm định điểm gãy cấu trúc vào bảng `fact_chow_test` (6 chỉ số Ngày × 3 sự kiện = 18 bản ghi; 5 chỉ số Tháng × 2 sự kiện = 10 bản ghi).
     - Sinh thêm 3 thư mục biểu đồ tương tác mới `USDVND/`, `VN_CPI/`, `VN_RATE/` (nâng tổng số từ 32 lên **44 tệp HTML** tương tác ngoại tuyến).
     - Sinh 3 biểu đồ tĩnh chuẩn **300 DPI** (`p4_stl_4panel_vnindex.png`, `p4_seasonal_subseries_vn_cpi.png`, `p4_chow_structural_breaks_summary.png`).
  2. Kiểm chứng toàn bộ 15.762 dòng của `fact_decomposition` và 28 dòng của `fact_chow_test` vượt qua 100% hợp đồng `DecompositionSchema` và `ChowTestSchema` (`strict=True`) của Phần 2.
- **Tiêu chí nghiệm thu (Verification):**
  - Truy vấn `loader.get_decomposition_series("USDVND")`, `loader.get_decomposition_series("VN_CPI")`, `loader.get_chow_test_results("USDVND")` trả về đầy đủ dữ liệu hợp lệ.

---

### 🔹 Commit 5: Mở rộng Bộ Unit Tests Phần 4 & Đồng bộ Kiểm thử Hợp đồng Dữ liệu Phần 2
- **Commit Message:**
  ```text
  test(p04): mo rong unit test phan 4 cho 11 chi so, log stl, plotly api va dong bo test governance
  ```
- **Các tệp thay đổi:**
  - [`tests/test_decomposition.py`](tests/test_decomposition.py)
  - [`tests/test_chow_test.py`](tests/test_chow_test.py)
  - [`tests/test_decomposition_integration.py`](tests/test_decomposition_integration.py)
  - [`tests/test_p4_idempotency_hash.py`](tests/test_p4_idempotency_hash.py)
  - [`tests/test_data_governance.py`](tests/test_data_governance.py)
- **Nội dung công việc chi tiết:**
  1. **Trong `tests/test_decomposition.py`**:
     - Bổ sung `test_robust_stl_log_multiplicative_seasonally_adjusted`: Kiểm chứng phân rã trên không gian logarit $\ln(Y_t) = T_t + S_t + I_t$ và công thức $\text{seasonally\_adjusted} = \exp(\text{log\_value} - S_t)$ khử chính xác biên độ mùa vụ nhân mà không bị phóng đại theo xu thế cấp số nhân.
     - Bổ sung `test_choose_period_multi_temporal`: Kiểm tra logic phân định chu kỳ `period=12` (Monthly), `period=252` (Daily annual) và `period=21` (Daily monthly trading).
  2. **Trong `tests/test_decomposition_integration.py`**:
     - Mở rộng kiểm tra độ phủ đủ **11 chỉ số** (`len(summary["processed_indicators"]) == 11`, `summary["decomposition_rows"] == 15762`, `summary["chow_rows"] == 28`).
     - Kiểm tra sự tồn tại của đủ **44 tệp HTML** (11 thư mục chỉ số × 4 biểu đồ) và 3 biểu đồ tĩnh 300 DPI.
     - Bổ sung `test_p4_plotly_figure_api_from_duckdb`: Kiểm tra hàm `build_p4_figure_from_duckdb` và `get_all_p4_figures_for_dashboard` trả về đúng đối tượng `plotly.graph_objects.Figure` trực tiếp từ DuckDB với bộ lọc `start_date`, `end_date` và `dark_mode`.
  3. **Trong `tests/test_data_governance.py`**:
     - Cập nhật `test_decomposition_and_chow_schemas` (dòng 267, 272) đồng bộ với quy mô 11 chỉ số mới: `assert len(df_decomp) == 15762` và `assert len(df_chow) == 28`, đồng thời kiểm tra đủ 11 chỉ số trong `df_decomp["indicator_key"].unique()`.
- **Tiêu chí nghiệm thu (Verification):**
  - Chạy `py -3.12 -m pytest tests/test_decomposition.py tests/test_chow_test.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py -v` đạt **100% PASSED**.
  - Chạy kiểm thử liên thông toàn bộ Phần 1 + Phần 2 + Phần 3 + Phần 4 đạt **100% PASSED**.

---

### 🔹 Commit 6: Cập nhật Tài liệu Bàn giao P04 (`README.md`) & Báo cáo LaTeX (`BaoCao.tex`)
- **Commit Message:**
  ```text
  docs(p04): cap nhat tai lieu ban giao p04, bao cao trien khai va chuong 4 bao cao latex
  ```
- **Các tệp thay đổi:**
  - [`deliverables/docs/04_p04/README.md`](deliverables/docs/04_p04/README.md)
  - [`deliverables/chapters/04_decomposition.tex`](deliverables/chapters/04_decomposition.tex)
  - [`BaoCao.tex`](BaoCao.tex)
- **Nội dung công việc chi tiết:**
  1. Cập nhật [`deliverables/docs/04_p04/README.md`](deliverables/docs/04_p04/README.md):
     - Cập nhật quy mô sản phẩm bàn giao lên **11 chỉ số**: bảng `fact_decomposition` (**15.762 dòng**), bảng `fact_chow_test` (**28 bản ghi**), bộ **44 biểu đồ HTML tương tác** + 3 biểu đồ PNG 300 DPI.
     - Cập nhật mục *Hướng dẫn tiêu thụ nhanh cho Thành viên 8 (Web Dashboard)*: Hướng dẫn gọi trực tiếp API `build_p4_figure_from_duckdb()` để render `st.plotly_chart(fig)` đồng bộ với bộ lọc thời gian Sidebar và Dark/Light mode thay vì dùng `components.html` (`iframe`).
     - Bổ sung thuyết minh công thức khử mùa vụ trên thang logarit $\text{seasonally\_adjusted} = \exp(\text{log\_value} - \text{seasonal\_component})$.
  2. Cập nhật [`BaoCao.tex`](BaoCao.tex) (Mục Hồ sơ chuyên đề Phần 4 & Chương 4):
     - Đồng bộ số liệu từ 8 chỉ số (12.914 dòng, 21 kết quả Chow) lên **11 chỉ số (15.762 dòng phân rã, 28 kết quả Chow, 44 biểu đồ HTML)**.
     - Nhúng các biểu đồ tĩnh 300 DPI và bảng kết quả của 11 chỉ số vào Chương 4.
- **Tiêu chí nghiệm thu (Verification):**
  - Biên dịch `BaoCao.tex` thành công và toàn bộ bộ kiểm thử tự động đạt 100% pass.

---

## 4. BẢNG TỔNG HỢP LỘ TRÌNH THỰC THI NHANH

| Thứ tự | Mã Commit (Tiếng Việt Không Dấu) | Tệp tác động chính | Lệnh kiểm tra nhanh (Verification Command) |
|:---:|:---|:---|:---|
| **1** | `feat(p04): mo rong cau hinh 11 chi so va bo sung phan ra robust stl tren khong gian logarit` | `config_p4.py`, `decomposition.py`, `data_access.py` | `py -3.12 -m pytest tests/test_decomposition.py -v` |
| **2** | `feat(p04): nang cap visualizations va cung cap api tra ve truc tiep plotly figure tu duckdb cho phan 8` | `visualizations.py`, `__init__.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/04_decomposition'); import visualizations"` |
| **3** | `feat(p04): cap nhat pipeline main ho tro 11 chi so, xuat 44 bieu do html va anh tinh 300 dpi` | `src/04_decomposition/main.py` | `py -3.12 src/04_decomposition/main.py` |
| **4** | `feat(p04): thuc thi pipeline phan 4 cap nhat bang fact_decomposition va fact_chow_test trong duckdb` | `data/03_gold/financial_macro.duckdb`, `deliverables/figures/04_decomposition/` | `py -3.12 src/04_decomposition/main.py` |
| **5** | `test(p04): mo rong unit test phan 4 cho 11 chi so, log stl, plotly api va dong bo test governance` | `tests/test_decomposition*.py`, `tests/test_data_governance.py` | `py -3.12 -m pytest tests/test_decomposition.py tests/test_chow_test.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py -v` |
| **6** | `docs(p04): cap nhat tai lieu ban giao p04, bao cao trien khai va chuong 4 bao cao latex` | `deliverables/docs/04_p04/README.md`, `deliverables/chapters/04_decomposition.tex`, `BaoCao.tex` | `py -3.12 -m pytest -v` |
