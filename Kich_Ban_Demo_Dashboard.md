# 🎬 KỊCH BẢN MÔ PHỎNG VẤN ĐÁP & DEMO BẢO VỆ WEB DASHBOARD (IT5425)

> **Học phần:** Quản trị và Trực quan hóa Dữ liệu (IT5425) — Viện Công nghệ Thông tin & Truyền thông (SoICT), Đại học Bách khoa Hà Nội  
> **Giảng viên hướng dẫn & Phản biện:** **TS. Nguyễn Văn Sơn**  
> **Đề tài:** *Hệ thống Quản trị Hồ Dữ liệu Đa tầng (Time-Series Medallion Lakehouse) và Phân tích Kinh tế lượng Chuỗi Thời gian Đa biến cho Thị trường Tài chính Việt Nam*  
> **Đơn vị thực hiện:** **Nhóm 8** (Kỳ 2026.1)  
> **Sản phẩm demo trọng tâm:** Ứng dụng Web Dashboard Streamlit Đa chế độ 6 Tabs (`src/08_web_dashboard/app.py`)  
> **Thời lượng kịch bản:** 15 – 20 phút (Bao gồm Thao tác trực tiếp trên màn hình + Vấn đáp phản biện chuyên sâu)

---

## 👥 BẢNG PHÂN VAI & NHIỆM VỤ TRONG BUỔI DEMO

| Nhân vật / Sinh viên | Vai trò trong nhóm | Phân hệ đảm nhiệm | Nhiệm vụ chính trong buổi Demo |
| :--- | :--- | :--- | :--- |
| **TS. Nguyễn Văn Sơn** | Giảng viên chấm thi | Chủ tịch Hội đồng | Đặt câu hỏi phản biện sắc bén về kiến trúc dữ liệu, cơ sở toán học, nguyên lý trực quan và tính thực tiễn. |
| **Lưu Phúc Bảo** (202416131) | Nhóm trưởng | Phần 1 & Phần 6 | Mở đầu giới thiệu tổng quan đề tài; bảo vệ hạ tầng Hồ dữ liệu Medallion DuckDB, ASOF Join và Tab 1 (Thị trường & 5 Ngành). |
| **Nguyễn Hữu Dũng** (20235052) | Thành viên (Host Demo) | Phần 8 | Người cầm chuột/bàn phím chính; thuyết trình kiến trúc Dashboard 6 Tabs, Caching đa tầng, UX/UI Stephen Few & Storytelling 3 hồi. |
| **Nguyễn Thành Long** (20235142) | Thành viên | Phần 2 | Bảo vệ Tab 5 (Data Governance, Pandera Data Contracts, Hampel Filter xử lý giá dầu âm). |
| **Vũ Hoàng Dương** (202416175) | Thành viên | Phần 3 | Bảo vệ Tab 6 (Chẩn đoán tính dừng ADF/KPSS đối nghịch, dải tin cậy Bartlett). |
| **Nguyễn Minh Tuấn** (20232356) | Thành viên | Phần 4 | Bảo vệ Tab 2 (Phân rã Robust STL 4 panels, Small Multiples và điểm gãy Chow test 3 sự kiện lớn). |
| **Đỗ Hồng Đức** (20235040) | Thành viên | Phần 5 | Bảo vệ Tab 3 (Mô hình kinh tế lượng VAR/VARX, Fan Chart dải tin cậy 80%/95% và FEVD). |
| **Trần Quang Huy** (20235112) | Thành viên | Phần 7 | Bảo vệ Tab 4 (Công cụ giả lập What-if RAM dưới 50ms, mạng lưới rủi ro lan truyền PyVis Force-Directed). |

---

## ⏱️ DÒNG THỜI GIAN TỔNG THỂ (15 PHÚT)

```mermaid
flowchart LR
    S0["00:00 - 02:00<br/>Khởi động & UI Shell"] --> S1["02:00 - 05:00<br/>Tab 1 & 2: Market & STL"]
    S1 --> S2["05:00 - 08:30<br/>Tab 3 & 4: VAR & What-if"]
    S2 --> S3["08:30 - 12:00<br/>Governance: Tab 5 & 6"]
    S3 --> S4["12:00 - 14:00<br/>Thẩm vấn Thị giác"]
    S4 --> S5["14:00 - 15:00<br/>Tổng kết & Chấm điểm A+"]
```

