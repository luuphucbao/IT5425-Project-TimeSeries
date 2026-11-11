# KẾ HOẠCH CHI TIẾT CÁC COMMIT CHỈNH SỬA WEB DASHBOARD STREAMLIT (P01, P06 & GIAO DIỆN CHUNG P08)

> **Học phần:** Quản trị Dữ liệu và Trực quan hóa (IT5425) — Kỳ 2026.1 (SOICT - HUST)  
> **Người phụ trách:** Lưu Phúc Bảo (Nhóm trưởng — Đảm nhận **P01: Data Engineering & Kiến trúc Lambda** và **P06: Giám sát Thị trường Tương tác**)  
> **Tài liệu cơ sở:** [DeXuat_ChinhSua_WebDashboard_P01_P06.md](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/DeXuat_ChinhSua_WebDashboard_P01_P06.md) | [KichBan_BTL_IT5425_Nhom8.md](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/KichBan_BTL_IT5425_Nhom8.md)  
> **Mục tiêu:** Khắc phục triệt để các lỗi xung đột bố cục (2 Sidebar, 2 hàng KPI), lỗi đứt kết nối dữ liệu Speed Layer (2025–2026) ở Tab 1, lỗi chồng lấn các biến thị giác (nhãn, tiêu đề, legend, trục, thẻ sự kiện) trên 6 biểu đồ của P06, đồng thời bổ sung mạch dẫn dắt câu chuyện (Story Callouts) để demo trơn tru trước Giảng viên.

---

## 1. BẢNG ÁNH XẠ VẤN ĐỀ $\longleftrightarrow$ LỘ TRÌNH 6 COMMIT NGUYÊN TỬ

