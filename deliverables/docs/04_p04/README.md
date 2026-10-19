# Hướng dẫn bàn giao và tiêu thụ dữ liệu — Phần 4

**Chuyên đề:** Robust STL, đối chứng tham số, kiểm định Chow AR(1) và trực quan mùa vụ.

**Phụ trách:** Nguyễn Minh Tuấn — MSSV 20232356.

**Phạm vi:** phân tích mô tả lịch sử; kết quả dự báo hoặc nhân quả không nằm trong hợp đồng này.

## 1. Danh mục sản phẩm bàn giao (Deliverables)

| Sản phẩm | Vị trí và nội dung |
| --- | --- |
| Phân rã lưu trong Gold | `fact_decomposition`: snapshot đã đối chiếu có 12.914 dòng, 8 chỉ số |
| Kiểm định lưu trong Gold | `fact_chow_test`: 21 kết quả AR(1), 7 kết quả có p < 0,05 và 5 có p < 0,01, chưa hiệu chỉnh đa kiểm định |
| HTML ngoại tuyến | `deliverables/figures/04_decomposition/`: 4 HTML/chỉ số, tổng 32; kèm `plotly.min.js` dùng chung |
| Ảnh cho bản in | Thư mục `report/` bên trong vùng hình Phần 4: 4 PNG 300 DPI về VNINDEX, CPI và ma trận p-value |
| Chương học thuật | `deliverables/chapters/04_decomposition.tex`, được `BaoCao.tex` input |
| Báo cáo kỹ thuật | [04_decomposition_implementation_report.md](04_decomposition_implementation_report.md) |
| Bằng chứng snapshot | [report_evidence.json](report_evidence.json): SHA-256 Gold, độ phủ, khoảng ngày và chỉ số tái tính; không phải chứng chỉ snapshot của nhóm |

Số dòng trên mô tả snapshot đã kiểm tra, không phải hằng số phải ép đạt trên mọi dữ liệu.
Bộ Gold được phân phối riêng theo hướng dẫn của nhóm trưởng, không commit vào Git.
Mã nguồn mới nhất không tự bao gồm bộ dữ liệu; không cào lại hoặc làm sạch lại để viết báo cáo.

Bốn HTML của mỗi chỉ số:

- `stl_4panel.html`: mức, xu thế, mùa vụ và phần dư, chung trục thời gian.
- `seasonal_subseries.html`: 12 ô tháng theo năm; chuỗi ngày tổng hợp trung bình mùa vụ theo năm–tháng.
- `cycle_plot.html`: mỗi đường một năm, trục ngang là tháng; **chưa có dải tin cậy**.
- `trend_events.html`: mức, xu thế, mốc ứng viên sự kiện và p-value khi có; **chưa có liên kết lọc giữa bốn HTML**.

## 2. Hướng dẫn tiêu thụ nhanh (Quick Consumption Code)

### Đọc kết quả qua SDK — Phần 5, 7 và 8

Chạy từ thư mục gốc dự án sau khi có Gold:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path("src/01_data_engineering").resolve()))
from data_loader import DataLoader

with DataLoader() as loader:
    decomp = loader.get_decomposition_series("VNINDEX", start="2020-01-01")
    chow = loader.get_chow_test_results("VNINDEX")
    events = loader.query("SELECT * FROM dim_events ORDER BY event_date")

print(decomp[["date", "observed", "trend_component", "seasonally_adjusted"]].head())
print(chow[["event_key", "target", "p_value", "n_before", "n_after"]])
```

`get_decomposition_series(indicator_key=None)` đọc mọi chỉ số; tham số `start`/`end`
lọc ngày. `get_chow_test_results` hỗ trợ `indicator_key` và `event_key`.

- **Phần 5:** seasonally_adjusted toàn mẫu là sản phẩm mô tả, không đưa thẳng vào train/test. Fit lại biến đổi trên tập huấn luyện và kiểm định tính dừng theo Phần 3; bỏ mùa vụ không đồng nghĩa I(0).
- **Phần 7:** dùng mốc như ứng viên xây dựng kịch bản; Chow không ước lượng tác động nhân quả hay độ lớn cú sốc.
- **Phần 8:** hiển thị biến mục tiêu, p-value, số mẫu và lý do ô thiếu; không thay ô thiếu bằng “không gãy”.

### Nhúng HTML ngoại tuyến vào Streamlit

Mở file bằng trình duyệt cần giữ nguyên cấu trúc thư mục và runtime cha.
Khi nhúng bằng `components.html`, đường dẫn `../plotly.min.js` trong iframe
không tự trỏ đến filesystem. Ví dụ dưới chèn runtime cục bộ vào nội dung nhúng:

```python
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

@st.cache_data
def read_decomposition_html(indicator):
    allowed = {"VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"}
    if indicator not in allowed:
        raise ValueError("Unknown indicator")
    root = Path("deliverables/figures/04_decomposition")
    html = (root / indicator / "stl_4panel.html").read_text(encoding="utf-8")
    runtime = (root / "plotly.min.js").read_text(encoding="utf-8")
    return html.replace('<script src="../plotly.min.js"></script>', "<script>" + runtime + "</script>")