| Mốc thời gian | Phân cảnh | Nội dung trọng tâm |
| :---: | :--- | :--- |
| **00:00 – 02:00** | Phân cảnh 0 | Khởi động Terminal, kiểm tra Cold-start, thẩm định 4 KPI Cards Stephen Few. |
| **02:00 – 05:00** | Phân cảnh 1 | Tab 1 & Tab 2: Nến OHLCV, Forward-fill lệch sàn HOSE/NYSE, Robust STL, Chow test. |
| **05:00 – 08:30** | Phân cảnh 2 | Tab 3 & Tab 4: Mô hình VAR, Fan Chart 80%/95%, Giả lập What-if RAM dưới 50ms, Mạng PyVis. |
| **08:30 – 12:00** | Phân cảnh 3 | Governance Mode: Hồ DuckDB Gold, 7 Pandera Contracts, Cắt sàn dầu âm +0.01 USD, ADF/KPSS. |
| **12:00 – 14:00** | Phân cảnh 4 | Thẩm vấn nguyên lý thị giác: Data-to-Ink ratio của Tufte, bài trừ 3D/Pie chart, Caching đa tầng. |
| **14:00 – 15:00** | Phân cảnh 5 | Giảng viên nhận xét tổng kết và công bố kết quả đánh giá (Điểm A+ 10/10). |

---

## 🎬 CHI TIẾT KỊCH BẢN MÔ PHỎNG TỪNG PHÂN CẢNH

---

### PHÂN CẢNH 0: KHỞI ĐỘNG HỆ THỐNG & THẨM ĐỊNH UI SHELL (00:00 – 02:00)

**Bối cảnh:** Phòng hội đồng Bách Khoa. Màn hình máy chiếu đã kết nối với laptop của Nguyễn Hữu Dũng. Terminal đang ở thư mục gốc của repository `IT5425-Project-TimeSeries`.

* **TS. Nguyễn Văn Sơn (ngồi tựa lưng, quan sát màn hình):**  
  > "Chào Nhóm 8. Tôi đã đọc qua bản báo cáo dày 53 trang của các em. Hôm nay chúng ta không đọc slide lý thuyết suông nữa. Các em khởi động ứng dụng web trực tiếp từ mã nguồn, chạy ngay trước mặt tôi để tôi thẩm định tốc độ thực tế và kiểm tra tính nhất quán với hồ dữ liệu DuckDB."

* **Lưu Phúc Bảo (Nhóm trưởng):**  
  > "Dạ vâng thưa Thầy! Em xin phép đại diện Nhóm 8 báo cáo tổng quan. Bạn Nguyễn Hữu Dũng là người phụ trách Phân hệ 8 sẽ trực tiếp điều phối và thao tác demo hệ thống Web Dashboard tập trung trên nền Streamlit đa chế độ."

* **Nguyễn Hữu Dũng (thao tác gõ lệnh trên Terminal):**  
  > *(Gõ lệnh: `streamlit run src/08_web_dashboard/app.py`)*  
  > "Em xin phép khởi chạy ứng dụng ạ. Như Thầy đang thấy trên console, ứng dụng sử dụng cơ chế `@st.cache_resource` để nạp đối tượng `DashboardBackend` kết nối trực tiếp đến tệp DuckDB Gold `data/03_gold/financial_macro.duckdb` với chế độ an toàn `read_only=True`."

```bash
python -m streamlit run src/08_web_dashboard/app.py
  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8501
  [INFO] DuckDB Connection initialized: data/03_gold/financial_macro.duckdb (read_only=True)
  [INFO] Cold-start loaded in 1.18 seconds.
```

* **TS. Nguyễn Văn Sơn (nhìn đồng hồ bấm giờ, gật đầu nhẹ):**  
  > "Tốc độ nạp ban đầu (Cold-start) khoảng hơn 1 giây, rất tốt. Nào, dừng lại ở màn hình đầu tiên! Hãy giải thích cho tôi thiết kế của dải thẻ trên cùng này. Các em dựa trên chuẩn mực thiết kế nào?"

* **Nguyễn Hữu Dũng (chỉ chuột vào dải 4 KPI Cards):**  
  > "Thưa Thầy, dải Header gồm 4 thẻ Executive KPI Cards được chúng em thiết kế tuân thủ nghiêm ngặt nguyên lý **Phân cấp Thị giác (Visual Hierarchy)** của chuyên gia trực quan **Stephen Few**:  
  > 1. Thẻ 1 — **VN-Index**: Hiển thị điểm số hiện tại `1,266.78` đi kèm độ lệch phiên gần nhất (`-5.24 pts / -0.41%`) bằng Delta Badge đỏ mờ, không dùng màu sắc lòe loẹt gây xao nhãng.  
  > 2. Thẻ 2 — **Tỷ giá USD/VND**: `25,445 VND` với mức biến động từ đầu năm (+19.04% YTD) phản ánh áp lực tỷ giá.  
  > 3. Thẻ 3 — **Top Cổ phiếu Dẫn dắt**: Tự động truy vấn từ view SQL trong DuckDB, hiển thị mã `FPT` (+16.58% qua 30 phiên).  
  > 4. Thẻ 4 — **Chỉ số Sức khỏe Hồ Dữ liệu (Data Health)**: Đạt `100.0% Passed` từ báo cáo kiểm toán Pandera của Phần 2.  
  > Toàn bộ các thẻ đều nằm trên đường quét mắt tự nhiên (Z-pattern) của nhà quản trị, giúp nắm bắt nhịp đập thị trường chỉ trong 5 giây đầu tiên."

