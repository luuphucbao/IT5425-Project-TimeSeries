# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P02

> **Chuyên đề:** Quản Trị Dữ Liệu, Hợp Đồng Dữ Liệu Pandera (DAMA-DMBOK) & Bộ Lọc Ngoại Lai Động Rolling Hampel  
> **Phụ trách:** Nguyễn Thành Long (MSSV: 20235142)  
> **Trạng thái:** ✅ Đã hoàn thành 100% (13/13 Unit Tests passed)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Hệ thống Hợp đồng Dữ liệu (Pandera Schema Contracts):**
  * `MarketSeriesCleanSchema`: Ràng buộc giá dương ($P_t > 0$), không trùng lặp ngày, timestamp đơn điệu tăng.
  * `AlignedMarketDailySchema`: Ràng buộc 0.00% Null sau forward-fill, bước nhảy thời gian tối đa $\le 10$ ngày.
  * `MacroMonthlySchema`: Đủ 120 tháng quan sát (2015–2024), ràng buộc miền giá trị lạm phát/lãi suất.
  * `FactTimeseriesSchema`: Kiểm định toàn vẹn hơn 12.900 dòng bảng Fact với chuẩn `strict=True`.
  * `DecompositionSchema`: Kiểm định toàn vẹn tái dựng phân rã Robust STL ($|Y_t - (T_t + S_t + R_t)| \le 10^{-10}$).
  * `ChowTestSchema`: Kiểm định giá trị thống kê $F \ge 0$ và $p\text{-value} \in [0, 1]$.
- **Chứng nhận Nghiệm thu Chất lượng (Data Health Certificate):**
  * `reports/data_health_report.json` (máy đọc) & `reports/data_health_report.md` (trực quan) xác nhận **STATUS: VALIDATED** (8/8 targets PASSED, 0.00% Null, 0 khóa mồ côi).
- **Bộ 5 Biểu đồ Sức khỏe Dữ liệu (300 DPI):**
  * `reports/figures/missing_matrix.png`: Minh chứng hiệu quả lấp đầy của forward-fill.
  * `reports/figures/return_distribution_yearly.png`: Phân phối lợi suất Fat-tailed qua các năm.
  * `reports/figures/hampel_oil_wti.png`, `hampel_vnindex.png`, `hampel_sp500.png`: Dải băng trượt Hampel Bounds.
- **Từ điển dữ liệu & Data Lineage:** `src/02_data_governance/data_dictionary.md`.
- **Bộ kiểm thử tự động:** `tests/test_data_governance.py` (13 ca kiểm thử, 100% pass).

---

## 2. Hướng Dẫn Tiêu Thụ Nhanh (Quick Consumption Code)

Kiểm tra tính hợp lệ của DataFrame trước khi huấn luyện mô hình:

