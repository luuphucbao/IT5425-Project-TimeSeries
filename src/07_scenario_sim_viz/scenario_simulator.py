"""Component Streamlit của Phần 7 cho Tab 6 của Web Dashboard (Phần 8).

Nhúng trong dashboard:
    import sys
    sys.path.insert(0, "src/07_scenario_sim_viz")
    from scenario_simulator import render_scenario_simulator
    with tab6:
        render_scenario_simulator(in_tab=True)

Chạy độc lập:
    streamlit run src/07_scenario_sim_viz/scenario_simulator.py

Mọi widget có key bắt đầu bằng "p07_" và nằm trong vùng nội dung (không dùng sidebar)
để không đụng widget của các tab khác. Mô hình và dữ liệu được cache bằng
st.cache_resource, nên kéo thanh trượt chỉ chạy lại phép nhân ma trận.
"""

from __future__ import annotations
import sys
from pathlib import Path

import duckdb
import streamlit as st
import streamlit.components.v1 as components

P7_DIR = Path(__file__).resolve().parent
if str(P7_DIR) not in sys.path:
    sys.path.insert(0, str(P7_DIR))

from config_p7 import (  # noqa: E402
    FED_PATH_SLIDER,
    HORIZON_UNITS,
    MODEL_LABELS,
    SANKEY_HORIZON,
    SCENARIOS,
    SHOCK_SLIDERS,
    TARGET_INDICATOR,
    UNIT_LABELS,
)
import risk_network  # noqa: E402
import risk_sankey  # noqa: E402
import scenario_charts  # noqa: E402
from scenario_engine import FedPathSimulator, ScenarioEngine, absorption_horizon, missing_p5_tables  # noqa: E402


@st.cache_resource(show_spinner="Đang nạp kết quả mô hình VAR của Phần 5…")
def get_engine(model_key: str, db_path: str | None = None) -> ScenarioEngine:
    engine = ScenarioEngine(model_key, db_path=db_path)
    engine.historical_range()
    return engine


@st.cache_resource(show_spinner="Đang ước lượng mô hình tháng cho kịch bản Fed…")
def get_fed_simulator(db_path: str | None = None) -> FedPathSimulator:
    return FedPathSimulator(db_path=db_path)


@st.cache_data(show_spinner=False)
def get_network_html(model_key: str, db_path: str | None = None) -> str:
    engine = get_engine(model_key, db_path)
    return risk_network.render_network_html(engine.variables, engine.service.granger, engine.service.irf)


@st.cache_data(ttl=30, show_spinner=False)
def get_missing_tables(db_path: str | None = None) -> list[str]:
    '''Kiểm tra bảng Phần 5 không mở DuckDB ở mỗi lần kéo thanh trượt; hết hạn sau 30 giây để nhận ra
    ngay khi người dùng vừa chạy pipeline Phần 5'''
    return missing_p5_tables(db_path)


@st.cache_data(show_spinner=False)
def get_compare_table(model_key: str, db_path: str | None = None):
    return get_engine(model_key, db_path).compare_scenarios(SCENARIOS, TARGET_INDICATOR)


@st.cache_data(show_spinner=False)
def get_sankey(model_key: str, db_path: str | None = None):
    '''Sankey và câu kể chuyện không phụ thuộc thanh trượt nên chỉ dựng một lần cho mỗi mô hình'''
    fevd = get_engine(model_key, db_path).service.fevd
    figure = risk_sankey.build_sankey_figure(fevd, model_key, unit=HORIZON_UNITS[model_key])
    return figure, risk_sankey.dominant_external_source(fevd, TARGET_INDICATOR, SANKEY_HORIZON)


def _apply_preset(model_key: str) -> None:
    '''Đổ giá trị của kịch bản mẫu vào các thanh trượt (chỉ mô hình ngày có kịch bản mẫu)'''
    preset = st.session_state.get("p07_preset", "")
    shocks = SCENARIOS.get(preset, {}).get("shocks", {})
    for key, spec in SHOCK_SLIDERS[model_key].items():
        st.session_state[f"p07_{model_key}_{key}"] = float(shocks.get(key, 0.0))


def _clear_preset() -> None:
    '''Người dùng tự kéo thanh trượt: ô kịch bản mẫu về "Tự chọn" để không hiển thị sai và chọn lại được'''
    if st.session_state.get("p07_preset"):
        st.session_state["p07_preset"] = ""


