# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P06

> **Chuyên đề:** Phân Tích Thị Giác Tương Tác (EDA) & Giám Sát Thị Trường Tài Chính - Vĩ Mô Đa Khung Thời Gian  
> **Phụ trách:** Lưu Phúc Bảo (MSSV: 202416131 - Nhóm trưởng)  
> **Trạng thái:** ✅ Đã hoàn thành 100% (26/26 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Hệ thống Mô-đun Thị giác Tương tác (`src/06_market_viz/`):**
  * `constants.py`: Design Tokens, bảng màu Coolwarm Wilke, chuẩn nến xanh/đỏ tài chính, mốc 4 chu kỳ kinh tế.
  * `candlestick.py`: Nến OHLCV, Volume Subplot, SMA 20/50, Bollinger Bands, Resample Daily $\to$ Weekly $\to$ Monthly.
  * `correlation.py`: Ma trận tương quan động lăn Rolling Correlation Heatmap ($W=30, 60, 90, 180$ phiên) và chuỗi thời gian tương quan.
  * `distribution.py`: Phân phối Violin Plot tích hợp Boxplot nhúng, Ridgeline KDE theo 4 chu kỳ kinh tế, đo lường Skewness & Kurtosis.
  * `events_linked.py`: Kỹ thuật lọc liên kết Linked Views (Brush-and-Link) phân tầng Master 10Y – Detail $\pm 14$ ngày đo lường tác động cú sốc Covid-19.
  * `market_explorer.py`: Component giao diện hoàn chỉnh chuẩn Stephen Few sẵn sàng nhúng Streamlit.
- **Bộ 4 Ảnh Biểu đồ Học thuật Mẫu (300 DPI):**
  * `reports/figures/p06_candlestick_vnindex.png`
  * `reports/figures/p06_rolling_correlation_heatmap.png`
  * `reports/figures/p06_return_distribution_violin.png`
  * `reports/figures/p06_macro_event_linked_view.png`
- **Bộ kiểm thử tự động:** `tests/test_market_viz.py` (26 ca kiểm thử, 100% pass).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

Thành viên phụ trách Web Dashboard (Phần 8) nhúng trực tiếp toàn bộ giao diện Tab 1 vào Streamlit chỉ với 3 dòng code:

```python
import streamlit as st
import sys
from pathlib import Path

# Thêm đường dẫn module
sys.path.insert(0, "src/06_market_viz")
from market_explorer import render_market_explorer

# Nhúng toàn bộ giao diện chuẩn Stephen Few vào Tab 1 của ứng dụng:
render_market_explorer()
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Ba Trụ Cột Lý Thuyết Thị Giác Học Thuật Chuẩn Mực
Toàn bộ hệ thống đồ họa tương tác tuân thủ nghiêm ngặt các nguyên lý thiết kế kinh điển:
1. **Edward Tufte (1983) - Tối đa hóa tỷ lệ Data-to-Ink:** Loại bỏ triệt để rác đồ họa ("Chartjunk"), giảm độ đậm đường lưới ($\alpha = 0.15 - 0.20$), gán nhãn trực tiếp (*Direct Labeling*) giá đóng cửa mới nhất và tên sự kiện ngay trên đường đồ thị thay vì bắt mắt dịch chuyển sang bảng chú giải.
2. **Claus O. Wilke (2019) - Chuẩn mực bảng màu khoa học:** Bắt buộc sử dụng bảng màu phân kỳ **Coolwarm (Diverging)** cho ma trận tương quan (Xanh navy tại -1.0, Trắng ngà tại 0.0, Đỏ thẫm tại +1.0). Tuyệt đối bài trừ bảng màu Cầu vồng (Rainbow/Jet) do độ sáng không đơn điệu. Mã hóa màu nến chuẩn tài chính: Bullish Green (`#00A86B`) và Bearish Red (`#D32F2F`).
3. **Stephen Few (2006, 2013) - Phân cấp thị giác & Thiết kế Dashboard:** Bố cục không gian theo thứ tự ưu tiên nhận thức (Top KPI Cards $\to$ Nến trung tâm $\to$ Ma trận tương quan & Violin Plot song song). Hiện thực hóa cơ chế lọc liên kết **Linked Views (Brush-and-Link)** phân tầng Master - Detail.

### 3.2. Bộ Tứ Trực Quan Hóa Khám Phá Chuyên Nghiệp (300 DPI)
Hệ thống tự động xuất 4 biểu đồ độ phân giải cao tại `reports/figures/`:
1. **Biểu đồ nến kỹ thuật OHLCV & Volume Subplot (`p06_candlestick_vnindex.png`):** Tầng 1 thể hiện nến Nhật, đường xu hướng SMA 20, SMA 50 và dải biến động Bollinger Bands ($20, 2\sigma$); tầng 2 thể hiện cột khối lượng mã hóa màu theo phiên tăng/giảm. Tích hợp công cụ gộp nến Resampling (Daily $\to$ Weekly $\to$ Monthly).
2. **Ma trận tương quan động lăn Heatmap (`p06_rolling_correlation_heatmap.png`):** Ma trận tương quan chéo $5 \times 5$ giữa VN-Index, S&P 500, Dầu WTI, US10Y và DXY qua cửa sổ trượt $W=60$ phiên, hiển thị số liệu 2 chữ số thập phân trên từng ô kèm chữ tự động đảo màu tương phản.
3. **Phân phối lợi suất Violin Plot tích hợp Boxplot nhúng (`p06_return_distribution_violin.png`):** So sánh hình thái biến động qua 4 chu kỳ kinh tế mẫu (Bình thường mới, Đại dịch Covid-19, Thắt chặt tiền tệ 2022-2023, Phục hồi 2024), khắc phục triệt để nhược điểm "giấu rủi ro đuôi" (Fat tails / Leptokurtic) của biểu đồ cột trung bình.
4. **Lọc liên kết Linked Views đối với biến cố vĩ mô (`p06_macro_event_linked_view.png`):** Cơ chế Brush-and-Link đồng bộ giữa biểu đồ toàn cảnh 10 năm (Master Overview) và cửa sổ phóng to $\pm 14$ ngày (Detail Zoom View) đối với cú sốc Covid-19 (03/2020), tự động đo lường Lợi suất tích lũy, Realized Volatility và Max Drawdown.

---

## 4. Hướng Dẫn Vận Hành & Tài Liệu Nghiên Cứu Chi Tiết (Runbook & References)

### 4.1. Lệnh Thực Thi Phân Hệ Market Viz
Bạn có thể chạy thử nghiệm độc lập từng cấu phần hoặc xuất toàn bộ tài nguyên:
```bash
# 1. Chạy demo biểu đồ nến OHLCV & Volume Subplot (Hỗ trợ tham số --asset, --timeframe D/W/M, --show)
python src/06_market_viz/candlestick.py --asset VNINDEX --timeframe D

# 2. Chạy demo ma trận tương quan động Rolling Correlation (Hỗ trợ --window 30/60/90/180)
python src/06_market_viz/correlation.py --window 60

# 3. Chạy demo phân phối lợi suất Violin Plot & Ridgeline KDE
python src/06_market_viz/distribution.py --group-by regime

# 4. Chạy demo lọc liên kết Linked Views phân tích cú sốc vĩ mô
python src/06_market_viz/events_linked.py --event EVT_COVID19_CRASH

# 5. Tự động kết xuất toàn bộ 4 ảnh biểu đồ độ phân giải cao vào reports/figures/
python src/06_market_viz/export_figures.py

# 6. Chạy bộ kiểm thử tự động 26 tests của Phần 6
python -m pytest tests/test_market_viz.py -v
```

### 4.2. Tham Khảo Tài Liệu Chi Tiết
- Script xuất tự động bộ 4 ảnh mẫu 300 DPI: `src/06_market_viz/export_figures.py`.
- Báo cáo chuyên đề độc lập: `BaoCao_TienDo_Market_Viz.tex` và `BaoCao_TienDo_Market_Viz.md`.
- Báo cáo học thuật chung: Chương 6 của `BaoCao.tex` (kèm Bộ 5 câu hỏi vấn đáp cá nhân chuyên sâu).
