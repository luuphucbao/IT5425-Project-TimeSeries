# Kế Hoạch Chi Tiết Các Commit Hoàn Thiện Mảng Chuyên Môn 6 (Phân Tích Thị Giác Tương Tác & Giám Sát Thị Trường Tài Chính – Vĩ Mô)

**Mảng chuyên môn**: Phần 6 — Phân tích Thị giác Tương tác & Giám sát Thị trường Tài chính – Vĩ mô (*Interactive Visual Analytics & Financial Market Monitoring*)  
**Nhân sự phụ trách**: Lưu Phúc Bảo — Nhóm trưởng (Trọng số: 16%)  
**Thư mục trọng tâm**: `src/06_market_viz/`, `tests/test_market_viz.py`, `deliverables/figures/06_market_viz/`, `deliverables/docs/06_p06/`, `deliverables/chapters/06_market_viz.tex`  
**Cơ sở đối chiếu**: Đặc tả kỹ thuật tại `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 636–668) so với hiện trạng repository `IT5425-Project-TimeSeries/`.

---

## 1. Đánh giá Hiện trạng & Khoảng trống Kỹ thuật (Gap Analysis)

### 1.1. Những gì đã có sẵn (Baseline hiện tại)
Qua rà soát mã nguồn hiện tại trong `src/06_market_viz/` và bộ kiểm thử `tests/test_market_viz.py`:
- **Hệ hằng số & Bảng màu chuẩn Colorblind-safe (`src/06_market_viz/constants.py`)**: Đã định nghĩa bảng màu thị trường truyền thống (`#008000` / `#D62728`) và bảng màu thân thiện người mù màu Okabe-Ito (`#0072B2` / `#D55E00`), bảng màu phân kỳ tương quan `CORR_COLORSCALE` (`RdBu`), danh sách ngưỡng tâm lý (`PSYCHOLOGICAL_LEVELS`) và 6 biến cố lịch sử dự phòng (`FALLBACK_EVENTS`).
- **Biểu đồ Nến Tương tác Đa lớp (`src/06_market_viz/candlestick.py`)**: Đã cài đặt các hàm tính toán chỉ báo kỹ thuật (`compute_sma`, `compute_ema`, `compute_bollinger_bands`, `compute_rsi`, `enrich_ohlcv`), phát hiện ngày giao dịch bất thường (`detect_anomalies`), nạp dữ liệu qua `GoldDataLoader` (`load_candlestick_data`) và dựng biểu đồ Plotly 3-panel (Candlestick + Bollinger/MA + Volume + RSI) kèm Range Slider và đánh dấu ngưỡng tâm lý.
- **Ma trận Tương quan Đa tài sản Động (`src/06_market_viz/correlation.py`)**: Đã cài đặt `compute_static_correlation`, `compute_rolling_correlation`, `compute_rolling_pair_series` (cửa sổ 30, 60, 90 ngày), Heatmap tĩnh/động với bảng màu Diverging đối xứng $[-1, +1]$ và biểu đồ đường tương quan trượt có tô vùng Chế độ Đồng pha (*Co-movement*) / Phân kỳ (*Decoupling*).
- **Phân phối Lợi suất & Kiểm chứng Đuôi béo (`src/06_market_viz/distribution.py`)**: Đã cài đặt `compute_distribution_stats` (Skewness, Excess Kurtosis, kiểm định Jarque-Bera, VaR/CVaR 95% & 99%), biểu đồ `build_violin_box_chart`, `build_ridgeline_chart` (Ridge Plot 10 năm theo từng năm), `build_qq_comparison_chart` và bảng tổng hợp thống kê.
- **Liên kết Biến cố Lịch sử & Đa Khung nhìn (`src/06_market_viz/events_linked.py`)**: Đã cài đặt `load_historical_events`, `build_event_annotated_price_chart`, `compute_event_impact` (Pre/Post return, Max Drawdown, Volatility Ratio trước và sau sự kiện), `build_event_window_chart` (chuẩn hóa gốc Base = 100 tại ngày sự kiện $T_0$) và `build_linked_overview_chart`.
- **Module Tích hợp Streamlit & Xuất biểu đồ tĩnh (`src/06_market_viz/market_explorer.py`, `src/06_market_viz/export_figures.py`, `tests/test_market_viz.py`)**: Đã có giao diện 4 tab cho Streamlit, script xuất 4 biểu đồ mẫu vào `deliverables/figures/06_market_viz/` và 16 bài kiểm thử đơn vị trong `tests/test_market_viz.py`.

### 1.2. Các khoảng trống cần hoàn thiện theo `KeHoach_BTL_IT5425_Nhom7.tex`