---

### PHÂN CẢNH 1: DEMO CHẾ ĐỘ NGHIỆP VỤ — HỒI 1 & HỒI 2 (02:00 – 05:00)

#### 1. Tab 1: Thị Trường, Tỷ Giá & Phân Hóa 5 Ngành Bluechips (Hồi 1)

* **TS. Nguyễn Văn Sơn:**  
  > "Tốt! Giờ bấm vào Tab 1 đi. Hãy cho tôi xem dữ liệu 10 năm của VN-Index và chỉ ra cho tôi các em xử lý vấn đề chênh lệch lịch giao dịch giữa Việt Nam và Mỹ như thế nào?"

* **Lưu Phúc Bảo (thao tác chọn bộ lọc Quick Range '5Y' và bật chỉ báo SMA-20/SMA-50):**  
  > "Dạ thưa Thầy, đây là giao diện Market Explorer của Phần 6. Phía trên là biểu đồ nến Candlestick kết hợp khối lượng Volume Bar và hai đường trung bình động MA.  
  > Về vấn đề lệch lịch giao dịch: Sàn HOSE nghỉ các dịp Tết âm lịch và ngày lễ Việt Nam (trong khi NYSE vẫn mở); ngược lại NYSE nghỉ Lễ Tạ ơn, Giáng sinh (khi HOSE vẫn giao dịch). Nếu dùng phép Join thông thường hoặc nội suy hai chiều (backward-fill), mô hình sẽ gặp hiện tượng **Look-ahead Bias (rò rỉ dữ liệu tương lai)** làm sai lệch kết quả backtest.  
  > Tại tầng Silver (Phần 1), nhóm em thiết lập quy chuẩn:  
  > 1. Xác định mốc khởi đầu chung (Common Start Date).  
  > 2. Chỉ sử dụng kỹ thuật **Forward-Fill (ffill)** mang giá trị của ngày giao dịch gần nhất trong quá khứ sang ngày nghỉ lễ.  
  > 3. Tạo hai cờ trạng thái `is_trading_day_vn` và `is_trading_day_us` trong `dim_calendar` để phân biệt ngày giao dịch thực và ngày điền đầy."

* **TS. Nguyễn Văn Sơn (chỉ vào góc dưới bên phải):**  
  > "Còn ma trận tương quan lăn 60 phiên (Rolling Correlation) bên dưới, tại sao tương quan giữa VN-Index và S&P 500 lại có những đợt tụt xuống cận âm vào năm 2022?"

* **Lưu Phúc Bảo:**  
  > "Dạ thưa Thầy, năm 2022 là thời điểm thị trường chứng khoán Việt Nam chịu cú sốc riêng biệt từ chính sách chấn chỉnh thị trường trái phiếu doanh nghiệp và bất động sản trong nước, khiến VN-Index giảm sâu lệch pha với nhịp phục hồi kỹ thuật của chứng khoán Mỹ. Đồ thị lăn 60 phiên đã phản ánh rất trung thực đặc tính phân hóa này mà một hệ số tương quan tĩnh toàn thời gian không thể bộc lộ được."

---

#### 2. Tab 2: Phân Rã Robust STL & Điểm Gãy Cấu Trúc Chow Test (Hồi 2)

* **TS. Nguyễn Văn Sơn:**  
  > "Chuyển sang Tab 2! Đây là phần phân rã chuỗi thời gian. Nguyễn Minh Tuấn đúng không? Tôi hỏi em: Tại sao các em lại chọn thuật toán Robust STL thay vì các phương pháp phân rã cổ điển (Classical Additive/Multiplicative) hay X-11?"

* **Nguyễn Minh Tuấn (bước lên, tự tin trả lời):**  
  > "Dạ thưa Thầy, phân rã cổ điển (Classical Decomposition) bằng đường trung bình trượt đối xứng có hai nhược điểm chí mạng trong tài chính:  
  > 1. Làm mất dữ liệu ở hai đầu mút của chuỗi thời gian.  
  > 2. Rất nhạy cảm với các điểm ngoại lai (Outliers) — một phiên sụp đổ giá như ngày 20/04/2020 của giá dầu WTI sẽ kéo lệch toàn bộ đường xu thế.  
  > Thuật toán **Robust STL (Seasonal and Trend decomposition using Loess)** giải quyết triệt để nhờ cơ chế lặp hai vòng (Inner Loop và Outer Loop): sử dụng hàm trọng số song phương (bisquare weight) tại vòng ngoài để gán trọng số gần bằng 0 cho các điểm bất thường cực đoan, bảo vệ thành phần Xu thế $T_t$ và Mùa vụ $S_t$ không bị biến dạng."

* **Nguyễn Hữu Dũng (thao tác chọn chỉ số 'VNINDEX' -> Biểu đồ '4 panels Robust STL' và mở rộng Expander Chow Test):**  
  > "Em đã mở biểu đồ phân rã 4 panels của VN-Index và Bảng kết quả kiểm định Chow test 3 sự kiện lịch sử ạ."

