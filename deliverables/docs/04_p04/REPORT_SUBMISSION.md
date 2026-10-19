# Ghi chú nộp lại báo cáo Phần 4

Ngày đối chiếu: 19/10/2026. Tác giả chuyên đề: Nguyễn Minh Tuấn, MSSV 20232356.

## Phạm vi và cơ sở soạn thảo

- Bản code gốc: GitHub `main`, commit `972d026` (chuẩn hóa `deliverables/`),
  sau commit `e3ed33d` tích hợp Phần 4. Nhánh soạn thảo: `feature/p04-report-expansion`.
- Đối chiếu README chung, báo cáo Phần 1/2/3/6 trong `BaoCao.tex`, mã nguồn
  Phần 4, SDK, test và hai tệp người dùng bổ sung ở thư mục cũ:
  `huong_dan_IT5425.txt`, `kich_ban_thuyet_trinh_tien_do.txt`.
- Số liệu/hình được đối chiếu từ Gold cục bộ của phiên làm việc trước, không
  tải lại dữ liệu qua mạng. Đây chưa phải xác nhận hash trùng bộ `data.zip`
  mới nhất do nhóm trưởng phân phối. Hash và khoảng ngày ghi trong
  `report_evidence.json` để có thể kiểm tra lại.
- Không thay đổi thuật toán STL, baseline hoặc Chow, cũng không sửa code Phần 1/2/3/6.
  Sửa `main.py` chỉ ở lớp định dạng/sinh báo cáo.

## Nội dung đã bổ sung

Chương mới có hồ sơ chuyên đề; vị trí trong Lakehouse; hợp đồng đầu vào;
Robust STL, baseline và Chow AR(1); kiến trúc module/khóa bảng; kết quả có
diễn giải; bốn PNG 300 DPI; nguyên lý thị giác; kiểm thử; hướng dẫn tái tạo;
giới hạn và đúng năm câu hỏi–trả lời vấn đáp. Giữ nguyên tích hợp `\input`
trong `BaoCao.tex`, không chỉnh các chương còn lại.

Các phát biểu được chỉnh lại theo bằng chứng:

- Sai số tái dựng gần 0 là kiểm tra toàn vẹn, không chứng minh STL dự báo thắng baseline.
- VNINDEX chưa bác bỏ H0, không đủ cơ sở kết luận phản ứng trễ.
- CPI–Covid có p khoảng 0,0154: đạt ngưỡng 5%, không đạt 1%.
- 21 kiểm định gồm 7 kết quả p < 0,05 và 5 p < 0,01, chưa hiệu chỉnh đa kiểm định.
- Ba chuỗi tháng thiếu kiểm định tại mốc trái phiếu 2022 vì phân đoạn sau chỉ có
  26 tháng, thấp hơn ngưỡng 30; ô NA khác kết luận không có ý nghĩa.
- Cycle plot hiện không có dải tin cậy; không gọi bốn HTML độc lập là Linked Views.
- Chuỗi hiệu chỉnh mùa vụ toàn mẫu vẫn có nguy cơ look-ahead trong dự báo.

## Bằng chứng kiểm tra

```text
python -m pytest tests/test_decomposition.py tests/test_chow_test.py tests/test_decomposition_integration.py tests/test_p4_idempotency_hash.py tests/test_decomposition_report.py -q
14 passed in 89.96s

python -m pytest tests/test_decomposition_report.py -q
3 passed in 8.85s
```

Bộ test hiện có được chạy với bản sao Gold trong thư mục `data/` bị Git bỏ qua
của checkout mới. Các test tích hợp có ghi lại hai bảng Phần 4 trên bản sao;
Gold gốc trong thư mục cũ không bị sửa. Lần xuất báo cáo cuối đọc Gold gốc,
đối chiếu chuỗi nguồn và xác nhận SHA-256 trước/sau không thay đổi.

Kiểm tra bổ sung: bốn hình đúng 300 DPI và đã xem trực tiếp; đủ năm câu hỏi
vấn đáp; không còn placeholder; môi trường LaTeX cân bằng; đường dẫn hình,
nhãn tham chiếu và khóa trích dẫn tồn tại. `git diff --check` không có lỗi
whitespace. HTML/runtime sinh lại trong test được đưa về phiên bản gốc để
tránh đưa thay đổi artifact không liên quan vào bản nộp.

