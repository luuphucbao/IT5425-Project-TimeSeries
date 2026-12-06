# KỊCH BẢN THUYẾT TRÌNH & PHẢN BIỆN BÀI TẬP LỚN (IT5425 — NHÓM 8)

> **Học phần:** Quản trị Dữ liệu và Trực quan hóa (IT5425) — SOICT, Đại học Bách khoa Hà Nội  
> **Giảng viên hướng dẫn & Phản biện:** TS. Nguyễn Văn Sơn  
> **Đề tài:** *Hệ Thống Quản Trị Hồ Dữ Liệu Đa Tầng & Trực Quan Hóa Chuỗi Thời Gian: Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính*  
> **Người thuyết trình chính (Đại diện nhóm):** **Lưu Phúc Bảo** (Nhóm trưởng — MSSV: `202416131`) *(trình bày xuyên suốt từ đầu đến cuối; các thành viên đọc kỹ phần có gắn tên mình dưới từng slide để sẵn sàng trả lời khi Thầy hỏi phản biện)*.  
> **Cấu trúc buổi bảo vệ:**
> - **Phần I — Thuyết trình Storytelling with Data (~20 phút | 10 Slides):** Kể một câu chuyện dữ liệu cuốn hút từ góc nhìn người dùng nghiệp vụ (**anh Minh**) qua Slide 1–9 để giải đáp nghịch lý thị trường, và khép lại phần thuyết trình tại **Slide 10 (Lời Cảm Ơn & Kết Thúc)**.
> - **Phần II — Phản biện Giảng viên (Mở đầu bằng Slide 11 — Sơ đồ Luồng HTML + Hỏi – Đáp Kỹ thuật Chuyên sâu):** Trước khi đi vào hỏi – đáp, đại diện nhóm mở **Slide 11** gắn sẵn đường link tới **Bộ 2 Sơ đồ Luồng Hoạt Động Tương Tác HTML** để trình bày mạch kiến trúc hệ thống và ý nghĩa từng nút; sau đó cả 7 bạn sẵn sàng trả lời chất vấn chuyên sâu theo 3 Trụ cột.

---

# PHẦN I: KỊCH BẢN THUYẾT TRÌNH STORYTELLING WITH DATA (20 PHÚT)

## 🎯 Bối Cảnh & Sợi Dây Kể Chuyện (Chuẩn L17 — *Data + Visualization + Narrative $\rightarrow$ CHANGE*)

* **Nhân vật chính (Persona):** **Anh Minh** — Giám đốc Quản lý Rủi ro Danh mục tại một Quỹ Đầu tư ở Hà Nội.
* **Thời điểm mở màn:** **8:30 sáng thứ Ba, ngày 24/11/2026** — chỉ còn 30 phút nữa là đến giờ mở cửa sàn HOSE (9:00) và cuộc họp Ủy ban Đầu tư đầu ngày.
* **Câu hỏi trung tâm (The Dramatic Hook):**
  > *"Trên bề mặt, **VN-Index chốt phiên qua ở `1,697.14` điểm** (`+0.49%`), còn **S&P 500 vừa tăng sốc `+4.73%` lên `7,237.17` điểm rạng sáng nay** nhờ tin bất ngờ Jensen Huang trở lại ghế CEO Nvidia. Nhưng tại sao giữa cú bật bất thường đó, 'con cưng công nghệ' **FPT lại bốc hơi gần 60% từ đỉnh xuống `46,850`đ**, **VCB mất `-17.3%` trong 90 phiên**, trong khi **VIC lại tăng hơn 12 lần lên `245,700`đ**? Khi **tỷ giá USD/VND neo trên `25,700`đ**, **giá dầu WTI giật về `79.86` USD (`-4.91%`)** và Wall Street đảo chiều cực đoan (`-3.70%` rồi `+4.73%`), danh mục của Quỹ đang thực sự khỏe mạnh hay đang rạn nứt ngầm — và anh Minh phải quyết định thế nào trước 9:00 sáng?"*
* **Nhịp điệu & Nguyên tắc trình bày (theo Bài giảng L17):**
  * **Chuyển từ Exploratory sang Explanatory:** Khán giả (Thầy và lớp) không cần xem 10 bảng số liệu; mỗi slide chỉ truyền tải **1 thông điệp sắc bén**.
  * **Good Title:** Mọi tiêu đề slide là **một kết luận trực diện**, tuyệt đối không đặt tiêu đề thụ động kiểu *"Biểu đồ 5 cổ phiếu"*.
  * **Gray + 1 Accent Color:** Đẩy bối cảnh về màu xám trung tính để thông điệp chính tự bật sáng (*Pop-out*).
  * **Tránh *Slideument*:** Slide tối giản chữ, ưu tiên con số khổng lồ (*Simple Text*), biểu đồ sạch nhiễu và chuyển mượt sang màn hình Web Dashboard trực tiếp.

### ⏱️ Bản Đồ Thời Gian (10 Slides Thuyết Trình + Slide 11 Mở Đầu Phản Biện)

| Mốc thời gian | Thời lượng | Slide | Hồi truyện | Điểm nhấn chuyên môn lồng ghép |
| :---: | :---: | :---: | :--- | :--- |
| **00:00 – 01:30** | 1.5 phút | **Slide 1** | Mở đầu & Phân công | Tổng quan đề tài & `%` đóng góp (`34%` + `6 × 11%`) |
| **01:30 – 03:30** | 2.0 phút | **Slide 2** | **Hồi 1 (Beginning)** | Cú sốc sáng 24/11/2026 & Giá trị dữ liệu hợp nhất đa nguồn *(Nhấn Phần 1)* |
| **03:30 – 04:45** | 1.25 phút | **Slide 3** | Hồi 1 | Giải mã cú sập `FPT`: Điều chỉnh nhẹ hay bán tháo thật? *(Phần 2)* |
| **04:45 – 06:15** | 1.5 phút | **Slide 4** | Hồi 1 | Cuộc đảo ngôi `FPT` vs. `VIC` & Cái bẫy điểm neo *(Nhấn Phần 6)* |
| **07:00 – 09:00** | 2.0 phút | **Slide 5** | Hồi 1 | ADN rủi ro 5 ngành & Ảo tưởng bình quân *(Nhấn Phần 6)* |
| **09:00 – 11:30** | 2.5 phút | **Slide 6** | **Hồi 2 (Middle)** | Xu thế thực vs. Mùa vụ & Điểm gãy cấu trúc tỷ giá *(Phần 4)* |
| **11:30 – 14:30** | 3.0 phút | **Slide 7** | Hồi 2 | Bản đồ quyền lực: ~39% rủi ro từ quốc tế (~42% vĩ mô) *(Phần 5)* |
| **14:30 – 18:00** | 3.5 phút | **Slide 8** | **Hồi 3 (End / Climax)** | Phòng thí nghiệm khủng hoảng What-if & Mạng lưới rủi ro *(Phần 7 + Demo Web)* |
| **18:00 – 20:00** | 2.0 phút | **Slide 9** | Kết bài (**CHANGE**) | Quyết định 9:00 sáng & Đạo đức dữ liệu *(L17)* |
| **20:00 – 20:30** | ~0.5 phút | **Slide 10** | **Kết thúc thuyết trình** | Lời cảm ơn & sẵn sàng bước vào phần phản biện theo 3 Trụ cột |
| **Đầu Phản biện** | ~2.0–2.5 phút | **Slide 11** | **Mở đầu Phản biện** | Mạch kiến trúc hệ thống 2 chế độ qua Sơ đồ HTML (giải thích từng nút, không cần mở `Explain`) |

---

## Slide 1 (00:00 – 01:30 | 1.5 phút): Mở Đầu, Tổng Quan Công Việc & Phân Công Nhóm
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Lưu Phúc Bảo** *(Điều phối chung, tổng quan 3 trụ cột)* — **Cả nhóm** nắm rõ phạm vi & `%` đóng góp của mình.

### 🖥️ Thông tin hiển thị trên Slide 1
* **Tiêu đề chính:** *Hệ Thống Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính (2015–2026)*
* **Phụ đề:** Nhóm 8 — Học phần IT5425: Quản trị Dữ liệu và Trực quan hóa
* **Bố cục 2 cột tối giản:**
  * **Cột trái (Sơ đồ 3 Trụ cột công việc tổng quan):**
    1. *Trụ cột Dữ liệu & Chất lượng:* Thu thập đa nguồn (11 chỉ số vĩ mô–thị trường + 5 cổ phiếu trụ cột HOSE), đồng bộ lịch sử 10 năm & luồng thời gian thực, kiểm toán dữ liệu sạch.
    2. *Trụ cột Phân tích & Mô hình:* Chuẩn hóa toán học, bóc tách xu thế–mùa vụ & điểm gãy lịch sử, xây dựng mô hình kinh tế lượng đa biến & dự báo bất định.
    3. *Trụ cột Trực quan hóa & Ra quyết định:* Giám sát thị trường–ngành, phòng giả lập kịch bản *What-if* và Web Dashboard kể chuyện dữ liệu.
  * **Cột phải (Bảng phân công & Tỷ trọng đóng góp — Thanh ngang chuẩn Zero-baseline):**
    * **Lưu Phúc Bảo (Nhóm trưởng — Phần 1, Phần 6, Master Slide & Điều phối):** **`34%`** *(tô màu Navy đậm nổi bật)*
    * **Nguyễn Thành Long (Phần 2 — Quản trị Chất lượng Dữ liệu):** **`11%`**
    * **Vũ Hoàng Dương (Phần 3 — Biến đổi & Chẩn đoán Tính dừng):** **`11%`**
    * **Nguyễn Minh Tuấn (Phần 4 — Phân rã Xu thế, Mùa vụ & Điểm gãy):** **`11%`**
    * **Đỗ Hồng Đức (Phần 5 — Mô hình Đa biến & Dự báo Bất định):** **`11%`**
    * **Trần Quang Huy (Phần 7 — Giả lập What-if & Mạng lưới Rủi ro):** **`11%`**
    * **Nguyễn Hữu Dũng (Phần 8 — Thiết kế & Xây dựng Web Dashboard):** **`11%`**

### 🎙️ Lời thoại thuyết trình (Script)
> "Em xin kính chào Thầy Sơn và các bạn. Em là **Lưu Phúc Bảo**. Hôm nay em xin thay mặt nhóm 8 trình bày sản phẩm bài tập lớn môn Quản trị Dữ liệu và Trực quan hóa của nhóm em.
>
> Trên slide đầu tiên là bức tranh tổng quan công việc của Nhóm 8 gồm 7 thành viên: em đảm nhận điều phối chung cùng mảng Dữ liệu nguồn (Phần 1) và Giám sát Thị trường – Ngành (Phần 6) với tỷ trọng đóng góp **34%**; sáu thành viên còn lại — Long, Dương, Tuấn, Đức, Huy và Dũng — mỗi bạn phụ trách trọn vẹn một phân hệ từ kiểm toán chất lượng, xử lý thống kê, mô hình hóa đến giả lập kịch bản và thiết kế giao diện web, chiếm **11%** mỗi người.
>
> Bài thuyết trình của nhóm em sẽ không đi quá sâu vào kỹ thuật — chi tiết kiến trúc hệ thống và cụ thể đóng góp của từng thành viên bọn em xin phép dành cho phần phản biện phía sau. Trong phần thuyết trình, em mời Thầy và các bạn theo chân **một người dùng thật**, vào **một buổi sáng đầy sóng gió của thị trường**, để xem hệ thống web của Nhóm 8 giúp anh ấy biến hàng chục nghìn con số rời rạc thành quyết định hành động như thế nào."

---

## Slide 2 (01:30 – 03:30 | 2.0 phút): Hồi 1.1 — Cú Sốc 8:30 Sáng & Sức Mạnh Dữ Liệu Hợp Nhất Đa Nguồn *(Nhấn mạnh Phần 1)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Lưu Phúc Bảo** *(Phần 1 — Hợp nhất đa nguồn, chuẩn hóa múi giờ & SQL KPI)* + **Nguyễn Hữu Dũng** *(Phần 8 — Giao diện 4 thẻ Executive KPI Header)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"S&P 500 bất ngờ tăng sốc `+4.73%` nhờ tin Nvidia, nhưng `FPT` vẫn mất `-16.8%` — Hồi phục thật hay nhiễu sự kiện?"*
* **Ảnh cần chụp từ Web Dashboard (`streamlit run src/08_web_dashboard/app.py`, giữ nguyên chế độ mặc định `Phân tích Nghiệp vụ`):**
  1. **Ảnh 2A — Dải 4 thẻ KPI Header sáng `24/11/2026`:**
     * *Thao tác trên Web:* Mở thẳng trang chủ ở `Phân tích Nghiệp vụ` $\to$ **Chụp trọn dải 4 thẻ KPI Header ở đỉnh trang** *(hiển thị đồng thời: `VN-Index: 1,697.14 (+0.49%)`, `Tỷ Giá USD/VND: 25,705 (+20.26% tích lũy)`, thẻ viền đỏ **`Cảnh Báo Cú Sốc Bluechip: FPT -16.79% (30 phiên)`**, và `Chỉ Số S&P 500: 7,237.17 (+4.73%)`)*.
* **Cách dàn lên Slide:** Đặt **Ảnh 2A** lớn ở nửa trên (khoanh nổi bật sự đối lập bất thường: `S&P 500 7,237.17 (+4.73%)` tăng sốc sau chuỗi giảm vs. thẻ viền đỏ `FPT -16.79%` và `USD/VND 25,705`). Nửa dưới chia 2 cột: bên trái tóm tắt bối cảnh 8:30 sáng, bên phải đặt sơ đồ 4 nguồn rời rạc (*VN-Index & 5 Ngành – Wall Street – Tỷ giá USD/VND – Dầu WTI & Vĩ mô*) hội tụ về Hồ Dữ Liệu Đa Tầng $\to$ 4 Thẻ KPI kèm hộp câu hỏi Hook.

### 🎙️ Lời thoại thuyết trình (Script)
> "Hãy đặt mình vào vị trí của **anh Minh** — Giám đốc Quản lý Rủi ro của một Quỹ đầu tư tại Hà Nội. Đồng hồ điểm **8:30 sáng thứ Ba, ngày 24/11/2026**. Chỉ còn 30 phút nữa là cuộc họp Ủy ban Đầu tư đầu ngày bắt đầu.
>
> Có hai khái niệm ở đây mình xin phép giải thích ngắn: **VN-Index** là chỉ số đại diện cho toàn bộ thị trường chứng khoán Việt Nam, còn **S&P 500** là chỉ số đại diện cho 500 tập đoàn lớn nhất của thị trường chứng khoán Mỹ.
>
> Trước đây, để nắm nhịp thị trường đầu ngày, anh Minh phải mở rời rạc 4 trang web khác nhau: một trang xem VN-Index và cổ phiếu Việt Nam chốt phiên chiều qua, một trang xem chứng khoán Mỹ vừa đóng cửa rạng sáng nay theo giờ New York, một trang dò tỷ giá, và tự ngồi đối chiếu chéo múi giờ lẫn ngày nghỉ lễ giữa các sàn. Nhưng sáng nay, anh Minh chỉ cần mở **một màn hình duy nhất** — và dải **4 thẻ thông tin đầu trang** chụp từ Web của nhóm em lập tức phát ra tín hiệu **bất thường**:
> - Nhìn vào thẻ đầu tiên, **VN-Index chốt phiên hôm qua (23/11) ở mức `1,697.14` điểm (`+0.49%`)** — bề mặt trông khá yên ả.
> - Thế nhưng ở thẻ thứ tư, **S&P 500 vừa tăng dựng đứng `+4.73%` (`+326.78` điểm) lên `7,237.17` điểm** rạng sáng nay! Đây là một **cú giật cực kỳ bất thường**: chỉ mới cuối tuần trước S&P 500 còn lao dốc trong chuỗi 7 phiên giảm liên tiếp, tự dưng đêm qua bật vọt mạnh nhất kể từ đầu năm, lý do là vì 1 tin tức gây sốc: Nvidia tái bổ nhiệm Jensen Huang làm CEO chỉ sau hơn 1 tuần từ chức.
> - Trong khi đó ở thẻ thứ ba, nội tại danh mục Việt Nam vẫn bật **viền đỏ rực cảnh báo cú sốc `FPT`**: cổ phiếu từng là 'con cưng công nghệ' đã bốc hơi **`-16.79%` chỉ trong 30 phiên**, còn **tỷ giá USD/VND vẫn neo cao ở `25,705` đồng**.
>
> *(Dừng 2 giây — Pause for impact)*
>
> Giá trị đầu tiên mà **nền tảng dữ liệu hợp nhất đa nguồn** mang lại cho anh Minh nằm ngay ở bức ảnh này: mọi biến số từ Việt Nam (`UTC+7`) đến Mỹ (`EST`) đều được chuẩn hóa múi giờ và đặt lên cùng một mặt bằng so sánh. Giữa những tín hiệu trái chiều này, câu hỏi anh Minh phải giải mã ngay trước 9 giờ sáng là: **Mốc `1,697` điểm kia là sức khỏe thật của thị trường Việt Nam — hay chỉ là một 'ảo ảnh chỉ số' đang che giấu rạn nứt cả từ bên trong lẫn bên ngoài?**"

---

