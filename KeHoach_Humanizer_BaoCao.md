# Kế Hoạch Chỉnh Sửa Văn Phong Báo Cáo (`BaoCao.tex`) Theo Chuẩn Humanizer

> **Tệp mục tiêu:** `IT5425-Project-TimeSeries/BaoCao.tex` (909 dòng — bao gồm **Trang bìa**, **Chương 1: Tổng quan & Hồ sơ đóng góp**, **Chương 2: Phần 1 — Kỹ thuật dữ liệu**, và **Chương 6: Phần 6 — Phân tích thị giác tương tác**).  
> *(Lưu ý phạm vi: Các Chương 2/Phần 2, 3, 4, 5, 7, 8 hiện được nhúng qua lệnh `\input{deliverables/chapters/*.tex}`. Kế hoạch này tập trung trực tiếp vào `BaoCao.tex`; sau khi duyệt phong cách có thể áp dụng tiếp cho các tệp con nếu cần.)*  
> **Cơ sở phương pháp:** Bộ 24 dấu hiệu văn bản AI (*Wikipedia: Signs of AI writing*) trong skill `humanizer`, được hiệu chỉnh phù hợp với chuẩn mực **báo cáo học thuật – kỹ thuật (SOICT, HUST)**.

---

## 1. Chẩn Đoán Định Lượng Các Dấu Hiệu AI Trong `BaoCao.tex`

Kết quả quét trực tiếp phần nội dung (đã loại bỏ dòng comment Lên kế hoạch chỉnh sửa vào 1 file markdow`%`) cho thấy các mẫu AI tập trung rất dày ở **nhóm cấu trúc trình bày (Style)** và **nhóm từ vựng thổi phồng (Content/Language)**:

| Nhóm dấu hiệu (`humanizer`) | Tần suất ghi nhận | Biểu hiện điển hình trong `BaoCao.tex` | Mức độ ảnh hưởng |
| :--- | :---: | :--- | :---: |
| **#14. Lạm dụng in đậm (`\textbf{...}`)** | **232 lần** | Rải in đậm máy móc 2–4 cụm trong cùng một câu văn bình thường (L151, L265, L339, L346, L415, L463, L700–833). | Rất cao |
| **#15. Danh sách đầu mục in đậm/nghiêng (`\item \textbf{...:}` / `\textit{...:}`)** | **87 lần** *(49 đậm + 38 nghiêng)* | Gần như mọi mục đều chia bullet kiểu `Tiêu đề in đậm: nội dung...`; đặc biệt Mục 1.1.3 (L190–247) lặp máy móc cặp `Xem thông tin gì:` / `Để giải quyết công việc thực tế nào:` **9 lần liên tiếp**; Chương 6 lặp cặp `Ý nghĩa nghiệp vụ...:` / `Phân tích thực nghiệm...:` **6 lần liên tiếp**. | Rất cao |
| **#13. Lạm dụng gạch ngang nối câu (`---` / `--`)** | **71 lần** | Dùng gạch ngang chêm giữa câu kiểu văn quảng cáo/AI: `Đề tài của nhóm --- ... --- tuân thủ` (L151), `...kiếm lời --- vốn là hướng đi...` (L179), `...tăng nóng trước đó -- biến động lệch pha...` (L706). | Cao |
| **#1, #4, #7. Từ khóa AI & Thổi phồng tầm quan trọng** | **39+ lần** | Lặp dày các từ: *cốt lõi, toàn diện, triệt để, vượt trội, tuyệt đối, trọn vẹn, rạch ròi, khép kín, bất biến, tức thì, chiến lược*; dùng ẩn dụ sáo rỗng: *xương sống hạ tầng* (L158), *người gác cổng* (L159), *trái tim kinh tế lượng* (L166), *công cụ thực chiến* (L172), *điểm hội tụ* (L173), *"ADN rủi ro"* (L754). | Cao |
| **#3, #22. Cụm nối dư thừa & mệnh đề đuôi sáo** | **22+ lần** | `nhằm bảo đảm tính tái lập tuyệt đối`, `qua đó, nhà phân tích...`, `một cách lũy đẳng`, `đồng thời` dùng nối câu dài 60–90 từ. | Trung bình |
| **#8. Tránh dùng từ nối đơn giản (*Copula avoidance*)** | **8 lần** | Lặp cụm `đóng vai trò` **6 lần chỉ trong 15 dòng** (L158–173), thêm L143, L353, L702 thay cho động từ trực tiếp (*là, đảm nhận, xử lý*). | Trung bình |
| **#9. Đối lập phủ định (*Negative parallelism*)** | **4 cụm** | `KHÔNG PHẢI là bài toán "Dự đoán giá chứng khoán"... Bản chất cốt lõi là...` (L179–180); `Không tái huấn luyện mù quáng..., mà dùng...` (L487); `chứ không phải đứt gãy cấu trúc vĩnh viễn` (L809). | Trung bình |
| **#16. Viết hoa kiểu Title Case tiếng Việt** | **Rải rác toàn bài** | `3 Trụ cột Chiến lược`, `Phân định Ranh giới Học thuật`, `Kỹ nghệ Dữ liệu & Kiến trúc Lambda`, `Chế độ Phân tích Nghiệp vụ`, `Bảng Thống kê Bậc cao`, `Định hình Bài toán & Điều phối Nhóm`. | Trung bình |
| **Nhịp câu đơn điệu & Lặp nội dung giữa các chương** | **Toàn bài** | Nhiều câu kéo dài 60–90 từ ghép 3–4 mệnh đề; Mục 1.2 (L253–295) lặp gần như nguyên văn các chi tiết kỹ thuật của Chương 2 (lỗi `VCB`, `FPT`/`MWG` 200x, `ASOF JOIN`) và Chương 6 (tái cấu trúc Dual-Mode, chống đè nhãn). | Cao |

