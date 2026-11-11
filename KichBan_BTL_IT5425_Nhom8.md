# KỊCH BẢN TỔNG QUAN: BÀI TOÁN & MỐI QUAN HỆ 8 MẢNG CHUYÊN MÔN
**(BÁO CÁO TIẾN ĐỘ BÀI TẬP LỚN — CHECKPOINT THUYẾT TRÌNH VỚI GIẢNG VIÊN)**  
**Học phần:** Quản trị Dữ liệu và Trực quan hóa (IT5425) — Kỳ 2026.1  
**Đơn vị:** Trường Công nghệ Thông tin và Truyền thông (SOICT) — Đại học Bách Khoa Hà Nội  
**Tài liệu tham chiếu:** [KeHoach_BTL_IT5425_Nhom7.tex](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/KeHoach_BTL_IT5425_Nhom7.tex) | [KeHoach_Commits_Lambda_Architecture.md](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/KeHoach_Commits_Lambda_Architecture.md)

---

## 0. Bối Cảnh Chủ Đề Gốc & Mối Liên Hệ Với Đề Tài Nhóm Chọn

> **Chủ đề lý thuyết được Giảng viên giao:**  
> *"Time series, Statistics for stationary process: Asymptotic results for stationary time series. Estimating trend and seasonality. Nonparametric methods. Multidimensional time series, multidimensional ARMA and ARIMA models, parameter estimation, forecasting, variance decomposition; Statistical applications to economics, modelling of economics and financial data."*

### 0.1. Tóm Tắt Bản Chất Chủ Đề Gốc
Chủ đề Giảng viên giao là quy trình chuẩn mực trong phân tích và dự báo chuỗi thời gian, gồm **4 khối kiến thức nền tảng**:
1. **Kiểm định tính dừng (*Stationarity*):** Chuẩn hóa chuỗi thời gian về trạng thái ổn định (loại bỏ xu hướng biến động theo thời gian) nhằm triệt tiêu hiện tượng "hồi quy giả mạo", làm tiền đề toán học tin cậy cho các bước ước lượng tiếp theo.
2. **Bóc tách xu thế & Mùa vụ (*Trend & Seasonality*):** Sử dụng các phương pháp phi tham số linh hoạt để phân rã chuỗi dữ liệu thành 3 thành phần độc lập: xu thế dài hạn, chu kỳ mùa vụ lặp lại và nhiễu ngẫu nhiên.
3. **Mô hình tương tác đa biến & Phân rã phương sai (*Multidimensional Models & Variance Decomposition*):** Mở rộng từ phân tích chuỗi đơn lẻ sang hệ thống đa biến (mô hình VAR/VARX) để đồng thời nắm bắt tác động qua lại giữa các chuỗi số, dự báo tương lai và lượng hóa tỷ lệ lan truyền rủi ro giữa các biến số.
4. **Ứng dụng kinh tế – tài chính (*Economic & Financial Modeling*):** Vận dụng mô hình thống kê vào thực tế nhằm giải thích cơ chế lan truyền từ các chính sách vĩ mô (lãi suất, lạm phát, giá dầu, tỷ giá) đến thị trường chứng khoán và các nhóm ngành kinh tế.

### 0.2. Mối Liên Hệ & Định Hướng Đề Tài Nhóm Chọn
Đề tài của nhóm — ***"Hệ Thống Quản Trị Hồ Dữ Liệu Đa Tầng & Trực Quan Hóa Chuỗi Thời Gian: Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính"*** — kế thừa trọn vẹn 4 khối lý thuyết trên, đồng thời gắn liền trực tiếp với tôn chỉ môn học **Quản trị Dữ liệu và Trực quan hóa (IT5425)**:

* **Ánh xạ lý thuyết vào 8 mảng chuyên môn:**
  * *Xử lý tính dừng:* [Phần 3 (Dương)] biến đổi dữ liệu, kiểm định tính dừng (ADF, KPSS) và xác định dải ngưỡng tin cậy để nhận diện bậc trễ mô hình.
  * *Bóc tách xu thế & Mùa vụ:* [Phần 4 (Tuấn)] ứng dụng thuật toán Robust STL phân tách xu thế - mùa vụ và thực hiện kiểm định điểm gãy cấu trúc tại các biến cố lịch sử.
  * *Mô hình đa biến & Lan truyền rủi ro:* [Phần 5 (Đức)] & [Phần 7 (Huy)] xây dựng hệ VAR/VARX đa biến, tạo dải dự báo bất định (Fan Chart), phân rã phương sai sai số (FEVD) và phát triển động cơ giả lập kịch bản chính sách What-if tương tác tức thì.
  * *Ứng dụng kinh tế thực tiễn:* Mô hình hóa luồng lan truyền khép kín: Vĩ mô Quốc tế $\to$ Vĩ mô Nội địa & Tỷ giá $\to$ Thị trường VN-Index & 5 Ngành Cổ phiếu Trụ cột HOSE.
* **Phân định Ranh giới Học thuật:**
  * **Tuyệt đối KHÔNG PHẢI là bài toán "Dự đoán giá chứng khoán":** Đề tài hoàn toàn không đi theo hướng tiếp cận "hộp đen" (machine learning ngây thơ / trading bot lướt sóng) để cố đoán điểm số ngày mai kiếm lời — vốn là hướng đi vi phạm các tiền đề thống kê chuỗi thời gian và dễ rơi vào bẫy hồi quy ngụy tạo do tính chất bước đi ngẫu nhiên không dừng ($I(1)$).
  * **Bản chất cốt lõi là Kinh tế lượng Vĩ mô Đa biến kết hợp Giám sát Thị trường Đa chiều:** Đề tài tập trung vào 2 tầng năng lực thống nhất:
    - *Tầng Giám sát & Khám phá Thực nghiệm (EDA):* Nhận định nhịp đập và "sức khỏe" chung của thị trường tài chính (hàn thử biểu phản ánh kỳ vọng kinh tế vĩ mô) thông qua biến động điểm số VN-Index, thanh khoản toàn sàn và dải biên độ dao động Bollinger Bands của 5 ngành Bluechips trụ cột.
    - *Tầng Kinh tế lượng Chuyên sâu (Econometric Core):* (1) Kiểm chứng chặt chẽ tính dừng tiệm cận (ADF, KPSS, dải tiệm cận Bartlett), (2) Phân rã chu kỳ phi tham số Robust STL & kiểm định gãy cấu trúc Chow test, (3) Phân rã phương sai sai số dự báo (FEVD) để lượng hóa tỷ lệ lan truyền rủi ro giữa các biến số vĩ mô quốc tế, tỷ giá USD/VND và thị trường tài chính, và (4) Giả lập kịch bản cú sốc chính sách What-if hỗ trợ quản trị rủi ro hệ thống.

---

## 1. Bài Toán Nhóm Đang Cố Gắng Giải Quyết Là Gì?

