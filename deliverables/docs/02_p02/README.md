# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P02

> **Chuyên đề:** Quản Trị Dữ Liệu, Hợp Đồng Dữ Liệu Pandera (DAMA-DMBOK), Speed Layer Quarantine & Bộ Lọc Ngoại Lai Động Rolling Hampel  
> **Phụ trách:** Nguyễn Thành Long (MSSV: 20235142)  
> **Trạng thái:** ✅ Đã đồng bộ hoàn chỉnh (`11/11` targets VALIDATED, `11 hàm / 16 ca` pytest tham số hóa)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Hệ thống Hợp đồng Dữ liệu Pandera (`src/02_data_governance/schemas.py` — 7 Batch Schemas + Speed Layer Gate):**
  * `MarketSeriesCleanSchema`: Ràng buộc giá dương (`P_t > 0`), không trùng lặp ngày, timestamp đơn điệu tăng và `log_return ∈ [-8.0, 8.0]` (bao quát cắt sàn WTI `+0.01 USD`).
  * `AlignedMarketDailySchema`: Ràng buộc `0.00% Null` trên 6 chuỗi (`VNINDEX`, `SP500`, `OIL_WTI`, `US10Y`, `DXY`, `USDVND`), bắt buộc có cờ `is_trading_day_vn` & `is_trading_day_us`, bước nhảy tối đa `≤ 10` ngày (thực tế max gap = 3 ngày).
  * `MacroMonthlySchema`: Đủ 120 tháng quan sát (2015–2024), 5 biến vĩ mô gốc (`cpi`, `fedfunds`, `indpro`, `vn_cpi`, `vn_rate`) `nullable=False`, 7 biến phái sinh có độ trễ `nullable=True`.
  * `FactTimeseriesSchema`: Kiểm định toàn vẹn `15,762` dòng bảng Fact (11 chỉ số, có `outlier_flag`) theo chuẩn `strict=True`.
  * `BluechipsSchema` (`BluechipsSilverSchema` / `BluechipsGoldSchema`): Điều phối đa hình `strict=True` cho `12,911` dòng của 5 mã (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`), khóa `high ≥ low` và `volume ≥ 0`.
  * `DecompositionSchema`: Kiểm định toàn vẹn `15,762` dòng phân rã Robust STL (`reconstruction_error ≤ 1e-10`).
  * `ChowTestSchema`: Kiểm định `28` dòng kết quả Chow Test (`f_stat ≥ 0`, `p_value ∈ [0.0, 1.0]`).
  * `SpeedIndicatorDeltaSchema`, `SpeedBluechipDeltaSchema` & `validate_speed_delta`: Cổng kiểm toán đường nhanh cho Speed Layer (2025–2026), tự động tách cách ly (**Quarantine**) bản ghi lỗi trước khi ghi vào `financial_macro_live.duckdb`.
- **Chứng nhận Nghiệm thu Chất lượng (Data Health Certificate):**
  * `deliverables/docs/02_p02/data_health_report.json` (tích hợp Tab 5 Dashboard) & `deliverables/docs/02_p02/data_health_report.md` xác nhận **`STATUS: VALIDATED`** (`11/11` targets PASSED, `0.00%` Null, `0` khóa ngoại mồ côi).
- **Bộ 6 Biểu đồ Sức khỏe Dữ liệu (300 DPI) tại `deliverables/figures/02_data_governance/`:**
  * `missing_matrix.png`: Minh chứng hiệu quả lấp đầy của Forward-fill trên 6 chuỗi thị trường.
  * `return_distribution_yearly.png`: Phân phối lợi suất Fat-tailed của VN-Index và S&P 500 qua các năm (2015–2024).
  * `hampel_oil_wti.png`, `hampel_vnindex.png`, `hampel_sp500.png`, `hampel_usdvnd.png`: Dải băng trượt Hampel Bounds (`±3 MAD`).
- **Từ điển dữ liệu & Báo cáo chuyên sâu:** `src/02_data_governance/data_dictionary.md`, `deliverables/docs/02_p02/data_structure_report.tex` (`.pdf`), `deliverables/chapters/02_data_governance.tex`.
- **Bộ kiểm thử tự động:** `tests/test_data_governance.py` (11 hàm kiểm thử / 16 ca thực thi tham số hóa).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

Kiểm tra tính hợp lệ của DataFrame trước khi huấn luyện mô hình hoặc nạp vào Speed Layer:

```python
import sys
sys.path.insert(0, "src/02_data_governance")
sys.path.insert(0, "src/01_data_engineering")

from schemas import FactTimeseriesSchema, BluechipsSchema, DecompositionSchema, validate_speed_delta
from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Đọc dữ liệu từ Lakehouse
    df_decomp = loader.get_decomposition_series("VNINDEX")

    # 2. Xác thực hợp đồng dữ liệu Pandera
    DecompositionSchema.validate(df_decomp, lazy=True)
    print("✅ Bảng fact_decomposition hoàn toàn hợp lệ theo hợp đồng dữ liệu!")
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Kiến Trúc Hợp Đồng Dữ Liệu (24+ Quy Tắc Pandera Schema Contracts)
Phân hệ xây dựng 7 hợp đồng Batch `strict=True` và 2 schema Speed Layer theo chuẩn DAMA-DMBOK 6 chiều:
1. `MarketSeriesCleanSchema`: Ràng buộc giá dương (`P_t > 0`), không trùng lặp ngày, trục thời gian tăng đơn điệu và biên độ lợi suất thực tế.
2. `AlignedMarketDailySchema`: Ràng buộc `0.00%` Null trên 6 chuỗi sau Forward-fill, cờ `is_trading_day_vn` / `is_trading_day_us` và bước nhảy thời gian tối đa `≤ 10` ngày.
3. `MacroMonthlySchema`: Đủ 120 tháng quan sát (2015–2024), 5 biến vĩ mô gốc không Null và ràng buộc biên độ 7 biến phái sinh.
4. `FactTimeseriesSchema`: Toàn vẹn khóa ngoại Star Schema cho `15,762` bản ghi (11 chỉ số), có `outlier_flag` và các trường bàn giao Phần 3–5 (`log_value`, `diff_value`, `stationary_value` đặt `nullable=True`).
5. `BluechipsSchema`: Kiểm định OHLC, volume và lợi suất cho `12,911` dòng cổ phiếu trụ cột (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`) ở cả Silver và Gold.
6. `DecompositionSchema` & `ChowTestSchema`: Ràng buộc kiểm định sai số tái dựng Robust STL (`≤ 1e-10`), thống kê `f_stat ≥ 0` và `p_value ∈ [0.0, 1.0]`.
7. `validate_speed_delta`: Cổng đường nhanh Speed Layer 2025–2026 tự động tách cách ly (**Quarantine**) bản ghi lỗi theo `failure_cases["index"]`.

### 3.2. Phát Hiện Ngoại Lai Động Qua Rolling Hampel Filter (Robust Statistics)
* **Giải quyết bài toán:** Z-score `3σ` cổ điển bị hiệu ứng Masking / Swamping (`Breakdown Point = 0%`) khi gặp cú sốc lớn. Phân hệ triển khai **Rolling Hampel Filter** dựa trên Rolling Median và Rolling MAD (`× 1.4826`), đạt **Breakdown Point 50%**.
* **Hợp đồng cắt sàn WTI & Triết lý quản trị:** Không xóa bỏ điểm ngoại lai thật mà phân loại nguyên nhân (`classify_anomaly_reason`) và gắn cờ `OutlierFlag = 1`. Tại phiên giá dầu WTI âm ngày `20/04/2020`, dữ liệu được cắt sàn dương kỹ thuật `+0.01 USD` và bật `outlier_flag = True` để bảo toàn phép tính `ln(P_t)` và phục vụ kiểm định Chow Test (Phần 4) / mô hình VAR (Phần 5).
* **Mở rộng Bluechips:** Hàm `audit_bluechips_outliers()` quét ngoại lai riêng từng mã trong rổ 5 cổ phiếu Bluechips.

### 3.3. Bộ 6 Biểu Đồ Sức Khỏe Dữ Liệu (Data Health Visualizations)
Tự động xuất 6 biểu đồ chất lượng cao (300 DPI) tại `deliverables/figures/02_data_governance/`:
1. **Heatmap ma trận khuyết thiếu (`missing_matrix.png`):** Minh chứng lệch pha lịch HOSE/NYSE/FX trên 6 chuỗi và hiệu quả lấp đầy của Forward-fill (`0.00% Null`).
2. **Violin & Boxplot phân phối lợi suất (`return_distribution_yearly.png`):** Kiểm chứng tính chất phi chuẩn, đuôi dày (*Fat-tailed*) và gom cụm biến động (*Volatility clustering*) năm 2020 và 2022.
3. **Dải băng trượt Hampel Bounds (`hampel_oil_wti.png`, `hampel_vnindex.png`, `hampel_sp500.png`, `hampel_usdvnd.png`):** Đường Trung vị trượt và dải tin cậy động `±3 MAD`, làm nổi bật cú sốc WTI ngày `2020-04-20` (`-751.04%` sau cắt sàn) và các cú sốc tỷ giá/vĩ mô.

---

## 4. Hướng Dẫn Thực Thi & Tài Liệu Nghiên Cứu Chi Tiết (Runbook & References)

### 4.1. Lệnh Thực Thi Phân Hệ Data Governance
> **Lưu ý dữ liệu:** Giải nén bộ `data.zip` mới nhất từ Google Drive nhóm vào thư mục `data/` trước khi chạy kiểm định.

```bash
# 1. Chạy kiểm toán toàn diện 11 đối tượng và xuất Data Health Certificate
uv run python src/02_data_governance/quality_check.py

# 2. Quét ngoại lai động bằng Rolling Hampel Filter trên 6 chuỗi thị trường & 5 Bluechips
uv run python src/02_data_governance/outlier_detector.py

# 3. Sinh bộ 6 biểu đồ trực quan hóa sức khỏe dữ liệu (deliverables/figures/02_data_governance/)
uv run python src/02_data_governance/visualize_data_health.py

# 4. Chạy bộ kiểm thử tự động (11 hàm / 16 ca thực thi tham số hóa)
uv run pytest tests/test_data_governance.py -v
```

### 4.2. Tham Khảo Tài Liệu Chi Tiết
- Từ điển dữ liệu chi tiết: `src/02_data_governance/data_dictionary.md`.
- Bảng tra cứu Tag phản biện: `src/CODE_MAP.md` (`[P2-PANDERA-SCHEMA]`, `[P2-SPEED-GATE]`, `[P2-HAMPEL-MAD]`, `[P2-WTI-FLOOR]`, `[P2-HEALTH-CERT]`).
- Báo cáo chuyên sâu độc lập: `deliverables/docs/02_p02/data_structure_report.tex` và `deliverables/docs/02_p02/data_structure_report.pdf`.
- Báo cáo học thuật chung: `BaoCao.tex` (Mục 1.2 & Chương 3 qua `deliverables/chapters/02_data_governance.tex`).