---

## 2. Nguyên Tắc Hiệu Chỉnh Cho Văn Phong Học Thuật (Báo Cáo BTL HUST)

### Điều chỉnh quan trọng từ skill `humanizer`
Skill `humanizer` khuyến nghị thêm cá tính (*"I genuinely don't know..."*, giọng trò chuyện, câu đứt đoạn) cho bài blog/báo chí. **Với báo cáo bài tập lớn đại học, KHÔNG chuyển sang văn nói suồng sã.** Thay vào đó, tạo sự tự nhiên và "chất người viết" bằng 5 quy tắc:
1. **Trực diện, tiết chế tính từ:** Nói thẳng hệ thống làm gì và đo được bao nhiêu, bỏ hết tính từ tự khen (*toàn diện, vượt trội, sắc bén, triệt để, đột phá*).
2. **Đa dạng độ dài câu:** Xen kẽ câu ngắn (12–20 từ) để chốt ý với câu vừa (25–35 từ) để giải thích cơ chế; tách mọi câu >55 từ thành 2 câu độc lập.
3. **Chuyển danh sách đầu mục sang văn xuôi mạch lạc:** Chỉ giữ `itemize`/`enumerate` khi liệt kê danh mục rời rạc thực sự (như 4 nguồn dữ liệu, 7 khái niệm gốc); các đoạn giải thích nguyên nhân – giải pháp nên viết thành đoạn văn liên kết tự nhiên.
4. **Thừa nhận thẳng đánh đổi kỹ thuật (*trade-offs*):** Viết trung thực về giới hạn hoặc lý do phải chọn phương án A thay vì B (ví dụ: tệp DuckDB nặng 24.26 MB vì chứa cả kết quả trung gian, đánh đổi dung lượng đĩa lấy tốc độ đọc cột và RAM 0.05 MB).
5. **Chuẩn hóa chính tả tiếng Việt học thuật:** Chuyển toàn bộ các cụm Title Case thừa sang Sentence case (chỉ viết hoa chữ đầu câu, tên riêng, viết tắt và tên thuật ngữ tiếng Anh chuẩn).

### Những thành phần BẮT BUỘC GIỮ NGUYÊN (Bất biến khi chỉnh sửa)
* Toàn bộ **số liệu thực nghiệm**, ngày tháng, tên biến, tên hàm/file trong `\texttt{...}`, công thức toán (`equation`, `$...$`), bảng biểu (`tabularx`, `booktabs`).
* Toàn bộ cấu trúc lệnh LaTeX: preamble, `\chapter`, `\section`, `\subsection`, `\label`, `\ref`, `\pageref`, `\input{deliverables/chapters/...}`, hình ảnh và các khung `[PLACEHOLDER 1..7]` (không tự ý xóa placeholder ảnh).
* Không làm mất bất kỳ ý kỹ thuật hay luận điểm bảo vệ nào của nhóm.

---

## 3. Kế Hoạch Chỉnh Sửa Chi Tiết Theo 5 Chặng

