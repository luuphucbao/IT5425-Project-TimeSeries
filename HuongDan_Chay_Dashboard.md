# 🚀 HƯỚNG DẪN TỪNG BƯỚC KHỞI CHẠY WEB DASHBOARD (TỪ SỐ 0)
**Dành cho:** Thành viên nhóm vừa clone / pull mã nguồn về máy lần đầu  
**Học phần:** Quản trị Dữ liệu và Trực quan hóa (IT5425) — Nhóm 7 (Kỳ 2026.1)  
**Sản phẩm:** Web Dashboard Streamlit Đa chế độ 6 Tabs tích hợp Kiến trúc Lambda

---

## 📌 Tóm Tắt Quy Trình 4 Bước Cốt Lõi (Dành Cho Người Cần Chạy Gấp)

```bash
# 1. Đi vào thư mục dự án
cd IT5425-Project-TimeSeries

# 2. Tạo & kích hoạt môi trường ảo
python -m venv .venv
.\.venv\Scripts\Activate.ps1    # (Trên Windows PowerShell)

# 3. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt

# 4. Chạy Web Dashboard
python -m streamlit run src/08_web_dashboard/app.py
```

*(Chi tiết từng bước, cách chuẩn bị CSDL và xử lý lỗi cụ thể ở bên dưới)* 👇

---

## 🛠️ Bước 0: Yêu Cầu Môi Trường Tiên Quyết (Prerequisites)

1. **Python:** Khuyên dùng **Python 3.11** hoặc **Python 3.12** (Tránh dùng Python 3.13+ mới phát hành vì một số thư viện khoa học dữ liệu như `statsmodels`, `kaleido`, `pyarrow` có thể chưa có wheel tương thích hoàn toàn trên Windows).
   - Kiểm tra phiên bản Python trên máy:
     ```bash
     python --version
     ```
2. **Git:** Đã cài đặt Git để pull mã nguồn mới nhất.

---

## 📂 Bước 1: Mở Terminal Đúng Thư Mục Gốc Của Dự Án

Mở Terminal (PowerShell trên Windows, hoặc Terminal trên macOS/Linux) và điều hướng vào đúng thư mục gốc của repo:

```bash
cd IT5425-Project-TimeSeries
```

> [!IMPORTANT]
> **KIỂM TRA ĐƯỜNG DẪN HIỆN TẠI:**
> - Trên Windows PowerShell, chạy `Get-Location` hoặc `pwd`.
> - Đường dẫn hiển thị bắt buộc phải kết thúc bằng `...\IT5425-Project-TimeSeries`. Nếu đứng ở thư mục cha `IT5425` hoặc thư mục con `src`, các câu lệnh import và đọc dữ liệu sẽ bị sai đường dẫn tương đối!

---

## 🐍 Bước 2: Tạo & Kích Hoạt Môi Trường Ảo (Virtual Environment)

Nên tạo môi trường ảo độc lập để không gây xung đột thư viện với các môn học khác trên máy của bạn.

### Trên Windows (PowerShell):
```powershell
# 1. Tạo môi trường ảo tên là .venv
python -m venv .venv

# 2. Kích hoạt môi trường ảo
.\.venv\Scripts\Activate.ps1
```

