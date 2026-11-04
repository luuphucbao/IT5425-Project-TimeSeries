# test_simulation.py - Bo kiem thu tu dong toan dien cho Module 07: Scenario Simulation & Risk Network
# Nhom 7 - IT5425: Quan tri du lieu va Truc quan hoa chuoi thoi gian
# Tuan thu nghiem ngat pytest testing standard, kiem thu toan ven tu tinh toan ma tran toi giao dien truc quan

import os
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import plotly.graph_objects as go
import matplotlib.pyplot as plt

# ------------------------------------------------------------------------------
# 1. NAP DUONG DAN HE THONG VA CAC MODULE CUA DU AN
# ------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
VIZ_07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
VAR_05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
DE_01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

if str(VIZ_07_DIR) in sys.path:
    sys.path.remove(str(VIZ_07_DIR))
sys.path.insert(0, str(VIZ_07_DIR))

for path_dir in [str(VAR_05_DIR), str(DE_01_DIR), str(PROJECT_ROOT)]:
    if path_dir not in sys.path:
        sys.path.insert(0, path_dir)

for mod_name in ["constants", "data_access", "network_graph", "sankey_diagram", "whatif_engine", "scenario_simulator"]:
    if mod_name in sys.modules:
        mod_file = getattr(sys.modules[mod_name], "__file__", "")
        if "07_scenario_sim_viz" not in str(mod_file):
            del sys.modules[mod_name]

try:
    from constants import (
        COLOR_MARKET_NODE,
        COLOR_MACRO_NODE,
        COLOR_EDGE_POSITIVE,
        COLOR_EDGE_NEGATIVE,
        COLOR_BASELINE_LINE,
        COLOR_SHOCK_HAWKISH,
        HISTORICAL_SCENARIOS,
        SHOCK_PARAMS_CONFIG,
        SYSTEM_VARIABLES_11,
        VARIABLE_LABELS,
        VARIABLE_CATEGORIES,
        SANKEY_COLORS,
        get_tufte_layout,
    )
    from data_access import ScenarioDataAccessor
    from network_graph import (
        build_networkx_graph,
        build_pyvis_network_html,
        plot_static_network_graph,
    )
    from sankey_diagram import (
        prepare_sankey_data,
        build_fevd_sankey_chart,
    )
    from whatif_engine import (
        run_whatif_simulation,
        build_scenario_fan_chart,
        build_scenario_comparator,
    )
    from scenario_simulator import (
        render_scenario_simulator,
        ScenarioSimulatorComponent,
    )
except ImportError as e:
    pytest.fail(f"Loi import module tu src/07_scenario_sim_viz: {e}")


# ==============================================================================
# FIXTURES DUNG CHUNG CHO TEST SUITE PHAN 7
# ==============================================================================
@pytest.fixture(scope="module")
def sample_granger_df():
    """Mau DataFrame Granger causality hop le phuc vu kiem thu Network Graph."""
    data = [
        {"source": "FEDFUNDS", "target": "VNINDEX", "f_stat": 4.85, "p_value": 0.005, "lag_order": 2, "is_significant": True},
        {"source": "OIL_WTI", "target": "CPI", "f_stat": 6.12, "p_value": 0.001, "lag_order": 2, "is_significant": True},
        {"source": "DXY", "target": "USDVND", "f_stat": 5.40, "p_value": 0.003, "lag_order": 1, "is_significant": True},
        {"source": "USDVND", "target": "VNINDEX", "f_stat": 3.20, "p_value": 0.025, "lag_order": 2, "is_significant": True},
        {"source": "SP500", "target": "VNINDEX", "f_stat": 7.80, "p_value": 0.0005, "lag_order": 1, "is_significant": True},
        {"source": "INDPRO", "target": "VNINDEX", "f_stat": 1.10, "p_value": 0.350, "lag_order": 2, "is_significant": False},
        {"source": "US10Y", "target": "SP500", "f_stat": 2.50, "p_value": 0.045, "lag_order": 2, "is_significant": True},
    ]
    return pd.DataFrame(data)


@pytest.fixture(scope="module")
def sample_fevd_df():
    """Mau DataFrame FEVD phuc vu kiem thu Sankey Diagram."""
    rows = []
    targets = ["VNINDEX", "USDVND", "SP500"]
    shocks = ["FEDFUNDS", "OIL_WTI", "DXY", "US10Y"]
    
    for t in targets:
        shares = [0.25, 0.20, 0.30, 0.25]
        for s, sh in zip(shocks, shares):
            rows.append({
                "target": t,
                "source": s,
                "horizon": 12,
                "variance_share": sh,
            })
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def data_accessor():
    """Tao doi tuong ScenarioDataAccessor ket noi DuckDB Gold."""
    return ScenarioDataAccessor()