### Chặng 1: Trang bìa & Chương 1 — Mục 1.1 (`L64 – L248`)
* **Trang bìa & Khung lưu ý (`L67–116`):**
  * Chuyển tên đề tài từ Title Case toàn bộ sang cách viết hoa chuẩn tiếng Việt (chỉ viết hoa chữ đầu cụm chính).
  * Giữ gọn khung lưu ý cho Giảng viên, bỏ bớt cách diễn đạt kiểu thông báo máy.
* **Mục 1.1.1 — 7 khái niệm đề tài gốc (`L128–148`):**
  * Rút gọn các câu định nghĩa dài; thay `đóng vai trò là một dịch vụ phân tích đa biến` (L143) bằng `cho phép trích xuất ma trận tương quan trễ và kiểm định nhân quả Granger giữa các thị trường`.
* **Mục 1.1.2 — Mối liên hệ và định hướng đề tài (`L150–186`):**
  * **Xóa 6 cụm ẩn dụ & lặp `đóng vai trò`** (L158–173): bỏ *xương sống hạ tầng*, *người gác cổng*, *trái tim kinh tế lượng*, *công cụ thực chiến*, *điểm hội tụ*, *3 Trụ cột Chiến lược khép kín*.
  * **Chuyển cấu trúc 3 tầng bullet lồng nhau** thành 3 đoạn ngắn theo 3 trụ cột (hoặc 1 bảng ánh xạ gọn 8 phần $\leftrightarrow$ 7 nội dung gốc), giảm hẳn cảm giác dàn ý do AI sinh.
  * **Viết lại đoạn "Phân định Ranh giới Học thuật" (`L177–185`):** Bỏ lối đối lập phủ định mạnh (`KHÔNG PHẢI là... Bản chất cốt lõi là...`) và gạch ngang `---`; viết thẳng: *"Đề tài không xây dựng mô hình dự đoán giá ngắn hạn từng phiên do chuỗi giá cổ phiếu mang tính bước đi ngẫu nhiên không dừng $I(1)$. Thay vào đó, nhóm tập trung vào hai bài toán..."*
* **Mục 1.1.3 — 3 nhóm người dùng mục tiêu (`L188–247`):**
  * **Phá bỏ mẫu lặp 9 lần** (`Xem thông tin gì:` / `Để giải quyết công việc thực tế nào:`).
  * Chuyển sang **1 bảng tổng hợp `tabularx` (3 cột: Nhóm người dùng | Thành phần sử dụng | Mục tiêu nghiệp vụ)** hoặc 3 đoạn văn ngắn gọn theo từng nhóm người dùng — giúp giảm ~45 dòng bullet lặp máy móc và đọc tự nhiên hơn hẳn.

### Chặng 2: Chương 1 — Mục 1.2 Hồ Sơ Đóng Góp (`L249 – L335`)
* **Mục 1.2.1 — Hồ sơ Lưu Phúc Bảo (`L253–295`):**
  * Giảm mạnh độ dài và **cắt bớt sự lặp lại nguyên văn** với Chương 2 & Chương 6: ở Mục 1.2 chỉ nêu gọn vấn đề gặp phải, hướng xử lý chính và số liệu chốt (ví dụ: *"xử lý lệch ngày chia tách VCB 03/03/2025 và lỗi khối lượng 200x của yfinance, chi tiết tại Mục 2.1.2"*), không chép lại cả đoạn 120 từ đã viết ở Chương 2.
  * Giảm 50% số thẻ `\textbf{...}` và `\textit{...}` đầu dòng; chuyển các mục nhỏ trùng lặp về cùng cấp phẳng hơn (tối đa 2 cấp lồng thay vì 4 cấp như L266–274 và L284–290).
  * Giữ nguyên 3 hình minh họa (`L297–316`) và 6 mục đang chờ cập nhật của các thành viên khác (`L318–334`).

### Chặng 3: Chương 2 — Phần 1 Kỹ Thuật Dữ Liệu (`L336 – L592`)
* **Khung tóm tắt đầu chương (`L338–340`):** Bỏ `bài toán cốt lõi`, bỏ bớt in đậm thừa, viết gọn thành 2 câu trực tiếp.
* **Mục 2.1 — Nguồn dữ liệu & Bất thường API (`L343–396`):**
  * Tách các câu quá dài trong 4 mục `vnstock`/`yfinance`/`FRED`/`seed_macro_data.py` và 4 mục bất thường API (L391–394 đang dài 65–85 từ/câu).
  * Thay cụm `nhằm bảo đảm tính tái lập tuyệt đối` $\rightarrow$ `để giữ cố định dữ liệu đầu vào trên tầng Batch`.