def _metric_cards(result, unit: str) -> None:
    data = result[result["indicator_key"] == TARGET_INDICATOR].sort_values("horizon")
    responses = data["response"].to_numpy()
    peak_idx = int(abs(responses).argmax()) if len(responses) else 0
    absorbed = absorption_horizon(responses, data["horizon"].to_numpy())
    col1, col2, col3 = st.columns(3)
    col1.metric(f"Tác động lũy kế lên {TARGET_INDICATOR}", f"{data['cumulative_pct'].iloc[-1]:+.2f}%",
                help=f"Sau {int(data['horizon'].iloc[-1])} {unit}, tính trên mức giá")
    col2.metric("Phản ứng mạnh nhất", f"{responses[peak_idx] * 100:+.2f}%", help=f"Tại kỳ {int(data['horizon'].iloc[peak_idx])}")
    col3.metric("Thời gian hấp thụ", f"{absorbed} {unit}" if absorbed is not None else "chưa tắt",
                help="Số kỳ để phản ứng giảm dưới 5% mức đỉnh")


def _shock_panel(model_key: str, db_path: str | None) -> None:
    engine = get_engine(model_key, db_path)
    unit = HORIZON_UNITS[model_key]
    sliders = SHOCK_SLIDERS[model_key]

    if model_key == "daily_market":
        options = [""] + list(SCENARIOS)
        st.selectbox("Nạp kịch bản mẫu", options, key="p07_preset",
                     format_func=lambda k: "Tự chọn" if not k else SCENARIOS[k]["label"],
                     on_change=_apply_preset, args=(model_key,))

    columns = st.columns(len(sliders))
    shocks = {}
    for column, (key, spec) in zip(columns, sliders.items()):
        state_key = f"p07_{model_key}_{key}"
        if state_key not in st.session_state:
            st.session_state[state_key] = float(spec["default"])
        with column:
            shocks[key] = st.slider(f"{spec['label']} ({UNIT_LABELS[spec['unit']]})", float(spec["min"]),
                                    float(spec["max"]), step=float(spec["step"]), key=state_key,
                                    on_change=_clear_preset)

    active = {k: v for k, v in shocks.items() if v != 0}
    if not active:
        st.info("Kéo một thanh trượt để tạo cú sốc. Các biến được kéo sẽ thay đổi đúng bằng giá trị đã chọn ngay kỳ đầu.")
        return
    flagged = engine.out_of_history(active)
    if flagged:
        st.warning("Cú sốc của " + ", ".join(flagged) + " vượt mọi biến động một kỳ từng quan sát trong 2015–2024. "
                   "Mô hình tuyến tính chỉ cho biết hướng và độ lớn tương đối khi ngoại suy xa như vậy.")

    result = engine.simulate(active)
    _metric_cards(result, unit)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(scenario_charts.cumulative_impact_figure(result, TARGET_INDICATOR, unit),
                        use_container_width=True, key=f"p07_impact_{model_key}")
    with right:
        fan = engine.scenario_forecast(active, TARGET_INDICATOR)
        st.plotly_chart(scenario_charts.fan_chart_figure(fan, TARGET_INDICATOR, unit),
                        use_container_width=True, key=f"p07_fan_{model_key}")
    with st.expander("Phản ứng của mọi biến (bảng số)"):
        table = result.pivot(index="horizon", columns="indicator_key", values="response") * 100
        st.dataframe(table.round(3), use_container_width=True)
        st.caption("Đơn vị: % log return mỗi kỳ (US10Y: điểm % × 100; CPI: điểm % gia tốc lạm phát; INDPRO: điểm chỉ số × 100).")


