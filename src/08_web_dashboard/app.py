# app.py - Diem vao ung dung Web Dashboard tap trung 6 Tabs (Streamlit Multi-Mode)
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Ke chuyen Du lieu (Data Storytelling)
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nghiem ngat nguyen ly Stephen Few, Edward Tufte, Claus Wilke, Cole Knaflic

import sys
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

# Always ensure P08_DIR is top priority in sys.path
for p in [str(PROJECT_ROOT), str(P08_DIR)]:
    if p in sys.path:
        sys.path.remove(p)
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(P08_DIR))

# Clear any foreign constants from sys.modules during Streamlit hot-reloading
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
# 1. HAM CACHE BACKEND DUCKDB DUY NHAT
# ------------------------------------------------------------------------------
if HAS_STREAMLIT:
    @st.cache_resource(show_spinner=False)
    def get_cached_backend(db_path_str: Optional[str] = None, live_mode: bool = False) -> DashboardBackend:
        """Khoi tao va cache doi tuong DashboardBackend xuyen suot session."""
        return DashboardBackend(db_path=db_path_str, live_mode=live_mode)


# ------------------------------------------------------------------------------
# 2. HAM RENDER TOAN BO DASHBOARD CHINH
# ------------------------------------------------------------------------------
def render_main_dashboard(db_path: Optional[str] = None) -> None:
    """Dieu phoi va render toan bo ung dung Dashboard tap trung 6 Tabs."""
    if not HAS_STREAMLIT:
        print("[INFO] Streamlit chua duoc cai dat hoac dang chay o che do CLI.")
        return

    # Kiem tra che do timeline Lambda
    current_tl = st.session_state.get("timeline_mode", "snapshot_2024")
    is_live = (current_tl == "lambda_live")

    # Khoi tao backend
    backend = get_cached_backend(db_path, live_mode=is_live)
    date_bounds = backend.get_dataset_date_bounds()

    # 1. Sidebar Controls (Dual-Mode UX, Quick range, Theme, Lambda Speed Layer)
    controls = render_sidebar_controls(date_bounds, backend=backend)
    mode = controls.get("mode", "business")
    dark_mode = controls.get("dark_mode", False)

    # 2. Page Header
    st.markdown(
        """
        <div style="display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 8px;">
            <div>
                <h2 style="margin: 0; color: #102C57; font-family: 'Segoe UI', Inter, sans-serif;">
                    📈 HỆ THỐNG PHÂN TÍCH VÀ DỰ BÁO KINH TẾ LƯỢNG VĨ MÔ — THỊ TRƯỜNG TÀI CHÍNH
                </h2>
                <span style="font-size: 13px; color: #64748B;">
                    Đề tài Bài tập lớn Học phần IT5425: Quản trị Dữ liệu và Trực quan hóa Chuỗi Thời gian (HUST - 2026.1)
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. Top-Level Executive KPI Cards (Stephen Few)
    kpis = backend.get_executive_kpis()
    render_executive_kpi_header(kpis, dark_mode=dark_mode)

    # 3b. Thanh trang thai Vong doi Lambda Architecture (P01) khi bat Live Mode
    if is_live:
        render_lambda_live_banner(backend, dark_mode=dark_mode)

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

    # 5. Dashboard Footer
    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: #94A3B8; font-size: 12px; padding: 10px 0;">
            <b>Nhóm 8 · IT5425 · Viện Công nghệ Thông tin & Truyền thông — Đại học Bách khoa Hà Nội (HUST)</b><br>
            <i>Hồ dữ liệu Medallion Lakehouse Gold DuckDB · Chuẩn mực trực quan Stephen Few, Edward Tufte & Cole Knaflic</i>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------------------
# 3. ENTRY POINT KHI CHAY BANG STREAMLIT RUN APP.PY
# ------------------------------------------------------------------------------
def main():
    """Entry point khi khoi chay ung dung Streamlit."""
    if HAS_STREAMLIT:
        try:
            st.set_page_config(
                page_title="Vĩ Mô & Thị Trường Tài Chính | IT5425 - Nhóm 7",
                page_icon="📈",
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