## Slide 3 (03:30 – 04:45 | 1.25 phút): Hồi 1.2 — Giải Mã Cú Sập `FPT`: Điều Chỉnh Nhẹ Hay Bán Tháo Thật? *(Điểm nhấn Phần 2)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Nguyễn Thành Long** *(Phần 2 — Chất lượng dữ liệu nền sạch & trung thực)* + **Lưu Phúc Bảo** *(Phần 6 — Biểu đồ nến tuần OHLCV & Volume trên Tab 1)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"Không phải nhịp điều chỉnh nhẹ: `FPT` xuyên thủng dải biên dưới về `45,000`đ với khối lượng bán đột biến `+83.2%` (`67.3 triệu` cp)"*
* **Ảnh cần chụp từ Web Dashboard (giữ nguyên `Phân tích Nghiệp vụ` $\to$ `Tab 1: Thị Trường & 5 Ngành`):**
  1. **Ảnh 3A — Nến Tuần `FPT` & Hộp nhận định kỹ thuật:**
     * *Thao tác trên Web:* Sidebar chọn `5 Năm (5Y)` $\to$ `Tab 1` $\to$ sub-tab `Diễn Biến Giá & Nến Kỹ Thuật OHLCV` $\to$ `Chọn tài sản khảo sát: FPT`, `Độ phân giải nến: Tuần (W)` $\to$ tick chọn `SMA`, `Bollinger` và `Sự kiện` $\to$ **Chụp biểu đồ nến + Volume kèm hộp `Nhận định Diễn biến Kỹ thuật` bên dưới** *(hiển thị tuần chốt `20/11/2026` đóng cửa tại `45,000.00 VND (-10.18%)`, khối lượng đột biến `67.3 triệu cp (+83.2% so với TB 20 phiên)`, thị giá lùi dưới dải dưới Bollinger Bands `47,493.51` và biến động `65.72%`)*.
* **Cách dàn lên Slide:** Đặt duy nhất **Ảnh 3A** chiếm trọn toàn bộ chiều ngang và không gian chính của Slide (không thêm chữ thừa) để khán giả tập trung hoàn toàn vào đường giá xuyên thủng dải dưới Bollinger và cột khối lượng đột biến.

### 🎙️ Lời thoại thuyết trình (Script)
> "Thấy thẻ cảnh báo đỏ **`FPT -16.79%`** trên đầu trang, câu hỏi đầu tiên một người quản lý danh mục đặt ra là: **'Cú giảm này chỉ là nhịp điều chỉnh kỹ thuật nhẹ với thanh khoản cạn dần để rũ bỏ, hay thực sự là một đợt bán tháo quyết liệt của dòng tiền lớn?'**
>
> Ngay tại **Tab 1**, anh Minh mở biểu đồ nến tuần của **FPT** lên kiểm chứng. Câu trả lời hiện ra rành mạch ngay trên đồ thị và hộp nhận định bên dưới: đường giá không chỉ rơi xuống dưới cả hai đường trung bình dài hạn mà còn **xuyên thủng dải biên dưới về mức `45,000` đồng (`-10.18%` chỉ trong 1 tuần)** — và đáng báo động nhất, cột thanh khoản đi kèm **bùng nổ lên `67.3 triệu` cổ phiếu, tăng vọt `+83.2%` so với trung bình 20 phiên**! Đó là dấu hiệu rõ ràng của lực bán chủ động từ dòng tiền lớn, chứ không phải một nhịp rung lắc thông thường.
>
> Nếu tìm hiểu, nguyên nhân khiến FPT bị xả mạnh cũng khá rõ: thực tế công ty vẫn làm ăn có lãi và tăng trưởng, nhưng vì FPT phụ thuộc nhiều vào mảng gia công phần mềm (outsource), nên khi AI làm code ngày càng mạnh, nhà đầu tư lo ngại đơn hàng tương lai bị ảnh hưởng nên ồ ạt bán ra.
>
> Vậy là rõ FPT bị bán tháo thật rồi. Lúc này anh Minh lập tức đặt câu hỏi tiếp theo: **liệu đây chỉ là câu chuyện riêng của nhóm công nghệ, hay các ngành lớn khác cũng đang suy yếu — và ai đang gánh cho VN-Index giữ mốc `1,700` điểm?**"

---

## Slide 4 (04:45 – 06:15 | 1.5 phút): Hồi 1.3 — Cuộc Đảo Ngôi `FPT` vs. `VIC` & "Cái Bẫy Điểm Neo" *(Nhấn mạnh Phần 6)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Lưu Phúc Bảo** *(Phần 6 — Phân hóa 5 ngành, Base-100 / Excess Return & Cái bẫy điểm neo trên Tab 1)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"VN-Index đi ngang gần `1,700` điểm trong 1 năm qua che giấu sự phân hóa cực đoan: 4/5 mã đầu ngành đều tụt lại, riêng `VIC` bứt phá `+103.4%`"*
* **Ảnh cần chụp từ Web Dashboard (giữ nguyên `Phân tích Nghiệp vụ` $\to$ `Tab 1: Thị Trường & 5 Ngành`):**
  1. **Ảnh 4A — Bức tranh 1 năm gần nhất (`1 Năm (1Y)`):**
     * *Thao tác trên Web:* Sidebar $\to$ `Khoảng Thời Gian Khảo Sát` bấm chọn **`1 Năm (1Y)`** $\to$ tại Tab 1 chọn sub-tab `Phân Hóa Sức Mạnh & Độ Nhạy Beta 5 Ngành` $\to$ radio `Lợi suất vượt trội lũy kế vs VN-Index (Excess Return %)` $\to$ `Tiêu điểm phân tích (Focus)` chọn `Tất cả` $\to$ **Chụp biểu đồ đường kèm hộp nhận định bên dưới** *(thấy rõ chỉ có **`VIC` vượt trội `+103.4%`**, trong khi cả 4 mã còn lại đều âm: **`FPT -49.1%`**, **`HPG -17.4%`**, **`VCB -15.5%`**, **`MWG -9.7%`**)*.
  2. **Ảnh 4B — Đối chiếu dài hạn 10 năm (`Toàn Bộ Dữ Liệu (2015–Hiện tại)`):**
     * *Thao tác trên Web:* Sidebar $\to$ bấm chọn **`Toàn Bộ Dữ Liệu (2015–Hiện tại)`** $\to$ giữ nguyên sub-tab và chế độ `Excess Return %` $\to$ **Chụp biểu đồ đường** *(thấy rõ thứ tự đảo lộn hoàn toàn: **`FPT` vẫn dương `+412.2%`**, **`MWG +440.4%`**, **`HPG +361.1%`**, **`VCB +211.9%`** và **`VIC +2,087.1%`**)*.
* **Cách dàn lên Slide:** Đặt **Ảnh 4A** (bên trái, nhãn *"1 năm qua: 4/5 mã đầu ngành tụt lại, riêng VIC bứt phá +103.4%"*) và **Ảnh 4B** (bên phải, nhãn *"Nhìn 10 năm: Thứ hạng đảo chiều khi đổi điểm neo"*) song song thật thoáng mắt — chỉ giữ đúng 2 biểu đồ đối lập để tạo hiệu ứng thị giác mạnh nhất.

### 🎙️ Lời thoại thuyết trình (Script)
> "Câu trả lời nằm ngay ở biểu đồ **Sức mạnh Tương đối 5 Ngành (Phần 6)**, đối chiếu **5 mã đầu ngành tiêu biểu cho 5 nhóm ngành lớn** trên sàn: Ngân hàng (`VCB`), Công nghệ (`FPT`), Thép (`HPG`), Bất động sản (`VIC`) và Bán lẻ (`MWG`). Để nhìn rõ nhóm nào đang thắng thị trường, biểu đồ kéo phẳng VN-Index thành trục chuẩn `0%` ở giữa: đường nào nằm trên là vượt trội thị trường, đường nào nằm dưới là tụt hậu.
>
> Và trên **ảnh bên trái — khung thời gian `1 năm gần nhất`** — sự phân hóa hiện ra rất gắt:
> - Suốt 1 năm qua, VN-Index chỉ nhích nhẹ `+1.75%`. Nhưng trong 5 mã đầu ngành này, **chỉ duy nhất `VIC` bứt phá hơn gấp đôi (`+103.4%` vượt trội chỉ số)** — đóng vai trò đầu tàu giữ nhịp cho chỉ số chung.
> - Trong khi đó, **cả 4 mã đại diện còn lại đều tụt lại phía sau thị trường** — nặng nhất là **`FPT` giảm tới `-49.1%`**, theo sau là Thép (`HPG -17.4%`), Ngân hàng (`VCB -15.5%`) và Bán lẻ (`MWG -9.7%`).
>
> Thế nhưng khi anh Minh bấm chuyển bộ lọc sang **khung 10 năm ở ảnh bên phải**, toàn bộ thứ hạng lập tức đảo chiều: `FPT` từ kẻ đội sổ lại hiện lên ở nhóm tăng `+412%`! Đó chính là **'Cái bẫy điểm neo'**: chỉ cần chọn ngày bắt đầu khác đi, bức tranh thắng – thua thay đổi hoàn toàn!"

---

## Slide Phụ (Nói thêm ~30 giây sau Slide 4): Góc Nhìn Kinh Tế — Vì Sao Vingroup Dồn Toàn Lực Cho VinFast?
> 👤 **Thành viên phụ trách chuyên môn:** **Lưu Phúc Bảo** *(Storytelling mở rộng ngoài lề)*.

### 🖥️ Chỉ dẫn thiết kế Slide (Slide minh họa ngoài lề — không cần chụp từ Web)
* **Good Title (đặt trên đỉnh Slide):** *"Không có nền kinh tế nào đi xa nếu chỉ dựa vào đất đai: Cú đặt cược vào sản xuất công nghệ cao"*
* **Bố cục 2 cột tối giản:**
  * **Cột trái (3 ý chính ngắn gọn):**
    * Rút khỏi mảng bán lẻ (`VinMart`), dừng sản xuất điện thoại (`VinSmart`) để dồn toàn bộ nguồn lực cho **`VinFast`**.
    * Chấp nhận giai đoạn cổ phiếu `VIC` chịu áp lực nặng trong ngắn hạn để theo đuổi công nghiệp sản xuất.
    * Tín hiệu tích cực cho nền kinh tế thực, thay vì chỉ xoay quanh bất động sản thuần túy.
  * **Cột phải (QR Code + Link Clip tham khảo):**
    * *Video:* **"Vì Sao Vingroup Trở Thành Thế Lực Kinh Tế Số 1 Việt Nam?"** (*CD Media - Why?*)
    * *Link:* `https://www.youtube.com/watch?v=sUwAxH-1jFk`

### 🎙️ Lời thoại thuyết trình (Script)
> "Em có gắn ở đây một clip phân tích rất hay về việc tại sao Vingroup dồn toàn lực cho VinFast. Thực sự mình thấy góc nhìn này rất ý nghĩa: không có nền kinh tế nào phát triển bền vững nếu chỉ dựa vào đất đai hay phân lô bán nền, nên việc một doanh nghiệp lớn dám đánh đổi ngắn hạn để làm công nghiệp công nghệ cao là điều rất tích cực cho Việt Nam. Liệu chúng ta có thể chuyển dịch từ thâm dụng tài nguyên đất đai sang thâm dụng công nghệ? Thế giới đã nhìn thấy SamSung làm được, nhưng cũng chứng kiến Evergrande sụp đổ vì đòn bẩy quá lớn. Vingroup đang đứng ngay giữa lằn ranh đó. Trong canh bạc này, không chỉ ông Vượng mà cả nền kinh tế Việt Nam đang dõi theo từng bước lăn bánh của VinFast. Thầy và các bạn có thể xem thêm qua link trên slide sau buổi hôm nay ạ.
>
> Giờ mình quay lại mạch chính."

---

## Slide 5 (07:00 – 09:00 | 2.0 phút): Hồi 1.4 — "ADN Rủi Ro" 5 Ngành & Ảo Tưởng Bình Quân *(Nhấn mạnh Phần 6)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Lưu Phúc Bảo** *(Phần 6 — Market/FX Beta 5 ngành, Tương quan lăn 60 phiên & Phân phối Violin đuôi béo trên Tab 1)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"Trong chu kỳ biến động tỷ giá 5 năm gần đây, HPG & MWG nhạy thị trường và tỷ giá nhất, còn phân phối lợi suất đang ẩn chứa 'đuôi béo' cực đoan"*
* **Ảnh cần chụp từ Web Dashboard (ở `Phân tích Nghiệp vụ` $\to$ `Tab 1: Thị Trường & 5 Ngành`, Sidebar chọn `5 Năm (5Y)` hoặc `Toàn Bộ Dữ Liệu (2015–Hiện tại)`):**
  1. **Ảnh 5A — Cột Beta Kép (`Market Beta` & `FX Beta` 5 Ngành):**
     * *Thao tác trên Web:* Giữ khung `5 Năm (5Y)` trên Sidebar, tại sub-tab `Phân Hóa Sức Mạnh & Độ Nhạy Beta 5 Ngành` cuộn xuống mục `Ma trận Độ nhạy Vĩ mô & Hệ số Beta Thị trường (5 Nhóm Ngành)`, giữ chế độ sắp xếp mặc định **`Market Beta giảm dần`** *(hoặc chuyển sang `FX Beta âm sâu nhất` nếu muốn nhấn mạnh tỷ giá)* $\to$ **Chụp riêng biểu đồ cột kép `1. Độ nhạy Market Beta (VNI) & FX Beta (USD/VND)` ở bên trái kèm đầy đủ nhãn trục Y 5 mã** *(không lấy Heatmap tương quan vĩ mô bên phải và không lấy thanh radio chọn chế độ)*.
  2. **Ảnh 5B — Tương quan lăn `VNINDEX vs SP500`:**
     * *Thao tác trên Web:* Giữ khung `5 Năm (5Y)` trên Sidebar, cuộn xuống khu vực `Phân tích Chuyên sâu`, cột trái `Tương Quan Đa Tài Sản` $\to$ chọn `Cửa sổ lăn tương quan (W): 60` $\to$ mở sub-tab `Tương quan Lăn`, chọn `Tài sản 1: VNINDEX`, `Tài sản 2: SP500` $\to$ **Chụp biểu đồ đường** *(chỉ rõ 2 nhịp tụt âm mạnh vào cuối năm 2022 và cuối năm 2025)*.
  3. **Ảnh 5C — Phân phối đuôi dày (`Violin Chu kỳ`):**
     * *Thao tác trên Web:* Tại cột phải `Phân Phối & Rủi Ro Đuôi` (chọn `Toàn Bộ Dữ Liệu (2015–Hiện tại)` trên Sidebar để thấy đủ 4 chu kỳ, tài sản `VNINDEX`), mở sub-tab `Violin Chu kỳ` $\to$ **Chụp biểu đồ Violin 4 chu kỳ** *(kèm xem nhanh số ở sub-tab `Bảng Thống kê Bậc cao` để ghi nhớ ý chính: `CVaR 95% Covid: -4.04% | Độ nhọn Kurtosis giai đoạn gần đây tăng vọt lên 7.87`)*.
* **Cách dàn lên Slide:** Bố cục 3 ảnh sạch chữ (bỏ khối tóm tắt chữ để nhường không gian cho biểu đồ): nửa trên đặt **Ảnh 5A** căn giữa; nửa dưới đặt **Ảnh 5B** (trái) và **Ảnh 5C** (phải) song song cùng chiều cao.