# ==============================================================================
# TEST CASES
# ==============================================================================

def test_constants_and_preset_scenarios():
    """Kiem tra cac hang so, bang mau, danh muc bien va 4 kich ban mau."""
    # 1. Kiem tra danh muc 11 bien
    assert len(SYSTEM_VARIABLES_11) == 11
    assert "VNINDEX" in SYSTEM_VARIABLES_11
    assert "FEDFUNDS" in SYSTEM_VARIABLES_11
    assert "OIL_WTI" in SYSTEM_VARIABLES_11
    assert "USDVND" in SYSTEM_VARIABLES_11

    # 2. Kiem tra cau hinh thanh truot cu soc
    assert "FEDFUNDS" in SHOCK_PARAMS_CONFIG
    assert "OIL_WTI" in SHOCK_PARAMS_CONFIG
    fed_cfg = SHOCK_PARAMS_CONFIG["FEDFUNDS"]
    assert fed_cfg["min"] <= 0.0 <= fed_cfg["max"]
    assert "bps" in fed_cfg["unit"] or "điểm %" in fed_cfg["unit"]
    assert fed_cfg["is_rate"] is True

    oil_cfg = SHOCK_PARAMS_CONFIG["OIL_WTI"]
    assert oil_cfg["unit"] == "%"
    assert oil_cfg["is_rate"] is False

    # 3. Kiem tra cac kich ban preset lich su
    assert "baseline" in HISTORICAL_SCENARIOS
    assert "hawkish_fed" in HISTORICAL_SCENARIOS
    assert "covid_lockdown" in HISTORICAL_SCENARIOS
    assert "bond_liquidity_shock" in HISTORICAL_SCENARIOS
    assert "energy_crisis" in HISTORICAL_SCENARIOS

    hawkish = HISTORICAL_SCENARIOS["hawkish_fed"]
    assert hawkish["shocks"].get("FEDFUNDS", 0) > 0

    # 4. Kiem tra ham layout Tufte
    layout = get_tufte_layout(title="Test Tufte")
    assert layout["plot_bgcolor"].lower() == "#ffffff"
    assert "title" in layout
    assert "Test Tufte" in layout["title"]["text"]


def test_data_accessor_gold_queries(data_accessor):
    """Kiem tra kha nang truy van CSDL Gold qua ScenarioDataAccessor."""
    # 1. Bang Granger Causality
    granger_df = data_accessor.get_granger_causality(frequency="MONTHLY", p_value_max=0.10)
    assert isinstance(granger_df, pd.DataFrame)
    if not granger_df.empty:
        assert "source" in granger_df.columns
        assert "target" in granger_df.columns
        assert "f_stat" in granger_df.columns
        assert "p_value" in granger_df.columns

    # 2. Bang FEVD
    fevd_df = data_accessor.get_fevd(frequency="MONTHLY", horizon=12)
    assert isinstance(fevd_df, pd.DataFrame)
    if not fevd_df.empty:
        assert "source" in fevd_df.columns
        assert "target" in fevd_df.columns
        assert "variance_share" in fevd_df.columns

    # 3. Bang Chow Test
    chow_df = data_accessor.get_chow_tests()
    assert isinstance(chow_df, pd.DataFrame)

    # 4. Khoi tao VAR Analytics Service
    var_svc = data_accessor.get_var_service(frequency="MONTHLY")
    assert var_svc is not None


def test_networkx_graph_construction_and_centrality(sample_granger_df):
    """Kiem tra dung do thi mang luoi NetworkX va do luong Centrality."""
    G = build_networkx_graph(sample_granger_df, p_value_threshold=0.05)
    assert G.is_directed()
    assert G.number_of_nodes() > 0
    assert G.number_of_edges() > 0

    # Kiem tra thuoc tinh node
    for node, data in G.nodes(data=True):
        assert "label" in data
        assert "category" in data
        assert "out_degree" in data
        assert "in_degree" in data
        assert "betweenness" in data
        assert data["out_degree"] >= 0
        assert 0.0 <= data["betweenness"] <= 1.0

    # Kiem tra thuoc tinh edge
    for u, v, data in G.edges(data=True):
        assert "f_stat" in data
        assert "p_value" in data
        assert data["p_value"] <= 0.05
        assert "title" in data


def test_hairball_filtering_p_value(sample_granger_df):
    """Kiem tra co che loc p-value chong roi mat (Hairball Filter)."""
    g_strict = build_networkx_graph(sample_granger_df, p_value_threshold=0.005)
    g_relaxed = build_networkx_graph(sample_granger_df, p_value_threshold=0.05)

    assert g_strict.number_of_edges() <= g_relaxed.number_of_edges()
    # Canh có p_value = 0.025 khong duoc xuat hien trong g_strict
    for u, v, data in g_strict.edges(data=True):
        assert data["p_value"] <= 0.005