> [!TIP]
> **XỬ LÝ LỖI EXECUTION POLICY (Nếu PowerShell báo lỗi `cannot be loaded because running scripts is disabled`):**
> Chạy lệnh sau trong PowerShell rồi kích hoạt lại:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
> .\.venv\Scripts\Activate.ps1
> ```

### Trên Windows (CMD - Command Prompt):
```cmd
python -m venv .venv
.\.venv\Scripts\activate.bat
```

### Trên macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

*Khi kích hoạt thành công, đầu dòng lệnh Terminal sẽ xuất hiện tiền tố `(.venv)`.*

---

## 📦 Bước 3: Cài Đặt Các Thư Viện Cần Thiết

Cập nhật công cụ `pip` và cài đặt toàn bộ gói thư viện đã được nhóm chốt cấu hình chuẩn mực:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

*Thời gian cài đặt khoảng 1 – 2 phút tùy tốc độ mạng. Thư viện bao gồm: `duckdb`, `streamlit`, `plotly`, `pyvis`, `pandera`, `statsmodels`, `yfinance`, `vnstock`...*

---

## 🗄️ Bước 4: Chuẩn Bị Cơ Sở Dữ Liệu Hồ (`financial_macro.duckdb`)

> [!NOTE]
> Do CSDL DuckDB Gold (`financial_macro.duckdb` dung lượng khoảng **64 MB**) nằm trong danh sách `.gitignore` (theo chuẩn công nghệ chống phình to Git repo), nên khi bạn mới pull code về máy lần đầu, thư mục `data/03_gold/` sẽ chỉ có tệp rỗng `.gitkeep`.

Bạn có **2 lựa chọn** để có dữ liệu:

### 🌟 LỰA CHỌN 1 (Khuyên dùng — Nhanh nhất / Chỉ mất 30 giây):
1. Tải trực tiếp tệp **`financial_macro.duckdb`** do Nhóm trưởng chia sẻ (trên link Google Drive / Zalo nội bộ của nhóm).
2. Dán tệp đó vào đúng thư mục:
   ```text
   IT5425-Project-TimeSeries/data/03_gold/financial_macro.duckdb
   ```
*(Nếu làm theo Lựa chọn 1, bạn đã sẵn sàng chuyển ngay sang Bước 5 để chạy Dashboard!)*

---

### ⚙️ LỰA CHỌN 2 (Tự động xây dựng toàn bộ Lakehouse từ mã nguồn):
Nếu bạn muốn tự mình tái lập toàn bộ quy trình từ tải dữ liệu thô, biến đổi, kiểm định thống kê đến huấn luyện mô hình kinh tế lượng, hãy chạy tuần tự các lệnh sau tại thư mục gốc:

```bash
# 1. Tải dữ liệu thô Bronze từ API vnstock, yfinance
python src/01_data_engineering/ingest_raw.py

# 2. Làm sạch & xuất tệp Parquet Silver (Xử lý sàn dương WTI +0.01$, lọc ngày Tết)
python src/01_data_engineering/clean_transform.py

# 3. Khởi tạo Star Schema DuckDB Gold (Tạo bảng Dimension, Fact & Views OLAP)
python src/01_data_engineering/build_lakehouse.py

# 4. Khởi tạo tệp đệm Streaming Replay 2025-2026 cho Kiến trúc Lambda
python src/01_data_engineering/ingest_incremental.py

# 5. Chạy pipeline chẩn đoán tính dừng ADF/KPSS (Phần 3)
python src/03_stationarity/run_pipeline.py

# 6. Chạy phân rã Robust STL & kiểm định điểm gãy Chow test (Phần 4)
python src/04_decomposition/main.py

# 7. Ước lượng mô hình VAR/VARX & tính dải dự báo Fan Chart (Phần 5)
python src/05_multidim_var/run_pipeline.py
```

---

## 🖥️ Bước 5: Khởi Chạy Web Dashboard Streamlit

Tại Terminal (đã kích hoạt `.venv` và ở thư mục gốc `IT5425-Project-TimeSeries`), chạy lệnh:

```bash
streamlit run src/08_web_dashboard/app.py
```

Màn hình Terminal sẽ xuất hiện thông báo:
```text
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

*Trình duyệt web mặc định của bạn sẽ tự động mở trang Dashboard. Nếu không tự mở, hãy copy đường dẫn `http://localhost:8501` và dán vào thanh địa chỉ của Chrome / Edge / Firefox.*

---

## 🎯 Bước 6: Hướng Dẫn Thao Tác Trải Nghiệm Trên Dashboard

