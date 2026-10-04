# Trực quan hóa tính dừng — Phần 3

Sau khi có DuckDB Gold, chạy pipeline kiểm định rồi mở dashboard:

```powershell
python src/03_stationarity/run_pipeline.py
streamlit run src/03_stationarity/stationarity_dashboard.py
```

Dashboard gồm ba biểu đồ Plotly:

- **Trước ↔ Sau:** hai đường theo cùng ngày với trục tung riêng; hiển thị đúng phép biến đổi được chọn và mốc 0 hoặc trung bình mẫu.
- **ACF/PACF:** chọn số độ trễ; vùng mờ và đường đứt biểu diễn ngưỡng tham chiếu ±1.96/√T. Có thể xem cả ứng viên chưa được xác nhận dừng.
- **Ma trận ADF/KPSS:** mỗi ô hiện p-value; màu xanh tương ứng ADF p < α hoặc KPSS p ≥ α. Hai ô xanh trên cùng hàng ủng hộ I(0). Dấu ★ là chuỗi được bàn giao cho Phần 5.

Kết quả kiểm định trong ma trận được tính trên toàn bộ mẫu đã lưu trong DuckDB. Khi Fact thay đổi hoặc xây lại kho, hãy chạy lại pipeline trước khi mở dashboard. Trang chỉ đọc cơ sở dữ liệu qua `DataLoader`.

Để nhúng vào dashboard Phần 8, thêm thư mục `src/03_stationarity` vào Python path rồi gọi `render_stationarity_dashboard(in_tab=True)` từ `stationarity_dashboard.py`.