### 🎙️ Lời thoại thuyết trình (Script)
> "Hiệu suất quá khứ ở Slide 4 mới cho anh Minh biết mã nào đã tăng hay giảm, nhưng **chưa trả lời được câu hỏi quan trọng nhất lúc 8:30 sáng: nếu hôm nay thị trường rung lắc hoặc tỷ giá USD/VND đang neo `25,705`đ tiếp tục tăng nóng, ngành nào trong danh mục sẽ 'dính đòn' nặng nhất?** Để đo trực tiếp **độ nhạy rủi ro** đó trong chu kỳ biến động tỷ giá 5 năm gần đây (`2021–2026`), anh Minh mở **biểu đồ Beta kép** ở nửa trên slide. Nhóm áp dụng quy tắc sắp xếp cột theo độ lớn (*Ordering of Bars*) giảm dần theo độ nhạy thị trường để nhận diện thứ hạng ngay lập tức, đồng thời trên web hỗ trợ chuyển sang sắp theo FX Beta hoặc cố định theo mã để giữ ổn định vị trí khi tua thời gian:
> - **Thép (`HPG`) và Bán lẻ (`MWG`)** là hai nhóm **nhạy hơn thị trường chung** (hệ số thị trường trên `1.0`: thị trường lên thì bứt mạnh, nhưng khi thị trường xấu cũng rơi sâu hơn). Đáng ngại hơn, cột tỷ giá của hai nhóm này lại **âm sâu nhất (`-0.39` và `-0.37`)** — **cứ mỗi lần USD tăng nóng thì hai nhóm này dễ hụt hơi nhất**, do áp lực chi phí nhập khẩu ở Thép và sức mua suy yếu ở Bán lẻ.
> - Ngược lại, **FPT** bình thường thuộc nhóm **'điềm tĩnh' hơn thị trường**. Vì vậy, việc một cổ phiếu vốn ít biến động như FPT lại sập tới `-49%` trong năm qua cho thấy đây là cú sốc bất thường, không thể xem nhẹ.
> - Tương tự, **VCB** là mã ít biến động theo thị trường nhất (`0.69`) vì là ngân hàng đầu ngành có 75% vốn Nhà nước, nên ít bị bán tháo hơn.
>
> Nắm được mã nào nhạy nhất trong danh mục rồi, anh Minh tiếp tục soi xuống hai biểu đồ bên dưới để kiểm tra **hai rủi ro ngầm từ thị trường chung**: liệu nhịp tăng sốc của chứng khoán Mỹ đêm qua có kéo được VN-Index đi lên, và độ êm ả quanh mốc `1,700` điểm gần đây có đang che giấu những phiên giật bất ngờ hay không:
> - **Ảnh dưới bên trái (Tương quan lăn 60 phiên):** đường tương quan trượt liên tục từng 60 phiên dọc trục thời gian — đập tan suy nghĩ 'Mỹ xanh là Việt Nam xanh'! Hai lần đường này cắm sâu xuống vùng âm — **cuối 2022** vì ở Việt Nam thì cú sốc trái phiếu nội địa (bà Trương Mỹ Lan) và ở Mỹ tăng do lạm phát dollar giảm, và **cuối 2025 (`-0.30`)** quanh sự kiện **FTSE nâng hạng chứng khoán Việt Nam từ Thị trường Cận biên lên Thị trường Mới nổi Thứ cấp**. Ngược lại, biểu đồ còn lộ rõ **hai cột nhọn giữa năm 2025**: **đầu tháng 4/2025** tương quan vọt thẳng lên **`+0.49`** rồi giật xuống còn **đầu tháng 7/2025** chạm đáy **`-0.30`** rồi sau đó lại giật lên, lý do là vì 2 mốc này gắn với gã đàn ông có thể nói là nguy hiểm và khó lường nhất thế giới hiện đại - Donald Trump - đây chính là hai mốc thời gian mà ông Trump áp thuế quan lên hàng hóa Việt Nam.
> - **Ảnh dưới bên phải (Biểu đồ phân phối 4 chu kỳ):** bóc trần một sự thật đáng ngại của giai đoạn **`2024–2026`**. Nhìn trung bình mỗi ngày VN-Index chỉ nhích quanh **`+0.06%`** rất hiền, nhưng chiếc 'đàn violin' ở chu kỳ gần nhất lại có thân hẹp và **hai đầu kéo dài cực đoan nhất trong cả 10 năm qua** (độ nhọn vượt cả thời Covid). Điều đó cảnh báo anh Minh: thị trường bây giờ có thể bình lặng nhiều ngày quanh `1,697` điểm, nhưng sẵn sàng tung ra những phiên giật sốc bất ngờ khiến danh mục trở tay không kịp.
>
> Thấy thị trường dạo này rất dễ giật sốc như vậy, anh Minh bấm sang **Tab 2** để kiểm tra hai chuyện sát sườn: **đang cuối tháng 11 rồi, liệu có thực sự có 'sóng cuối năm' để bấu víu không — và nhìn lại các cơn bão 10 năm qua, biến số vĩ mô nào mới là chỗ biến động dữ dội nhất mỗi khi thị trường gặp biến?**"

---

## Slide 6 (09:00 – 11:30 | 2.5 phút): Hồi 2.1 — Cơn Sóng Ngầm: Xu Thế Thực & Điểm Gãy Tỷ Giá *(Điểm nhấn Phần 4)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Nguyễn Minh Tuấn** *(Phần 4 — Phân rã Robust STL 4 tầng & Kiểm định gãy cấu trúc Chow Test trên Tab 2)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"Khi Fed tăng lãi suất và khủng hoảng trái phiếu nổ ra, Tỷ giá USD/VND mới là biến số bị 'bẻ gãy cấu trúc' dữ dội nhất"*
* **Ảnh cần chụp từ Web Dashboard (ở `Phân tích Nghiệp vụ` $\to$ `Tab 2: Phân Rã STL & Cú Sốc Lịch Sử`):**
  1. **Ảnh 6A — Biểu đồ Phân rã 4 tầng:**
     * *Thao tác trên Web:* `Chọn chỉ số chuỗi thời gian khảo sát: VNINDEX`, `Chọn loại biểu đồ chuyên sâu: 1. Biểu đồ 4 panels Phân rã Robust STL (Observed, Trend, Seasonal, Residual)` $\to$ **Chụp biểu đồ 4 tầng**.
  2. **Ảnh 6B — Biểu đồ Cột Ngang Kiểm định Điểm gãy Cấu trúc (Chow Test F-Statistic):**
     * *Thao tác trên Web:* Cuộn xuống mục `Kiểm Định Điểm Gãy Cấu Trúc Chow Test (3 Sự Kiện Lịch Sử)` ngay dưới biểu đồ STL ở Tab 2 $\to$ **Chụp biểu đồ cột ngang `Xếp Hạng Điểm Gãy Cấu Trúc Chow Test (F-Statistic, p < 0.05)`** *(đã tự động sắp xếp giảm dần từ trên xuống dưới, chuẩn Zero-baseline, tô cam nổi bật 2 thanh `USD/VND` `25.53` & `24.29` trên nền các thanh xám còn lại — không cần chụp expander bảng số liệu bên dưới)*.
* **Cách dàn lên Slide:** Đặt **Ảnh 6A** bên trái (chiếm ~55% chiều ngang), **Ảnh 6B** bên phải (2 thanh cam `USD/VND` tự tạo hiệu ứng *Visual Pop-out* ngay từ đầu biểu đồ mà không cần vẽ thêm khung đỏ thủ công).

### 🎙️ Lời thoại thuyết trình (Script)
> "Mở **Tab 2 (Phần 4)** — soi **bức ảnh bên trái**, câu hỏi đầu tiên có ngay lời giải: khi bóc tách `VN-Index` làm 4 lớp, **đường xu thế dài hạn vẫn hướng lên**; thậm chí tính trung bình 10 năm, **yếu tố mùa vụ tháng 11–12 còn thấp hơn đường xu thế khoảng `40–57` điểm** chứ không hề đẩy giá lên ảo. Thế nhưng nhìn xuống tầng đáy, phần nhiễu lại bật lên **những gai giật cực mạnh (tới `±389` điểm)** đúng vào các giai đoạn biến động lớn.
>
> Vậy câu hỏi thứ hai là: **trong những cơn bão vĩ mô đó, biến số nào thực sự bị 'bẻ gãy cấu trúc' dữ dội nhất — và mức tỷ giá `25,705` đồng sáng nay có đáng lo không?** Anh Minh nhìn sang **biểu đồ cột ngang bên phải**, soi lại 'hồ sơ' 3 biến cố lớn nhất 10 năm qua (*Covid-19 tháng 3/2020*, *Fed tăng lãi suất tháng 3/2022* và *Khủng hoảng trái phiếu tháng 10/2022*):
> - Nhóm sử dụng biểu đồ cột ngang áp dụng hai kỹ thuật nổi bật trong môn học: **Dùng cột ngang để không phải viết chéo tên cột (Bài L10)** và **nền xám + 1 màu cam nhấn (*Gray + Accent Color*, Bài L17)**. Kết quả đập vào mắt ngay lập tức: hai thanh cam đứng đầu áp đảo đều gọi tên **Tỷ giá `USD/VND`** với điểm gãy vọt lên **`25.53`** và **`24.29`** ($p < 0.001$) — cao gấp hơn **2,5 lần** cú gãy của **S&P 500 (`9.59`)** và **lãi suất điều hành Việt Nam (`6.03`)**!
>
> Thông điệp rút ra rất dễ hiểu: **Đừng chỉ nhìn mỗi `VN-Index` — chính tỷ giá `USD/VND` mới là chỗ 'phát tín hiệu báo động' mạnh nhất mỗi khi Mỹ đổi lãi suất hay thị trường có biến.** Và sáng nay 24/11/2026, tỷ giá vẫn đang đứng cao ở mức `25,705` đồng! Vậy mức tỷ giá này cùng những biến động từ Mỹ sẽ kéo `VN-Index` đi đâu trong thời gian tới? Anh Minh mở ngay **Tab 3** để tìm lời giải!"

---

## Slide 7 (11:30 – 14:30 | 3.0 phút): Hồi 2.2 — Bản Đồ Quyền Lực: ~42% Biến Động Đến Từ Vĩ Mô & Quốc Tế *(Điểm nhấn Phần 5)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Đỗ Hồng Đức** *(Phần 5 — Hệ VAR Ngày/Tháng, Fan Chart bất định, Ma trận Granger & Phân rã rủi ro FEVD trên Tab 3)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"Ngắn hạn chịu sóng từ Wall Street ở phiên kế tiếp; trung hạn ~39% rủi ro đến từ quốc tế (`~42%` ngoài nội tại)"*
* **Ảnh cần chụp từ Web Dashboard (ở `Phân tích Nghiệp vụ` $\to$ `Tab 3: Mô Hình VAR & Fan Chart`, chế độ `Lambda Live 2025–2026`):**
  1. **Ảnh 7A — `1. Fan Chart Dự Báo Đa Biến` ngắn hạn hiện tại (12 phiên tới từ `23/11/2026`):**
     * *Thao tác trên Web:* Chọn `Tần suất mô hình VAR/VARX: Mô hình Thị trường Ngày (6 biến - Daily Market VAR)`, `Biến đích dự báo: VNINDEX` $\to$ **Chụp riêng biểu đồ Fan Chart** *(hiển thị hành lang tin cậy 80% / 95% mở rộng từ `1,585` đến `1,880` điểm, dự báo trung tâm `1,726`)*.
  2. **Ảnh 7B — `3. Ma Trận Nhân Quả Granger` (`Daily Market VAR`):**
     * *Thao tác trên Web:* Giữ nguyên `Mô hình Thị trường Ngày (6 biến - Daily Market VAR)`, cuộn xuống mục `3. Ma Trận Nhân Quả Granger` $\to$ **Chụp riêng Heatmap Granger** *(làm nổi bật **ô màu vàng sáng ghi `0` ($p < 0.001$) tại hàng `SP500` – cột `VNINDEX`**)*.
  3. **Ảnh 7C — `2. Phân Rã Phương Sai Sai Số Dự Báo (FEVD)` trung hạn 12 tháng (`2015–09/2026`):**
     * *Thao tác trên Web:* Đổi `Tần suất mô hình VAR/VARX` sang `Mô hình Vĩ mô Tháng (11 biến - Monthly Macro VARX)`, `Biến đích dự báo: VNINDEX` $\to$ cuộn xuống mục `2. Phân Rã Phương Sai Sai Số Dự Báo (FEVD)` $\to$ **Chụp biểu đồ cột ngang phân rã 5 nhóm tại $h = 12$ tháng** *(nền xám cho `Nội tại VN-Index 58.2%`, 3 màu nhấn an toàn CVD cho `S&P 500: 20.7%`, `DXY: 8.5%`, `Giá dầu WTI: 5.3%`, gom 7 biến nhỏ thành `Vĩ mô khác: 7.3%`, kèm đường ngoặc `Ngoài nội tại 41.8%`)*.
* **Cách dàn lên Slide:** Hàng trên đặt **Ảnh 7A** (Fan Chart ngang rộng) căn giữa; hàng dưới đặt **Ảnh 7B** (Granger ngắn hạn, trái) và **Ảnh 7C** (FEVD 12 tháng, phải) song song cùng kích thước, kèm 1 dòng tóm tắt ngắn dưới mỗi cột.

### 🎙️ Lời thoại thuyết trình (Script)
> "Mở **Tab 3 — Mô hình Đa biến & Dự báo Bất định (Phần 5)**, anh Minh lập tức có hai bức ảnh cốt lõi cho cuộc họp lúc 9:00 giờ:
>
> **Thứ nhất, ở hàng trên là Biểu đồ Quạt Bất định (Fan Chart) cho 12 phiên sắp tới:** Thay vì đoán bừa một con số duy nhất kiểu *'ngày mai tăng hay giảm bao nhiêu điểm'*, hệ thống vẽ cả một vùng xác suất mở rộng từ **`1,585` đến `1,880` điểm**. Chỉ cần nhìn vào **mép dưới `1,585` điểm**, anh Minh biết ngay trong kịch bản xấu nhất 2 tuần tới thị trường có thể rơi thêm khoảng `6.6%` — từ đó tính trước xem cần giữ cổ phiếu hay bán cổ phiếu lấy tiền mặt để quỹ không lỗ quá giới hạn. Ví dụ rất đơn giản để hình dung: giả sử Quỹ đang cầm **`100 tỷ`** gồm `80%` cổ phiếu và `20%` tiền mặt, với **mức lỗ tối đa cho phép trong 2 tuần là `4 tỷ` (`4%`)**. Nếu giữ nguyên `80 tỷ` cổ phiếu mà thị trường rơi `-6.6%`, quỹ sẽ mất `80 × 6.6% ≈ 5.3 tỷ` — **vượt trần cho phép**. Nhờ thấy trước mép dưới `1,585`, anh Minh tính ngay `4 / 6.6% ≈ 60 tỷ`, tức cần **hạ tỷ trọng cổ phiếu từ `80%` xuống `60%`** (chốt bớt `20 tỷ` sang tiền mặt) để dù kịch bản xấu nhất xảy ra, mức lỗ vẫn nằm gọn trong giới hạn `4 tỷ`. Và nhìn xuống **Ma trận Nhân quả Granger ở ảnh dưới bên trái** (dùng thang màu tuần tự `Viridis` đảo ngược đơn điệu độ sáng, an toàn mù màu theo **Bài L10(1) & L11**): tại ô giao giữa hàng **`SP500`** và cột **`VNINDEX`**, hệ thống tô **màu vàng sáng nhất ghi `0.000`** (`p < 0.001`) — bằng chứng cho thấy mỗi cú giật của Wall Street đều tạo sóng truyền thẳng sang sàn HOSE ngay trong những phiên kế tiếp!
>
> **Thứ hai, ở ảnh dưới bên phải là Biểu đồ Phân rã Rủi ro trung hạn 12 tháng:** nhóm gom về đúng **5 nhóm màu** (chuẩn giới hạn `3–5` màu của **Bài L11**), sử dụng kỹ thuật Direct Labelling và đặt **đường ngoặc gom nhóm** theo đúng kỹ thuật **Bài L17**. Nhờ vậy con số đắt giá nhất sáng nay hiện lên tức thì: riêng bộ ba toàn cầu gồm **S&P 500 (`20.7%`)**, **Đồng USD (`8.5%`)** và **Giá dầu thô (`5.3%`)** đã giải thích tới **hơn 34%** biến động của VN-Index; tính chung toàn bộ yếu tố ngoài nội tại thị trường chiếm tới **`41.8%`** (trong đó nhóm quốc tế chiếm `~39%`). Nói cách khác, dù doanh nghiệp Việt làm ăn tốt đến đâu, gần **4 phần 10 nhịp lên xuống trong một năm tới vẫn do sóng gió bên ngoài biên giới quyết định**. Điều này phản ánh đúng đặc trưng của một **thị trường mới nổi có độ mở kinh tế cao** như Việt Nam: nếu trong vài phiên đầu thị trường vẫn vận động phần lớn theo dòng tiền nội, thì càng kéo dài ra chân trời 12 tháng, **chu kỳ tài chính toàn cầu càng ngấm sâu và chi phối gần một nửa phương sai rủi ro danh mục** — buộc người quản lý quỹ phải quản trị từ tầng vĩ mô thay vì chỉ soi báo cáo từng doanh nghiệp.
>
> Vậy câu hỏi cuối cùng và quan trọng nhất với anh Minh là: **Nếu những cú sốc bên ngoài này tiếp tục cộng hưởng trong những tháng tới, danh mục của Quỹ sẽ chịu sát thương bao nhiêu?**"

---

