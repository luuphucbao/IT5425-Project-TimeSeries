# ==============================================================================
# TỆP: src/08_web_dashboard/tabs_business.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Luồng 4 Tab Chế độ Nghiệp vụ kể chuyện dữ liệu (Tab 1–4).
# ==============================================================================
# tabs_business.py - Chế độ 1: Phân tích Nghiệp vụ & Luồng Kể chuyện Dữ liệu 3 hồi (Cole Knaflic)
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

import sys
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import pandas as pd
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P04_DIR = PROJECT_ROOT / "src" / "04_decomposition"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
P06_DIR = PROJECT_ROOT / "src" / "06_market_viz"
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

for p in [str(PROJECT_ROOT), str(P08_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
        del sys.modules["constants"]
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_BULLISH,
        COLOR_BEARISH,
        SYSTEM_INDICATORS,
        STORYTELLING_ACTS,
        STORY_STEPS,
    )
except Exception:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("p8_const_biz", P08_DIR / "constants.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    COLOR_PRIMARY = _mod.COLOR_PRIMARY
    COLOR_SECONDARY = _mod.COLOR_SECONDARY
    COLOR_ACCENT = _mod.COLOR_ACCENT
    COLOR_BULLISH = _mod.COLOR_BULLISH
    STORY_STEPS = _mod.STORY_STEPS
    COLOR_BEARISH = _mod.COLOR_BEARISH
    SYSTEM_INDICATORS = _mod.SYSTEM_INDICATORS
    STORYTELLING_ACTS = _mod.STORYTELLING_ACTS

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

from ui_components import render_section_nav, render_story_banner, render_next_step


def _prepare_module_env(target_dir: Path, conflict_modules: list) -> None:
    """Xóa các module trùng tên (constants, visualizations, data_access) trong sys.modules để cách ly namespace."""
    for mod in conflict_modules:
        if mod in sys.modules:
            del sys.modules[mod]
    str_path = str(target_dir)
    if str_path in sys.path:
        sys.path.remove(str_path)
    sys.path.insert(0, str_path)


def _render_tab1_market(backend: Any, dark_mode: bool, date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]]) -> None:
    """Tab 1 (Hồi 1): Market Explorer của Phần 6."""
    try:
        # Lazy import component Phần 6 với môi trường namespace sạch
        _prepare_module_env(
            P06_DIR,
            ["constants", "market_explorer", "candlestick", "correlation", "distribution", "events_linked", "sector_performance"],
        )
        from market_explorer import render_market_explorer
        render_market_explorer(
            in_tab=True,
            db_path=str(backend.db_path) if hasattr(backend, "db_path") and backend.db_path else None,
            date_range=date_range,
            dark_mode=dark_mode,
        )
    except Exception as e:
        st.error(f"Lỗi khi tải giao diện Market Explorer (Phần 6): {e}")


