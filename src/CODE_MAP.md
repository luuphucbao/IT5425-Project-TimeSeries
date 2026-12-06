# BẢN ĐỒ TRA CỨU NHANH MÃ NGUỒN PHỤC VỤ BẢO VỆ (`src/CODE_MAP.md`)

> **Nhóm 8 — Học phần IT5425 (Quản trị Dữ liệu và Trực quan hóa)**  
> **Cách dùng trong phòng bảo vệ:** Nhấn `Ctrl + Shift + F` trong VS Code $\to$ gõ mã Tag (ví dụ `[P1-VCB-SPLIT]`, `[P7-CHOLESKY-SOLVE]`, `[P8-DRIFT-MAD-KS]`) $\to$ nhảy thẳng tới đúng dòng code trong **< 3 giây**.

| Phần | Thành viên phụ trách | Tệp mã nguồn | Dòng | Tag nhảy nhanh & Chức năng lõi |
| :---: | :--- | :--- | :---: | :--- |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/clean_transform.py` | `L129` | `[P1-CALENDAR-FFILL]` — Đồng bộ lịch HOSE/NYSE Mon–Fri bằng forward-fill, không bfill |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/clean_transform.py` | `L167` | `[P1-VOL-200X]` — Làm sạch 5 Bluechips & chặn lỗi volume ảo gấp 200x từ yfinance |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/build_lakehouse.py` | `L330` | `[P1-ASOF-JOIN]` — Tạo View ASOF LEFT JOIN theo ngày công bố chống Look-ahead Bias |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/ingest_incremental.py` | `L208` | `[P1-VCB-SPLIT]` — Hồi tố chia tách cổ phiếu VCB 03/03/2025 & quét bước nhảy >10% |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/ingest_incremental.py` | `L222` | `[P1-REPLAY-BUFFER]` — Tạo bộ đệm stream_replay_buffer.parquet phục vụ tua ngày/offline |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/ingest_incremental.py` | `L389` | `[P1-WATERMARK]` — Đọc mốc High-Water Mark tách riêng múi giờ VN–Mỹ |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/data_loader.py` | `L41` | `[P1-DATALOADER-SDK]` — SDK DataLoader dùng chung (read_only=True + Zero-copy Arrow) |
| **P1** | Lưu Phúc Bảo (202416131) | `src/01_data_engineering/run_daily_sync.py` | `L69` | `[P1-SCHEDULED-SYNC]` — Script CLI đồng bộ định kỳ Speed Layer có retry & log (tạm chưa bật lịch) |
| **P1** | Lưu Phúc Bảo (202416131) | `dags/it5425_lambda_dag.py` | `L69` | `[P1-AIRFLOW-DAG]` — DAG Apache Airflow 2.x mẫu cho Production (`P1 → P2 Pandera → P3 → Drift Check`) |
| **P2** | Nguyễn Thành Long (20235142) | `src/02_data_governance/schemas.py` | `L225` | `[P2-PANDERA-SCHEMA]` — Hợp đồng kiểm toán Pandera (24+ quy tắc, strict=True) |
| **P2** | Nguyễn Thành Long (20235142) | `src/02_data_governance/schemas.py` | `L353` | `[P2-SPEED-GATE]` — Cổng kiểm toán Pandera đường nhanh cho lô delta Speed Layer (Quarantine dòng lỗi) |
| **P2** | Nguyễn Thành Long (20235142) | `src/02_data_governance/outlier_detector.py` | `L44` | `[P2-HAMPEL-MAD]` — Bộ lọc ngoại lai Rolling Hampel Filter (3×MAD, Breakdown Point 50%) |
| **P2** | Nguyễn Thành Long (20235142) | `src/02_data_governance/outlier_detector.py` | `L134` | `[P2-WTI-FLOOR]` — Phân loại & gắn cờ ngoại lai lịch sử (dầu WTI âm 20/04/2020) |
| **P2** | Nguyễn Thành Long (20235142) | `src/02_data_governance/quality_check.py` | `L332` | `[P2-HEALTH-CERT]` — Chạy kiểm toán DAMA-DMBOK & xuất Data Health Certificate |
| **P3** | Vũ Hoàng Dương (202416175) | `src/03_stationarity/data_transformation.py` | `L108` | `[P3-TRANSFORM-I0]` — Biến đổi chuỗi giá sang lợi suất/sai phân dừng I(0) |
| **P3** | Vũ Hoàng Dương (202416175) | `src/03_stationarity/data_transformation.py` | `L141` | `[P3-ADF-KPSS]` — Kiểm định song song ma trận 2×2 ADF & KPSS |
| **P3** | Vũ Hoàng Dương (202416175) | `src/03_stationarity/data_transformation.py` | `L257` | `[P3-FEDFUNDS-RULE]` — Phân tích chuỗi & chính sách trung thực inconclusive (FEDFUNDS) |
| **P3** | Vũ Hoàng Dương (202416175) | `src/03_stationarity/data_transformation.py` | `L214` | `[P3-BARTLETT]` — Tính ACF/PACF kèm dải tiệm cận Bartlett ±1.96/sqrt(T) |
| **P4** | Nguyễn Minh Tuấn (20232356) | `src/04_decomposition/decomposition.py` | `L14` | `[P4-ROBUST-STL]` — Phân rã Robust STL (trọng số bisquare chống ngoại lai) |
| **P4** | Nguyễn Minh Tuấn (20232356) | `src/04_decomposition/chow_test.py` | `L33` | `[P4-CHOW-TEST]` — Kiểm định điểm gãy cấu trúc Chow Test AR(1) tại 3 sự kiện |
| **P4** | Nguyễn Minh Tuấn (20232356) | `src/04_decomposition/visualizations.py` | `L548` | `[P4-CHOW-CHART]` — Biểu đồ cột ngang xếp hạng Chow Test (Gray + Accent Color) |
| **P5** | Đỗ Hồng Đức (20235040) | `src/05_multidim_var/data_prep.py` | `L52` | `[P5-NO-FFILL-RET]` — Lọc giao ngày giao dịch cho VAR (không ffill lợi suất) |
| **P5** | Đỗ Hồng Đức (20235040) | `src/05_multidim_var/var_model.py` | `L90` | `[P5-LAG-PORTMANTEAU]` — Chọn bậc trễ từ BIC tăng dần đạt nhiễu trắng Portmanteau (p=3) |
| **P5** | Đỗ Hồng Đức (20235040) | `src/05_multidim_var/var_model.py` | `L67` | `[P5-STABILITY-ROOTS]` — Kiểm tra điều kiện ổn định vòng tròn đơn vị max|λ| < 1 |
| **P5** | Đỗ Hồng Đức (20235040) | `src/05_multidim_var/analytics.py` | `L183` | `[P5-FEVD-FANCHART]` — Phân rã phương sai sai số dự báo FEVD & hành lang Fan Chart |
| **P5** | Đỗ Hồng Đức (20235040) | `src/05_multidim_var/run_pipeline.py` | `L49` | `[P5-RETRAIN-ENTRY]` — Hàm run_model(..., db_path) hỗ trợ Batch Retrain cô lập trên Live DB |
| **P6** | Lưu Phúc Bảo (202416131) | `src/06_market_viz/sector_performance.py` | `L287` | `[P6-LABEL-RESOLVE]` — Thuật toán tự động giãn nhãn cuối đường chống đè chữ |
| **P6** | Lưu Phúc Bảo (202416131) | `src/06_market_viz/sector_performance.py` | `L193` | `[P6-BETA-DUAL]` — Tính độ nhạy Market Beta (VNI) & FX Beta (USD/VND) 5 ngành |
| **P6** | Lưu Phúc Bảo (202416131) | `src/06_market_viz/correlation.py` | `L207` | `[P6-ROLLING-CORR]` — Tương quan lăn có Lookback Buffer & dung sai 30% ngày nghỉ |
| **P6** | Lưu Phúc Bảo (202416131) | `src/06_market_viz/distribution.py` | `L292` | `[P6-VIOLIN-TAIL]` — Biểu đồ Violin 4 chu kỳ bóc trần phân phối đuôi béo & Kurtosis |
| **P6** | Lưu Phúc Bảo (202416131) | `src/06_market_viz/market_explorer.py` | `L228` | `[P6-FRAGMENT-OHLCV]` — Cô lập biểu đồ nến OHLCV bằng @st.fragment chống reload toàn trang |
| **P7** | Trần Quang Huy (20235112) | `src/07_scenario_sim_viz/whatif_engine.py` | `L98` | `[P7-CHOLESKY-SOLVE]` — Giải hệ tam giác dưới Theta_0[S,S]*eps=d chống nhiễu Cholesky đa cú sốc |
| **P7** | Trần Quang Huy (20235112) | `src/07_scenario_sim_viz/whatif_engine.py` | `L117` | `[P7-GUARD-3X]` — Phanh cảnh báo vượt ngưỡng tuyến tính (>3× độ lệch chuẩn lịch sử) |
| **P7** | Trần Quang Huy (20235112) | `src/07_scenario_sim_viz/whatif_engine.py` | `L146` | `[P7-WHATIF-RAM]` — Động cơ mô phỏng What-if trong RAM (<35ms) từ ma trận IRF |
| **P7** | Trần Quang Huy (20235112) | `src/07_scenario_sim_viz/network_graph.py` | `L176` | `[P7-PYVIS-FILTER]` — Mạng lưới rủi ro PyVis lọc p-value chống Hairball & sinh HTML in-memory |
| **P7** | Trần Quang Huy (20235112) | `src/07_scenario_sim_viz/sankey_diagram.py` | `L154` | `[P7-SANKEY-FEVD]` — Biểu đồ Sankey dòng chảy phương sai rủi ro FEVD |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/app.py` | `L85` | `[P8-AUTH-GATE]` — Cổng đăng nhập: chặn mọi truy cập dữ liệu khi chưa xác thực |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/app.py` | `L74` | `[P8-DUAL-MODE]` — Phân tách Dual-Mode UX theo vai trò (Nghiệp vụ vs. Quản trị Kỹ thuật) |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/auth.py` | `L82` | `[P8-AUTH-HASH]` — Băm mật khẩu PBKDF2-HMAC-SHA256 + salt, so sánh hằng thời gian |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/auth.py` | `L45` | `[P8-AUTH-RBAC]` — Ánh xạ vai trò -> chế độ được phép (least privilege) |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/auth.py` | `L191` | `[P8-AUTH-LOCKOUT]` — Khóa tạm sau 5 lần sai & hết hạn phiên 30 phút |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/data_backend.py` | `L70` | `[P8-RESET-SANDBOX]` — Khôi phục Live Sandbox về mốc bất biến 2024 bằng bản gốc Gold |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/data_backend.py` | `L191` | `[P8-DRIFT-MAD-KS]` — Phát hiện Model Drift 2 lớp (Z-MAD > 2.5 & KS-test trượt theo batch_wm) |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/data_backend.py` | `L325` | `[P8-KPI-SQL]` — Truy vấn SQL Pushdown cho 4 thẻ Executive KPI Header |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/data_backend.py` | `L568` | `[P8-INTEGRITY-SQL]` — Đếm khóa mồ côi & ngoại lai thật cho Tab 5 |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/data_backend.py` | `L668` | `[P8-CACHE-MTIME]` — @st.cache_data khóa theo (db_path, mtime) — tự làm mới khi DB đổi |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/ui_components.py` | `L57` | `[P8-THEME]` — Đồng bộ giao diện Sáng/Tối theo st.context.theme |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/ui_components.py` | `L417` | `[P8-LAZY-NAV]` — Segmented control: chỉ Tab đang chọn được thực thi |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/tabs_governance.py` | `L325` | `[P8-RETRAIN-TRIGGER]` — Tab 5–6 quản trị Lambda & luồng bấm Retrain VAR (P1 -> P3 -> P5) |
| **P8** | Nguyễn Hữu Dũng (20235052) | `src/08_web_dashboard/benchmark_latency.py` | `L75` | `[P8-BENCHMARK]` — Phương pháp đo độ trễ cold/warm bằng AppTest |