## Slide 8 (14:30 – 18:00 | 3.5 phút): Hồi 3.1 — Phòng Thí Nghiệm Khủng Hoảng *What-if* & Mạng Lưới Rủi Ro *(Điểm nhấn Phần 7 + Demo Web)*
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Trần Quang Huy** *(Phần 7 — Mạng lưới PyVis, Động cơ What-if `<35ms` & Phanh cảnh báo `>3x` trên Tab 4)* + **Nguyễn Hữu Dũng** *(Phần 8 — Hỗ trợ vận hành demo Web)*.

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"Từ 16 đường dẫn rủi ro thực, cú sốc Fed + tỷ giá khả thi làm VN-Index giảm `-7.36%` sau 12 tháng; vượt ngưỡng chuẩn, hệ thống tự bật phanh cảnh báo"*
* *(Khuyến nghị: Dán sẵn 2 ảnh chính + 1 ảnh cắt đối chứng nhỏ bên dưới lên Slide 8 để đảm bảo an toàn, đồng thời mở sẵn Tab 4 trên trình duyệt nếu muốn demo kéo thanh trượt LIVE!)*
* **Ảnh cần chụp từ Web Dashboard (ở `Phân tích Nghiệp vụ` $\to$ `Tab 4: Giả Lập What-if & PyVis Network`):**
  1. **Ảnh 8A — Mạng lưới Lan truyền Rủi ro (`Mạng lưới rủi ro`):**
     * *Thao tác trên Web:* Mở sub-tab `Mạng lưới rủi ro`, giữ thanh lọc `p <= 0.05 (Chuẩn)` $\to$ kéo nhẹ các nút cho thoáng nếu cần $\to$ **Chụp đồ thị mạng lưới PyVis** *(nổi bật `16/110` đường dẫn có ý nghĩa thống kê, nút phát tán lớn như `OIL_WTI`, `VN_RATE`, `FEDFUNDS` và mũi tên dẫn truyền trực tiếp rõ nét nhất vào `VNINDEX` ở ngưỡng chuẩn là `FEDFUNDS` với `p = 0.022`)*. *(Ghi chú cạnh hình: "Lọc 16/110 đường dẫn thực sự có ý nghĩa | Trực tiếp vào VN-Index (p <= 0.05): FEDFUNDS (`p = 0.022`)").*
  2. **Ảnh 8B — Kịch bản Khả thi 2026 trên `What-if & Fan Chart` (`-7.36%`, không vượt ngưỡng):**
     * *Thao tác trên Web:* Tại hộp điều khiển trên cùng, giữ `Kịch bản mẫu` ở **`Đường Cơ Sở (Baseline / Policy Neutral)`**, `Tài sản quan sát: VN-Index`, `Kỳ hạn mô phỏng: 12`. Đảm bảo chưa bấm `Nạp Cú Sốc Thực Tế` (nếu trước đó đã bấm thì nhấn `F5` tải lại trang để mọi thanh trượt về `0.0`), rồi kéo đúng **3 thanh trượt** theo bước chỉnh sẵn trên UI: `Lãi suất điều hành Fed (FEDFUNDS) = +0.25` điểm %, `Tỷ giá Hối đoái USD/VND = +1.5%`, `Chỉ số Sức mạnh Đồng USD (DXY) = +2.0%` *(giữ `VN_RATE = 0.00`, `OIL_WTI = 0.0`)* $\to$ **Chụp trọn cụm gồm: 4 thẻ KPI kết quả** (`-7.36%`, `9 tháng`, từ `2,007` xuống `1,859 điểm`) **và biểu đồ `What-if & Fan Chart` sạch sẽ (không có hộp cảnh báo vàng)**.
  3. **Ảnh 8C (Ảnh cắt nhỏ đối chứng ở góc dưới) — Phanh an toàn khi thử kịch bản cực đoan (`Fed Diều Hâu`):**
     * *Thao tác trên Web:* Chọn `Kịch bản mẫu` $\to$ **`Kịch bản Fed Diều Hâu Quyết Liệt (Hawkish Fed 2022)`** $\to$ **Chụp cắt gọn phần Hộp cảnh báo màu vàng** (*"Cú sốc vượt xa mức bất ngờ thường gặp trong một tháng: Lãi suất điều hành Fed (FEDFUNDS) (gấp 10.9 lần)..."*) kèm thẻ KPI `-27.10%` để gắn thành ô đối chứng nhỏ ngay dưới Ảnh 8B.
* **Cách dàn lên Slide:** **Ảnh 8A** bên trái (chiếm ~42% chiều ngang, nhãn *"Bước 1: Truy tìm đường truyền rủi ro"*); **Ảnh 8B** bên phải (chiếm ~58% chiều ngang, nhãn *"Bước 2: Định lượng kịch bản khả thi (-7.36%)"*) và gắn **Ảnh 8C** ở góc phải bên dưới kèm chú thích *"Giới hạn tuyến tính: kéo quá ngưỡng (>3x), hệ thống tự bật thẻ vàng cảnh báo"*.

### 🎙️ Lời thoại thuyết trình (Script)
> "Để trả lời câu hỏi đó trong 15 phút chuẩn bị buổi sáng, anh Minh bước sang hồi kết trên **Tab 4 — Phòng thí nghiệm Giả lập Kịch bản & Mạng lưới Rủi ro (Phần 7)**!
>
> Trước hết, nhìn vào **Mạng lưới Rủi ro ở ảnh bên trái** để truy tìm gốc rễ ngoại sinh đằng sau `S&P 500` và `~42%` rủi ro vĩ mô ở Slide 7. Nếu `S&P 500` giống như con sóng đập ngay vào HOSE trong vài phiên hoặc ngay trong tháng đó, thì khi soi xem **biến số ngoại sinh nào từ tháng trước vẫn còn dư âm ngấm sang tháng sau**, hệ thống lọc từ `110` cặp xuống đúng **`16` đường dẫn có ý nghĩa (`p <= 0.05`)**. Qua đó thấy rõ trong nhóm yếu tố bên ngoài: **Giá dầu (`OIL_WTI`)** chủ yếu truyền qua kênh lạm phát và sản xuất — điều này hoàn toàn khớp với thực tế vì xăng dầu là chi phí đầu vào trực tiếp của vận tải, nhà máy và rổ giá tiêu dùng trước khi lan tới chính sách tiền tệ — còn **`Lãi suất Fed` là tín hiệu vĩ mô dẫn truyền trực tiếp rõ nét nhất vào `VN-Index` (`p = 0.022`)** *(ngay sát sau đó ở ngưỡng `p = 0.068` là sức mạnh đồng USD `DXY`)*.
>
> **Kết luận thực tế rất rõ:** bên cạnh `~58%` động lực nội tại trong nước, nếu muốn dự phòng phần rủi ro từ bên ngoài cho 6–12 tháng tới — ngắn hạn canh `S&P 500`, còn trung hạn anh Minh phải kiểm tra từ **"van đầu nguồn" là Lãi suất Fed và đồng USD**. Vì vậy, anh Minh kéo 3 thanh trượt ở **ảnh bên phải** để thử một **kịch bản căng thẳng** nhưng hoàn toàn khả thi trên mặt bằng tỷ giá `25,705` đồng sáng nay: giả sử **Fed nhích hoặc giữ diều hâu `+0.25` điểm %**, **đồng USD (`DXY`) tăng `+2.0%`** và **tỷ giá `USD/VND` chịu áp lực tăng thêm `+1.5%`**.
> - Chỉ trong tích tắc, đường dự báo màu đỏ tách xuống dưới đường cơ sở màu xám: **4 thẻ tóm tắt cho ngay con số định lượng đáng tin cậy để mang vào phòng họp — `VN-Index` chiết khấu `-7.36%` sau 12 tháng** (từ vùng `2,007` về `1,859` điểm) và thị trường cần **`9 tháng`** để hấp thụ hết cú sốc.
>
> Và để Hội đồng thấy ranh giới trung thực của mô hình, mời Thầy nhìn vào **ô đối chứng nhỏ ở góc dưới**: nếu người dùng thử bấm kịch bản quá khứ cực đoan như **`Fed Diều Hâu 2022`** (`+1%` lãi suất dồn vào một tháng — gấp **`10.9 lần`** độ bất ngờ bình thường, kéo chỉ số xuống `-27.10%`), hệ thống **không mù quáng đưa con số đó ra dọa**, mà lập tức bật **hộp cảnh báo màu vàng** nhắc mô hình tuyến tính không còn đủ tin cậy ở vùng sốc quá lớn. Ranh giới rành mạch giữa **mức rủi ro khả thi (`-7.36%`)** và **cảnh báo quá giới hạn (`-27.10%`)** chính là cơ sở định lượng vững vàng nhất để anh Minh bước vào phòng họp lúc 9:00 giờ!"

---

## Slide 9 (18:00 – 20:00 | 2.0 phút): Hồi 3.2 — Quyết Định 9:00 Sáng (`CHANGE`) & Lời Kết
> 👤 **Thành viên phụ trách chuyên môn (đọc kỹ để sẵn sàng phản biện):** **Lưu Phúc Bảo** *(Tổng hợp Storytelling `CHANGE` & điều phối kết nối)* — **Đỗ Hồng Đức (P5)**, **Trần Quang Huy (P7)** nắm lại các ngưỡng số liệu hành động (`1,585`đ, `-7.36%`, `Beta`).

### 🖥️ Chỉ dẫn thiết kế Slide & Chụp hình từ Web
* **Good Title (đặt trên đỉnh Slide):** *"9:00 sáng: Không mua đuổi nhịp bật từ Wall Street — Ba quyết định tái cơ cấu và phòng thủ ở vùng rủi ro `~7%`"*
* **Thành phần hiển thị trên Slide (không dùng ảnh chụp):**
  * Bố cục **3 cột song song**, mỗi cột gồm 1 nhãn số liệu neo ở đỉnh (`FPT -16.79% (30 phiên)`, `Tỷ giá 25,705đ`, `What-if -7.36% (9 tháng)`) đặt ngay trên **3 Thẻ Hành Động Rõ Ràng (*Call to Action*)**:
    1. **Không FOMO theo `S&P 500 +4.73%` & cơ cấu mã gãy nền:** Tuyệt đối không giải ngân đuổi khi HOSE mở cửa theo tin Nvidia vì nền `1,697` điểm đang lệch vào `VIC (+103.4%)`; **tận dụng nhịp hồi kỹ thuật để hạ tỷ trọng `FPT`** *(sau cú bán tháo bất thường `-16.79%` trong 30 phiên, kém thị trường `-49.1%` 1 năm dù vốn ít biến động)* nếu chưa có dòng tiền xác nhận đáy.
    2. **Giảm tỷ trọng nhóm nhạy Tỷ giá (`HPG`, `MWG`) & siết hạn mức cổ phiếu:** Bán bớt nhóm có FX Beta âm sâu (`HPG -0.39`, `MWG -0.37`) khi `USD/VND` neo `25,705`đ; **giữ tỷ trọng thận trọng với `VCB`** (`Beta 0.69`, phòng thủ tương đối tốt hơn mặt bằng chung) và **không đẩy tỷ trọng cổ phiếu quá cao** trước phân phối đuôi béo dễ giật sốc.
    3. **Nâng tỷ trọng tiền mặt, đề phòng kịch bản giảm `~7%` theo "3 đèn cảm biến":** Giữ lượng tiền mặt ở mức an toàn để vừa hạn chế thiệt hại nếu thị trường lùi **`~6.6% – 7.4%`** *(mép dưới Fan Chart `1,585` điểm & kịch bản What-if `-7.36%`)*, vừa có sẵn sức mua chủ động; kiểm tra bộ ba **`S&P 500`**, **`FEDFUNDS`** và **`USD/VND`** trên Dashboard trước mọi lệnh giải ngân mới.
* **Dòng kết ngắn ở đáy slide:** *"Dữ liệu cho ta sự thật (`Explain`). Trực quan cho ta góc nhìn (`Enlighten`). Câu chuyện kết nối cả hai để tạo ra **Hành Động (`CHANGE`)**."*

### 🎙️ Lời thoại thuyết trình (Script)
> "Với bức tranh đầy đủ chỉ sau **15 phút** nhìn xuyên suốt từ Dashboard, đúng **9:00 sáng**, anh Minh bước vào phòng họp Ủy ban Đầu tư — không còn mơ hồ trước bảng điện xanh đỏ, mà chốt **ba quyết định hành động dứt khoát (`CHANGE`)**:
> 1. **Không vội mua nếu sáng nay `VN-Index` bật tăng theo cú nhảy `+4.73%` của chứng khoán Mỹ:** Đêm qua Mỹ tăng mạnh nên sáng nay thị trường Việt Nam rất dễ hưng phấn đầu phiên. Nhưng thực tế mốc `1,697` điểm lúc này chủ yếu nhờ một mình `VIC` nâng đỡ, còn đa số mã đầu ngành vẫn đang đi xuống. Thay vì vội rót tiền theo sóng Mỹ, anh Minh tận dụng lúc giá hồi nhẹ để **giảm bớt cổ phiếu `FPT`** sau cú giảm bất thường `-16.8%` vừa rồi, chờ đến khi thấy lực mua thực sự quay trở lại.
> 2. **Hạ tỷ trọng nhóm nhạy tỷ giá (`HPG`, `MWG`) và giữ hạn mức cổ phiếu an toàn:** Khi `USD/VND` vẫn neo ở `25,705` đồng và thị trường đang có phân phối 'đuôi béo' dễ giật sốc, chủ động **bán bớt nhóm Thép – Bán lẻ**, không nâng tỷ trọng cổ phiếu quá cao và giữ phần phòng thủ ở nhóm ít biến động như `VCB`.
> 3. **Nâng tỷ trọng tiền mặt lên mức an toàn để đề phòng kịch bản giảm `~7%`:** Dựa trên biên dưới `1,585` điểm ngắn hạn và bài test What-if `-7.36%` nếu Fed cùng tỷ giá căng lên, Quỹ giữ sẵn tiền mặt để vừa hạn chế lỗ vừa chủ động sức mua — đồng thời gắn cảm biến vào bộ ba **`S&P 500`, `Lãi suất Fed` và `Tỷ giá`** để kiểm tra sức chịu đựng trước mọi quyết định rót vốn mới.
>
> 9:00 giờ chuông mở phiên vừa reo — anh Minh không còn bị bảng điện dẫn dắt, mà bước vào ngày giao dịch với một kế hoạch đã tính trước rủi ro.
>
> Thưa Thầy, một biểu đồ đứng một mình không thể tự thuyết phục được phòng họp. Chỉ khi **Dữ liệu trung thực**, **Trực quan sắc bén** và **Mạch kể chuyện hợp lý** hòa làm một, dữ liệu mới thực sự tạo ra sự thay đổi.
>
> Phần câu chuyện người dùng nghiệp vụ của anh Minh đến đây là khép lại. Em xin phép chuyển sang **Slide 10** để gửi lời cảm ơn tới Thầy và các bạn."

---

## Slide 10 (~0.5 phút): Lời Cảm Ơn & Kết Thúc (Sẵn Sàng Phản Biện)
> 👤 **Thành viên trình bày:** **Lưu Phúc Bảo** *(cùng cả 7 thành viên đứng lên cảm ơn, sẵn sàng bước vào phần phản biện theo 3 Trụ cột hiển thị trên Slide 10)*.

### 🖥️ Thông tin hiển thị trên Slide 10
* Lời cảm ơn chính của Nhóm 8 và 3 khối phân công theo **3 Trụ cột** (*Dữ liệu P1–P2*, *Mô hình P3–P5*, *Trực quan P6–P8*) để Thầy dễ gọi tên từng thành viên khi hỏi phản biện.

### 🎙️ Lời thoại kết bài (Script)
> "Như vậy, từ dữ liệu thô đa nguồn đến ba quyết định lúc 9:00 sáng của anh Minh là một vòng khép kín minh bạch, có kiểm toán và có cơ sở định lượng rõ ràng.
>
> Em và các thành viên Nhóm 8 xin chân thành cảm ơn Thầy và các bạn đã lắng nghe bài thuyết trình, và xin sẵn sàng bước vào phần phản biện chuyên sâu từ Thầy ạ!"

---

## Slide 11 (Mở Đầu Phản Biện | ~2.0–2.5 phút): Mạch Kiến Trúc Hệ Thống & Luồng Hoạt Động 2 Chế Độ (Sơ Đồ Tương Tác HTML)
> 👤 **Thành viên phụ trách trình bày:** **Lưu Phúc Bảo** *(dùng ngay đầu phần phản biện trước khi Thầy đặt câu hỏi chi tiết; rê chuột đi qua từng nút để thuyết minh trực tiếp ý nghĩa từng khối, **không cần bấm mở thẻ `Explain`** — chỉ mở `Explain` hoặc `Verified Source` GitHub khi Thầy yêu cầu đối chiếu sâu vào một nút cụ thể)*.  
> 🖥️ **Bộ 2 sơ đồ liên kết chéo:** `it5425-project-flow.html` *(Chế độ 1: Batch 2015–2024 — 12 nút)* $\leftrightarrow$ `it5425-lambda-live.html` *(Chế độ 2: Lambda Live 2025–2026 — 11 nút)*

### 🖥️ Thao Tác Nhanh Trên Màn Hình (Không Mở Panel `Explain`)
* Bấm link trên Slide 11 để mở **Chế độ 1 (`Batch 2015–2024`)**, giữ luồng chạy và đưa con trỏ đi lần lượt qua từng nút trên 3 làn (Làn 1 $\to$ Làn 2 $\to$ Làn 3).
* Bấm trực tiếp nút **`Mở Lambda Live`** (góc trên bên phải) để chuyển sang **Chế độ 2 (`Lambda Live 2025–2026`)**, tiếp tục chỉ rõ vai trò từng nút xoay quanh **`P1 · Live Sandbox`**, sau đó mời Thầy đặt câu hỏi phản biện.

### 🎙️ Lời Thoại Mở Đầu Phản Biện — Giải Thích Cụ Thể Từng Nút (Script)

#### Mở ý chuyển vào Phản biện
> "Dạ, để bước vào phần phản biện, trước đó em xin phép nói nhanh về **mạch kiến trúc hệ thống của nhóm** qua bộ 2 sơ đồ luồng tương tác này, để Thầy có bức tranh tổng thể về vai trò từng khối và cách dữ liệu chảy giữa các phân hệ ạ."