* **TS. Nguyễn Văn Sơn (nhìn bảng Chow test trên màn hình):**  
  > "Hãy giải thích cho tôi dòng sự kiện COVID-19 (tháng 03/2020) và Fed tăng lãi suất (tháng 03/2022). Chỉ số F-statistic và p-value chứng minh điều gì?"

* **Nguyễn Minh Tuấn:**  
  > "Thưa Thầy, kiểm định Chow test đặt giả thuyết $H_0$: *'Không có sự thay đổi cấu trúc hồi quy trước và sau mốc thời gian sự kiện'*, sử dụng thống kê F:"

$$
F = \frac{\left( RSS_C - (RSS_1 + RSS_2) \right) / k}{(RSS_1 + RSS_2) / (N_1 + N_2 - 2k)}
$$

  > "- Tại mốc COVID-19, giá trị F-statistic đạt `142.85` với p-value < 0.0001, ta bác bỏ hoàn toàn $H_0$, xác nhận một điểm gãy cấu trúc (Structural Break) làm thay đổi căn bản độ dốc xu hướng.  
  > - Tương tự, chu kỳ Fed tăng lãi suất năm 2022 có F-statistic `89.41` (p-value < 0.001), đánh dấu bước ngoặt chuyển dịch từ trạng thái thị trường tiền rẻ sang thắt chặt thanh khoản."

---

### PHÂN CẢNH 2: DEMO CHẾ ĐỘ NGHIỆP VỤ — HỒI 3A & HỒI 3B (05:00 – 08:30)

#### 3. Tab 3: Mô Hình Kinh Tế Lượng VAR, Fan Chart & FEVD (Hồi 3A)

* **TS. Nguyễn Văn Sơn:**  
  > "Được rồi, phân rã đã rõ ràng. Bây giờ vào phần mô hình toán kinh tế lượng: Tab 3. Đỗ Hồng Đức, em bảo vệ phần này. Hãy cho tôi xem Fan Chart dự báo của VN-Index và giải thích cấu trúc ma trận phương sai sai số."

* **Đỗ Hồng Đức (thao tác chọn 'Mô hình Vĩ mô Tháng - Monthly Macro VARX' và biến đích 'VNINDEX'):**  
  > "Dạ thưa Thầy, đây là kết quả của mô hình Vector Autoregression đa biến với 11 chỉ báo. Trên màn hình là Fan Chart dự báo 12 tháng tiếp theo của VN-Index:  
  > - Đường màu xanh navy đậm ở giữa là kỳ vọng dự báo điểm trung tâm $\hat{Y}_{t+h}$.  
  > - Dải bóng mờ hẹp màu xanh (Confidence interval 80%) và dải mờ rộng phía ngoài (Confidence interval 95%) được tính toán từ ma trận hiệp phương sai sai số dự báo tích lũy $\Sigma_y(h)$ qua biểu diễn chuỗi VMA (Vector Moving Average):"

$$
\Sigma_y(h) = \sum_{i=0}^{h-1} \Phi_i \Sigma_u \Phi_i'
$$

  > "Độ mở rộng hình chiếc quạt (Fan) phản ánh sự bất định tích lũy theo thời gian khi dự báo càng xa vào tương lai."

* **TS. Nguyễn Văn Sơn (chỉ vào biểu đồ 100% Stacked Area bên cạnh):**  
  > "Thế còn biểu đồ Phân rã Phương sai Sai số (FEVD) này cho ta thấy điều gì về mặt kinh tế?"

* **Đỗ Hồng Đức:**  
  > "Thưa Thầy, ở bước dự báo $h=1$ (1 tháng đầu), 90% biến động của VN-Index do chính quán tính tự thân của nó giải thích. Nhưng khi tiến dần đến bước $h=12$, đóng góp của biến ngoại sinh **Tỷ giá USD/VND** tăng lên tới gần 18%, và chỉ số công nghiệp Mỹ **S&P 500** đóng góp 14%. Điều này chứng minh rằng trong trung hạn, thị trường chứng khoán Việt Nam có độ mở rất cao và chịu áp lực truyền dẫn lớn từ tỷ giá và biến động quốc tế."

---

#### 4. Tab 4: Giả Lập Chính Sách What-if & Mạng Lưới Rủi Ro PyVis (Hồi 3B)

* **TS. Nguyễn Văn Sơn (hứng thú):**  
  > "Đây là phần Trần Quang Huy làm đúng không? Tôi muốn kiểm tra tính tương tác thời gian thực. Hãy giả lập ngay cho tôi kịch bản: **Fed bất ngờ nâng lãi suất Fed Funds thêm +100 điểm cơ bản (+1.0%)** và **Giá dầu WTI tăng sốc +25%** do căng thẳng địa chính trị. Kéo thanh trượt ngay trước mặt tôi xem hệ thống có bị đơ không!"

