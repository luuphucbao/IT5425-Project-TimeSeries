# ==============================================================================
# TỆP: src/08_web_dashboard/app.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Điểm khởi chạy Streamlit: Cổng đăng nhập -> Phân quyền -> Dual-Mode (Nghiệp vụ vs. Quản trị).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-AUTH-GATE] Chặn toàn bộ truy cập dữ liệu khi chưa đăng nhập
#   - [P8-DUAL-MODE] Phân tách Dual-Mode UX theo vai trò (Nghiệp vụ vs. Quản trị Kỹ thuật)
# ==============================================================================
# Luồng dữ liệu một chiều mỗi lần rerun:
#   Session State (user, view_mode, timeline) -> Backend (cache) -> KPI -> Tab đang chọn
# Tuân thủ nguyên lý Stephen Few, Edward Tufte, Claus Wilke, Cole Knaflic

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

from constants import MODES_CONFIG, TIMELINE_LIVE, get_palette
from data_backend import DashboardBackend, cached_date_bounds, cached_executive_kpis
from auth import allowed_modes, can_access_mode, get_current_user, render_login_page
from ui_components import (
    detect_dark_mode,
    inject_global_css,
    render_executive_kpi_header,
    render_page_header,
    render_sidebar_controls,
)
from tabs_business import render_business_storytelling_tabs
from tabs_governance import render_technical_governance_tabs


# ------------------------------------------------------------------------------
# 1. CACHE ĐỐI TƯỢNG BACKEND (TẦNG RESOURCE)
# ------------------------------------------------------------------------------
if HAS_STREAMLIT:
    @st.cache_resource(show_spinner=False)
    def get_cached_backend(db_path_str: Optional[str] = None, live_mode: bool = False) -> DashboardBackend:
        """Một đối tượng DashboardBackend dùng chung cho mọi phiên theo cặp (db_path, live_mode)."""
        return DashboardBackend(db_path=db_path_str, live_mode=live_mode)


def _render_missing_db(err: Exception) -> None:
    st.error(
        "Không tìm thấy CSDL Gold `data/03_gold/financial_macro.duckdb`.\n\n"
        "Tải tệp DuckDB do nhóm trưởng chia sẻ vào `data/03_gold/`, hoặc tự dựng lại theo "
        "`HuongDan_Chay_Dashboard.md` (Bước 4)."
    )
    st.caption(f"Chi tiết: {err}")


# ------------------------------------------------------------------------------
# 2. HÀM RENDER TOÀN BỘ DASHBOARD
# ------------------------------------------------------------------------------
# [P8-DUAL-MODE] Phân tách Dual-Mode UX theo vai trò
def render_main_dashboard(db_path: Optional[str] = None) -> None:
    """Điều phối: đăng nhập -> sidebar theo quyền -> KPI -> Tab đang chọn."""
    if not HAS_STREAMLIT:
        print("[INFO] Streamlit chua duoc cai dat hoac dang chay o che do CLI.")
        return

    dark_mode = detect_dark_mode()
    palette = get_palette(dark_mode)
    inject_global_css(palette)

    # [P8-AUTH-GATE] Chưa đăng nhập thì dừng tại đây — không mở kết nối DuckDB nào
    user = get_current_user()
    if user is None:
        render_login_page(palette)
        return

    permitted = allowed_modes(user["role"])

    if "timeline_mode" not in st.session_state:
        st.session_state["timeline_mode"] = TIMELINE_LIVE
    is_live = st.session_state["timeline_mode"] == TIMELINE_LIVE

    try:
        backend = get_cached_backend(db_path, live_mode=is_live)
        date_bounds = cached_date_bounds(backend)
    except FileNotFoundError as err:
        with st.sidebar:
            from auth import render_user_badge
            render_user_badge(user)
        _render_missing_db(err)
        return

    controls = render_sidebar_controls(
        date_bounds, backend=backend, user=user, allowed=permitted, dark_mode=dark_mode
    )
    mode = controls["mode"]

    # Kiểm tra quyền phía máy chủ (phòng trường hợp session_state bị sửa tay)
    if not can_access_mode(user["role"], mode):
        st.error("Tài khoản của bạn không có quyền truy cập chế độ này.")
        return

    kpis = cached_executive_kpis(backend)
    render_page_header(
        is_live=str(kpis.get("watermark_date", ""))[:10] > "2024-12-31",
        watermark=str(kpis.get("watermark_date", "—"))[:10],
        mode_label=MODES_CONFIG[mode]["label"],
    )
    render_executive_kpi_header(kpis, dark_mode=dark_mode)

    if mode == "business":
        render_business_storytelling_tabs(
            backend=backend,
            dark_mode=dark_mode,
            date_range=(controls["start_date"], controls["end_date"]),
        )
    else:
        render_technical_governance_tabs(backend=backend, dark_mode=dark_mode)

    st.markdown(
        """
        <div class="p8-footer">
            <b>Nhóm 8 · IT5425 · Trường CNTT &amp; Truyền thông — Đại học Bách khoa Hà Nội</b><br>
            Medallion Lakehouse DuckDB · Chuẩn trực quan Stephen Few, Edward Tufte &amp; Cole Knaflic
        </div>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------------------
# 3. ĐIỂM VÀO CHƯƠNG TRÌNH
# ------------------------------------------------------------------------------
def main():
    """Điểm khởi chạy chính khi vận hành ứng dụng Streamlit."""
    if HAS_STREAMLIT:
        st.set_page_config(
            page_title="Vĩ Mô & Thị Trường Tài Chính | IT5425 - Nhóm 8",
            page_icon="📈",
            layout="wide",
            initial_sidebar_state="expanded",
        )
        render_main_dashboard()
    else:
        print("Ung dung yeu cau thu vien streamlit. Chay: streamlit run src/08_web_dashboard/app.py")


if __name__ == "__main__":
    main()