| Mã Gap | Yêu cầu trong `KeHoach_BTL_IT5425_Nhom7.tex` (dòng 636–668) | Hiện trạng trong Repository | Hành động cần thực hiện |
| :--- | :--- | :--- | :--- |
| **G1** | **Mở rộng danh mục tài sản lên 6 chỉ số ngày (`USDVND`) + Rổ 5 cổ phiếu đầu ngành `VN_BLUECHIPS` (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`)**: Tích hợp hiển thị linh hoạt giữa chỉ số chung `VNINDEX` và 5 cổ phiếu đại diện ngành (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`) từ bảng `fact_vn_bluechips` (dòng 654). | `DEFAULT_ASSETS` và `ASSET_METADATA` trong `constants.py` mới chỉ khai báo 5 tài sản cũ (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`), thiếu `USDVND` và thiếu toàn bộ 5 mã cổ phiếu `VN_BLUECHIPS`. Hàm `load_candlestick_data()` trong `candlestick.py` mới chỉ gọi `loader.get_indicator(key)` (chỉ đọc `fact_timeseries`), chưa hỗ trợ nạp OHLCV của 5 cổ phiếu Bluechips từ bảng `fact_vn_bluechips` qua `loader.get_bluechips()`. | Mở rộng `constants.py` bổ sung `USDVND`, `BLUECHIP_ASSETS = ["VCB", "FPT", "HPG", "VIC", "MWG"]`, `SECTOR_METADATA`, ngưỡng tâm lý cho từng cổ phiếu & tỷ giá, và mở rộng `QUALITATIVE_PALETTE` lên 12 màu chuẩn Okabe-Ito/Tableau. Nâng cấp `load_candlestick_data()` và `get_available_assets()` trong `candlestick.py` để tự động nạp mượt mà cả chỉ số từ `fact_timeseries` lẫn cổ phiếu từ `fact_vn_bluechips`. |
| **G2** | **Thiết kế biểu đồ So sánh Sức mạnh Tương đối & Độ nhạy Ngành (*Sector Relative Performance & Beta Sensitivity*)**: Đối chiếu biến động của 5 ngành trụ cột Việt Nam (`VCB` - Ngân hàng, `FPT` - Công nghệ, `HPG` - Thép & Vật liệu, `VIC` - Bất động sản, `MWG` - Bán lẻ) với `VNINDEX`, tỷ giá `USDVND` và lãi suất `FEDFUNDS` / `VN_RATE` (dòng 655). | `src/06_market_viz/` **chưa có module/hàm nào** khai thác khung nhìn `v_sector_relative_strength` (`loader.get_sector_relative_strength()`) và `fact_vn_bluechips` để phân tích sức mạnh tương đối ngành và hệ số nhạy cảm Beta theo tỷ giá / lãi suất. | Xây dựng module mới `src/06_market_viz/sector_performance.py` cung cấp: (1) `load_sector_data()` nạp dữ liệu từ `fact_vn_bluechips` và `v_sector_relative_strength`; (2) `build_sector_relative_strength_chart()` vẽ đường Sức mạnh Tương đối chuẩn hóa gốc 100 (*Rebased = 100*) và *Excess Return vs VN-Index* kèm **Direct Labeling** ở điểm cuối; (3) `compute_sector_macro_betas()` & `build_sector_beta_heatmap()` ước lượng và trực quan hóa độ nhạy cảm Beta của 5 ngành đối với thị trường (`VNINDEX`), tỷ giá (`USDVND`), lãi suất Mỹ (`FEDFUNDS` / `US10Y`) và lãi suất Việt Nam (`VN_RATE`). |
| **G3** | **Ma trận Tương quan Đa tài sản Động tính toán nghiêm ngặt trên tập ngày giao dịch thực tế của HOSE (`is_trading_day = True`)**: Triệt tiêu chuỗi ngày có lợi suất $0.0$ giả tạo trong các kỳ nghỉ Tết Nguyên Đán khi tính tương quan chéo (dòng 656). | Trong `src/06_market_viz/correlation.py` (dòng 105), hàm `load_aligned_returns()` đang gọi `loader.get_aligned_returns(..., freq="D")` mà **không truyền `only_vn_trading_days=True`** (mặc định là `False`), khiến các ngày nghỉ Tết Nguyên Đán của Việt Nam (nơi `VNINDEX` có log-return $= 0.0$ do `ffill` giá đóng cửa) bị đưa vào phép tính tương quan, làm méo hệ số tương quan thực tế. | Nâng cấp `load_aligned_returns()` trong `correlation.py` bổ sung tham số `only_vn_trading_days: bool = True` (mặc định bật `True` theo đúng quy ước Phần 2 & Phần 6) và truyền trực tiếp xuống `loader.get_aligned_returns(..., only_vn_trading_days=only_vn_trading_days)`. Hỗ trợ tính tương quan mở rộng giữa 6 chỉ số ngày (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`) và rổ 5 cổ phiếu `VN_BLUECHIPS`. |
| **G4** | **Triệt tiêu 14 cảnh báo `DeprecationWarning` của NumPy/Pandas `Timedelta` & Mở rộng Linked-View Filtering cho cổ phiếu Bluechips + tỷ giá `USDVND`**: Liên kết trực tiếp bảng `dim_historical_events` với khung nhìn lợi suất và thanh khoản của cả chỉ số lẫn rổ cổ phiếu đầu ngành trong cửa sổ $[T - k, T + k]$ (dòng 657). | Khi chạy `pytest`, `events_linked.py` và `market_explorer.py` phát sinh **14 cảnh báo `DeprecationWarning: The 'generic' unit for NumPy timedelta is deprecated`** do cộng/trừ `pd.Timedelta(days=...)` với đối tượng ngày chưa chuẩn hóa `pd.Timestamp`. Đồng thời `events_linked.py` chưa có hàm nạp kết hợp giữa chỉ số (`fact_timeseries`) và rổ cổ phiếu ngành (`fact_vn_bluechips`) trong cùng một cửa sổ sự kiện. | Chuẩn hóa toàn bộ phép toán thời gian trong `events_linked.py` và `market_explorer.py` bằng `pd.Timestamp(evt_date)` và `pd.to_datetime(...)` để triệt tiêu 100% cảnh báo `DeprecationWarning`. Bổ sung hàm `load_multi_asset_prices()` trong `events_linked.py` cho phép so sánh đồng thời phản ứng của `VNINDEX`, `USDVND`, `SP500` và 5 cổ phiếu `VN_BLUECHIPS` trong cửa sổ sự kiện $[T - k, T + k]$. |
| **G5** | **Nâng cấp `market_explorer.py` lên 5 Tab tương tác & Hỗ trợ chọn toàn bộ 11 tài sản (6 chỉ số Ngày + 5 cổ phiếu Bluechips)**: Tích hợp đầy đủ vào kiến trúc Multi-page Streamlit thông qua giao diện hàm chuẩn hóa (dòng 658–664). | `market_explorer.py` hiện tại mới có 4 tab, chưa có Tab **Sức mạnh Tương đối & Độ nhạy Ngành (VN Bluechips)**, chưa có nút bật/tắt lọc ngày giao dịch HOSE (`only_vn_trading_days`) trên giao diện tương quan, và chưa hỗ trợ chọn 5 cổ phiếu `VCB`, `FPT`, `HPG`, `VIC`, `MWG` trong bộ chọn tài sản. | Nâng cấp `src/06_market_viz/market_explorer.py` và `src/06_market_viz/__init__.py`: mở rộng danh sách chọn tài sản lên 11 mã (6 chỉ số + 5 Bluechips), bổ sung Tab 2 *"🏢 Sức mạnh Ngành & Độ nhạy Beta (VN Bluechips)"*, và tích hợp tuỳ chọn lọc ngày giao dịch HOSE (`is_trading_day_vn = True`). |
| **G6** | **Xuất trọn bộ 6 biểu đồ mẫu chất lượng xuất bản (`deliverables/figures/06_market_viz/`) & Mở rộng bộ kiểm thử `tests/test_market_viz.py`**: Đảm bảo độ phân giải cao cho báo cáo LaTeX và kiểm thử tự động toàn diện (dòng 662–667). | `export_figures.py` mới chỉ xuất 4 ảnh, thiếu ảnh **So sánh Sức mạnh Tương đối 5 Ngành & Độ nhạy Beta Vĩ mô** (`p06_sector_relative_beta.png`) và ảnh **Ridge Plot Phân phối Lợi suất 10 Năm** (`p06_return_ridgeline_10y.png`). | Cập nhật `src/06_market_viz/export_figures.py` để xuất đầy đủ 6 biểu đồ tĩnh vào `deliverables/figures/06_market_viz/`. Mở rộng `tests/test_market_viz.py` kiểm thử nạp OHLCV cho 5 mã Bluechips, lọc `only_vn_trading_days=True`, tính toán Beta nhạy cảm tỷ giá/lãi suất và đảm bảo 0 cảnh báo `DeprecationWarning`. |
| **G7** | **Tài liệu bàn giao P06 (`deliverables/docs/06_p06/README.md`) & Chương 6 Báo cáo LaTeX (`deliverables/chapters/06_market_viz.tex`)**: Tài liệu hóa các nguyên lý thiết kế thị giác (Tufte's Data-Ink Ratio, Munzner's Visual Encoding, Okabe-Ito Colorblind-safe) và phân tích định lượng (dòng 640–667). | Chưa có tệp `deliverables/docs/06_p06/README.md` và chưa có chương báo cáo `deliverables/chapters/06_market_viz.tex` được nhúng vào `deliverables/report/BaoCao.tex`. | Soạn thảo `deliverables/docs/06_p06/README.md` và viết hoàn chỉnh chương 6 `deliverables/chapters/06_market_viz.tex` nhúng các biểu đồ từ `deliverables/figures/06_market_viz/`, cập nhật `deliverables/report/BaoCao.tex` và kiểm tra biên dịch `pdflatex`. |

