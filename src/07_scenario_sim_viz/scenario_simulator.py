# ==============================================================================
# TỆP: src/07_scenario_sim_viz/scenario_simulator.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Giao diện Tab 4 (Phòng thí nghiệm giả lập What-if & Mạng lưới Rủi ro).
# ==============================================================================
# scenario_simulator.py - Đóng gói Component Streamlit What-if Policy Simulator
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Stephen Few, Claus Wilke, Edward Tufte

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List
import pandas as pd
import numpy as np
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"

if str(P07_DIR) in sys.path:
    sys.path.remove(str(P07_DIR))
sys.path.insert(0, str(P07_DIR))

for p in [str(PROJECT_ROOT), str(P05_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

for mod_name in ["constants", "data_access", "network_graph", "sankey_diagram", "whatif_engine"]:
    if mod_name in sys.modules:
        mod_file = getattr(sys.modules[mod_name], "__file__", "")
        if "07_scenario_sim_viz" not in str(mod_file):
            del sys.modules[mod_name]

try:
    from constants import (
        HISTORICAL_SCENARIOS,
        SHOCK_PARAMS_CONFIG,
        VARIABLE_LABELS,
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
    )
    from data_access import ScenarioDataAccessor
    from network_graph import build_pyvis_network_html, build_networkx_graph
    from sankey_diagram import build_fevd_sankey_chart
    from whatif_engine import (
        absorption_horizon,
        large_shock_ratios,
        level_unit,
        run_whatif_simulation,
        build_scenario_fan_chart,
        build_scenario_comparator,
    )
except ImportError:
    from .constants import (
        HISTORICAL_SCENARIOS,
        SHOCK_PARAMS_CONFIG,
        VARIABLE_LABELS,
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
    )
    from .data_access import ScenarioDataAccessor
    from .network_graph import build_pyvis_network_html, build_networkx_graph
    from .sankey_diagram import build_fevd_sankey_chart
    from .whatif_engine import (
        absorption_horizon,
        large_shock_ratios,
        level_unit,
        run_whatif_simulation,
        build_scenario_fan_chart,
        build_scenario_comparator,
    )


# ------------------------------------------------------------------------------
# 1. CÁC HÀM CACHE DỮ LIỆU DUCKDB CHO STREAMLIT
# ------------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_cached_accessor(db_path: Optional[str] = None) -> ScenarioDataAccessor:
    """Khởi tạo và lưu Cache tài nguyên bộ truy xuất DuckDB Gold cho Phần 7."""
    return ScenarioDataAccessor(db_path=db_path)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_granger(model_frequency: str = "MONTHLY", max_p_value: float = 0.05, db_path: Optional[str] = None) -> pd.DataFrame:
    """Truy vấn và lưu Cache bảng quan hệ nhân quả Granger từ DuckDB."""
    accessor = get_cached_accessor(db_path)
    return accessor.load_granger_causality(model_frequency=model_frequency, max_p_value=max_p_value)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_fevd(model_frequency: str = "MONTHLY", horizon: int = 12, db_path: Optional[str] = None) -> pd.DataFrame:
    """Truy vấn và lưu Cache ma trận phân rã phương sai FEVD từ DuckDB."""
    accessor = get_cached_accessor(db_path)
    return accessor.load_fevd_matrix(model_frequency=model_frequency, horizon=horizon)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_irf(model_frequency: str = "MONTHLY", db_path: Optional[str] = None) -> pd.DataFrame:
    """Truy vấn và lưu Cache đường phản ứng xung lực IRF từ DuckDB."""
    accessor = get_cached_accessor(db_path)
    return accessor.load_irf_curves(model_frequency=model_frequency)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_comparator(
    target_var: str,
    horizon: int,
    height: int,
    model_frequency: str = "MONTHLY",
    db_path: Optional[str] = None,
) -> Any:
    """Biểu đồ đối chiếu không phụ thuộc thanh trượt, lưu Cache để không dựng lại mỗi lần kéo."""
    service = get_cached_accessor(db_path).get_var_service(model_key=model_frequency)
    return build_scenario_comparator(service=service, target_var=target_var, horizon=horizon, height=height)


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_network_html(
    p_threshold: float,
    physics: bool,
    bgcolor: str,
    font_color: str,
    height: str = "580px",
    model_frequency: str = "MONTHLY",
    db_path: Optional[str] = None,
) -> str:
    """Sinh và lưu Cache mã HTML mạng lưới PyVis (khoảng 700 KB) theo tùy chọn tab con."""
    return build_pyvis_network_html(
        df_granger=get_cached_granger(model_frequency=model_frequency, max_p_value=p_threshold, db_path=db_path),
        df_irf=get_cached_irf(model_frequency=model_frequency, db_path=db_path),
        p_threshold=p_threshold,
        height=height,
        bgcolor=bgcolor,
        font_color=font_color,
        physics=physics,
    )


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_centrality(
    p_threshold: float,
    model_frequency: str = "MONTHLY",
    db_path: Optional[str] = None,
) -> pd.DataFrame:
    """Tính toán và lưu Cache chỉ số bậc trung tâm NetworkX, tránh tính lại mỗi khi rerun."""
    df_granger_all = get_cached_granger(model_frequency=model_frequency, max_p_value=p_threshold, db_path=db_path)
    df_irf_all = get_cached_irf(model_frequency=model_frequency, db_path=db_path)
    G = build_networkx_graph(df_granger_all, p_threshold=p_threshold, df_irf=df_irf_all)
    out_degs = sorted(
        [(n, G.nodes[n]["out_degree"], G.nodes[n]["in_degree"], G.nodes[n]["betweenness"]) for n in G.nodes()],
        key=lambda x: x[1],
        reverse=True,
    )
    return pd.DataFrame(
        out_degs,
        columns=["Biến số", "Phát tán (Out-degree)", "Hấp thụ (In-degree)", "Độ trung gian (Betweenness)"],
    )


def collect_shocks(
    preset_shocks: Dict[str, float],
    slider_values: Dict[str, float],
    available: Optional[List[str]] = None,
) -> Dict[str, float]:
    """
    Gộp giá trị thanh trượt với các cú sốc của kịch bản mẫu không có thanh trượt riêng (ví dụ SP500).
    Tham số available là danh sách biến của mô hình đang dùng; cú sốc ngoài danh sách được bỏ qua.
    """
    shocks = {var: val for var, val in slider_values.items() if abs(val) > 1e-4}
    shocks.update({var: val for var, val in preset_shocks.items() if var not in slider_values})
    if available is not None:
        shocks = {var: val for var, val in shocks.items() if var in available}
    return shocks


def scenario_display_name(preset: Dict[str, Any], shocks: Dict[str, float], available: Optional[List[str]] = None) -> str:
    """Tên hiển thị cho đường cú sốc: chỉ giữ tên kịch bản mẫu khi người dùng chưa chỉnh thanh trượt."""
    preset_shocks = collect_shocks(preset.get("shocks", {}), {}, available)
    unchanged = set(shocks) == set(preset_shocks) and all(abs(shocks[v] - preset_shocks[v]) < 1e-6 for v in shocks)
    return preset["name"] if unchanged else "Kịch bản tùy chỉnh"


# ------------------------------------------------------------------------------
# 2. HÀM RENDER GIAO DIỆN CHÍNH CỦA PHẦN 7
# ------------------------------------------------------------------------------
def get_recent_speed_shocks(db_path=None) -> Dict[str, float]:
    """Truy vấn biến động thực tế 30 phiên gần nhất từ Speed Layer DuckDB làm cú sốc What-if."""
    import duckdb
    if db_path is None:
        db_path = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
        live_path = PROJECT_ROOT / "data" / "03_gold" / "financial_macro_live.duckdb"
        if live_path.exists():
            db_path = live_path

    con = duckdb.connect(str(db_path), read_only=True)
    shocks = {}
    try:
        sql = """
        WITH ranked AS (
            SELECT indicator_key, raw_value, ROW_NUMBER() OVER (PARTITION BY indicator_key ORDER BY date_key DESC) as rn
            FROM fact_timeseries
            WHERE indicator_key IN ('USDVND', 'OIL_WTI', 'SP500', 'FEDFUNDS', 'VN_RATE')
        ),
        changes AS (
            SELECT t1.indicator_key, t1.raw_value AS curr_val, t30.raw_value AS past_val,
                   ((t1.raw_value - t30.raw_value) / NULLIF(t30.raw_value, 0.0) * 100.0) AS change_pct,
                   (t1.raw_value - t30.raw_value) AS change_diff
            FROM (SELECT * FROM ranked WHERE rn = 1) t1
            JOIN (SELECT * FROM ranked WHERE rn = 30) t30 ON t1.indicator_key = t30.indicator_key
        )
        SELECT * FROM changes;
        """
        df = con.execute(sql).df()
        for _, r in df.iterrows():
            k = r["indicator_key"]
            if k in ["FEDFUNDS", "VN_RATE"]:
                shocks[k] = round(float(r["change_diff"]), 2)
            else:
                shocks[k] = round(float(r["change_pct"]), 2)
    except Exception:
        pass
    finally:
        con.close()
    return shocks


def _render_scenario_simulator_body(
    db_path: Optional[str] = None,
    model_frequency: str = "MONTHLY",
) -> None:
    """Thân hàm render giao diện Component Mô phỏng Kịch bản Chính sách & Mạng lưới Rủi ro."""
    accessor = get_cached_accessor(db_path)
    try:
        service = accessor.get_var_service(model_key=model_frequency)
    except Exception as e:
        st.error(f"Lỗi khởi tạo dịch vụ VAR Analytics Service: {e}")
        return

    st.markdown(
        """
        <div style="margin-bottom: 15px;">
            <h2 style="color: #102C57; margin-bottom: 4px; font-size: 24px;">Giả lập What-if & Mạng lưới rủi ro lan truyền</h2>
            <p style="color: #64748B; font-size: 14px; margin: 0;">
                Mô phỏng phản hồi động học của thị trường chứng khoán Việt Nam trước các cú sốc vĩ mô toàn cầu & nội địa (Dựa trên hệ VAR __N_VARS__ biến).
            </p>
        </div>
        """.replace("__N_VARS__", str(len(service.variables))),
        unsafe_allow_html=True,
    )

    # --------------------------------------------------------------------------
    # BẢNG ĐIỀU KHIỂN CÚ SỐC: ĐẶT NGAY TRONG TAB ĐỂ KÉO THANH TRƯỢT LÀ THẤY KẾT QUẢ
    # (thanh bên của Dashboard dùng chung cho mọi tab)
    # --------------------------------------------------------------------------
    scenario_options = {k: v["name"] for k, v in HISTORICAL_SCENARIOS.items()}
    with st.container(border=True):
        # Nút nạp cú sốc trực tiếp từ Speed Layer
        col_btn1, col_btn2 = st.columns([1, 3])
        live_shocks = st.session_state.get("live_injected_shocks", None)
        with col_btn1:
            if st.button("Nạp Cú Sốc Thực Tế (Speed Layer)", help="Đọc biến động thực tế 30 phiên mới nhất từ Speed Layer nạp thẳng vào thanh trượt What-if"):
                shk = get_recent_speed_shocks(db_path)
                st.session_state["live_injected_shocks"] = shk
                st.rerun()
        with col_btn2:
            if live_shocks:
                shock_str = ", ".join(f"{VARIABLE_LABELS.get(k, k)}: {v:+g}%" for k, v in live_shocks.items())
                st.success(f"Đã nạp cú sốc thực tế Speed Layer: {shock_str}")

        ctrl_preset, ctrl_target, ctrl_horizon = st.columns([2, 1, 1])
        with ctrl_preset:
            chosen_preset_key = st.selectbox(
                "Kịch bản mẫu:",
                options=list(scenario_options.keys()),
                format_func=lambda k: scenario_options[k],
                index=0,
                help="Nạp nhanh các giả định cú sốc thực tế trong lịch sử",
            )
        with ctrl_target:
            target_var = st.selectbox(
                "Tài sản quan sát:",
                options=[v for v in ["VNINDEX", "SP500", "USDVND"] if v in service.variables],
                format_func=lambda v: VARIABLE_LABELS.get(v, v),
                index=0,
            )
        with ctrl_horizon:
            sim_horizon = st.select_slider("Kỳ hạn mô phỏng (tháng):", options=[6, 9, 12], value=12)

        preset_data = HISTORICAL_SCENARIOS[chosen_preset_key]
        preset_shocks = preset_data.get("shocks", {}).copy()
        if live_shocks:
            preset_shocks.update(live_shocks)

        st.caption(preset_data["desc"])

        slider_values = {}
        slider_cols = st.columns(3)
        slider_params = {var: cfg for var, cfg in SHOCK_PARAMS_CONFIG.items() if var in service.variables}
        for i, (var, cfg) in enumerate(slider_params.items()):
            init_val = float(preset_shocks.get(var, 0.0))
            init_val = max(float(cfg["min"]), min(float(cfg["max"]), init_val))
            with slider_cols[i % 3]:
                slider_values[var] = st.slider(
                    label=f"{cfg['name']} ({cfg['unit'].strip()})",
                    min_value=float(cfg["min"]),
                    max_value=float(cfg["max"]),
                    value=init_val,
                    step=float(cfg["step"]),
                    help=cfg["desc"],
                )

        current_shocks = collect_shocks(preset_shocks, slider_values, available=service.variables)
        fixed_shocks = {var: val for var, val in current_shocks.items() if var not in slider_values}
        if fixed_shocks:
            fixed_text = ", ".join(f"{VARIABLE_LABELS.get(var, var)} {val:+g}%" for var, val in fixed_shocks.items())
            st.caption(f"Kịch bản này cố định thêm: {fixed_text}")

    # --------------------------------------------------------------------------
    # TÁI TÍNH TOÁN MÔ PHỎNG WHAT-IF
    # --------------------------------------------------------------------------
    df_sim = run_whatif_simulation(
        service=service,
        shocks=current_shocks,
        target_var=target_var,
        horizon=sim_horizon,
    )

    # --------------------------------------------------------------------------
    # HÀNG TRÊN: 4 THẺ KPI TÓM TẮT (STEPHEN FEW SUMMARY CARDS)
    # --------------------------------------------------------------------------
    last_row = df_sim.iloc[-1]
    last_base_lvl = last_row["baseline_level"]
    last_shock_lvl = last_row["shocked_level"]
    last_delta_pct = last_row["delta_level_pct"]

    # Điểm lệch cực đại
    max_idx = int(np.argmax(np.abs(df_sim["delta_level_pct"])))
    peak_row = df_sim.iloc[max_idx]
    peak_delta = peak_row["delta_level_pct"]
    peak_h = peak_row["horizon"]

    if not current_shocks:
        st.info("Chọn một kịch bản mẫu hoặc kéo thanh trượt ở trên để xem thị trường phản ứng ra sao.")

    large_shocks = large_shock_ratios(service, current_shocks)
    if large_shocks:
        large_text = ", ".join(f"{VARIABLE_LABELS.get(var, var)} (gấp {ratio:.1f} lần)" for var, ratio in large_shocks.items())
        st.warning(
            f"Cú sốc vượt xa mức bất ngờ thường gặp trong một tháng: {large_text}. "
            "Mô hình tuyến tính học từ biến động bình thường, nên kết quả ở mức này chỉ để tham khảo."
        )

    absorb_h = absorption_horizon(df_sim)
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        st.metric(
            label=f"Tác động sau {sim_horizon} tháng",
            value=f"{last_delta_pct:+.2f}%" if current_shocks else "—",
            help="Chênh lệch mức điểm so với đường cơ sở ở cuối kỳ mô phỏng.",
        )
    with kpi2:
        st.metric(
            label=f"Lệch mạnh nhất (tháng {int(peak_h)})" if current_shocks else "Lệch mạnh nhất",
            value=f"{peak_delta:+.2f}%" if current_shocks else "—",
            help="Mức lệch lớn nhất so với đường cơ sở trong kỳ mô phỏng.",
        )
    with kpi3:
        if not current_shocks:
            absorb_text = "—"
        elif absorb_h is None:
            absorb_text = f"> {sim_horizon} tháng"
        else:
            absorb_text = f"{absorb_h} tháng"
        st.metric(
            label="Thời gian hấp thụ cú sốc",
            value=absorb_text,
            help="Tháng đầu tiên mà từ đó phản ứng luôn dưới 5% so với mức phản ứng mạnh nhất.",
        )
    with kpi4:
        st.metric(
            label=f"Dự báo sau {sim_horizon} tháng",
            value=f"{last_shock_lvl:,.0f} {level_unit(target_var)}",
            help=f"Đường cơ sở: {last_base_lvl:,.0f} {level_unit(target_var)}.",
        )

    st.markdown("<hr style='margin: 12px 0 20px 0; border: none; border-top: 1px solid rgba(0,0,0,0.08);'/>", unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # KHU VỰC NỘI DUNG CHÍNH: 3 SUBTABS CHUYÊN SÂU
    # --------------------------------------------------------------------------
    tab_fan, tab_network, tab_sankey = st.tabs([
        "What-if & Fan Chart",
        "Mạng lưới rủi ro",
        "Dòng rủi ro (Sankey)",
    ])

    # --------------------------------------------------------------------------
    # SUBTAB 1: DYNAMIC FAN CHART & SCENARIO COMPARATOR
    # --------------------------------------------------------------------------
    with tab_fan:
        display_mode = st.radio(
            "Hiển thị theo:",
            options=["Mức giá trị", "Tỷ suất sinh lời (%)"],
            index=0,
            horizontal=True,
        )

        mode_code = "level" if display_mode == "Mức giá trị" else "return"
        fig_fan = build_scenario_fan_chart(
            df_sim=df_sim,
            target_var=target_var,
            mode=mode_code,
            scenario_name=scenario_display_name(preset_data, current_shocks, service.variables),
            height=520,
        )
        st.plotly_chart(fig_fan, use_container_width=True)

        st.markdown("<hr style='margin: 15px 0;'/>", unsafe_allow_html=True)
        fig_comp = get_cached_comparator(
            target_var=target_var,
            horizon=sim_horizon,
            height=460,
            model_frequency=model_frequency,
            db_path=db_path,
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    # --------------------------------------------------------------------------
    # SUBTAB 2: PYVIS NETWORK GRAPH (INTERACTIVE FORCE-DIRECTED)
    # --------------------------------------------------------------------------
    with tab_network:
        st.markdown("##### Mạng lưới nhân quả Granger")
        st.caption(
            "Đồ thị biểu diễn quan hệ nhân quả có hướng giữa 11 biến vĩ mô và thị trường. "
            "Độ lớn nút: Khả năng phát tán rủi ro (Out-degree) | Độ dày cạnh: Độ tin cậy thống kê F | Xanh: Cùng chiều, Đỏ: Nghịch đảo."
        )

        net_ctrl1, net_ctrl2, net_ctrl3 = st.columns([2, 1, 1])
        with net_ctrl1:
            p_filter = st.select_slider(
                "Lọc ngưỡng ý nghĩa thống kê p-value (Chống Hairball):",
                options=[0.01, 0.05, 0.10],
                value=0.05,
                format_func=lambda p: f"p <= {p} ({'Nghiêm ngặt' if p==0.01 else 'Chuẩn' if p==0.05 else 'Rộng'})",
            )
        with net_ctrl2:
            physics_on = st.checkbox("Mô phỏng vật lý (Physics)", value=True)
        with net_ctrl3:
            theme_dark = st.checkbox("Nền tối (Dark Mode)", value=False)

        bg_c = "#0E1117" if theme_dark else "#FFFFFF"
        font_c = "#FAFAFA" if theme_dark else "#1E293B"

        df_granger_all = get_cached_granger(model_frequency=model_frequency, max_p_value=p_filter, db_path=db_path)
        df_irf_all = get_cached_irf(model_frequency=model_frequency, db_path=db_path)

        # Sinh HTML trực tiếp trong RAM
        pyvis_html = get_cached_network_html(
            p_threshold=p_filter,
            physics=physics_on,
            bgcolor=bg_c,
            font_color=font_c,
            model_frequency=model_frequency,
            db_path=db_path,
        )
        components.html(pyvis_html, height=600, scrolling=False)

        # Bảng thống kê nút trung tâm (đã Cache tốc độ cao)
        df_centrality = get_cached_centrality(p_threshold=p_filter, model_frequency=model_frequency, db_path=db_path)
        with st.expander("Xem bảng xếp hạng Bậc Trung tâm & Phát tán Rủi ro của các Biến số"):
            st.dataframe(df_centrality, use_container_width=True)

    # --------------------------------------------------------------------------
    # SUBTAB 3: SANKEY DIAGRAM (FEVD RISK FLOW)
    # --------------------------------------------------------------------------
    with tab_sankey:
        st.caption(
            "Minh họa tỷ lệ phần trăm biến động sai số của các tài sản tài chính (Bên phải) "
            "bắt nguồn từ các cú sốc vĩ mô toàn cầu và trong nước (Bên trái)."
        )

        sankey_ctrl1, sankey_ctrl2 = st.columns([2, 2])
        with sankey_ctrl1:
            min_share_val = st.slider("Ngưỡng lọc luồng đóng góp tối thiểu (%):", min_value=1.0, max_value=8.0, value=2.0, step=0.5) / 100.0
        with sankey_ctrl2:
            sankey_targets = st.multiselect(
                "Biến đích hiển thị:",
                options=["VNINDEX", "SP500", "USDVND"],
                default=["VNINDEX", "SP500", "USDVND"],
            )

        df_fevd_all = get_cached_fevd(model_frequency=model_frequency, horizon=sim_horizon, db_path=db_path)
        fig_sankey = build_fevd_sankey_chart(
            df_fevd=df_fevd_all,
            horizon=sim_horizon,
            target_vars=sankey_targets,
            min_share=min_share_val,
            height=540,
        )
        st.plotly_chart(fig_sankey, use_container_width=True)


if hasattr(st, "fragment"):
    _render_scenario_simulator_fragment = st.fragment(_render_scenario_simulator_body)
else:
    _render_scenario_simulator_fragment = _render_scenario_simulator_body


def render_scenario_simulator(
    db_path: Optional[str] = None,
    model_frequency: str = "MONTHLY",
) -> None:
    """
    Render giao diện Component Mô phỏng Kịch bản Chính sách & Mạng lưới Rủi ro.
    Sẵn sàng nhúng trực tiếp làm Tab 4 của Web Dashboard tập trung (Phần 8), sử dụng
    Streamlit Fragment (@st.fragment) để cách ly phạm vi re-render giúp phản hồi tức thì.
    """
    _render_scenario_simulator_fragment(db_path=db_path, model_frequency=model_frequency)


class ScenarioSimulatorComponent:
    """Lớp bọc đóng gói component sẵn sàng tích hợp vào Streamlit Dashboard."""

    def __init__(self, db_path: Optional[str] = None, model_frequency: str = "MONTHLY"):
        """Khởi tạo component mô phỏng với đường dẫn DuckDB và tần suất mô hình."""
        self.db_path = db_path
        self.model_frequency = model_frequency
        self.data_accessor = ScenarioDataAccessor(db_path=db_path)
        self.accessor = self.data_accessor

    def render(self) -> None:
        """Hiển thị toàn bộ giao diện mô phỏng kịch bản What-if trên Streamlit."""
        render_scenario_simulator(db_path=self.db_path, model_frequency=self.model_frequency)
