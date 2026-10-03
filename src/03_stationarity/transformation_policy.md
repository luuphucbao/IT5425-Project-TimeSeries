# Chính sách biến đổi dữ liệu và kiểm định tính dừng — Phần 3

## Mục tiêu

Phần 3 kiểm tra tính dừng của các chuỗi và chuẩn bị đầu vào phù hợp cho Phần 5.
Chuỗi có xu thế trôi dạt có thể tạo ra tương quan và hồi quy giả mạo; vì vậy không
được đưa mức dữ liệu không dừng vào mô hình VAR như thể nó đã dừng. Không áp dụng
mọi phép biến đổi một cách máy móc: mỗi chuỗi được kiểm định, biến đổi khi cần,
rồi kiểm định lại.

Đầu vào là dữ liệu Silver/Gold đã được Phần 1 và Phần 2 xử lý/kiểm tra. Lấy dữ
liệu qua `DataLoader` trong context manager. Giữ nguyên tần suất gốc: chuỗi thị
trường hằng ngày và chuỗi vĩ mô hằng tháng không được trộn lẫn khi tính biến đổi.

## Các phép biến đổi ứng viên

Bảng dưới đây là **chính sách/ứng viên ban đầu**, không phải khẳng định rằng mọi
chuỗi đã đạt I(0). Phải chạy lại ADF/KPSS trên đúng mẫu trước khi chốt kết luận.

| Chỉ số | Tần suất | Biến nguồn | Ứng viên biến đổi | Ghi chú |
| --- | --- | --- | --- | --- |
| `VNINDEX` | Hằng ngày | `raw_value` (`close`) | `log_diff_value` | Giá dương; phép này tương đương `log_return` nếu dùng cùng quan sát. |
| `SP500` | Hằng ngày | `raw_value` (`close`) | `log_diff_value` | Giá dương; phép này tương đương `log_return` nếu dùng cùng quan sát. |
| `OIL_WTI` | Hằng ngày | `raw_value` (`close`) | `log_diff_value` | Chỉ lấy log khi giá dương; phép này tương đương `log_return` nếu cùng quan sát. |
| `US10Y` | Hằng ngày | `raw_value` (`close`) | `diff_value` | Sai phân theo đơn vị gốc, tức thay đổi điểm phần trăm của lợi suất. |
| `DXY` | Hằng ngày | `raw_value` (`close`) | `log_diff_value` | Chỉ số dương; phép này tương đương `log_return` nếu dùng cùng quan sát. |
| `CPI` | Hằng tháng | `raw_value` (`cpi`) | `log_diff2_value` | Kết quả thăm dò trước đây gợi ý cần sai phân log bậc hai; cần kiểm định lại. |
| `FEDFUNDS` | Hằng tháng | `raw_value` (`fedfunds`) | `diff_value` | Kết quả thăm dò trước đây chưa kết luận được ở mức 5%; không xem là I(0) nếu chưa có bằng chứng mới. |
| `INDPRO` | Hằng tháng | `raw_value` (`indpro`) | `log_diff_value` | Chỉ lấy log khi giá trị dương; cần kiểm định lại trên mẫu hiện tại. |

Các lựa chọn cụ thể phụ thuộc vào khoảng thời gian, tần suất và dữ liệu nguồn. Nếu
ADF/KPSS không cho kết quả nhất quán, ghi trạng thái chưa kết luận; không ép chuỗi
đó thành đầu vào I(0) của Phần 5.

## Định nghĩa các cột

- `log_value = ln(raw_value)` với `raw_value > 0`; nếu giá trị không dương thì
  để `NULL`.
- `diff_value = raw_value_t - raw_value_(t-1)`. Đây là sai phân của **giá trị gốc**,
  giữ nguyên đơn vị gốc của chỉ số.
- `log_diff_value = log_value_t - log_value_(t-1)`. Với cùng các quan sát dương,
  phép này bằng `log_return` hiện có trong Fact.
- `diff2_value` và `log_diff2_value` là sai phân bậc hai của chuỗi sai phân bậc
  một tương ứng.
- `log_value` tự nó không đồng nghĩa với chuỗi dừng. Tương tự, tính sai phân không
  tự đảm bảo chuỗi đạt I(0); phải kiểm định kết quả.

Trong Fact hiện có `log_value` và `log_return`; pipeline Phần 3 cần bổ sung/cập
nhật `diff_value`. Để Phần 5 dùng thống nhất một cột, lưu phép biến đổi cuối cùng
đã được xác nhận dừng vào `stationary_value`, đồng thời ghi rõ phép biến đổi đã
chọn trong kết quả chẩn đoán. Giữ nguyên `raw_value` và các cột Phần 1; không ghi
đè dữ liệu gốc. Nếu chuỗi chưa được xác nhận I(0), không đánh dấu nó là chuỗi đạt.

## Kiểm định và chẩn đoán

- Dùng `statsmodels.tsa.stattools` cho `adfuller`, `kpss`, `acf` và `pacf`; không
  tự cài đặt lại các thuật toán kiểm định.
- ADF có giả thuyết gốc là chuỗi có nghiệm đơn vị (không dừng). KPSS có giả thuyết
  gốc là chuỗi dừng. Ở mức ý nghĩa `alpha = 0.05`, bằng chứng thuận chiều cho
  tính dừng là ADF bác bỏ nghiệm đơn vị (`p < alpha`) và KPSS không bác bỏ giả
  thuyết dừng (`p >= alpha`). Nếu kết quả mâu thuẫn, báo cáo là chưa kết luận.
- Vẽ ACF/PACF cho chuỗi ứng viên sau biến đổi, kèm dải tham chiếu xấp xỉ
  `±1.96 / sqrt(T)`, trong đó `T` là số quan sát hợp lệ của chuỗi đang vẽ. Dải
  này giúp đọc ý nghĩa các hệ số tự tương quan; nó không thay thế ADF/KPSS và
  không tự nó chứng minh tính dừng.
- Lưu kết quả kiểm định theo từng chỉ số, phép biến đổi, khoảng ngày, `T`, thống
  kê kiểm định, p-value và kết luận trong bảng chẩn đoán riêng
  `p3_stationarity_diagnostics`. Đây là kết quả cấp chuỗi, không phải một đại
  lượng riêng cho từng ngày trong Fact.

## Tính toán và bàn giao

- Trước khi tính sai phân, sắp xếp theo ngày **trong từng chỉ số**. Không tính
  sai phân nối tiếp giữa hai chỉ số khác nhau.
- Quan sát đầu tiên sau sai phân không có kỳ trước: giữ `NULL` trong dữ liệu;
  chỉ loại quan sát thiếu khỏi phép kiểm định/đồ thị khi cần.
- Không forward-fill giá trị biến đổi và không xóa cú sốc kinh tế thật chỉ vì nó
  là ngoại lai.
- Bàn giao cho Phần 5 chuỗi `stationary_value` đã qua kiểm định và thông tin
  chẩn đoán để xác định chính xác biến đổi được dùng. Nếu các chuỗi mức không
  dừng nhưng có khả năng đồng tích hợp, cần đánh giá quan hệ dài hạn trước khi
  quyết định chỉ dùng sai phân (ví dụ cân nhắc VECM theo phạm vi đề tài).

**Trạng thái:** đây là tài liệu chính sách; nó không tự chạy pipeline hay kiểm
định. Các nhận định thăm dò trong bảng cần được xác nhận lại bằng mã Phần 3 trước
khi báo cáo hoặc bàn giao chính thức.