* **Mục 2.2 & 2.3 — Chuẩn hóa & Kiến trúc Lambda (`L398–489`):**
  * Thay `giải quyết triệt để mâu thuẫn này` (L419) $\rightarrow$ `tách biệt kho dữ liệu nền và luồng cập nhật mới`.
  * Thay `gộp vào DuckDB một cách lũy đẳng (idempotent merge)` (L471) $\rightarrow$ `gộp tăng dần vào DuckDB mà không sinh bản ghi trùng lặp (idempotent merge)`.
  * Rút gọn câu 90 từ ở mục *Drift Detection* (L472) thành 2–3 câu rõ ràng.
  * Chuyển Mục 2.3.3 (`L482–488` — 3 bullet inline-header) thành 1 đoạn văn ngắn tổng kết, bỏ lối đối lập `Không tái huấn luyện mù quáng..., mà dùng...`.
* **Mục 2.4 & 2.5 — Star Schema, DataLoader & Benchmark OLAP (`L491–592`):**
  * Giữ nguyên Bảng 2.2, 2.3, 2.4 và 2 hình benchmark.
  * Giảm in đậm thừa ở đoạn `ASOF LEFT JOIN` (L519) và đoạn kết benchmark (L591: bỏ `cho thấy ưu thế vượt trội`, thay bằng nhận định trung lập dựa trên số liệu đo thực tế).

### Chặng 4: Chương 6 — Phần 6 Phân Tích Thị Giác Tương Tác (`L621 – L895`)
* **Mục 6.1 — Phạm vi & Kiến trúc module (`L628–690`):**
  * Bỏ Title Case thừa, bỏ `xử lý dứt điểm ba nhóm vấn đề`, giảm in đậm máy móc trong khung tóm tắt (L624) và 3 mục nâng cấp Web (L673–677).
* **Mục 6.2 — Phân tích 6 nhóm biểu đồ Tab 1 (`L692–868`):**
  * **Phá vỡ khuôn mẫu lặp 6 lần liên tiếp** (`\textbf{Ý nghĩa nghiệp vụ \& Cơ chế kỹ thuật (...):}` / `\textbf{Phân tích thực nghiệm ...:}`). Thay bằng mở đoạn tự nhiên theo từng loại biểu đồ (đoạn 1 nêu thiết kế và cách tính, đoạn 2 trình bày kết quả quan sát thực tế trên dữ liệu).
  * Bỏ các cụm sáo/kịch tính hóa kiểu AI:
    * `phác họa chính xác "ADN rủi ro"` (L754) $\rightarrow$ `phản ánh rõ đặc tính biến động của từng ngành`.
    * `bác bỏ trực diện "ảo tưởng phân phối chuẩn"` (L827) $\rightarrow$ `cho thấy lợi suất thực tế không tuân theo phân phối chuẩn như các giả định trung bình đơn giản`.
    * `biến động lệch pha vốn hoàn toàn vô hình` (L706) $\rightarrow$ `nhịp giảm này không xuất hiện nếu chỉ xem dữ liệu đóng băng 2015--2024`.
    * `chứng minh đây là cú sốc thanh khoản nội tại ngắn hạn chứ không phải đứt gãy cấu trúc vĩnh viễn` (L809) $\rightarrow$ `cho thấy biến động này chủ yếu mang tính ngắn hạn thay vì thay đổi cấu trúc dài hạn`.
  * Giảm các câu kết lặp khuôn `là cầu nối trực tiếp sang Tab X` (L758, L783, L809, L832) — chỉ giữ khi thật sự cần liên kết chương.
* **Mục 6.3 — Kiểm thử tự động (`L870–895`):** Đoạn này vốn đã khá gọn và cụ thể, chỉ chỉnh nhẹ bỏ chữ `cốt lõi` trong tiêu đề cột bảng.

### Chặng 5: Hậu Kiểm & Biên Dịch Xác Minh
1. Chạy lại script đo tần suất mẫu AI trên `BaoCao.tex` sau chỉnh sửa (mục tiêu định lượng ở Phần 5).
2. Đọc rà soát toàn bộ đoạn văn đã sửa để bảo đảm mượt khi đọc thành tiếng, không gãy mạch, không mất số liệu.
3. Biên dịch thử bằng `pdflatex` / `xelatex` để xác minh không phát sinh lỗi cú pháp LaTeX, lỗi tham chiếu (`??`) hoặc cảnh báo tràn lề (`Overfull \hbox`).

---