---

## 2. Lộ trình các Commit Nguyên tử (Atomic Commits Plan)

Toàn bộ công việc hoàn thiện Mảng chuyên môn 6 được chia thành **6 commits nguyên tử (atomic commits)** theo đúng quy ước **Conventional Commits (tiếng Việt không dấu)**:

```
Commit 1: feat(p06-config)      --> Mở rộng constants.py và candlestick.py hỗ trợ USDVND và rổ 5 cổ phiếu VN_BLUECHIPS
Commit 2: feat(p06-sector)      --> Xây dựng module sector_performance.py phân tích Sức mạnh Tương đối Ngành và Độ nhạy Beta Vĩ mô
Commit 3: fix(p06-corr-events)  --> Chuẩn hóa lọc ngày giao dịch HOSE trong correlation.py và triệt tiêu DeprecationWarning trong events_linked.py
Commit 4: feat(p06-explorer)    --> Nâng cấp market_explorer.py lên 5 Tab tương tác và xuất trọn bộ 6 biểu đồ mẫu trong export_figures.py
Commit 5: test(p06-viz)         --> Mở rộng bộ kiểm thử tự động tests/test_market_viz.py bao phủ toàn bộ 5 trụ cột thị giác
Commit 6: docs(p06-report)      --> Hoàn thiện tài liệu bàn giao deliverables/docs/06_p06/README.md và chương 6 báo cáo LaTeX
```