### 0. Đăng nhập theo vai trò
Trang đầu tiên là màn hình đăng nhập. Khi chưa cấu hình `.streamlit/secrets.toml`, dùng tài khoản DEMO:

| Tài khoản | Mật khẩu | Quyền |
| :--- | :--- | :--- |
| `analyst` | `analyst@2026` | Chế độ Nghiệp vụ (Tab 1–4), chỉ đọc |
| `admin` | `admin@2026` | Thêm chế độ Quản trị (Tab 5–6): nạp API, Retrain VAR, Reset Sandbox |

- Sai mật khẩu 5 lần sẽ bị khóa 60 giây; không thao tác 30 phút sẽ tự đăng xuất.
- Đổi giao diện **Sáng/Tối**: menu ⋮ góc phải trên → *Settings* → *Theme*.
- Tạo tài khoản thật: xem `deliverables/docs/08_p08/README.md` mục 2.

Sau khi đăng nhập, bạn sẽ thấy **Thanh Sidebar** bên trái, 4 thẻ KPI phía trên và thanh điều hướng Tab ở giữa (cuối mỗi Tab có nút *Tiếp theo* để đi đúng mạch kể chuyện):

### 1. Trải nghiệm Bộ Điều Khiển Trục Thời Gian (Kiến trúc Lambda) — cần tài khoản `admin`
- Ở Sidebar chọn chế độ **Quản trị Kỹ thuật**, mở **Tab 5: Hồ dữ liệu & Data Health**.
- Tại mục **"Chọn phân vùng dữ liệu hoạt động trên toàn hệ thống"**, chuyển giữa
  👉 **`Luồng Thời Gian Thực (Lambda Live 2025–2026)`** và **`Chốt Kỳ Báo Cáo Nghiệm Thu (Batch 2015–2024)`**
- Ngay lập tức, bên dưới sẽ xuất hiện **Bảng điều khiển Speed Layer**:
  - Nhấn thử **`▶ +5 phiên`** hoặc **`⏩ +20 phiên`**: Bạn sẽ thấy ngày chốt phiên trên Header Stephen Few nhảy dần từ `2024-12-31` sang `2025`, `2026`!
  - Bật công tắc **`Tự động phát luồng (Auto Streaming)`**: Hệ thống tự động bơm dữ liệu mỗi 1.5 giây mô phỏng thị trường thực tế.
  - Nhấn **`↺ Reset về 2024`**: Khôi phục lại trạng thái chuẩn mực ban đầu mà không làm ô nhiễm dữ liệu gốc.

### 2. Trải nghiệm 6 Tabs Phân Hệ
1. **Tab 1: Thị Trường & 5 Ngành (Phần 6)**  
   - Xem biểu đồ Nến OHLCV đa khung thời gian (Daily/Weekly/Monthly) của VN-INDEX.
   - Kéo xuống xem biểu đồ **Sức mạnh Base-100 & Ma trận Beta** của 5 mã Bluechips (`VCB`, `FPT`, `HPG`, `VIC`, `MWG`).
2. **Tab 2: Phân Rã STL & Mùa Vụ (Phần 4)**  
   - Quan sát phân rã 3 thành phần độc lập: *Xu thế (Trend)*, *Mùa vụ (Season)*, và *Nhiễu (Residual)* trên không gian Log.
   - Xem bảng kết quả kiểm định điểm gãy cấu trúc Chow test tại 3 biến cố lịch sử.
3. **Tab 3: Mô Hình VAR & Dự Báo (Phần 5)**  
   - Xem dự báo mức điểm VN-Index tương lai kèm **dải tin cậy Fan Chart** (50%, 80%, 95%).
   - Xem ma trận quan hệ nhân quả hai chiều Granger Causality và phân rã rủi ro FEVD.