def _render_tab2_decomposition(backend: Any, dark_mode: bool) -> None:
    """Tab 2 (Hồi 2): Robust STL & Chow test của Phần 4."""
    try:
        # Lazy import hàm trực quan hóa Phần 4 với namespace sạch
        _prepare_module_env(P04_DIR, ["visualizations", "data_access", "config_p4", "decomposition"])
        from visualizations import (
            build_p4_figure_from_duckdb,
            get_all_p4_figures_for_dashboard,
            build_chow_test_bar_chart,
            format_chow_event_label,
        )

        col_p4_1, col_p4_2 = st.columns([2, 3])
        with col_p4_1:
            indicator_keys = list(SYSTEM_INDICATORS.keys())
            selected_ind = st.selectbox(
                "Chọn chỉ số chuỗi thời gian khảo sát:",
                options=indicator_keys,
                index=0,
                format_func=lambda k: f"{k} - {SYSTEM_INDICATORS[k]['name']}",
                key="p4_tab_ind_select",
            )
        with col_p4_2:
            chart_types = {
                "stl_4panel": "1. Biểu đồ 4 panels Phân rã Robust STL (Observed, Trend, Seasonal, Residual)",
                "seasonal_subseries": "2. Biểu đồ Mùa vụ từng tháng (Seasonal Subseries Small Multiples)",
                "cycle_plot": "3. Biểu đồ Chu kỳ Kinh doanh (Cycle Plot với dải suy thoái NBER)",
                "trend_events": "4. Xu thế & Điểm gãy cấu trúc Chow test (3 sự kiện lịch sử lớn)",
            }
            selected_chart_type = st.selectbox(
                "Chọn loại biểu đồ chuyên sâu:",
                options=list(chart_types.keys()),
                format_func=lambda k: chart_types[k],
                key="p4_tab_chart_select",
            )

        # Render biểu đồ Plotly trực tiếp từ DuckDB
        fig_p4 = build_p4_figure_from_duckdb(
            indicator_key=selected_ind,
            chart_type=selected_chart_type,
            db_path=backend.db_path,
            dark_mode=dark_mode,
        )
        st.plotly_chart(fig_p4, width="stretch")

        # Biểu đồ cột ngang và bảng chi tiết kiểm định Chow test
        st.markdown("#### Kiểm Định Điểm Gãy Cấu Trúc Chow Test (3 Sự Kiện Lịch Sử)")
        con = backend.get_connection()
        try:
            df_chow_raw = con.execute("""
                SELECT
                    indicator_key,
                    event_key,
                    CAST(event_date AS VARCHAR) AS event_date,
                    f_stat,
                    p_value,
                    significant_05
                FROM fact_chow_test
                ORDER BY f_stat DESC
            """).df()
        finally:
            con.close()

        if not df_chow_raw.empty:
            fig_chow = build_chow_test_bar_chart(
                df_chow_raw,
                dark_mode=dark_mode,
                only_significant=True,
                highlight_indicator="USDVND",
                height=380,
            )
            st.plotly_chart(fig_chow, width="stretch")

            with st.expander("Xem bảng số liệu chi tiết Chow Test (Tất cả chỉ số & sự kiện)"):
                df_chow_tbl = pd.DataFrame({
                    "Chỉ số": df_chow_raw["indicator_key"],
                    "Sự kiện vĩ mô": [
                        format_chow_event_label(k, d)
                        for k, d in zip(df_chow_raw["event_key"], df_chow_raw["event_date"])
                    ],
                    "Ngày bẻ gãy": df_chow_raw["event_date"].astype(str).str.slice(0, 10),
                    "F-Statistic": df_chow_raw["f_stat"].map(lambda v: f"{float(v):.2f}"),
                    "p-value": df_chow_raw["p_value"].map(
                        lambda v: "< 0.001" if float(v) < 0.001 else f"{float(v):.4f}"
                    ),
                    "Kết luận": df_chow_raw["significant_05"].map(
                        lambda s: "Điểm gãy cấu trúc (p < 0.05)" if bool(s) else "Không có gãy"
                    ),
                })
                st.dataframe(df_chow_tbl, width="stretch", hide_index=True)

    except Exception as e:
        st.error(f"Lỗi khi tải giao diện Phân rã STL & Chow Test (Phần 4): {e}")