components.html(read_decomposition_html("VNINDEX"), height=1050, scrolling=True)
```

Ví dụ dùng working directory là gốc dự án; khi triển khai nơi khác, tính đường
dẫn từ root ứng dụng. Xóa cache hoặc đổi khóa cache khi cập nhật artifact.

## 3. Quy cách lược đồ và ràng buộc dữ liệu (Data Contract & Notes)

### Bảng `fact_decomposition`

| Nhóm trường | Kiểu / ý nghĩa |
| --- | --- |
| `date_key` | `DATE`, ngày thực tế; SDK trả tên `date` |
| `indicator_key`, `frequency`, `method` | `VARCHAR`; `daily`/`monthly`, phương pháp `STL` |
| `period`, `robust` | `INTEGER`, `BOOLEAN`; hiện tại 252 hoặc 12, robust=True |
| `observed` | `DOUBLE`, mức gốc |
| `trend_component`, `seasonal_component`, `residual_component` | `DOUBLE`, cùng đơn vị observed |
| `seasonally_adjusted`, `reconstruction_error` | `DOUBLE`; `observed-seasonal` và `observed-(trend+seasonal+residual)` |

Khóa chính: `(date_key, indicator_key, frequency, period, method, robust)`.
Không nối trực tiếp `DATE` của bảng này với mã ngày `INTEGER` trong `fact_timeseries`.
Các thành phần không mặc nhiên độc lập; phần dư không mặc nhiên nhiễu trắng.

### Bảng `fact_chow_test`

| Nhóm trường | Kiểu / ý nghĩa |
| --- | --- |
| `indicator_key`, `event_key` | `VARCHAR`; event_key là metadata, không phải khóa chính |
| `event_date` | `DATE`, mốc ứng viên xác định trước |
| `target`, `model` | `VARCHAR`; lợi suất theo tần suất, log_return hoặc fallback raw_value; model `AR(1)` |
| `f_stat`, `p_value` | `DOUBLE`, kiểm định hệ số theo mô hình |
| `df1`, `df2`, `n_before`, `n_after` | `INTEGER`; bậc tự do, số cặp sau xử lý lag/missing |
| `significant_05`, `significant_01` | `BOOLEAN`, so p-value chưa hiệu chỉnh với hai ngưỡng |

Khóa chính: `(indicator_key, event_date, target, model)`.
Tập trước dùng ngày `< event_date`, tập sau dùng ngày `>= event_date`.
Tối thiểu 30 cặp mỗi phía; ba chuỗi tháng không đủ đoạn sau 06/10/2022 nên tổng
hiện tại là 21, không phải 24. Code ưu tiên cột `daily_return` có hơn 50 giá trị
không thiếu, rồi `log_return`; nhãn `monthly_return` thể hiện tần suất tháng.
Không mô tả nhãn này thành sai phân lãi suất hoặc mặc định mọi biến đã qua ADF/KPSS.

### Diễn giải và toàn vẹn

- Max reconstruction error khoảng `9.095e-13` đo toàn vẹn số học. Không so trực tiếp với RMSE baseline để tuyên bố STL dự báo vượt trội.
- Có 7/21 kết quả p < 0,05; không phải mọi chỉ số quốc tế đều gãy ở mọi mốc. CPI–Covid có p khoảng 0,0154, không phải p < 0,01.
- VNINDEX chưa bác bỏ H0 ở ba mốc; chưa đủ bằng chứng kết luận phản ứng trễ hoặc không bị tác động.
- Chưa hiệu chỉnh đa kiểm định, phương sai thay đổi hoặc tự tìm ngày gãy. P-value không phải độ lớn tác động kinh tế.
- Các thành phần STL toàn mẫu, kể cả seasonally_adjusted, có thể mang thông tin tương lai khi dùng cho dự báo.
- Pipeline thay các dòng STL và AR(1) trong một transaction; file được ghi riêng. Transaction Gold không bảo đảm tính nguyên tử toàn bộ thư mục artifact.
- Giữ ngoại lai được upstream chấp nhận; không tự sửa snapshot, schema Phần 1/2 hay nguồn sự kiện.

## 4. Tài liệu nghiên cứu chi tiết (Deep-Dive References)

Chương LaTeX có lý thuyết, bốn hình với chú giải, kết quả theo chỉ số, nguyên lý
thị giác, giới hạn và đúng 5 câu hỏi vấn đáp. Sửa nội dung tại
`src/04_decomposition/report_chapter.tex` rồi tái tạo, tránh sửa riêng file sinh ra.

```bash
# Read persisted Gold; write figures, chapter, Markdown and evidence only.
python src/04_decomposition/export_report.py

# Optional: use an existing snapshot elsewhere, read-only.
python src/04_decomposition/export_report.py --database path/to/financial_macro.duckdb

# Existing pipeline: recompute only when analytical refresh is needed.
python src/04_decomposition/main.py

# Existing Phase 4 tests, including integration/idempotency.
python -m pytest tests/test_decomposition.py tests/test_chow_test.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py -q

# Report-specific validation, including read-only export.
python -m pytest tests/test_decomposition_report.py -q
```

Không dùng `--all` như một hợp đồng CLI được hỗ trợ; entrypoint hiện gọi `main()`
trực tiếp. Thống kê test phải lấy từ log, ghi cả pass/skip. PNG là workflow
Matplotlib riêng, không khôi phục Kaleido.

Nguồn phương pháp: [Statsmodels STL](https://www.statsmodels.org/stable/generated/statsmodels.tsa.seasonal.STL.html),
[Robust Fitting](https://www.statsmodels.org/stable/examples/notebooks/generated/stl_decomposition.html),
[Chow statistic — Stata](https://www.stata.com/support/faqs/statistics/computing-chow-statistic/),
[Small Multiples — Wilke](https://clauswilke.com/dataviz/multi-panel-figures.html).