### 1.1. Tên Đề Tài & Phạm Vi Nghiên Cứu
* **Tên chính thức:** *Hệ Thống Quản Trị Hồ Dữ Liệu Đa Tầng & Trực Quan Hóa Chuỗi Thời Gian: Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính (2015 – 2026)*.
* **Phạm vi Dữ liệu theo Kiến trúc Lambda:**
* Bộ dữ liệu chuẩn mực mở rộng gồm 11 chuỗi chỉ số vĩ mô – tài chính liên tục kết hợp 5 chuỗi cổ phiếu trụ cột đại diện 5 ngành kinh tế trên sàn HOSE, khép kín kênh truyền dẫn từ Vĩ mô Quốc tế $\to$ Vĩ mô Nội địa & Tỷ giá $\to$ Thị trường & Ngành Cổ phiếu Việt Nam:
  * *Nhóm 6 chuỗi Thị trường Tài chính & Tỷ giá tần suất Ngày (`Daily`):* `VNINDEX` (Chứng khoán Việt Nam — biến mục tiêu trọng tâm, nguồn `vnstock`), `SP500` (Chứng khoán Mỹ), `OIL_WTI` (Giá dầu thô WTI / Chi phí năng lượng đầu vào), `US10Y` (Lợi suất Trái phiếu Chính phủ Mỹ 10 năm), `DXY` (Chỉ số sức mạnh đồng USD), và **`USDVND`** (Tỷ giá giao ngay USD/VND — kênh truyền dẫn áp lực tỷ giá trực tiếp vào dòng vốn ngoại và chính sách tiền tệ Việt Nam).
  * *Nhóm 5 chuỗi Kinh tế Vĩ mô Quốc tế & Nội địa Việt Nam tần suất Tháng (`Monthly`):* `CPI` (Chỉ số giá tiêu dùng Mỹ), `FEDFUNDS` (Lãi suất điều hành Cục Dự trữ Liên bang Mỹ), `INDPRO` (Chỉ số sản xuất công nghiệp Mỹ), **`VN_CPI`** (Chỉ số giá tiêu dùng / Lạm phát nội địa Việt Nam), và **`VN_RATE`** (Lãi suất điều hành / Chiết khấu của Ngân hàng Nhà nước Việt Nam).
  * *Nhóm 5 chuỗi Cổ phiếu Trụ cột Phân hóa Ngành tại Việt Nam (`VN_BLUECHIPS` - `Daily`):* **`VCB`** (Ngân hàng — nhạy cảm lãi suất/tỷ giá), **`FPT`** (Công nghệ & Xuất khẩu phần mềm — hưởng lợi USD tăng, có mô phỏng cú sốc điều chỉnh sâu trong năm 2026), **`HPG`** (Thép & Vật liệu — nhạy cảm chu kỳ sản xuất và giá nguyên liệu), **`VIC`** (Bất động sản — nhạy cảm chi phí vốn và trái phiếu), và **`MWG`** (Bán lẻ tiêu dùng — nhạy cảm lạm phát `VN_CPI` và sức mua nội địa).