def test_pyvis_html_generation_in_ram(sample_granger_df):
    """Kiem tra sinh chuoi HTML PyVis hoan toan trong RAM ma khong ghi file."""
    html_dark = build_pyvis_network_html(
        sample_granger_df,
        p_value_threshold=0.05,
        physics_enabled=True,
        theme="dark",
    )
    assert isinstance(html_dark, str)
    assert len(html_dark) > 500
    assert "<html" in html_dark or "<div" in html_dark or "vis-network" in html_dark
    assert "#0e1117" in html_dark  # Mau nen dark mode

    html_light = build_pyvis_network_html(
        sample_granger_df,
        p_value_threshold=0.05,
        physics_enabled=False,
        theme="light",
    )
    assert isinstance(html_light, str)
    assert len(html_light) > 500
    assert "#ffffff" in html_light  # Mau nen light mode


def test_plot_static_network_graph(sample_granger_df):
    """Kiem tra ham ve bieu do tinh Matplotlib cho bao cao hoc thuat."""
    fig = plot_static_network_graph(sample_granger_df, p_value_threshold=0.05)
    assert isinstance(fig, plt.Figure)
    plt.close(fig)


def test_sankey_data_preparation_and_figure(sample_fevd_df):
    """Kiem tra chuyen doi du lieu FEVD va tao bieu do Sankey Diagram Plotly."""
    sankey_data = prepare_sankey_data(sample_fevd_df, horizon=12, min_variance_share=0.05)
    assert "node_labels" in sankey_data
    assert "node_colors" in sankey_data
    assert "link_sources" in sankey_data
    assert "link_targets" in sankey_data
    assert "link_values" in sankey_data

    # Kiem tra tong ti le cac nguon toi dich
    assert len(sankey_data["link_sources"]) == len(sankey_data["link_targets"]) == len(sankey_data["link_values"])

    fig = build_fevd_sankey_chart(sample_fevd_df, horizon=12, min_variance_share=0.05)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 1
    assert fig.data[0].type == "sankey"


def test_whatif_engine_execution_and_latency(data_accessor):
    """Kiem tra toc do thuc thi What-if Engine duoi 100ms va do chinh xac ket qua."""
    var_svc = data_accessor.get_var_service(frequency="MONTHLY")
    if var_svc is None:
        pytest.skip("Chua co VARAnalyticsService duoc khoi tao tu CSDL Gold.")

    shock_dict = {
        "FEDFUNDS": 1.0,
        "OIL_WTI": 20.0,
        "USDVND": 2.0,
    }

    t_start = time.perf_counter()
    sim_result = run_whatif_simulation(
        service=var_svc,
        shocks=shock_dict,
        target_var="VNINDEX",
        horizon=12,
    )
    t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    # Tieu chi hieu nang: Phai duoi 100ms
    assert t_elapsed_ms < 100.0, f"Thoi gian mo phong ({t_elapsed_ms:.1f}ms) vuot qua nguong 100ms!"

    # Kiem tra cau truc DataFrame ket qua tra ve
    assert isinstance(sim_result, pd.DataFrame)
    assert not sim_result.empty
    assert len(sim_result) == 12  # Horizon 1 toi 12
    assert "horizon" in sim_result.columns
    assert "baseline_level" in sim_result.columns
    assert "shocked_level" in sim_result.columns
    assert "delta_level_pct" in sim_result.columns
    assert "lower_level_80" in sim_result.columns
    assert "upper_level_80" in sim_result.columns
    assert "lower_level_95" in sim_result.columns
    assert "upper_level_95" in sim_result.columns

    # Kiem tra gia tri hop le khong bi NaN
    assert not sim_result["baseline_level"].isna().any()
    assert not sim_result["shocked_level"].isna().any()


def test_whatif_nonlinear_log_conversion(data_accessor):
    """Kiem tra chuyen doi phi tuyen ln(1 + delta) khong bi loi NaN khi co cu soc am."""
    var_svc = data_accessor.get_var_service(frequency="MONTHLY")
    if var_svc is None:
        pytest.skip("Chua co VARAnalyticsService duoc khoi tao.")

    # Cu soc giam gia dau -30%
    negative_shock = {"OIL_WTI": -30.0}
    sim_result = run_whatif_simulation(
        service=var_svc,
        shocks=negative_shock,
        target_var="VNINDEX",
        horizon=12,
    )

    # Tat ca cac diem du bao phai la so thuc hop le, khong co NaN hoac Inf
    assert not sim_result["shocked_level"].isna().any()
    assert not np.isinf(sim_result["shocked_level"]).any()


