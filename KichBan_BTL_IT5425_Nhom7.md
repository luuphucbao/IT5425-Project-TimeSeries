# KỊCH BẢN TỔNG QUAN: BÀI TOÁN & MỐI QUAN HỆ 8 MẢNG CHUYÊN MÔN
**Học phần:** Quản trị Dữ liệu và Trực quan hóa (IT5425) — Kỳ 2026.1  
**Đơn vị:** Trường Công nghệ Thông tin và Truyền thông (SOICT) — Đại học Bách Khoa Hà Nội  
**Tài liệu tham chiếu:** [KeHoach_BTL_IT5425_Nhom7.tex](file:///D:/Hust/Junior_year/First_semester/IT5425/KeHoach_BTL_IT5425_Nhom7.tex)

---

## 1. Bài Toán Nhóm Đang Cố Gắng Giải Quyết Là Gì?

### 1.1. Tên Đề Tài & Phạm Vi Nghiên Cứu
* **Tên chính thức:** *Hệ Thống Quản Trị Hồ Dữ Liệu Đa Tầng (Medallion Lakehouse) & Trực Quan Hóa Chuỗi Thời Gian: Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính (2015 – 2024)*.
* **Bộ dữ liệu chuẩn mực mở rộng (10 năm: 01/01/2015 – 31/12/2024):** Tích hợp đa tần suất gồm **11 chuỗi chỉ số vĩ mô – tài chính liên tục** kết hợp với **5 chuỗi cổ phiếu trụ cột đại diện 5 ngành kinh tế trên sàn HOSE (`VN_BLUECHIPS`)**, khép kín kênh truyền dẫn từ Vĩ mô Quốc tế $\to$ Vĩ mô Nội địa & Tỷ giá $\to$ Thị trường & Ngành Cổ phiếu Việt Nam:
  * *Nhóm 6 chuỗi Thị trường Tài chính & Tỷ giá tần suất Ngày (`Daily`):* `VNINDEX` (Chứng khoán Việt Nam — biến mục tiêu trọng tâm, nguồn `vnstock`), `SP500` (Chứng khoán Mỹ / Khẩu vị rủi ro toàn cầu), `OIL_WTI` (Giá dầu thô WTI / Chi phí năng lượng đầu vào, có xử lý cắt ngưỡng sàn dương kỹ thuật $+0.01\text{ USD}$ cho điểm dị biệt giá dầu âm ngày 20/04/2020), `US10Y` (Lợi suất Trái phiếu Chính phủ Mỹ 10 năm), `DXY` (Chỉ số sức mạnh đồng USD), và **`USDVND`** (Tỷ giá giao ngay USD/VND — kênh truyền dẫn áp lực tỷ giá trực tiếp vào dòng vốn ngoại và chính sách tiền tệ Việt Nam).
  * *Nhóm 5 chuỗi Kinh tế Vĩ mô Quốc tế & Nội địa Việt Nam tần suất Tháng (`Monthly`):* `CPI` (Chỉ số giá tiêu dùng Mỹ), `FEDFUNDS` (Lãi suất điều hành Cục Dự trữ Liên bang Mỹ), `INDPRO` (Chỉ số sản xuất công nghiệp Mỹ), **`VN_CPI`** (Chỉ số giá tiêu dùng / Lạm phát nội địa Việt Nam chuẩn tần suất tháng từ IMF IFS `VNDCPIALLMINMEI`, không dùng dữ liệu năm của World Bank để tránh tạo mùa vụ giả khi phân rã STL), và **`VN_RATE`** (Lãi suất điều hành / Chiết khấu của Ngân hàng Nhà nước Việt Nam đồng bộ từ IMF IFS `INTDSRVNM193N` và biểu lãi suất chính thức SBV đủ 120 tháng).
  * *Nhóm 5 chuỗi Cổ phiếu Trụ cột Phân hóa Ngành tại Việt Nam (`VN_BLUECHIPS` - `Daily`):* **`VCB`** (Ngân hàng — nhạy cảm lãi suất/tỷ giá), **`FPT`** (Công nghệ & Xuất khẩu phần mềm — hưởng lợi USD tăng), **`HPG`** (Thép & Vật liệu — nhạy cảm chu kỳ sản xuất và giá nguyên liệu), **`VIC`** (Bất động sản — nhạy cảm chi phí vốn và trái phiếu), và **`MWG`** (Bán lẻ tiêu dùng — nhạy cảm lạm phát `VN_CPI` và sức mua nội địa).

### 1.2. Bản Chất Nghiệp Vụ & Câu Hỏi Kể Chuyện (Data Storytelling)
Nghiên cứu cơ chế lan truyền đa chiều từ các cú sốc chính sách vĩ mô quốc tế qua kênh tỷ giá và vĩ mô nội địa vào thị trường tài chính Việt Nam:
1. **Kênh truyền dẫn và thời gian hấp thụ cú sốc:** Khi Fed thay đổi lãi suất điều hành (`FEDFUNDS`) hoặc giá dầu thế giới (`OIL_WTI`) biến động mạnh, cú sốc đó truyền dẫn qua kênh tỷ giá thực tế (`USDVND`), lãi suất điều hành nội địa (`VN_RATE`) và lạm phát Việt Nam (`VN_CPI`) vào chỉ số `VNINDEX` như thế nào, và mất bao lâu để thị trường hấp thụ xong cú sốc (*qua Hàm phản ứng xung lực trực giao OIRF*)?
2. **Nguồn cơn gây rủi ro chính & Sự phân hóa sức mạnh 5 ngành trụ cột:** Biến số ngoại sinh hay nội địa nào đóng vai trò nguồn cơn phát tán rủi ro lớn nhất và giải thích tỷ lệ biến động cao nhất (*qua Phân rã phương sai sai số dự báo FEVD*)? Khi xảy ra cú sốc tỷ giá và lãi suất, nhóm ngành nào trên sàn HOSE (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`) chịu tổn thương nặng nhất hay kháng cự tốt nhất?
3. **Mô phỏng chính sách giả định (What-if Stress Testing):** Nếu xuất hiện các kịch bản sốc giả định trong tương lai (Fed/NHNN tăng lãi suất, cú sốc tỷ giá `USDVND`, khủng hoảng năng lượng), quỹ đạo dự báo mức điểm chỉ số và dải bất định sẽ dịch chuyển như thế nào trong thời gian thực ($<100$ms) để hỗ trợ ra quyết định phòng ngừa rủi ro (Prescriptive Analytics)?

* **Phân định 3 Nhóm Người Dùng Mục Tiêu & Các Tab Sử Dụng Trên Dashboard:**
  * **1. Chuyên viên Phân tích Vĩ mô, Quản lý Quỹ & Quản trị Rủi ro** *(Chế độ Nghiệp vụ / Storytelling Mode)*:
    * **Tab 1 (Thị Trường & 5 Ngành):** Giám sát nến OHLCV, thanh khoản volume, phân hóa sức mạnh Base-100 & ma trận Beta 5 ngành Bluechips (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`), ma trận tương quan lăn để tái cơ cấu danh mục.
    * **Tab 3 (Mô Hình VAR & Fan Chart):** Xem dự báo mức điểm VN-Index (Index Level) với dải tin cậy Fan Chart (50%, 80%, 95%) và tỷ lệ phân rã rủi ro FEVD.
    * **Tab 4 (Giả Lập What-if & PyVis Network):** Kéo thanh trượt cú sốc (Lãi suất, Giá dầu, Tỷ giá `USDVND`) để kiểm tra sức chịu đựng (*Stress-testing*) với phản hồi tức thì ($<100$ms), xem dòng lan truyền rủi ro Sankey.
  * **2. Nhà nghiên cứu Định lượng & Chuyên gia Kinh tế lượng (Quant Researchers)** *(Chế độ Nghiệp vụ & Kỹ thuật)*:
    * **Tab 2 (Phân Rã STL & Cú Sốc Lịch Sử):** Đánh giá 3 thành phần Trend/Season/Resid qua Robust STL thang log, xem chu kỳ từng tháng qua Seasonal Subseries Plot và 33 kết quả kiểm định điểm gãy cấu trúc Chow test.
    * **Tab 3 (Mô Hình VAR & Fan Chart):** Thẩm định ma trận quan hệ nhân quả hai chiều Granger Causality ($p < 0.05, p < 0.01$) và hàm phản ứng xung lực trực giao OIRF Cholesky với dải sai số chuẩn $\pm 2\text{SE}$.
    * **Tab 6 (Chẩn Đoán Tính Dừng & Bartlett):** Thẩm định bảng đối ứng song song ADF vs KPSS để xác nhận chuỗi đạt chuẩn dừng $I(0)$, đối chiếu tương quan ACF/PACF với dải ngưỡng tiệm cận Bartlett $\pm 1.96/\sqrt{T}$.
  * **3. Kỹ sư Dữ liệu & Quản trị viên Hồ Dữ liệu (Data Engineers & Stewards)** *(Chế độ Quản trị Kỹ thuật / Engineering Mode)*:
    * **Tab 5 (Quản Trị Hồ Dữ Liệu & Sức Khỏe Lakehouse):** Giám sát 24+ quy tắc Pandera Contracts (`strict=True`), ma trận khuyết thiếu Missing Data Heatmap, dải băng trượt Rolling Hampel Filter phát hiện ngoại lai (bảo toàn điểm cắt sàn $+0.01\text{ USD}$ giá dầu âm 20/04/2020), và tra cứu Data Catalog & Data Lineage (Bronze $\to$ Silver $\to$ Gold).
    * **Executive KPI Card 4 (Góc trên cùng):** Theo dõi tỷ lệ tuân thủ dữ liệu đạt chuẩn (`100% Pandera Passed`).

---

## 2. Mối Quan Hệ Giữa 8 Mảng Chuyên Môn Của Nhóm

Dự án được chuẩn hóa thành **3 Trụ cột Chiến lược** gồm **8 phần chuyên môn độc lập** (Nhóm trưởng đảm nhiệm Phần 1 & Phần 6; 6 thành viên còn lại mỗi người phụ trách 1 phần). Hệ thống vận hành theo quy trình khép kín (**End-to-End**): kết quả đầu ra của phần đi trước là điều kiện tiên quyết cho các phần phía sau.

```
+-----------------------------------------------------------------------------------+
|               TRỤ CỘT I: HẠ TẦNG & QUẢN TRỊ DỮ LIỆU (DATA MANAGEMENT)             |
|                                                                                   |
|  [Phần 1: Nhóm trưởng - Lưu Phúc Bảo]                                             |
|  DuckDB Lakehouse (11 chỉ số + 5 Bluechips), Parquet Silver (Hợp nhất + Hive),    |
|  Incremental Ingestion (Watermark), ASOF JOIN bù độ trễ công bố (release_lag_days)|
|           |                                                                       |
|           v (CSDL DuckDB Gold: fact_timeseries, fact_vn_bluechips & Views OLAP)   |
|  [Phần 2: TV Long]                                                                |
|  Data Governance, 24+ Pandera Contracts (strict=True, BluechipsSchema),           |
|  Kiểm chứng Flooring giá dầu âm 20/04/2020, Hampel Filter, Data Health Certificate|
+------------------------------------------+----------------------------------------+
                                           | (Validated Gold Dataset)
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
|                        Hệ VAR Ngày (6 biến, lọc ngày giao dịch HOSE, trễ h=1) &   |
|                        Hệ VAR/VARX Tháng (11 biến, Small Open Economy / BIC p*=1),|
|                        Fan Chart quy đổi mức điểm (Omega_cum), FEVD & OIRF        |
+------------------------------------------+----------------------------------------+
                                           | (4 Bảng Gold & SDK var_service.py)
                                           v
+-----------------------------------------------------------------------------------+
|        TRỤ CỘT III: TRỰC QUAN HÓA TƯƠNG TÁC & KỂ CHUYỆN (DATA VISUALIZATION)      |
|                                                                                   |
|  [Phần 6: Nhóm trưởng - Lưu Phúc Bảo]     [Phần 7: TV Huy]                        |
|  Giám sát Thị trường & 5 Ngành Bluechips: Động cơ Giả lập What-if chuẩn hóa       |
|  Nến OHLCV, Sức mạnh Base-100 & Beta FX,  cú sốc (delta_j / P_jj <100ms),         |
|  Rolling Corr (is_trading_day), Violin,   PyVis Risk Network (in-memory HTML),    |
|  Linked Views lọc sự kiện vĩ mô           Sankey Flow & Scenario Comparator       |
|           | (Tab 1 Market Explorer)              | (Tab 4 Scenario Simulator)     |
|           +-----------------------+   +----------+                                |
|                                   v   v                                           |
|                        [Phần 8: TV Dũng]                                          |
|                        Web Dashboard Streamlit 6 Tabs theo 2 Chế độ Khung nhìn    |
|                        (Dual-Mode UX: 4 Tabs Nghiệp vụ + 2 Tabs Kỹ thuật),        |
|                        Caching đa tầng, Pushdown SQL, Master Slide & Storytelling |
+-----------------------------------------------------------------------------------+
```

---

### 2.1. Chi Tiết Chuỗi Bàn Giao (Handoff) Giữa 8 Mảng Chuyên Môn

#### Trụ cột I: Quản trị & Hạ tầng Dữ liệu (Sprint 1)
* **Phần 1 (Lưu Phúc Bảo - Lead):** Xây dựng hạ tầng dữ liệu khởi đầu cho toàn nhóm. Thu thập tự động 100% bằng Python cho 11 chỉ số vĩ mô – tài chính và 5 mã cổ phiếu trụ cột `VN_BLUECHIPS` từ 3 nguồn mở (`vnstock`, `yfinance`, `FRED/IMF/SBV`). Thiết kế kiến trúc Medallion Lakehouse 3 tầng (Bronze CSV bất biến $\to$ Silver Parquet $\to$ Gold Star Schema trên DuckDB OLAP). Duy trì song song **2 chiến lược lưu trữ ở tầng Silver**: tệp Parquet hợp nhất (`market_daily.parquet`, `macro_monthly.parquet`) chống hiện tượng *Small File Problem* và kho phân vùng Hive-style (`indicator=.../year=.../`) phục vụ kiểm chứng *Partition Pruning*. Xử lý điểm dị biệt kỹ thuật giá dầu âm ngày 20/04/2020 bằng cắt ngưỡng sàn dương (`+0.01 USD`) trước khi lấy logarit; gắn cờ `is_trading_day` chuẩn xác để loại bỏ chuỗi lợi suất $0.0$ giả tạo trong kỳ nghỉ Tết Nguyên Đán. Giải quyết bài toán lệch tần suất bằng toán tử `ASOF JOIN` có cộng bù độ trễ công bố thực tế (`effective_release_date = period_date + release_lag_days`) chống tuyệt đối *Look-ahead bias*, kết hợp nạp tăng dần Incremental Ingestion (Watermarking).
  * $\rightarrow$ *Bàn giao:* Cơ sở dữ liệu DuckDB Gold (`financial_macro.duckdb` gồm `dim_date`, `dim_indicator`, `dim_events`, `fact_timeseries`, `fact_vn_bluechips` và các Views OLAP), kho Parquet Silver và SDK `DataLoader` Zero-copy (`get_stationary_series()`, `get_bluechips()`) cho **Phần 2, 3, 4, 5, 6, 8**.
* **Phần 2 (Nguyễn Thành Long - TV 2):** Tiếp nhận dữ liệu từ Phần 1, thiết lập cổng kiểm soát chất lượng tự động theo khung DAMA-DMBOK với **24+ quy tắc `pandera` (`strict=True`)** bao phủ toàn diện các Schemas (`FactTimeseriesSchema`, `AlignedMarketDailySchema`, `MacroMonthlySchema`, `BluechipsSchema`, mở rộng cho `USDVND`, `VN_CPI`, `VN_RATE`). Phối hợp kiểm chứng chuỗi `OIL_WTI` ngày 20/04/2020 vượt qua kiểm định miền giá trị dương mà vẫn bảo toàn cờ ngoại lai (`outlier_flag`). Phát hiện bất thường bằng thuật toán Rolling Hampel Filter, quản lý dòng chảy dữ liệu (Data Lineage) và từ điển siêu dữ liệu (Data Catalog).
  * $\rightarrow$ *Bàn giao:* Chứng nhận sức khỏe dữ liệu máy đọc (`data_health_report.json` — *Data Health Certificate*), bộ dữ liệu sạch nghiệm thu cho các nhánh phân tích (**Phần 3, 4, 5**) và trực quan (**Phần 6, 7, 8**), cùng component `visualize_data_health.py` nhúng vào **Tab 5 (Chế độ Kỹ thuật) của Phần 8**.

#### Trụ cột II: Biến đổi Dữ liệu & Dịch vụ Phân tích (Sprint 2 & 3)
* **Phần 3 (Vũ Hoàng Dương - TV 3):** Nhận dữ liệu sạch từ Phần 1 & 2. Triển khai pipeline biến đổi tự động (Log-transformation, Sai phân bậc 1, Log-returns), tiếp nhận an toàn chuỗi `OIL_WTI` đã xử lý sàn dương mà không sinh `NaN`/`-inf`. Thực hiện kiểm định nghiệm đơn vị đối ứng song song ADF ($H_0$: không dừng) vs KPSS ($H_0$: dừng) trên toàn bộ 11 chỉ số; tính toán dải ngưỡng tiệm cận Bartlett $\pm 1.96/\sqrt{T}$ làm vạch chẩn đoán trực quan trên biểu đồ tương quan ACF/PACF.
  * $\rightarrow$ *Bàn giao:* Các chuỗi dừng đạt chuẩn $I(0)$ nạp trực tiếp vào CSDL DuckDB cùng bảng chẩn đoán `p3_stationarity_diagnostics`, `p3_acf_pacf` — **điều kiện tiên quyết bắt buộc để Phần 5 chạy mô hình VAR/VARX** — và đóng gói component `stationarity_dashboard.py` tích hợp vào **Tab 6 (Chế độ Kỹ thuật) của Phần 8**.
* **Phần 4 (Nguyễn Minh Tuấn - TV 4):** Nhận dữ liệu sạch từ Phần 1 & 2. Thực hiện kỹ nghệ đặc trưng phân rã dữ liệu thành 3 chiều độc lập (*Trend, Seasonality, Residual*) bằng thuật toán phi tham số Robust STL. Để xử lý các chuỗi giá tăng trưởng lũy thừa (`VNINDEX`, `SP500`), hệ thống phân rã trên không gian logarit ($\ln Y_t = T_t + S_t + I_t$) và tính chuỗi khử mùa vụ chuẩn xác theo công thức $\text{seasonally\_adjusted} = \exp(\text{log\_value} - \text{seasonal\_component})$; phân định rạch ròi chu kỳ `period=12` cho 5 chuỗi Tháng và `period=252` (hoặc `21`) cho 6 chuỗi Ngày. Thực hiện kiểm định điểm gãy cấu trúc Chow test tại 3 biến cố lịch sử trên 11 chỉ số (33 kết quả kiểm định) và trực quan hóa mùa vụ bằng kỹ thuật Small Multiples.
  * $\rightarrow$ *Bàn giao:* Bảng phân rã `fact_decomposition`, chuỗi khử mùa vụ `seasonally_adjusted` và bảng sự kiện `fact_chow_test` cho **Phần 5** và **Phần 7**; đồng thời cung cấp module hàm Python trả về trực tiếp đối tượng `plotly.graph_objects.Figure` từ DuckDB (bên cạnh bộ 32+ tệp HTML minh chứng) để **Phần 8** render đồng bộ ở **Tab 2 (Chế độ Nghiệp vụ)**.
* **Phần 5 (Đỗ Hồng Đức - TV 5):** Đóng vai trò là Analytics Service trung tâm. Nhận chuỗi dừng $I(0)$ từ Phần 3 và chuỗi khử mùa vụ / biến giả điểm gãy cấu trúc (Regime Shift Dummies) từ Phần 4. Tuyệt đối không lấy sai phân bậc 2 ($\Delta^2$) cho lãi suất điều hành (`FEDFUNDS`, `VN_RATE`) để tránh *over-differencing* và lệch đơn vị với thanh trượt kịch bản. Triển khai 2 cấu hình mô hình chuẩn mực phân định qua khóa `model_frequency`:
  1. *Hệ VAR Ngày (`DAILY` - 6 biến tài sản & tỷ giá):* Lọc nghiêm ngặt theo ngày giao dịch thực tế của HOSE (`is_trading_day = True`) loại bỏ kỳ nghỉ Tết, xử lý lệch múi giờ giao dịch Mỹ – Việt Nam (tác động truyền dẫn từ Mỹ sang `VNINDEX` xuất hiện chuẩn xác ở bước $h=1$ trên OIRF Ngày).
  2. *Hệ VAR/VARX Tháng (`MONTHLY` - 11 biến vĩ mô & thị trường trên 120 quan sát):* Giải quyết triệt để bẫy thiếu bậc tự do (*Curse of Dimensionality*) bằng Phương án A (Mô hình **VARX Nền kinh tế Mở Nhỏ / Small Open Economy** với khối biến Mỹ `FEDFUNDS, CPI, INDPRO` làm biến ngoại sinh `exog`, khối nội địa & thị trường $K=7$ làm nội sinh) và Phương án B (Hệ VAR 11 biến khóa chặt bậc trễ tối ưu $p^*=1$ theo tiêu chuẩn phạt nặng BIC).
  * Thực hiện quy đổi ngược từ dự báo lợi suất dừng sang **Mức điểm chỉ số dự phóng** ($\widehat{\text{Level}}_{T+h}$) với dải tin cậy Fan Chart $50\%, 80\%, 95\%$ tính toán chuẩn xác từ ma trận phương sai sai số tích lũy $\boldsymbol{\Omega}_{\text{cum}}(h) = \sum_{k=0}^{h-1} \boldsymbol{\Xi}_k \boldsymbol{\Sigma} \boldsymbol{\Xi}_k'$ (có tính hiệp phương sai chéo giữa các bước dự báo).
  * $\rightarrow$ *Bàn giao:* 4 bảng kết quả có khóa chính composite tường minh trong DuckDB Gold (`fact_var_forecast`, `fact_granger_causality`, `fact_fevd`, `fact_irf`), đóng gói SDK dịch vụ `var_service.py` với hàm `simulate_shock()` chuẩn hóa đơn vị theo đường chéo Cholesky $\delta_j / P_{jj}$ — **điều kiện tiên quyết để Phần 7 chạy động cơ What-if** — và bàn giao biểu đồ Fan Chart (kèm nút gạt chuyển đổi Index Level vs Return %), FEVD, Granger Heatmap cho **Tab 3 (Chế độ Nghiệp vụ) của Phần 8**.

#### Trụ cột III: Trực quan hóa Tương tác, Mô phỏng & Kể chuyện Dữ liệu (Sprint 3 & 4)
* **Phần 6 (Lưu Phúc Bảo - Lead):** Nhận trực tiếp CSDL DuckDB và dữ liệu sạch từ Phần 1 & 2 (hoàn toàn độc lập với mô hình toán P3–P5); xây dựng module phân tích thị giác tương tác: Nến OHLCV đa khung thời gian (Daily/Weekly/Monthly) kết hợp Volume cho `VNINDEX` và 5 mã `VN_BLUECHIPS`; biểu đồ **So sánh Sức mạnh Tương đối (Chuẩn hóa Base-100 / Excess Return % với Direct Labeling) & Ma trận Độ nhạy Market Beta / FX Beta của 5 ngành trụ cột** (`VCB, FPT, HPG, VIC, MWG`); Rolling Correlation Heatmap trượt động (30, 60, 90 ngày) tính trên ngày giao dịch thực tế của HOSE (`is_trading_day = True`); Violin/Ridge plots phân phối lợi suất đuôi dày theo chu kỳ kinh tế; và cơ chế Linked Views (Brush-and-Link) đánh dấu sự kiện vĩ mô.
  * $\rightarrow$ *Bàn giao:* Đóng gói component tương tác `market_explorer.py` làm **Tab 1 (Chế độ Nghiệp vụ: Thị trường, Tỷ giá & 5 Ngành)** cho **Phần 8**.
* **Phần 7 (Trần Quang Huy - TV 6):** Tiếp nhận kết quả VAR/VARX, Granger, FEVD, IRF (`model_frequency='MONTHLY'`) cùng API `simulate_shock()` từ Phần 5 và 3 mốc sự kiện / 33 kết quả kiểm định Chow test từ Phần 4. Xây dựng động cơ What-if tương tác cho phép người dùng kéo thanh trượt kịch bản cú sốc vĩ mô (Lãi suất `FEDFUNDS`/`VN_RATE`, Giá dầu `OIL_WTI`, Tỷ giá `USDVND` & `DXY`) đồng nhất đơn vị với Phần 5, chuẩn hóa $\Delta \boldsymbol{Y}_{t+h} = \boldsymbol{\Psi}_h \cdot \boldsymbol{e}_j (\delta_j / P_{jj})$ và quy đổi phi tuyến log-return $\ln(1+\delta_{\text{oil}})$ để tái tính toán tức thì quỹ đạo dự báo trong RAM ($<100$ms). Thiết kế đồ thị mạng lưới tương tác **PyVis Force-directed Graph** (Fruchterman-Reingold) giải quyết triệt để hiện tượng "mớ bòng bong" (Hairball Problem) qua thanh trượt lọc ngưỡng $p$-value ($p < 0.05$, $p < 0.01$) và Ego Network Highlight; sinh chuỗi HTML trực tiếp trong RAM qua `net.generate_html()` nhận theme Dark/Light mode từ `st.session_state` mà không ghi file đĩa; trực quan hóa dòng lan truyền rủi ro bằng Sankey Diagram và khung đối chiếu 4 kịch bản (Scenario Comparator).
  * $\rightarrow$ *Bàn giao:* Đóng gói component tương tác `scenario_simulator.py` làm **Tab 4 (Chế độ Nghiệp vụ: Giả lập What-if & Mạng lưới Rủi ro PyVis)** cho **Phần 8**.
* **Phần 8 (Nguyễn Hữu Dũng - TV 7):** Đóng vai trò kiến trúc sư tích hợp tổng thể. Kết nối hạ tầng DuckDB (`read_only=True`) từ Phần 1, chứng nhận chất lượng từ Phần 2, biểu đồ chẩn đoán/phân rã từ Phần 3 & 4, kết quả dự báo/FEVD từ Phần 5, và 2 module tương tác nâng cao từ Phần 6 & 7 vào ứng dụng **Web Dashboard Streamlit tập trung 6 Tabs**. Thiết kế kiến trúc **2 Chế độ Khung nhìn (Dual-Mode UX)** trên Sidebar để phân tách mạch lạc theo 3 nhóm User Personas:
  * *Chế độ 1 – Phân tích Nghiệp vụ & Kể chuyện Kinh tế (4 Tabs theo kịch bản 3 hồi của Cole Knaflic):* **Tab 1** (Bối cảnh Thị trường, Tỷ giá `USDVND` & Phân hóa 5 Ngành Bluechips — Hồi 1), **Tab 2** (Phân rã Robust STL & Điểm gãy Lịch sử Chow Test — Hồi 2), **Tab 3** (Mô hình VAR/VARX, Dự báo Fan Chart & Phân rã FEVD — Hồi 3A), **Tab 4** (Giả lập Kịch bản Chính sách What-if & Mạng lưới Rủi ro PyVis — Hồi 3B).
  * *Chế độ 2 – Quản trị Kỹ thuật & Kiểm định Thống kê (2 Tabs dành cho Data Engineers & Quant Researchers):* **Tab 5** (Quản trị Hồ Dữ liệu, Pandera Contracts & Sức khỏe Lakehouse), **Tab 6** (Chẩn đoán Tính dừng ADF/KPSS & Tự tương quan Bartlett).
  * Tối ưu hóa hiệu năng toàn diện bằng Caching đa tầng (`@st.cache_resource`, `@st.cache_data`), DuckDB SQL Pushdown Computation, Lazy Loading ($<0.5$s chuyển tab) và nhúng HTML in-memory; thiết kế bộ Master Slide 16:9 và điều phối kịch bản bảo vệ cho toàn nhóm.

---

### 2.2. Bảng Ma Trận Quan Hệ Phụ Thuộc & Điều Kiện Tiên Quyết

| Phân hệ chuyên môn | Thành viên phụ trách | Điều kiện tiên quyết bắt buộc (Prerequisites) | Sản phẩm đầu ra bàn giao (Outputs / Handoff) | Thành viên tiếp nhận trực tiếp |
| :--- | :--- | :--- | :--- | :--- |
| **Phần 1: Data Engineering & Lakehouse** | **Lưu Phúc Bảo** *(202416131 - Lead)* | Không phụ thuộc nội bộ (Thu thập tự động từ `vnstock`, `yfinance`, `FRED/IMF/SBV`) | CSDL DuckDB Gold Star Schema (`financial_macro.duckdb` gồm 11 chỉ số + bảng `fact_vn_bluechips`), kho Parquet Silver (Hợp nhất + Hive Partitioned), Flooring giá dầu âm, lọc ngày nghỉ Tết, `ASOF JOIN` bù độ trễ công bố `release_lag_days`, Incremental Ingestion, SDK `DataLoader` | P2, P3, P4, P5, P6, P8 |
| **Phần 2: Data Governance & Quality** | **Nguyễn Thành Long** *(20235142 - TV 2)* | **Phần 1** (Dữ liệu nguồn trích xuất vào Lakehouse Bronze/Silver/Gold) | Bộ 24+ quy tắc Pandera Contracts (`strict=True`, mở rộng cho `USDVND`, `VN_CPI`, `VN_RATE`, `BluechipsSchema`), chứng chỉ `data_health_report.json`, Hampel Filter, Data Catalog & Lineage, component `visualize_data_health.py` | P3, P4, P5, P6, P7, **P8** *(Tab 5)* |
| **Phần 3: Biến đổi & Chẩn đoán Dừng** | **Vũ Hoàng Dương** *(202416175 - TV 3)* | **Phần 1, 2** (Bộ dữ liệu Gold sạch đã kiểm định, `OIL_WTI` đã xử lý sàn dương) | Pipeline biến đổi Log/Diff, kiểm định đối ứng song song ADF vs KPSS nạp chuỗi dừng $I(0)$ vào CSDL, dải tiệm cận Bartlett $\pm 1.96/\sqrt{T}$, bảng `p3_stationarity_diagnostics` & component `stationarity_dashboard.py` | **Phần 5** *(tiên quyết cho VAR)*, **Phần 8** *(Tab 6)* |
| **Phần 4: Phân rã Dữ liệu & Mùa vụ** | **Nguyễn Minh Tuấn** *(20232356 - TV 4)* | **Phần 1, 2** (Dữ liệu chuỗi sạch 11 chỉ số từ DuckDB) | Phân rã Robust STL trên thang log (`period=12` / `252`), 3 thành phần (Trend, Season, Resid) & chuỗi khử mùa vụ $\exp(\text{log} - S_t)$ trong `fact_decomposition`, 33 kết quả kiểm định `fact_chow_test`, API trả về `plotly.Figure` trực tiếp + 32+ HTMLs | **Phần 5, Phần 7**, **Phần 8** *(Tab 2)* |
| **Phần 5: Mô hình VAR/VARX & Bất định** | **Đỗ Hồng Đức** *(20235040 - TV 5)* | **Phần 3** *(bắt buộc nhận chuỗi dừng $I(0)$)*; chuỗi khử mùa vụ & biến giả điểm gãy từ **P4** | Hệ VAR Ngày (6 biến, lọc HOSE `is_trading_day`, trễ $h=1$) & Hệ VAR/VARX Tháng (11 biến, Small Open Economy / khóa BIC $p^*=1$), 4 bảng kết quả có cột `model_frequency` trong DuckDB Gold, Fan Chart quy đổi mức điểm ($\boldsymbol{\Omega}_{\text{cum}}(h)$), SDK `var_service.py` (`simulate_shock` chuẩn hóa $\delta_j / P_{jj}$) | **Phần 7** *(tiên quyết cho What-if)*, **Phần 8** *(Tab 3)* |
| **Phần 6: Giám sát Thị trường Tương tác** | **Lưu Phúc Bảo** *(202416131 - Lead)* | **Phần 1, 2** (CSDL DuckDB và dữ liệu 11 chỉ số + 5 mã `VN_BLUECHIPS` đã làm sạch) | Module Giám sát Thị trường `market_explorer.py`: Nến OHLCV, So sánh sức mạnh tương đối Base-100 & Độ nhạy Market/FX Beta 5 ngành Bluechips (`VCB, FPT, HPG, VIC, MWG`), Rolling Correlation Heatmap (`is_trading_day`), Violin chu kỳ kinh tế, Linked Views | **Phần 8** *(Tab 1 Market Explorer)* |
| **Phần 7: What-if Engine & Mạng lưới Rủi ro** | **Trần Quang Huy** *(20235112 - TV 6)* | **Phần 5** *(kết quả VAR/VARX Monthly, SDK `var_service.py`)* & **Phần 4** *(`dim_events`, 33 kết quả `fact_chow_test`)* | Module Giả lập kịch bản What-if `scenario_simulator.py` (Sliders động Lãi suất, Dầu, Tỷ giá `USDVND` phản hồi $<100$ms), Dynamic Fan Chart, Đồ thị Mạng lưới tương tác PyVis (lọc $p$-value chống Hairball, sinh HTML in-memory), Sankey Diagram & Scenario Comparator | **Phần 8** *(Tab 4 Simulator)* |
| **Phần 8: Central Dashboard & Storytelling** | **Nguyễn Hữu Dũng** *(20235052 - TV 7)* | **P1, P2** (Hạ tầng & Quality), **P3–P5** (Chẩn đoán & Mô hình), **P6, P7** (UI Components) | Web Dashboard Streamlit 6 Tabs tập trung phân tách **2 Chế độ Khung nhìn (Dual-Mode UX: 4 Tabs Nghiệp vụ Storytelling + 2 Tabs Kỹ thuật Quản trị/Chẩn đoán)**, Caching đa tầng, Pushdown SQL, Master Slide 16:9 đồng bộ, Kịch bản Data Storytelling 3 hồi | Toàn nhóm & Giảng viên chấm thi |

---