### 1.2. Bản Chất Nghiệp Vụ & Câu Hỏi Kể Chuyện (Data Storytelling)
Nghiên cứu cơ chế lan truyền đa chiều từ các cú sốc chính sách vĩ mô quốc tế qua kênh tỷ giá và vĩ mô nội địa vào thị trường tài chính Việt Nam:
1. **Kênh truyền dẫn và thời gian hấp thụ cú sốc:** Khi Fed thay đổi lãi suất điều hành (`FEDFUNDS`) hoặc giá dầu thế giới (`OIL_WTI`) biến động mạnh, cú sốc đó truyền dẫn qua kênh tỷ giá thực tế (`USDVND`), lãi suất điều hành nội địa (`VN_RATE`) và lạm phát Việt Nam (`VN_CPI`) vào chỉ số `VNINDEX` như thế nào, và mất bao lâu để thị trường hấp thụ xong cú sốc?
2. **Nguồn cơn gây rủi ro chính & Sự phân hóa sức mạnh 5 ngành trụ cột:** Biến số ngoại sinh hay nội địa nào đóng vai trò nguồn cơn phát tán rủi ro lớn nhất và giải thích tỷ lệ biến động cao nhất? Khi xảy ra cú sốc tỷ giá và lãi suất, nhóm ngành nào trên sàn HOSE (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`) chịu tổn thương nặng nhất hay kháng cự tốt nhất?
3. **Mô phỏng chính sách giả định (What-if Stress Testing):** Nếu xuất hiện các kịch bản sốc giả định trong tương lai (Fed/NHNN tăng lãi suất, cú sốc tỷ giá `USDVND`, khủng hoảng năng lượng), quỹ đạo dự báo mức điểm chỉ số và dải bất định sẽ dịch chuyển như thế nào trong thời gian thực (<35ms) để hỗ trợ ra quyết định phòng ngừa rủi ro?
4. **Cơ chế Giám sát Trôi dạt & Khép vòng Tái huấn luyện:** Khi thị trường thực tế năm 2025–2026 xuất hiện các cú sốc ngoại lai bất thường (như cổ phiếu `FPT` sụt giảm mạnh trong năm 2026 hay áp lực tỷ giá `USDVND` gia tăng), làm thế nào hệ thống phát hiện sớm độ lệch pha để đưa ngay vào mô phỏng chính sách và kích hoạt tái huấn luyện định kỳ mà không làm phá vỡ bộ cơ sở dữ liệu gốc của giai đoạn 2015–2024?

* **Phân định 3 Nhóm Người Dùng Mục Tiêu & Các Tab Sử Dụng Trên Dashboard:**
  * **1. Chuyên viên Phân tích Vĩ mô, Quản lý Quỹ & Quản trị Rủi ro (Macro/Fund Analysts & Risk Officers)** *(Chế độ Nghiệp vụ)*:
    * **Executive KPI Header:**
      * *Xem thông tin gì:* Trạng thái phiên giao dịch (`● LIVE` vs `Chốt kỳ 2024`), biến động 1-day VN-Index, tỷ giá USD/VND YTD, top cổ phiếu dẫn dắt, và huy hiệu cảnh báo đỏ/cam khi xuất hiện cổ phiếu bị sụt giảm mạnh (Drawdown Alert).
      * *Để giải quyết công việc thực tế nào:* Nhanh chóng nắm bắt "sức khỏe" tổng thể thị trường ngay đầu ngày để định hình tâm thế phòng thủ hay tấn công cho danh mục đầu tư.
    * **Tab 1 (Thị Trường & 5 Ngành):**
      * *Xem thông tin gì:* Biểu đồ nến OHLCV đa khung thời gian của chỉ số VN-INDEX và 5 cổ phiếu Bluechips; đồ thị so sánh sức mạnh tương đối Base-100; ma trận độ nhạy Market Beta và FX Beta của 5 ngành (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`); ma trận tương quan lăn (Rolling Correlation).
      * *Để giải quyết công việc thực tế nào:* 
        - Nhận định "sức khỏe" và xu hướng vận động chung của thị trường chứng khoán (hàn thử biểu phản ánh kỳ vọng kinh tế vĩ mô) thông qua biến động điểm số VN-Index, thanh khoản toàn sàn và dải biến động Bollinger Bands.
        - Phân loại ngành cổ phiếu đang dẫn dắt thị trường (leader) hoặc tụt hậu (laggard); đo lường ngành nào dễ tổn thương nhất trước áp lực tỷ giá (FX Beta cao) để kịp thời tái cơ cấu tỷ trọng danh mục (ví dụ: hạ tỷ trọng ngành nhạy cảm lãi suất/vay nợ ngoại tệ, tăng ngành xuất khẩu/hưởng lợi tỷ giá).
    * **Tab 3 (Mô Hình VAR & Fan Chart):**
      * *Xem thông tin gì:* Quỹ đạo dự báo mức điểm VN-Index tương lai kèm dải bất định Fan Chart (50%, 80%, 95%); bảng Phân rã Phương sai Sai số Dự báo (FEVD) theo tỷ lệ % đóng góp rủi ro của từng biến số.
      * *Để giải quyết công việc thực tế nào:* Xác định vùng điểm số kỳ vọng và khoảng rủi ro tối đa (Value at Risk) trong 6–12 tháng tới để lập kế hoạch phân bổ vốn và trích lập quỹ dự phòng rủi ro thị trường.
    * **Tab 4 (Giả Lập What-if & PyVis Network):**
      * *Xem thông tin gì:* Thanh trượt giả lập các cú sốc chính sách giả định (Fed tăng lãi suất, giá dầu vượt đỉnh, áp lực tỷ giá leo thang) phản hồi tức thì (<35ms); nút **"⚡ Nạp Cú Sốc Thực Tế"** lấy biên độ biến động 30 phiên gần nhất từ Speed Layer; đồ thị mạng lưới truyền dẫn PyVis và sơ đồ dòng chảy rủi ro Sankey.
      * *Để giải quyết công việc thực tế nào:* Kiểm tra sức chịu đựng (Stress Testing) của danh mục đầu tư trước các kịch bản sốc vĩ mô bất ngờ; truy vết nguồn cơn phát tán rủi ro lớn nhất trong hệ thống để chủ động xây dựng chiến lược phòng hộ (hedging).

  * **2. Nhà nghiên cứu Định lượng & Chuyên gia Kinh tế lượng (Quant Researchers & Econometricians)** *(Chế độ Nghiệp vụ & Kỹ thuật)*:
    * **Tab 6 (Chẩn Đoán Tính Dừng & Bartlett):**
      * *Xem thông tin gì:* Kết quả kiểm định đối ứng song song nghiệm đơn vị ADF ($p$-value, $t$-stat) vs KPSS; đồ thị tự tương quan ACF/PACF có dải tiệm cận chuẩn hóa Bartlett $\pm 1.96/\sqrt{T}$.
      * *Để giải quyết công việc thực tế nào:* Xác thực tính hợp lệ toán học của toàn bộ dữ liệu, bảo đảm chuỗi dừng vững chắc $I(0)$ nhằm triệt tiêu hoàn toàn hiện tượng hồi quy giả mạo (spurious regression) và xác định bậc trễ lý thuyết an toàn trước khi nạp vào mô hình.
    * **Tab 2 (Phân Rã STL & Cú Sốc Lịch Sử):**
      * *Xem thông tin gì:* 3 thành phần phân rã (Xu thế Trend, Chu kỳ mùa vụ Seasonality, Nhiễu ngẫu nhiên Residual) trên thang log; 33 kết quả kiểm định điểm gãy cấu trúc Chow test tại các sự kiện lịch sử (Covid-19, chu kỳ thắt chặt tiền tệ của Fed).
      * *Để giải quyết công việc thực tế nào:* Bóc tách bản chất chu kỳ thực sự khỏi nhiễu thị trường; phát hiện chính xác các mốc đứt gãy cấu trúc (regime shifts) để thiết lập biến giả (dummy variables) hoặc chia khung thời gian ước lượng (in-sample / out-of-sample) tối ưu.
    * **Tab 3 (Mô Hình VAR & Fan Chart):**
      * *Xem thông tin gì:* Ma trận nhân quả Granger Causality Heatmap; đường tròn đơn vị kiểm tra tính ổn định hệ thống; hàm phản ứng xung trực giao (OIRF).
      * *Để giải quyết công việc thực tế nào:* Kiểm chứng các giả thuyết kinh tế lượng về hướng truyền dẫn nhân quả giữa các biến vĩ mô và thị trường chứng khoán; đo lường độ trễ và thời gian hấp thụ cú sốc để hiệu chỉnh tham số mô hình VAR/VARX.

  * **3. Kỹ sư Dữ liệu & Quản trị viên Hồ Dữ liệu (Data Engineers & Stewards)** *(Chế độ Quản trị Kỹ thuật)*:
    * **Tab 5 (Quản Trị Hồ Dữ Liệu & Vòng Đời Lambda Architecture):**
      * *Xem thông tin gì:* Bảng kiểm soát 24+ quy tắc hợp đồng dữ liệu Pandera Contracts (`strict=True`); bản đồ khuyết thiếu Missing Data Heatmap; dải băng phát hiện ngoại lai Rolling Hampel Filter; Data Catalog & Data Lineage; **bảng điều khiển trạng thái Kiến trúc Lambda (High-Water Mark của Batch Layer vs Speed Layer, số phiên delta đang chờ, cảnh báo trôi dạt Drift > 2.5 sigma) và nút bấm "⚙️ Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)".**
      * *Để giải quyết công việc thực tế nào:* 
        - Đánh giá và cấp Chứng nhận sức khỏe dữ liệu (Data Health Certificate) trước khi cấp phép dữ liệu cho các phân hệ mô hình hóa sử dụng.
        - Giám sát độ lệch pha (Data Drift) giữa luồng dữ liệu thời gian thực và mô hình lịch sử.
        - Điều phối chu trình tái huấn luyện lô (Batch Retraining): kích hoạt tái khớp mô hình VAR Ngày trên CSDL Live Clone cô lập khi dữ liệu mới tích lũy đủ lớn mà tuyệt đối không gây ô nhiễm CSDL Gold gốc.
    * **Sidebar Điều Khiển Speed Layer (Bộ chuyển đổi Timeline Modes):**
      * *Xem thông tin gì:* Công tắc chuyển đổi tức thì giữa "📦 Batch Baseline (2015–2024)" và "⚡ Lambda Live (2025–2026)"; cụm nút nạp gia số (+5 phiên, +20 phiên, nạp hết); công tắc phát luồng tự động `@st.fragment (1.5s/phiên)`.
      * *Để giải quyết công việc thực tế nào:* Kiểm thử khả năng chịu tải và khả năng bù đắp vi sai của hệ thống khi có luồng dữ liệu mới tràn về; giả lập sự cố mất kết nối để kiểm tra tính toàn vẹn (idempotency) của kho đệm Replay Buffer.

---

## 2. Mối Quan Hệ Giữa 8 Mảng Chuyên Môn Của Nhóm

Dự án được chuẩn hóa thành **3 Trụ cột Chiến lược** gồm **8 phần chuyên môn độc lập** (Nhóm trưởng đảm nhiệm Phần 1 & Phần 6; 6 thành viên còn lại mỗi người phụ trách 1 phần). Hệ thống vận hành theo quy trình khép kín (**End-to-End**): kết quả đầu ra của phần đi trước là điều kiện tiên quyết cho các phần phía sau.