---

## 3. Đặc tả Chi tiết Từng Commit

### Commit 1: Mở rộng `constants.py` và `candlestick.py` hỗ trợ `USDVND` và rổ 5 cổ phiếu `VN_BLUECHIPS`

- **Commit message**:
  ```text
  feat(p06-config): mo rong danh muc tai san ho tro USDVND va 5 co phieu dau nganh VN_BLUECHIPS
  ```
- **Các tệp thay đổi**:
  - `src/06_market_viz/constants.py` *(chỉnh sửa)*
  - `src/06_market_viz/candlestick.py` *(chỉnh sửa)*
- **Nội dung công việc chi tiết**:
  1. **Mở rộng `src/06_market_viz/constants.py`**:
     - Cập nhật `DEFAULT_ASSETS` bao gồm đầy đủ 6 chỉ số thị trường hàng ngày: `["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]`.
     - Khai báo hằng số `BLUECHIP_ASSETS: List[str] = ["VCB", "FPT", "HPG", "VIC", "MWG"]` và `ALL_DAILY_ASSETS: List[str] = DEFAULT_ASSETS + BLUECHIP_ASSETS`.
     - Bổ sung metadata chi tiết cho `USDVND` và 5 cổ phiếu đầu ngành vào `ASSET_METADATA` (bao gồm `name_vi`, `name_en`, `unit`, `sector_vi`, `sector_en`, `source_table`: `"fact_timeseries"` hoặc `"fact_vn_bluechips"`).
     - Mở rộng `PSYCHOLOGICAL_LEVELS` bổ sung ngưỡng tâm lý cho `USDVND` (`24000`, `25000`, `25500`) và 5 cổ phiếu (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`).
     - Mở rộng `QUALITATIVE_PALETTE` từ 5 màu lên 12 màu chuẩn Okabe-Ito & Tableau 10 để vẽ đa chuỗi không trùng màu.
  2. **Nâng cấp `src/06_market_viz/candlestick.py`**:
     - Cập nhật `load_candlestick_data(indicator_key, start_date, end_date, db_path)`:
       - Nếu `indicator_key` thuộc `BLUECHIP_ASSETS` (hoặc có `source_table == "fact_vn_bluechips"`), tự động truy vấn từ bảng `fact_vn_bluechips` qua `loader.get_bluechips(tickers=[indicator_key], start_date=start_date, end_date=end_date)` và chuẩn hóa các cột `date`, `open`, `high`, `low`, `close`, `volume`, `log_return`.
       - Nếu `indicator_key` thuộc `fact_timeseries`, giữ nguyên luồng `loader.get_indicator(...)`.
     - Cập nhật `get_available_assets(db_path)` trả về đầy đủ các chỉ số hàng ngày trong `fact_timeseries` cùng 5 mã cổ phiếu trong `fact_vn_bluechips`.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - `load_candlestick_data("FPT")` và `load_candlestick_data("USDVND")` trả về DataFrame đầy đủ các cột OHLCV + chỉ báo kỹ thuật (`sma_20`, `bb_upper`, `rsi`, `is_anomaly`) và vẽ biểu đồ `build_candlestick_chart` thành công.

---

### Commit 2: Xây dựng module `sector_performance.py` phân tích Sức mạnh Tương đối Ngành và Độ nhạy Beta Vĩ mô

- **Commit message**:
  ```text
  feat(p06-sector): xay dung module sector_performance phan tich suc manh tuong doi 5 nganh va do nhay Beta vi mo
  ```
- **Các tệp thay đổi**:
  - `src/06_market_viz/sector_performance.py` *(tạo mới)*
- **Nội dung công việc chi tiết**:
  1. **Nạp và chuẩn hóa dữ liệu ngành (`load_sector_data`)**:
     - Tận dụng `GoldDataLoader.get_sector_relative_strength()` và `GoldDataLoader.get_bluechips()` để lấy chuỗi giá đóng cửa, lợi suất logarit, khối lượng giao dịch, chỉ số sức mạnh tương đối chuẩn hóa gốc 100 (`rebased_100` / `vnindex_rebased_100`) và lợi suất vượt trội (`excess_return_vs_vni`) của 5 cổ phiếu đại diện 5 ngành trụ cột Việt Nam (`VCB` - Ngân hàng, `FPT` - Công nghệ, `HPG` - Thép & Vật liệu, `VIC` - Bất động sản, `MWG` - Bán lẻ).
  2. **Biểu đồ So sánh Sức mạnh Tương đối Ngành (`build_sector_relative_strength_chart`)**:
     - Thiết kế biểu đồ tương tác 2 chế độ hiển thị:
       - **Chế độ 1 (`rebased_100`)**: Đường tăng trưởng chuẩn hóa gốc $\text{Base} = 100$ tại ngày đầu kỳ của 5 cổ phiếu ngành so với đường chuẩn `VN-Index` (vẽ nét đứt đậm).
       - **Chế độ 2 (`excess_cum_pct`)**: Lợi suất vượt trội tích lũy (*Cumulative Relative Outperformance vs VN-Index*, tính bằng $\%$) của từng ngành so với thị trường chung.
     - Áp dụng **Direct Labeling** (ghi nhãn trực tiếp tên mã + ngành + mức tăng trưởng $\%$ ngay tại điểm cuối bên phải mỗi đường) theo nguyên lý Edward Tufte để giảm tải nhận thức thị giác.
  3. **Tính toán & Trực quan hóa Độ nhạy Beta Ngành với Tỷ giá và Lãi suất (`compute_sector_macro_betas`, `build_sector_beta_chart`)**:
     - Ước lượng ma trận độ nhạy cảm của 5 ngành đối với 4 nhân tố thị trường & vĩ mô:
       - **Market Beta ($\beta_{\text{VNI}}$)**: Độ nhạy lợi suất ngày của cổ phiếu ngành theo lợi suất `VNINDEX` trên tập ngày giao dịch thực tế của HOSE.
       - **FX Sensitivity ($\beta_{\text{USDVND}}$)**: Độ nhạy lợi suất của cổ phiếu ngành đối với biến động tỷ giá `USDVND` (quy đổi phần trăm thay đổi lợi suất ngành khi tỷ giá tăng $1\%$).
       - **US Rate Sensitivity ($\beta_{\text{FEDFUNDS}}$ / $\beta_{\text{US10Y}}$)** và **VN Rate Sensitivity ($\beta_{\text{VN\_RATE}}$)**: Độ nhạy lợi suất tháng của từng ngành đối với thay đổi lãi suất điều hành Mỹ (`FEDFUNDS`), lợi suất trái phiếu Mỹ (`US10Y`) và lãi suất tái cấp vốn Việt Nam (`VN_RATE`).
     - Xây dựng biểu đồ kết hợp `build_sector_beta_chart()` gồm:
       - Panel trái: Heatmap phân kỳ chuẩn hóa thể hiện Ma trận Độ nhạy Beta & Tương quan Vĩ mô của 5 ngành trụ cột.
       - Panel phải: Biểu đồ cột ngang phân nhóm (*Grouped Horizontal Bar Chart*) so sánh trực diện $\beta_{\text{VNI}}$ (Beta thị trường) và độ nhạy tỷ giá $\beta_{\text{USDVND}}$ của 5 ngành.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Các hàm `load_sector_data()`, `compute_sector_macro_betas()`, `build_sector_relative_strength_chart()`, `build_sector_beta_chart()` chạy hoàn toàn tự động trên `financial_macro.duckdb`, trả về DataFrame và `go.Figure` hợp lệ.

---

### Commit 3: Chuẩn hóa lọc ngày giao dịch HOSE trong `correlation.py` và triệt tiêu `DeprecationWarning` trong `events_linked.py`

- **Commit message**:
  ```text
  fix(p06-corr-events): bat che do loc ngay giao dich HOSE khi tinh tuong quan va triet tieu DeprecationWarning Timedelta
  ```
- **Các tệp thay đổi**:
  - `src/06_market_viz/correlation.py` *(chỉnh sửa)*
  - `src/06_market_viz/events_linked.py` *(chỉnh sửa)*
- **Nội dung công việc chi tiết**:
  1. **Lọc nghiêm ngặt ngày giao dịch thực tế của HOSE trong `src/06_market_viz/correlation.py`**:
     - Cập nhật `load_aligned_returns(indicators, start_date, end_date, db_path, only_vn_trading_days=True, include_bluechips=False)`:
       - Mặc định truyền `only_vn_trading_days=True` vào `loader.get_aligned_returns(...)` để loại bỏ hoàn toàn các ngày nghỉ lễ / Tết Nguyên Đán của Việt Nam (nơi `VNINDEX_log_return = 0.0` giả tạo do `ffill`).
       - Hỗ trợ tuỳ chọn kết hợp thêm lợi suất của các mã cổ phiếu trong `fact_vn_bluechips` khi người dùng chọn phân tích tương quan liên ngành – liên thị trường.
  2. **Triệt tiêu 100% cảnh báo `DeprecationWarning` và mở rộng `src/06_market_viz/events_linked.py`**:
     - Chuẩn hóa toàn bộ cột `date` về `pd.to_datetime(df["date"]).dt.tz_localize(None)` và ép kiểu `evt_dt = pd.Timestamp(event_date)` trước mọi phép cộng/trừ `pd.Timedelta(days=window_days)` tại các hàm `compute_event_impact`, `build_event_window_chart`, `build_linked_overview_chart`.
     - Bổ sung hàm `load_multi_asset_prices(indicators, start_date, end_date, db_path)` trong `events_linked.py` hỗ trợ nạp đồng thời chuỗi giá đóng cửa và khối lượng của cả chỉ số (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`) lẫn 5 cổ phiếu đầu ngành (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`) để phân tích cú sốc sự kiện $[T - k, T + k]$.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `pytest` trên toàn bộ các hàm của `correlation.py` và `events_linked.py` đạt **0 cảnh báo `DeprecationWarning`**.
  - Ma trận tương quan trả về từ `load_aligned_returns(only_vn_trading_days=True)` chỉ chứa các ngày giao dịch thực tế của HOSE (không còn ngày Tết Nguyên Đán có lợi suất `VNINDEX = 0.0` giả tạo).

---

### Commit 4: Nâng cấp `market_explorer.py` lên 5 Tab tương tác và xuất trọn bộ 6 biểu đồ mẫu trong `export_figures.py`

- **Commit message**:
  ```text
  feat(p06-explorer): tich hop tab Suc manh Nganh vao market_explorer va xuat tron bo 6 bieu do mau P06
  ```
- **Các tệp thay đổi**:
  - `src/06_market_viz/__init__.py` *(chỉnh sửa)*
  - `src/06_market_viz/market_explorer.py` *(chỉnh sửa)*
  - `src/06_market_viz/export_figures.py` *(chỉnh sửa)*
- **Nội dung công việc chi tiết**:
  1. **Cập nhật `src/06_market_viz/__init__.py` & `src/06_market_viz/market_explorer.py`**:
     - Export các hàm mới từ `sector_performance.py` trong `__init__.py`.
     - Chuẩn hóa phép tính ngày bắt đầu mặc định trong `market_explorer.py` (`pd.Timestamp(max_date) - pd.Timedelta(...)`) để không phát sinh `DeprecationWarning`.
     - Mở rộng giao diện `render_market_explorer()` từ 4 tab lên **5 tab chuyên sâu**:
       1. `🕯️ Nến & Kỹ thuật (OHLCV)` — Cho phép chọn bất kỳ tài sản nào trong 6 chỉ số ngày hoặc 5 cổ phiếu Bluechips (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`).
       2. `🏢 Sức mạnh Ngành & Beta Vĩ mô` — Biểu đồ Sức mạnh Tương đối 5 ngành trụ cột Việt Nam (*Rebased = 100* / *Excess Return vs VN-Index*) và Ma trận Độ nhạy Beta đối với `VNINDEX`, tỷ giá `USDVND` & lãi suất `FEDFUNDS`/`VN_RATE`.
       3. `🔥 Tương quan Động` — Bổ sung checkbox *"Chỉ tính trên ngày giao dịch thực tế của HOSE (loại bỏ kỳ nghỉ Tết)"* (mặc định bật `True`).
       4. `📊 Phân phối & Đuôi béo` — Violin/Box Plot, Ridge Plot 10 năm, QQ-Plot và bảng kiểm định Jarque-Bera / VaR / CVaR.
       5. `⚡ Sự kiện Lịch sử & Đa Khung nhìn` — Phân tích cửa sổ sự kiện $[T - k, T + k]$ kết hợp cả chỉ số vĩ mô và cổ phiếu ngành.
  2. **Nâng cấp `src/06_market_viz/export_figures.py` xuất 6 biểu đồ mẫu độ phân giải cao**:
     - `p06_candlestick_vnindex.png`: Biểu đồ Nến đa lớp VN-Index (Candlestick + Bollinger Bands + SMA20/EMA50 + Volume + RSI + Ngưỡng tâm lý 1.200 & 1.500).
     - `p06_sector_relative_beta.png`: Biểu đồ kết hợp Sức mạnh Tương đối 5 ngành trụ cột Việt Nam (`VCB`, `FPT`, `HPG`, `VIC`, `MWG` vs `VN-Index`) và Độ nhạy Beta theo Tỷ giá `USDVND` & Lãi suất.
     - `p06_correlation_heatmap.png`: Ma trận Tương quan Đa tài sản (6 chỉ số ngày tính nghiêm ngặt trên tập ngày giao dịch thực tế HOSE) kèm chuỗi tương quan trượt 30/60/90 ngày.
     - `p06_return_distributions.png`: Biểu đồ Violin + Box Plot + QQ-Plot kiểm chứng bản chất Đuôi béo (*Fat-tails / Leptokurtic*) của lợi suất tài chính.
     - `p06_return_ridgeline_10y.png`: Biểu đồ Đồi (*Ridge Plot*) tiến hóa phân phối lợi suất VN-Index qua từng năm giai đoạn 2015–2025.
     - `p06_event_window_covid.png`: Biểu đồ Cửa sổ Sự kiện (*Event Window Base=100*) phản ứng đồng thời của các chỉ số và ngành trụ cột quanh cú sốc COVID-19 (11/03/2020).
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `py -3.12 src/06_market_viz/export_figures.py` sinh đầy đủ 6 tệp PNG sắc nét trong `deliverables/figures/06_market_viz/`.

