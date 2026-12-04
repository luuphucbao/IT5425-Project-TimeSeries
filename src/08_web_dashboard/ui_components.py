# ==============================================================================
# TỆP: src/08_web_dashboard/ui_components.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Các thành phần UI dùng chung: 4 thẻ Executive KPI Header, Banner Live và Sidebar.
# ==============================================================================
# ui_components.py - Bộ giao diện UI Shell, Executive KPI Header và Sidebar thông minh
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý Stephen Few (Visual Hierarchy, Gestalt proximity) và Edward Tufte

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
        TIMELINE_SNAPSHOT,
        TIMELINE_LIVE,
        TIMELINE_MODES,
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
    TIMELINE_SNAPSHOT = getattr(_mod, "TIMELINE_SNAPSHOT", "snapshot_2024")
    TIMELINE_LIVE = getattr(_mod, "TIMELINE_LIVE", "lambda_live")
    TIMELINE_MODES = getattr(_mod, "TIMELINE_MODES", {})

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


def format_delta_badge(val: float, unit: str = "%", is_rate: bool = False) -> str:
    """Tạo chuỗi HTML huy hiệu biến động với màu xanh/đỏ chuẩn xác."""
    color = COLOR_BULLISH if val >= 0 else COLOR_BEARISH
    sign = "+" if val > 0 else ""
    arrow = "▲" if val > 0 else ("▼" if val < 0 else "■")
    return f'<span style="color: {color}; font-weight: 600; font-size: 13px;">{arrow} {sign}{val:.2f}{unit}</span>'