```
+-----------------------------------------------------------------------------------+
|               TRỤ CỘT I: HẠ TẦNG & QUẢN TRỊ DỮ LIỆU (DATA MANAGEMENT)             |
|                                                                                   |
|  [Phần 1: Nhóm trưởng - Lưu Phúc Bảo]                                             |
|  KIẾN TRÚC LAMBDA: Batch Layer (DuckDB Gold bất biến 2015-2024, 11 chỉ số + 5 BC) |
|  + Speed Layer (Streaming Replay Buffer 2025-2026, Watermarking, Live DuckDB)     |
|  + Serving Layer (Unified View <35ms, Drift Detection, ASOF JOIN, Idempotent Sync)|
|  + ĐIỀU PHỐI VÒNG ĐỜI LAMBDA: Thiết kế chu trình Batch Retraining & Giao thức db_path|
|           |                                                                       |
|           v (CSDL DuckDB Gold & Live: fact_timeseries, fact_vn_bluechips & Views) |
|  [Phần 2: TV Long]                                                                |
|  Data Governance, 24+ Pandera Contracts (strict=True, BluechipsSchema),           |
|  Kiểm chứng Flooring giá dầu âm 20/04/2020, Hampel Filter, Data Health Certificate|
+------------------------------------------+----------------------------------------+
                                           | (Validated Gold Dataset & Replay Buffer)
                                           v
+-----------------------------------------------------------------------------------+
|           TRỤ CỘT II: BIẾN ĐỔI DỮ LIỆU & DỊCH VỤ PHÂN TÍCH (ANALYTICS SERVICES)   |
|                                                                                   |
|  [Phần 3: TV Dương]                      [Phần 4: TV Tuấn]                        |
|  Biến đổi Log/Diff, Kiểm định ADF/KPSS,  Phân rã Robust STL thang log (p=12/252), |
|  Chẩn đoán Dừng với Dải Bartlett         Khử mùa vụ exp(log-S), Chow test (33 KQ) |
|           | (Chuỗi dừng I(0) sạch)               | (Chuỗi khử mùa vụ, Mốc gãy &   |
|           +-----------------------+              |  API trả về plotly.Figure)     |
|                                   v              v                                |
|                        [Phần 5: TV Đức] <--------+                                |
|                        Hệ VAR Ngày & VAR/VARX Tháng (Small Open Economy / BIC),   |
|                        Fan Chart quy đổi mức điểm (Omega_cum), FEVD & OIRF,       |
|                        Động cơ thực thi Batch Retraining: run_model(..., db_path) |
+------------------------------------------+----------------------------------------+
                                           | (4 Bảng Gold & SDK var_service.py)
                                           v
+-----------------------------------------------------------------------------------+
|        TRỤ CỘT III: TRỰC QUAN HÓA TƯƠNG TÁC & KỂ CHUYỆN (DATA VISUALIZATION)      |
|                                                                                   |
|  [Phần 6: Nhóm trưởng - Lưu Phúc Bảo]     [Phần 7: TV Huy]                        |
|  Giám sát Thị trường & 5 Ngành Bluechips: Động cơ Giả lập What-if (<35ms),        |
|  Nến OHLCV động (2015-2026), Base-100,    "Nạp Cú Sốc Thực Tế Speed Layer",       |
|  Rolling Corr, Violin, Linked Views       PyVis Network, Sankey Flow & Comparator |
|           | (Tab 1 Market Explorer)              | (Tab 4 Scenario Simulator)     |
|           +-----------------------+   +----------+                                |
|                                   v   v                                           |
|                        [Phần 8: TV Dũng]                                          |
|                        Web Dashboard Streamlit 6 Tabs: 2 Chế độ Khung nhìn        |
|                        (Dual-Mode UX) & Bộ chuyển đổi Timeline (Baseline vs Live),|
|                        Speed Layer Controls (@st.fragment 1.5s), Batch Retraining |
+-----------------------------------------------------------------------------------+
```

---

### 2.1. Chi Tiết Chuỗi Bàn Giao (Handoff) Giữa 8 Mảng Chuyên Môn

#### Trụ cột I: Quản trị & Hạ tầng Dữ liệu (Sprint 1)
* **Phần 1: Data Engineering & Kiến trúc Lambda (Lưu Phúc Bảo - Lead):**
  * **Ý nghĩa:** Là **"xương sống hạ tầng"** của toàn bộ hệ thống. Nhiệm vụ cốt tử là giải quyết mâu thuẫn giữa hai nhu cầu: Vừa phải lưu trữ 10 năm dữ liệu lịch sử bất biến (Single Source of Truth) để phục vụ các mô hình kinh tế lượng nặng nề, vừa phải có khả năng hấp thụ vi sai và giả lập luồng dữ liệu thời gian thực (Real-time Stream 2025–2026) với độ trễ thấp mà tuyệt đối không làm ô nhiễm dữ liệu gốc.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Thiết kế và triển khai chuẩn mực **Kiến trúc Lambda theo cơ chế hoạt động 3 tầng khép kín** ("Batch gánh việc nặng, Speed đón việc nhanh, Serving hòa làm một"):
      1. **Tầng Xử lý Lô (Batch Layer — Cơ chế "Đóng băng Chân lý & Đúc khuôn Mô hình Nặng"):** Đóng băng toàn bộ chuỗi dữ liệu 10 năm lịch sử (2015–2024) thành nguồn sự thật bất biến (`financial_macro.duckdb`). Thay vì bắt hệ thống giải phương trình kinh tế lượng mỗi khi người dùng truy vấn, tầng này thực thi định kỳ các tác vụ tính toán nặng (kiểm định ADF/KPSS, phân rã Robust STL, kiểm định điểm gãy Chow test và ước lượng hệ VAR 11 phương trình), tính toán sẵn và "đúc khuôn" các ma trận phản ứng xung nạp vào CSDL để sẵn sàng tái sử dụng ngay lập tức mà không phải ước lượng lại.
      2. **Tầng Tốc độ (Speed Layer — Cơ chế "Bù đắp Vi sai & Cảnh báo Sốc Thời gian thực"):** Lấp đầy khoảng trống dữ liệu từ năm 2025 đến hiện tại mà không làm gián đoạn hay ô nhiễm dữ liệu chuẩn của Batch Layer. Vận hành theo cơ chế "Thước đo nước" để chỉ kéo đúng phần ngày chênh lệch từ API hoặc kho đệm `stream_replay_buffer.parquet` nạp vào bản sao cô lập `financial_macro_live.duckdb`. Kết hợp công nghệ `@st.fragment (1.5s/phiên)` giả lập luồng nến nhảy thời gian thực và thuật toán giám sát độ trôi dạt (Drift Detection $>2.5\sigma$) để phát hiện tức thì các cú sốc bất thường (cổ phiếu FPT sụt giảm mạnh hoặc tỷ giá căng thẳng).
      3. **Tầng Phục vụ (Serving Layer — Cơ chế "Hợp nhất Khung nhìn & Suy luận Siêu tốc <35ms"):** Cung cấp công tắc chuyển đổi dòng thời gian cho phép người dùng tùy chọn đối chiếu giữa số liệu chuẩn học thuật và số liệu thị trường hôm nay. Khi có cú sốc mới từ Speed Layer, tầng Serving không fit lại mô hình VAR từ đầu mà lấy trực tiếp biên độ sốc nhân thẳng với ma trận IRF đã đúc khuôn sẵn từ Batch Layer trong RAM, trả về kết quả mô phỏng lan truyền rủi ro toàn thị trường chỉ trong vài chục mili-giây.
      4. **Điều phối Khép vòng Vòng đời Lambda & Tái huấn luyện Lô (Batch Retraining Lifecycle & Orchestration):** Đây là thẩm quyền kiến trúc hạ tầng then chốt của Lead/Data Engineer. Khi dữ liệu vi sai từ Speed Layer (2025–2026) tích lũy đủ lớn hoặc hệ thống phát hiện trôi dạt dữ liệu (Drift Detection $>2.5\sigma$), P01 chủ trì thiết kế cơ chế khép kín vòng đời dữ liệu (Closed-Loop Lifecycle): Khởi tạo CSDL Live Clone (`financial_macro_live.duckdb`) cách ly hoàn toàn nhằm ngăn ngừa ô nhiễm CSDL Gold gốc; thiết lập giao thức tham số hóa kết nối động `DataLoader(db_path=...)` đa môi trường; và định nghĩa luồng điều phối cho phép nút bấm tại Tab 5 kích hoạt pipeline tái khớp mô hình mà không làm gián đoạn hệ thống.
  * $\rightarrow$ *Bàn giao:* Cơ sở dữ liệu DuckDB Gold Baseline (`financial_macro.duckdb`), CSDL Live Clone (`financial_macro_live.duckdb`), kho đệm phát lại luồng `stream_replay_buffer.parquet`, SDK `DataLoader` đa kết nối Zero-copy (`get_stationary_series()`, `get_bluechips()`), giao thức điều phối Batch Retraining đa CSDL (`db_path`), API trích xuất cú sốc `get_recent_speed_shocks()`, cùng module điều khiển Speed Layer và giám sát Lambda cho **Phần 2, 5, 6, 7, 8**.