| Mã Vấn đề (từ file Đề xuất) | Mô tả lỗi hiện tại trên Web Dashboard | Commit giải quyết | Tệp mã nguồn tác động |
| :--- | :--- | :---: | :--- |
| **Mục 2.2 & 1.3** | - Dữ liệu Speed Layer (2025–2026) trong `fact_timeseries` bị gán `open = high = low = close` làm nến dẹt thành vạch ngang.<br>- `ECONOMIC_REGIMES` chỉ định nghĩa đến 2024.<br>- `get_tufte_layout()` khóa cứng nền trắng, không ăn theo `dark_mode`. | **Commit 1** | [`src/01_data_engineering/data_loader.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/01_data_engineering/data_loader.py)<br>[`src/06_market_viz/constants.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/constants.py) |
| **Mục 3.1 & 3.5** | - **Biểu đồ Nến OHLCV:** Tiêu đề, nút `1M/6M/1Y` và `Legend` đè nhau ở `y=1.02`; thẻ giá cuối kỳ bị cắt ở lề phải; 10+ hộp sự kiện đè kín đỉnh đồ thị.<br>- **Biểu đồ Linked Views:** Hộp `KPI Callout Badge` ở tầng 2 đè thẳng lên thân các cây nến đầu cửa sổ sự kiện. | **Commit 2** | [`src/06_market_viz/candlestick.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/candlestick.py)<br>[`src/06_market_viz/events_linked.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/events_linked.py) |
| **Mục 3.2 & 3.3** | - **Biểu đồ Base-100 5 Ngành:** 6 nhãn `Direct Labeling` ở điểm cuối đè chữ lên nhau khi các ngành có mức điểm gần nhau.<br>- **Biểu đồ Ma trận Beta 5 Ngành:** Nhãn trục Y của biểu đồ cột bên phải tràn sang đè lên cột cuối của Heatmap bên trái; Heatmap trộn lẫn `Market β` ($\approx 1.0$) và `Correlation` ($[-1, 1]$) làm lệch thang màu. | **Commit 3** | [`src/06_market_viz/sector_performance.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/sector_performance.py) |
| **Mục 3.4** | - **Tương quan & Phân phối:** Bố cục 2 cột hẹp làm chữ trên `colorbar`, trục X của `Violin Plot` (tên 4 chu kỳ dài) bị nghiêng/xô lệch; `Tương quan lăn` bị ép dẹt bởi `rangeslider` và `rangeselector`.<br>- `Ridge Plot` khóa cứng `end_year=2024`, bỏ qua dữ liệu 2025–2026. | **Commit 4** | [`src/06_market_viz/correlation.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/correlation.py)<br>[`src/06_market_viz/distribution.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/distribution.py) |
| **Mục 1.1, 1.2, 1.4 & 2.1** | - **Tab 1 (`market_explorer.py`):** Đẩy 8 widget vào `st.sidebar` gây xung đột với Sidebar chung; lặp lại 4 thẻ KPI lần 2; không truyền `db_path` vào `@st.cache_data` khiến Tab 1 bị đóng băng ở năm 2024 dù đã bật Lambda Live; thiếu hộp giải thích ý nghĩa biểu đồ (Story Callouts). | **Commit 5** | [`src/06_market_viz/market_explorer.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/market_explorer.py) |
| **Mục 1.1 & 2.3** | - **`tabs_business.py`:** Gọi `render_market_explorer(in_tab=True)` nhưng bỏ quên `db_path`, `date_range`, `dark_mode`.<br>- **Luồng Demo P01 bị chia cắt:** Khi bật Lambda Live ở Chế độ Nghiệp vụ, thiếu thanh trạng thái Watermark / Drift Alert / Nút Retrain nhanh ngay trên đầu trang. | **Commit 6** | [`src/08_web_dashboard/tabs_business.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/tabs_business.py)<br>[`src/08_web_dashboard/ui_components.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/ui_components.py)<br>[`src/08_web_dashboard/app.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/app.py) |

---

## 2. SƠ ĐỒ THỨ TỰ THỰC THI 6 COMMIT

```text
Commit 1: fix(p01-p06-core): tai tao bien do nen OHLCV cho speed layer 2025-2026, mo rong chu ky kinh te va ho tro dark mode layout
   │
   ▼
Commit 2: fix(p06-candlestick-events): xu ly chong lan tieu de, legend, nhan su kien va the kpi tren bieu do nen va linked views
   │
   ▼
Commit 3: fix(p06-sector): chong de nhan direct labeling tren bieu do base-100 va dong bo truc y, thang mau ma tran beta 5 nganh
   │
   ▼
Commit 4: fix(p06-corr-dist): tinh gon nhan heatmap, tuong quan lan, violin plot va mo rong ridge plot dong den 2026
   │
   ▼
Commit 5: feat(p06-explorer): tai cau truc market_explorer bo sidebar trung lap, ket noi live db_path va bo sung story callouts
   │
   ▼
Commit 6: feat(p08-shell): truyen dong bo db_path, date_range, dark_mode xuong tab 1 va tich hop thanh trang thai lambda live
```

---

## 3. ĐẶC TẢ KỸ THUẬT CHI TIẾT TỪNG COMMIT

### 🔹 Commit 1: Chuẩn hóa Dữ liệu Nến Speed Layer (2025–2026), Chu kỳ Kinh tế & Dark Mode Layout
* **Commit Message:**
  ```text
  fix(p01-p06-core): tai tao bien do nen OHLCV cho speed layer 2025-2026, mo rong chu ky kinh te va ho tro dark mode layout
  ```
* **Tệp thay đổi:**
  1. [`src/01_data_engineering/data_loader.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/01_data_engineering/data_loader.py)
  2. [`src/06_market_viz/constants.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/constants.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Tại [`data_loader.py` (dòng 92–118)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/01_data_engineering/data_loader.py#L92-L118) — Hàm `get_indicator()`:**
     * Khi nối thêm các phiên giao dịch mới (`d.full_date > max_s.date()`) từ `fact_timeseries` (Speed Layer 2025–2026), thay vì gán `open = high = low = close` khiến nến bị dẹt thành vạch ngang:
       * Thiết lập `open` của từng phiên bằng `close` của phiên liền trước (kết hợp phần tử cuối của `df` gốc).
       * Tái tạo biên độ `high` và `low` tự nhiên từ giá trị `open`, `close` và độ biến động trong phiên (`spread = np.maximum(np.abs(close - open) * 0.35, close * 0.004)` $\rightarrow$ `high = np.maximum(open, close) + spread`, `low = np.minimum(open, close) - spread`).
  2. **Tại [`src/06_market_viz/constants.py` (dòng 358–391)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/constants.py#L358-L391) — Danh mục `ECONOMIC_REGIMES`:**
     * Mở rộng chu kỳ thứ 4 thành `"2024-01-01"` đến `"2026-12-31"` với tên hiển thị ngắn gọn có hỗ trợ ngắt dòng (`short_name`) cho cả 4 chu kỳ để phục vụ trục X của Violin Plot và màu sắc của Ridge Plot khi chạy ở chế độ Lambda Live (2025–2026).
  3. **Tại [`src/06_market_viz/constants.py` (dòng 431–475)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/constants.py#L431-L475) — Hàm `get_tufte_layout()`:**
     * Thêm tham số `dark_mode: bool = False` vào `get_tufte_layout(title: str = "", height: int = 500, dark_mode: bool = False)`.
     * Tự động chuyển đổi `paper_bgcolor`, `plot_bgcolor`, `font.color`, `gridcolor` theo `COLOR_DARK_BG`, `COLOR_DARK_TEXT`, `COLOR_DARK_GRID` khi `dark_mode=True`.
* **Tiêu chí nghiệm thu:**
  * Gọi `DataLoader(db_path=live_db).get_indicator("VNINDEX", include_ohlcv=True)` cho giai đoạn 2025–2026 trả về đầy đủ `high > max(open, close)` và `low < min(open, close)`.
  * Toàn bộ unit test cũ của P01 và P06 chạy pass.

---

### 🔹 Commit 2: Xử lý Chồng lấn trên Biểu đồ Nến OHLCV (`candlestick.py`) & Linked Views (`events_linked.py`)
* **Commit Message:**
  ```text
  fix(p06-candlestick-events): xu ly chong lan tieu de, legend, nhan su kien va the kpi tren bieu do nen va linked views
  ```
* **Tệp thay đổi:**
  1. [`src/06_market_viz/candlestick.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/candlestick.py)
  2. [`src/06_market_viz/events_linked.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/events_linked.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Tại [`candlestick.py` (`plot_candlestick`)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/candlestick.py#L312-L684):**
     * **Tách vùng Header chống đè chữ:** Tăng `margin=dict(l=60, r=105, t=92, b=40)`. Đặt `title` ở `y=0.96`, `rangeselector` ở `x=0.0, y=1.02`, và `legend` ở `x=1.0, y=1.02` với nền trong suốt phù hợp cả Light/Dark mode.
     * **Sửa thẻ giá cuối kỳ (`Direct Labeling` - dòng 500–521):** Giảm độ lệch mũi tên từ `ax=55` xuống `ax=10`, neo gọn trong lề phải `r=105` để không bao giờ bị cắt mất phần `(+x.xx%)`.
     * **Sửa đường ngưỡng tâm lý (`PSYCHOLOGICAL_LEVELS` - dòng 570–584):** Đổi `annotation_position="top left"` để không va chạm với thẻ giá đóng cửa nằm ở mép phải.
     * **Đổi mặc định `show_slider: bool = False`** khi nhúng trên Dashboard để dành tối đa chiều cao cho thân nến.
  2. **Tại [`events_linked.py` (`add_event_annotations_to_figure` & `plot_linked_event_view`)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/events_linked.py#L342-L701):**
     * **Chống đè hộp sự kiện trên biểu đồ Nến (`add_event_annotations_to_figure`):**
       * Nếu các sự kiện cách nhau dưới `150 ngày` trên khung 10 năm, chỉ hiển thị hộp chữ (`annotation`) cho các sự kiện quan trọng nhất (`Critical` / hoặc lọc giữ khoảng cách tối thiểu) và phân bổ độ cao `ay` theo 4 tầng bậc thang (`-22, -46, -70, -94`); các sự kiện còn lại vẫn giữ đường dọc đứt nét và hiển thị thông tin khi di chuột.
     * **Sửa lỗi đè chữ trên `plot_linked_event_view`:**
       * Ở **Tầng 1 (Master 10 năm):** Chỉ vẽ hộp nhãn chữ nổi bật cho **đúng sự kiện đang được người dùng chọn (`sel_event`)**, giúp tiêu đề *"1. Toàn cảnh 10 năm..."* hoàn toàn thông thoáng.
       * Ở **Tầng 2 (Detail Zoom):** Đưa `KPI Callout Badge` ra khỏi lòng biểu đồ nến (hoặc đặt gọn lên góc phải trên thanh tiêu đề phụ `xref="paper", yref="paper"`) để không che khuất bất kỳ cây nến nào trong cửa sổ sự kiện.
* **Tiêu chí nghiệm thu:**
  * Mở biểu đồ Nến OHLCV (bật cả SMA, Bollinger, Events) và biểu đồ Linked Views: không còn bất kỳ hộp chữ nào đè lên tiêu đề, legend hay thân nến.

---

### 🔹 Commit 3: Chống đè nhãn Direct Labeling trên Biểu đồ Base-100 & Chuẩn hóa Ma trận Beta 5 Ngành (`sector_performance.py`)
* **Commit Message:**
  ```text
  fix(p06-sector): chong de nhan direct labeling tren bieu do base-100 va dong bo truc y, thang mau ma tran beta 5 nganh
  ```
* **Tệp thay đổi:**
  * [`src/06_market_viz/sector_performance.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/sector_performance.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Viết hàm chống va chạm nhãn dọc `_resolve_label_positions(raw_y_list: List[float], min_gap: float) -> List[float]`:**
     * Nhận vào danh sách tọa độ `y` cuối kỳ của 6 đường (`VCB, FPT, HPG, VIC, MWG, VN-Index`).
     * Sắp xếp theo thứ tự từ thấp đến cao và lặp đẩy giãn cách để mọi cặp nhãn liền kề luôn cách nhau tối thiểu `min_gap = 0.045 * (y_max - y_min)`.
  2. **Tại `build_sector_relative_strength_chart()` ([dòng 269–390](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/sector_performance.py#L269-L390)):**
     * Áp dụng `_resolve_label_positions` cho toàn bộ 6 nhãn Direct Labeling ở меp phải, có mũi tên chỉ mảnh từ điểm cuối thực tế `(last_date, last_y)` tới vị trí chữ đã giãn cách; tăng `margin=dict(l=60, r=185, t=65, b=40)`.
     * Đặt `showlegend=False` (vì đã có Direct Labeling rõ ràng ở cuối mỗi đường).
  3. **Tại `build_sector_beta_chart()` ([dòng 396–513](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/sector_performance.py#L396-L513)):**
     * **Triệt tiêu lỗi đè nhãn trục Y giữa 2 Panel:** Sử dụng `shared_yaxes=True` và `horizontal_spacing=0.06` trong `make_subplots(rows=1, cols=2)`. Nhãn tên 5 ngành (`VCB - Ngân hàng`, `FPT - Công nghệ`...) chỉ hiển thị 1 lần ở trục Y ngoài cùng bên trái, hoàn toàn không còn tràn chữ vào Heatmap.
     * **Chuẩn hóa thang màu Heatmap (Panel 1):** Chỉ đưa các cột **Hệ số Tương quan (`Corr VNI`, `Corr USD/VND`, `Corr Dầu WTI`, `Corr US10Y`, `Corr S&P500`)** vào Heatmap với `zmin=-0.6, zmax=0.6, zmid=0.0` để màu sắc phân hóa rõ nét; còn **Market Beta ($\beta_{\text{VNI}}$)** và **FX Beta ($\beta_{\text{USDVND}}$)** được biểu diễn chuyên biệt ở **Grouped Bar Chart (Panel 2)** bên phải.
* **Tiêu chí nghiệm thu:**
  * Kiểm tra cả 2 chế độ `Base-100` và `Excess Return %`: 6 nhãn tên ngành ở bên phải tách rời nhau 100%, dễ đọc.
  * Kiểm tra biểu đồ Ma trận Beta: giữa Panel 1 và Panel 2 hoàn toàn sạch sẽ, không đè chữ trục Y.

---

### 🔹 Commit 4: Tinh gọn Biểu đồ Tương quan Động (`correlation.py`) & Mở rộng Phân phối Đuôi dày 2015–2026 (`distribution.py`)
* **Commit Message:**
  ```text
  fix(p06-corr-dist): tinh gon nhan heatmap, tuong quan lan, violin plot va mo rong ridge plot dong den 2026
  ```
* **Tệp thay đổi:**
  1. [`src/06_market_viz/correlation.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/correlation.py)
  2. [`src/06_market_viz/distribution.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/distribution.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Tại [`correlation.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/correlation.py#L323-L682):**
     * Trong `plot_correlation_heatmap()`: Rút gọn nhãn `ticktext` của thanh `colorbar` thành `["-1.0", "-0.5", "0.0", "+0.5", "+1.0"]` và dùng tên ngắn gọn cho trục X/Y (`VN-Index`, `S&P 500`, `Dầu WTI`, `US 10Y`, `DXY`, `USD/VND`) để ma trận vuông vức trong cột 1/2 màn hình.
     * Trong `plot_rolling_correlation_series()`: Tắt mặc định `show_slider=False` ở đáy, tăng `margin.t=85, margin.r=75`, và giãn cách vị trí dọc (`ay`) của các nhãn Direct Labeling khi vẽ nhiều cặp tương quan cùng lúc.
  2. **Tại [`distribution.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/distribution.py#L275-L685):**
     * Trong `plot_distribution_violin()`: Sử dụng nhãn chu kỳ ngắt dòng 2 hàng ngắn gọn (`<b>2015–2019</b><br>Bình thường mới`, `<b>2020–2021</b><br>Covid-19 & Bơm tiền`, `<b>2022–2023</b><br>Thắt chặt lãi suất`, `<b>2024–2026</b><br>Phục hồi & Phân hóa`) với `tickangle=0` để chữ nằm ngang ngay ngắn, không bị nghiêng hay đè nhau trong khung hẹp.
     * Trong `plot_ridgeline_distribution()`: Cho phép `end_year: Optional[int] = None` tự động nhận `int(work_df["year"].max())`, đảm bảo khi bật Lambda Live sẽ tự động vẽ tiếp đường cong mật độ KDE của năm **2025 và 2026**.
* **Tiêu chí nghiệm thu:**
  * Khi hiển thị song song 2 cột trên màn hình laptop 14–15 inch, cả Heatmap, Tương quan lăn, Violin và Ridge Plot đều hiển thị thoáng đãng, không cắt chữ, không đè trục.

---

### 🔹 Commit 5: Tái cấu trúc `market_explorer.py` — Xóa Sidebar trùng lặp, Kết nối Live DB & Thêm Hộp Dẫn Dắt Câu Chuyện
* **Commit Message:**
  ```text
  feat(p06-explorer): tai cau truc market_explorer bo sidebar trung lap, ket noi live db_path va bo sung story callouts
  ```
* **Tệp thay đổi:**
  * [`src/06_market_viz/market_explorer.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/06_market_viz/market_explorer.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Nâng cấp giao diện hàm `render_market_explorer()`:**
     * Đổi chữ ký thành:
       ```python
       def render_market_explorer(
           in_tab: bool = True,
           db_path: Optional[Union[str, Path]] = None,
           date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None,
           dark_mode: bool = False,
       ) -> None:
       ```
  2. **Kết nối động với CSDL Live của P01 (Sửa lỗi đóng băng ở năm 2024):**
     * Toàn bộ các hàm `@st.cache_data` (`get_cached_candlestick_data`, `get_cached_aligned_returns`, `get_cached_sector_data`, `get_cached_sector_betas`, `get_cached_macro_events`) đều nhận thêm tham số `db_path_str: Optional[str] = None` và khởi tạo `DataLoader(db_path=db_path_str)`.
     * Áp dụng lọc dữ liệu theo `date_range = (start_date, end_date)` được chọn từ Sidebar chung của Dashboard.
  3. **Loại bỏ xung đột Sidebar & KPI trùng lặp khi `in_tab=True`:**
     * Khi `in_tab=True`: **Tuyệt đối không gọi `st.sidebar.*`** và **không vẽ lại hàng 4 thẻ KPI tổng quan**.
     * Thay vào đó, bố trí một **Thanh Điều Khiển Nội Tuyến (In-Tab Control Bar)** gọn trong 1 khung mảnh ở đầu Tab 1:
       * Cột 1: Chọn Tài sản khảo sát (`VNINDEX`, `USDVND`, `FPT`, `VCB`...)
       * Cột 2: Khung thời gian nến (`Ngày (D)`, `Tuần (W)`, `Tháng (M)`)
       * Cột 3: Tùy chọn lớp phủ (`SMA 20/50`, `Bollinger Bands`, `Cột mốc Sự kiện`)
       * Cột 4: Cửa sổ tương quan lăn (`W = 30, 60, 90, 180 phiên`)
  4. **Tổ chức lại Bố cục Tab 1 theo Mạch Kể Chuyện & Bổ sung Story Callouts:**
     * Chuyển đổi 3 chế độ hiển thị chính từ nút Radio đơn điệu sang **3 Sub-tabs trực quan** kèm hộp **💡 Ý nghĩa & Kết luận Nghiệp vụ (Story Callout)** ở dưới mỗi biểu đồ:
       * **Sub-tab 1A (`🕯️ Diễn Biến Giá & Nến Kỹ Thuật OHLCV`):** Kèm nhận định tự động về xu hướng giá, biên độ biến động 30 phiên và trạng thái đường trung bình SMA 20 vs SMA 50.
       * **Sub-tab 1B (`🏆 Phân Hóa Sức Mạnh & Độ Nhạy Beta 5 Ngành`):** Kèm hộp giải thích ý nghĩa ngành nào dẫn dắt thị trường, ngành nào nhạy cảm với tỷ giá (`FX Beta`) và lãi suất.
       * **Sub-tab 1C (`🔍 Phóng To Cửa Sổ Biến Cố Vĩ Mô - Linked Views`):** Hiển thị 4 thẻ Metric định lượng tác động của sự kiện ngay phía trên biểu đồ (*Lợi suất cửa sổ, Lợi suất sau cú sốc, Max Drawdown, Đột biến thanh khoản Volume Surge*).
     * Tại khu vực **Phân tích Chuyên sâu (Tương quan & Phân phối Rủi ro Đuôi)**: Thêm hộp cầu nối giải thích rõ cho Giảng viên:
       * *Cột Trái (Tương quan động):* Chứng minh các biến có sự dịch chuyển tương quan mạnh qua thời gian $\rightarrow$ **Lý do bắt buộc phải dùng Mô hình Đa biến VAR/VARX ở Tab 3**.
       * *Cột Phải (Violin & Ridge Plot):* Chứng minh phân phối lợi suất bị lệch âm (Skewness < 0) và đuôi dày (Fat-tails / Kurtosis > 0) biến dạng qua các thời kỳ $\rightarrow$ **Lý do bắt buộc phải Phân rã Mùa vụ STL & Kiểm định Điểm gãy Chow Test ở Tab 2 và Kiểm định Tính dừng ở Tab 6**.
* **Tiêu chí nghiệm thu:**
  * Mở Tab 1 trên Dashboard: Sidebar chung gọn gàng (chỉ có đúng các mục của P08); bấm lọc `1Y` hoặc `5Y` trên Sidebar thì biểu đồ Tab 1 co giãn theo đúng khoảng ngày; bật `Lambda Live` và bấm `Kéo hết 2026` thì biểu đồ nến và biểu đồ ngành ở Tab 1 vẽ nối tiếp sang năm 2026 ngay lập tức.

---

### 🔹 Commit 6: Đồng bộ Tham số tại `tabs_business.py` & Tích hợp Thanh Trạng thái Lambda Live (P01) trên Header
* **Commit Message:**
  ```text
  feat(p08-shell): truyen dong bo db_path, date_range, dark_mode xuong tab 1 va tich hop thanh trang thai lambda live
  ```
* **Tệp thay đổi:**
  1. [`src/08_web_dashboard/tabs_business.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/tabs_business.py)
  2. [`src/08_web_dashboard/ui_components.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/ui_components.py)
  3. [`src/08_web_dashboard/app.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/app.py)
* **Nội dung sửa đổi cụ thể:**
  1. **Tại [`tabs_business.py` (dòng 109–110)](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/tabs_business.py#L109-L110):**
     * Sửa lời gọi `render_market_explorer(in_tab=True)` thành:
       ```python
       render_market_explorer(
           in_tab=True,
           db_path=str(backend.db_path),
           date_range=date_range,
           dark_mode=dark_mode,
       )
       ```
  2. **Tại [`ui_components.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/ui_components.py) & [`app.py`](file:///D:/Hust/Junior_year/First_semester/IT5425/IT5425-Project-TimeSeries/src/08_web_dashboard/app.py) — Tích hợp `render_lambda_live_banner(backend, dark_mode)`:**
     * Khi người dùng chuyển sang chế độ **"🔴 Luồng Thời Gian Thực (Lambda Live 2025–2026)"**, tự động hiển thị một **Thanh Trạng Thái Vòng Đời Lambda (P01)** gọn đẹp ngay dưới 4 thẻ KPI trên đầu trang:
       * Hiển thị: `📦 Batch Watermark: 2024-12-30` $\longleftrightarrow$ `⚡ Speed Watermark: 2026-xx-xx (+xxx phiên mới)` | `🚨 Cảnh báo Drift (>2.5σ): FPT (-xx%), USDVND (+x.x%)`.
       * Có nút bấm trực tiếp **`[⚙️ Retrain VAR trên Live DB]`** ngay trên thanh này để khi bạn thuyết trình phần P01, bạn có thể bấm nạp luồng $\rightarrow$ chỉ vào cảnh báo Drift $\rightarrow$ bấm Retrain $\rightarrow$ xem Fan Chart cập nhật mà không cần phải chuyển qua lại giữa Chế độ Nghiệp vụ và Chế độ Kỹ thuật!
* **Tiêu chí nghiệm thu (Verification toàn hệ thống):**
  * Chạy toàn bộ bộ kiểm thử tự động: `pytest` trên toàn dự án pass 100%.
  * Khởi chạy `streamlit run src/08_web_dashboard/app.py`: kiểm tra trực quan toàn bộ 6 Tabs ở cả 2 chế độ `Batch 2024` và `Lambda Live 2026`, đảm bảo bố cục cân đối, 0 lỗi đè chữ và luồng demo liền mạch.