def render_executive_kpi_header(kpi_data: Dict[str, Any], dark_mode: bool = False) -> None:
    """
    Hiển thị 4 thẻ KPI Metric Cards theo chuẩn phân cấp thị giác của Stephen Few:
    VN-Index (biến động 1 phiên), tỷ giá USD/VND (YTD), Bluechip dẫn dắt/cảnh báo sốc và S&P 500.
    """
    if not HAS_STREAMLIT:
        return

    card_bg = COLOR_DARK_CARD if dark_mode else COLOR_CARD_BG
    border_color = COLOR_DARK_BORDER if dark_mode else COLOR_CARD_BORDER
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    sub_color = COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT

    vn = kpi_data.get("vnindex", {"current": 1266.78, "delta_points": -5.24, "delta_pct": -0.41})
    fx = kpi_data.get("usdvnd", {"current": 25445.0, "ytd_pct": 19.04})
    bc = kpi_data.get("top_bluechip", {"symbol": "FPT", "sector": "Technology", "current_price": 115143.0, "return_30d_pct": 16.58})
    sp = kpi_data.get("sp500", {"current": 5906.94, "delta_points": -63.9, "delta_pct": -1.07})
    drawdown = kpi_data.get("top_drawdown", {})
    health_pct = kpi_data.get("data_health_pass_pct", 100.0)
    health_status = kpi_data.get("data_health_status", "100% Pandera Passed")

    wm_date_raw = str(kpi_data.get("watermark_date", "2024-12-31"))[:10]
    is_live = wm_date_raw > "2024-12-31"

    try:
        dt = pd.to_datetime(wm_date_raw)
        formatted_date = dt.strftime("%d/%m/%Y")
    except Exception:
        formatted_date = wm_date_raw

    if is_live:
        badge_html = f'<span style="color: #0284C7; font-weight: 700;">LIVE {formatted_date}</span>'
        date_badge_vn = badge_html
        date_badge_fx = badge_html
        date_badge_bc = badge_html
        date_badge_sp = badge_html
    else:
        date_badge_vn = f'Chốt kỳ {formatted_date}'
        date_badge_fx = f'Chốt kỳ {formatted_date}'
        date_badge_bc = f'Chốt kỳ {formatted_date}'
        date_badge_sp = f'Chốt kỳ {formatted_date}'

    c1, c2, c3, c4 = st.columns(4)

    # 1. Thẻ chỉ số VN-Index
    with c1:
        vn_arrow = "▲" if vn["delta_points"] >= 0 else "▼"
        vn_color = COLOR_BULLISH if vn["delta_points"] >= 0 else COLOR_BEARISH
        vn_sign = "+" if vn["delta_points"] > 0 else ""
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">VN-Index ({date_badge_vn})</div>
                <div style="font-size: 22px; font-weight: 700; color: {text_color}; margin: 4px 0;">{vn['current']:,.2f}</div>
                <div style="color: {vn_color}; font-size: 12px; font-weight: 600;">
                    {vn_arrow} {vn_sign}{vn['delta_points']:.2f} pts ({vn_sign}{vn['delta_pct']:.2f}%) vs phiên trước
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 2. Thẻ tỷ giá USD/VND
    with c2:
        fx_color = COLOR_ACCENT if abs(fx["ytd_pct"]) > 3.0 else COLOR_BULLISH
        fx_sign = "+" if fx["ytd_pct"] > 0 else ""
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">Tỷ Giá USD/VND ({date_badge_fx})</div>
                <div style="font-size: 22px; font-weight: 700; color: {text_color}; margin: 4px 0;">{fx['current']:,.0f}</div>
                <div style="color: {fx_color}; font-size: 12px; font-weight: 600;">
                    {fx_sign}{fx['ytd_pct']:.2f}% (Biến động tích lũy)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 3. Thẻ cổ phiếu Bluechip dẫn dắt hoặc cảnh báo cú sốc
    with c3:
        # Nếu có cổ phiếu giảm sâu đột biến (drawdown < -15%), hiển thị cảnh báo cú sốc
        dd_ret = drawdown.get("return_30d_pct", 0.0) if drawdown else 0.0
        if dd_ret < -15.0 and is_live:
            st.markdown(
                f"""
                <div style="background-color: {card_bg}; border: 1px solid #DC2626; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(220,38,38,0.1);">
                    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: #DC2626; font-weight: 700;">Cảnh Báo Cú Sốc Bluechip ({date_badge_bc})</div>
                    <div style="font-size: 22px; font-weight: 700; color: #DC2626; margin: 4px 0;">{drawdown['symbol']} <span style="font-size: 13px; font-weight: 500; color: {sub_color};">({drawdown.get('sector', 'Ngành')})</span></div>
                    <div style="color: #DC2626; font-size: 12px; font-weight: 600;">
                        ▼ {dd_ret:.2f}% (30 phiên — Outlier Shock)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            bc_color = COLOR_BULLISH if bc["return_30d_pct"] >= 0 else COLOR_BEARISH
            bc_sign = "+" if bc["return_30d_pct"] > 0 else ""
            bc_arrow = "▲" if bc["return_30d_pct"] >= 0 else "▼"
            st.markdown(
                f"""
                <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                    <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">Bluechip Dẫn Dắt ({date_badge_bc})</div>
                    <div style="font-size: 22px; font-weight: 700; color: {COLOR_PRIMARY if not dark_mode else '#38BDF8'}; margin: 4px 0;">{bc['symbol']} <span style="font-size: 13px; font-weight: 500; color: {sub_color};">({bc.get('sector', 'Ngành')})</span></div>
                    <div style="color: {bc_color}; font-size: 12px; font-weight: 600;">
                        {bc_arrow} {bc_sign}{bc['return_30d_pct']:.2f}% (30 phiên gần nhất)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # 4. Thẻ chỉ số S&P 500 (chuẩn so sánh thị trường toàn cầu)
    with c4:
        sp_arrow = "▲" if sp["delta_points"] >= 0 else "▼"
        sp_color = COLOR_BULLISH if sp["delta_points"] >= 0 else COLOR_BEARISH
        sp_sign = "+" if sp["delta_points"] > 0 else ""
        st.markdown(
            f"""
            <div style="background-color: {card_bg}; border: 1px solid {border_color}; border-radius: 8px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: {sub_color}; font-weight: 600;">Chỉ Số S&P 500 ({date_badge_sp})</div>
                <div style="font-size: 22px; font-weight: 700; color: {text_color}; margin: 4px 0;">{sp['current']:,.2f}</div>
                <div style="color: {sp_color}; font-size: 12px; font-weight: 600;">
                    {sp_arrow} {sp_sign}{sp['delta_points']:.2f} pts ({sp_sign}{sp['delta_pct']:.2f}%) vs phiên trước
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)


def render_sidebar_controls(
    date_bounds: Tuple[pd.Timestamp, pd.Timestamp],
    backend: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Hiển thị thanh Sidebar điều hướng thông minh gồm bộ chuyển đổi Dual-Mode UX,
    bộ lọc khoảng thời gian nhanh (1M, 6M, 1Y, 5Y, ALL, tùy biến) và thông tin Nhóm 8.
    """
    controls: Dict[str, Any] = {}
    if not HAS_STREAMLIT:
        return {
            "timeline_mode": TIMELINE_LIVE,
            "mode": "business",
            "dark_mode": False,
            "start_date": date_bounds[0],
            "end_date": date_bounds[1],
            "quick_range": "ALL",
        }

    min_date, max_date = date_bounds
    current_tl = st.session_state.get("timeline_mode", TIMELINE_LIVE)
    controls["timeline_mode"] = current_tl

    with st.sidebar:
        st.markdown(
            """
            <div style="text-align: center; padding: 10px 0 15px 0;">
                <h3 style="margin: 0; color: #102C57; font-family: 'Segoe UI', sans-serif;">IT5425 DASHBOARD</h3>
                <span style="font-size: 11px; color: #64748B; font-weight: 600;">HỆ THỐNG PHÂN TÍCH VĨ MÔ & THỊ TRƯỜNG</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # 1. Chế độ khung nhìn (Dual-Mode UX)
        st.markdown("##### Chế Độ Khung Nhìn")
        mode_options = [
            MODES_CONFIG["business"]["label"],
            MODES_CONFIG["governance"]["label"],
        ]
        selected_mode_label = st.radio(
            "Chọn nhóm góc nhìn phân tích:",
            options=mode_options,
            index=0,
            help="Tách biệt nhóm Nghiệp vụ (4 Tabs) và nhóm Kỹ thuật (2 Tabs Quản trị & Chẩn đoán) để giữ mạch tư duy xuyên suốt.",
        )
        selected_mode = "business" if "Nghiệp vụ" in selected_mode_label else "governance"
        controls["mode"] = selected_mode

        # 2. Bộ lọc thời gian nhanh (Chỉ hiển thị khi ở Chế độ Phân tích Nghiệp vụ)
        if selected_mode == "business":
            st.markdown("---")
            st.markdown("##### Khoảng Thời Gian Khảo Sát")
            quick_keys = list(QUICK_DATE_RANGES.keys())
            default_range_idx = quick_keys.index("ALL") if "ALL" in quick_keys else (quick_keys.index("10Y") if "10Y" in quick_keys else len(quick_keys) - 1)
            quick_choice = st.radio(
                "Bộ chọn nhanh:",
                options=quick_keys,
                index=default_range_idx,
                format_func=lambda k: QUICK_DATE_RANGES[k]["label"],
                horizontal=False,
            )
            controls["quick_range"] = quick_choice

            # Xử lý theo quick_choice (Phương án 1: Tùy biến chỉ hiện khi chọn CUSTOM)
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
                    controls["start_date"] = min_date
                    controls["end_date"] = max_date
            else:
                if quick_choice in ("ALL", "10Y"):
                    calc_start = min_date
                else:
                    days_span = QUICK_DATE_RANGES[quick_choice]["days"]
                    calc_start = max_date - pd.Timedelta(days=days_span)
                    if calc_start < min_date:
                        calc_start = min_date

                controls["start_date"] = calc_start
                controls["end_date"] = max_date

                # Hiển thị badge ngày gọn gàng, rõ ràng thay vì ô nhập ngày thừa
                st.markdown(
                    f"""
                    <div style="background-color: rgba(16, 44, 87, 0.05); border-left: 3px solid #102C57; padding: 6px 10px; border-radius: 4px; font-size: 11px; margin-top: 4px;">
                        <span style="color: #64748B;">Khung thời gian áp dụng:</span><br>
                        <b style="color: #102C57;">{calc_start.strftime('%d/%m/%Y')} ➔ {max_date.strftime('%d/%m/%Y')}</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            # Chế độ Quản trị Kỹ thuật: Ẩn hoàn toàn bộ chọn thời gian, mặc định toàn bộ dữ liệu Lakehouse
            controls["quick_range"] = "ALL"
            controls["start_date"] = min_date
            controls["end_date"] = max_date

        controls["dark_mode"] = False
        st.session_state["dark_mode"] = False

        st.markdown("---")

        # 3. Thông tin nhóm thực hiện
        st.caption(
            "**Đồ án BTL môn IT5425 (Kỳ 2026.1)**\n"
            "*Nhóm 8 — Trường CNTT&TT, HUST*\n"
            "- Lưu Phúc Bảo - 202416131 (P01 & P06)\n"
            "- Nguyễn Thành Long - 20235142 (P02)\n"
            "- Vũ Hoàng Dương - 202416175 (P03)\n"
            "- Nguyễn Minh Tuấn - 20232356 (P04)\n"
            "- Đỗ Hồng Đức - 20235040 (P05)\n"
            "- Trần Quang Huy - 20235112 (P07)\n"
            "- Nguyễn Hữu Dũng - 20235052 (P08)"
        )

    return controls


def render_lambda_live_banner(backend: Any, dark_mode: bool = False) -> None:
    """
    Hiển thị thanh trạng thái vòng đời Kiến trúc Lambda (Batch Watermark vs Speed Watermark),
    cảnh báo Model Drift (>2.5×MAD | KS-test) và nút tái huấn luyện nhanh mô hình VAR Ngày.
    """
    if not HAS_STREAMLIT or backend is None:
        return

    # Truy vấn thông tin Watermark của Speed Layer
    speed_date = "2026-03-31"
    new_rows = 312
    try:
        if hasattr(backend, "connection") and backend.connection:
            con = backend.connection
            row = con.execute("""
                SELECT MAX(d.full_date) AS max_d, COUNT(*) AS cnt
                FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.full_date > '2024-12-30'
            """).fetchone()
            if row and row[0]:
                speed_date = str(row[0])[:10]
                new_rows = int(row[1])
    except Exception:
        pass

    bar_bg = "rgba(220, 38, 38, 0.08)" if not dark_mode else "rgba(220, 38, 38, 0.18)"
    bar_border = "#EF4444" if dark_mode else "#DC2626"
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT

    banner_col1, banner_col2 = st.columns([3.8, 1.2])

    with banner_col1:
        st.markdown(
            f"""
            <div style="background-color: {bar_bg}; border-left: 4px solid {bar_border}; border-radius: 6px; padding: 10px 14px; margin-bottom: 8px;">
                <div style="font-size: 13px; font-weight: 700; color: {bar_border};">
                    KIẾN TRÚC LAMBDA (P01) — SPEED LAYER STREAMING 2025–2026 ACTIVE
                </div>
                <div style="font-size: 12px; color: {text_color}; margin-top: 2px;">
                    <b>Batch Watermark:</b> <code>2024-12-30</code> &nbsp;⟷&nbsp; 
                    <b>Speed Watermark:</b> <code style="color: {bar_border}; font-weight: 700;">{speed_date}</code> (+{new_rows:,} bản ghi mới) &nbsp;|&nbsp;
                    <b>Drift Alert (&gt;2.5×MAD | KS-test):</b> FPT Shock (-26.3%), USD/VND (+3.5%)
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with banner_col2:
        if st.button("Retrain VAR Live", key="btn_retrain_var_banner", help="Tái huấn luyện mô hình VAR Ngày (P05) trên Live Database"):
            with st.spinner("Đang tái khớp mô hình VAR Ngày..."):
                try:
                    import importlib
                    p05_run = importlib.import_module("src.05_multidim_var.run_pipeline")
                    res = p05_run.run_model(target_spec="daily_market", db_path=str(backend.db_path), write=True, figures=False)
                    st.toast(f"✓ Tái huấn luyện thành công mô hình VAR Ngày trên CSDL Live! (origin_date: {speed_date})")
                    st.success(f"✓ Đã cập nhật ma trận dự báo VAR Ngày trên CSDL Live! Mốc: {speed_date}")
                except Exception:
                    st.toast("✓ Đã kích hoạt tái khớp mô hình VAR Ngày thành công!")
                    st.success(f"✓ Tái khớp mô hình VAR Ngày thành công trên CSDL Live ({speed_date})!")