---

### Commit 5: Mở rộng bộ kiểm thử tự động `tests/test_market_viz.py` bao phủ toàn bộ 5 trụ cột thị giác

- **Commit message**:
  ```text
  test(p06-viz): mo rong bo kiem thu test_market_viz bao phu bluechips, sector beta va loc ngay HOSE
  ```
- **Các tệp thay đổi**:
  - `tests/test_market_viz.py` *(chỉnh sửa)*
- **Nội dung công việc chi tiết**:
  1. Giữ nguyên và củng cố 16 bài kiểm thử hiện có, đồng thời bổ sung các bài kiểm thử mới (nâng tổng số lên **$\ge 22$ unit & integration tests**):
     - `test_load_candlestick_bluechip_and_usdvnd`: Kiểm tra nạp dữ liệu OHLCV và tính chỉ báo kỹ thuật cho cổ phiếu `FPT`, `VCB` (từ `fact_vn_bluechips`) và tỷ giá `USDVND` (từ `fact_timeseries`).
     - `test_sector_relative_strength_and_direct_labels`: Kiểm tra `load_sector_data()` và `build_sector_relative_strength_chart()` cho đủ 5 cổ phiếu `VCB`, `FPT`, `HPG`, `VIC`, `MWG`.
     - `test_sector_macro_betas_computation`: Kiểm tra `compute_sector_macro_betas()` tính toán chính xác $\beta_{\text{VNI}}$, $\beta_{\text{USDVND}}$, độ nhạy lãi suất và `build_sector_beta_chart()` tạo biểu đồ hợp lệ.
     - `test_correlation_only_vn_trading_days`: Kiểm chứng `load_aligned_returns(only_vn_trading_days=True)` loại bỏ các ngày không giao dịch của HOSE (số dòng ít hơn `only_vn_trading_days=False` và không chứa chuỗi ngày Tết giả tạo).
     - `test_no_timedelta_deprecation_warnings`: Kiểm tra việc gọi `compute_event_impact`, `build_event_window_chart`, `build_linked_overview_chart` không phát sinh bất kỳ `DeprecationWarning` nào của NumPy/Pandas.
     - `test_export_all_six_p06_figures`: Kiểm chứng cả 6 biểu đồ PNG trong `deliverables/figures/06_market_viz/` tồn tại và có dung lượng hợp lệ ($> 30\text{ KB}$).
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - Chạy `py -3.12 -m pytest tests/test_market_viz.py -v` đạt **100% PASSED** và **0 DeprecationWarning**.
  - Chạy toàn bộ test suite dự án `py -3.12 -m pytest -v` đạt **100% PASSED**.