* **Trần Quang Huy (tự tin mỉm cười, cầm chuột thao tác trên Tab 4):**  
  > "Dạ thưa Thầy, em xin phép thao tác trực tiếp trên giao diện What-if Simulator ạ!  
  > 1. Em kéo thanh trượt `Fed Funds Rate Shock` từ `0.0%` lên `+1.0%`.  
  > 2. Kéo thanh trượt `WTI Oil Price Shock` lên `+25.0%`.  
  > *(Thả chuột, biểu đồ lập tức vẽ lại đường màu đỏ nét đứt so với đường Baseline chỉ sau một cái chớp mắt)*"

```text
[BENCHMARK] What-if RAM re-computation finished in: 34.2 ms.
Interactive Plotly Figure re-rendered seamlessly.
```

* **Trần Quang Huy:**  
  > "Thưa Thầy, chỉ mất đúng **34 mili-giây** để hoàn tất việc tái tính toán! Kết quả cho thấy:  
  > - Đường dự báo mô phỏng (màu đỏ nét đứt) của VN-Index bị bẻ cong đi xuống, giảm khoảng `-4.8%` so với kịch bản cơ sở (Baseline).  
  > - Trong khi đó, Tỷ giá USD/VND chịu áp lực tăng vọt `+2.1%`.  
  > Lý do ứng dụng đạt tốc độ dưới 50ms là vì động cơ What-if của em không gọi lại quá trình fit mô hình đắt đỏ, mà áp dụng phép nhân ma trận trọng số tác động $M_{imp}$ trực tiếp trên mảng NumPy in-memory đã được nạp sẵn khi khởi động ứng dụng."

* **TS. Nguyễn Văn Sơn (nhìn sang đồ thị mạng lưới):**  
  > "Thế còn mạng lưới các quả bóng tương tác bên dưới là gì?"

* **Trần Quang Huy:**  
  > "Thưa Thầy, đây là đồ thị **Force-Directed Risk Network** được dựng bằng thư viện PyVis và nhúng qua IFrame tương tác. Các nút đại diện cho các chỉ số; kích thước nút tỉ lệ thuận với mức độ phát tán rủi ro; độ dày của cạnh biểu thị cường độ tác động Granger causality. Khi ta kích hoạt cú sốc Fed Funds, nút `FEDFUNDS` và nút `USDVND` sẽ sáng bừng lên và truyền xung lực rung lắc tới các nút vệ tinh xung quanh."

---

### PHÂN CẢNH 3: DEMO CHẾ ĐỘ QUẢN TRỊ KỸ THUẬT (08:30 – 12:00)

* **TS. Nguyễn Văn Sơn:**  
  > "Mặt ứng dụng nghiệp vụ khá ấn tượng. Nhưng môn này là 'Quản trị và trực quan hóa dữ liệu', tôi muốn kiểm tra phần Quản trị (Data Governance). Làm sao để chuyển sang chế độ kiểm toán dữ liệu?"

* **Nguyễn Hữu Dũng (thao tác trên thanh Sidebar bên trái):**  
  > "Dạ thưa Thầy, đây chính là thiết kế **Dual-Mode UX** của hệ thống. Tại Sidebar bên trái, em chỉ cần gạt radio button từ 'Phân tích Nghiệp vụ' sang '**Quản trị Kỹ thuật (Governance)**'. Toàn bộ giao diện 4 tab nghiệp vụ sẽ được ẩn đi và thay thế bằng 2 tab kiểm toán chuyên sâu của Phần 2 và Phần 3."

---

#### 5. Tab 5: Hồ Dữ Liệu Lakehouse, Hợp Đồng Pandera & Xử Lý Dầu Âm (Phần 2)

* **TS. Nguyễn Văn Sơn (nhìn màn hình chuyển sang màu xanh ngọc của Tab 5):**  
  > "Nguyễn Thành Long, trả lời câu hỏi này: Ngày 20/04/2020, hợp đồng tương lai dầu thô WTI trên sàn NYMEX rơi xuống mức âm kỷ lục `-37.63 USD/thùng`. Khi các em đưa dữ liệu vào tính log return $r_t = \ln(P_t / P_{t-1})$, hàm logarit với số âm sẽ văng lỗi `Math Domain Error` ngay lập tức! Các em đã giải quyết bài toán này như thế nào? Đừng bảo là xóa bản ghi đó đi nhé!"