#### 1. Chế độ 1 — Batch Baseline (`2015–2024`) *(~1.25 phút — đi đủ 12 nút theo 3 làn)*
* `[Thao tác]: Mở it5425-project-flow.html, di chuột lần lượt qua từng nút trên Làn 1 → Làn 2 → Làn 3 (không bấm mở Explain).`
> "Trước hết là **Chế độ 1 — `Batch Baseline (2015–2024)`**, đây là luồng nền đóng băng bất biến 10 năm dùng cho toàn bộ số liệu trong Báo cáo LaTeX, chia làm 3 làn tương ứng với 3 Trụ cột:
>
> **Ở Làn 1 — Trụ cột Dữ liệu Batch (`P1–P2`):**
> - **`Nguồn Dữ Liệu`:** điểm đầu vào kéo 11 chỉ số vĩ mô–thị trường cùng 5 mã Bluechips trụ cột HOSE từ 4 nguồn mở (`vnstock`, `yfinance`, `FRED` và `GSO/SBV`).
> - **`P1 · Bronze–Silver`:** lưu nguyên bản CSV thô ở tầng Bronze để kiểm toán, rồi làm sạch sang Silver — xử lý phiên dầu WTI âm lịch sử về mức sàn `+0.01 USD`, đồng bộ lịch giao dịch VN–Mỹ bằng `forward-fill` để tuyệt đối không nhìn trước tương lai, và nén Parquet theo năm.
> - **`P1 · Gold Batch`:** kho nền bất biến `financial_macro.duckdb` tổ chức theo Star Schema, dùng `ASOF JOIN` ghép số liệu vĩ mô đúng ngày công bố thực tế và mở cho các phần sau đọc qua `DataLoader` (`read_only` + Zero-copy Arrow).
> - **`P2 · Quản Trị`:** trạm kiểm toán chất lượng chạy 7 hợp đồng **Pandera** (`100% Pass`, `0% Null`) và bộ lọc **Rolling Hampel (`3×MAD`)**, tuân thủ nguyên tắc gắn cờ `outlier_flag` thay vì xóa cú sốc lịch sử.
> - **`P8 · Quản Trị`:** giao diện kỹ thuật Tab 5–6 hiển thị Data Health và ma trận kiểm định; ở chế độ Batch nút này **khóa chỉ đọc**, tự ẩn hết thao tác kéo API hay Retrain để bảo vệ kho 2015–2024.
>
> **Xuống Làn 2 — Trụ cột Kinh tế lượng (`P3–P5`), tất cả đều tính sẵn và ghi ngược kết quả vào Gold:**
> - **`P4 · STL & Chow`:** đọc chuỗi từ Gold để phân rã **Robust STL** thành Xu thế – Mùa vụ – Nhiễu và chạy **33 kiểm định điểm gãy Chow Test**, ghi bảng `fact_decomposition` và `fact_chow_test` phục vụ Tab 2.
> - **`P3 · Tính Dừng`:** biến đổi chuỗi giá thành lợi suất/sai phân dừng $I(0)$ và kiểm định chéo **ADF & KPSS** kèm dải Bartlett, ghi bảng `p3_*` để chặn hồi quy giả mạo trước khi bàn giao cho mô hình.
> - **`P5 · VAR / VARX`:** nhận chuỗi dừng $I(0)$ từ P3 để ước lượng đồng bộ 3 cấu hình VAR/VARX ngày (6 biến) và tháng (11 biến), tính sẵn nhân quả **Granger**, phản ứng xung **IRF**, phân rã rủi ro **FEVD** và **Fan Chart**, rồi ghi ngược các bảng `fact_var_*` vào Gold.
>
> **Cuối cùng ở Làn 3 — Trụ cột Trực quan & Web (`P6–P8`):**
> - **`P6 · Market EDA`:** đọc OHLCV và sự kiện từ Gold để dựng biểu đồ nến, Base-100/Excess Return, Market/FX Beta, tương quan lăn 60 phiên và Violin cho Tab 1.
> - **`P7 · What-if Sim`:** nhận sẵn ma trận IRF, FEVD và Granger từ P5 để chạy động cơ giả lập **What-if dưới `35ms`** ngay trên RAM, kèm mạng lưới rủi ro PyVis và dòng phương sai Sankey cho Tab 4.
> - **`P8 · Nghiệp Vụ`:** màn hình hội tụ 4 thẻ Executive KPI và 4 Tab kể chuyện của anh Minh, có Caching đa tầng + SQL Pushdown và tách biệt Dual-Mode để ẩn toàn bộ nút kỹ thuật.
> - Và nút **`Mở Lambda Live`** ở góc trên bên phải là cầu nối chuyển thẳng sang Chế độ 2."

#### 2. Chế độ 2 — Lambda Live (`2025–2026`) *(~1.0 phút — đi trọn 11 nút & toàn bộ mạch mũi tên xoay quanh Live Sandbox)*
* `[Thao tác]: Nhấn nút "Mở Lambda Live" để chuyển sang it5425-lambda-live.html, di chuột theo đúng 3 chặng mũi tên chảy từ Làn 1 → Làn 2 → Làn 3 (không bấm mở Explain).`
> "Sang **Chế độ 2 — `Lambda Live (2025–2026)`**, sơ đồ này thể hiện trọn vẹn mạch dữ liệu sống phục vụ sáng `24/11/2026` qua **3 chặng mũi tên liên hoàn** xoay quanh kho trung tâm **`P1 · Live Sandbox`**:
>
> **Chặng 1 — Làn 1 (Nạp vi sai, kiểm toán Pandera & giám sát Drift):**
> - Hai nguồn đầu vào cùng đổ về **`P1 · Live Sandbox`** (`financial_macro_live.duckdb`): một nhánh từ **`P1 · Gold Batch`** đi mũi tên nét đứt **`clone / reset 2024`** để nhân bản kho nền sạch 10 năm và làm điểm khôi phục tức thì *(bấm vào đây cũng quay lại Chế độ 1)*; nhánh còn lại từ **`API & Replay Buffer`** đẩy **`delta 2025–2026`** đi qua cổng kiểm toán đường nhanh **`P2 · Pandera Gate`** — chỉ những bản ghi **`100% Pass`** (không `Null`, giá dương, không lỗi `high < low`; lỗi bị cách ly *Quarantine*) mới được nạp vào **`P1 · Live Sandbox`** để xử lý chia tách (`VCB 03/03/2025`) mà tuyệt đối không đè kho gốc.
> - Từ **`P1 · Live Sandbox`**, mũi tên **`Watermark & Drift`** nối sang **`P8 · Quản Trị`** (Tab 5–6) để kỹ sư theo dõi độ trễ phiên và cảnh báo **Model Drift 2 lớp (`Z-MAD > 2.5` & `KS-test`)** trượt theo *Batch Watermark*.
>
> **Chặng 2 — Từ Làn 1 chảy xuống Làn 2 (Kinh tế lượng bản Live & Retrain có kiểm soát):**
> - Từ **`P1 · Live Sandbox`** tỏa ra hai nhánh xuống Làn 2: mũi tên **`auto-refresh P3`** tự động cập nhật kiểm định dừng ADF/KPSS tại **`P3 · Tính Dừng`**, và mũi tên **`chuỗi & sự kiện`** cấp dữ liệu chỉ đọc cho **`P4 · STL & Chow`**.
> - Tại trung tâm Làn 2 là **`P5 · VAR / VARX`**, nơi nhận đồng thời **2 mũi tên**: mũi tên **`Retrain VAR`** khi kỹ sư chủ động bấm duyệt từ **`P8 · Quản Trị`**, và mũi tên **`chuỗi dừng I(0)`** sạch từ **`P3 · Tính Dừng`** — từ đó ước lượng lại cả 3 hệ VAR/VARX trên dữ liệu `2015–2026` và ghi ngược vào Live DB.
>
> **Chặng 3 — Hội tụ về Làn 3 (4 mũi tên cấp đủ 4 Tab cho anh Minh):**
> - Xuống Làn 3, **`P6 · Market EDA`** nhận mũi tên **`OHLCV & sự kiện`** trực tiếp từ **`P1 · Live Sandbox`**, còn **`P7 · What-if Sim`** nhận mũi tên **`IRF · FEVD · Granger`** vừa tái huấn luyện từ **`P5 · VAR / VARX`** để chạy giả lập `<35ms` trên RAM.
> - Cuối cùng, **4 mũi tên từ 4 khối** hội tụ thẳng về **`P8 · Nghiệp Vụ`**: `P6` cấp **`Tab 1: EDA Live`**, `P4` cấp **`Tab 2: STL & Chow`**, `P5` cấp **`Tab 3: VAR & Fan`**, và `P7` cấp **`Tab 4: What-if`** — làm mới cache tự động theo `db_mtime` để tạo nên toàn bộ màn hình sáng `24/11/2026` của anh Minh.
>
> Trên từng nút bọn em cũng đã gắn sẵn thẻ `Explain` và link `Verified Source` trỏ thẳng tới từng dòng code trên GitHub; nếu trong phần hỏi đáp Thầy muốn kiểm tra sâu vào bất kỳ khối nào, em có thể bấm mở ngay lập tức. Em xin mời Thầy đặt câu hỏi phản biện cho nhóm ạ!"

---
---

# PHẦN II: TÀI LIỆU PHẢN BIỆN GIẢNG VIÊN (HỎI – ĐÁP KỸ THUẬT CHUYÊN SÂU)

> **Hướng dẫn sử dụng:** Khi TS. Nguyễn Văn Sơn chuyển sang phần hỏi đáp kỹ thuật và chấm điểm từng cá nhân, thành viên phụ trách phần nào sẽ trực tiếp đứng lên bảo vệ phần đó (Lưu Phúc Bảo điều phối và hỗ trợ bọc lót kiến trúc tổng thể). Toàn bộ thông số, tên hàm, tên bảng và kết quả dưới đây đã được đối chiếu trực tiếp với mã nguồn (`src/`), báo cáo (`BaoCao.tex`) và CSDL `financial_macro.duckdb` / `financial_macro_live.duckdb`.

* **Note trong `Slide 2` – `Slide 9` (Phần anh Minh) vs. `Slide 11` (Mở đầu Phản biện — Sơ đồ Luồng HTML):** Cố ý loại bỏ hoàn toàn mốc kỹ thuật `31/12/2024` khỏi phần kể chuyện nghiệp vụ của anh Minh (`Slide 2 – 9`) để giữ trải nghiệm tự nhiên 100%; toàn bộ cơ chế tách tầng `Batch 2015–2024` vs. `Speed 2025–2026` được trình bày trực quan ngay đầu phần phản biện ở **Slide 11 (Sơ đồ Luồng Tương Tác HTML)** và chi tiết sâu ở **Mục 2 (Câu 1)** dưới đây.

---

## 1. Bảng Phân Công Đóng Góp & Phạm Vi Bảo Vệ Cá Nhân

| Thành viên | MSSV | Tỷ trọng | Vai trò & Phân hệ | Trọng tâm kỹ thuật chịu trách nhiệm bảo vệ |
| :--- | :---: | :---: | :--- | :--- |
| **Lưu Phúc Bảo** *(Nhóm trưởng)* | `202416131` | **34%** | Điều phối + **Phần 1** (`01_data_engineering`), **Phần 6** (`06_market_viz`), tái cấu trúc Web (`08_web_dashboard`) & **Storytelling** | Kiến trúc Lambda & Medallion 3 tầng trên DuckDB/Parquet, lịch HOSE/NYSE, `ASOF JOIN`, xử lý lỗi nguồn (`VCB`, `FPT`/`MWG`, `OIL_WTI`), SDK `DataLoader`, tái cấu trúc Dual-Mode Dashboard, Tab 1 (`candlestick`, `sector_performance`, `correlation`, `distribution`, `events_linked`), Tab 5, **Master Slide & kịch bản Storytelling 3 hồi**. |
| **Nguyễn Thành Long** | `20235142` | **11%** | **Phần 2** (`02_data_governance`) | Khung DAMA-DMBOK, 24+ hợp đồng `pandera` (`strict=True`, `BluechipsSchema`), Rolling Hampel Filter ($3\times\text{MAD}$, Breakdown Point `50%`), gắn cờ `outlier_flag` vụ dầu âm `20/04/2020`, Data Health Certificate (`data_health_report.json`), Tab 5. |
| **Vũ Hoàng Dương** | `202416175` | **11%** | **Phần 3** (`03_stationarity`) | Biến đổi Log/Diff/Log-diff2, kiểm định chéo ADF vs. KPSS (ma trận $2 \times 2$), dải tiệm cận Bartlett $\pm 1.96/\sqrt{T}$, chính sách trung thực `inconclusive` cho `FEDFUNDS`, bảng `p3_stationarity_diagnostics` & `p3_acf_pacf`, Tab 6. |
| **Nguyễn Minh Tuấn** | `20232356` | **11%** | **Phần 4** (`04_decomposition`) | Robust STL (`period=12` tháng / `252` ngày, sai số tái dựng tối đa `3.64e-12`), đối chứng tham số, 33 kiểm định gãy cấu trúc Chow test AR(1) tại 3 sự kiện lịch sử (`USDVND F=25.53`), xuất HTML dùng chung Plotly runtime & API `build_p4_figure_from_duckdb`, Tab 2. |
| **Đỗ Hồng Đức** | `20235040` | **11%** | **Phần 5** (`05_multidim_var`) | Hệ VAR Ngày (`daily_market`, `p=1`, $\max\lvert\lambda\rvert = 0.167$) & VAR/VARX Tháng (`monthly_macro`, `p=3`, $\max\lvert\lambda\rvert = 0.806$, `Portmanteau p=0.088`), xử lý lệch lịch không `ffill` lợi suất, thứ tự Cholesky, biến giả Chow test, Fan Chart ($\boldsymbol{\Omega}(h)$), FEVD, `run_model(..., db_path)`, Tab 3. |
| **Trần Quang Huy** | `20235112` | **11%** | **Phần 7** (`07_scenario_sim_viz`) | Động cơ What-if trong RAM (`~1.5ms` tính toán lõi, `<35ms` cả khung), giải hệ tam giác $\boldsymbol{\Theta}_0[S, S]\boldsymbol{\varepsilon}_S = \mathbf{d}_S$ chống nhiễu Cholesky đa cú sốc, nút *"Nạp Cú Sốc Thực Tế"*, PyVis Force-Directed (lọc $p$-value chống Hairball, HTML in-memory), Sankey FEVD, cảnh báo vượt `3x` độ lệch chuẩn, Tab 4. |
| **Nguyễn Hữu Dũng** | `20235052` | **11%** | **Phần 8** (`08_web_dashboard`) | Kiến trúc Web Dashboard Streamlit 6 Tabs, Dual-Mode UX & Timeline Modes (`Batch Baseline` vs. `Lambda Live`), Caching đa tầng (`@st.cache_resource`, `@st.cache_data`), Lazy Loading, Pushdown SQL, `live_stream_engine.py`. |

---

## 2. Bộ Câu Hỏi Phản Biện Chuyên Sâu Theo Trụ Cột

### A. Trụ Cột I: Hạ tầng Kiến trúc Lambda & Quản trị Dữ liệu (Phần 1 — Bảo & Phần 2 — Long)

#### Câu 1 (Phần 1 — Bảo): Mạch Hỏi – Đáp Phản Biện Liên Hoàn Về Kiến Trúc Lambda *(6 nhịp xoáy sâu)*
* **Nhịp 1 — Thầy hỏi:** *"Dữ liệu có ~25 MB, tại sao hệ thống lại phải dùng Kiến trúc Lambda với 2 CSDL tách biệt cho phức tạp?"*
  * **Bảo trả lời:** Dạ nút thắt ở đây là **xung đột giữa hai nhịp vận hành trái ngược nhau**: luồng giám sát (`Speed`) cần cập nhật giá, KPI và cảnh báo *Drift* (`MAD + KS-test`) ngay sau mỗi phiên; trong khi các mô hình kinh tế lượng (`Batch`) không thể chạy lại tùy tiện từng ngày (vì vĩ mô công bố theo tháng có độ trễ, Robust STL bị lệch biên *end-point bias*, Chow Test cần đủ mẫu hậu sự kiện, và VAR chỉ nên Retrain khi *Drift* vượt ngưỡng).