def _fed_panel(db_path: str | None) -> None:
    st.markdown("**Kịch bản Fed thay đổi lãi suất điều hành** (mô hình tháng, ΔFEDFUNDS là biến ngoại sinh)")
    col1, col2 = st.columns([2, 1])
    with col1:
        total = st.slider(FED_PATH_SLIDER["label"], float(FED_PATH_SLIDER["min"]), float(FED_PATH_SLIDER["max"]),
                          value=float(FED_PATH_SLIDER["default"]), step=float(FED_PATH_SLIDER["step"]), key="p07_fed_total")
    with col2:
        months = st.number_input("Chia đều trong (tháng)", min_value=1, max_value=12,
                                 value=int(FED_PATH_SLIDER["months"]), key="p07_fed_months")
    if total == 0:
        st.caption("Kéo thanh trượt để xem tác động của chu kỳ tăng lãi suất lên VN-Index.")
        return
    result = get_fed_simulator(db_path).simulate(total, months=int(months))
    _metric_cards(result, "tháng")
    st.plotly_chart(scenario_charts.cumulative_impact_figure(result, TARGET_INDICATOR, "tháng"),
                    use_container_width=True, key="p07_fed_impact")
    st.caption("Hệ số của ΔFEDFUNDS là quan hệ thống kê dạng rút gọn trong mẫu 2015–2024, không phải tác động nhân quả đã nhận dạng.")


def render_scenario_simulator(in_tab: bool = True, *, db_path: str | Path | None = None) -> None:
    '''Vẽ toàn bộ Phần 7: mô phỏng cú sốc, so sánh kịch bản, mạng lưới PyVis và Sankey FEVD'''
    db_path = str(db_path) if db_path is not None else None
    if in_tab:
        st.subheader("Mô phỏng kịch bản What-if & mạng lưới rủi ro · Phần 7")
    st.caption("Kéo thanh trượt để giả lập cú sốc lãi suất, giá dầu, đồng USD hoặc chứng khoán Mỹ. "
               "Kết quả tính từ hàm phản ứng xung lực của mô hình VAR ở Phần 5, không huấn luyện lại.")

    missing = get_missing_tables(db_path)
    if missing:
        st.error("CSDL Gold chưa có kết quả của Phần 5 (thiếu " + ", ".join(missing) + "). "
                 "Hãy chạy: python src/05_multidim_var/run_pipeline.py --no-figures")
        return
    model_key = st.radio("Khung thời gian", list(MODEL_LABELS), format_func=MODEL_LABELS.get,
                         horizontal=True, key="p07_model")
    try:
        get_engine(model_key, db_path)  # nạp và cache trước để báo lỗi gọn nếu kết quả Phần 5 hỏng
    except (FileNotFoundError, ValueError, duckdb.Error) as exc:
        st.error(f"Chưa đọc được kết quả Phần 5: {exc}. Hãy chạy python src/05_multidim_var/run_pipeline.py.")
        return
    unit = HORIZON_UNITS[model_key]

    tab_shock, tab_compare, tab_network, tab_sankey = st.tabs(
        ["Mô phỏng cú sốc", "So sánh kịch bản", "Mạng lưới lan truyền", "Dòng rủi ro (Sankey)"])

    with tab_shock:
        _shock_panel(model_key, db_path)
        if model_key == "monthly_macro":
            st.divider()
            _fed_panel(db_path)

    with tab_compare:
        if model_key != "daily_market":
            st.info("Bốn kịch bản mẫu được định nghĩa trên mô hình ngày. Chọn khung thời gian \"Ngắn hạn\" để so sánh.")
        else:
            table = get_compare_table(model_key, db_path)
            st.plotly_chart(scenario_charts.comparator_figure(table, TARGET_INDICATOR, unit),
                            use_container_width=True, key="p07_compare")
            st.caption("Biên độ mỗi kịch bản nằm trong vùng biến động một phiên từng quan sát 2015–2024.")

    with tab_network:
        st.caption("Mũi tên X → Y: quá khứ của X giúp dự báo Y (Granger). Màu: chiều tác động lấy từ IRF. "
                   "Nhấp vào một nút để làm nổi các đường lan truyền của nó.")
        components.html(get_network_html(model_key, db_path), height=660, scrolling=False)

    with tab_sankey:
        sankey_figure, (source, share) = get_sankey(model_key, db_path)
        st.plotly_chart(sankey_figure, use_container_width=True, key=f"p07_sankey_{model_key}")
        st.caption(f"Sau {SANKEY_HORIZON} {unit}, nguồn bên ngoài lớn nhất của biến động {TARGET_INDICATOR} là {source} "
                   f"({share:.1f}%).")


if __name__ == "__main__":
    st.set_page_config(page_title="Phần 7 · What-if & mạng lưới rủi ro", layout="wide")
    render_scenario_simulator(in_tab=False)