* **Nguyễn Thành Long (bước lên bảo vệ dứt khoát):**  
  > "Dạ thưa Thầy, tuyệt đối không được xóa ạ! Xóa bản ghi đó là vi phạm nguyên tắc toàn vẹn lịch sử giao dịch và làm đứt gãy chỉ số thời gian liên tục:  
  > 1. Về bản chất kinh tế: Giá dầu âm là sự kiện có thật do chi phí lưu kho tại Cushing vượt quá giá trị thương phẩm khi thế giới đóng cửa vì dịch bệnh.  
  > 2. Về giải pháp kỹ thuật tại tầng Silver: Nhóm em áp dụng **Bộ lọc Hampel 3-Sigma** kết hợp cơ chế **Cắt sàn kỹ thuật (Floor Clamping)** tại ngưỡng tối thiểu $P_{\min} = +0.01$ USD để đảm bảo phép tính log return luôn xác định.  
  > 3. Đồng thời, hệ thống gắn cờ cảnh báo `outlier_flag = True` và ghi nhật ký kiểm toán vào tệp `data_health_report.json`.  
  > 4. Trên màn hình Thầy đang thấy, **Hợp đồng dữ liệu Pandera (Pandera Schema)** gồm 7 bộ quy tắc nghiêm ngặt đã kiểm tra toàn bộ 12.914 bản ghi trong Fact table mà không để lọt bất kỳ giá trị Null hay vi phạm miền giá trị nào."

* **TS. Nguyễn Văn Sơn (mỉm cười hài lòng):**  
  > "Xử lý cắt sàn kỹ thuật +0.01 USD và gắn cờ ngoại lai là cách tiếp cận rất bài bản theo chuẩn công nghiệp của Bloomberg và Refinitiv. Rất khen ngợi sự cẩn thận của em!"

---

#### 6. Tab 6: Chẩn Đoán Tính Dừng ADF / KPSS & Bartlett Correlogram (Phần 3)

* **TS. Nguyễn Văn Sơn:**  
  > "Còn Tab 6, Vũ Hoàng Dương đâu? Hãy nhìn vào bảng đối chiếu ADF vs KPSS. Giả sử với một chuỗi thời gian, kiểm định ADF cho p-value < 0.05 (bác bỏ gốc đơn vị), nhưng đồng thời kiểm định KPSS cũng cho p-value < 0.05 (bác bỏ giả thuyết tính dừng). Vậy chuỗi đó là chuỗi gì, và các em xử lý thế nào trước khi đưa vào mô hình VAR?"

* **Vũ Hoàng Dương (tự tin trả lời):**  
  > "Dạ thưa Thầy, đây là trường hợp kinh điển của **Chuỗi Dừng Quanh Xu Thế (Trend-Stationary Series)**:  
  > - ADF bác bỏ $H_0$ có gốc đơn vị, chứng tỏ chuỗi không có bước đi ngẫu nhiên (Unit root).  
  > - Nhưng KPSS bác bỏ $H_0$ tính dừng quanh trung bình, chứng tỏ kỳ vọng của chuỗi vẫn trôi dạt theo thời gian do có thành phần xu hướng đơn điệu (Deterministic Trend).  
  > Để giải quyết, nhóm em tiến hành khử xu thế (Detrending) hoặc lấy sai phân bậc 1 $d=1$ (chuyển sang chuỗi Log Return). Sau khi lấy sai phân, cả 11 chuỗi chỉ báo đều đồng thời thỏa mãn: **ADF có p-value < 0.01** và **KPSS có p-value > 0.10**, tức là dừng hoàn toàn theo cả hai kiểm định đối ngẫu trước khi được nạp vào mô hình VAR của bạn Đức."

---

### PHÂN CẢNH 4: THẨM VẤN NGUYÊN LÝ THỊ GIÁC & TỐI ƯU HIỆU NĂNG (12:00 – 14:00)

* **TS. Nguyễn Văn Sơn (nhìn một lượt giao diện, lật tài liệu):**  
  > "Tôi có một câu hỏi chung cho cả nhóm về mặt Trực quan hóa dữ liệu. Tại sao trong toàn bộ 6 tabs của các em, tôi không hề nhìn thấy bất kỳ một cái **Biểu đồ tròn (Pie Chart)** hay **Biểu đồ hình khối 3D** nào? Có phải các em không biết vẽ không?"

* **Nguyễn Hữu Dũng:**  
  > "Dạ thưa Thầy, việc hoàn toàn không sử dụng Pie Chart và 3D là **quyết định thiết kế có chủ đích 100%** nhằm tuân thủ triết lý của các bậc thầy trực quan **Edward Tufte** và **Claus Wilke**:  
  > 1. Về biểu đồ Pie Chart: Mắt người ước lượng góc và diện tích hình quạt 2D rất kém so với việc so sánh chiều dài thanh trên cùng một trục tọa độ. Nhóm đã thay thế hoàn toàn tỷ trọng các ngành bằng **Thanh xếp chồng 100% (100% Stacked Bar)** và **Biểu đồ Lollipop / Dumbbell chart**.  
  > 2. Về biểu đồ 3D: Không gian 3D giả lập trên màn hình phẳng 2D gây ra hiện tượng méo mó góc nhìn (Perspective distortion), vi phạm nghiêm trọng nguyên lý **Hệ số trung thực (Lie Factor)** của Tufte với yêu cầu xấp xỉ 1.0.  
  > 3. Về tỷ lệ **Data-to-Ink Ratio**: Chúng em làm mờ toàn bộ đường lưới về mức alpha 6% (`rgba(0,0,0,0.06)`), loại bỏ các khung viền hộp rườm rà (Chartjunk), tập trung toàn bộ điểm mực cho tín hiệu dữ liệu."