def test_scenario_fan_chart_nested_bands(data_accessor):
    """Kiem tra dai tin cay 80% long hoan toan ben trong dai tin cay 95% tren Fan Chart."""
    var_svc = data_accessor.get_var_service(frequency="MONTHLY")
    if var_svc is None:
        pytest.skip("Chua co VARAnalyticsService duoc khoi tao.")

    sim_result = run_whatif_simulation(
        service=var_svc,
        shocks={"FEDFUNDS": 1.0},
        target_var="VNINDEX",
        horizon=12,
    )

    # Kiem tra toan hoc: lower_95 <= lower_80 <= upper_80 <= upper_95
    for _, row in sim_result.iterrows():
        assert row["lower_level_95"] <= row["lower_level_80"] + 1e-3
        assert row["upper_level_80"] <= row["upper_level_95"] + 1e-3
        assert row["lower_level_80"] <= row["upper_level_80"]

    # Kiem tra ham ve Plotly Figure
    fig = build_scenario_fan_chart(sim_result, target_var="VNINDEX")
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 5  # Bao gom 95% lower/upper, 80% lower/upper, baseline, shocked


def test_scenario_comparator_multiples(data_accessor):
    """Kiem tra khung nhin doi chieu da kich ban tao du cac duong quy dao."""
    var_svc = data_accessor.get_var_service(frequency="MONTHLY")
    if var_svc is None:
        pytest.skip("Chua co VARAnalyticsService duoc khoi tao.")

    fig = build_scenario_comparator(var_svc, target_var="VNINDEX", horizon=12)
    assert isinstance(fig, go.Figure)
    # Phai co it nhat 4 kich ban duoc ve
    assert len(fig.data) >= 4


def test_component_class_interface():
    """Kiem tra lop ScenarioSimulatorComponent co day du phuong thuc render."""
    component = ScenarioSimulatorComponent()
    assert hasattr(component, "render")
    assert hasattr(component, "data_accessor")
    assert callable(component.render)


def test_exported_figures_exist_and_valid():
    """Kiem tra su ton tai va kich thuoc hop le (> 50 KB) cua 5 bieu do mau xuat ban."""
    fig_dir = PROJECT_ROOT / "deliverables" / "figures" / "07_scenario_sim_viz"
    expected_files = [
        "p07_granger_risk_network.png",
        "p07_fevd_impact_sankey.png",
        "p07_whatif_fan_chart_hawkish.png",
        "p07_whatif_fan_chart_oil_shock.png",
        "p07_scenario_comparison_grid.png",
    ]

    for fname in expected_files:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Thieu tep bieu do xuat ban: {fname}"
        file_size_kb = fpath.stat().st_size / 1024.0
        assert file_size_kb > 50.0, f"Tep {fname} co kich thuoc qua nho ({file_size_kb:.1f} KB <= 50 KB)!"


# ==============================================================================
# KIEM THU DONG CO WHAT-IF BANG DICH VU GIA LAP (KHONG CAN CSDL GOLD)
# ==============================================================================
class FakeVARService:
    """Dich vu gia lap co IRF tam giac duoi, de doi chieu ket qua voi phep tinh tay."""

    variables = ["FEDFUNDS", "CPI", "DXY", "USDVND", "VNINDEX"]
    theta_0 = np.array([
        [0.20, 0.00, 0.00, 0.00, 0.00],
        [0.01, 0.02, 0.00, 0.00, 0.00],
        [0.03, 0.00, 0.10, 0.00, 0.00],
        [0.02, 0.00, 0.40, 0.05, 0.00],
        [-0.03, -0.02, -0.08, -0.04, 0.06],
    ])
    max_horizon = 12

    def __init__(self):
        rows = []
        for h in range(self.max_horizon + 1):
            theta = self.theta_0 * 0.5 ** h
            for i, response in enumerate(self.variables):
                for j, impulse in enumerate(self.variables):
                    rows.append({"horizon": h, "response_key": response, "impulse_key": impulse,
                                 "irf_value": theta[i, j]})
        self.irf = pd.DataFrame(rows)

    def get_forecast_table(self, indicator_key=None):
        horizons = np.arange(1, 13)
        level = np.full(12, 1000.0)
        ret = np.zeros(12)
        return pd.DataFrame({
            "horizon": horizons, "point_forecast": ret, "forecast_level": level,
            "lower_80": ret - 0.02, "upper_80": ret + 0.02, "lower_95": ret - 0.04, "upper_95": ret + 0.04,
            "lower_level_80": level * 0.98, "upper_level_80": level * 1.02,
            "lower_level_95": level * 0.96, "upper_level_95": level * 1.04,
        })


@pytest.fixture
def fake_service():
    return FakeVARService()


