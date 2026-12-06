# 📦 Hướng Dẫn Bàn Giao — Mảng P08

> **Chuyên đề:** Kiến trúc Web Dashboard Streamlit tập trung, đăng nhập phân quyền, tối ưu Caching & Kể chuyện dữ liệu
> **Phụ trách:** Nguyễn Hữu Dũng (MSSV: 20235052)
> **Trạng thái:** ✅ Hoàn thành

---

## 1. Sản phẩm bàn giao

| Sản phẩm | Vị trí |
| :--- | :--- |
| Ứng dụng Web 6 Tab (Dual-Mode, đăng nhập theo vai trò) | `src/08_web_dashboard/app.py` |
| Đăng nhập & phân quyền (PBKDF2, RBAC, khóa tạm, hết hạn phiên) | `src/08_web_dashboard/auth.py` |
| Tầng truy vấn DuckDB + `@st.cache_data` theo `(db_path, mtime)` | `src/08_web_dashboard/data_backend.py` |
| Giao diện Sáng/Tối, header, thẻ KPI, điều hướng kể chuyện | `src/08_web_dashboard/ui_components.py`, `.streamlit/config.toml` |
| Đo độ trễ thật từng Tab | `src/08_web_dashboard/benchmark_latency.py` → `latency_benchmark.json` |
| 5 hình minh họa (vẽ từ dữ liệu / kết quả đo) | `deliverables/figures/08_web_dashboard/` |
| Chương báo cáo + 5 câu vấn đáp | `deliverables/chapters/08_web_dashboard.tex` |
| Kiểm thử | `tests/test_dashboard.py` (19 ca), `tests/test_dashboard_auth.py` (10 ca) |

**6 Tab:**
- *Nghiệp vụ (mọi tài khoản):* Tab 1 Thị trường & 5 ngành (P6) · Tab 2 STL & Chow (P4) · Tab 3 VAR & Fan Chart (P5) · Tab 4 What-if & mạng lưới (P7)
- *Quản trị (chỉ `admin`):* Tab 5 Lambda, Pandera, toàn vẹn Star Schema, Retrain VAR · Tab 6 ADF/KPSS & Bartlett (P3)

---

## 2. Vận hành

```bash
pip install -r requirements.txt                     # cần streamlit >= 1.50
streamlit run src/08_web_dashboard/app.py
```

**Tài khoản DEMO** (dùng khi chưa có `.streamlit/secrets.toml`):

| Tài khoản | Mật khẩu | Vai trò | Thấy gì |
| :--- | :--- | :--- | :--- |
| `analyst` | `analyst@2026` | Chuyên viên Nghiệp vụ | Tab 1–4, chỉ đọc |
| `admin` | `admin@2026` | Quản trị viên | Tab 1–6, gồm Retrain/nạp API/Reset Sandbox |

**Khai báo tài khoản thật** — tạo `.streamlit/secrets.toml` (đã nằm trong `.gitignore`, không commit):

```bash
python src/08_web_dashboard/auth.py hash "mat-khau-moi"   # in ra chuỗi băm
```

```toml
[auth.users.dung]
display_name = "Nguyễn Hữu Dũng"
role = "admin"              # hoặc "business"
password_hash = "pbkdf2_sha256$240000$...$..."
```

**Đổi giao diện Sáng/Tối:** menu ⋮ (góc phải trên) → *Settings* → *Theme*. Biểu đồ tự đổi tông theo.

**Đo độ trễ & vẽ lại hình** (cần `data/03_gold/financial_macro.duckdb`):

```bash
python src/08_web_dashboard/benchmark_latency.py    # ghi latency_benchmark.json
python src/08_web_dashboard/export_figures.py       # vẽ lại 5 hình từ dữ liệu + kết quả đo
```

---

## 3. Ghi chú tích hợp

- **Không mở DuckDB trước khi đăng nhập.** `app.py` dừng ở màn hình đăng nhập nếu chưa xác thực.
- **Chỉ Tab đang mở được thực thi.** Điều hướng dùng `st.segmented_control` (khóa `nav_business`, `nav_governance` trong `session_state`) thay cho `st.tabs`. Module của phần khác chỉ cần cung cấp hàm `render(...)` — không phụ thuộc vào cơ chế điều hướng.
- **Bộ đệm tự làm mới:** khóa `@st.cache_data` gồm `mtime` của tệp DuckDB; nút Retrain còn gọi `st.cache_data.clear()`.
- **Không có số gõ cứng:** Tab 5 lấy tỷ lệ Pandera từ `deliverables/docs/02_p02/data_health_report.json` và đếm khóa mồ côi/ngoại lai bằng SQL. Thiếu báo cáo thì hiển thị "chưa kiểm định".
- **Dùng màu:** token Sáng/Tối trong `constants.get_palette(dark_mode)`; biểu đồ Plotly nhận cờ `dark_mode`.

---

## 4. Tham chiếu
- Kế hoạch BTL IT5425: Mục 3.2 — Phần 8.
- Chương báo cáo: `deliverables/chapters/08_web_dashboard.tex` (`\input` trong `BaoCao.tex`).
- Tag phản biện: `src/CODE_MAP.md` (các dòng `P8`).