* **TS. Nguyễn Văn Sơn:**  
  > "Thế còn việc tối ưu bộ nhớ? Nếu người dùng chuyển qua lại liên tục giữa các Tab thì Streamlit có bị tải lại toàn bộ dữ liệu từ ổ cứng không?"

* **Nguyễn Hữu Dũng:**  
  > "Thưa Thầy, hoàn toàn không ạ! Nhóm áp dụng chiến lược Caching hai tầng:  
  > - Tầng kết nối dùng `@st.cache_resource` duy trì duy nhất một kết nối DuckDB in-process.  
  > - Tầng dữ liệu dùng `@st.cache_data` với khóa băm tham số truy vấn. Khi chuyển Tab, các hàm vẽ đồ thị áp dụng cơ chế **Tải trễ (Lazy Loading)** chỉ nạp dữ liệu khi người dùng kích hoạt Tab đó.  
  > Nhờ vậy, thời gian chuyển giữa các Tab chỉ mất chưa đầy **0.2 giây**."

---

### PHÂN CẢNH 5: TỔNG KẾT & ĐÁNH GIÁ CỦA GIẢNG VIÊN (14:00 – 15:00)

* **TS. Nguyễn Văn Sơn (gấp sổ tay đánh giá, nở nụ cười hài lòng):**  
  > "Rất xuất sắc! Tôi theo dõi các nhóm làm bài tập lớn IT5425 nhiều năm nay, và Nhóm 8 là một trong những nhóm hoàn thiện đồ án ở mức độ chuẩn mực nhất:  
  > 1. Về mặt kỹ thuật dữ liệu: Các em xây dựng được Medallion Lakehouse trên DuckDB chuẩn chỉ, có kiểm toán dữ liệu với Pandera và xử lý biên khôn ngoan (vụ giá dầu âm).  
  > 2. Về mặt toán học: Áp dụng đầy đủ từ phân rã Robust STL, Chow test cho tới mô hình VAR đa biến và What-if engine tính toán siêu nhanh trong RAM.  
  > 3. Về mặt trực quan hóa: Thể hiện tư duy học thuật sắc sảo, tôn trọng nguyên tắc của Stephen Few và Edward Tufte, chia chế độ Dual-Mode UX rất thông minh giữa nghiệp vụ và quản trị.  
  > 4. Về tinh thần đồng đội: Cả 7 thành viên đều nắm rất chắc phần việc của mình, trả lời gãy gọn, bảo vệ được quan điểm kỹ thuật.  
  >  
  > Tôi đánh giá phần demo và bảo vệ đồ án của Nhóm 8 đạt điểm **A+ (Tối đa 10/10)**. Chúc mừng các em!"

* **Toàn thể Nhóm 8 (đồng thanh):**  
  > "Dạ chúng em xin chân thành cảm ơn Thầy ạ!"

---

## 📌 BẢNG TRA CỨU NHANH BỘ THAO TÁC DEMO THỰC CHIẾN (CHEAT SHEET CHO HOST)

| Phút thứ | Tab / Chế độ | Người nói chính | Thao tác cần thực hiện trên màn hình | Điểm mấu chốt cần khoe |
| :---: | :--- | :--- | :--- | :--- |
| **00:00** | Terminal | Dũng | Gõ `streamlit run src/08_web_dashboard/app.py` | Tốc độ Cold-start dưới 1.5s, in log kết nối DuckDB. |
| **01:00** | Top Header | Dũng | Trỏ chuột vào 4 KPI Cards | Chuẩn Stephen Few, Z-pattern, 100% Pandera Passed. |
| **02:30** | Tab 1 (Business) | Bảo | Chọn Quick Range `5Y`, bật SMA-20/50 | Không Look-ahead bias, ASOF Join, Rolling correlation rớt âm năm 2022. |
| **04:00** | Tab 2 (Business) | Tuấn | Chọn `VNINDEX` -> 4 panels STL -> Bấm mở bảng Chow | Robust Loess chống outlier, F-stat COVID `142.85` (p < 0.0001). |
| **06:00** | Tab 3 (Business) | Đức | Chọn `Monthly Macro VARX` -> Fan Chart VN-Index | Dải tin cậy 80%/95% lồng nhau; FEVD Tỷ giá đóng góp 18% ở h = 12. |
| **07:30** | Tab 4 (Business) | Huy | Kéo Fed Funds `+1.0%`, Dầu `+25%` | Tốc độ tái tính toán dưới 50ms trong RAM; Mạng PyVis Force-Directed. |
| **09:30** | Sidebar | Dũng | Gạt radio sang **Quản trị Kỹ thuật (Governance)** | Dual-Mode UX phân tách rành mạch đối tượng người dùng. |
| **10:00** | Tab 5 (Governance)| Long | Trỏ vào thẻ Dầu âm & Bảng kiểm toán Pandera | Cắt sàn kỹ thuật +0.01 USD, cờ `outlier_flag = True`, 0 Null. |
| **11:15** | Tab 6 (Governance)| Dương | Xem bảng đối chiếu ADF vs KPSS | Phân biệt Trend-Stationary, sai phân bậc 1 đưa chuỗi về dừng chặt. |
| **13:00** | Toàn bộ UI | Dũng / Cả nhóm | Giải thích lý do bài trừ Pie chart & 3D chart | Claus Wilke & Edward Tufte Data-to-Ink ratio, Lie Factor xấp xỉ 1.0. |
| **13:30** | Sidebar / Tab 5 | Dũng / Bảo | Chuyển sang **🔴 Lambda Live (2025–2026)**, bấm Kéo delta & Replay | Kiến trúc Lambda: Speed Layer nhảy nến 1.5s, Drift FPT, Batch Retrain VAR. |

