# Đánh Giá Mức Độ Áp Dụng Quy Tắc Trực Quan Hóa & Đề Xuất Chỉnh Sửa (IT5425 — Nhóm 8)

> **Đối tượng đánh giá:**
> - Kịch bản thuyết trình: `IT5425-Project-TimeSeries/KichBan_ThuyetTrinh_Storytelling_Nhom8.md`
> - Mã nguồn Slide Beamer: `IT5425-Project-TimeSeries/Slide_ThuyetTrinh_Nhom8.tex`
> - Bộ ảnh biểu đồ thực tế nhúng trong Slide: `IT5425-Project-TimeSeries/slides_figures/*.png`
>
> **Hệ quy chiếu chuẩn:** Nội dung các bài giảng Trực quan hóa dữ liệu trong thư mục `De cuong/` (`L6`, `L7`, `L8`, `L10(1)`, `L10(2)`, `L11`, `L12`, `L14`, `L17`).

---

## 1. Tổng Quan Đánh Giá (Executive Summary)

### Nhận định chung (Khách quan & Thẳng thắn)
Nhóm 8 thể hiện **tư duy thiết kế Storytelling (L17) rất tốt ở tầng ý tưởng và cấu trúc**: có nhân vật đại diện (*Persona* anh Minh), cấu trúc tự sự 3 hồi rõ ràng (*Beginning – Middle – End $\rightarrow$ CHANGE*), tiêu đề dạng kết luận (*Good Title*), bảng màu Beamer thân thiện người mù màu (Okabe–Ito / Navy–Blue–Orange–Teal), biểu đồ phân công Slide 1 tuân thủ chuẩn *Zero-baseline*, và thể hiện tính trung thực học thuật (*Intellectual Honesty*) thông qua hộp cảnh báo giới hạn tuyến tính `>3x`.

**Tuy nhiên, tồn tại khoảng cách đáng kể giữa "ý tưởng trên kịch bản" và "thực thi trực quan trên Slide & Ảnh chụp biểu đồ".** Khi đối chiếu trực tiếp 23 ảnh trong `slides_figures/` với các quy tắc kỹ thuật của `L7`, `L8`, `L10`, `L11`, `L12` và `L14`, nhóm đang mắc **5 lỗi chí mạng (P0)** — trong đó có lỗi cắt mất toàn bộ nhãn trục Y khiến người xem không biết cột nào là mã nào (`anh_5a.png`), lỗi bảng Chow Test vi phạm 4/6 quy tắc thiết kế bảng (`anh_6b.png`), lỗi nhồi 11 màu pastel trên biểu đồ vùng chồng (`anh_7c.png`), và lỗi sai lệch khung thời gian/số liệu giữa kịch bản và ảnh chụp (`anh_4b2.png`, `anh_3a.png`, `anh_10a.png`).

### Bảng chấm điểm tổng hợp theo từng nhóm nguyên lý IT5425

| Nhóm nguyên lý (Bài giảng) | Mức độ áp dụng | Điểm sáng nổi bật | Lỗ hổng chính cần khắc phục |
| :--- | :---: | :--- | :--- |
| **L6 & L7:** Nền tảng & Visual Encoding | **Khá (7.5/10)** | Chọn đúng loại biểu đồ cho từng biến (Line, Bar, Violin, Heatmap, Fan Chart, Network); không dùng 3D hay Pie Chart. | Vi phạm *Expressiveness/Effectiveness* ở FEVD 11 tầng (`anh_7c`) và biểu đồ Beta mất nhãn (`anh_5a`). |
| **L8:** Graphical Perception | **Trung bình – Khá (6.5/10)** | Áp dụng tốt *Visual Pop-out* (thẻ FPT viền đỏ, đường Focus `VIC`/`FPT`), *Redundancy Gain* (nét đứt vs nét liền ở `anh_8b`). | Chưa kiểm soát *Attention* trên `anh_3a` (cột Volume 150M đầu 2026 cướp mắt khỏi cột 67.3M cuối 2026); nhiều UI thừa gây nhiễu. |
| **L10(1) & L10(2):** Bảng, Phân phối, Tỷ trọng & Bất định | **Trung bình – Khá (6.5/10)** | Dùng *Violin + Boxplot* (`anh_5c`) và *Graded Confidence Bands* (`anh_7a`, `anh_8b`) rất chuẩn L10. | Bar chart Beta chưa sắp xếp theo độ lớn (`anh_5a`); Stacked Area 11 tầng (`anh_7c`) bị lệch đường cơ sở & mất khả năng so sánh. |
| **L11:** 7 Nguyên lý Thiết kế Biểu đồ | **Chưa đạt yêu cầu cao (5.5/10)** | Slide 1 chuẩn *Zero-baseline*; `anh_4a/4b` dùng *Direct Labeling* triệt tiêu *Split-Attention Effect*; bảng màu Beamer an toàn CVD. | **Điểm yếu lớn nhất:** Mất nhãn trục Y (`anh_5a`); bảng Chow Test (`anh_6b`) vi phạm 4/6 quy tắc bảng; lỗi CVD Đỏ–Xanh lá ở nến/PyVis/ADF-KPSS; cỡ chữ siêu nhỏ do chụp cả UI Streamlit. |
| **L12:** Tufte, Lie Factor & Eyes Beat Memory | **Khá (7.5/10)** | `Lie Factor ≈ 1`, loại bỏ 3D & Pie Chart; đặt song song 1Y vs 10Y (`Slide 4`) vận dụng tốt *Eyes Beat Memory*. | *Data-Ink Ratio* bị kéo tụt mạnh vì chụp nguyên giao diện web (dropdown, radio, tab, slider, hộp text trùng lặp). |
| **L14:** Trực quan hóa Đồ thị (Graph) | **Khá (7.5/10)** | Lọc cạnh theo $p \le 0.05$ (`16/110` cạnh) giải quyết triệt để hiệu ứng *Hairball*; Force-directed layout gọn gàng. | Mũi tên Đỏ–Xanh lá vi phạm CVD; nút điều hướng PyVis & thanh slider chiếm >35% diện tích ảnh; chưa tô nổi đường `FEDFUNDS -> VNINDEX (p=0.022)`. |
| **L17:** Storytelling with Data | **Tốt (8.5/10)** | Mạch 3 hồi cuốn hút, *Good Title* xuất sắc, chuyển đổi mượt *Author-Driven* (Slide) $\rightarrow$ *Reader-Driven* (Demo Web — *Martini Glass*), giữ đạo đức dữ liệu. | Thiếu *Message Redundancy* (chú thích sự kiện trực tiếp lên đồ thị); Slide phụ Vingroup làm loãng mạch truyện; một vài câu thoại chưa giữ giọng điệu khoa học trung lập. |