4. **Tab 4: Giả Lập What-if & Mạng Lưới Rủi Ro (Phần 7)**  
   - Kéo các thanh trượt kịch bản cú sốc (Lãi suất Fed, Tỷ giá USD/VND, Giá dầu) để xem quỹ đạo phản ứng tức thì ($<35$ms).
   - Nhấn nút **`⚡ Nạp Cú Sốc Thực Tế (Speed Layer)`** để lấy biến động 30 phiên gần nhất từ thị trường thực tế làm kịch bản kiểm tra sức chịu đựng (*Stress-testing*).
   - Kéo chuột tương tác với đồ thị mạng lưới rủi ro PyVis dạng Force-Directed.
5. **Tab 5: Quản Trị Hồ Dữ Liệu & Vòng Đời Lambda (Phần 2 & Phần 1)**  
   - Xem bảng chứng chỉ sức khỏe dữ liệu (*Data Health Certificate*) đạt chuẩn 100% Pandera.
   - Giám sát trạng thái Kiến trúc Lambda (Batch Watermark, Speed Watermark, số phiên delta).
   - Nhấn nút **`⚙️ Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)`** để cập nhật mô hình với dữ liệu mới tích lũy.
6. **Tab 6: Chẩn Đoán Tính Dừng & Bartlett (Phần 3)**  
   - Xem bảng đối ứng song song ADF vs KPSS xác nhận chuỗi đạt chuẩn dừng $I(0)$.
   - Xem biểu đồ ACF/PACF với dải ngưỡng tin cậy tiệm cận Bartlett.

---

## ❓ Xử Lý Các Sự Cố Thường Gặp (Troubleshooting & FAQs)

| Hiện tượng / Lỗi | Nguyên nhân | Cách khắc phục triệt để |
| :--- | :--- | :--- |
| **`FileNotFoundError: CSDL DuckDB Gold khong ton tai`** | Thư mục `data/03_gold/` chưa có tệp `financial_macro.duckdb`. | Thực hiện **Bước 4**: Copy tệp DuckDB do nhóm trưởng gửi hoặc chạy Lựa chọn 2 để tự build. |
| **`ModuleNotFoundError: No module named '...'`** | Chưa cài đặt đủ requirements hoặc chưa kích hoạt môi trường ảo `.venv`. | Đảm bảo Terminal có tiền tố `(.venv)` và chạy lại `pip install -r requirements.txt`. |
| **`Port 8501 is already in use`** | Đang có một tiến trình Streamlit khác chạy ngầm chiếm cổng 8501. | Chạy lệnh đổi sang cổng 8502: <br/>`streamlit run src/08_web_dashboard/app.py --server.port 8502` |
| **Biểu đồ nến hoặc Fan Chart hiển thị trắng trơn** | Trình duyệt bị nghẽn cache WebGL hoặc màn hình quá hẹp. | Nhấn `Ctrl + F5` (hoặc `Cmd + Shift + R`) để tải lại trang web sạch sẽ. |
| **Lỗi PowerShell không cho kích hoạt venv** | Chính sách bảo mật script của Windows chặn file `.ps1`. | Chạy lệnh:<br/>`Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`<br/>rồi kích hoạt lại. |

---

## 🧪 Kiểm Thử Tự Động Toàn Dự Án (Verification)

Để kiểm chứng xem máy của bạn đã sẵn sàng và mọi module đều hoạt động 100% chuẩn xác không có lỗi, hãy chạy lệnh kiểm thử tự động `pytest`:

```bash
# Chạy bộ kiểm thử tự động của Kiến trúc Lambda (8/8 tests)
pytest tests/test_lambda_architecture.py -v

# Hoặc chạy kiểm thử toàn bộ dự án (187 tests)
pytest tests/ -q
```
*Kết quả xuất hiện toàn bộ dấu chấm xanh `187 passed` nghĩa là hệ thống trên máy bạn đã đạt trạng thái hoàn hảo 100%!*

---
**Chúc bạn chạy ứng dụng thành công và có buổi thuyết trình tiến độ xuất sắc cùng nhóm! 🎉**