@pytest.mark.parametrize("pct", [0.5, 1.0, -1.0, 1.5, 10.0])
def test_whatif_percent_shock_uses_log_return_at_every_size(fake_service, pct):
    """Cu soc % nho (0.5%, 1%, -1%) phai quy doi giong cu soc lon: ln(1 + x/100)."""
    sim = run_whatif_simulation(service=fake_service, shocks={"USDVND": pct}, target_var="USDVND", horizon=12)
    assert sim["delta_return"].iloc[0] == pytest.approx(np.log1p(pct / 100.0))


def test_whatif_response_grows_with_shock_size(fake_service):
    """Cu soc lon hon phai tao tac dong lon hon, ke ca quanh moc 1%."""
    effects = [
        abs(run_whatif_simulation(service=fake_service, shocks={"DXY": pct}, target_var="VNINDEX",
                                  horizon=12)["delta_level_pct"].iloc[-1])
        for pct in (0.5, 1.0, 1.5, 2.0, 10.0)
    ]
    assert effects == sorted(effects)


def test_whatif_cpi_shock_is_percent(fake_service):
    """CPI la chuoi log-return, nen CPI +1.0 nghia la +1%, khong phai log-return bang 1."""
    sim = run_whatif_simulation(service=fake_service, shocks={"CPI": 1.0}, target_var="CPI", horizon=12)
    assert sim["delta_return"].iloc[0] == pytest.approx(np.log1p(0.01))


def test_whatif_multiple_shocks_hold_chosen_values(fake_service):
    """Keo nhieu thanh truot cung luc thi moi bien van nhan dung gia tri da chon o ky dau."""
    shocks = {"FEDFUNDS": 1.0, "DXY": 5.0, "USDVND": 3.0}
    expected = {"FEDFUNDS": 1.0, "DXY": np.log1p(0.05), "USDVND": np.log1p(0.03)}
    for var, value in expected.items():
        sim = run_whatif_simulation(service=fake_service, shocks=shocks, target_var=var, horizon=12)
        assert sim["delta_return"].iloc[0] == pytest.approx(value)


def test_whatif_return_and_level_paths_agree(fake_service):
    """Duong loi suat va duong muc diem phai cung bat dau tu ky xay ra cu soc."""
    sim = run_whatif_simulation(service=fake_service, shocks={"FEDFUNDS": 1.0}, target_var="VNINDEX", horizon=12)
    expected = np.expm1(np.cumsum(sim["delta_return"].to_numpy())) * 100.0
    assert sim["delta_level_pct"].to_numpy() == pytest.approx(expected)


@pytest.mark.parametrize("shocks", [{"KHONG_CO": 1.0}, {"DXY": -100.0}])
def test_whatif_invalid_shock_raises_instead_of_being_ignored(fake_service, shocks):
    """Cu soc khong hop le phai bao loi, khong duoc am tham bo qua roi tra ve ket qua sai."""
    with pytest.raises(ValueError):
        run_whatif_simulation(service=fake_service, shocks=shocks, target_var="VNINDEX", horizon=12)


def test_whatif_zero_shock_keeps_baseline(fake_service):
    sim = run_whatif_simulation(service=fake_service, shocks={}, target_var="VNINDEX", horizon=12)
    assert (sim["delta_level_pct"] == 0).all()
    assert (sim["shocked_level"] == sim["baseline_level"]).all()


