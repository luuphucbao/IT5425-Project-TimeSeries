# ĐỒ ÁN MÔN HỌC: Quản trị và trực quan hóa dữ liệu (IT5425)

> **Giảng viên hướng dẫn:** TS. Nguyễn Văn Sơn  
> **Nhóm thực hiện:** Nhóm 8 (Kỳ 2026.1)  
> **Thành viên nhóm:**  
> - **Lưu Phúc Bảo** - 202416131 *(Nhóm trưởng - Phụ trách Phần 1 & Phần 6)*  
> - **Nguyễn Thành Long** - 20235142 *(Phụ trách Phần 2)*  
> - **Vũ Hoàng Dương** - 202416175 *(Phụ trách Phần 3)*  
> - **Nguyễn Minh Tuấn** - 20232356 *(Phụ trách Phần 4)*  
> - **Đỗ Hồng Đức** - 20235040 *(Phụ trách Phần 5)*  
> - **Trần Quang Huy** - 20235112 *(Phụ trách Phần 7)*  
> - **Nguyễn Hữu Dũng** - 20235052 *(Phụ trách Phần 8)*  
>
> **Đề tài:** Hệ thống Quản trị Hồ Dữ liệu Đa tầng (Time-Series Medallion Lakehouse) và Phân tích Kinh tế lượng Chuỗi Thời gian Đa biến cho Thị trường Tài chính Việt Nam  
> **Giai đoạn dữ liệu:** 10 năm (01/01/2015 – 31/12/2024), 8 chuỗi tài sản và chỉ báo vĩ mô.

---

## 1. Tổng Quan Kiến Trúc Hồ Dữ Liệu (Medallion Lakehouse)

Dự án áp dụng kiến trúc hồ dữ liệu 3 tầng (**Bronze $\to$ Silver $\to$ Gold**) nhằm đảm bảo tính toàn vẹn, tối ưu hóa I/O với kỹ thuật phân vùng, hiệu năng truy vấn phân tích vượt trội (OLAP) và ngăn ngừa hoàn toàn hiện tượng rò rỉ dữ liệu tương lai (*No Look-ahead Bias*):

```text
[API Nguon Mo]
   |-- vnstock (VCI/SSI)  --> VN-INDEX
   |-- yfinance           --> S&P 500, Dau tho WTI, Trai phieu US10Y, USD Index (DXY)
   +-- FRED St. Louis Fed --> CPI My, Lai suat Fed Funds, San xuat cong nghiep (INDPRO)
         |
         v (Extraction & Watermark Tracking)
[01_Bronze (Raw Data)]
   Luu tru bat bien (Immutable) cac file CSV tho theo tung nguon du lieu lam Audit Trail.
         |
         v (Cleaning, Hive-style Partitioning, Snappy Parquet)
[02_Silver (Cleaned & Partitioned Parquet)]
   - Chuan hoa kieu du lieu so, ngay thang, loai bo ban ghi trung lap va loc gia <= 0.
   - Tinh daily return va log return: r_t = ln(P_t / P_{t-1}).
   - Dong bo lich giao dich lech nhau giua san HOSE va NYSE tu moc bat dau chung (common start) bang forward-fill (ffill), triet tieu hoan toan Look-ahead Bias / Data Leakage (tuyet doi khong dung backward-fill).
   - Luu tru Parquet phan vung Hive-style: indicator={key}/year={YYYY}/data.parquet
     ho tro co che Partition Pruning bo qua phan vung khong can thiet khi truy van.
         |
         v (Star Schema DDL, ASOF Joins, SQL Window Functions)
[03_Gold (DuckDB Star Schema Lakehouse)]
   - Database tap trung: data/03_gold/financial_macro.duckdb
   - Dinh nghia Star Schema gom 3 bang chieu (dim_date: 3.653 ngay, dim_indicator: 8 chi so,
     dim_events: cac cu soc lon) va 1 bang Fact trung tam (fact_timeseries: 12.914 ban ghi).
   - Tich hop Views phan tich chuyen sau:
     + v_market_macro_asof: Can chinh da tan so bang toan tu ASOF JOIN khong ro ri tuong lai.
     + v_technical_window_features: Tinh toan day xuong CSDL (Pushdown Computation)
       cho cac dac trung ky thuat (SMA-20, SMA-50, Rolling Volatility, Lagged Returns).
         |
         v (Zero-copy Arrow IPC Streaming)
[DataLoader SDK -> Phuc vu 7 Chuyen de Phan tich & Web Dashboard]
```

---

### 2. Cấu Trúc Thư Mục Tổng Thể & Điều Hướng Sản Phẩm Bàn Giao (`deliverables/`)

```text
IT5425-Project-TimeSeries/
|-- data/                           # Hồ dữ liệu 3 tầng (01_bronze, 02_silver, 03_gold)
|-- src/                            # Mã nguồn 8 phân hệ chuyên môn (01_data_engineering -> 08_web_dashboard)
|-- deliverables/                   # Sản phẩm bàn giao tập trung của cả 8 mảng chuyên môn:
|   |-- docs/                       # Tài liệu bàn giao & các báo cáo chuyên sâu từng mảng (01_p01 -> 08_p08)
|   |-- chapters/                   # Các chương báo cáo chuyên môn LaTeX (\input vào BaoCao.tex)
|   +-- figures/                    # Biểu đồ phân giải cao (300 DPI) & HTML Plotly offline theo từng mảng
|-- tests/                          # Hệ thống 69 Unit/Integration Tests kiểm thử tự động
|-- huong_dan_IT5425.txt            # Hướng dẫn chi tiết & Prompt bối cảnh chuẩn cho AI Assistant
|-- BaoCao.tex / BaoCao.pdf         # Báo cáo học thuật chung của cả nhóm (53 trang)
+-- README.md                       # Tài liệu điều hướng tổng quan dự án
```