* **Nhịp 2 — Thầy bắt ý hỏi tiếp:** *"Cụ thể cảnh báo Model Drift của nhóm em là thế nào, và tại sao không phải cứ có cảnh báo Drift là tự động Retrain Batch luôn mà phải có kiểm tra từ quản trị viên?"*
  * **Bảo trả lời:**
    * **Cơ chế cảnh báo 2 lớp (`compute_speed_layer_drift`):**
      * *Lớp ngắn hạn — Dùng thước đo độ lệch kháng nhiễu **MAD** (Median Absolute Deviation) để bắt cú sốc cục bộ:* Thay vì đặt một ngưỡng cứng chung cho cả thị trường, hệ thống lấy đà tăng giảm gần đây (30 phiên) và mức sụt từ đỉnh gần nhất (90 phiên) của từng mã đem so với "nhịp dao động bình thường" của chính mã đó trên **tập nền đã huấn luyện** (tính đến mốc **Batch Watermark**). Nhờ **MAD** dựa trên trung vị nên không bị các ngày biến động cực đoan trong quá khứ làm méo chuẩn; ví dụ mã `FPT` vốn đi ổn định nên khi bỗng rơi sâu bất thường gấp nhiều lần nhịp quen thuộc sẽ lập tức bật cảnh báo.
        * *Công thức sử dụng (`data_backend.py`):*
          * Đà tăng giảm 30 phiên & mức sụt từ đỉnh 90 phiên: $r_{30, t} = \frac{P_t - P_{t-29}}{P_{t-29}} \times 100\%$, $\quad DD_{90, t} = \frac{P_t - \max_{0 \le k < 90} P_{t-k}}{\max_{0 \le k < 90} P_{t-k}} \times 100\%$
          * Chuẩn hóa bền vững theo **MAD** trên tập nền $B$ ($t \le t_{\text{batch}}$): $\text{MAD}_{\text{scaled}} = 1.4826 \times \text{median}(|x_B - \tilde{x}_B|)$, $\quad Z_{\text{MAD}} = \frac{x_{\text{hiện tại}} - \tilde{x}_B}{\text{MAD}_{\text{scaled}}}$
          * Ngưỡng bật cảnh báo: $|Z_{\text{MAD}}(r_{30})| > 2.5$ hoặc (với Bluechips) $Z_{\text{MAD}}(DD_{90}) < -2.5$ (mức `CRITICAL` khi $< -3.5$).
      * *Lớp dài hạn — Dùng **kiểm định KS-test** (Kolmogorov–Smirnov) để bắt đổi nhịp phân phối âm ỉ:* Khi tích lũy đủ vài tháng giao dịch mới sau lần huấn luyện gần nhất (tránh kết luận vội trên mẫu quá ít), hệ thống bật thêm **KS-test** để so sánh toàn bộ dáng điệu biến động của giai đoạn mới với tập nền cũ. Nhờ vậy hệ thống bắt được cả những mã như `VCB` hay `VIC` — vài tuần gần đây không rơi sốc, nhưng cả giai đoạn mới đã chuyển sang trạng thái phân phối khác hẳn quá khứ.
        * *Công thức sử dụng (`data_backend.py`):*
          * So sánh hàm phân phối tích lũy thực nghiệm lợi suất ngày $r_{1, t}$ giữa tập nền $F_{\text{base}}$ ($t \le t_{\text{batch}}$) và tập mới $F_{\text{live}}$ ($t > t_{\text{batch}}$, điều kiện $n_{\text{live}} \ge 60$ phiên): $D = \sup_{x} |F_{\text{base}}(x) - F_{\text{live}}(x)|$
          * Ngưỡng bật cảnh báo: $p\text{-value} < 0.01$ và $D \ge 0.08$.
      * *Tự động khép vòng khi bấm **`Retrain VAR`**:* Mô hình học luôn toàn bộ dữ liệu mới, mốc chuẩn **Batch Watermark** tự trượt lên ngày mới nhất nên không còn dữ liệu tồn đọng và danh sách cảnh báo tự trở về không.
        * *Công thức trượt mốc:* $t_{\text{batch}} = \max(\text{origin\_date})$ trong `fact_var_forecast`, số phiên tồn đọng $n_{\text{live}} = |\{t : t > t_{\text{batch}}\}|$. Khi `Retrain VAR` hoàn tất, $t_{\text{batch}} = t_{\text{speed}} \implies n_{\text{live}} = 0 \implies$ cảnh báo tự về `0`.
    * **Ví dụ tình huống dữ liệu sạch nhưng có Drift vẫn KHÔNG nên Retrain ngay (cần quản trị viên đánh giá):**
      1. *Sốc tin tức ngắn hạn (Transient Shock vs. Regime Shift):* Ví dụ `VN-Index` hoặc một mã Bluechip (`FPT`, `HPG`) biến động mạnh vì tin đồn/tâm lý làm lợi suất 30 phiên vượt `2.5×MAD` — dữ liệu đúng 100% (không phải lỗi pipeline), nhưng máy không tự biết đây là nhiễu nhất thời hay đổi cấu trúc vĩ mô dài hạn; tự Retrain ngay sẽ làm hệ số VAR bị méo theo nhịp cực đoan ngắn hạn.
      2. *Giữa tháng chưa đủ kỳ công bố vĩ mô:* Khi giá ngày biến động mạnh bật Drift nhưng `CPI`, `FEDFUNDS`, `VN_CPI` tháng mới chưa đến ngày công bố — cần quản trị viên kiểm tra Tab 5–6 (Data Health, ADF/KPSS) và quyết định thử What-if trước hay đợi chốt đủ kỳ tháng mới bấm `Retrain VAR`.

* **Nhịp 3 — Thầy bắt ý hỏi tiếp:** *"Vậy khi bấm Batch Retrain thì cụ thể những chuyện gì xảy ra bên dưới? Và việc Batch Retrain này có chạy định kỳ tự động được không?"*
  * **Bảo trả lời:**
    * **4 bước diễn ra khi bấm `Retrain VAR` (chạy hoàn toàn trên bản sao `financial_macro_live.duckdb`, không đụng kho gốc 2015–2024):**
      1. **Bổ sung dữ liệu vĩ mô tháng còn thiếu (P1):** Vì Speed Layer hằng ngày chủ yếu kéo giá thị trường, nên trước khi học lại, hệ thống kéo bổ sung 5 chuỗi vĩ mô theo tháng mới nhất (lạm phát Mỹ/VN, lãi suất Fed/NHNN, sản xuất công nghiệp) vào Live DB (`sync_monthly_macro_to_live_db`).
      2. **Kiểm tra lại tính dừng trên chuỗi dài hơn (P3):** Chạy lại bước làm dừng chuỗi (`run_p3_pipeline`) và kiểm định chéo **ADF/KPSS** trên toàn bộ giai đoạn mở rộng `2015–2026`, đảm bảo dữ liệu mới nạp vào không bị trôi xu hướng gây hồi quy giả mạo.
      3. **Học lại cả 3 mô hình VAR/VARX và thay bộ tham số mới (P5):** Chạy `run_model` để ước lượng lại đồng thời mô hình ngày (`daily_market`) và 2 mô hình tháng (`monthly_macro`, `monthly_varx`). Sau đó thay mới trọn gói 4 bảng kết quả — dự báo Fan Chart, mạng lưới Granger, phân rã rủi ro FEVD và phản ứng xung IRF — theo kiểu **nguyên tử** (thành công hết mới lưu, lỗi thì hoàn tác để không bị nửa cũ nửa mới).
      4. **Xóa bộ nhớ đệm và cập nhật mốc chuẩn trên Web (P8):** Xóa cache (`st.cache_data.clear()`) để Tab 3 (dự báo) và Tab 4 (mô phỏng What-if) lập tức dùng bộ tham số vừa học; đồng thời đẩy mốc **Batch Watermark** lên ngày mới nhất nên số phiên tồn đọng và cảnh báo Drift tự về `0`.
    * **Ví dụ thực tế lúc bấm nút trên Demo:**
      * *Trước khi bấm:* Mô hình đang đứng ở mốc cũ (`Batch Watermark: 2024-12-30`), trong khi Speed Layer đã nạp thêm dữ liệu thực tế tới `23/11/2026` → Tab 5 báo còn hàng trăm phiên chưa học và bật cảnh báo Drift ở `FPT`, `VCB`, `VIC`.
      * *Khi quản trị viên kiểm tra Tab 5–6 thấy dữ liệu sạch và bấm `Retrain VAR`:* Hệ thống lần lượt ghép nốt vĩ mô tháng 2025–2026 → xác nhận 11 chuỗi vẫn đạt chuẩn dừng → học lại 3 hệ VAR (mạng Granger cập nhật còn `16` cạnh có ý nghĩa, tỷ trọng rủi ro vĩ mô FEVD cập nhật lên `~41.8%`) → xóa cache và tải lại trang.
      * *Sau vài giây:* Trên Tab 5, `Batch Watermark` trượt lên khớp `Speed Watermark`, số phiên chờ và cảnh báo Drift tự về `0`; trên Tab 3–4, Fan Chart và What-if tự chuyển sang bộ tham số 2026; còn tệp gốc `financial_macro.duckdb` (2015–2024) vẫn **nguyên vẹn 100%**.
    * **Có chạy định kỳ tự động được không?** **Được, nhưng nên chạy kiểu *Shadow Retrain* (chạy nháp định kỳ + người duyệt):** Đặt lịch `cron`/Airflow vào cuối tháng/quý (khi đã đủ vĩ mô) để máy **tự chạy sẵn bản nháp** qua 3 bước trên và kiểm tra 3 cổng an toàn (`Pandera 100% Pass`, chuỗi P3 dừng $I(0)$, hệ VAR ổn định $\max|\lambda| < 1$); tuy nhiên **không tự ghi đè mù lên Live** (vì cuối tháng vẫn có thể dính cú sốc tin tức 1–2 phiên), mà để quản trị viên xem nhanh bản nháp rồi bấm duyệt đẩy lên Live.

* **Nhịp 4 — Thầy bắt ý hỏi tiếp:** *"Nhưng ở Lambda truyền thống, Batch Layer phải liên tục nạp dữ liệu mới để tính lại Batch View chứ? Sao ở đây `financial_macro.duckdb` lại đóng băng mãi ở 2024, còn Retrain VAR lại chạy trên file Live?"*
  * **Bảo trả lời:** Dạ đúng ạ, nhóm không làm Lambda nguyên bản (tính lại trực tiếp trên kho gốc) mà chọn **biến thể thu gọn (`Immutable Baseline + Live Sandbox Clone`)** — khóa cứng `financial_macro.duckdb` (`2015–2024`, chỉ `~25 MB`) làm bản gốc bất biến vì 3 lý do thực tế của đồ án: (1) giữ làm **mốc đối chứng ban đầu** để dễ so sánh mô hình thay đổi ra sao sau các đợt Retrain, (2) **bảo toàn số liệu kiểm toán cho Báo cáo** (tránh bị lệch khi dữ liệu thị trường có điều chỉnh hồi tố giá như `VCB` chia tách), và (3) **cô lập rủi ro & làm điểm `Reset` tức thì** khi test hoặc demo. Còn toàn bộ luồng vi sai (`High-Water Mark` + `Replay Buffer`) và **Batch Retrain** (P3 + 3 hệ VAR) chạy riêng trên bản sao `financial_macro_live.duckdb` qua tham số `db_path` — vẫn đảm bảo trọn vẹn vòng lặp Batch + Speed mà không bao giờ làm hỏng kho gốc.

* **Nhịp 5 — Thầy xoáy tiếp:** *"Cả 3 lý do em vừa nêu — giữ mốc đối chứng, bảo toàn số liệu kiểm toán và cô lập rủi ro/reset — thực tế dùng 1 kho Gold duy nhất theo chuẩn công nghiệp như Apache Iceberg hay Delta Lake (Write–Audit–Publish + Time-Travel + Zero-copy Branching) đều giải quyết được hết mà? Tại sao nhóm không dùng chuẩn đó mà lại chọn cách copy 2 file DuckDB?"*
  * **Bảo trả lời:** Dạ hoàn toàn đúng ạ, cả 3 bài toán đó Iceberg/Delta Lake đều xử lý trọn vẹn trên 1 kho Gold duy nhất (*Snapshot Tag* + *Time-Travel* giữ mốc đối chứng & kiểm toán, *Write–Audit–Publish* chặn dữ liệu bẩn/hồi tố, *Zero-copy Branching* cô lập & Reset tức thì). Tuy nhiên nhóm chọn tách 2 file DuckDB theo **2 bước cân nhắc thực dụng**:
    1. **Tại sao chưa dùng Iceberg / Delta Lake ở quy mô đồ án?** Vì dữ liệu chỉ `~25 MB`, dựng chuẩn Iceberg/Delta đòi hỏi thêm hạ tầng (Object Storage MinIO/S3, Catalog server Nessie/REST, Spark/JVM hoặc Docker) là *over-engineering*, dễ lệch môi trường trên 7 máy Windows; đồng thời 3 phân hệ (P3, P4, P5) liên tục ghi ngược bảng kết quả vào Gold bằng SQL trực tiếp, nên `.duckdb` bản địa gọn hơn nhiều so với phải bọc thêm tầng đọc/ghi trung gian.
    2. **Đã chọn DuckDB thuần rồi, sao không gom vào 1 file `.duckdb` mà phải tách 2 file?** Vì `.duckdb` thuần chưa có sẵn *Time-Travel* hay *Zero-copy Branching* (nếu tự chế cột `version_id` trong 1 file thì mọi câu SQL ở cả 7 phân hệ P2–P7 phải nhét `WHERE version_id = ...` rất rối và dễ sót). Copy 1 tệp `~25 MB` mất `<1 giây`, giữ nguyên 1 bộ SQL sạch chỉ đổi đúng tham số `db_path` và tránh luôn nhược điểm phải viết trùng lặp 2 bộ code của Lambda cổ điển.

* **Nhịp 6 — Thầy chốt hỏi mở rộng:** *"Vậy nếu đưa hệ thống này ra chạy Production thật với dữ liệu lớn hàng trăm GB thì có chuyển sang Iceberg / Delta Lake không? Và cụ thể chuyển thế nào?"*
  * **Bảo trả lời:** Dạ chắc chắn chuyển ạ — ở quy mô hàng trăm GB sẽ bỏ hẳn việc khóa cứng `2024` và copy file tay. Cụ thể nhóm chuyển theo **3 lớp mà không phải đập đi viết lại 7 phân hệ**:
    1. **Tầng lưu trữ (Storage):** Chuyển từ 2 file `.duckdb` cục bộ sang **1 kho Gold duy nhất định dạng Apache Iceberg / Delta Lake** trên **Object Storage (S3/MinIO)** kèm **Catalog Server** (Nessie / REST Catalog) để chạy đúng chuẩn **Write–Audit–Publish + Sliding Cutoff & Time-Travel** — dữ liệu mới nạp vào nhánh staging, qua cổng Pandera mới publish lên `main`, mốc chuẩn tự trượt tiến sau mỗi kỳ Retrain còn các bản chụp kiểm toán cũ (`v1.0`, `v2.0`...) được gắn *Snapshot Tag* giữ nguyên bằng *Zero-copy Branching*.
    2. **Tầng tính toán (Compute):** Giữ **DuckDB làm Compute Engine** đọc trực tiếp Iceberg/Delta *(hoặc đổi sang Trino/Spark nếu truy vấn vượt RAM 1 máy)* thông qua cùng lớp `DataLoader` (chỉ thay điểm kết nối thay vì đổi `db_path`), nhờ đó **tái sử dụng trọn vẹn toàn bộ SQL `ASOF JOIN` và logic P2–P7**.
    3. **Tầng điều phối (Orchestration):** Kích hoạt **Apache Airflow** trên server Linux bằng tệp DAG nhóm đã viết sẵn (`dags/it5425_lambda_dag.py`: `P1 → P2 Pandera → P3 ADF/KPSS → P8 Drift Check`) thay cho nút bấm demo thủ công trên Streamlit.