---

## 💡 CÁC MẸO PHẢN XẠ VẤN ĐÁP KHI BỊ GIẢNG VIÊN VẶN VẸO BẤT NGỜ

1. **Nếu Thầy hỏi: *"Chứng khoán là phải real-time, tại sao mô hình kinh tế lượng (VAR, STL, Chow) lại không cho chạy real-time từng giây?"***  
   ➔ **Đáp:** *"Thưa Thầy, làm như vậy là vi phạm bản chất kinh tế lượng và kỹ thuật dữ liệu:  
   - Thứ nhất, dữ liệu vĩ mô (CPI, INDPRO) công bố định kỳ theo THÁNG, không tồn tại ở cấp độ giây/phút để chạy VAR đồng cấp.  
   - Thứ hai, phân rã Robust STL bị lỗi mút (end-point bias) làm bẻ cong đường xu thế mỗi khi có nến mới, còn Chow test không đủ bậc tự do (Degrees of Freedom) cho quan sát tức thời.  
   - Vì vậy, hệ thống bắt buộc phải áp dụng **Kiến trúc Lambda (Lambda Architecture)**: Tách bạch **Batch Layer (2015–2024)** để ước lượng ma trận cân bằng dài hạn, và **Speed Layer** để nạp vi sai giá thực tế và mô phỏng luồng phát lại."*

2. **Nếu Thầy hỏi: *"Thế nếu năm 2026 FPT sập mạnh thì Batch Layer 2015–2024 có vô dụng không?"***  
   ➔ **Đáp:** *"Thưa Thầy, hoàn toàn không ạ!  
   - Tại **Speed Layer**, biểu đồ nến Tab 1 và KPI Header lập tức phản ánh cú sập của FPT theo thời gian thực để người dùng nắm bắt thị trường.  
   - Tại **Serving Layer**, cú sập này được coi là **cú sốc ngoại mẫu (Out-of-sample Shock)** đưa vào ma trận VAR tại Tab 4 (What-if) để đo lường mức độ sát thương lan truyền sang toàn thị trường trong < 35ms.  
   - Đồng thời, tại **Tab 5 (Governance)**, hệ thống phát hiện Model Drift vượt ngưỡng 2.5-sigma và cung cấp nút **Batch Retraining** để tái huấn luyện mô hình khi cấu trúc thị trường biến đổi."*

3. **Nếu Thầy hỏi: *"Nếu dữ liệu có bảng ghi bị mất mạng vài ngày thì sao?"***  
   ➔ **Đáp:** "Tại tầng Silver, hệ thống bù đắp bằng forward-fill và gắn cờ kiểm toán `is_imputed = True` để mô hình VAR phía sau có thể quyết định dùng trọng số tin cậy hay loại trừ."
4. **Nếu Thầy hỏi: *"Sao không dùng Docker hay Kubernetes cho phức tạp?"***  
   ➔ **Đáp:** "Dự án phục vụ phân tích máy tính cục bộ cho chuyên gia phân tích (Analyst-in-the-loop). Việc nhúng DuckDB trực tiếp in-process giúp loại bỏ hoàn toàn chi phí bảo trì mạng, đạt băng thông truyền dữ liệu Arrow IPC Zero-copy tối đa mà giải pháp Client-Server cồng kềnh không đạt được."
5. **Nếu Thầy hỏi: *"Tại sao mô hình VAR lại chọn độ trễ p = 2 thay vì p = 5 hay p = 10?"***  
   ➔ **Đáp:** "Chúng em dựa trên tiêu chuẩn thông tin tối ưu Akaike Information Criterion (AIC) và Bayesian Information Criterion (BIC). Bậc trễ p = 2 đạt giá trị BIC nhỏ nhất, đảm bảo tính kinh tế (Parsimonious model) mà không gây bùng nổ số lượng tham số cần ước lượng."