* **Phần 2: Data Governance & Quality (Nguyễn Thành Long - TV 2):**
  * **Ý nghĩa:** Là **"người gác cổng chất lượng dữ liệu"** theo khung quản trị quốc tế DAMA-DMBOK. Ý nghĩa then chốt là loại bỏ triệt để nguy cơ "Rác vào thì Rác ra" (Garbage In, Garbage Out) bằng cách tự động kiểm soát tính toàn vẹn, tính hợp lệ và độ tin cậy của dữ liệu trước khi cấp phép cho các mô hình kinh tế lượng và biểu đồ trực quan sử dụng.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Tiếp nhận dữ liệu từ Phần 1, thiết lập cổng kiểm soát chất lượng tự động theo khung DAMA-DMBOK với **24+ quy tắc `pandera` (`strict=True`)** bao phủ toàn diện các Schemas (`FactTimeseriesSchema`, `AlignedMarketDailySchema`, `MacroMonthlySchema`, `BluechipsSchema`, mở rộng cho `USDVND`, `VN_CPI`, `VN_RATE`). Phối hợp kiểm chứng chuỗi `OIL_WTI` ngày 20/04/2020 vượt qua kiểm định miền giá trị dương mà vẫn bảo toàn cờ ngoại lai (`outlier_flag`). Phát hiện bất thường bằng thuật toán Rolling Hampel Filter, quản lý dòng chảy dữ liệu (Data Lineage) và từ điển siêu dữ liệu (Data Catalog). Đồng thời phối hợp cùng P01 nghiệm thu tính toàn vẹn của tệp buffer phát lại luồng và CSDL Live.
  * $\rightarrow$ *Bàn giao:* Chứng nhận sức khỏe dữ liệu máy đọc (`data_health_report.json` — *Data Health Certificate*), bộ dữ liệu sạch nghiệm thu cho các nhánh phân tích (**Phần 3, 4, 5**) và trực quan (**Phần 6, 7, 8**), cùng component `visualize_data_health.py` nhúng vào **Tab 5 (Chế độ Kỹ thuật) của Phần 8**.

#### Trụ cột II: Biến đổi Dữ liệu & Dịch vụ Phân tích (Sprint 2 & 3)
* **Phần 3: Biến đổi & Chẩn đoán Dừng (Vũ Hoàng Dương - TV 3):**
  * **Ý nghĩa:** Là **"bước bắc cầu toán học bắt buộc"** trước khi bước vào phân tích chuỗi thời gian. Dữ liệu tài chính vĩ mô như giá cổ phiếu hay tỷ giá thường có xu hướng tăng giảm theo thời gian (chuỗi không dừng), nếu cố tình đưa vào mô hình sẽ dẫn đến hiện tượng "hồi quy giả mạo". Phần 3 đảm bảo 100% các chuỗi dữ liệu được biến đổi và kiểm định đạt trạng thái dừng $I(0)$ vững chắc.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành (Phòng khi Thầy hỏi sâu):**
    * Nhận dữ liệu sạch từ Phần 1 & 2 (tầng Batch Layer). Triển khai pipeline biến đổi tự động (Log-transformation, Sai phân bậc 1, Log-returns), tiếp nhận an toàn chuỗi `OIL_WTI` đã xử lý sàn dương mà không sinh `NaN`/`-inf`.
    * Thực hiện kiểm định nghiệm đơn vị đối ứng song song ADF ($H_0$: không dừng) vs KPSS ($H_0$: dừng) trên toàn bộ 11 chỉ số; tính toán dải ngưỡng tiệm cận Bartlett $\pm 1.96/\sqrt{T}$ làm vạch chẩn đoán trực quan trên biểu đồ tương quan ACF/PACF.
  * $\rightarrow$ *Bàn giao:* Các chuỗi dừng đạt chuẩn $I(0)$ nạp trực tiếp vào CSDL DuckDB cùng bảng chẩn đoán `p3_stationarity_diagnostics`, `p3_acf_pacf` — **điều kiện tiên quyết bắt buộc để Phần 5 chạy mô hình VAR/VARX** — và đóng gói component `stationarity_dashboard.py` tích hợp vào **Tab 6 (Chế độ Kỹ thuật) của Phần 8**.

* **Phần 4: Phân rã Dữ liệu & Mùa vụ (Nguyễn Minh Tuấn - TV 4):**
  * **Ý nghĩa:** Giúp **"bóc tách bản chất cấu trúc bên trong"** của 11 chỉ số kinh tế. Bằng thuật toán phân rã phi tham số, dữ liệu được chia tách rạch ròi thành Xu thế dài hạn (Trend), Tính chu kỳ mùa vụ lặp lại (Seasonality) và Biến động ngẫu nhiên (Noise); đồng thời kiểm chứng bằng toán học xem các cú sốc lịch sử có thực sự làm bẻ gãy cấu trúc thị trường hay không.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Nhận dữ liệu sạch từ Phần 1 & 2. Thực hiện kỹ nghệ đặc trưng phân rã dữ liệu thành 3 chiều độc lập (*Trend, Seasonality, Residual*) bằng thuật toán phi tham số Robust STL. Để xử lý các chuỗi giá tăng trưởng lũy thừa (`VNINDEX`, `SP500`), hệ thống phân rã trên không gian logarit ($\ln Y_t = T_t + S_t + I_t$) và tính chuỗi khử mùa vụ chuẩn xác theo công thức $\text{seasonally\_adjusted} = \exp(\text{log\_value} - \text{seasonal\_component})$; phân định rạch ròi chu kỳ `period=12` cho 5 chuỗi Tháng và `period=252` (hoặc `21`) cho 6 chuỗi Ngày.
    * Thực hiện kiểm định điểm gãy cấu trúc Chow test tại 3 biến cố lịch sử trên 11 chỉ số (33 kết quả kiểm định) và trực quan hóa mùa vụ bằng kỹ thuật Small Multiples.
  * $\rightarrow$ *Bàn giao:* Bảng phân rã `fact_decomposition`, chuỗi khử mùa vụ `seasonally_adjusted` và bảng sự kiện `fact_chow_test` cho **Phần 5** và **Phần 7**; đồng thời cung cấp module hàm Python trả về trực tiếp đối tượng `plotly.graph_objects.Figure` từ DuckDB (bên cạnh bộ 32+ tệp HTML minh chứng) để **Phần 8** render đồng bộ ở **Tab 2 (Chế độ Nghiệp vụ)**.