#### Câu 2 (Phần 1 — Bảo): *"Việc nạp dữ liệu mới từ API hiện tại là tự động hay phải có người bấm nút?"*
* **Trả lời (thẳng thắn & sát code):**
  * **Khi demo đồ án là bấm nút thủ công (`"Kéo dữ liệu mới nhất"` tại Tab 5 — `live_stream_engine.py`), chạy tuần tự 6 bước trên `financial_macro_live.duckdb` (không đụng kho gốc 2015–2024):**
    1. **Kéo dữ liệu vi sai từ API vào kho đệm (`sync_online_delta_to_replay_buffer`):** So ngày mới nhất trong `stream_replay_buffer.parquet` theo múi giờ từng sàn (`VN` vs `US`); gọi `vnstock` (VNINDEX & 5 Bluechips, lỗi thì fallback `yfinance`) và `yfinance` (S&P 500, DXY, WTI, US10Y, USD/VND...) chỉ kéo các phiên còn thiếu, chuẩn hóa đơn vị giá / lỗi chia tách (`VCB`) rồi ghi nối vào buffer *(nguồn nào lỗi mạng thì lưu `last_sync_errors` để hiện cảnh báo, không làm sập luồng)*.
    2. **So High-Water Mark & cắt lô delta (`step_streaming_replay(n_sessions=None)`):** Đọc buffer, đối chiếu High-Water Mark hiện tại của từng mã trong Live DB để lấy đúng các phiên chưa nạp *(nếu bấm lại trong cùng ngày hôm nay thì bật **Intraday Upsert** cập nhật nến ATC & Volume mới nhất)*.
    3. **Đi qua Cổng kiểm toán Pandera & Cách ly (*Quarantine*) (`_run_pandera_speed_gate` $\to$ `validate_speed_delta`):** Lô delta bắt buộc qua 2 hợp đồng Pandera đường nhanh (`không Null`, `giá > 0`, `volume >= 0`, `high >= low`); dòng xấu bị tách cách ly (*Quarantine*), chỉ dòng **`100% Pass`** mới được ghi vào `fact_timeseries`, `fact_vn_bluechips` và cập nhật `dim_date`.
    4. **Đồng bộ thêm vĩ mô tháng (`sync_monthly_macro_to_live_db`):** Bổ sung 5 chuỗi vĩ mô theo tháng (`CPI`, `FEDFUNDS`, `INDPRO`, `VN_CPI`, `VN_RATE`) nếu có kỳ công bố mới vào Live DB.
    5. **Làm mới kiểm định tính dừng Phần 3 (`_refresh_part3_stationarity`):** Chạy lại `run_p3_pipeline` trên Live DB để bảng ADF/KPSS ở Tab 6 khớp ngay với chuỗi dữ liệu vừa mở rộng.
    6. **Lưu báo cáo, xóa Cache & tải lại Web (`st.rerun()`):** Lưu thống kê vào `st.session_state["last_pull_report"]`, xóa sạch cache (`backend`, `st.cache_data`, `st.cache_resource`) rồi `st.rerun()` $\rightarrow$ 4 KPI và Tab 1–6 cập nhật mốc mới, đồng thời Tab 5 tự động quét lại **Model Drift (`Z-MAD` & `KS-test`)** để báo quản trị viên xem có cần bấm `Retrain VAR` không.
  * **Đã code sẵn 2 phương án tự động hóa (chưa kích hoạt lịch):**
    1. **Cho máy đơn / quy mô nhỏ (`Windows Task Scheduler` / `cron` — `src/01_data_engineering/run_daily_sync.py`, tag `[P1-SCHEDULED-SYNC]`):** Thiết kế chạy tự động 2 mốc mỗi ngày theo giờ đóng cửa từng sàn — **`15:15` Thứ 2–Thứ 6** (sau HOSE) và **`04:15` sáng Thứ 3–Thứ 7 giờ VN** (sau NYSE) — theo quy trình 4 bước:
       * *Bước 1 (Khởi tạo Log & Sandbox):* Ghi song song ra `logs/daily_sync.log`; nếu chưa có `financial_macro_live.duckdb` thì tự `shutil.copy2` từ kho gốc 2015–2024 *(nếu chạy `--dry-run` thì chỉ mở `read_only` in VN/US Watermark rồi thoát)*.
       * *Bước 2 (Vòng lặp Retry khóa tệp 3 lần):* Bọc luồng ghi trong cơ chế thử lại tối đa **3 lần (nghỉ 5 giây/lần)** nếu đụng lỗi khóa tệp tạm thời `duckdb.IOException` / `ConnectionException` khi Web đang mở.
       * *Bước 3 (Đồng bộ 4 chặng):* Chạy tuần tự `sync_online_delta_to_replay_buffer` (kéo API vi sai, hỗ trợ cờ `--offline`) $\to$ `step_streaming_replay` (qua cổng Pandera & Quarantine ghi vào Live DB) $\to$ `sync_monthly_macro_to_live_db` (vĩ mô tháng) $\to$ `run_p3_pipeline` (cập nhật ADF/KPSS).
       * *Bước 4 (Ghi log & Web tự cập nhật):* Ghi kết quả vào `logs/daily_sync.log`; lần truy cập tiếp theo Web tự phát hiện `db_mtime` thay đổi và làm mới cache mà không cần khởi động lại Streamlit.
    2. **Cho Production doanh nghiệp (`Apache Airflow 2.x`):** Tệp DAG **`dags/it5425_lambda_dag.py`** (`[P1-AIRFLOW-DAG]`) đã code sẵn chuỗi phụ thuộc 4 bước **`P1 (API) → P2 (Pandera Gate) → P3 (ADF/KPSS) → P8 (Drift Check)`** (tự retry, dừng nhánh nếu Pandera lỗi, và báo quản trị viên duyệt `Retrain VAR`). Tuy nhiên nhóm **chưa bật Airflow server chạy trực tiếp trên máy demo** do vướng rào cản hạ tầng: **Apache Airflow không hỗ trợ chạy native trên Windows** (phụ thuộc thư viện POSIX/Linux), nên muốn bật phải dựng cả cụm **Docker Desktop / WSL2** (Postgres + Scheduler + Webserver, tốn thêm ~4–6 GB RAM) và dễ xung đột khóa tệp DuckDB giữa container Linux với Streamlit trên Windows — vì vậy nhóm để tệp DAG sẵn sàng cho môi trường server Linux Production, còn trên máy Windows kiểm chứng thực tế qua `run_daily_sync.py`.

#### Câu 3 (Phần 1 — Bảo): *"Tại sao nhóm chọn DuckDB thay vì PostgreSQL/MySQL/SQLite? Lên Production có còn dùng DuckDB không?"*
* **Trả lời (ngắn gọn, trúng trọng tâm):**
  * **2 lý do cốt lõi chọn DuckDB cho đồ án:**
    1. **Kiến trúc lưu trữ theo cột (*Columnar OLAP*) kết hợp `ASOF LEFT JOIN` bản địa:** Đồ án 99% là truy vấn phân tích chuỗi thời gian 10 năm (lợi suất, cửa sổ trượt, KPI) và bắt buộc phải ghép dữ liệu vĩ mô công bố trễ (`release_date`) với giá cổ phiếu ngày để chống *Look-ahead Bias*. SQLite/MySQL vốn lưu theo dòng cho OLTP và **không có `ASOF JOIN`**; còn DuckDB xử lý vector hóa theo cột, đọc thẳng Parquet và đẩy *Zero-copy Arrow* sang Pandas cực nhanh.
    2. **Kiến trúc nhúng không cần server (*Serverless / Embedded*):** Cả kho Gold 10 năm chỉ gói gọn trong 1 tệp `~25 MB`, giúp cả 7 thành viên chạy đồng nhất mà không tốn công dựng/bảo trì server PostgreSQL hay Docker ở quy mô đồ án.
  * **Lên Production chọn phương án tối ưu nhất:** **Tách tầng lưu trữ sang Apache Iceberg (trên S3/MinIO) và vẫn giữ DuckDB làm Compute/Query Engine đọc trực tiếp.** Phương án này giải quyết triệt để điểm yếu đơn-luồng ghi của tệp `.duckdb` cục bộ, mang lại *Time-Travel* & *Zero-copy Branching* (khớp Nhịp 6 ở Câu 1B), đồng thời **tái sử dụng trọn vẹn toàn bộ SQL `ASOF JOIN` và `DataLoader`** đã viết mà không phải đổi sang hệ CSDL mới.

#### Câu 4 (Phần 1 — Bảo): *"Lịch giao dịch Việt Nam (HOSE) nghỉ Tết, Mỹ (NYSE) nghỉ Lễ Tạ ơn, và số liệu vĩ mô tháng công bố trễ. Các em đồng bộ thế nào để không bị Look-ahead Bias (rò rỉ dữ liệu tương lai)?"*
* **Trả lời:**
  1. **Khung ngày giao dịch (HOSE vs. NYSE):** Tuyệt đối không dùng nội suy hai chiều (`bfill` hay linear interpolation). Tại tầng Silver (`clean_transform.py`), chuẩn hóa lịch Mon–Fri, chỉ dùng **Forward-Fill (`ffill`)** cho chuỗi *mức giá* phục vụ trực quan hóa và gắn 2 cờ `is_trading_day_vn`, `is_trading_day_us` để các phân hệ tính toán (tương quan Phần 6, VAR Phần 5) lọc đúng phiên thực tế.
  2. **Độ trễ công bố vĩ mô (Publication Lag):** 5 chuỗi tháng công bố trễ từ 1–16 ngày sau kỳ tham chiếu. Khung nhìn `v_market_macro_asof` trong DuckDB dùng toán tử **`ASOF LEFT JOIN`** theo mốc `release_date` đã cộng bù độ trễ, đảm bảo tại ngày $t$ chỉ nhìn thấy số liệu vĩ mô thực sự đã công bố trước hoặc tại $t$.

#### Câu 5 (Phần 1 — Bảo): *"Trong quá trình thu thập dữ liệu thực tế từ `vnstock` và `yfinance`, nhóm gặp những lỗi dữ liệu thô nào phức tạp nhất?"*
* **Trả lời (3 sự cố thực tế đã xử lý triệt để):**
  1. **Lệch ngày chia tách cổ phiếu `VCB` trên `yfinance`:** Ngày giao dịch không hưởng quyền thực tế trên HOSE (tỷ lệ chia `1.495`) là **`03/03/2025`** (giá điều chỉnh từ `91,862`đ về `61,446`đ), nhưng `yfinance` (`VCB.VN`) ghi nhận cờ `Stock Splits = 1.495` muộn 9 ngày vào **`12/03/2025`**, khiến giá trước `03/03` bị bỏ quên không hồi tố và tạo cú sụt ảo gần **`-33%`**. Nhóm bổ sung quy tắc hồi tố tường minh tại `03/03/2025` kết hợp bộ quét tự động bước nhảy giảm `>10%`.
  2. **Lỗi khối lượng `yfinance` gấp 200 lần & lệch đơn vị `vnstock`:** Ngày `24/09/2021` và `04/10/2021`, khối lượng thực tế của `FPT` (`1.45` và `2.28` triệu cp) bị `yfinance` nhân vống lên `290.89` và `457.28` triệu cp; `MWG` (`1.32` và `2.19` triệu cp) bị đẩy lên `263.76` và `438.00` triệu cp (chiếm ~60% cổ phiếu lưu hành trong 1 ngày — phi thực tế). Nhóm ưu tiên `vnstock` làm nguồn chính cho cổ phiếu Việt Nam, tự động chuẩn hóa đơn vị giá (`< 1,000` nhân `1,000`), chỉ dùng `yfinance` làm fallback kèm kiểm tra bất thường khối lượng.
  3. **Giá dầu WTI âm lịch sử `-37.63 USD` ngày `20/04/2020`** (xem thêm Câu 4).

#### Câu 4 (Phần 2 — Long): *"Tại sao không xóa dòng giá dầu WTI âm ngày 20/04/2020? Và tại sao dùng Rolling Hampel Filter thay vì Z-score cổ điển?"*
* **Trả lời:**
  1. **Xử lý giá dầu âm:** Nếu xóa dòng `20/04/2020` là làm đứt gãy chuỗi liên tục và xóa mất rủi ro đuôi cực đoan thật sự của kinh tế thế giới. Tại tầng Silver/Governance, hệ thống áp dụng **Cắt sàn kỹ thuật dương `WTI_PRICE_FLOOR = +0.01 USD`** (để $\ln(P_t/P_{t-1})$ xác định, không sinh `NaN`/`-inf`, giữ nguyên `log_return` trong biên kỹ thuật `[-8.0, +8.0]` trên Pandera schema) và bật cờ **`outlier_flag = True`** để bảo toàn dấu vết kiểm toán.
  2. **Ưu thế của Rolling Hampel Filter ($3\times\text{MAD}$) vs. Z-score:** Z-score dùng trung bình $\mu$ và độ lệch chuẩn $\sigma$ có điểm đổ vỡ (*Breakdown Point*) bằng `0%` — chính các cú sốc Black Swan kéo phình $\sigma$ làm thuật toán tự che mờ các ngoại lai nhỏ hơn (*Masking/Swamping effect*). Hampel Filter thay bằng **Trung vị trượt** và **$\text{MAD}_t = 1.4826 \times \text{median}(|x - \tilde{x}_t|)$**, đạt Breakdown Point **`50%`**, bắt chính xác `53` ngoại lai của `OIL_WTI` (`21/04/2020: -60.17%`) và `72` ngoại lai của `VNINDEX` (`28/01/2021: -6.91%`, `09/03/2020: -6.48%`).
  3. **Kiểm toán Pandera (`schemas.py`):** Cài đặt **24+ quy tắc trên 7 schemas (`strict=True` cho bảng đồng bộ)**, đảm bảo `11/11` tập dữ liệu đạt `PASSED`, `0.00%` Null và `0` bản ghi mồ côi trên Star Schema.

#### Câu 6 (Phần 1 & 2 — Bảo & Long): *"Quy trình kiểm tra dữ liệu xấu/tốt ở Tầng Batch (2015–2024) và Tầng Speed (2025–2026) có giống nhau không?"*
* **Trả lời (ngắn gọn, dễ hình dung):**
  * **Hình dung nhanh:** Tầng Batch giống như **kiểm định tổng thể trước khi xuất xưởng** (chạy nặng, soi kỹ toàn bộ 10 năm), còn Tầng Speed giống như **cổng soi an ninh nhanh tại cửa vào** (chạy nhẹ, chặn & cách ly ngay bản ghi lỗi theo từng phiên).
  * **3 điểm khác biệt cốt lõi:**
    1. **Độ sâu kiểm toán Pandera:**
       * *Batch (`quality_check.py`):* Chạy đủ **5 schemas lớn trên 11 mục tiêu Silver & Gold** (`strict=True`, tính đơn điệu ngày, miền `log_return`, khóa ngoại Star Schema) và xuất chứng chỉ `data_health_report.json`.
       * *Speed (`validate_speed_delta` trong `schemas.py`):* Chạy **cổng đường nhanh 2 schemas gọn** trước khi ghi vào Live DB — kiểm tra không `Null`, giá `> 0`, `volume >= 0` và logic nến `high >= low`.
    2. **Cách xử lý khi gặp dữ liệu xấu:**
       * *Batch:* **Hậu kiểm & sửa triệt để ở tầng Silver** rồi build lại kho gốc cho đến khi đạt `100% Pass` mới đóng băng.
       * *Speed:* **Tiền kiểm + Cách ly (*Quarantine*) từng dòng lỗi** (`lazy=True`), chỉ cho các dòng sạch đi vào Live DB để không làm sập phiên cập nhật hằng ngày.
    3. **Phát hiện bất thường:**
       * *Batch (`outlier_detector.py`):* Quét **Rolling Hampel Filter (`3×MAD`)** toàn lịch sử 10 năm để **gắn cờ `outlier_flag = True`** (giữ nguyên sự kiện lịch sử như dầu âm `20/04/2020`).
       * *Speed (`compute_speed_layer_drift`):* Tự chạy lại P3 và quét **Model Drift 2 lớp (`Z-MAD > 2.5` & `KS-test`)** so với tập nền để cảnh báo quản trị viên cân nhắc bấm `Retrain VAR`.

---

### B. Trụ Cột II: Toán học Chuỗi Thời gian & Mô hình Kinh tế lượng (Phần 3 — Dương, Phần 4 — Tuấn, Phần 5 — Đức)

#### Câu 5 (Phần 3 — Dương): *"Tại sao phải kiểm định song song cả ADF và KPSS? Và tại sao `FEDFUNDS` bị loại khỏi cờ bàn giao Phần 5?"*
* **Trả lời:**
  1. **Cặp giả thuyết đối ngẫu:** ADF có $H_0$: *Chuỗi không dừng (có nghiệm đơn vị)*; KPSS có $H_0$: *Chuỗi dừng*. Với mẫu ngắn hoặc gần nghiệm đơn vị, ADF hay bị yếu lực (*Low Power*). Kết hợp ma trận $2 \times 2$: chuỗi chỉ được xác nhận $I(0)$ (`handoff_to_part5 = True`) khi **đồng thời** ADF bác bỏ $H_0$ ($p < 0.05$) và KPSS không bác bỏ $H_0$ ($p \ge 0.05$). Nếu chỉ 1 bên đạt (ví dụ chuỗi dừng quanh xu thế *Trend-Stationary*), hệ thống gắn nhãn `inconclusive` thay vì kết luận ẩu.
  2. **Trường hợp `FEDFUNDS`:** Với tần suất tháng ($T = 119$ sau sai phân bậc 1 `diff_value`) và dạng đường bậc thang (*Step-function*), `FEDFUNDS` cho **`ADF p = 0.065 > 0.05`**. Hệ thống kiên quyết giữ trạng thái `inconclusive` (`handoff_to_part5 = False`), không cố ép số liệu; Phần 5 sau đó sử dụng $\Delta\text{FEDFUNDS}$ ở vai trò **biến ngoại sinh** (`exog`) trong mô hình và ghi nhận rõ hạn chế này.
  3. **Dải tiệm cận Bartlett ($\pm 1.96/\sqrt{T}$):** Với $T = 2,513$ phiên ngày của `VNINDEX`, dải ngưỡng là $\pm 0.0391$; với $T = 118$ tháng của `CPI`, dải là $\pm 0.1804$. Đồng thời loại bỏ cột trễ $k = 0$ ($\rho(0) \equiv 1$) theo nguyên lý Data-to-Ink của Tufte để tránh co cụm trục tung.

#### Câu 6 (Phần 4 — Tuấn): *"Tại sao chọn Robust STL thay vì phân rã cổ điển? Và tại sao Phần 5 lại KHÔNG dùng chuỗi khử mùa vụ `seasonally_adjusted` từ STL đưa vào mô hình VAR?"*
* **Trả lời:**
  1. **Tại sao chọn Robust STL:** Phân rã cổ điển bằng trung bình trượt đối xứng bị mất dữ liệu ở hai đầu mút và rất nhạy với ngoại lai (cú sốc giá dầu `20/04/2020` làm méo cả đường xu thế). Robust STL dùng vòng lặp trong/ngoài với trọng số *bisquare* gán trọng số gần `0` cho điểm cực trị, đạt sai số tái dựng tối đa chỉ **`3.64e-12`** trên toàn bộ 11 chỉ số.
  2. **Tại sao KHÔNG đưa `seasonally_adjusted` vào VAR dự báo:**
     * *Lý do 1 (Khử mùa vụ kép):* `CPI` (`CPIAUCSL`) và `INDPRO` từ FRED đã được BLS/Fed khử mùa vụ sẵn từ nguồn (thành phần mùa vụ STL tìm thêm rất nhỏ: SD `0.53` so với phần dư `1.48` ở CPI).
     * *Lý do 2 (Chống Look-ahead Bias):* Thuật toán STL làm trơn hai phía trên toàn mẫu (`in-sample`), nên thành phần tại thời điểm $t$ có chứa thông tin từ tương lai; đưa vào mô hình dự báo ngoài mẫu sẽ gây rò rỉ dữ liệu. Vì vậy chuỗi STL chỉ dùng để phân tích cấu trúc mô tả ở Tab 2, còn dữ liệu đưa vào VAR là biến giả xung từ **33 kết quả Chow test** (ví dụ `USDVND` tại Fed Hike 2022 có `F = 25.53`, Bond Crunch 2022 có `F = 24.29`).

