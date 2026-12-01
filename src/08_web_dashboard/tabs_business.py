# tabs_business.py - Che do 1: Phan tich Nghiep vu & Luong Ke chuyen Du lieu 3 hoi (Cole Knaflic)
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Ke chuyen Du lieu (Data Storytelling)
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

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
    COLOR_BEARISH = _mod.COLOR_BEARISH
    SYSTEM_INDICATORS = _mod.SYSTEM_INDICATORS
    STORYTELLING_ACTS = _mod.STORYTELLING_ACTS

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


def _prepare_module_env(target_dir: Path, conflict_modules: list) -> None:
    """Xoa cac module trung ten (constants, visualizations, data_access) trong sys.modules de cach ly namespace."""
    for mod in conflict_modules:
        if mod in sys.modules:
            del sys.modules[mod]
    str_path = str(target_dir)
    if str_path in sys.path:
        sys.path.remove(str_path)
    sys.path.insert(0, str_path)


def render_business_storytelling_tabs(
    backend: Any,
    dark_mode: bool = False,
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None,
) -> None:
    """
    Render 4 Tabs Chuyen sau thuoc Che do Nghiep vu theo dung luong Visual Storytelling 3 hoi:
    - Tab 1: Thi truong, Ty gia USD/VND & Phan hoa 5 Nganh Bluechips (Hoi 1).
    - Tab 2: Phan ra Xu huong, Mua vu Robust STL & Diem gay Lich su Chow test (Hoi 2).
    - Tab 3: Mo hinh VAR/VARX Da bien, Du bao Fan Chart & Phan ra FEVD (Hoi 3A).
    - Tab 4: Gia lap Kich ban Chinh sach What-if & Mang luoi Rui ro PyVis (Hoi 3B).
    """
    if not HAS_STREAMLIT:
        return

    tab1, tab2, tab3, tab4 = st.tabs([
        "Tab 1: Thị Trường & 5 Ngành",
        "Tab 2: Phân Rã STL & Cú Sốc Lịch Sử",
        "Tab 3: Mô Hình VAR & Fan Chart",
        "Tab 4: Giả Lập What-if & PyVis Network",
    ])

    template_str = "plotly_dark" if dark_mode else "plotly_white"

    # ==========================================================================
    # TAB 1: THI TRUONG, TY GIA USD/VND & PHAN HOA 5 NGANH
    # ==========================================================================
    with tab1:
        st.markdown(
            f"""
            <div style="background-color: rgba(2, 132, 199, 0.06); border-left: 3px solid #0284C7; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #0284C7;">{STORYTELLING_ACTS['act_1']['title']}</b><br>
                <span style="font-size: 13px; color: #475569;">{STORYTELLING_ACTS['act_1']['summary']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            # Lazy import component Phan 6 voi moi truong namespace sach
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

    # ==========================================================================
    # TAB 2: PHAN RA ROBUST STL & DIEM GAY CHOW TEST
    # ==========================================================================
    with tab2:
        st.markdown(
            f"""
            <div style="background-color: rgba(217, 119, 6, 0.06); border-left: 3px solid #D97706; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #D97706;">{STORYTELLING_ACTS['act_2']['title']}</b><br>
                <span style="font-size: 13px; color: #475569;">{STORYTELLING_ACTS['act_2']['summary']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            # Lazy import ham truc quan hoa Phan 4 voi namespace sach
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

            # Render Plotly Figure truc tiep tu DuckDB
            fig_p4 = build_p4_figure_from_duckdb(
                indicator_key=selected_ind,
                chart_type=selected_chart_type,
                db_path=backend.db_path,
                dark_mode=dark_mode,
            )
            st.plotly_chart(fig_p4, use_container_width=True)

            # Bieu do Horizontal Bar Chart & bang chi tiet kiem dinh Chow Test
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
                st.plotly_chart(fig_chow, use_container_width=True)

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
                    st.dataframe(df_chow_tbl, use_container_width=True, hide_index=True)

        except Exception as e:
            st.error(f"Lỗi khi tải giao diện Phân rã STL & Chow Test (Phần 4): {e}")

    # ==========================================================================
    # TAB 3: MO HINH VAR/VARX DA BIEN & FAN CHART
    # ==========================================================================
    with tab3:
        st.markdown(
            f"""
            <div style="background-color: rgba(16, 44, 87, 0.06); border-left: 3px solid #102C57; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #102C57;">{STORYTELLING_ACTS['act_3']['title']}</b><br>
                <span style="font-size: 13px; color: #475569;">{STORYTELLING_ACTS['act_3']['summary']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            # Lazy import ham truc quan hoa Phan 5 voi namespace sach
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

            # Sinh tron bo bieu do P05 tu CSDL DuckDB
            p5_figs = build_p5_dashboard_figures(
                model_key=model_freq_choice,
                target_key=selected_var_target,
                db_path=backend.db_path,
                dark_mode=dark_mode,
            )

            # Fan chart
            st.markdown(f"##### 1. Fan Chart Dự Báo Đa Biến 12 Tháng của {selected_var_target}")
            st.caption("Dải bóng mờ tin cậy lồng nhau 80% và 95% chuẩn mực dựa trên ma trận phương sai sai số tích lũy.")
            st.plotly_chart(p5_figs["fan_chart"], use_container_width=True)

            # FEVD & Granger
            col_fevd, col_granger = st.columns(2)
            with col_fevd:
                st.markdown("##### 2. Phân Rã Phương Sai Sai Số Dự Báo (FEVD)")
                st.caption("100% Stacked Area thể hiện mức độ đóng góp biến động từ các cú sốc bên ngoài.")
                fevd_fig = p5_figs.get("fevd_stacked_area") or p5_figs.get("fevd_stacked")
                if fevd_fig:
                    st.plotly_chart(fevd_fig, use_container_width=True)

            with col_granger:
                st.markdown("##### 3. Ma Trận Nhân Quả Granger")
                st.caption("Heatmap p-value kiểm định nhân quả; ô màu tím/vàng đậm chỉ quan hệ có ý nghĩa thống kê.")
                granger_fig = p5_figs.get("granger_heatmap")
                if granger_fig:
                    st.plotly_chart(granger_fig, use_container_width=True)

        except Exception as e:
            st.error(f"Lỗi khi tải giao diện Mô hình VAR/VARX (Phần 5): {e}")

    # ==========================================================================
    # TAB 4: GIA LAP WHAT-IF & MANG LUOI PYVIS NETWORK
    # ==========================================================================
    with tab4:
        st.markdown(
            f"""
            <div style="background-color: rgba(5, 150, 105, 0.06); border-left: 3px solid #059669; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #059669;">{STORYTELLING_ACTS['act_4']['title']}</b><br>
                <span style="font-size: 13px; color: #475569;">{STORYTELLING_ACTS['act_4']['summary']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            # Lazy import component Phan 7 voi namespace sach
            _prepare_module_env(
                P07_DIR,
                ["constants", "data_access", "scenario_simulator", "network_graph", "whatif_engine", "sankey_diagram"],
            )
            from scenario_simulator import ScenarioSimulatorComponent
            sim_component = ScenarioSimulatorComponent(db_path=str(backend.db_path), model_frequency="MONTHLY")
            sim_component.render()
        except Exception as e:
            st.error(f"Lỗi khi tải giao diện Giả lập What-if & PyVis Network (Phần 7): {e}")