def _render_tab3_var(backend: Any, dark_mode: bool) -> None:
    """Tab 3 (Hồi 2): VAR/VARX, Fan Chart, FEVD & Granger của Phần 5."""
    try:
        # Lazy import hàm trực quan hóa Phần 5 với namespace sạch
        _prepare_module_env(P05_DIR, ["visualizations", "data_access", "var_service"])
        from visualizations import build_p5_dashboard_figures

        col_p5_1, col_p5_2 = st.columns([2, 2])
        with col_p5_1:
            model_freq_choice = st.selectbox(
                "Tần suất mô hình VAR/VARX:",
                options=["monthly_macro", "daily_market"],
                format_func=lambda m: "Mô hình Vĩ mô Tháng (11 biến - Monthly Macro VARX)" if "month" in m else "Mô hình Thị trường Ngày (6 biến - Daily Market VAR)",
                key="p5_tab_model_freq",
            )
        with col_p5_2:
            available_targets = ["VNINDEX", "SP500", "USDVND", "OIL_WTI", "CPI", "FEDFUNDS"]
            selected_var_target = st.selectbox(
                "Biến đích dự báo:",
                options=available_targets,
                index=0,
                key="p5_tab_target_var",
            )

        # Sinh trọn bộ biểu đồ Phần 5 từ CSDL DuckDB
        p5_figs = build_p5_dashboard_figures(
            model_key=model_freq_choice,
            target_key=selected_var_target,
            db_path=backend.db_path,
            dark_mode=dark_mode,
        )

        # Biểu đồ Fan Chart dự báo đa biến
        st.markdown(f"##### 1. Fan Chart Dự Báo Đa Biến 12 Tháng của {selected_var_target}")
        st.caption("Dải bóng mờ tin cậy lồng nhau 80% và 95% chuẩn mực dựa trên ma trận phương sai sai số tích lũy.")
        st.plotly_chart(p5_figs["fan_chart"], width="stretch")

        # Biểu đồ phân rã phương sai FEVD và ma trận nhân quả Granger
        col_fevd, col_granger = st.columns(2)
        with col_fevd:
            st.markdown("##### 2. Phân Rã Phương Sai Sai Số Dự Báo (FEVD)")
            st.caption("100% Stacked Area thể hiện mức độ đóng góp biến động từ các cú sốc bên ngoài.")
            fevd_fig = p5_figs.get("fevd_stacked_area") or p5_figs.get("fevd_stacked")
            if fevd_fig:
                st.plotly_chart(fevd_fig, width="stretch")

        with col_granger:
            st.markdown("##### 3. Ma Trận Nhân Quả Granger")
            st.caption("Heatmap p-value kiểm định nhân quả; ô màu tím/vàng đậm chỉ quan hệ có ý nghĩa thống kê.")
            granger_fig = p5_figs.get("granger_heatmap")
            if granger_fig:
                st.plotly_chart(granger_fig, width="stretch")

    except Exception as e:
        st.error(f"Lỗi khi tải giao diện Mô hình VAR/VARX (Phần 5): {e}")


def _render_tab4_whatif(backend: Any, dark_mode: bool) -> None:
    """Tab 4 (Hồi 3): What-if Engine & mạng lưới rủi ro của Phần 7."""
    try:
        # Lazy import component Phần 7 với namespace sạch
        _prepare_module_env(
            P07_DIR,
            ["constants", "data_access", "scenario_simulator", "network_graph", "whatif_engine", "sankey_diagram"],
        )
        from scenario_simulator import ScenarioSimulatorComponent
        sim_component = ScenarioSimulatorComponent(db_path=str(backend.db_path), model_frequency="MONTHLY")
        sim_component.render()
    except Exception as e:
        st.error(f"Lỗi khi tải giao diện Giả lập What-if & PyVis Network (Phần 7): {e}")


_STORY_ACCENTS = {"tab1": "#0284C7", "tab2": "#D97706", "tab3": "#102C57", "tab4": "#059669"}
_STORY_ACCENTS_DARK = {"tab1": "#38BDF8", "tab2": "#FBBF24", "tab3": "#818CF8", "tab4": "#34D399"}


# [P8-LAZY-NAV] Chỉ Tab đang chọn được thực thi (thay cho st.tabs chạy cả 4 Tab mỗi lần rerun)
def render_business_storytelling_tabs(
    backend: Any,
    dark_mode: bool = False,
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None,
) -> None:
    """
    Chế độ Nghiệp vụ theo mạch kể chuyện 3 hồi (Knaflic):
    Tab 1 (Bối cảnh) -> Tab 2, Tab 3 (Xung đột) -> Tab 4 (Giải pháp).
    """
    if not HAS_STREAMLIT:
        return

    current = render_section_nav(STORY_STEPS, state_key="nav_business")
    step = next(s for s in STORY_STEPS if s["key"] == current)
    act = STORYTELLING_ACTS[step["story_key"]]
    accent = (_STORY_ACCENTS_DARK if dark_mode else _STORY_ACCENTS)[current]
    render_story_banner(step["act"], act["title"], act["summary"], accent)

    if current == "tab1":
        _render_tab1_market(backend, dark_mode, date_range)
    elif current == "tab2":
        _render_tab2_decomposition(backend, dark_mode)
    elif current == "tab3":
        _render_tab3_var(backend, dark_mode)
    else:
        _render_tab4_whatif(backend, dark_mode)

    render_next_step(STORY_STEPS, state_key="nav_business", current=current)
