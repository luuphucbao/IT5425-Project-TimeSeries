# ==============================================================================
# TỆP: src/08_web_dashboard/app.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Điểm khởi chạy Streamlit Dashboard Dual-Mode (Nghiệp vụ vs. Quản trị Kỹ thuật).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-DUAL-MODE] Phân tách Dual-Mode UX (Nghiệp vụ vs. Quản trị Kỹ thuật)
# ==============================================================================
# app.py - Điểm vào ứng dụng Web Dashboard tập trung 6 Tabs (Streamlit Multi-Mode)
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý Stephen Few, Edward Tufte, Claus Wilke, Cole Knaflic

import sys
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

# Luôn đảm bảo P08_DIR có độ ưu tiên cao nhất trong sys.path
for p in [str(PROJECT_ROOT), str(P08_DIR)]:
    if p in sys.path:
        sys.path.remove(p)
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(P08_DIR))

# Xóa các module constants ngoại lai trong sys.modules khi Streamlit hot-reload
if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
    del sys.modules["constants"]

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

try:
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_BG,
        COLOR_DARK_BG,
        COLOR_TEXT,
        COLOR_DARK_TEXT,
    )
    from data_backend import DashboardBackend
    from ui_components import render_executive_kpi_header, render_sidebar_controls, render_lambda_live_banner
    from tabs_business import render_business_storytelling_tabs
    from tabs_governance import render_technical_governance_tabs
except (ImportError, AttributeError):
    import importlib.util
    _spec = importlib.util.spec_from_file_location("dashboard_constants", P08_DIR / "constants.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    sys.modules["constants"] = _mod
    COLOR_PRIMARY = _mod.COLOR_PRIMARY
    COLOR_SECONDARY = _mod.COLOR_SECONDARY
    COLOR_BG = _mod.COLOR_BG
    COLOR_DARK_BG = _mod.COLOR_DARK_BG
    COLOR_TEXT = _mod.COLOR_TEXT
    COLOR_DARK_TEXT = _mod.COLOR_DARK_TEXT
    from data_backend import DashboardBackend
    from ui_components import render_executive_kpi_header, render_sidebar_controls, render_lambda_live_banner
    from tabs_business import render_business_storytelling_tabs
    from tabs_governance import render_technical_governance_tabs


# ------------------------------------------------------------------------------
# 1. HÀM CACHE BACKEND DUCKDB DUY NHẤT
# ------------------------------------------------------------------------------
if HAS_STREAMLIT:
    @st.cache_resource(show_spinner=False)
    def get_cached_backend(db_path_str: Optional[str] = None, live_mode: bool = False) -> DashboardBackend:
        """Khởi tạo và lưu Cache đối tượng DashboardBackend xuyên suốt phiên làm việc."""
        return DashboardBackend(db_path=db_path_str, live_mode=live_mode)


# ------------------------------------------------------------------------------
# 2. HÀM RENDER TOÀN BỘ DASHBOARD CHÍNH
# ------------------------------------------------------------------------------
# [P8-DUAL-MODE] Phân tách Dual-Mode UX (Nghiệp vụ vs. Quản trị Kỹ thuật)
def render_main_dashboard(db_path: Optional[str] = None) -> None:
    """Điều phối và hiển thị toàn bộ ứng dụng Web Dashboard tập trung 6 Tabs."""
    if not HAS_STREAMLIT:
        print("[INFO] Streamlit chua duoc cai dat hoac dang chay o che do CLI.")
        return

    # Kiểm tra chế độ timeline Lambda (mặc định là luồng trực tiếp mới nhất)
    if "timeline_mode" not in st.session_state:
        st.session_state["timeline_mode"] = "lambda_live"
    current_tl = st.session_state["timeline_mode"]
    is_live = (current_tl == "lambda_live")

    # Khởi tạo backend
    backend = get_cached_backend(db_path, live_mode=is_live)
    date_bounds = backend.get_dataset_date_bounds()

    # 1. Bộ điều khiển Sidebar (Dual-Mode UX, lọc nhanh ngày, giao diện, Lambda Speed Layer)
    controls = render_sidebar_controls(date_bounds, backend=backend)
    mode = controls.get("mode", "business")
    dark_mode = controls.get("dark_mode", False)

    # 2. Tiêu đề trang (Page Header)
    st.markdown(
        """
        <div style="display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 8px;">
            <div>
                <h2 style="margin: 0; color: #102C57; font-family: 'Segoe UI', Inter, sans-serif;">
                    Hệ Thống Quản Trị Hồ Dữ Liệu Đa Tầng & Trực Quan Hóa Chuỗi Thời Gian: Phân Tích Kinh Tế Lượng Đa Biến & Mô Phỏng Lan Truyền Cú Sốc Vĩ Mô – Tài Chính
                </h2>
                <span style="font-size: 13px; color: #64748B;">
                    Đề tài Bài tập lớn Học phần IT5425: Quản trị Dữ liệu và Trực quan hóa
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Thẻ KPI điều hành cấp cao (Stephen Few)
    kpis = backend.get_executive_kpis()
    render_executive_kpi_header(kpis, dark_mode=dark_mode)

    # 4. Điều hướng hiển thị theo Chế độ Khung nhìn (Dual-Mode Routing)
    if mode == "business":
        render_business_storytelling_tabs(
            backend=backend,
            dark_mode=dark_mode,
            date_range=(controls["start_date"], controls["end_date"]),
        )
    else:
        render_technical_governance_tabs(
            backend=backend,
            dark_mode=dark_mode,
        )

    # 5. Chân trang Dashboard (Footer)
    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: #94A3B8; font-size: 12px; padding: 10px 0;">
            <b>Nhóm 8 · IT5425 · Trường Công nghệ Thông tin & Truyền thông — Đại học Bách khoa Hà Nội (HUST)</b><br>
            <i>Hồ dữ liệu Medallion Lakehouse Gold DuckDB · Chuẩn mực trực quan Stephen Few, Edward Tufte & Cole Knaflic</i>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------------------
# 3. ĐIỂM VÀO CHƯƠNG TRÌNH KHI CHẠY BẰNG STREAMLIT RUN APP.PY
# ------------------------------------------------------------------------------
def main():
    """Điểm khởi chạy chính khi vận hành ứng dụng Streamlit."""
    if HAS_STREAMLIT:
        try:
            st.set_page_config(
                page_title="Vĩ Mô & Thị Trường Tài Chính | IT5425 - Nhóm 8",
                layout="wide",
                initial_sidebar_state="expanded",
            )
        except Exception:
            pass

        render_main_dashboard()
    else:
        print("Ung dung yeu cau thu vien streamlit. Chay: streamlit run src/08_web_dashboard/app.py")


if __name__ == "__main__":
    main()