* **Phần 5: Mô hình VAR/VARX & Bất định (Đỗ Hồng Đức - TV 5):**
  * **Ý nghĩa thuyết trình:** Là **"trái tim kinh tế lượng và động cơ dự báo trung tâm"** của dự án. Ý nghĩa lớn nhất của mô hình VAR/VARX là nắm bắt mối quan hệ nhân quả và tương tác đa chiều giữa các biến số vĩ mô quốc tế (Fed, giá dầu) với thị trường chứng khoán trong nước; từ đó lượng hóa chính xác thời gian và mức độ lan truyền của từng cú sốc vĩ mô vào VN-Index.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Nhận chuỗi dừng $I(0)$ từ Phần 3 và chuỗi khử mùa vụ / biến giả điểm gãy cấu trúc (Regime Shift Dummies) từ Phần 4. Tuyệt đối không lấy sai phân bậc 2 ($\Delta^2$) cho lãi suất điều hành (`FEDFUNDS`, `VN_RATE`) để tránh *over-differencing* và lệch đơn vị với thanh trượt kịch bản. Triển khai 2 cấu hình mô hình chuẩn mực phân định qua khóa `model_frequency`:
      1. *Hệ VAR Ngày (`DAILY` - 6 biến tài sản & tỷ giá):* Lọc nghiêm ngặt theo ngày giao dịch thực tế của HOSE (`is_trading_day = True`) loại bỏ kỳ nghỉ Tết, xử lý lệch múi giờ giao dịch Mỹ – Việt Nam (tác động truyền dẫn từ Mỹ sang `VNINDEX` xuất hiện chuẩn xác ở bước $h=1$ trên OIRF Ngày).
      2. *Hệ VAR/VARX Tháng (`MONTHLY` - 11 biến vĩ mô & thị trường trên 120 quan sát):* Giải quyết triệt để bẫy thiếu bậc tự do (*Curse of Dimensionality*) bằng Phương án A (Mô hình **VARX Nền kinh tế Mở Nhỏ / Small Open Economy** với khối biến Mỹ `FEDFUNDS, CPI, INDPRO` làm biến ngoại sinh `exog`, khối nội địa & thị trường $K=7$ làm nội sinh) và Phương án B (Hệ VAR 11 biến khóa chặt bậc trễ tối ưu $p^*=1$ theo tiêu chuẩn phạt nặng BIC).
    * Thực hiện quy đổi ngược từ dự báo lợi suất dừng sang **Mức điểm chỉ số dự phóng** ($\widehat{\text{Level}}_{T+h}$) với dải tin cậy Fan Chart $50\%, 80\%, 95\%$ tính toán chuẩn xác từ ma trận phương sai sai số tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h) = \sum_{k=0}^{h-1} \boldsymbol{\Xi}_k \boldsymbol{\Sigma} \boldsymbol{\Xi}_k'$ (có tính hiệp phương sai chéo giữa các bước dự báo).
    * **Động cơ thực thi Tái huấn luyện Lô (Batch Retraining Execution Engine):** Tuân thủ giao thức điều phối của P01 bằng cách tích hợp tham số `db_path` vào hàm `run_model(model_key, ..., db_path)`, cho phép nạp động CSDL Live từ `DataLoader(db_path=...)` để tái ước lượng hệ phương trình VAR Ngày trên chuỗi dữ liệu mở rộng và tự động cập nhật mốc thời gian xuất phát (`origin_date`) trên CSDL Live khi có yêu cầu.
  * $\rightarrow$ *Bàn giao:* 4 bảng kết quả có khóa chính composite tường minh trong DuckDB Gold (`fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf`), đóng gói SDK dịch vụ `var_service.py` với hàm `simulate_shock()` chuẩn hóa đơn vị theo đường chéo Cholesky $\delta_j / P_{jj}$ — **điều kiện tiên quyết để Phần 7 chạy động cơ What-if** — và bàn giao biểu đồ Fan Chart (kèm nút gạt chuyển đổi Index Level vs Return %), FEVD, Granger Heatmap cho **Tab 3 (Chế độ Nghiệp vụ) của Phần 8**.

#### Trụ cột III: Trực quan hóa Tương tác, Mô phỏng & Kể chuyện Dữ liệu (Sprint 3 & 4)
* **Phần 6: Giám sát Thị trường Tương tác (Lưu Phúc Bảo - Lead):**
  * **Ý nghĩa:** Là **"trung tâm quan sát thị trường và cấu trúc ngành"** (Market Explorer). Phần này cung cấp góc nhìn trực quan sinh động về nến OHLCV, tương quan động, hành vi giá, sự phân hóa sức mạnh giữa 5 ngành kinh tế trụ cột (Ngân hàng, Thép, Bất động sản, Công nghệ, Bán lẻ) và đo lường độ nhạy rủi ro của từng ngành trước biến động tỷ giá và thị trường chung.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành (Phòng khi Thầy hỏi sâu):**
    * Nhận trực tiếp CSDL DuckDB và dữ liệu sạch từ Phần 1 & 2 (hoàn toàn độc lập với mô hình toán P3–P5); tương thích linh hoạt với cả 2 chế độ Timeline: Nến OHLCV đa khung thời gian (Daily/Weekly/Monthly) kết hợp Volume cho `VNINDEX` và 5 mã `VN_BLUECHIPS` (tự động mở rộng sang 2025–2026 khi bật chế độ Lambda Live).
    * Biểu đồ **So sánh Sức mạnh Tương đối (Chuẩn hóa Base-100 / Excess Return % với Direct Labeling) & Ma trận Độ nhạy Market Beta / FX Beta của 5 ngành trụ cột** (`VCB, FPT, HPG, VIC, MWG`).
    * Rolling Correlation Heatmap trượt động (30, 60, 90 ngày) tính trên ngày giao dịch thực tế của HOSE (`is_trading_day = True`); Violin/Ridge plots phân phối lợi suất đuôi dày theo chu kỳ kinh tế; và cơ chế Linked Views (Brush-and-Link) đánh dấu sự kiện vĩ mô.
  * $\rightarrow$ *Bàn giao:* Đóng gói component tương tác `market_explorer.py` làm **Tab 1 (Chế độ Nghiệp vụ: Thị trường, Tỷ giá & 5 Ngành)** cho **Phần 8**.

