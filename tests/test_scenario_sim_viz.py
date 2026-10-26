"""Kiểm thử Phần 7: động cơ What-if, mạng lưới rủi ro và sơ đồ Sankey.

Phần lớn test dùng một mô hình giả nhỏ (FakeService) dựng từ ma trận tam giác dưới tự chọn,
nên không cần Gold DB. Các test đánh dấu requires_p5 chạy trên Gold thật và tự bỏ qua
khi máy chưa có kết quả của Phần 5.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

P7_DIR = Path(__file__).resolve().parents[1] / "src" / "07_scenario_sim_viz"
sys.path.insert(0, str(P7_DIR))

from config_p7 import DEFAULT_DB_PATH, SCENARIOS  # noqa: E402
import scenario_engine  # noqa: E402
from scenario_engine import ScenarioEngine, cumulative_pct, to_model_units  # noqa: E402


def _has_p5_tables() -> bool:
    if not DEFAULT_DB_PATH.exists():
        return False
    import duckdb
    con = duckdb.connect(str(DEFAULT_DB_PATH), read_only=True)
    try:
        tables = {row[0] for row in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    finally:
        con.close()
    return {"fact_irf", "fact_var_forecast", "fact_granger_causality", "fact_fevd"} <= tables


requires_p5 = pytest.mark.skipif(not _has_p5_tables(), reason="Gold DB chưa có kết quả Phần 5")

VARIABLES = ["US10Y", "OIL_WTI", "SP500", "VNINDEX"]
# Ma trận tác động tức thời P (tam giác dưới, theo thứ tự Cholesky) và ma trận chuyển A
P = np.array([
    [0.05, 0.00, 0.00, 0.00],
    [0.10, 0.03, 0.00, 0.00],
    [-0.02, 0.01, 0.01, 0.00],
    [-0.01, 0.005, 0.004, 0.012],
])
A = np.array([
    [0.1, 0.0, 0.0, 0.0],
    [0.0, 0.1, 0.0, 0.0],
    [0.0, 0.0, 0.05, 0.0],
    [0.0, 0.1, 0.4, 0.1],
])
H = 6


class FakeService:
    """Giả lập VARAnalyticsService: IRF Theta_h = A^h · P, dự báo cơ sở bằng 0 với dải ±1."""

    def __init__(self):
        self.model_key = "daily_market"
        self.variables = VARIABLES
        self.max_horizon = H
        rows, theta = [], P.copy()
        for h in range(H + 1):
            for i, response in enumerate(VARIABLES):
                for j, impulse in enumerate(VARIABLES):
                    rows.append({"impulse_key": impulse, "response_key": response, "horizon": h,
                                 "irf_value": theta[i, j]})
            theta = A @ theta
        self.irf = pd.DataFrame(rows)
        self.forecast = pd.DataFrame([
            {"indicator_key": key, "horizon": h, "point_forecast": 0.001 * h,
             "lower_80": -1.0, "upper_80": 1.0, "lower_95": -2.0, "upper_95": 2.0}
            for key in VARIABLES for h in range(1, H + 1)
        ])


@pytest.fixture
def engine():
    history = pd.DataFrame({"min": [-0.3, -0.6, -0.13, -0.07], "max": [0.27, 0.32, 0.09, 0.05]}, index=VARIABLES)
    return ScenarioEngine(service=FakeService(), history=history)


def response_of(frame, key, column="response"):
    return frame[frame["indicator_key"] == key].sort_values("horizon")[column].to_numpy()


# Đổi đơn vị

def test_to_model_units():
    assert to_model_units(10, "pct") == pytest.approx(np.log(1.10))
    assert to_model_units(-30, "pct") == pytest.approx(np.log(0.70))
    assert to_model_units(0.25, "pp") == 0.25
    assert to_model_units(0.2, "log_pp") == pytest.approx(0.002)
    assert to_model_units(-2, "points") == -2
    with pytest.raises(ValueError):
        to_model_units(-100, "pct")
    with pytest.raises(ValueError):
        to_model_units(1, "unknown")


def test_cumulative_pct_compounds_log_returns():
    result = cumulative_pct(np.array([np.log(1.10), np.log(1.10)]))
    assert result == pytest.approx([10.0, 21.0])


# Mô phỏng cú sốc

def test_single_shock_matches_p5_formula(engine):
    '''Một biến: Response_h = Theta_h[:, j] · delta / Theta_0[j, j] (công thức simulate_shock của Phần 5)'''
    delta = 0.25
    result = engine.simulate({"US10Y": delta})
    theta = P.copy()
    for h in range(H + 1):
        expected = theta[:, 0] * delta / P[0, 0]
        got = result[result["horizon"] == h].set_index("indicator_key").loc[VARIABLES, "response"].to_numpy()
        assert got == pytest.approx(expected)
        theta = A @ theta


def test_multi_shock_hits_every_target_at_impact(engine):
    shocks = {"OIL_WTI": 40.0, "US10Y": 0.5}
    result = engine.simulate(shocks)
    impact = result[result["horizon"] == 0].set_index("indicator_key")["response"]
    assert impact["OIL_WTI"] == pytest.approx(np.log(1.40))
    assert impact["US10Y"] == pytest.approx(0.5)


def test_earlier_variables_do_not_move_at_impact(engine):
    '''Cholesky: sốc SP500 không làm US10Y, OIL_WTI (đứng trước) thay đổi tại kỳ 0'''
    impact = engine.simulate({"SP500": -10.0})
    impact = impact[impact["horizon"] == 0].set_index("indicator_key")["response"]
    assert impact["US10Y"] == 0
    assert impact["OIL_WTI"] == 0
    assert impact["VNINDEX"] != 0


def test_simulation_is_linear(engine):
    one = response_of(engine.simulate({"US10Y": 0.25}, in_model_units=True), "VNINDEX")
    two = response_of(engine.simulate({"US10Y": 0.50}, in_model_units=True), "VNINDEX")
    assert two == pytest.approx(2 * one)


def test_zero_shock_gives_zero_response(engine):
    result = engine.simulate({"US10Y": 0.0, "OIL_WTI": 0.0})
    assert (result["response"] == 0).all()


def test_cumulative_columns(engine):
    result = engine.simulate({"OIL_WTI": 20.0})
    vn = result[result["indicator_key"] == "VNINDEX"].sort_values("horizon")
    assert vn["cumulative"].to_numpy() == pytest.approx(np.cumsum(vn["response"].to_numpy()))
    assert vn["cumulative_pct"].to_numpy() == pytest.approx(np.expm1(vn["cumulative"].to_numpy()) * 100)


def test_invalid_inputs_raise(engine):
    with pytest.raises(ValueError):
        engine.simulate({"FEDFUNDS": 0.25})
    with pytest.raises(ValueError):
        engine.simulate({"US10Y": 0.25}, horizon=H + 1)


def test_scenario_forecast_shifts_baseline_and_bands(engine):
    shocks = {"SP500": -10.0}
    fan = engine.scenario_forecast(shocks, "VNINDEX")
    response = response_of(engine.simulate(shocks), "VNINDEX")
    assert list(fan["horizon"]) == list(range(1, H + 1))
    assert fan["shift"].to_numpy() == pytest.approx(response[:H])
    assert fan["scenario"].to_numpy() == pytest.approx(fan["baseline"].to_numpy() + fan["shift"].to_numpy())
    assert (fan["upper_95"] - fan["lower_95"]).to_numpy() == pytest.approx(np.full(H, 4.0))


def test_compare_scenarios_covers_all_and_baseline_is_flat(engine):
    specs = {key: spec for key, spec in SCENARIOS.items() if set(spec["shocks"]) <= set(VARIABLES)}
    table = engine.compare_scenarios(specs, "VNINDEX")
    assert set(table["scenario"]) == set(specs)
    assert (table.loc[table["scenario"] == "baseline", "cumulative_pct"] == 0).all()


def test_out_of_history_flags_extreme_shocks(engine):
    assert engine.out_of_history({"OIL_WTI": 20.0}) == []
    assert engine.out_of_history({"OIL_WTI": 50.0}) == ["OIL_WTI"]
    assert engine.out_of_history({"US10Y": 1.5}) == ["US10Y"]


@requires_p5
def test_level_series_history_uses_deviation_not_level():
    '''INDPRO được giữ ở mức gốc (~100 điểm): cú sốc nhỏ không bị cảnh báo, cú sốc lớn hơn mọi độ lệch thì bị'''
    engine = ScenarioEngine("monthly_macro")
    history = engine.historical_range()
    assert history.loc["INDPRO", "min"] < 0 < history.loc["INDPRO", "max"]
    assert engine.out_of_history({"INDPRO": 0.25}) == []
    assert engine.out_of_history({"INDPRO": history.loc["INDPRO", "max"] + 1}) == ["INDPRO"]


# Chạy trên Gold thật

@requires_p5
def test_engine_matches_var_service_on_gold():
    from var_service import VARAnalyticsService

    service = VARAnalyticsService("daily_market")
    engine = ScenarioEngine(service=service)
    ours = engine.simulate({"SP500": 0.01}, in_model_units=True)
    theirs = service.simulate_shock("SP500", delta_shock=0.01, horizon=service.max_horizon)
    merged = ours.merge(theirs, on=["horizon", "indicator_key"], suffixes=("_p7", "_p5"))
    assert merged["response_p7"].to_numpy() == pytest.approx(merged["response_p5"].to_numpy())


@requires_p5
def test_recalculation_under_100ms_on_gold():
    engine = ScenarioEngine("daily_market")
    start = time.perf_counter()
    engine.simulate({"US10Y": 0.5, "OIL_WTI": 30.0, "DXY": 2.0})
    engine.scenario_forecast({"US10Y": 0.5, "OIL_WTI": 30.0, "DXY": 2.0})
    assert time.perf_counter() - start < 0.1


@requires_p5
def test_fed_path_is_zero_at_baseline_and_linear():
    sim = scenario_engine.FedPathSimulator()
    zero = sim.simulate(0.0)
    assert np.allclose(zero["response"], 0)
    one = response_of(sim.simulate(0.5), "VNINDEX")
    two = response_of(sim.simulate(1.0), "VNINDEX")
    assert two == pytest.approx(2 * one)
    assert sim.fed_path(1.0, months=4, horizon=6) == pytest.approx([0.25, 0.25, 0.25, 0.25, 0, 0])


# Mạng lưới rủi ro

import risk_network  # noqa: E402


def make_granger():
    return pd.DataFrame([
        {"cause_key": "SP500", "effect_key": "VNINDEX", "f_stat": 110.0, "p_value": 0.0001},
        {"cause_key": "OIL_WTI", "effect_key": "VNINDEX", "f_stat": 4.5, "p_value": 0.03},
        {"cause_key": "US10Y", "effect_key": "SP500", "f_stat": 6.0, "p_value": 0.012},
        {"cause_key": "VNINDEX", "effect_key": "US10Y", "f_stat": 1.2, "p_value": 0.30},
    ])


def test_build_edges_filters_and_encodes():
    edges = risk_network.build_edges(make_granger(), FakeService().irf)
    assert set(zip(edges["cause_key"], edges["effect_key"])) == {
        ("SP500", "VNINDEX"), ("OIL_WTI", "VNINDEX"), ("US10Y", "SP500")}
    tier = dict(zip(edges["cause_key"], edges["tier"]))
    assert tier == {"SP500": "strong", "OIL_WTI": "weak", "US10Y": "weak"}
    assert edges.loc[edges["cause_key"] == "SP500", "width"].item() > edges.loc[edges["cause_key"] == "OIL_WTI", "width"].item()
    strict = risk_network.build_edges(make_granger(), FakeService().irf, alpha=0.01)
    assert list(strict["cause_key"]) == ["SP500"]


def test_edge_sign_comes_from_lagged_irf():
    '''Theta_h = A^h·P: phản ứng trễ của VNINDEX trước SP500 dương, của SP500 trước US10Y âm'''
    edges = risk_network.build_edges(make_granger(), FakeService().irf).set_index("cause_key")
    assert edges.loc["SP500", "sign"] == 1
    assert edges.loc["US10Y", "sign"] == -1
    assert edges.loc["SP500", "color"] == risk_network.COLORS["positive"]
    assert edges.loc["US10Y", "color"] == risk_network.COLORS["negative"]


def test_node_size_follows_out_degree():
    edges = risk_network.build_edges(make_granger(), FakeService().irf)
    nodes = risk_network.node_metrics(VARIABLES, edges).set_index("indicator_key")
    assert nodes.loc["VNINDEX", "in_degree"] == 2
    assert nodes.loc["VNINDEX", "out_degree"] == 0
    assert nodes.loc["SP500", "size"] > nodes.loc["VNINDEX", "size"]


def test_network_html_is_offline_and_interactive():
    html = risk_network.render_network_html(VARIABLES, make_granger(), FakeService().irf)
    assert "bootstrap" not in html
    assert "cdn.jsdelivr" not in html and "unpkg.com" not in html
    assert "p07-alpha" in html and "p07-physics" in html
    assert '"p": 0.03' in html


def test_node_metrics_follow_significance_filter():
    '''Ở p < 0.01 chỉ còn cạnh SP500 -> VNINDEX: kích thước và out-degree phải tính lại theo ngưỡng'''
    by_alpha = risk_network.node_metrics_by_alpha(VARIABLES, make_granger(), FakeService().irf)
    loose = by_alpha[0.05].set_index("indicator_key")
    strict = by_alpha[0.01].set_index("indicator_key")
    assert loose.loc["US10Y", "out_degree"] == 1 and strict.loc["US10Y", "out_degree"] == 0
    assert strict.loc["US10Y", "size"] < loose.loc["US10Y", "size"]
    html = risk_network.render_network_html(VARIABLES, make_granger(), FakeService().irf)
    assert '"0.01"' in html and "Phát tán tới 0 biến" in html


def test_network_png_draws_every_edge():
    fig = risk_network.plot_network_png(VARIABLES, make_granger(), FakeService().irf, "test")
    assert len(fig.axes[0].patches) >= 3
    import matplotlib.pyplot as plt
    plt.close(fig)


# Sơ đồ Sankey FEVD

import risk_sankey  # noqa: E402


def make_fevd():
    rows = []
    shares = {"VNINDEX": {"US10Y": 0.01, "OIL_WTI": 0.02, "SP500": 0.07, "VNINDEX": 0.90},
              "SP500": {"US10Y": 0.05, "OIL_WTI": 0.03, "SP500": 0.92, "VNINDEX": 0.00}}
    for response, row in shares.items():
        for shock, share in row.items():
            for h in (1, 12):
                rows.append({"response_key": response, "shock_key": shock, "horizon": h, "variance_share": share})
    return pd.DataFrame(rows)


def test_sankey_links_sum_to_100_per_target():
    links = risk_sankey.sankey_links(make_fevd(), ("VNINDEX", "SP500"), 12)
    assert links.groupby("target")["value"].sum().to_dict() == pytest.approx({"VNINDEX": 100.0, "SP500": 100.0})
    assert list(links["target"].unique()) == ["VNINDEX", "SP500"]
    own = links[links["is_own"]]
    assert set(own["source"]) == {"VNINDEX (nội tại)", "SP500 (nội tại)"}


def test_sankey_missing_horizon_raises():
    with pytest.raises(ValueError):
        risk_sankey.sankey_links(make_fevd(), ("VNINDEX",), 5)


def test_sankey_figure_and_png():
    fig = risk_sankey.build_sankey_figure(make_fevd(), "monthly_macro")
    sankey = fig.data[0]
    assert sum(sankey.link.value) == pytest.approx(200.0, abs=0.05)
    assert "cận trên" in fig.layout.annotations[0].text
    png = risk_sankey.plot_sankey_png(make_fevd(), "daily_market")
    import matplotlib.pyplot as plt
    assert len(png.axes[0].patches) > 0
    plt.close(png)


def test_sankey_plotly_values_are_not_rounded():
    fevd = make_fevd()
    fevd.loc[fevd["shock_key"] == "US10Y", "variance_share"] = 0.012345
    fevd.loc[(fevd["response_key"] == "VNINDEX") & (fevd["shock_key"] == "VNINDEX"), "variance_share"] = 0.887655
    sankey = risk_sankey.build_sankey_figure(fevd, "daily_market").data[0]
    assert 1.2345 in [round(v, 4) for v in sankey.link.value]


def test_spread_labels_keeps_minimum_gap_and_order():
    anchors = [0.90, 0.89, 0.885, 0.50, 0.10]
    placed = risk_sankey.spread_labels(anchors, 0.03)
    ordered = sorted(placed, reverse=True)
    assert all(a - b >= 0.03 - 1e-9 for a, b in zip(ordered, ordered[1:]))
    assert sorted(range(5), key=lambda i: -placed[i]) == sorted(range(5), key=lambda i: -anchors[i])
    assert placed[3] == pytest.approx(0.50) and placed[4] == pytest.approx(0.10)


def test_dominant_external_source():
    assert risk_sankey.dominant_external_source(make_fevd(), "VNINDEX", 12) == ("SP500", 7.0)


# Biểu đồ kịch bản và thời gian hấp thụ

import scenario_charts  # noqa: E402
from scenario_engine import absorption_horizon  # noqa: E402


def test_absorption_horizon():
    assert absorption_horizon(np.array([0.0, 1.0, 0.5, 0.04, 0.01, 0.0])) == 3
    assert absorption_horizon(np.zeros(5)) is None
    assert absorption_horizon(np.array([1.0, 1.0, 1.0])) is None
    # Chuỗi bắt đầu từ kỳ 1 (kịch bản Fed): trả về nhãn kỳ thật, không phải vị trí mảng
    assert absorption_horizon(np.array([1.0, 0.5, 0.04, 0.01]), horizons=[1, 2, 3, 4]) == 3


@requires_p5
def test_fed_absorption_uses_month_labels():
    sim = scenario_engine.FedPathSimulator()
    data = sim.simulate(1.0, months=1).query("indicator_key == 'VNINDEX'").sort_values("horizon")
    responses, months = data["response"].to_numpy(), data["horizon"].to_numpy()
    absorbed = absorption_horizon(responses, months)
    if absorbed is not None:
        after = np.abs(responses[months >= absorbed])
        assert (after < 0.05 * np.abs(responses).max()).all()
        assert np.abs(responses[months == absorbed - 1]).item() >= 0.05 * np.abs(responses).max()


def test_scenario_charts_build(engine):
    import matplotlib.pyplot as plt

    shocks = {"OIL_WTI": 30.0}
    fan = engine.scenario_forecast(shocks, "VNINDEX")
    fig = scenario_charts.fan_chart_figure(fan, "VNINDEX", "phiên")
    assert len(fig.data) == 4
    impact = scenario_charts.cumulative_impact_figure(engine.simulate(shocks), "VNINDEX", "phiên")
    assert impact.data[1].y[-1] == pytest.approx(
        engine.simulate(shocks).query("indicator_key == 'VNINDEX'")["cumulative_pct"].iloc[-1])
    specs = {key: spec for key, spec in SCENARIOS.items() if set(spec["shocks"]) <= set(VARIABLES)}
    table = engine.compare_scenarios(specs, "VNINDEX")
    assert len(scenario_charts.comparator_figure(table, "VNINDEX").data) == len(specs)
    for png in (scenario_charts.comparator_png(table, "VNINDEX"), scenario_charts.fan_chart_png(fan, "VNINDEX")):
        assert png.axes[0].lines
        plt.close(png)


def test_sankey_source_and_target_nodes_are_distinct():
    '''SP500 vừa là nguồn của VN-Index vừa là đích: phải là hai nút khác nhau, không tạo vòng'''
    fig = risk_sankey.build_sankey_figure(make_fevd(), "daily_market")
    sankey = fig.data[0]
    labels = list(sankey.node.label)
    assert "SP500" in labels and "Biến động SP500" in labels
    assert all(s != t for s, t in zip(sankey.link.source, sankey.link.target))
    targets = {labels[t] for t in sankey.link.target}
    assert targets == {"Biến động VNINDEX", "Biến động SP500"}


# Component Streamlit

@requires_p5
def test_streamlit_component_runs_without_errors():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(P7_DIR / "scenario_simulator.py"), default_timeout=60).run()
    assert not app.exception
    app.slider(key="p07_daily_market_OIL_WTI").set_value(30.0).run()
    assert not app.exception
    assert any("Tác động lũy kế" in m.label for m in app.metric)
    app.radio(key="p07_model").set_value("monthly_macro").run()
    app.slider(key="p07_fed_total").set_value(1.0).run()
    assert not app.exception


# Pipeline dòng lệnh (ghi ra thư mục tạm, không đụng deliverables/)

@requires_p5
def test_pipeline_writes_all_outputs_to_given_folder(tmp_path):
    import json
    import run_scenario_pipeline

    output = run_scenario_pipeline.run(out_dir=tmp_path / "fig", summary_path=tmp_path / "summary.json")
    names = {p.name for p in output["files"]}
    for expected in ("granger_network_daily_market.html", "granger_network_monthly_macro.png",
                     "fevd_sankey_monthly_macro.png", "whatif_stress_test.png", "whatif_fed_path.png",
                     "whatif_fan_energy_crisis.png", "summary.json"):
        assert expected in names
    assert all(p.exists() and p.stat().st_size > 0 for p in output["files"])
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert set(summary["scenarios"]) == {"hawkish_fed", "energy_crisis", "double_dip"}
    assert summary["fed_path"]["total_pp"] == 1.0
    p_values = [e["p_value"] for e in summary["models"]["daily_market"]["edges"]]
    assert all(0 < p < 0.05 for p in p_values)          # p-value rất nhỏ không bị làm tròn thành 0
    expected_files = {f"{kind}_{model}.{ext}" for model in ("daily_market", "monthly_macro")
                      for kind, ext in (("granger_network", "html"), ("granger_network", "png"), ("fevd_sankey", "png"))}
    expected_files |= {"whatif_stress_test.png", "whatif_fed_path.png", "summary.json"}
    expected_files |= {f"whatif_fan_{k}.png" for k in ("hawkish_fed", "energy_crisis", "double_dip")}
    assert names == expected_files


@requires_p5
def test_preset_resets_when_slider_moves_and_can_be_reloaded():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(P7_DIR / "scenario_simulator.py"), default_timeout=60).run()
    app.selectbox(key="p07_preset").set_value("energy_crisis").run()
    assert app.slider(key="p07_daily_market_OIL_WTI").value == 35.0
    app.slider(key="p07_daily_market_OIL_WTI").set_value(10.0).run()
    assert app.selectbox(key="p07_preset").value == ""
    app.selectbox(key="p07_preset").set_value("energy_crisis").run()
    assert app.slider(key="p07_daily_market_OIL_WTI").value == 35.0
    assert not app.exception


def test_component_shows_guidance_when_p5_tables_missing(tmp_path):
    '''CSDL không có bảng Phần 5 (hoặc không tồn tại): hiện hướng dẫn, không văng traceback'''
    from streamlit.testing.v1 import AppTest

    missing_db = tmp_path / "khong_ton_tai.duckdb"
    assert scenario_engine.missing_p5_tables(missing_db) == list(scenario_engine.P5_TABLES)

    def app(p7_dir, db):
        import sys
        sys.path.insert(0, p7_dir)
        from scenario_simulator import render_scenario_simulator
        render_scenario_simulator(db_path=db)

    at = AppTest.from_function(app, args=(str(P7_DIR), str(missing_db)), default_timeout=60).run()
    assert not at.exception
    assert any("run_pipeline.py" in e.value for e in at.error)