### 2.1. Bảng Điều Hướng Tài Liệu Bàn Giao Kỹ Thuật Từng Mảng

Sau khi hoàn thành phần việc, mỗi thành viên viết tài liệu bàn giao tại thư mục `deliverables/docs/0X_p0x/README.md` theo đúng quy chuẩn 4 mục chuẩn hóa (Deliverables, Quick Consumption Code, Data Contract & Notes, Deep-Dive References):

| Phân hệ | Chuyên đề kỹ thuật | Người phụ trách | Trạng thái | Tài liệu bàn giao & Hướng dẫn tiêu thụ |
| :--- | :--- | :--- | :---: | :--- |
| **Phần 1** | Data Engineering, Medallion Lakehouse & DataLoader SDK | Lưu Phúc Bảo (Lead) | ✅ 100% | [deliverables/docs/01_p01/README.md](deliverables/docs/01_p01/README.md) |
| **Phần 2** | Data Governance, Pandera Contracts & Hampel Filter | Nguyễn Thành Long | ✅ 100% | [deliverables/docs/02_p02/README.md](deliverables/docs/02_p02/README.md) |
| **Phần 3** | Biến đổi Dữ liệu, Kiểm định Dừng ADF/KPSS & Bartlett | Vũ Hoàng Dương | ✅ 100% | [deliverables/docs/03_p03/README.md](deliverables/docs/03_p03/README.md) |
| **Phần 4** | Phân rã Robust STL, Chow Test & Small Multiples | Nguyễn Minh Tuấn | ✅ 100% | [deliverables/docs/04_p04/README.md](deliverables/docs/04_p04/README.md) |
| **Phần 5** | Mô hình VAR Đa chiều, Fan Chart & FEVD | Đỗ Hồng Đức | ✅ 100% | [deliverables/docs/05_p05/README.md](deliverables/docs/05_p05/README.md) |
| **Phần 6** | Phân tích Thị giác Tương tác (EDA) & Giám sát Thị trường | Lưu Phúc Bảo (Lead) | ✅ 100% | [deliverables/docs/06_p06/README.md](deliverables/docs/06_p06/README.md) |
| **Phần 7** | Mô phỏng Kịch bản What-if, Mạng lưới PyVis & Sankey FEVD | Trần Quang Huy | ✅ 100% | [deliverables/docs/07_p07/README.md](deliverables/docs/07_p07/README.md) |
| **Phần 8** | Web Dashboard Streamlit Tập trung & Storytelling | Nguyễn Hữu Dũng | 🚀 Sprint 4 | [deliverables/docs/08_p08/README.md](deliverables/docs/08_p08/README.md) |

---

> [!TIP]
> **HƯỚNG DẪN PROMPT AI CHO CÁC THÀNH VIÊN (ChatGPT, Claude, Cursor, Copilot...):**
> Nhóm trưởng đã soạn sẵn tệp `huong_dan_IT5425.txt` chứa toàn bộ bối cảnh hệ thống, kiến trúc Medallion Lakehouse, quy tắc toán học, nguyên lý thị giác học thuật (Tufte/Wilke/Few), quy chuẩn code tự động hóa và mẫu 5 câu hỏi vấn đáp cho quyển báo cáo LaTeX. Trước mỗi phiên làm việc với AI, anh em hãy copy nội dung tệp này dán vào AI để trợ lý nắm rõ 100% bối cảnh kỹ thuật của môn IT5425!

---

## 3. Kế Hoạch Đóng Góp Báo Cáo Quyển LaTeX (`BaoCao.tex`)

Báo cáo học thuật của đề tài được biên soạn tập trung tại [BaoCao.tex](BaoCao.tex) và tự động xuất ra [BaoCao.pdf](BaoCao.pdf). Mỗi thành viên tham gia đóng góp trực tiếp vào chương chuyên môn tương ứng trong thư mục `deliverables/chapters/`:

1. **Phần 1 & 6 (Lưu Phúc Bảo):** Chương 2 (Hồ dữ liệu Medallion & DataLoader) & Chương 6 (Trực quan hóa khám phá thị trường & EDA).
2. **Phần 2 (Nguyễn Thành Long):** Chương 3 (Quản trị chất lượng dữ liệu & Bộ lọc Hampel).
3. **Phần 3 (Vũ Hoàng Dương):** Chương 4 (Kiểm định tính dừng ADF/KPSS & Phân tích tương quan Bartlett).
4. **Phần 4 (Nguyễn Minh Tuấn):** Chương 5 (`deliverables/chapters/04_decomposition.tex` - Phân rã Robust STL & Chow test).
5. **Phần 5 (Đỗ Hồng Đức):** `deliverables/chapters/05_multidim_var.tex` (Mô hình VAR & FEVD).
6. **Phần 7 (Trần Quang Huy):** `deliverables/chapters/07_scenario_sim_viz.tex` (Mô phỏng What-if & Mạng lưới PyVis).
7. **Phần 8 (Nguyễn Hữu Dũng):** `deliverables/chapters/08_web_dashboard.tex` (Kiến trúc Dashboard & Storytelling).

> [!IMPORTANT]
> **QUY CHUẨN ĐÓNG GÓP:** Mỗi chương chuyên môn bắt buộc phải có đầy đủ:
> - Cơ sở lý thuyết toán học / thị giác học thuật chuẩn mực.
> - Bảng kết quả thực nghiệm và biểu đồ minh chứng độ phân giải cao tại `deliverables/figures/`.
> - **Bộ 5 câu hỏi vấn đáp cá nhân chuyên sâu** nhằm chứng minh sự hiểu biết tường tận của sinh viên khi bảo vệ đồ án.
