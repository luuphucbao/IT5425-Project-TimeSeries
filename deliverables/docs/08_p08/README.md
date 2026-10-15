# 📦 Hướng Dẫn Bàn Giao & Tiêu Thụ Dữ Liệu — Mảng P08

> **Chuyên đề:** Kiến Trúc Web Dashboard Streamlit Tập Trung, Tối Ưu Hóa Caching & Kể Chuyện Dữ Liệu (Data Storytelling)  
> **Phụ trách:** Nguyễn Hữu Dũng (MSSV: 20235052)  
> **Trạng thái:** 🚀 Đang triển khai (Sprint 4)

---

## 1. Danh Mục Sản Phẩm Bàn Giao (Deliverables)
- **Ứng dụng Web Dashboard Tập trung (`src/08_web_dashboard/`):**
  * Tích hợp toàn diện 6 Tabs nghiệp vụ phân cấp:
    - Tab 1: Khám phá thị trường & Nến OHLCV (Phần 6)
    - Tab 2: Quản trị dữ liệu & Sức khỏe Data (Phần 2)
    - Tab 3: Chẩn đoán tính dừng & Bartlett (Phần 3)
    - Tab 4: Phân rã Robust STL & Mùa vụ (Phần 4)
    - Tab 5: Mô hình VAR, Granger & Fan Chart (Phần 5)
    - Tab 6: Giả lập What-if & Mạng lưới rủi ro (Phần 7)
- **Hạ tầng Caching Đa tầng:** Tận dụng `@st.cache_data` và `@st.cache_resource` để độ trễ chuyển tab $< 0.5$ giây.
- **Kịch bản Kể chuyện Dữ liệu (Visual Storytelling 3 hồi):**
  * Hồi 1 (Thiết lập bối cảnh): Động thái thị trường 10 năm và các cú sốc lịch sử.
  * Hồi 2 (Xung đột & Thử thách): Kiểm định tính dừng, điểm gãy cấu trúc và bóc tách thành phần mùa vụ.
  * Hồi 3 (Giải pháp & Định hướng tương lai): Mô hình VAR lan truyền cú sốc và công cụ giả lập chính sách What-if.
- **Master Slide Thuyết trình Nhóm:** File slide PowerPoint / PDF chuẩn nhận diện đồ án phục vụ bảo vệ đồ án.

---

## 2. Hướng Dẫn Vận Hành Ứng Dụng (Runbook)

Khởi chạy Web Dashboard Streamlit từ thư mục gốc của repository:

```bash
# 1. Cài đặt các thư viện phụ thuộc
pip install -r requirements.txt

# 2. Khởi chạy ứng dụng Streamlit
streamlit run src/08_web_dashboard/app.py
```

---

## 3. Quy Cách Lược Đồ & Ràng Buộc Tích Hợp (Integration Notes)

### 3.1. Phân Cấp Thị Giác & Bố Cục Bảng Điều Khiển (Stephen Few)
* **Quy chuẩn điều hướng:** Thanh Sidebar tinh giản chứa bộ lọc khung thời gian, lựa chọn chuỗi tài sản, công tắc chuyển đổi chế độ xem.
* **Thứ tự ưu tiên thị giác:** Hàng trên cùng đặt KPI Metric Cards (Giá trị hiện tại, Thay đổi phiên, Biến động 30 phiên, Tỷ lệ khuyết thiếu). Tiếp theo là biểu đồ nến/chuỗi thời gian trung tâm, phía dưới là các biểu đồ phân tích chuyên sâu (Ma trận tương quan, Phân phối violin).

### 3.2. Cấu Trúc Kể Chuyện Dữ Liệu (Data Storytelling 3 Hồi)
1. **Hồi 1 (Thiết lập bối cảnh):** Khám phá toàn cảnh 10 năm chuyển động của thị trường tài chính Việt Nam trong mối tương quan với các chỉ số kinh tế toàn cầu và nhận diện các cú sốc lịch sử.
2. **Hồi 2 (Xung đột & Thử thách):** Phân tích các cạm bẫy chuỗi thời gian (Hồi quy giả mạo, điểm gãy cấu trúc sau khủng hoảng, tính chất phi chuẩn đuôi dày và biến động mùa vụ).
3. **Hồi 3 (Giải pháp & Định hướng):** Mô hình hóa VAR đa chiều, phân tích mức độ lan truyền rủi ro hệ thống và cung cấp công cụ thử nghiệm kịch bản chính sách What-if.

### 3.3. Tối Ưu Hóa Caching & Bộ Nhớ
- **Tối ưu hóa bộ nhớ:** Tuyệt đối không sao chép lại DataFrame lớn trong session state; sử dụng kết nối DuckDB in-process thông qua SDK `DataLoader`.
- **Đa tầng Caching:** Sử dụng `@st.cache_data` cho các truy vấn SQL tốn chi phí và `@st.cache_resource` cho kết nối DuckDB, đảm bảo thời gian chuyển Tab tức thì $< 0.5$ giây.

---

## 4. Tài Liệu Nghiên Cứu Chi Tiết (Deep-Dive References)
- Kế hoạch BTL IT5425: Mục 3.8 (Đặc tả chuyên môn Phần 8).
- Báo cáo chương LaTeX: `reports/chapters/08_web_dashboard.tex` (được `\input` vào `BaoCao.tex`).