```python
import sys
from pathlib import Path
sys.path.insert(0, "src/02_data_governance")

from schemas import FactTimeseriesSchema, DecompositionSchema, ChowTestSchema
from data_loader import DataLoader

with DataLoader() as loader:
    # 1. Đọc dữ liệu từ Lakehouse
    df_decomp = loader.get_decomposition_series("VNINDEX")
    
    # 2. Xác thực hợp đồng dữ liệu Pandera
    DecompositionSchema.validate(df_decomp)
    print("✅ Bảng fact_decomposition hoàn toàn hợp lệ theo hợp đồng dữ liệu!")
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Dữ Liệu (Data Contract & Notes)

### 3.1. Kiến Trúc Hợp Đồng Dữ Liệu (18 Quy Tắc Pandera Schema Contracts)
Phân hệ xây dựng 6 lược đồ kiểm định nghiêm ngặt theo khung DAMA-DMBOK 6 chiều:
1. `MarketSeriesCleanSchema`: Ràng buộc giá dương ($P_t > 0$), không trùng lặp ngày, trục thời gian tăng đơn điệu và biên độ lợi suất thực tế.
2. `AlignedMarketDailySchema`: Ràng buộc 0.00% Null sau Forward-fill và bước nhảy thời gian tối đa $\le 10$ ngày.
3. `MacroMonthlySchema`: Đủ 120 tháng quan sát (2015–2024) và ràng buộc biên độ lạm phát, lãi suất.
4. `FactTimeseriesSchema`: Toàn vẹn khóa ngoại Star Schema, kiểm tra toàn vẹn hơn 12.900 bản ghi và bao quát 2 trường mở rộng `diff_value`, `stationary_value` (nullable=True) theo chuẩn `strict=True` phục vụ bàn giao dữ liệu cho Phần 3 và Phần 5.
5. `DecompositionSchema`: Ràng buộc kiểm định sai số tái dựng Robust STL ($|Y_t - (T_t + S_t + R_t)| \le 10^{-10}$) và các chuỗi thành phần.
6. `ChowTestSchema`: Ràng buộc kiểm định điểm gãy cấu trúc thống kê $F \ge 0$ và $p\text{-value} \in [0, 1]$.

### 3.2. Phát Hiện Ngoại Lai Động Qua Rolling Hampel Filter (Robust Statistics)
* **Giải quyết bài toán:** Z-score $3\sigma$ cổ điển bị hiệu ứng Masking / Swamping khi gặp cú sốc lớn. Phân hệ triển khai **Rolling Hampel Filter** dựa trên Rolling Median và Rolling MAD ($\times 1.4826$), đạt Breakdown Point 50%.
* **Triết lý quản trị:** Không xóa bỏ điểm ngoại lai mà phân loại nguyên nhân và gắn cờ `OutlierFlag = 1`. Giúp nhận diện chính xác các sự kiện lịch sử như Dầu WTI âm ngày 21/04/2020 ($-60.17\%$) và khủng hoảng thanh khoản US10Y tháng 03/2020 ($+40.48\%$), bảo toàn dữ liệu cho kiểm định Chow test (Phần 4) và mô hình VAR (Phần 5).
* **Toàn vẹn dữ liệu:** Toàn bộ 8 chuỗi chỉ số đều đạt tỷ lệ khuyết thiếu 0.00% và tuân thủ các quy tắc DAMA-DMBOK.

### 3.3. Bộ Ba Trực Quan Hóa Sức Khỏe Dữ Liệu (Data Health Visualizations)
Tự động xuất 5 biểu đồ chất lượng cao (300 DPI) tại `reports/figures/`:
1. **Heatmap ma trận khuyết thiếu (`missing_matrix.png`):** Minh chứng lệch pha lịch HOSE/NYSE và hiệu quả lấp đầy của Forward-fill.
2. **Violin & Boxplot phân phối lợi suất (`return_distribution_yearly.png`):** Kiểm chứng tính chất phi chuẩn, đuôi dày (*Fat-tailed*) và gom cụm biến động (*Volatility clustering*) trong các năm 2020 và 2022.
3. **Dải băng trượt Hampel Bounds (`hampel_oil_wti.png`, `hampel_vnindex.png`, `hampel_sp500.png`):** Đường Trung vị trượt và dải tin cậy động $\pm 3\text{ MAD}$, làm nổi bật các cú sốc hệ thống.

---

## 4. Hướng Dẫn Thực Thi & Tài Liệu Nghiên Cứu Chi Tiết (Runbook & References)

### 4.1. Lệnh Thực Thi Phân Hệ Data Governance
```bash
# 1. Chạy kiểm toán toàn diện và xuất biên bản Data Health Certificate
python src/02_data_governance/quality_check.py

# 2. Quét ngoại lai động bằng Rolling Hampel Filter trên toàn bộ các chuỗi
python src/02_data_governance/outlier_detector.py

# 3. Sinh bộ ba biểu đồ trực quan hóa sức khỏe dữ liệu (reports/figures/)
python src/02_data_governance/visualize_data_health.py

# 4. Chạy bộ kiểm thử tự động 13 Unit Tests kiểm thu chất lượng dữ liệu
python -m pytest tests/test_data_governance.py -v
```

### 4.2. Tham Khảo Tài Liệu Chi Tiết
- Từ điển dữ liệu chi tiết: `src/02_data_governance/data_dictionary.md`.
- Script kiểm toán chất lượng tự động: `src/02_data_governance/quality_check.py`.
- Script phát hiện ngoại lai động: `src/02_data_governance/outlier_detector.py`.
- Báo cáo chuyên sâu độc lập: `reports/data_structure_report.tex` và `reports/data_structure_report.pdf`.
- Báo cáo học thuật chung: Chương 3 của `BaoCao.tex` (Mục 2.2).