* **Phần 7: What-if Engine & Mạng lưới Rủi ro (Trần Quang Huy - TV 6):**
  * **Ý nghĩa thuyết trình:** Là **"công cụ thực chiến ra quyết định và mô phỏng tương lai"**. Cho phép người dùng trực tiếp thử nghiệm các giả định chính sách ("Nếu Fed tăng tiếp $0{,}5\%$ thì sao?", "Nếu giá dầu vượt $100\text{ USD}$ thì VN-Index về bao nhiêu?") với tốc độ phản hồi tức thì dưới $35\text{ms}$; đồng thời trực quan hóa mạng lưới rủi ro nhân quả phức tạp mà không bị rối mắt.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Tiếp nhận kết quả VAR/VARX, Granger, FEVD, IRF (`model_frequency='MONTHLY'`) cùng API `simulate_shock()` từ Phần 5 và 3 mốc sự kiện / 33 kết quả kiểm định Chow test từ Phần 4.
    * Xây dựng động cơ What-if tương tác cho phép người dùng kéo thanh trượt kịch bản cú sốc vĩ mô (Lãi suất `FEDFUNDS`/`VN_RATE`, Giá dầu `OIL_WTI`, Tỷ giá `USDVND` & `DXY`) đồng nhất đơn vị với Phần 5, chuẩn hóa $\Delta \boldsymbol{Y}_{t+h} = \boldsymbol{\Psi}_h \cdot \boldsymbol{e}_j (\delta_j / P_{jj})$ và quy đổi phi tuyến log-return $\ln(1+\delta_{\text{oil}})$ để tái tính toán tức thì quỹ đạo dự báo trong RAM ($<35$ms).
    * **Đặc biệt, tích hợp nút "⚡ Nạp Cú Sốc Thực Tế (Speed Layer)"** liên kết với hàm `get_recent_speed_shocks()` của P01 để lấy ngay biến động thị trường thực tế 30 phiên gần nhất đưa vào mô phỏng lan truyền rủi ro.
    * Thiết kế đồ thị mạng lưới tương tác **PyVis Force-directed Graph** (Fruchterman-Reingold) giải quyết triệt để hiện tượng "mớ bòng bong" (Hairball Problem) qua thanh trượt lọc ngưỡng $p$-value ($p < 0.05$, $p < 0.01$) và Ego Network Highlight; sinh chuỗi HTML trực tiếp trong RAM qua `net.generate_html()` nhận theme Dark/Light mode từ `st.session_state` mà không ghi file đĩa; trực quan hóa dòng lan truyền rủi ro bằng Sankey Diagram và khung đối chiếu 4 kịch bản (Scenario Comparator).
  * $\rightarrow$ *Bàn giao:* Đóng gói component tương tác `scenario_simulator.py` làm **Tab 4 (Chế độ Nghiệp vụ: Giả lập What-if & Mạng lưới Rủi ro PyVis)** cho **Phần 8**.

* **Phần 8: Central Dashboard & Storytelling (Nguyễn Hữu Dũng - TV 7):**
  * **Ý nghĩa:** Là **"tổng công trình sư tích hợp toàn bộ giải pháp"** thành sản phẩm Web Dashboard hoàn chỉnh 6 Tabs. Ý nghĩa lớn nhất là dung hòa được hai đối tượng sử dụng: Phục vụ nhà đầu tư/lãnh đạo bằng kịch bản Kể chuyện Dữ liệu (Data Storytelling 3 hồi) trực quan, mạch lạc; đồng thời cung cấp chế độ Quản trị Kỹ thuật chuyên sâu cho chuyên gia dữ liệu, vận hành mượt mà với Kiến trúc Lambda.
  * **⚙️ Chi tiết kỹ thuật & Cơ chế vận hành:**
    * Kết nối hạ tầng DuckDB (`read_only=True`) từ Phần 1, chứng nhận chất lượng từ Phần 2, biểu đồ chẩn đoán/phân rã từ Phần 3 & 4, kết quả dự báo/FEVD từ Phần 5, và 2 module tương tác nâng cao từ Phần 6 & 7 vào ứng dụng **Web Dashboard Streamlit tập trung 6 Tabs**. Thiết kế kiến trúc **2 Chế độ Khung nhìn (Dual-Mode UX)** kết hợp **Bộ chuyển đổi Trục thời gian (Timeline Modes)**:
      * *Bộ chuyển đổi Timeline Modes trên Sidebar:* Cho phép người dùng chuyển đổi tức thì giữa **"📦 Batch Baseline (Chốt kỳ 2015–2024)"** và **"⚡ Lambda Live (Real-time Stream 2025–2026)"**. Khi ở chế độ Live, sidebar xuất hiện bộ điều khiển Speed Layer (`live_stream_engine.py`) với các nút nạp nhanh (+5 phiên, +20 phiên, nạp hết 2026, reset về 2024) và công tắc tự động phát luồng thời gian thực qua `@st.fragment(run_every="1.5s")`.
      * *Header KPI Stephen Few thông minh:* Tự động hiển thị huy hiệu `● LIVE [YYYY-MM-DD]` hoặc `Chốt kỳ 2024-12-31`, cùng thẻ cảnh báo đỏ/cam khi phát hiện cổ phiếu rơi vào trạng thái sụt giảm nghiêm trọng (Drawdown Alert từ P01).
      * *Chế độ 1 – Phân tích Nghiệp vụ & Kể chuyện Kinh tế (4 Tabs theo kịch bản 3 hồi của Cole Knaflic):* **Tab 1** (Bối cảnh Thị trường, Tỷ giá `USDVND` & Phân hóa 5 Ngành Bluechips — Hồi 1), **Tab 2** (Phân rã Robust STL & Điểm gãy Lịch sử Chow Test — Hồi 2), **Tab 3** (Mô hình VAR/VARX, Dự báo Fan Chart & Phân rã FEVD — Hồi 3A), **Tab 4** (Giả lập Kịch bản Chính sách What-if & Mạng lưới Rủi ro PyVis — Hồi 3B).
      * *Chế độ 2 – Quản trị Kỹ thuật & Kiểm định Thống kê (2 Tabs dành cho Data Engineers & Quant Researchers):* **Tab 5** (Quản trị Hồ Dữ liệu, Pandera Contracts, Sức khỏe Lakehouse & **Bảng điều khiển Giám sát Vòng đời Kiến trúc Lambda kèm nút Tái huấn luyện VAR định kỳ**), **Tab 6** (Chẩn đoán Tính dừng ADF/KPSS & Tự tương quan Bartlett).
    * Tối ưu hóa hiệu năng toàn diện bằng Caching đa tầng (`@st.cache_resource`, `@st.cache_data`), DuckDB SQL Pushdown Computation, Lazy Loading ($<0.5$s chuyển tab) và nhúng HTML in-memory; thiết kế bộ Master Slide 16:9 và điều phối kịch bản bảo vệ cho toàn nhóm.
  * $\rightarrow$ *Bàn giao:* Sản phẩm Dashboard trung tâm hợp nhất hoàn chỉnh cho toàn nhóm và Hội đồng đánh giá.

---