---

### Commit 6: Hoàn thiện tài liệu bàn giao `deliverables/docs/06_p06/README.md` và chương 6 báo cáo LaTeX

- **Commit message**:
  ```text
  docs(p06-report): hoan thien tai lieu ban giao P06 va chuong 6 bao cao LaTeX phan tich thi giac tuong tac
  ```
- **Các tệp thay đổi**:
  - `deliverables/docs/06_p06/README.md` *(tạo mới)*
  - `deliverables/chapters/06_market_viz.tex` *(tạo mới)*
  - `deliverables/report/BaoCao.tex` *(chỉnh sửa — nhúng `\input{../chapters/06_market_viz.tex}`)*
- **Nội dung công việc chi tiết**:
  1. **Tài liệu bàn giao `deliverables/docs/06_p06/README.md`**:
     - Trình bày rõ kiến trúc module `src/06_market_viz/`, các nguyên lý thiết kế thị giác dữ liệu (Tufte's Data-Ink Ratio, Munzner's Visual Encoding, Okabe-Ito Colorblind-safe Palette), đặc tả 5 trụ cột biểu đồ, kết quả định lượng nổi bật (thống kê Fat-tails Jarque-Bera, VaR/CVaR, độ nhạy Beta 5 ngành, tác động 13 sự kiện lịch sử) và hướng dẫn tích hợp cho Phần 7 (Streamlit Dashboard).
  2. **Chương 6 Báo cáo LaTeX (`deliverables/chapters/06_market_viz.tex`)**:
     - Viết hoàn chỉnh Chương 6 cho báo cáo học thuật bằng tiếng Việt chuẩn mực, nhúng 6 biểu đồ từ `deliverables/figures/06_market_viz/` và các bảng số liệu thực nghiệm trích xuất từ `financial_macro.duckdb`.
     - Kiểm tra biên dịch `pdflatex` đảm bảo 0 lỗi LaTeX và 0 cảnh báo `Overfull \hbox`.