---

## 2. Đánh Giá Chi Tiết Theo Hệ Thống Quy Tắc Môn Học (L6 – L17)

### 2.1. Mã hóa Thị giác & Nhận thức Đồ họa (`L6`, `L7`, `L8`)
* **Đã áp dụng tốt:**
  * **Tuân thủ nguyên tắc *"Make both calculations and graphs"* (L6):** Slide 5 kết hợp thống kê mô tả (`Mean +0.045%`, `Kurtosis 7.87`, `CVaR -4.04%`) với biểu đồ Violin để bóc trần cấu trúc đuôi béo mà con số trung bình che giấu (tinh thần *Anscombe's Quartet*).
  * **Phân bổ sự chú ý (*Attention Economy* — L6 & *Dual-Mode UX*):** Việc tách chế độ `Phân tích Nghiệp vụ` (4 Tabs cho anh Minh) khỏi `Quản trị Kỹ thuật` (2 Tabs cho anh Hiếu) là minh chứng trực tiếp cho nguyên lý tiết kiệm băng thông chú ý của Herbert Simon.
  * **Hiệu ứng *Visual Pop-out* (L8):** Thẻ `FPT` viền đỏ trên `anh_2a.png` (kết hợp *Enclosure* + *Hue*) và chế độ *Focus + Context* trên `anh_4b.png`, `anh_4b2.png` kích hoạt xử lý tiền chú ý $O(1)$.
  * **Mã hóa dư thừa (*Redundancy Gain* — L8):** Trên `anh_2a.png` dùng đồng thời màu sắc + biểu tượng tam giác `▲`/`▼` + dấu `+/-`; trên `anh_8b.png` phân biệt đường cơ sở và kịch bản bằng cả màu sắc (Xám vs. Đỏ) lẫn kiểu nét (Nét đứt vs. Nét liền).
* **Vi phạm / Chưa tối ưu:**
  * **Xung đột điều hướng chú ý trên `anh_3a.png` (L8):** Kịch bản nhấn mạnh cột khối lượng tuần cuối cùng `67.3 triệu cp (+83.2%)`, nhưng trên ảnh thực tế, cột khối lượng đầu năm 2026 cao gấp đôi (~150M) màu đỏ rực lại chiếm trọn sự chú ý tiền chú ý của người xem.
  * **Dư thừa điểm màu gây nhiễu (*Filtering Interference* — L8 & *Chart Junk* — L12):** Trên Fan Chart `anh_7a.png`, các chấm tròn đủ màu (tím, xanh lá, cam, xanh dương, đỏ cam) chạy dọc 6 biên của dải tin cậy không mang thêm thông tin mới, làm rối mắt khỏi dải chuyển sắc xám.

### 2.2. Biểu diễn Độ lớn, Phân phối, Tỷ trọng & Độ bất định (`L10(1)`, `L10(2)`)
* **Đã áp dụng tốt:**
  * **Phân phối nhiều nhóm (`L10(1)`):** Chọn **Violin Plot kết hợp Boxplot bên trong (`anh_5c.png`)** để so sánh 4 chu kỳ kinh tế là lựa chọn chuẩn xác hơn hẳn Error Bars hay Boxplot đơn thuần (cho thấy rõ độ nhọn và hai đuôi kéo dài của giai đoạn `2024–2026`).
  * **Độ bất định (`L10(2)`):** Dùng **Graded Confidence Bands (`50%`, `80%`, `95%` ở `anh_7a.png`; `80%`, `95%` ở `anh_8b.png`)** với độ đậm giảm dần từ tâm ra ngoài — khắc phục trực tiếp *Ảo giác tất định của dải tin cậy đơn (Deterministic Construal Error)* được giảng ở L10(2) Slide 60.
  * **Phân tích xu hướng (`L10(2)`):** Nhận thức đúng bản chất *end-point bias* của bộ lọc đối xứng LOESS/STL và phân biệt rõ giữa biểu diễn lịch sử (*Tab 2*) với mô hình nhân quả thời gian thực (*Tab 3*).
* **Vi phạm / Chưa tối ưu:**
  * ~~**Chưa sắp xếp cột cho biến định danh (`L10(1)` — Ordering of Bars):**~~ **[Đã khắc phục hoàn toàn]** Đã cập nhật `build_sector_beta_chart` (`sector_performance.py`) và `market_explorer.py` để mặc định sắp xếp 5 mã theo **Market Beta giảm dần** (`1.19 → 1.09 → 0.97 → 0.85 → 0.69`, đồng bộ Bar Chart + Heatmap qua `categoryorder="array"`), kèm bộ chọn 3 chế độ trên Dashboard (`Market Beta giảm dần` | `FX Beta âm sâu nhất` | `Cố định mã A–Z`), và đã chụp lại `anh_5a.png` mới.
  * ~~**Lạm dụng Stacked Area cho 11 danh mục (`L10(2)` — Slide 8, 13–15):**~~ **[Đã khắc phục hoàn toàn ✅]** Đã chuyển `anh_7c.png` (`build_fevd_bar_chart_plotly`) từ Stacked Area 11 tầng sang **Horizontal Bar Chart tại chân trời $h = 12$ tháng** chuẩn *Zero-baseline*, gom 11 biến thành đúng **5 nhóm** (`Nội tại VN-Index 58.2%`, `S&P 500 20.7%`, `DXY 8.5%`, `Giá dầu WTI 5.3%`, `Vĩ mô khác 7.3%`) kèm đường ngoặc gom nhóm `Ngoài nội tại 41.8%`.

### 2.3. Bảy Nguyên Lý Thiết Kế Biểu Đồ (`L11`) & Triết Lý Tufte (`L12`)
* **Đã áp dụng tốt:**
  * **Nguyên lý Lượng mực Tỷ lệ (*Proportional Ink* — L11 & *Zero-baseline* — L12):** Biểu đồ tỷ trọng đóng góp trên Slide 1 (`pgfplots xbar`) bắt đầu chính xác từ `xmin=0`, có nhãn số trực tiếp, dùng đúng 1 màu Navy nhấn cho nhóm trưởng và xám nhạt cho 6 thành viên còn lại.
  * **Gắn nhãn trực tiếp (*Direct Labeling* — L11):** Các đường Excess Return ở `anh_4a.png`, `anh_4b.png`, `anh_4b2.png` đặt tên cổ phiếu và `%` ngay cuối mỗi đường, xóa bỏ hoàn toàn *Split-Attention Effect*.
  * **Thang màu tuần tự an toàn CVD:** Ma trận Granger `anh_7b.png` dùng thang `Viridis_r` đơn điệu độ sáng (an toàn với mọi dạng mù màu và in đen trắng).
  * **Nguyên lý *"Eyes Beat Memory"* (L12):** Slide 4 đặt biểu đồ 1 năm và 10 năm cạnh nhau giúp khán giả liếc mắt so sánh trực tiếp (*External Cognition*) sự đảo chiều thứ hạng của `FPT`.
* **Các vi phạm nghiêm trọng cần sửa ngay:**
  1. ~~**Lỗi *Over-omission* nghiêm trọng (`L11` Slide 69) trên `anh_5a.png`:**~~ **[Đã khắc phục ✅]** Đã bật `automargin=True` và chụp lại `anh_5a.png` mới hiển thị đầy đủ nhãn trục Y của 5 cổ phiếu (`MWG`, `HPG`, `VIC`, `FPT`, `VCB`).
  2. ~~**Vi phạm 4/6 Quy tắc Vàng thiết kế Bảng (`L11` Slide 71–72) trên `anh_6b.png`:**~~ **[Đã khắc phục hoàn toàn ✅]** Đã thay ảnh chụp bảng `st.dataframe` bằng **Horizontal Bar Chart Chow Test** (`anh_6b.png` mới) chuẩn *Zero-baseline* (`L11`/`L12`), *Ordering of Bars* (`L10(1)`), *Gray + 1 Accent Color* (`L17`, an toàn CVD), *Direct Labeling* đồng nhất 2 chữ số thập phân `F-Stat` và nhãn sự kiện tiếng Việt sạch sẽ.
  3. ~~**Vượt quá giới hạn màu định tính (`L11` Slide 31):**~~ **[Đã khắc phục hoàn toàn ✅]** `anh_7c.png` mới chỉ dùng đúng **5 nhóm** (2 sắc độ xám nền + 3 màu nhấn an toàn CVD: Xanh dương, Cam, Teal), bỏ Legend rời và dùng *Direct Labeling*.
  4. **Vi phạm thiết kế cho người mù màu (*CVD — Red-Green* — `L11` Slide 36–40):** Dù khung Beamer dùng bảng màu an toàn (Blue/Orange/Teal), nhưng bên trong các ảnh chụp Web lại sử dụng cặp **Đỏ – Xanh lá** ở: nến & khối lượng (`anh_3a.png`), mũi tên cùng chiều/nghịch chiều trên PyVis (`anh_8a.png`), và ma trận Đạt/Chưa đạt ADF–KPSS (`anh_12b.png`).
  5. **Vi phạm tính nhất quán của *Compound Figure* (`L11` Slide 61–62):** Trên Slide 4B, ảnh trái (`anh_4b1.png`) vẽ `VIC` trong khung **5 năm**, trong khi ảnh phải (`anh_4b2.png`) thực tế lại chụp khung **1 năm** (dù kịch bản yêu cầu khung 5 năm).
  6. **Tụt giảm *Data-Ink Ratio* (`L11`/`L12`) & Lỗi *Larger Axis Labels* (`L11` Slide 90–95):** Nhiều ảnh chụp bê nguyên thanh lọc dropdown, radio button, tab bar, nút zoom và khung text dài của Streamlit (`anh_3a`, `anh_4a`, `anh_4b`, `anh_5b`, `anh_7a`, `anh_8a`, `anh_8b`, `anh_10a`). Khi ép vào ô ảnh cao `2.25cm – 3.95cm` trên slide Beamer 16:9, vùng dữ liệu bị thu nhỏ, khiến nhãn trục và chữ chú thích trở nên quá bé để đọc từ hàng ghế cuối. Đặc biệt `anh_12b.png` nhồi 32 dòng vào chiều cao `3.7cm` ($\approx 1.1\text{ mm/dòng}$, hoàn toàn bất khả đọc).

### 2.4. Trực quan hóa Đồ thị (`L14`) & Kể chuyện bằng Dữ liệu (`L17`)
* **Đã áp dụng tốt:**
  * **Chống *Hairball* (`L14`):** Lọc mạng lưới từ 110 cặp xuống 16 cạnh có ý nghĩa ($p \le 0.05$) kết hợp bố cục *Force-Directed* giúp đồ thị `anh_8a.png` thoáng, ít giao cắt cạnh.
  * **Chuyển từ *Exploratory* sang *Explanatory* (`L17`):** Kịch bản bám sát cấu trúc 3 hồi, có *Hook* tạo Cortisol (nghịch lý S&P 500 `+4.73%` vs FPT `-16.8%`), dùng **Good Title** xuyên suốt từ Slide 2 đến Slide 12, và chốt 3 quyết định hành động cụ thể (**CHANGE**) ở Slide 9.
  * **Cấu trúc *Martini Glass* (`L17` Slide 72–78):** Dẫn chuyện theo tuyến tính *Author-Driven* trên Slide 1–7, sau đó mở sang tương tác *Reader-Driven* ở Demo Web Tab 4 (Slide 8).
  * **Đạo đức dữ liệu (*Double-Edged Sword* — `L17` Slide 87–90):** Tự giác đưa *Ảnh 8C* (hộp cảnh báo vàng `10.9x`) để minh bạch ranh giới mô hình tuyến tính thay vì dùng con số `-27.10%` gây sốc giật gân.
* **Chưa tối ưu:**
  * **Thiếu *Message Redundancy* trực tiếp trên đồ thị (`L17` Slide 33–44, 58):** Kịch bản kể rất nhiều mốc sự kiện hay (Trương Mỹ Lan cuối 2022, thuế quan Trump T4 & T7/2025, nâng hạng FTSE cuối 2025 trên `anh_5b`; Covid/Fed/Trái phiếu trên `anh_6a`; mốc `1,585` trên `anh_7a`), nhưng **bản thân các ảnh biểu đồ lại hoàn toàn trống trơn chú thích sự kiện**. Người nghe phải căng tai nghe và tự dò mắt tìm trên đồ thị.
  * **Màu sắc lệch ngữ nghĩa kể chuyện (*Gray + 1 Accent Color* — `L17` Slide 48–56):** Trên `anh_5c.png` (Violin), câu chuyện cảnh báo rủi ro đuôi béo cực đoan của giai đoạn `2024–2026`, nhưng giai đoạn này lại được tô **màu xanh lá** (tạo cảm giác an toàn/tích cực), trong khi `2020–2021` lại tô màu đỏ rực cướp mất tiêu điểm. Tương tự ở `anh_7c.png` (FEVD), phần nội tại `VNINDEX` lại tô màu cam rực thay vì đẩy về màu xám trung tính.
  * **Loãng mạch truyện & Giọng điệu (`L17` *Clear Purpose*, *Tone*, *Logical Progression*):**
    * **Slide Phụ Vingroup (~30s)** chèn giữa Slide 4B và Slide 5 mang tính bình luận kinh tế vĩ mô mở rộng (kèm link YouTube ngoài), không có dữ liệu từ hệ thống hỗ trợ và cắt ngang nhịp điều tra rủi ro lúc 8:30 sáng của anh Minh.
    * Một số đoạn lời thoại ở Slide 5 (*"gã đàn ông có thể nói là nguy hiểm và khó lường nhất thế giới hiện đại - Donald Trump"*) mang sắc thái bình luận chủ quan, thiếu tính trung lập học thuật khi bảo vệ trước Hội đồng.

---

## 3. Rà Soát Chi Tiết Từng Slide (Slide-by-Slide Audit)

| Slide | Vị trí `.tex` / Ảnh | Điểm đã làm tốt | Lỗi phát hiện & Quy tắc vi phạm |
| :--- | :--- | :--- | :--- |
| **Title & Slide 1** | `L122–203` | Bố cục 2 cột thoáng; biểu đồ `xbar` chuẩn *Zero-baseline*, tô màu Navy nhấn nhóm trưởng, gắn nhãn `%` trực tiếp. | Tiêu đề chứa chữ thừa `"Slide 1 —"` (đã có số trang ở footline); tiêu đề mô tả thụ động thay vì thông điệp. |
| **Slide 2** | `L208–242` / `anh_2a.png` | *Good Title* sắc bén; `anh_2a` áp dụng chuẩn *Simple Text*, *Enclosure* + *Pop-out* viền đỏ FPT, mã hóa dư thừa `▲`/`▼`. | `anh_2a.png` bị ép chiều cao chỉ `1.5cm` (quá mảnh); sơ đồ TikZ cột phải hơi chật, mũi tên chỉ nối từ 2 hộp dưới (`fx`, `oil`) mà bỏ qua 2 hộp trên (`vn`, `us`). |
| **Slide 3** | `L247–251` / `anh_3a.png` | Dành toàn bộ slide cho 1 biểu đồ duy nhất (tránh *Slideument*). | **Lỗi P0/P1:** (1) Tiêu đề ảnh lặp tên `FPT Corporation (FPT) (FPT)`; (2) Thẻ đỏ góc phải `45,000.00 (-10.00%` **bị cắt chữ** và lệch số `-10.18%` ở hộp dưới; (3) Chụp nguyên dropdown & hộp text nhận định dài (rác giao diện, giảm *Data-Ink Ratio*); (4) Nến & Volume dùng Đỏ–Xanh lá (lỗi CVD); (5) Cột Volume ~150M đầu 2026 cướp sự chú ý khỏi cột 67.3M cuối kỳ; (6) Chưa bật lớp `Sự kiện` như kịch bản ghi. |
| **Slide 4** | `L256–282` / `anh_4a.png`, `anh_4b.png` | *Direct Labeling* xuất sắc; *Focus + Context* ở `anh_4b`; đặt song song 1Y vs 10Y chuẩn *Eyes Beat Memory*. | Chụp kèm hộp `Performance Takeaway` dài ở đáy cả 2 ảnh (chữ li ti không đọc được & lặp lại bullet bên dưới trên slide); trục X `anh_4b` hiện mốc `2028` thừa thãi; tiêu đề slide hơi dài (2 dòng). |
| **Slide 4B** | `L287–303` / `anh_4b1.png`, `anh_4b2.png` | Ít chữ thừa, dùng cặp *OHLCV + Focus/Context*. | **Lỗi P0 (Mất nhất quán Compound Figure — L11):** Kịch bản ghi chụp `anh_4b2` ở khung **5 năm (`5Y`)**, nhưng ảnh thực tế lại là khung **1 năm (`1Y`, `+103.4%`)**, lệch pha với `anh_4b1` (5 năm) bên trái! Đồng thời `anh_4b2` lặp lại gần như y hệt `anh_4a` ở Slide 4. |
| **Slide Phụ** | `L308–332` | Bố cục 2 cột gọn, có QR code tiện tra cứu. | **Lỗi mạch truyện (L17):** Cắt ngang mạch điều tra gấp rút lúc 8:30 sáng của anh Minh; nội dung thiên về bình luận doanh nghiệp (VinFast/Samsung/Evergrande) không xuất phát từ dữ liệu hệ thống. |
| **Slide 5** | `L337–348` / `anh_5a.png`, `anh_5b.png`, `anh_5c.png` | Bố cục 3 ảnh không nhồi text; `anh_5a.png` đã có đủ nhãn trục Y 5 mã, sắp xếp chuẩn *Ordering of Bars* (`1.19 → 0.69`) và đồng nhất `MWG -0.37`; Violin + Boxplot `anh_5c` trực quan hóa tốt đuôi béo. | **Lỗi P1 còn lại:** `anh_5b` còn 2 dropdown thừa & thiếu 4 nhãn chú thích sự kiện kịch bản kể; `anh_5c` tô `2024–2026` màu xanh lá (lệch ngữ nghĩa cảnh báo rủi ro); tổng độ rộng 2 cột dưới (`0.36 + 0.41 = 0.77`) để thừa nhiều khoảng trắng hai bên. |
| **Slide 6** | `L353–375` / `anh_6a.png`, `anh_6b.png` | `anh_6a` (4-panel Robust STL) sạch sẽ, *Data-Ink Ratio* cao; **`anh_6b.png` mới đạt chuẩn xuất sắc** (Horizontal Bar Chart *Zero-baseline*, *Ordering of Bars*, *Gray + Accent Color* nổi bật 2 thanh cam `USD/VND` `25.53` & `24.29`, *Direct Labeling* đồng nhất thập phân, không rác UI). | **Lỗi P1 còn lại:** `anh_6a` thiếu nhãn 3 cú sốc lịch sử ở tầng Residual (và có thể crop nhẹ khoảng trắng mép phải của `anh_6b.png` để chữ to hơn nữa khi lên slide). |
| **Slide 7** | `L380–403` / `anh_7a.png`, `anh_7b.png`, `anh_7c.png` | `anh_7a` áp dụng *Graded Confidence Bands*; `anh_7b` dùng thang `Viridis_r` an toàn CVD & có số trực tiếp trong ô; **`anh_7c.png` mới đạt chuẩn xuất sắc** (Horizontal Bar Chart 5 nhóm chuẩn *Zero-baseline*, 3 màu nhấn CVD + 2 sắc độ xám, *Direct Labeling* bỏ Legend rời, kèm đường ngoặc `Ngoài nội tại 41.8%` chuẩn L17 Slide 56). | **Lỗi P1 còn lại:** `anh_7a` nhiều chấm tròn màu thừa thãi (*Chart Junk*), cắt chữ Legend (`VNINDEX Level Foreca`), còn nút toggle trên đỉnh & thiếu nhãn số `1,585 / 1,726 / 1,880`; `anh_7b` hiển thị chữ `NaN` thô trên đường chéo và số thập phân không đều (`0` vs `0.005` vs `0.25`). |
| **Slide 8** | `L408–425` / `anh_8a.png`, `anh_8b.png`, `anh_8c.png` | Chống *Hairball* tốt (`16/110` cạnh); `anh_8b` có nét đứt vs nét liền + hộp callout `-7.36%`; `anh_8c` thể hiện xuất sắc *Intellectual Honesty* (L17). | **Lỗi P1:** `anh_8a` chụp thừa thanh slider, checkbox và cụm nút xanh lá PyVis (>35% ảnh), dùng cạnh Đỏ–Xanh lá (lỗi CVD), mũi tên `FEDFUNDS -> VNINDEX` không nổi bật & chữ `SP500` bị mũi tên đè; `anh_8b` chụp thừa tab bar & radio button làm biểu đồ bị nén nhỏ trong khung `3.1cm`. |
| **Slide 9** | `L430–483` | Đỉnh cao **CHANGE (L17)**: 3 thẻ số neo kết hợp 3 khối *Call to Action* rõ ràng, phân màu nhất quán, gọn gàng không *Slideument*. | Không có lỗi nghiêm trọng. Có thể căn chỉnh nhẹ để 3 khối `block` có cùng chiều cao đáy (*Alignment* — L11) cho thẩm mỹ hơn. |
| **Slide 10–12** *(Appendix)* | `L504–579` / `anh_10a–12b.png` | Tách biệt rõ góc nhìn hậu trường (anh Hiếu); `anh_10a.png` mới đã sạch lỗi `<br>` và emoji trong hộp cảnh báo Drift; `anh_12a` minh họa *Trước $\leftrightarrow$ Sau* rất rõ ràng. | **Lưu ý nhỏ trên `anh_10a.png`:** Ảnh đang ở trạng thái trước khi bấm `Retrain VAR` (`Batch Watermark: 2024-12-30`, `470 phiên chờ Retrain`) — nếu muốn khớp kịch bản đã Retrain (`2026-11-23`, `0 phiên`) thì bấm Retrain rồi chụp lại. **Lỗi P1 trên `anh_12b.png`:** 32 dòng bảng nhiệt ép vào `3.7cm` không thể đọc chữ, dùng cặp màu Hồng–Xanh lá (lỗi CVD); `anh_12a` ghi `Diem` thiếu dấu tiếng Việt. |

---

## 4. Đề Xuất Chỉnh Sửa Cụ Thể Theo Mức Độ Ưu Tiên

### 🔴 Nhóm P0 — Bắt Buộc Sửa Ngay (Lỗi chí mạng gây mất điểm trực tiếp)

1. ~~**Chụp lại biểu đồ Beta kép (`anh_5a.png` — Slide 5):**~~ **[ĐÃ HOÀN TẤT ✅]**
   * **[Đã xong]** `anh_5a.png` mới đã hiển thị đầy đủ nhãn trục Y 5 mã (`MWG - Bán lẻ`, `HPG - Thép & Vật liệu`, `VIC - Bất động sản`, `FPT - Công nghệ`, `VCB - Ngân hàng`) nhờ `automargin=True` + khóa `categoryarray`.
   * **[Đã xong]** Sắp xếp chuẩn *Ordering of Bars* (`L10(1)`) theo **Market Beta giảm dần** (`1.19 → 1.09 → 0.97 → 0.85 → 0.69`), kèm bộ chọn 3 chế độ trên Web Dashboard.
   * **[Đã xong]** Đã đồng nhất toàn bộ con số FX Beta của `MWG` thành **`-0.37`** xuyên suốt `anh_5a.png`, Slide 5, Slide 9 (`Slide_ThuyetTrinh_Nhom8.tex`) và `KichBan_ThuyetTrinh_Storytelling_Nhom8.md`.
2. ~~**Thay ảnh chụp bảng Chow Test (`anh_6b.png` — Slide 6) bằng Bảng LaTeX `booktabs` chuẩn L11 (hoặc Bar Chart ngang):**~~ **[ĐÃ HOÀN TẤT ✅]**
   * **[Đã xong]** `anh_6b.png` mới đã chuyển sang **Horizontal Bar Chart** từ `build_chow_test_bar_chart()` (`src/04_decomposition/visualizations.py`, Tab 2 `tabs_business.py`), đạt đầy đủ: *Zero-baseline* (`L11`/`L12`), *Ordering of Bars* (`L10(1)` — `25.53 → 4.00`), *Gray + 1 Accent Color* (`L17`, cam `#EA580C` cho 2 thanh `USD/VND` trên nền xám `#94A3B8`, an toàn CVD), *Direct Labeling* chuẩn xác, không rác UI và không còn mã sự kiện thô.
   * **[Đã xong]** Bảng chi tiết trong expander cũng đã được chuẩn hóa định dạng số và tên sự kiện tiếng Việt.
3. ~~**Thiết kế lại biểu đồ FEVD (`anh_7c.png` — Slide 7):**~~ **[ĐÃ HOÀN TẤT ✅]**
   * **[Đã xong]** `anh_7c.png` mới đã chuyển sang **Horizontal Bar Chart tại chân trời $h = 12$ tháng** từ `build_fevd_bar_chart_plotly()` (`src/05_multidim_var/visualizations.py`), gom 11 biến thành đúng **5 nhóm** (chuẩn `3–5` màu `L11`, an toàn CVD): `Nội tại VN-Index (58.2%, Xám nhạt)`, `S&P 500 (20.7%, Xanh dương)`, `Đồng USD — DXY (8.5%, Cam)`, `Giá dầu WTI (5.3%, Teal)`, và `Vĩ mô khác — 7 biến (7.3%, Xám đậm)`.
   * **[Đã xong]** Bỏ hoàn toàn Legend rời (hết cắt chữ `FEDFUNDS`), gắn **Direct Labeling (`%`)** ngay đầu mỗi thanh cùng **đường ngoặc gom nhóm `Ngoài nội tại 41.8%`** theo đúng kỹ thuật Slide 56 của `L17`.
4. ~~**Sửa lỗi ảnh Appendix `anh_10a.png` (Slide 10):**~~ **[ĐÃ HOÀN TẤT ✅]**
   * **[Đã xong]** Đã sửa lỗi render `<br>` và dọn sạch emoji trong hộp cảnh báo Drift (`tabs_governance.py`) và cập nhật lại ảnh `anh_10a.png` sạch đẹp. *(Lưu ý: ảnh hiện chụp ở trạng thái trước Retrain `Batch Watermark: 2024-12-30 | 470 phiên`; nếu cần khớp đúng câu chữ "đã Retrain `0 phiên`" ở kịch bản Slide 10 thì bấm `Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)` rồi chụp đè lại).*

---

### 🟡 Nhóm P1 — Nên Sửa Để Đạt Chuẩn Xuất Sắc (L8, L11, L12, L14, L17)

1. **Dọn *Chart Junk* & bổ sung *Direct Labeling* trên Fan Chart (`anh_7a.png`) và Granger (`anh_7b.png`):**
   * `anh_7a.png`: Xóa 6 hàng chấm tròn nhiều màu dọc biên dải tin cậy (chỉ giữ đường tâm + 3 dải màu chuyển sắc xám/xanh); sửa cắt chữ Legend; gắn nhãn trực tiếp ở $h=12$ cho 3 mốc trọng tâm: **`1,880`**, **`1,726`**, và **`1,585 (-6.6%)`** (màu cam/đỏ nhấn).
   * `anh_7b.png`: Đổi `NaN` thành `—` (hoặc để trống); định dạng thống nhất 3 chữ số thập phân (`0.000`, `0.005`, `0.250`); đổi nhãn đỉnh thanh màu thành `≥ 0.10`.
2. **Bổ sung *Message Redundancy* (Chú thích sự kiện trực tiếp — L17 Slide 58):**
   * Trên `anh_5b.png` (Tương quan lăn): Dùng TikZ overlay trên Beamer (hoặc `add_annotation` trong Plotly) gắn 3 nhãn ngắn gọn ngay tại các đỉnh/đáy kịch bản nhắc tới: `Cuối 2022: Trái phiếu`, `04 & 07/2025: Thuế quan Mỹ`, `Cuối 2025: Nâng hạng FTSE`.
   * Trên `anh_3a.png` (Nến FPT): Dùng 1 vòng tròn/mũi tên nhấn nhẹ vào cột khối lượng tuần cuối (`67.3M, +83.2%`) để kéo sự chú ý khỏi cột ~150M hồi đầu năm 2026.
   * Trên `anh_6a.png` (STL): Gắn 3 đường gióng đứng mờ đánh dấu `Covid 03/20`, `Fed 03/22`, `Trái phiếu 10/22` ở tầng Residual.
3. **Khắc phục triệt để lỗi Mù màu (CVD) & đồng bộ quy tắc *Gray + 1 Accent Color*:**
   * `anh_5c.png` (Violin): Đẩy 3 chu kỳ cũ (`2015–2019`, `2020–2021`, `2022–2023`) về **màu Xám nhạt** và tô **màu Cam/Đỏ cảnh báo** cho duy nhất chu kỳ **`2024–2026`** (khớp hoàn toàn thông điệp *"đuôi béo nguy hiểm hiện tại"*).
   * `anh_8a.png` (PyVis): Đổi màu cạnh từ Xanh lá/Đỏ sang **Xanh dương (`#0173B2`: Cùng chiều)** và **Cam (`#DE8F05`: Nghịch đảo)** theo chuẩn Okabe–Ito; làm đậm đường dẫn **`FEDFUNDS -> VNINDEX`** kèm nhãn **`p = 0.022`** nổi bật.
   * `anh_12b.png` (ADF/KPSS): Không dán bảng 32 dòng siêu nhỏ lên slide. Lọc chỉ hiển thị **11 dòng tương ứng phép biến đổi cuối cùng được chọn (`★`)** của 11 biến, đổi màu từ Hồng–Xanh lá sang Xanh dương/Teal – Cam (hoặc dựng bảng LaTeX gọn gàng), và sửa `Diem` $\rightarrow$ `Điểm` trên `anh_12a.png`.

---

### 🟢 Nhóm P2 — Tinh Chỉnh Kịch Bản & Bố Cục Beamer (Hoàn thiện chuyên nghiệp)

1. **Xử lý Slide Phụ Vingroup & Tiết chế giọng điệu kịch bản (`L17` *Tone* & *Logical Progression*):**
   * Chuyển **Slide Phụ Vingroup** xuống phần **Appendix** (hoặc bỏ slide, chỉ nói lướt 1 câu chuyển tiếp ở cuối Slide 4B) để không làm đứt mạch cao trào điều tra rủi ro giữa Hồi 1 và Hồi 2, đồng thời tránh lãng phí 30–45 giây trong khung 20 phút rất chặt.
   * Ở lời thoại Slide 5, sửa cụm *"gã đàn ông có thể nói là nguy hiểm và khó lường nhất thế giới hiện đại - Donald Trump"* thành cách diễn đạt chuyên môn, khách quan hơn: *"hai đợt công bố chính sách thuế quan mới của Mỹ vào tháng 4 và tháng 7/2025 gây biến động chính sách mạnh"*.
2. **Tinh chỉnh bố cục Beamer (`Slide_ThuyetTrinh_Nhom8.tex`):**
   * **Slide 1:** Đổi tiêu đề từ `Slide 1 — Tổng Quan Công Việc & Tỷ Trọng Đóng Góp (Nhóm 8)` thành `Kiến Trúc 3 Trụ Cột & Phân Công Đóng Góp Minh Bạch (Nhóm 8)`.
   * **Slide 2:** Tăng chiều cao khung `anh_2a.png` từ `1.5cm` lên `2.0cm` (giảm nhẹ khoảng trắng thừa ở cột dưới) để 4 thẻ KPI đọc rõ hơn; nối đủ mũi tên từ cả 4 khối nguồn trong sơ đồ TikZ vào `Hồ Dữ Liệu Đa Tầng`.
   * **Slide 5:** Mở rộng 2 cột dưới từ `0.36\textwidth` & `0.41\textwidth` lên `0.48\textwidth` & `0.48\textwidth` để căn thẳng lề với mép trang (*Alignment* — L11) và làm 2 biểu đồ dưới to rõ hơn.
   * **Slide 9:** Thêm `\vfill` hoặc đặt `minimum height` đồng đều cho 3 khối hành động để 3 cột thẳng hàng đáy.
   * **Rút gọn `frametitle`:** Các tiêu đề ở Slide 2, 4, 5, 6, 7, 8 đang khá dài (15–18 từ), nên cô đọng về `10–13` từ (1 dòng gọn) để tăng khoảng trống cho biểu đồ mà vẫn giữ trọn tinh thần *Good Title*.
3. **Gợi ý lồng ghép từ khóa học thuật ghi điểm trực tiếp khi thuyết trình / phản biện:**
   * *Slide 1:* Nhắc nhẹ biểu đồ phân công tuân thủ **Zero-baseline (Proportional Ink)**.
   * *Slide 4:* Nhắc **Direct Labeling** (triệt tiêu *Split-Attention Effect*) và so sánh song song 1Y vs 10Y theo nguyên lý **Eyes Beat Memory**.
   * *Slide 7:* Nhắc **Graded Confidence Bands** (phá vỡ ảo giác tất định của dải tin cậy đơn) và thang màu **Viridis** thân thiện người khiếm thị màu (**CVD**).
   * *Slide 8:* Nhắc **lọc ngưỡng $p \le 0.05$ chống Hairball**, chuyển mạch **Martini Glass** (*Author-Driven $\rightarrow$ Reader-Driven*), và **Đạo đức dữ liệu (*Double-Edged Sword*)** ở hộp cảnh báo `>3x`.
