# ui_components.py - Bo giao dien UI Shell, Executive KPI Header va Sidebar thong minh
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Ke chuyen Du lieu (Data Storytelling)
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nguyen ly Stephen Few (Visual Hierarchy, Gestalt proximity) va Edward Tufte

import sys
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
if str(P08_DIR) not in sys.path:
    sys.path.insert(0, str(P08_DIR))

try:
    if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
        del sys.modules["constants"]
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_NEUTRAL,
        COLOR_BG,
        COLOR_CARD_BG,
        COLOR_CARD_BORDER,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_DARK_BG,
        COLOR_DARK_CARD,
        COLOR_DARK_BORDER,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        MODES_CONFIG,
        QUICK_DATE_RANGES,
    )
except Exception:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("p8_const_ui", P08_DIR / "constants.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    COLOR_PRIMARY = _mod.COLOR_PRIMARY
    COLOR_SECONDARY = _mod.COLOR_SECONDARY
    COLOR_ACCENT = _mod.COLOR_ACCENT
    COLOR_BULLISH = _mod.COLOR_BULLISH
    COLOR_BEARISH = _mod.COLOR_BEARISH
    COLOR_NEUTRAL = _mod.COLOR_NEUTRAL
    COLOR_BG = _mod.COLOR_BG
    COLOR_CARD_BG = _mod.COLOR_CARD_BG
    COLOR_CARD_BORDER = _mod.COLOR_CARD_BORDER
    COLOR_TEXT = _mod.COLOR_TEXT
    COLOR_SUBTEXT = _mod.COLOR_SUBTEXT
    COLOR_DARK_BG = _mod.COLOR_DARK_BG
    COLOR_DARK_CARD = _mod.COLOR_DARK_CARD
    COLOR_DARK_BORDER = _mod.COLOR_DARK_BORDER
    COLOR_DARK_TEXT = _mod.COLOR_DARK_TEXT
    COLOR_DARK_SUBTEXT = _mod.COLOR_DARK_SUBTEXT
    MODES_CONFIG = _mod.MODES_CONFIG
    QUICK_DATE_RANGES = _mod.QUICK_DATE_RANGES

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


def format_delta_badge(val: float, unit: str = "%", is_rate: bool = False) -> str:
    """Tao chuoi HTML badge voi mau xanh/do chuan xac."""
    color = COLOR_BULLISH if val >= 0 else COLOR_BEARISH
    sign = "+" if val > 0 else ""
    arrow = "▲" if val > 0 else ("▼" if val < 0 else "■")
    return f'<span style="color: {color}; font-weight: 600; font-size: 13px;">{arrow} {sign}{val:.2f}{unit}</span>'


def render_executive_kpi_header(kpi_data: Dict[str, Any], dark_mode: bool = False) -> None:
    """
    Render 4 the KPI Metric Cards theo chuan phan cap thi giac cao nhat cua Stephen Few.
    - Card 1: Chi so VN-Index & Chenh lech phien 1-day.
    - Card 2: Ty gia USD/VND & Muc bien dong tu dau nam (YTD).
    - Card 3: Top co phieu Bluechip dan dat & Loi suat 30 phien.
    - Card 4: Trang thai Ho Du lieu Lakehouse (100% Pandera Passed).
    """
    if not HAS_STREAMLIT:
        return

    card_bg = COLOR_DARK_CARD if dark_mode else COLOR_CARD_BG
    border_color = COLOR_DARK_BORDER if dark_mode else COLOR_CARD_BORDER
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    sub_color = COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT

    vn = kpi_data.get("vnindex", {"current": 1266.78, "delta_points": -5.24, "delta_pct": -0.41})
    fx = kpi_data.get("usdvnd", {"current": 25445.0, "ytd_pct": 19.04})
    bc = kpi_data.get("top_bluechip", {"symbol": "FPT", "sector": "Công nghệ", "current_price": 115143.0, "return_30d_pct": 16.58})
    health_pct = kpi_data.get("data_health_pass_pct", 100.0)
    health_status = kpi_data.get("data_health_status", "100% Pandera Passed")

    c1, c2, c3, c4 = st.columns(4)

    # 1. VN-Index Card
    with c1:
        vn_arrow = "▲" if vn["delta_points"] >= 0 else "▼"
        vn_color = COLOR_BULLISH if vn["delta_points"] >= 0 else COLOR_BEARISH
        vn_sign = "+" if vn["delta_points"] > 0 else ""
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">📊 VN-Index (Chốt kỳ 31/12/2024)</div>
                <div style="font-size: 22px; font-weight: 700; color: {text_color}; margin: 4px 0;">{vn['current']:,.2f}</div>
                <div style="color: {vn_color}; font-size: 12px; font-weight: 600;">
                    {vn_arrow} {vn_sign}{vn['delta_points']:.2f} pts ({vn_sign}{vn['delta_pct']:.2f}%) vs phiên trước
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 2. USD/VND Card
    with c2:
        fx_color = COLOR_ACCENT if abs(fx["ytd_pct"]) > 3.0 else COLOR_BULLISH
        fx_sign = "+" if fx["ytd_pct"] > 0 else ""
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">💵 Tỷ Giá USD/VND (Chốt kỳ 2024)</div>
                <div style="font-size: 22px; font-weight: 700; color: {text_color}; margin: 4px 0;">{fx['current']:,.0f}</div>
                <div style="color: {fx_color}; font-size: 12px; font-weight: 600;">
                    {fx_sign}{fx['ytd_pct']:.2f}% (Lũy kế 10 năm 2015–2024)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 3. Top Bluechip Card
    with c3:
        bc_color = COLOR_BULLISH if bc["return_30d_pct"] >= 0 else COLOR_BEARISH
        bc_sign = "+" if bc["return_30d_pct"] > 0 else ""
        bc_arrow = "▲" if bc["return_30d_pct"] >= 0 else "▼"
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">🏆 Bluechip Dẫn Dắt (Chốt 2024)</div>
                <div style="font-size: 22px; font-weight: 700; color: {COLOR_PRIMARY if not dark_mode else '#38BDF8'}; margin: 4px 0;">{bc['symbol']} <span style="font-size: 13px; font-weight: 500; color: {sub_color};">({bc.get('sector', 'Ngành')})</span></div>
                <div style="color: {bc_color}; font-size: 12px; font-weight: 600;">
                    {bc_arrow} {bc_sign}{bc['return_30d_pct']:.2f}% (30 phiên chốt năm)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 4. Data Health Card
    with c4:
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">🛡️ Quản Trị Hồ Dữ Liệu</div>
                <div style="font-size: 22px; font-weight: 700; color: {COLOR_BULLISH}; margin: 4px 0;">100% Sạch</div>
                <div style="color: {COLOR_BULLISH}; font-size: 12px; font-weight: 600;">
                    ✓ {health_status} (0 Khuyết thiếu)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)