# ==============================================================================
# KIEM THU COMPONENT TAB 4 TREN CSDL GOLD GIA LAP (SO LIEU NGAU NHIEN, KHONG DUNG CHO BAO CAO)
# ==============================================================================
def build_synthetic_gold(db_path) -> None:
    """Tao 4 bang Phan 5 theo dung luoc do that, voi he so ngau nhien on dinh cho mo hinh thang."""
    import duckdb
    from config_p5 import MODEL_CONFIGS
    from gold_writer import ensure_schema

    variables = list(MODEL_CONFIGS["monthly_macro"]["endog"])
    rng = np.random.default_rng(7)
    n_vars = len(variables)
    theta_0 = np.tril(rng.normal(0, 0.01, (n_vars, n_vars)), -1) + np.diag(rng.uniform(0.02, 0.06, n_vars))
    decay = np.tril(rng.normal(0, 0.15, (n_vars, n_vars))) + np.eye(n_vars) * 0.4

    irf_rows, forecast_rows, granger_rows, fevd_rows = [], [], [], []
    theta = theta_0
    for h in range(13):
        for i, response in enumerate(variables):
            for j, impulse in enumerate(variables):
                irf_rows.append(("MONTHLY", "monthly_macro", impulse, response, h, theta[i, j], None, None))
        theta = decay @ theta
    for name in variables:
        level = 1000.0
        for h in range(1, 13):
            ret = float(rng.normal(0.003, 0.002))
            level *= np.exp(ret)
            band = 0.02 * np.sqrt(h)
            forecast_rows.append((
                "MONTHLY", "monthly_macro", name, "2023-12-31", h, ret, ret,
                ret - band * 0.5, ret + band * 0.5, ret - band, ret + band, ret - band * 1.5, ret + band * 1.5,
                1000.0, level,
                level * np.exp(-band * 0.5), level * np.exp(band * 0.5), level * np.exp(-band), level * np.exp(band),
                level * np.exp(-band * 1.5), level * np.exp(band * 1.5),
            ))
    for i, cause in enumerate(variables):
        for j, effect in enumerate(variables):
            if i != j:
                p_value = float(rng.uniform(0.0, 0.2))
                granger_rows.append(("MONTHLY", "monthly_macro", cause, effect, 3, 3, float(rng.uniform(1, 9)),
                                     p_value, 3, 100, p_value < 0.05))
    for h in range(1, 13):
        for target in variables:
            shares = rng.dirichlet(np.ones(n_vars))
            for shock, share in zip(variables, shares):
                fevd_rows.append(("MONTHLY", "monthly_macro", target, target, shock, h, float(share)))

    con = duckdb.connect(str(db_path))
    try:
        ensure_schema(con)
        con.executemany("INSERT INTO fact_irf VALUES (?,?,?,?,?,?,?,?)", irf_rows)
        con.executemany(f"INSERT INTO fact_var_forecast VALUES ({','.join('?' * 21)})", forecast_rows)
        con.executemany(f"INSERT INTO fact_granger_causality VALUES ({','.join('?' * 11)})", granger_rows)
        con.executemany("INSERT INTO fact_fevd VALUES (?,?,?,?,?,?,?)", fevd_rows)
    finally:
        con.close()