## 4. Ví Dụ Mẫu "Trước $\rightarrow$ Sau" Từ Chính `BaoCao.tex`

Để bạn duyệt trước tông giọng trước khi tiến hành sửa hàng loạt:

### Ví dụ 1 — Cắt ẩn dụ AI, bỏ lặp `đóng vai trò` & giảm cấp bullet (Mục 1.1.2, L156–167)
* **Trước (đậm chất AI):**
  > *Phần 1 -- Data Engineering \& Kiến trúc Lambda (Lưu Phúc Bảo):* Đóng vai trò xương sống hạ tầng, giải quyết bài toán đồng bộ dữ liệu chuỗi thời gian đa nguồn (lệch pha lịch giao dịch, độ trễ vĩ mô) và dung hòa hai nhu cầu đối nghịch: lưu trữ bất biến 10 năm dữ liệu lịch sử để chạy mô hình kinh tế lượng, đồng thời sẵn sàng hấp thụ luồng dữ liệu mới theo thời gian thực mà không làm ô nhiễm dữ liệu gốc.  
  > *Phần 2 -- Data Governance \& Quality (Nguyễn Thành Long):* Đóng vai trò người gác cổng chất lượng dữ liệu, loại bỏ triệt để nguy cơ "rác vào thì rác ra" bằng cơ chế kiểm soát tính toàn vẹn, tính hợp lệ và phát hiện bất thường trước khi cấp phép dữ liệu cho các mô hình kinh tế lượng và biểu đồ trực quan.
* **Sau (tự nhiên, chuẩn học thuật):**
  > Ở tầng hạ tầng và quản trị dữ liệu, **Phần 1** (Lưu Phúc Bảo) xây dựng kho dữ liệu theo kiến trúc Lambda, giải quyết bài toán lệch lịch giao dịch và độ trễ công bố vĩ mô. Kho dữ liệu giữ cố định giai đoạn 2015--2024 cho các mô hình kinh tế lượng, trong khi vẫn nạp được dữ liệu mới giai đoạn 2025--2026 mà không làm thay đổi tập nền. Tiếp theo, **Phần 2** (Nguyễn Thành Long) kiểm tra chất lượng dữ liệu bằng các hợp đồng kiểm định và bộ lọc ngoại lai trước khi đưa số liệu sang giai đoạn mô hình hóa và vẽ biểu đồ.

### Ví dụ 2 — Bỏ khuôn mẫu phủ định & gạch ngang `---` (Mục 1.1.2, L179–180)
* **Trước:**
  > **KHÔNG PHẢI là bài toán "Dự đoán giá chứng khoán":** Đề tài hoàn toàn không đi theo hướng tiếp cận machine learning ngây thơ / trading bot lướt sóng để cố đoán điểm số ngày mai kiếm lời --- vốn là hướng đi vi phạm các tiền đề thống kê chuỗi thời gian và dễ rơi vào bẫy hồi quy ngụy tạo do tính chất bước đi ngẫu nhiên không dừng ($I(1)$).
* **Sau:**
  > Đề tài không hướng tới việc dự báo giá cổ phiếu từng phiên như các hệ thống giao dịch tự động. Chuỗi giá tài chính có đặc tính bước đi ngẫu nhiên không dừng ($I(1)$), nên việc áp dụng hồi quy trực tiếp dễ dẫn tới tương quan giả mạo. Thay vào đó, nhóm tập trung vào hai mục tiêu chính: giám sát trạng thái thị trường theo ngành và phân tích định lượng cơ chế lan truyền cú sốc vĩ mô.

### Ví dụ 3 — Bỏ mẫu lặp 9 lần `Xem thông tin gì / Để giải quyết công việc thực tế nào` (Mục 1.1.3, L191–202)
* **Trước:**
  > - **Executive KPI Header:**
  >   - *Xem thông tin gì:* Trạng thái phiên giao dịch...
  >   - *Để giải quyết công việc thực tế nào:* Nhanh chóng nắm bắt "sức khỏe" tổng thể thị trường...
  > - **Tab 1 (Thị Trường \& 5 Ngành):**
  >   - *Xem thông tin gì:* Biểu đồ nến OHLCV...
  >   - *Để giải quyết công việc thực tế nào:* Nhận định "sức khỏe" và xu hướng vận động chung...