#### Câu 7 (Phần 5 — Đức): *"Trong Phần 5, làm sao xử lý lệch lịch HOSE/NYSE mà KHÔNG làm sai phương sai? Và tại sao bậc trễ BIC chọn $p = 1$ nhưng mô hình tháng lại chạy $p = 3$?"*
* **Trả lời:**
  1. **Khác biệt giữa Bảng Giá (`market_daily`) và Đầu vào VAR:** Bảng Silver `market_daily` dùng `ffill` trên *mức giá* để vẽ đồ thị liên tục. Nhưng với VAR tính trên *lợi suất*, nếu dùng giá đã `ffill`, mỗi ngày nghỉ lễ sẽ sinh lợi suất `0.0` giả tạo làm co lệch phương sai! Do đó, Phần 5 chỉ giữ **giao các ngày cả 5 chuỗi cùng giao dịch** (`2,417` quan sát ngày từ `2015–2024`), không `ffill` lợi suất và không `bfill` (lợi suất phiên mở cửa sau kỳ nghỉ đã tự tích lũy biến động cả kỳ nghỉ). Với mô hình tháng, lợi suất ngày được cộng dồn theo tính chất cộng của log-return.
  2. **Chọn bậc trễ $p = 3$ cho mô hình tháng (`monthly_macro`):** Mặc dù BIC phạt nặng chọn $p = 1$, ở bậc $p = 1$ và $p = 2$ phần dư vẫn còn tự tương quan (chưa qua kiểm định Portmanteau $\alpha = 5\%$). Pipeline tăng dần bậc trễ tới bậc nhỏ nhất đạt nhiễu trắng là **`p = 3`** (`Portmanteau p = 0.088 > 0.05`, hệ ổn định với $\max|\lambda| = 0.806 < 1$). Với mô hình ngày (`daily_market`), giữ **`p = 1`** ($\max|\lambda| = 0.167$) và ghi nhận trung thực hiện tượng biến động tụ cụm (hiệu ứng ARCH) của chuỗi tài chính ngày.
  3. **Fan Chart & Batch Retraining:** Khoảng tin cậy $50\%, 80\%, 95\%$ tính từ ma trận phương sai sai số tích lũy $\boldsymbol{\Omega}(h) = \sum_{i=0}^{h-1} \boldsymbol{\Psi}_i \boldsymbol{\Sigma}_u \boldsymbol{\Psi}_i'$ rồi quy đổi ngược sang mức điểm. Hàm `run_model(..., db_path=...)` hỗ trợ tái huấn luyện cô lập trên Live Clone theo giao thức Phần 1.

---

### C. Trụ Cột III: Trực quan hóa, What-if & Web Dashboard (Phần 6 — Bảo, Phần 7 — Huy, Phần 8 — Dũng)

#### Câu 8 (Phần 6 — Bảo): *"Khi trực quan hóa 5 ngành Bluechips và tương quan lăn, nhóm giải quyết bài toán đè nhãn, hụt dữ liệu đầu kỳ và 'cái bẫy điểm neo' như thế nào?"*
* **Trả lời:**
  1. **Chống đè nhãn cuối đường (*Direct Labeling*):** Trong `sector_performance.py`, thay vì để legend rời rạc bắt mắt người xem nhảy qua lại, nhóm dùng nhãn trực tiếp cuối đường kết hợp thuật toán **`_resolve_label_positions()`** tự động giãn khoảng cách tối thiểu `min_gap` theo trục Y và cân bằng lại trọng tâm để 6 nhãn (`VNINDEX` + 5 mã) không bao giờ đè lên nhau.
  2. **Khắc phục "Cái bẫy điểm neo & cửa sổ cố định" (*Start-date & Window Sensitivity*):** Chỉ số tích lũy `Base-100` hay `Excess Return` đảo thứ hạng mạnh nếu chọn ngày xuất phát $t_0$ khác nhau (ví dụ `2015–2024` `FPT` dẫn đầu `+1,545%`, nhưng `2025–2026` `VIC` dẫn đầu `+1,078%`), còn các hệ số tĩnh như Beta vẫn thay đổi khi đổi chế độ cửa sổ (3Y vs 5Y vs 10Y). Do đó Tab 1 tách rõ 2 lớp: **Beta kép** đo độ nhạy rủi ro trong chu kỳ biến động tỷ giá 5 năm gần đây (tính trên lợi suất ngày $I(0)$, không nhạy với dịch chuyển điểm neo $P_{t_0}$ đơn lẻ), và **Tương quan lăn 60 phiên (*Rolling Correlation*)** trượt liên tục dọc trục thời gian để tháo bỏ hoàn toàn sự lệ thuộc vào một điểm neo cố định duy nhất.
  3. **Historical Lookback Buffer & Dung sai ngày nghỉ chéo:** Khi người dùng lọc khung `1Y` trên Sidebar, `correlation.py` tính trước cửa sổ lăn $W \in \{30, 60, 90, 180\}$ trên toàn lịch sử rồi mới cắt khung hiển thị, giúp đường tương quan liền mạch ngay từ phiên đầu kỳ; đồng thời dùng `min_periods = max(int(0.7 * W), 10)` trên tập ngày giao dịch HOSE để chịu dung sai 30% ngày nghỉ lệch pha.
  4. **Tufte & Wilke:** Loại bỏ hoàn toàn Pie chart & 3D (*Lie Factor $\approx 1.0$*), hạ lưới nền xuống alpha `6–8%`, và tách Sub-tab 1 OHLCV vào `@st.fragment` để bật/tắt SMA/Bollinger mượt mà.

#### Câu 8B (Phần 6 — Bảo): *"Tại sao nhóm chỉ lấy 5 cổ phiếu (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`)? Chỉ dùng 5 mã này có đại diện được cho cả VN-Index không?"*
* **Trả lời chính (đi thẳng vào vai trò & 3 lý do chọn 5 mã):**
  * Trước hết, nhóm **không dùng 5 mã này để thay thế VN-Index** — trên Dashboard đã có sẵn **VN-Index** làm thước đo toàn thị trường; 5 mã đóng vai trò **5 mã đầu ngành đại diện** để soi sự phân hóa bên dưới chỉ số chung, vì 3 lý do:
    1. **Đại diện cho 5 nhóm ngành trụ cột có đặc thù rủi ro khác nhau:** Ngân hàng (`VCB`), Bất động sản (`VIC`), Thép (`HPG`), Công nghệ (`FPT`) và Bán lẻ (`MWG`) — riêng Ngân hàng + Bất động sản đã chiếm **~53% vốn hóa** thị trường Việt Nam. Nhóm dùng trực tiếp 5 mã này trên Tab 1 để đo phân hóa `Excess Return`, `Market Beta`, `FX Beta (USD/VND)` và Heatmap tương quan với `Dầu WTI`, `US10Y`, `S&P 500` (cơ sở cho quyết định hạ `HPG`/`MWG` và giữ phòng thủ `VCB` ở Slide 9).
    2. **Đủ lịch sử sạch 10 năm (`2015–2026`) & thanh khoản cao:** Cả 5 mã đều là Bluechips đầu ngành niêm yết xuyên suốt 10 năm, tránh đứt chuỗi và nhiễu thanh khoản thấp.
    3. **Tuân thủ nguyên lý trực quan hóa (*Eliminate Clutter*):** Giữ đúng 5 đường cổ phiếu + trục chuẩn VN-Index giúp màu sắc tách bạch, chống đè nhãn; nếu đưa 20–30 mã vào cùng đồ thị sẽ biến thành "mớ mì Ý" (*Spaghetti chart*).
* **Ý dự phòng *(chỉ nói nếu Thầy xoáy tiếp: "Lấy 1 mã như `VIC` hay `FPT` đại diện cả ngành có bị lệch không?")*:**
  * Dạ đúng là nếu xét góc độ toàn ngành vẫn có 4 giới hạn học thuật: (i) *Rủi ro cá biệt doanh nghiệp (Idiosyncratic Risk)* — biến động riêng của `VIC` hay `FPT` không đại diện hết cho cả ngành; (ii) *Thiếu một số ngành lớn* như Dầu khí (`GAS`), Thực phẩm (`VNM`), Chứng khoán (`SSI`); (iii) *Thiên lệch kẻ sống sót (Survivorship Bias)* khi chọn các doanh nghiệp đầu ngành tồn tại tốt 2015–2026; và (iv) *Chưa gắn tỷ trọng vốn hóa*. Vì vậy nhóm chỉ dùng 5 mã làm *mẫu khảo sát phân hóa*, và nếu mở rộng thực tế sẽ thay bằng **bộ chỉ số ngành HOSE** (`VNFin`, `VNReal`, `VNInd`...) đã có sẵn trọng số vốn hóa.

#### Câu 9 (Phần 7 — Huy): *"Tại sao kéo thanh trượt What-if lại phản hồi dưới 35ms (1.5ms tính lõi)? Và tại sao S&P 500 không có mũi tên Granger tới VN-Index trên mạng lưới nhưng lại chiếm 20% trên Sankey FEVD?"*
* **Trả lời:**
  1. **Tốc độ `<35ms` (`~1.5ms` hàm `run_whatif_simulation`):** Hệ thống không ước lượng lại VAR. Bảng `fact_irf` đã lưu sẵn ma trận phản ứng xung trực giao $\boldsymbol{\Theta}_h = \boldsymbol{\Psi}_h \mathbf{P}$, nên mô phỏng chỉ là phép nhân ma trận trong RAM: $\Delta \mathbf{Y}_{t+h} = \boldsymbol{\Theta}_h \boldsymbol{\varepsilon}$.
  2. **Xử lý đa cú sốc đồng thời (Không bị nhiễu Cholesky ngay kỳ đầu):** Nếu người dùng kéo 2–3 thanh trượt cùng lúc mà cộng từng cú sốc đơn lẻ, cú sốc biến đứng trước trong thứ tự Cholesky sẽ lan sang biến đứng sau ngay ở kỳ $h=0$, làm biến đứng sau sai lệch khỏi con số trên thanh trượt. Vì vậy `whatif_engine.py` giải hệ tuyến tính tam giác dưới $\boldsymbol{\Theta}_0[S, S]\boldsymbol{\varepsilon}_S = \mathbf{d}_S$ để giữ chính xác giá trị người dùng chọn.
  3. **Nghịch lý S&P 500 (`Granger` vs. `FEVD`):** Kiểm định Granger chỉ xét giá trị *quá khứ (các kỳ trễ)* của S&P 500 ở mô hình tháng; trong khi FEVD còn tính cả *tác động cùng kỳ (contemporaneous)* thông qua phân rã Cholesky (trong đó `SP500` đứng trước `VNINDEX`), nên `SP500` vẫn đóng góp **`20.7%`** trên `Lambda Live` (`20.0%` trên Batch 2015–2024) phương sai dự báo của `VNINDEX` sau 12 tháng.
  4. **Chống Hairball trên PyVis:** Từ `110` cặp biến, thanh lọc $p$-value chỉ giữ **`16` cạnh** ở $p \le 0.05$ (`7` cạnh ở $p \le 0.01$) trên `Lambda Live` (so với `19`/`8` cạnh ở Batch 2015–2024), sinh HTML trực tiếp trong RAM (`net.generate_html()`) không ghi file đĩa, và hiển thị cảnh báo đỏ khi cú sốc kéo vượt `3x` độ lệch chuẩn phần dư lịch sử.

#### Câu 10 (Phần 8 — Dũng): *"Làm sao Streamlit giữ tốc độ chuyển Tab dưới 0.5 giây khi nhúng cả Plotly nặng và PyVis HTML? Và việc tách Dual-Mode UX giải quyết vấn đề gì?"*
* **Trả lời:**
  1. **Tối ưu hiệu năng 4 lớp:**
     * `@st.cache_resource` (`app.py`): giữ một đối tượng `DashboardBackend` dùng chung cho mọi phiên; mỗi truy vấn mở kết nối DuckDB `read_only=True` nên không tranh chấp khóa tệp.
     * `@st.cache_data` (`data_backend.py`, tag `[P8-CACHE-MTIME]`): lưu 4 KPI, Watermark, Drift, toàn vẹn Star Schema với khóa `(db_path, mtime)`. Speed Layer nạp phiên mới hoặc Retrain ghi lại tệp → `mtime` đổi → tự tính lại.
     * **SQL Pushdown + chỉ chạy Tab đang mở** (tag `[P8-LAZY-NAV]`): `st.tabs` chạy thân của *cả 4 Tab* mỗi lần rerun, nên em thay bằng `st.segmented_control` lưu Tab trong `session_state`; mỗi lần chỉ Tab đang mở được thực thi.
     * **Cách ly Namespace (`_prepare_module_env`):** dọn module trùng tên (`constants.py`, `visualizations.py`) trong `sys.modules` khi gọi xen kẽ Phần 4, 5, 6, 7.
     * Số liệu độ trễ trong báo cáo lấy từ `benchmark_latency.py` (AppTest, trung vị cold/warm), *chỉ đo thời gian thực thi phía máy chủ*, không gồm thời gian trình duyệt vẽ.
  2. **Tách Dual-Mode UX + đăng nhập phân quyền:** tài khoản `business` chỉ thấy Tab 1–4; Tab 5–6 (Retrain VAR, nạp API, Reset Sandbox) chỉ mở cho `admin`. Quyền kiểm tra lại phía máy chủ (`can_access_mode`), mật khẩu băm PBKDF2 + salt, khóa tạm sau 5 lần sai.

### D. Phản Biện Luồng Hệ Thống (Sơ Đồ Kiến Trúc & Dòng Dữ Liệu)

#### Câu 11 (Luồng hệ thống — Bảo & Long): *"Trên sơ đồ và trong code, tại sao P4, P6, P8 đọc thẳng từ `Gold Batch` qua `DataLoader` chứ không đi xuyên qua `quality_check.py` của P2?"*
* **Trả lời:**
  1. **Thiết kế chuẩn tách biệt *Data Plane* và *Audit Plane*:** Trong thực tế (Pandera, Great Expectations, dbt tests), bộ kiểm toán chỉ chạy **1 lần sau khi ETL nạp dữ liệu** để kiểm tra và xuất biên bản chứng nhận (`data_health_report.json` — `100% Pass`), không đứng làm trạm trung chuyển cho mọi lần đọc.
  2. **Giữ tốc độ & tính tách rời:** Nếu mỗi lần mở Tab 1 hay kéo thanh trượt What-if đều phải chạy lại 7 bộ schema Pandera quét hàng chục nghìn dòng thì Web sẽ bị chậm và các module bị ràng buộc chặt vào nhau.
  3. **Liên hệ Production:** Ở hệ thống doanh nghiệp lớn, bước kiểm toán P2 gắn vào pipeline theo mẫu **Write–Audit–Publish (WAP)** (nếu fail thì chặn không công bố lên kho Gold chính); còn khi đã đạt chuẩn thì các phân hệ luôn đọc thẳng từ Gold qua `DataLoader` (`read_only=True`).

---

## 3. Checklist Chuẩn Bị Trước Giờ Bảo Vệ (Dành Cho Nhóm 8)

1. **Chạy kiểm tra trước ứng dụng:** `python -m streamlit run src/08_web_dashboard/app.py` (đảm bảo ở chế độ **Lambda Live** đang hiển thị phiên chốt mới nhất `23/11/2026` cho cả VN & Mỹ: VN-Index `1,697.14`, S&P 500 `7,237.17 (+4.73%)`, cảnh báo `FPT -16.79% / 30 phiên`).
2. **Mở sẵn 2 Tab dự phòng trên trình duyệt:**
   * Tab trình duyệt 1: Giao diện Slide thuyết trình (`Slide 1–9` câu chuyện anh Minh + `Slide 10` Cảm ơn & Kết thúc + `Slide 11` Mở đầu Phản biện gắn link Sơ đồ Luồng HTML).
   * Tab trình duyệt 2: Sơ đồ Luồng Hoạt Động Tương Tác (`it5425-project-flow.html`) đang bật sẵn và Web Dashboard chạy sẵn tại Tab 1 và Tab 4 (sẵn sàng chuyển sang Tab 5 & Tab 6 ở `Quản trị Kỹ thuật` khi Thầy yêu cầu kiểm tra).
3. **Giữ nhịp ~20 phút thuyết trình (+ ~2.0–2.5 phút Slide 11 đầu phần Phản biện):** Hồi 1 (`7.5 phút` + `1.5 phút` mở đầu = `9 phút`), Hồi 2 (`5.5 phút`), Hồi 3 (`5.5 phút`), Slide 10 Cảm ơn (`~0.5 phút`); dừng đúng 2 giây ở những con số trọng tâm (`FPT 45,000đ / -49.1%`, `VIC +103.4%`, `USD/VND F=25.53`, `~39% rủi ro quốc tế / ~42% vĩ mô`, `-7.36% kịch bản Fed + tỷ giá khả thi`) để tạo sức nặng thuyết phục!
