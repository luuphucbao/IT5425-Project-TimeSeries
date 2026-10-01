# Chính sách biến đổi dữ liệu Phần 3

Tài liệu này quy định dữ liệu đầu vào và phép biến đổi dự kiến cho bộ dữ liệu
giai đoạn 2015–2024. Đầu vào là các chuỗi Silver/Gold đã được Phần 1 và Phần 2
chuẩn hóa, kiểm tra. Dữ liệu thị trường hằng ngày và dữ liệu kinh tế vĩ mô hằng
tháng giữ nguyên tần suất gốc.

| Chỉ số | Tần suất | Cột nguồn | Phép biến đổi dự kiến | Lý do / trạng thái |
| --- | --- | --- | --- | --- |
| `VNINDEX` | Hằng ngày | `close` | `log_diff_value` | Lấy sai phân log của chỉ số dương; cùng ý nghĩa với `log_return` của Phần 1. |
| `SP500` | Hằng ngày | `close` | `log_diff_value` | Lấy sai phân log của chỉ số dương; cùng ý nghĩa với `log_return` của Phần 1. |
| `OIL_WTI` | Hằng ngày | `close` | `log_diff_value` | Lấy sai phân log của giá dương sau làm sạch; cùng ý nghĩa với `log_return` của Phần 1. |
| `US10Y` | Hằng ngày | `close` | `diff_value` | Đo thay đổi lợi suất theo điểm phần trăm, giữ nguyên cách diễn giải của lãi suất. |
| `DXY` | Hằng ngày | `close` | `log_diff_value` | Lấy sai phân log của chỉ số tiền tệ dương; cùng ý nghĩa với `log_return` của Phần 1. |
| `CPI` | Hằng tháng | `cpi` | `log_diff2_value` | Trên mẫu hiện tại, sai phân log bậc một không đạt cả hai kiểm định; sai phân log bậc hai đạt. |
| `FEDFUNDS` | Hằng tháng | `fedfunds` | `diff_value` | Đo thay đổi lãi suất theo điểm phần trăm; kết quả ADF/KPSS hiện chưa kết luận được ở mức 5%, không khẳng định chuỗi đã đạt I(0). |
| `INDPRO` | Hằng tháng | `indpro` | `log_diff_value` | Lấy sai phân log của chỉ số sản xuất dương; đạt cả hai kiểm định trên mẫu hiện tại. |

## Định nghĩa

- `log_value = ln(raw_value)` với các quan sát dương; nếu giá trị không dương thì
  `log_value` là giá trị khuyết (`NULL`).
- `diff_value = raw_value_t - raw_value_(t-1)`, tính theo đơn vị gốc của chỉ số.
- `log_diff_value = ln(raw_value_t) - ln(raw_value_(t-1))`.
- `diff2_value` và `log_diff2_value` lần lượt là sai phân bậc hai của chuỗi sai
  phân bậc một tương ứng.
- `log_diff_value` bằng `log_return` khi dùng cùng các quan sát nguồn dương và
  cùng tần suất. `diff_value` không đồng nghĩa với `log_return`.

## Xử lý và lưu trữ dữ liệu

- Sắp xếp từng chuỗi theo ngày trước khi tính biến đổi; giữ riêng dữ liệu hằng
  ngày và hằng tháng, không điền giá trị tương lai.
- Giá trị khuyết đầu tiên do phép sai phân là bình thường: giữ `NULL` trong dữ
  liệu lưu trữ và chỉ loại khỏi mẫu khi chạy kiểm định thống kê.
- Phần 1 đã lưu `log_value` và `log_return` trong `fact_timeseries`. Phần 3 giữ
  nguyên các trường này, bổ sung `diff_value` và lưu chuỗi biến đổi được chọn,
  đã xác nhận dừng I(0), vào cột `stationary_value` của `fact_timeseries`.
- Lưu kết quả ADF/KPSS và phép biến đổi đã chọn theo từng chỉ số trong bảng chẩn
  đoán riêng `p3_stationarity_diagnostics`. Chỉ dùng `stationary_value` cho các
  chuỗi đã được xác nhận đạt I(0); kết quả chưa rõ phải được ghi nhận, không tự
  xem là dừng.
- Các lựa chọn biến đổi trong bảng trên phụ thuộc vào bộ dữ liệu hiện tại; cần
  kiểm định lại nếu thay đổi khoảng thời gian hoặc dữ liệu nguồn.