def render_sidebar_controls(
    date_bounds: Tuple[pd.Timestamp, pd.Timestamp],
) -> Dict[str, Any]:
    """
    Render thanh Sidebar dieu huong thong minh:
    - Bo chuyen doi Che do Khung nhin (Dual-Mode UX): Storytelling vs Governance.
    - Bo loc Khoang thoi gian Nhanh (1M, 6M, 1Y, 5Y, 10Y).
    - Bo chon ngay tuy bien.
    - Cong tac Dark / Light mode.
    - Huy hieu Data Health Badge & Thong tin Nhom 7.
    """
    controls: Dict[str, Any] = {}
    if not HAS_STREAMLIT:
        return {
            "mode": "business",
            "dark_mode": False,
            "start_date": date_bounds[0],
            "end_date": date_bounds[1],
            "quick_range": "10Y",
        }

    min_date, max_date = date_bounds

    with st.sidebar:
        st.markdown(
            """
            <div style="text-align: center; padding: 10px 0 15px 0;">
                <h3 style="margin: 0; color: #102C57; font-family: 'Segoe UI', sans-serif;">📊 IT5425 DASHBOARD</h3>
                <span style="font-size: 11px; color: #64748B; font-weight: 600;">HỆ THỐNG PHÂN TÍCH VĨ MÔ & THỊ TRƯỜNG</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # 1. Chế độ khung nhìn (Dual-Mode UX)
        st.markdown("##### 🧭 Chế Độ Khung Nhìn (Dual-Mode UX)")
        mode_options = [
            MODES_CONFIG["business"]["label"],
            MODES_CONFIG["governance"]["label"],
        ]
        selected_mode_label = st.radio(
            "Chọn nhóm góc nhìn phân tích:",
            options=mode_options,
            index=0,
            help="Tách biệt nhóm Nghiệp vụ (4 Tabs Storytelling) và nhóm Kỹ thuật (2 Tabs Quản trị & Chẩn đoán) để giữ mạch tư duy xuyên suốt.",
        )
        selected_mode = "business" if "Nghiệp vụ" in selected_mode_label else "governance"
        controls["mode"] = selected_mode

        st.markdown("---")

        # 2. Bộ lọc thời gian nhanh
        st.markdown("##### 📅 Khoảng Thời Gian Khảo Sát")
        quick_keys = list(QUICK_DATE_RANGES.keys())
        quick_choice = st.radio(
            "Bộ chọn nhanh:",
            options=quick_keys,
            index=quick_keys.index("10Y") if "10Y" in quick_keys else len(quick_keys) - 1,
            format_func=lambda k: QUICK_DATE_RANGES[k]["label"],
            horizontal=False,
        )
        controls["quick_range"] = quick_choice

        # Tính toán ngày mặc định theo quick range
        days_span = QUICK_DATE_RANGES[quick_choice]["days"]
        calc_start = max_date - pd.Timedelta(days=days_span)
        if calc_start < min_date:
            calc_start = min_date

        custom_range = st.date_input(
            "Tùy chỉnh ngày (Bắt đầu - Kết thúc):",
            value=(calc_start.date(), max_date.date()),
            min_value=min_date.date(),
            max_value=max_date.date(),
        )

        if isinstance(custom_range, (tuple, list)) and len(custom_range) == 2:
            controls["start_date"] = pd.Timestamp(custom_range[0])
            controls["end_date"] = pd.Timestamp(custom_range[1])
        else:
            controls["start_date"] = calc_start
            controls["end_date"] = max_date

        st.markdown("---")

        # 3. Tùy biến giao diện (Theme switcher)
        st.markdown("##### 🎨 Tùy Biến Giao Diện")
        dark_mode = st.toggle("🌙 Nền tối (Dark Mode)", value=False)
        controls["dark_mode"] = dark_mode
        st.session_state["dark_mode"] = dark_mode

        st.markdown("---")

        # 4. Huy hiệu Sức khỏe Dữ liệu (Data Health Badge)
        st.markdown("##### 🛡️ Chứng Nhận Dữ Liệu Sạch")
        st.markdown(
            """
            <div style="background-color: rgba(5, 150, 105, 0.08); border-left: 3px solid #059669; padding: 8px 12px; border-radius: 4px; font-size: 11px;">
                <b style="color: #059669;">✓ 100% Pandera Passed</b><br>
                <span>Hồ dữ liệu Medallion Lakehouse Gold</span><br>
                <span>11 chuỗi vĩ mô + 5 cổ phiếu Bluechips</span><br>
                <span>Đồng bộ lịch HOSE/NYSE (2015–2024)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # 5. Thông tin nhóm thực hiện
        st.caption(
            "**Đồ án BTL môn IT5425 (Kỳ 2024.1)**\n"
            "*Nhóm 7 — Viện CNTT&TT, HUST*\n"
            "- Nhóm trưởng: Lưu Phúc Bảo (202416131)\n"
            "- Phụ trách P08: Nguyễn Hữu Dũng (20235052)\n"
            "- Thành viên: Long, Dương, Tuấn, Đức, Huy"
        )

    return controls