**Biên dịch PDF:** công cụ LaTeX tích hợp hết thời gian chờ ở lượt đầu.
Lượt hai trả `compile-failed`; phần log trả về chứa nhiều cảnh báo thiếu ký tự
tiếng Việt trong font `t5-lmr10`/`t5-lmbx10` ở phần chung của `BaoCao.tex`
(trước khi tới Chương 5), chưa cung cấp một chẩn đoán lỗi nguồn Phần 4 xác định.
Chưa có bằng chứng PDF mới biên dịch thành công. `BaoCao.pdf` đang theo dõi
trong Git vẫn là bản cũ. Trước khi nộp PDF, biên dịch chính `BaoCao.tex` trong
môi trường TeX hoạt động, kiểm tra bố cục Chương 5 rồi mới cập nhật PDF.

## Lịch sử commit và cách sử dụng

Bản nộp được chia thành năm nhóm trên nhánh **`feature/p04-report-expansion`**
trong **`IT5425-Project-TimeSeries-latest`**. Mỗi commit có mô tả thay đổi và
hướng dẫn sử dụng trong phần body; thứ tự dưới đây cũng là thứ tự phụ thuộc.

| Nhóm | Tiêu đề commit | Nội dung và cách sử dụng |
| --- | --- | --- |
| 1 | `feat(p04): preserve detailed chapter in report generation` | `main.py`, `report_renderer.py`, `report_chapter.tex`: giữ nguyên API sinh chương, tách nội dung học thuật khỏi dữ liệu động. Khi sửa lời văn, sửa template thay vì file chương được sinh. |
| 2 | `feat(p04): export print report from read-only Gold results` | `export_report.py`: đọc Gold qua SDK, đối soát chuỗi nguồn, sinh hình/báo cáo/evidence và kiểm tra hash trước/sau. Chạy lệnh xuất báo cáo bên dưới sau khi có Gold. |
| 3 | `test(p04): verify report provenance and read-only export` | `test_decomposition_report.py`: kiểm tra Gold không bị sửa, số liệu động/ảnh/vấn đáp và từ chối dữ liệu lệch. Chạy pytest ở dưới. |
| 4 | `docs(p04): add expanded chapter and empirical print figures` | Chương LaTeX đã sinh, bốn PNG 300 DPI và `report_evidence.json`. Đọc Chương 5 qua `BaoCao.tex`; kiểm tra snapshot theo evidence. |
| 5 | `docs(p04): explain report usage and handoff contracts` | README bàn giao, báo cáo triển khai và hồ sơ này. Có ví dụ SDK/Streamlit, schema, lệnh tái tạo và giới hạn sử dụng. |

Các lệnh chạy từ gốc checkout mới:

```bash
# Xem nam commit moi va phan mo ta cach su dung trong tung commit.
git log --reverse --format=full 972d026..HEAD

# Tai tao chuong, hinh ban in va bao cao tu Gold co san; khong fit lai STL.
python src/04_decomposition/export_report.py

# Neu snapshot nam o thu muc khac, truyen duong dan thuc te.
python src/04_decomposition/export_report.py --database path/to/financial_macro.duckdb

# Kiem tra cong cu bao cao bang bo du lieu tong hop trong test.
python -m pytest tests/test_decomposition_report.py -q
```

Ba test báo cáo vừa được chạy lại trước khi commit; kết quả thực tế được ghi
trong log phiên làm việc. Bộ 14 test phía trên là lần kiểm chứng đầy đủ của
phiên soạn báo cáo, không phải một lần chạy lại mới trong thao tác commit.

Nhánh nhận bản nộp là `feature/p04-report-expansion`. Lệnh công bố hoặc cập
nhật nhánh trên GitHub để tạo PR là:

```bash
git push -u origin feature/p04-report-expansion
```

Không dùng `git add .` trong thư mục cũ vì còn nhiều thay đổi, bộ nhớ và skills.
Không đưa `data/`, file phụ LaTeX hoặc hai tệp bối cảnh cá nhân vào commit.

Khi nhóm cấp snapshot mới, chạy `export_report.py --database ...` để đối chiếu
lại. Công cụ từ chối nếu dữ liệu nguồn và phân rã đã lưu lệch nhau; không
âm thầm cào mạng hoặc thay số để khớp báo cáo.
