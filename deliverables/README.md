# 📑 Phân Cấp & Quy Chuẩn Thư Mục Sản Phẩm Bàn Giao (`deliverables/`)

> **Quy chuẩn:** Phân định rõ ràng theo 8 mảng chuyên môn kỹ thuật (P01 $\to$ P08) phục vụ xuất bản báo cáo học thuật `BaoCao.tex` và điều phối tiêu thụ liên phân hệ, bảo đảm tính module hóa, sạch sẽ và sẵn sàng ngoại tuyến.

---

## 1. Cấu Trúc Tổng Thể

```text
deliverables/
|-- docs/                              # Tài liệu bàn giao & các báo cáo chuyên sâu từng mảng (P01 -> P08):
|   |-- 01_p01/                        # P01: Data Pipeline, DuckDB Lakehouse & DataLoader SDK
|   |-- 02_p02/                        # P02: Data Governance, Pandera Data Contracts & Hampel Filter
|   |   |-- README.md                  # Hướng dẫn tiêu thụ & hợp đồng dữ liệu
|   |   |-- data_health_report.json    # Biên bản nghiệm thu chất lượng máy đọc VALIDATED (P02)
|   |   |-- data_health_report.md      # Báo cáo kiểm toán chất lượng dữ liệu dạng bảng Markdown (P02)
|   |   |-- data_structure_report.tex  # Báo cáo kiểm toán cấu trúc dữ liệu chuyên sâu (LaTeX)
|   |   +-- data_structure_report.pdf  # Bản in PDF kiểm toán cấu trúc dữ liệu
|   |-- 03_p03/                        # P03: Biến đổi Dữ liệu, Kiểm định Dừng ADF/KPSS & Bartlett
|   |-- 04_p04/                        # P04: Phân rã Robust STL & Điểm gãy Chow test
|   |   |-- README.md                  # Hướng dẫn tiêu thụ & đặc tả kết quả phân rã
|   |   +-- 04_decomposition_implementation_report.md # Báo cáo kỹ thuật chi tiết STL & Chow test
|   |-- 05_p05/                        # P05: Mô hình VAR đa biến, Fan Chart & FEVD
|   |-- 06_p06/                        # P06: Phân tích Thị giác EDA & Giám sát Thị trường
|   |-- 07_p07/                        # P07: Mô phỏng Kịch bản What-if & Mạng lưới rủi ro PyVis
|   +-- 08_p08/                        # P08: Web Dashboard Streamlit & Kể chuyện dữ liệu
|
|-- chapters/                          # Các chương LaTeX độc lập được \input trực tiếp vào BaoCao.tex
|   |-- 04_decomposition.tex           # Chương 5: Phân rã Robust STL & Điểm gãy Chow test (P04)
|   |-- 05_multidim_var.tex            # Chương: Mô hình VAR đa biến, Granger & FEVD (P05)
|   |-- 07_scenario_sim_viz.tex        # Chương: Mô phỏng What-if & Mạng lưới PyVis (P07)
|   +-- 08_web_dashboard.tex           # Chương: Kiến trúc Dashboard Streamlit & Kể chuyện dữ liệu (P08)
|
+-- figures/                           # Kho tài nguyên thị giác, phân định riêng theo từng mảng:
    |-- 02_data_governance/            # P02: Biểu đồ kiểm toán DAMA-DMBOK & Hampel bounds (300 DPI)
    |-- 03_stationarity/               # P03: 7 biểu đồ Correlogram ACF/PACF có dải Bartlett ±1.96/√T
    |-- 04_decomposition/              # P04: 32 biểu đồ HTML Plotly offline & thư viện plotly.min.js
    |-- 05_multidim_var/               # P05: Fan Chart dự báo đa tầng, diện tích FEVD & phản ứng IRF
    |-- 06_market_viz/                 # P06: Nến OHLCV, Heatmap tương quan Coolwarm, Violin chu kỳ, Linked Views
    |-- 07_scenario_sim_viz/           # P07: Đồ thị mạng lưới quan hệ nhân quả PyVis & What-if stress test
    +-- 08_web_dashboard/              # P08: Ảnh chụp giao diện Web 6 Tabs phục vụ slide & báo cáo
```

---

## 2. Quy Chuẩn Vệ Sinh Thư Mục Deliverables

1. **Phân vùng tài nguyên thị giác (`figures/`):**
   - Mỗi mảng khi xuất biểu đồ phải lưu vào đúng thư mục chuyên môn của mảng mình: `deliverables/figures/0X_<ten_mang>/`.
   - Các ảnh tĩnh dùng để chèn vào `BaoCao.tex` phải là định dạng PNG chất lượng cao 300 DPI (`dpi=300`).
   - Các biểu đồ HTML tương tác phải sử dụng chung thư viện runtime ngoại tuyến `plotly.min.js`, tuyệt đối không phụ thuộc CDN trực tuyến.

2. **Quy chuẩn tài liệu bàn giao & Báo cáo chuyên sâu (`docs/`):**
   - Mọi báo cáo kỹ thuật, biên bản nghiệm thu hoặc tệp chuyên đề mở rộng đều phải đặt gọn gàng trong thư mục con tương ứng `deliverables/docs/0X_p0x/`.
   - Thư mục gốc `deliverables/` tuyệt đối không để các tệp báo cáo rải rác.

3. **Loại bỏ tệp rác biên dịch LaTeX:**
   - Tuyệt đối không commit các tệp phụ trợ tạm thời của LaTeX (`*.aux`, `*.log`, `*.out`, `*.toc`).