### 2.2. Bảng Ma Trận Quan Hệ Phụ Thuộc & Điều Kiện Tiên Quyết

| Phân hệ chuyên môn | Thành viên phụ trách | Điều kiện tiên quyết bắt buộc (Prerequisites) | Sản phẩm đầu ra bàn giao (Outputs / Handoff) | Thành viên tiếp nhận trực tiếp |
| :--- | :--- | :--- | :--- | :--- |
| **Phần 1: Data Engineering & Kiến trúc Lambda** | **Lưu Phúc Bảo** *(202416131 - Lead)* | Không phụ thuộc nội bộ (Thu thập tự động từ `vnstock`, `yfinance`, `FRED/IMF/SBV`) | **Kiến trúc Lambda hoàn chỉnh:** CSDL DuckDB Gold Star Schema (`financial_macro.duckdb` bất biến 2015–2024 gồm 11 chỉ số + bảng `fact_vn_bluechips`), kho Parquet Silver (Hợp nhất + Hive), Flooring giá dầu âm, lọc ngày nghỉ Tết, `ASOF JOIN` bù độ trễ công bố, kho đệm phát lại luồng `stream_replay_buffer.parquet` (5.302 bản ghi 2025–2026), CSDL Live Clone (`financial_macro_live.duckdb`), Watermarking Idempotent, bộ phát hiện Drift, SDK `DataLoader` đa kết nối, kiến trúc điều phối Batch Retraining khép vòng & giao thức `db_path` đa CSDL, hàm `get_recent_speed_shocks()` | P2, P3, P4, P5, P6, P7, P8 |
| **Phần 2: Data Governance & Quality** | **Nguyễn Thành Long** *(20235142 - TV 2)* | **Phần 1** (Dữ liệu nguồn trích xuất vào Lakehouse Bronze/Silver/Gold & kho Replay Buffer) | Bộ 24+ quy tắc Pandera Contracts (`strict=True`, mở rộng cho `USDVND`, `VN_CPI`, `VN_RATE`, `BluechipsSchema`), chứng chỉ `data_health_report.json`, Hampel Filter, Data Catalog & Lineage, component `visualize_data_health.py` | P3, P4, P5, P6, P7, **P8** *(Tab 5)* |
| **Phần 3: Biến đổi & Chẩn đoán Dừng** | **Vũ Hoàng Dương** *(202416175 - TV 3)* | **Phần 1, 2** (Bộ dữ liệu Gold sạch đã kiểm định của Batch Layer, `OIL_WTI` đã xử lý sàn dương) | Pipeline biến đổi Log/Diff, kiểm định đối ứng song song ADF vs KPSS nạp chuỗi dừng $I(0)$ vào CSDL, dải tiệm cận Bartlett $\pm 1.96/\sqrt{T}$, bảng `p3_stationarity_diagnostics` & component `stationarity_dashboard.py` | **Phần 5** *(tiên quyết cho VAR)*, **Phần 8** *(Tab 6)* |
| **Phần 4: Phân rã Dữ liệu & Mùa vụ** | **Nguyễn Minh Tuấn** *(20232356 - TV 4)* | **Phần 1, 2** (Dữ liệu chuỗi sạch 11 chỉ số từ DuckDB Batch Layer) | Phân rã Robust STL trên thang log (`period=12` / `252`), 3 thành phần (Trend, Season, Resid) & chuỗi khử mùa vụ $\exp(\text{log} - S_t)$ trong `fact_decomposition`, 33 kết quả kiểm định `fact_chow_test`, API trả về `plotly.Figure` trực tiếp + 32+ HTMLs | **Phần 5, Phần 7**, **Phần 8** *(Tab 2)* |
| **Phần 5: Mô hình VAR/VARX & Bất định** | **Đỗ Hồng Đức** *(20235040 - TV 5)* | **Phần 3** *(bắt buộc nhận chuỗi dừng $I(0)$)*; chuỗi khử mùa vụ & biến giả điểm gãy từ **P4**; **P1** *(giao thức điều phối Batch Retraining & CSDL Live)* | Hệ VAR Ngày (6 biến, lọc HOSE `is_trading_day`, trễ $h=1$) & Hệ VAR/VARX Tháng (11 biến, Small Open Economy / khóa BIC $p^*=1$), 4 bảng kết quả có cột `model_frequency` trong DuckDB Gold, Fan Chart quy đổi mức điểm ($\boldsymbol{\Omega}_{\text{cum}}(h)$), SDK `var_service.py` (`simulate_shock` chuẩn hóa $\delta_j / P_{jj}$), **động cơ thực thi tái huấn luyện `run_model(..., db_path)` theo giao thức P01** | **Phần 7** *(tiên quyết cho What-if)*, **Phần 8** *(Tab 3, Tab 5)* |
| **Phần 6: Giám sát Thị trường Tương tác** | **Lưu Phúc Bảo** *(202416131 - Lead)* | **Phần 1, 2** (CSDL DuckDB Baseline & Live, dữ liệu 11 chỉ số + 5 mã `VN_BLUECHIPS` đã làm sạch) | Module Giám sát Thị trường `market_explorer.py`: Nến OHLCV đa khung thời gian động (hỗ trợ cả mốc 2024 và 2026), So sánh sức mạnh tương đối Base-100 & Độ nhạy Market/FX Beta 5 ngành Bluechips (`VCB, FPT, HPG, VIC, MWG`), Rolling Correlation Heatmap, Violin chu kỳ, Linked Views | **Phần 8** *(Tab 1 Market Explorer)* |
| **Phần 7: What-if Engine & Mạng lưới Rủi ro** | **Trần Quang Huy** *(20235112 - TV 6)* | **Phần 5** *(kết quả VAR/VARX Monthly, SDK `var_service.py`)*, **Phần 4** *(`dim_events`, 33 kết quả `fact_chow_test`)* & **Phần 1** *(API `get_recent_speed_shocks`)* | Module Giả lập kịch bản What-if `scenario_simulator.py` (Sliders động Lãi suất, Dầu, Tỷ giá phản hồi $<35$ms), **Nút "⚡ Nạp Cú Sốc Thực Tế (Speed Layer)"**, Dynamic Fan Chart, Đồ thị Mạng lưới tương tác PyVis (lọc $p$-value chống Hairball, sinh HTML in-memory), Sankey Diagram & Scenario Comparator | **Phần 8** *(Tab 4 Simulator)* |
| **Phần 8: Central Dashboard & Storytelling** | **Nguyễn Hữu Dũng** *(20235052 - TV 7)* | **P1, P2** (Hạ tầng, Quality & Speed Layer), **P3–P5** (Chẩn đoán & Mô hình), **P6, P7** (UI Components) | Web Dashboard Streamlit 6 Tabs phân tách **2 Chế độ Khung nhìn (Dual-Mode UX)** & **Bộ chuyển đổi Timeline Modes (Batch Baseline vs Lambda Live)**, thanh điều khiển Speed Layer (`live_stream_engine.py` với `@st.fragment 1.5s`), giám sát vòng đời Lambda & kích hoạt Batch Retrain ở Tab 5, Caching đa tầng, Pushdown SQL, Master Slide 16:9 đồng bộ, Kịch bản Data Storytelling 3 hồi | Toàn nhóm & Giảng viên chấm thi |

---