* **Sau (dạng đoạn văn hoặc bảng):**
  > Nhóm chuyên viên phân tích vĩ mô và quản trị rủi ro sử dụng **dải KPI đầu trang** cùng các **Tab 1, Tab 3 và Tab 4**. Ngay khi mở hệ thống, dải KPI cập nhật trạng thái phiên, biến động VN-Index, tỷ giá USD/VND và các cảnh báo giảm sâu để đánh giá nhanh tình hình đầu ngày. Tại Tab 1, người dùng theo dõi diễn biến giá OHLCV, sức mạnh tương đối và độ nhạy Market/FX Beta của 5 cổ phiếu trụ cột nhằm xác định ngành chịu rủi ro tỷ giá cao. Sau đó, Tab 3 cung cấp dải dự báo bất định (Fan Chart) và phân rã phương sai cho kế hoạch phân bổ vốn 6--12 tháng, còn Tab 4 hỗ trợ thử nghiệm nhanh các kịch bản cú sốc vĩ mô.

### Ví dụ 4 — Phá khuôn mẫu lặp đầu mục & bỏ từ khóa sáo (Chương 6, L754–758)
* **Trước:**
  > **Phân tích thực nghiệm \& Cầu nối hệ thống:** Kiểm chứng trên khung 5 năm gần nhất (`23/11/2021 -- 23/11/2026`, Live DB), ma trận Beta phác họa chính xác "ADN rủi ro" từng ngành bất kể mốc neo: ... Vì ma trận này vẫn mới dừng ở mức đồng pha tức thời, hệ thống dẫn trực tiếp sang **Tab 3 (VAR \& Granger Causality)** để kiểm chứng độ trễ truyền dẫn nhân quả.
* **Sau:**
  > Kết quả ước lượng trên dữ liệu 5 năm gần nhất (`23/11/2021 -- 23/11/2026`, bản Live) cho thấy sự phân hóa khá rõ về mức độ nhạy rủi ro giữa 5 mã cổ phiếu. `MWG` ($\beta_{\mathrm{Mkt}} = 1.19$) và `HPG` ($\beta_{\mathrm{Mkt}} = 1.09$) biến động mạnh hơn thị trường chung, trong khi `VCB` ($0.69$), `FPT` ($0.85$) và `VIC` ($0.97$) có biên độ hẹp hơn. Xét riêng yếu tố tỷ giá, `HPG` ($\beta_{\mathrm{FX}} = -0.39$) và `MWG` ($-0.37$) chịu tác động ngược chiều rõ nhất khi `USD/VND` tăng, do đặc thù phụ thuộc nguyên liệu và hàng hóa nhập khẩu; ngược lại trên khung 10 năm Baseline, `FPT` giữ $\beta_{\mathrm{FX}}$ dương nhẹ ($+0.055$) nhờ nguồn thu ngoại tệ. Do hệ số Beta chỉ đo quan hệ đồng thời trong cùng phiên, các kiểm định về độ trễ truyền dẫn sẽ được xử lý tiếp bằng mô hình VAR và nhân quả Granger ở Tab 3.

---

## 5. Tiêu Chí Nghiệm Thu Sau Khi Thực Hiện

| Chỉ số kiểm tra trên `BaoCao.tex` | Hiện tại | Mục tiêu sau chỉnh sửa |
| :--- | :---: | :---: |
| Số thẻ `\textbf{...}` trong phần văn bản | 232 | **$\le 90$** *(chủ yếu ở tiêu đề bảng và tên mục cần thiết)* |
| Số dòng inline-header list (`\item \textbf{...:}` / `\textit{...:}`) | 87 | **$\le 25$** *(chuyển đa số sang văn xuôi hoặc bảng)* |
| Số dấu gạch ngang chêm giữa câu (`---` / `--`) | 71 | **$\le 10$** *(chỉ giữ trong khoảng thời gian `2015--2024` và tên bảng/mục hợp lý)* |
| Từ khóa AI/thổi phồng (*toàn diện, cốt lõi, vượt trội, triệt để, xương sống, trái tim...*) | 39+ | **$\le 5$** |
| Số lần lặp `đóng vai trò` | 8 | **$\le 1$** |
| Tính nguyên vẹn số liệu, công thức, `\label`/`\ref`, bảng biểu | 100% | **100% giữ nguyên, biên dịch LaTeX không lỗi** |

---

> **Bước tiếp theo:** Nếu bạn đồng ý với tông giọng ở **Phần 4** và phạm vi **5 chặng** trên, mình sẽ tiến hành chỉnh sửa trực tiếp từng chặng trên `BaoCao.tex` (giữ nguyên toàn bộ số liệu và cấu trúc LaTeX) và kiểm tra biên dịch sau khi hoàn tất.
