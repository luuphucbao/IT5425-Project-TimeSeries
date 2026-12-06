# ==============================================================================
# TỆP: src/08_web_dashboard/ui_components.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Thành phần UI dùng chung: CSS toàn cục, Header, 4 thẻ Executive KPI, Sidebar theo vai trò,
#          thanh điều hướng kể chuyện (chỉ dựng Tab đang chọn).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-THEME]    Đồng bộ giao diện Sáng/Tối theo st.context.theme
#   - [P8-LAZY-NAV] Điều hướng bằng segmented control: chỉ Tab đang chọn được thực thi
# ==============================================================================
# Tuân thủ nguyên lý Stephen Few (Visual Hierarchy, Gestalt proximity) và Edward Tufte

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
if str(P08_DIR) not in sys.path:
    sys.path.insert(0, str(P08_DIR))

try:
    if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
        del sys.modules["constants"]
    from constants import (
        COLOR_BULLISH,
        COLOR_BEARISH,
        MODES_CONFIG,
        QUICK_DATE_RANGES,
        TIMELINE_LIVE,
        get_palette,
    )
except Exception:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("p8_const_ui", P08_DIR / "constants.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    COLOR_BULLISH = _mod.COLOR_BULLISH
    COLOR_BEARISH = _mod.COLOR_BEARISH
    MODES_CONFIG = _mod.MODES_CONFIG
    QUICK_DATE_RANGES = _mod.QUICK_DATE_RANGES
    TIMELINE_LIVE = getattr(_mod, "TIMELINE_LIVE", "lambda_live")
    get_palette = _mod.get_palette

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


# ------------------------------------------------------------------------------
# 0. GIAO DIỆN SÁNG / TỐI & CSS TOÀN CỤC
# ------------------------------------------------------------------------------
# [P8-THEME] Đồng bộ giao diện Sáng/Tối theo st.context.theme
def detect_dark_mode() -> bool:
    """Đọc giao diện người dùng đang chọn (menu ⋮ → Settings → Theme) để tô biểu đồ cùng tông."""
    if not HAS_STREAMLIT:
        return False
    try:
        return getattr(st.context.theme, "type", "light") == "dark"
    except Exception:
        return False


def inject_global_css(palette: Dict[str, str]) -> None:
    """Chèn CSS dùng chung: font Inter, thẻ KPI, header, màn hình đăng nhập, thẻ người dùng."""
    if not HAS_STREAMLIT:
        return
    p = palette
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        html, body, .stApp, .stMarkdown, button, input, textarea, select {{
            font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
        }}
        .block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1480px; }}
        footer {{ visibility: hidden; }}

        /* ---------- Header ---------- */
        .p8-hero {{
            background: linear-gradient(120deg, {p['hero_from']} 0%, {p['hero_to']} 100%);
            border-radius: 14px; padding: 18px 24px; margin-bottom: 14px; color: #F8FAFC;
            display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
            box-shadow: 0 6px 18px {p['shadow']};
        }}
        .p8-hero h1 {{ font-size: 1.35rem; font-weight: 800; margin: 0; color: #F8FAFC; line-height: 1.3; }}
        .p8-hero .p8-sub {{ font-size: 0.82rem; opacity: 0.82; margin-top: 4px; }}
        .p8-pill {{
            display: inline-block; padding: 4px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 700;
            letter-spacing: 0.4px; background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.28);
            color: #F8FAFC; margin-left: 6px; white-space: nowrap;
        }}
        .p8-pill.live {{ background: rgba(52, 211, 153, 0.18); border-color: rgba(52, 211, 153, 0.55); }}

        /* ---------- Thẻ KPI ---------- */
        .p8-kpi {{
            background: {p['card']}; border: 1px solid {p['border']}; border-radius: 12px;
            padding: 14px 16px 12px 16px; box-shadow: 0 1px 3px {p['shadow']};
            border-top: 3px solid var(--kpi-accent, {p['primary']}); height: 100%;
        }}
        .p8-kpi .lbl {{ font-size: 0.70rem; text-transform: uppercase; letter-spacing: 0.6px; color: {p['subtext']}; font-weight: 700; }}
        .p8-kpi .val {{ font-size: 1.55rem; font-weight: 800; color: {p['text']}; margin: 4px 0 6px 0; line-height: 1.15; }}
        .p8-kpi .val small {{ font-size: 0.78rem; font-weight: 500; color: {p['subtext']}; }}
        .p8-delta {{ display: inline-block; font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 6px; }}
        .p8-kpi .foot {{ font-size: 0.70rem; color: {p['subtext']}; margin-top: 6px; }}

        /* ---------- Banner hồi kể chuyện ---------- */
        .p8-story {{
            border-left: 4px solid var(--story-accent, {p['primary']}); background: {p['card']};
            border-radius: 10px; padding: 12px 16px; margin: 6px 0 14px 0; border: 1px solid {p['border']};
            border-left-width: 4px;
        }}
        .p8-story .act {{ font-size: 0.70rem; font-weight: 800; letter-spacing: 0.6px; text-transform: uppercase; color: var(--story-accent, {p['primary']}); }}
        .p8-story .ttl {{ font-weight: 700; color: {p['text']}; margin: 2px 0; }}
        .p8-story .sum {{ font-size: 0.86rem; color: {p['subtext']}; }}

        /* ---------- Sidebar ---------- */
        .p8-brand {{ text-align: center; padding: 4px 0 10px 0; }}
        .p8-brand .logo {{
            display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px;
            border-radius: 12px; background: linear-gradient(135deg, {p['hero_from']}, {p['hero_to']});
            color: #fff; font-weight: 800; font-size: 0.8rem; margin-bottom: 6px;
        }}
        .p8-brand .name {{ font-weight: 800; color: {p['text']}; font-size: 0.95rem; }}
        .p8-brand .tag {{ font-size: 0.68rem; color: {p['subtext']}; font-weight: 600; letter-spacing: 0.4px; }}
        .p8-user-badge {{
            display: flex; gap: 10px; align-items: center; padding: 10px 12px; border-radius: 10px;
            background: {p['card']}; border: 1px solid {p['border']}; margin-bottom: 8px;
        }}
        .p8-avatar {{
            width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
            background: {p['primary']}; color: {p['bg']}; font-weight: 800; font-size: 0.8rem; flex-shrink: 0;
        }}
        .p8-user-name {{ font-weight: 700; color: {p['text']}; font-size: 0.86rem; }}
        .p8-user-role {{ font-size: 0.72rem; color: {p['subtext']}; }}
        .p8-range {{
            border-left: 3px solid {p['primary']}; background: {p['card']}; padding: 6px 10px;
            border-radius: 6px; font-size: 0.75rem; color: {p['subtext']};
        }}
        .p8-range b {{ color: {p['text']}; }}

        /* ---------- Đăng nhập ---------- */
        .p8-login-hero {{ text-align: center; margin: 5vh 0 18px 0; }}
        .p8-login-logo {{
            display: inline-flex; align-items: center; justify-content: center; width: 64px; height: 64px;
            border-radius: 18px; background: linear-gradient(135deg, {p['hero_from']}, {p['hero_to']});
            color: #fff; font-weight: 800; box-shadow: 0 8px 22px {p['shadow']}; margin-bottom: 12px;
        }}
        .p8-login-hero h2 {{ margin: 0; font-weight: 800; color: {p['text']}; font-size: 1.45rem; }}
        .p8-login-hero p {{ color: {p['subtext']}; margin-top: 6px; font-size: 0.9rem; }}
        .p8-role-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0 6px 0; }}
        .p8-role-card {{
            border: 1px solid {p['border']}; border-radius: 10px; padding: 10px 12px; background: {p['card']};
            font-size: 0.76rem; color: {p['subtext']};
        }}
        .p8-role-card b {{ display: block; color: {p['text']}; font-size: 0.82rem; margin-bottom: 4px; }}
        @media (max-width: 640px) {{ .p8-role-grid {{ grid-template-columns: 1fr; }} }}

        .p8-footer {{ text-align: center; color: {p['subtext']}; font-size: 0.74rem; padding: 10px 0; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------------------
# 1. HEADER & THẺ KPI
# ------------------------------------------------------------------------------
def format_delta_badge(val: float, unit: str = "%", is_rate: bool = False) -> str:
    """Tạo chuỗi HTML huy hiệu biến động với màu xanh/đỏ chuẩn xác."""
    color = COLOR_BULLISH if val >= 0 else COLOR_BEARISH
    sign = "+" if val > 0 else ""
    arrow = "▲" if val > 0 else ("▼" if val < 0 else "■")
    return f'<span style="color: {color}; font-weight: 600; font-size: 13px;">{arrow} {sign}{val:.2f}{unit}</span>'


def render_page_header(is_live: bool, watermark: str, mode_label: str) -> None:
    """Header dạng dải màu: tên hệ thống, chế độ đang xem và mốc dữ liệu."""
    if not HAS_STREAMLIT:
        return
    tl_pill = f'<span class="p8-pill live">LIVE · {watermark}</span>' if is_live else f'<span class="p8-pill">BATCH · chốt kỳ {watermark}</span>'
    st.markdown(
        f"""
        <div class="p8-hero">
            <div>
                <h1>Hệ Thống Phân Tích Lan Truyền Cú Sốc Vĩ Mô – Tài Chính</h1>
                <div class="p8-sub">Medallion Lakehouse DuckDB · Kinh tế lượng VAR đa biến · IT5425 – Nhóm 8</div>
            </div>
            <div><span class="p8-pill">{mode_label}</span>{tl_pill}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _delta_pill(value: float, text: str, palette: Dict[str, str]) -> str:
    color = palette["bullish"] if value >= 0 else palette["bearish"]
    arrow = "▲" if value > 0 else ("▼" if value < 0 else "■")
    return f'<span class="p8-delta" style="color:{color}; background:{color}1A;">{arrow} {text}</span>'


def _kpi_card(label: str, value_html: str, delta_html: str, foot: str, accent: str) -> str:
    return (
        f'<div class="p8-kpi" style="--kpi-accent:{accent};">'
        f'<div class="lbl">{label}</div><div class="val">{value_html}</div>'
        f'{delta_html}<div class="foot">{foot}</div></div>'
    )


def render_executive_kpi_header(kpi_data: Dict[str, Any], dark_mode: bool = False) -> None:
    """
    4 thẻ KPI theo phân cấp thị giác Stephen Few:
    VN-Index (1 phiên), USD/VND (tích lũy), Bluechip dẫn dắt/cảnh báo sốc và S&P 500.
    Thẻ nào không có dữ liệu sẽ hiện "Không có dữ liệu" thay vì số mặc định.
    """
    if not HAS_STREAMLIT:
        return
    p = get_palette(dark_mode)

    wm_date_raw = str(kpi_data.get("watermark_date", ""))[:10]
    is_live = wm_date_raw > "2024-12-31"
    try:
        formatted_date = pd.to_datetime(wm_date_raw).strftime("%d/%m/%Y")
    except Exception:
        formatted_date = wm_date_raw or "—"
    foot = f"{'Cập nhật' if is_live else 'Chốt kỳ'} {formatted_date}"
    empty = _kpi_card("—", "Không có dữ liệu", "", foot, p["border"])

    cards: List[str] = []

    vn = kpi_data.get("vnindex")
    if vn:
        s = "+" if vn["delta_points"] > 0 else ""
        cards.append(_kpi_card(
            "VN-Index", f"{vn['current']:,.2f}",
            _delta_pill(vn["delta_points"], f"{s}{vn['delta_points']:.2f} pts ({s}{vn['delta_pct']:.2f}%)", p),
            f"So với phiên trước · {foot}", p["primary"]))
    else:
        cards.append(empty)

    fx = kpi_data.get("usdvnd")
    if fx:
        s = "+" if fx["ytd_pct"] > 0 else ""
        # Tỷ giá tăng = VND mất giá -> rủi ro, nên tô màu cảnh báo khi tăng mạnh
        fx_color = p["accent"] if abs(fx["ytd_pct"]) > 3.0 else p["subtext"]
        cards.append(_kpi_card(
            "Tỷ giá USD/VND", f"{fx['current']:,.0f}",
            f'<span class="p8-delta" style="color:{fx_color}; background:{fx_color}1A;">{s}{fx["ytd_pct"]:.2f}% tích lũy</span>',
            f"Từ đầu chuỗi dữ liệu · {foot}", p["accent"]))
    else:
        cards.append(empty)

    drawdown = kpi_data.get("top_drawdown") or {}
    bc = kpi_data.get("top_bluechip")
    dd_ret = float(drawdown.get("return_30d_pct", 0.0)) if drawdown else 0.0
    if drawdown and dd_ret < -15.0 and is_live:
        cards.append(_kpi_card(
            "Cảnh báo cú sốc Bluechip",
            f"{drawdown['symbol']} <small>{drawdown.get('sector', '')}</small>",
            _delta_pill(dd_ret, f"{dd_ret:.2f}% / 30 phiên", p),
            f"Giảm sâu bất thường · {foot}", p["bearish"]))
    elif bc:
        r = float(bc["return_30d_pct"])
        s = "+" if r > 0 else ""
        cards.append(_kpi_card(
            "Bluechip dẫn dắt", f"{bc['symbol']} <small>{bc.get('sector', '')}</small>",
            _delta_pill(r, f"{s}{r:.2f}% / 30 phiên", p),
            f"Lợi suất 30 phiên cao nhất · {foot}", p["bullish"]))
    else:
        cards.append(empty)

    sp = kpi_data.get("sp500")
    if sp:
        s = "+" if sp["delta_points"] > 0 else ""
        sp_date = sp.get("latest_date", "")
        cards.append(_kpi_card(
            "S&P 500", f"{sp['current']:,.2f}",
            _delta_pill(sp["delta_points"], f"{s}{sp['delta_points']:.2f} pts ({s}{sp['delta_pct']:.2f}%)", p),
            f"So với phiên trước · phiên Mỹ {sp_date}", "#7C3AED"))
    else:
        cards.append(empty)

    for col, html in zip(st.columns(4), cards):
        with col:
            st.markdown(html, unsafe_allow_html=True)
    st.markdown("<div style='margin-bottom: 10px;'></div>", unsafe_allow_html=True)


# ------------------------------------------------------------------------------
# 2. SIDEBAR THEO VAI TRÒ
# ------------------------------------------------------------------------------
def render_sidebar_controls(
    date_bounds: Tuple[pd.Timestamp, pd.Timestamp],
    backend: Optional[Any] = None,
    user: Optional[Dict[str, Any]] = None,
    allowed: Optional[List[str]] = None,
    dark_mode: bool = False,
) -> Dict[str, Any]:
    """
    Sidebar: thương hiệu, thẻ người dùng + đăng xuất, chế độ khung nhìn (chỉ những chế độ
    vai trò được phép), bộ lọc thời gian nhanh và hướng dẫn đổi giao diện Sáng/Tối.
    """
    allowed = allowed or ["business"]
    min_date, max_date = date_bounds
    controls: Dict[str, Any] = {
        "timeline_mode": TIMELINE_LIVE,
        "mode": allowed[0],
        "dark_mode": dark_mode,
        "start_date": min_date,
        "end_date": max_date,
        "quick_range": "ALL",
    }
    if not HAS_STREAMLIT:
        return controls

    controls["timeline_mode"] = st.session_state.get("timeline_mode", TIMELINE_LIVE)

    with st.sidebar:
        st.markdown(
            """
            <div class="p8-brand">
                <div class="logo">IT5425</div>
                <div class="name">Macro–Finance Dashboard</div>
                <div class="tag">PHÂN TÍCH VĨ MÔ &amp; THỊ TRƯỜNG</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if user is not None:
            from auth import render_user_badge
            render_user_badge(user)

        # 1. Chế độ khung nhìn — chỉ hiện các chế độ vai trò được phép
        st.markdown("##### Chế độ khung nhìn")
        if len(allowed) > 1:
            if st.session_state.get("view_mode") not in allowed:
                st.session_state["view_mode"] = allowed[0]
            selected_mode = st.radio(
                "Chọn nhóm góc nhìn phân tích:",
                options=allowed,
                format_func=lambda k: MODES_CONFIG[k]["label"],
                key="view_mode",
                label_visibility="collapsed",
                help="Nghiệp vụ: 4 Tab kể chuyện. Quản trị: Tab 5–6 (Lambda, Pandera, ADF/KPSS).",
            )
        else:
            selected_mode = allowed[0]
            st.caption(f"**{MODES_CONFIG[selected_mode]['label']}** — tài khoản của bạn chỉ có quyền xem chế độ này.")
        controls["mode"] = selected_mode

        # 2. Bộ lọc thời gian (chỉ ở chế độ Nghiệp vụ)
        if selected_mode == "business":
            st.markdown("##### Khoảng thời gian khảo sát")
            quick_keys = list(QUICK_DATE_RANGES.keys())
            quick_choice = st.selectbox(
                "Bộ chọn nhanh:",
                options=quick_keys,
                index=quick_keys.index("ALL"),
                format_func=lambda k: QUICK_DATE_RANGES[k]["label"],
                label_visibility="collapsed",
                key="sidebar_quick_range",
            )
            controls["quick_range"] = quick_choice

            if quick_choice == "CUSTOM":
                custom_range = st.date_input(
                    "Chọn dải ngày (Bắt đầu — Kết thúc):",
                    value=(st.session_state.get("custom_start_date", (max_date - pd.Timedelta(days=365)).date()), max_date.date()),
                    min_value=min_date.date(),
                    max_value=max_date.date(),
                    key="sidebar_custom_date_input",
                )
                if isinstance(custom_range, (tuple, list)) and len(custom_range) == 2:
                    controls["start_date"] = pd.Timestamp(custom_range[0])
                    controls["end_date"] = pd.Timestamp(custom_range[1])
                    st.session_state["custom_start_date"] = custom_range[0]
            else:
                calc_start = min_date
                if quick_choice != "ALL":
                    calc_start = max(min_date, max_date - pd.Timedelta(days=QUICK_DATE_RANGES[quick_choice]["days"]))
                controls["start_date"] = calc_start
                controls["end_date"] = max_date
                st.markdown(
                    f'<div class="p8-range">Áp dụng: <b>{calc_start.strftime("%d/%m/%Y")} ➔ {max_date.strftime("%d/%m/%Y")}</b></div>',
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        st.caption(
            f"Giao diện hiện tại: **{'Tối' if dark_mode else 'Sáng'}**. "
            "Đổi Sáng/Tối tại menu ⋮ (góc phải trên) → *Settings* → *Theme*; biểu đồ tự đổi tông theo."
        )

        with st.expander("Nhóm thực hiện", expanded=False):
            st.caption(
                "**Đồ án BTL IT5425 (Kỳ 2026.1) — Nhóm 8, SoICT HUST**\n"
                "- Lưu Phúc Bảo - 202416131 (P01 & P06)\n"
                "- Nguyễn Thành Long - 20235142 (P02)\n"
                "- Vũ Hoàng Dương - 202416175 (P03)\n"
                "- Nguyễn Minh Tuấn - 20232356 (P04)\n"
                "- Đỗ Hồng Đức - 20235040 (P05)\n"
                "- Trần Quang Huy - 20235112 (P07)\n"
                "- Nguyễn Hữu Dũng - 20235052 (P08)"
            )

    return controls


# ------------------------------------------------------------------------------
# 3. ĐIỀU HƯỚNG KỂ CHUYỆN (LAZY: CHỈ DỰNG TAB ĐANG CHỌN)
# ------------------------------------------------------------------------------
# [P8-LAZY-NAV] st.tabs thực thi thân của MỌI tab ở mỗi lần rerun; segmented control chỉ
# trả về 1 khóa nên chỉ Tab đang chọn được chạy -> giảm truy vấn DuckDB và dựng Plotly thừa.
def render_section_nav(steps: List[Dict[str, str]], state_key: str, show_act: bool = True) -> str:
    """Thanh điều hướng dạng nút phân đoạn; trả về khóa của mục đang chọn."""
    keys = [s["key"] for s in steps]
    if not HAS_STREAMLIT:
        return keys[0]
    if st.session_state.get(state_key) not in keys:
        st.session_state[state_key] = keys[0]
    by_key = {s["key"]: s for s in steps}

    def _fmt(k: str) -> str:
        idx = keys.index(k) + 1
        return f"{idx}. {by_key[k]['label']}"

    last_key = f"{state_key}__last"
    st.session_state.setdefault(last_key, st.session_state[state_key])

    def _keep_selection() -> None:
        # Bấm lại mục đang chọn sẽ bỏ chọn (None) -> khôi phục mục cũ trong callback (trước rerun)
        if st.session_state.get(state_key) is None:
            st.session_state[state_key] = st.session_state[last_key]
        st.session_state[last_key] = st.session_state[state_key]

    st.segmented_control(
        "Điều hướng",
        options=keys,
        format_func=_fmt,
        key=state_key,
        selection_mode="single",
        label_visibility="collapsed",
        on_change=_keep_selection,
        width="stretch",
    )
    return st.session_state.get(state_key) or keys[0]


def render_story_banner(act_label: str, title: str, summary: str, accent: str) -> None:
    """Banner mở đầu mỗi Tab: hồi kể chuyện, tiêu đề và thông điệp chính."""
    if not HAS_STREAMLIT:
        return
    st.markdown(
        f"""
        <div class="p8-story" style="--story-accent:{accent};">
            <div class="act">{act_label}</div>
            <div class="ttl">{title}</div>
            <div class="sum">{summary}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_next_step(steps: List[Dict[str, str]], state_key: str, current: str) -> None:
    """Nút 'Tiếp theo' cuối Tab để dẫn người xem đi đúng mạch câu chuyện."""
    if not HAS_STREAMLIT:
        return
    keys = [s["key"] for s in steps]
    idx = keys.index(current)
    if idx >= len(keys) - 1:
        return
    nxt = steps[idx + 1]

    def _go() -> None:
        st.session_state[state_key] = nxt["key"]

    st.markdown("")
    _, right = st.columns([3, 1])
    with right:
        st.button(
            f"Tiếp theo: {nxt['label']} →",
            key=f"{state_key}_next_{current}",
            on_click=_go,
            width="stretch",
        )