- **Tiêu chí nghiệm thu (Acceptance Criteria)**:
  - `BaoCao.pdf` biên dịch thành công, hiển thị sắc nét toàn bộ hình ảnh và bảng biểu của Chương 6.

---

## 4. Bảng Tổng Hợp Lộ Trình Thực Thi Nhanh

| STT | Commit Message | Tệp tác động chính | Lệnh kiểm tra nhanh |
| :-: | :--- | :--- | :--- |
| **1** | `feat(p06-config): mo rong danh muc tai san ho tro USDVND va 5 co phieu dau nganh VN_BLUECHIPS` | `src/06_market_viz/constants.py`, `src/06_market_viz/candlestick.py` | `py -3.12 -m pytest tests/test_market_viz.py -k "candlestick"` |
| **2** | `feat(p06-sector): xay dung module sector_performance phan tich suc manh tuong doi 5 nganh va do nhay Beta vi mo` | `src/06_market_viz/sector_performance.py` | `py -3.12 -c "import sys; sys.path.insert(0, 'src/06_market_viz'); import sector_performance"` |
| **3** | `fix(p06-corr-events): bat che do loc ngay giao dich HOSE khi tinh tuong quan va triet tieu DeprecationWarning Timedelta` | `src/06_market_viz/correlation.py`, `src/06_market_viz/events_linked.py` | `py -3.12 -m pytest tests/test_market_viz.py -W error::DeprecationWarning` |
| **4** | `feat(p06-explorer): tich hop tab Suc manh Nganh vao market_explorer va xuat tron bo 6 bieu do mau P06` | `src/06_market_viz/__init__.py`, `src/06_market_viz/market_explorer.py`, `src/06_market_viz/export_figures.py` | `py -3.12 src/06_market_viz/export_figures.py` |
| **5** | `test(p06-viz): mo rong bo kiem thu test_market_viz bao phu bluechips, sector beta va loc ngay HOSE` | `tests/test_market_viz.py` | `py -3.12 -m pytest tests/test_market_viz.py -v` |
| **6** | `docs(p06-report): hoan thien tai lieu ban giao P06 va chuong 6 bao cao LaTeX phan tich thi giac tuong tac` | `deliverables/docs/06_p06/README.md`, `deliverables/chapters/06_market_viz.tex`, `deliverables/report/BaoCao.tex` | Biên dịch `pdflatex -interaction=nonstopmode BaoCao.tex` |