@pytest.fixture(scope="module")
def synthetic_gold(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("gold") / "synthetic.duckdb"
    build_synthetic_gold(db_path)
    return db_path


def _tab4_script(db_path) -> str:
    src = str(VIZ_07_DIR)
    return (
        "import sys\n"
        f"sys.path.insert(0, {src!r})\n"
        "from scenario_simulator import render_scenario_simulator\n"
        f"render_scenario_simulator(db_path={str(db_path)!r}, model_frequency='MONTHLY')\n"
    )


def _run_tab4(db_path):
    from streamlit.testing.v1 import AppTest
    return AppTest.from_string(_tab4_script(db_path), default_timeout=60).run()


def test_tab4_renders_without_exception(synthetic_gold):
    at = _run_tab4(synthetic_gold)
    assert not at.exception
    assert not at.error
    assert len(at.metric) == 4
    assert at.info, "Chua co cu soc thi phai huong dan nguoi dung"


@pytest.mark.parametrize("preset", ["hawkish_fed", "covid_lockdown", "bond_liquidity_shock", "energy_crisis"])
def test_tab4_every_preset_renders(synthetic_gold, preset):
    at = _run_tab4(synthetic_gold)
    at.selectbox[0].set_value(preset).run()
    assert not at.exception
    assert not at.error


def test_tab4_horizon_never_exceeds_model(synthetic_gold):
    """Mo hinh chi du bao 12 thang, nen ky han khong duoc vuot qua."""
    at = _run_tab4(synthetic_gold)
    horizon_slider = [s for s in at.select_slider if "Kỳ hạn" in s.label][0]
    assert max(horizon_slider.options, key=int) == "12"
    for value in (6, 9, 12):
        horizon_slider.set_value(value).run()
        assert not at.exception and not at.error


def test_tab4_controls_stay_inside_the_tab(synthetic_gold):
    """Thanh ben dung chung cho moi tab, nen Phan 7 khong dat dieu khien o do."""
    at = _run_tab4(synthetic_gold)
    assert not at.sidebar.slider and not at.sidebar.selectbox
    assert len(at.slider) >= len(SHOCK_PARAMS_CONFIG)


def test_preset_shocks_without_slider_are_kept():
    """Kich ban Covid co SP500 -20 du khong co thanh truot SP500, nen khong duoc bi mat."""
    from scenario_simulator import collect_shocks

    preset = HISTORICAL_SCENARIOS["covid_lockdown"]["shocks"]
    sliders = {var: preset.get(var, 0.0) for var in SHOCK_PARAMS_CONFIG}
    assert collect_shocks(preset, sliders) == preset


def test_tab4_reads_the_requested_database(synthetic_gold, tmp_path):
    """Moi bang phai doc tu db_path duoc truyen vao, khong am tham doc CSDL mac dinh."""
    from scenario_simulator import get_cached_granger

    get_cached_granger.clear()
    df = get_cached_granger(model_frequency="MONTHLY", max_p_value=0.2, db_path=str(synthetic_gold))
    assert len(df) > 40


def test_absorption_horizon_reads_when_shock_fades(fake_service):
    from whatif_engine import absorption_horizon

    sim = run_whatif_simulation(service=fake_service, shocks={"FEDFUNDS": 1.0}, target_var="VNINDEX", horizon=12)
    # IRF gia lap giam mot nua moi ky: 0.5^5 < 5% <= 0.5^4, ky du bao dau tien la h = 1
    assert absorption_horizon(sim) == 6
    empty = run_whatif_simulation(service=fake_service, shocks={}, target_var="VNINDEX", horizon=12)
    assert absorption_horizon(empty) is None


def test_network_html_works_offline_and_refits_in_hidden_tab(sample_granger_df):
    html = build_pyvis_network_html(sample_granger_df, p_threshold=0.05)
    assert "bootstrap" not in html.split("<body>")[0].lower()
    assert "cdnjs" not in html
    assert "ResizeObserver" in html


def test_fan_chart_has_no_peak_note_without_shock(fake_service):
    sim = run_whatif_simulation(service=fake_service, shocks={}, target_var="VNINDEX", horizon=12)
    assert not build_scenario_fan_chart(sim).layout.annotations


def test_sankey_own_share_does_not_loop():
    """Bien vua la nguon vua la dich phai co 2 nut rieng, de phan cua chinh no khong thanh vong lap."""
    df = pd.DataFrame([
        {"horizon": 12, "target": "VNINDEX", "source": "VNINDEX", "variance_share": 0.6},
        {"horizon": 12, "target": "VNINDEX", "source": "SP500", "variance_share": 0.4},
        {"horizon": 12, "target": "SP500", "source": "SP500", "variance_share": 1.0},
    ])
    data = prepare_sankey_data(df, horizon=12, target_vars=["VNINDEX", "SP500"], min_share=0.01)
    assert len(data["node_labels"]) == 4
    n_sources = 2
    assert all(s < n_sources for s in data["link_sources"])
    assert all(t >= n_sources for t in data["link_targets"])


def test_large_shock_ratio_compares_with_typical_move(fake_service):
    from whatif_engine import large_shock_ratios

    # Dao dong dien hinh cua FEDFUNDS trong dich vu gia lap la 0.20 diem %
    assert large_shock_ratios(fake_service, {"FEDFUNDS": 1.0}) == {"FEDFUNDS": pytest.approx(5.0)}
    assert large_shock_ratios(fake_service, {"FEDFUNDS": 0.25, "DXY": 1.0}) == {}


def test_tab4_warns_on_extreme_shock(synthetic_gold):
    at = _run_tab4(synthetic_gold)
    assert not at.warning
    at.selectbox[0].set_value("hawkish_fed").run()
    assert at.warning and "tham khảo" in at.warning[0].value


def test_fan_chart_peak_note_points_at_a_real_horizon(fake_service):
    """Ghi chu lech cuc dai phai nam dung tren truc ky han, khong tao nhan ky han moi nhu +3.0T."""
    sim = run_whatif_simulation(service=fake_service, shocks={"FEDFUNDS": 1.0}, target_var="VNINDEX", horizon=12)
    fig = build_scenario_fan_chart(sim)
    assert fig.layout.annotations[0].x in list(fig.data[0].x)


def test_custom_sliders_do_not_keep_preset_name():
    """Khi demo tu keo thanh truot tren Duong co so, duong cu soc khong duoc mang ten Duong co so."""
    from scenario_simulator import scenario_display_name

    baseline = HISTORICAL_SCENARIOS["baseline"]
    hawkish = HISTORICAL_SCENARIOS["hawkish_fed"]
    assert scenario_display_name(baseline, {}) == baseline["name"]
    assert scenario_display_name(hawkish, dict(hawkish["shocks"])) == hawkish["name"]
    assert scenario_display_name(baseline, {"FEDFUNDS": 1.0}) == "Kịch bản tùy chỉnh"
    assert scenario_display_name(hawkish, {**hawkish["shocks"], "DXY": 1.0}) == "Kịch bản tùy chỉnh"


def test_exchange_rate_is_not_labelled_as_points(fake_service):
    sim = run_whatif_simulation(service=fake_service, shocks={"DXY": 5.0}, target_var="USDVND", horizon=12)
    assert "VND/USD" in build_scenario_fan_chart(sim, target_var="USDVND").layout.yaxis.title.text
    assert "điểm" in build_scenario_fan_chart(sim, target_var="VNINDEX").layout.yaxis.title.text


def test_return_mode_peak_note_uses_monthly_change(fake_service):
    """O che do ty suat, ghi chu phai ghi chenh lech cua thang do, khong ghi % lech luy ke cua muc gia tri."""
    sim = run_whatif_simulation(service=fake_service, shocks={"FEDFUNDS": 1.0}, target_var="VNINDEX", horizon=12)
    note = build_scenario_fan_chart(sim, mode="return").layout.annotations[0]
    biggest = sim["delta_return"].abs().idxmax()
    assert f"{sim['delta_return'][biggest] * 100.0:.2f} điểm %" in note.text
    assert note.x == f"+{sim['horizon'][biggest]}T"


def test_shocks_outside_the_model_are_skipped(fake_service):
    """Mo hinh ngay khong co FEDFUNDS: thanh truot va kich ban mau khong duoc lam sap ca tab."""
    from scenario_simulator import collect_shocks, scenario_display_name

    assert collect_shocks({"FEDFUNDS": 1.0, "SP500": -20.0}, {"FEDFUNDS": 1.0, "DXY": 5.0}, available=["DXY"]) == {"DXY": 5.0}
    # Dich vu gia lap khong co dau, SP500... nen cac kich ban mau deu co cu soc ngoai mo hinh
    fig = build_scenario_comparator(service=fake_service, target_var="VNINDEX", horizon=12)
    assert len(fig.data) == 5
    hawkish = HISTORICAL_SCENARIOS["hawkish_fed"]
    usable = {v: x for v, x in hawkish["shocks"].items() if v in fake_service.variables}
    assert scenario_display_name(hawkish, usable, fake_service.variables) == hawkish["name"]


def test_large_shock_ratio_uses_full_residual_std(fake_service):
    """Bien dung sau phai so voi do lech chuan phan du day du, khong chi phan rieng tren duong cheo."""
    from whatif_engine import large_shock_ratios

    row = fake_service.theta_0[fake_service.variables.index("USDVND")]
    expected = np.log1p(0.5) / np.sqrt((row ** 2).sum())
    assert large_shock_ratios(fake_service, {"USDVND": 50.0}, limit=0.0)["USDVND"] == pytest.approx(expected)


def test_edge_sign_follows_cumulative_irf(sample_granger_df):
    """Phan ung am o h=1 nhung tong cac ky duong thi canh phai la cung chieu."""
    irf = pd.DataFrame({
        "impulse_var": ["FEDFUNDS"] * 3, "response_var": ["VNINDEX"] * 3,
        "horizon": [1, 2, 3], "irf_value": [-0.01, 0.02, 0.02],
    })
    G = build_networkx_graph(sample_granger_df, p_threshold=0.05, df_irf=irf)
    assert G["FEDFUNDS"]["VNINDEX"]["color"] == COLOR_EDGE_POSITIVE


def test_tab4_does_not_rebuild_heavy_parts_when_slider_moves(synthetic_gold, monkeypatch):
    """Keo thanh truot khong duoc dung lai bieu do doi chieu va HTML mang luoi."""
    import scenario_simulator as sim_mod

    sim_mod.get_cached_comparator.clear()
    sim_mod.get_cached_network_html.clear()
    first_comparator = sim_mod.get_cached_comparator("VNINDEX", 12, 460, db_path=str(synthetic_gold))
    first_html = sim_mod.get_cached_network_html(0.05, True, "#FFFFFF", "#1E293B", db_path=str(synthetic_gold))

    def fail(*args, **kwargs):
        raise AssertionError("Khong duoc dung lai khi tham so khong doi")

    monkeypatch.setattr(sim_mod, "build_scenario_comparator", fail)
    monkeypatch.setattr(sim_mod, "build_pyvis_network_html", fail)
    cached_comparator = sim_mod.get_cached_comparator("VNINDEX", 12, 460, db_path=str(synthetic_gold))
    assert [list(trace.y) for trace in cached_comparator.data] == [list(trace.y) for trace in first_comparator.data]
    assert cached_comparator.layout.legend.y == first_comparator.layout.legend.y
    assert sim_mod.get_cached_network_html(0.05, True, "#FFFFFF", "#1E293B", db_path=str(synthetic_gold)) == first_html


def test_percent_vars_follow_part5_config():
    """Danh sach bien tinh theo % lay tu cau hinh Phan 5, lai suat giu nguyen diem %."""
    from whatif_engine import to_model_units

    assert to_model_units("VN_CPI", 1.0) == pytest.approx(np.log1p(0.01))
    assert to_model_units("FEDFUNDS", 1.0) == 1.0


def test_irf_cube_matches_part5_service(data_accessor):
    """Cube tu bang irf phai trung voi cube ma dich vu Phan 5 dung cho simulate_shock."""
    from whatif_engine import _build_irf_cube

    service = data_accessor.get_var_service(frequency="MONTHLY")
    assert np.allclose(_build_irf_cube(service), service._irf_cube)
