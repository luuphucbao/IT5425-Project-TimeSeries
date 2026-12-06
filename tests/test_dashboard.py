# test_dashboard.py - Bo kiem thu tu dong toan dien cho Module 08: Web Dashboard & Storytelling
# Nhom 7 - IT5425: Quan tri du lieu va Truc quan hoa chuoi thoi gian
# Tuan thu nghiem ngat pytest standard, kiem thu tu ket noi DuckDB, Caching toi giao dien truc quan

import os
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import plotly.graph_objects as go

# ------------------------------------------------------------------------------
# 1. NAP DUONG DAN HE THONG VA XU LY CACHE SYS.MODULES
# ------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
P04_DIR = PROJECT_ROOT / "src" / "04_decomposition"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
P06_DIR = PROJECT_ROOT / "src" / "06_market_viz"
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
DE_01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

for p in [str(P04_DIR), str(P05_DIR), str(P06_DIR), str(P07_DIR), str(DE_01_DIR), str(PROJECT_ROOT)]:
    if p not in sys.path:
        sys.path.append(p)

if str(P08_DIR) in sys.path:
    sys.path.remove(str(P08_DIR))
sys.path.insert(0, str(P08_DIR))

for mod_name in ["constants", "data_backend", "ui_components", "tabs_business", "tabs_governance", "app"]:
    if mod_name in sys.modules:
        mod_file = getattr(sys.modules[mod_name], "__file__", "")
        if "08_web_dashboard" not in str(mod_file):
            del sys.modules[mod_name]

try:
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_BG,
        MODES_CONFIG,
        QUICK_DATE_RANGES,
        SYSTEM_INDICATORS,
        BLUECHIP_SYMBOLS,
        STORYTELLING_ACTS,
        get_dashboard_tufte_layout,
    )
    from data_backend import DashboardBackend
    from ui_components import format_delta_badge
except ImportError as e:
    pytest.fail(f"Loi import module tu src/08_web_dashboard: {e}")

# Don dep sys.path va sys.modules de tranh collision namespace constants giua cac module 06, 07, 08
if str(P08_DIR) in sys.path:
    sys.path.remove(str(P08_DIR))
if "constants" in sys.modules:
    del sys.modules["constants"]




@pytest.fixture(autouse=True)
def cleanup_after_each_dashboard_test():
    """Don dep cac module trung ten (constants, data_access, visualizations) sau moi ca test."""
    yield
    for mod in ["visualizations", "data_access", "constants"]:
        if mod in sys.modules:
            del sys.modules[mod]


# ==============================================================================
# FIXTURES DUNG CHUNG CHO TEST SUITE PHAN 8
# ==============================================================================
@pytest.fixture(scope="module")
def backend():
    """Khoi tao doi tuong DashboardBackend ket noi DuckDB Gold (bo qua neu chua co CSDL)."""
    if not DashboardBackend.BASELINE_DB_PATH.exists():
        pytest.skip("Chua co data/03_gold/financial_macro.duckdb")
    return DashboardBackend()


# ==============================================================================
# 15 TEST CASES THEO DUNG MA TRAN NGHIEM THU TRONG KEHOACH_COMMITS_PHAN8.MD
# ==============================================================================

def test_constants_and_mode_configs():
    """1. Kiem tra cau hinh Design Tokens, 11 bien he thong va 2 che do Dual-Mode UX."""
    # Kiem tra 11 chi so vi mo - thi truong
    assert len(SYSTEM_INDICATORS) == 11
    assert "VNINDEX" in SYSTEM_INDICATORS
    assert "USDVND" in SYSTEM_INDICATORS
    assert "FEDFUNDS" in SYSTEM_INDICATORS
    assert "OIL_WTI" in SYSTEM_INDICATORS

    # Kiem tra 5 co phieu Bluechips
    assert len(BLUECHIP_SYMBOLS) == 5
    assert "VCB" in BLUECHIP_SYMBOLS
    assert "FPT" in BLUECHIP_SYMBOLS
    assert "HPG" in BLUECHIP_SYMBOLS

    # Kiem tra 2 che do Dual-Mode UX
    assert "business" in MODES_CONFIG
    assert "governance" in MODES_CONFIG
    assert len(MODES_CONFIG["business"]["tabs"]) == 4
    assert len(MODES_CONFIG["governance"]["tabs"]) == 2

    # Kiem tra layout Tufte
    layout = get_dashboard_tufte_layout(title="Dashboard Test")
    assert layout["plot_bgcolor"].lower() in ["#ffffff", "#ffffff"]
    assert "title" in layout
    assert "Dashboard Test" in layout["title"]["text"]


def test_dashboard_backend_duckdb_connection(backend):
    """2. Kiem tra ket noi DuckDB an toan read_only=True va ton tai file CSDL."""
    assert backend.db_path.exists(), f"Khong tim thay CSDL tai {backend.db_path}"
    con = backend.get_connection()
    assert con is not None
    # Kiem tra chay cau truy van co ban
    res = con.execute("SELECT 1 AS test_val").fetchone()[0]
    assert res == 1
    con.close()


def test_executive_kpis_computation(backend):
    """3. Kiem tra tinh toan 4 chi so KPI Stephen Few khong bi NaN/Null va hop le."""
    kpis = backend.get_executive_kpis()
    assert "vnindex" in kpis
    assert "usdvnd" in kpis
    assert "top_bluechip" in kpis
    assert "data_health_pass_pct" in kpis

    # Kiem tra VN-Index
    vn = kpis["vnindex"]
    assert vn["current"] > 500.0
    assert not np.isnan(vn["delta_points"])
    assert not np.isnan(vn["delta_pct"])

    # Kiem tra USD/VND
    fx = kpis["usdvnd"]
    assert fx["current"] > 20000.0
    assert not np.isnan(fx["ytd_pct"])

    # Kiem tra Top Bluechip
    bc = kpis["top_bluechip"]
    assert bc["symbol"] in ["VCB", "FPT", "HPG", "VIC", "MWG"]
    assert bc["current_price"] > 0
    assert not np.isnan(bc["return_30d_pct"])

    # Kiem tra Data Health
    assert kpis["data_health_pass_pct"] == 100.0


def test_dataset_date_bounds_and_ranges(backend):
    """4. Kiem tra truy van moc thoi gian bien 10 nam (2015 - 2024)."""
    min_d, max_d = backend.get_dataset_date_bounds()
    assert isinstance(min_d, pd.Timestamp)
    assert isinstance(max_d, pd.Timestamp)
    assert min_d.year <= 2015
    assert max_d.year >= 2024

    # Kiem tra cac mocs thoi gian quick ranges
    for k, cfg in QUICK_DATE_RANGES.items():
        assert cfg["days"] > 0
        assert "label" in cfg


def test_gold_table_statistics_integrity(backend):
    """5. Kiem tra thong ke du cac bang trong Medallion Lakehouse Gold."""
    df_stats = backend.get_gold_table_statistics()
    assert isinstance(df_stats, pd.DataFrame)
    assert not df_stats.empty
    table_names = df_stats["Tên bảng"].tolist()
    assert "fact_timeseries" in table_names
    assert "fact_vn_bluechips" in table_names
    assert "dim_date" in table_names
    assert "fact_decomposition" in table_names


def test_ui_formatting_helpers():
    """6. Kiem tra cac ham tro giup dinh dang badge va mui ten xanh/do."""
    pos_badge = format_delta_badge(4.56, unit="%")
    assert "+4.56%" in pos_badge
    assert COLOR_BULLISH in pos_badge

    neg_badge = format_delta_badge(-2.34, unit=" pts")
    assert "-2.34 pts" in neg_badge
    assert COLOR_BEARISH in neg_badge


def test_tab1_market_explorer_integration(backend):
    """7. Kiem tra tich hop Tab 1: Du lieu chuoi thoi gian phuc vu Market Explorer."""
    df_vn = backend.get_series_data("VNINDEX", "2024-01-01", "2024-12-31")
    assert isinstance(df_vn, pd.DataFrame)
    assert len(df_vn) > 200
    assert "close_value" in df_vn.columns
    assert "date_key" in df_vn.columns


def test_tab2_decomposition_plotly_figures(backend):
    """8. Kiem tra tich hop Tab 2: Ham build_p4_figure_from_duckdb sinh Plotly Figure hop le."""
    for mod in ["visualizations", "data_access", "config_p4", "main", "decomposition"]:
        if mod in sys.modules and "04_decomposition" not in getattr(sys.modules[mod], "__file__", ""):
            del sys.modules[mod]
    if str(P04_DIR) in sys.path:
        sys.path.remove(str(P04_DIR))
    sys.path.insert(0, str(P04_DIR))

    from visualizations import build_p4_figure_from_duckdb
    fig_stl = build_p4_figure_from_duckdb(
        indicator_key="VNINDEX",
        chart_type="stl_4panel",
        db_path=backend.db_path,
    )
    assert isinstance(fig_stl, go.Figure)
    assert len(fig_stl.data) >= 4  # 4 panels: observed, trend, seasonal, residual


def test_tab3_var_model_analytics_service(backend):
    """9. Kiem tra tich hop Tab 3: Ham build_p5_dashboard_figures sinh du 3 bieu do kinh te luong."""
    if "visualizations" in sys.modules:
        del sys.modules["visualizations"]
    if str(P05_DIR) in sys.path:
        sys.path.remove(str(P05_DIR))
    sys.path.insert(0, str(P05_DIR))

    from visualizations import build_p5_dashboard_figures
    p5_figs = build_p5_dashboard_figures(
        model_key="monthly_macro",
        target_key="VNINDEX",
        db_path=backend.db_path,
    )
    assert "fan_chart" in p5_figs
    assert "fevd_stacked_area" in p5_figs
    assert "granger_heatmap" in p5_figs
    assert isinstance(p5_figs["fan_chart"], go.Figure)
    assert isinstance(p5_figs["fevd_stacked_area"], go.Figure)
    assert isinstance(p5_figs["granger_heatmap"], go.Figure)


def test_tab4_scenario_simulator_component(backend):
    """10. Kiem tra tich hop Tab 4: ScenarioSimulatorComponent khoi tao hop le."""
    for mod in ["constants", "data_access", "scenario_simulator", "network_graph", "whatif_engine", "sankey_diagram"]:
        if mod in sys.modules and "07_scenario_sim_viz" not in getattr(sys.modules[mod], "__file__", ""):
            del sys.modules[mod]
    if str(P07_DIR) in sys.path:
        sys.path.remove(str(P07_DIR))
    sys.path.insert(0, str(P07_DIR))

    from scenario_simulator import ScenarioSimulatorComponent
    comp = ScenarioSimulatorComponent(db_path=str(backend.db_path), model_frequency="MONTHLY")
    assert hasattr(comp, "render")
    assert comp.model_frequency == "MONTHLY"


def test_tab5_data_governance_report_json(backend):
    """11. Kiem tra tich hop Tab 5: Doc bao cao data_health_report.json voi 100% Pandera Passed."""
    health = backend.get_data_health_summary()
    assert health["pass_pct"] == 100.0
    assert health["total_targets"] == 11
    assert health["passed_targets"] == 11
    assert health["null_rate"] == "0.00%"


def test_tab6_stationarity_dashboard_data(backend):
    """12. Kiem tra tich hop Tab 6: Bang fact_timeseries va kiem dinh tinh dung."""
    con = backend.get_connection()
    try:
        tables = con.execute("SHOW TABLES").df()["name"].tolist()
        assert "fact_timeseries" in tables
        # Kiem tra co du 11 chi so trong fact_timeseries
        ind_count = con.execute("SELECT COUNT(DISTINCT indicator_key) FROM fact_timeseries").fetchone()[0]
        assert ind_count == 11
    finally:
        con.close()


def test_caching_latency_under_50ms(backend):
    """13. Kiem tra toc do truy xuat lai qua bo dem RAM dat duoi 50ms."""
    # Lan 1: Tinh toan
    _ = backend.get_executive_kpis()

    # Lan 2: Do thoi gian
    t_start = time.perf_counter()
    _ = backend.get_executive_kpis()
    t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    assert t_elapsed_ms < 50.0, f"Do tre Caching ({t_elapsed_ms:.1f}ms) vuot qua nguong 50ms!"


def test_exported_figures_exist_and_valid():
    """14. Kiem tra su ton tai va dung luong hop le (> 50 KB) cua 5 anh mau xuat ban."""
    fig_dir = PROJECT_ROOT / "deliverables" / "figures" / "08_web_dashboard"
    expected_files = [
        "p08_dashboard_executive_overview.png",
        "p08_storytelling_flow_architecture.png",
        "p08_multi_tier_caching_latency.png",
        "p08_tab_market_and_macro_view.png",
        "p08_governance_and_diagnostics_view.png",
    ]

    for fname in expected_files:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Thieu tep hinh anh xuat ban: {fname}"
        size_kb = fpath.stat().st_size / 1024.0
        assert size_kb > 50.0, f"Tep {fname} co dung luong qua nho ({size_kb:.1f} KB <= 50 KB)!"


def test_dual_mode_tab_routing_logic():
    """15. Kiem tra logic anh xa tab cua 2 che do Dual-Mode UX."""
    business_tabs = MODES_CONFIG["business"]["tabs"]
    governance_tabs = MODES_CONFIG["governance"]["tabs"]

    assert len(business_tabs) == 4
    assert len(governance_tabs) == 2

    # Tabs nghiep vu phai chua Market, STL, VAR, What-if
    assert any("Thị Trường" in t for t in business_tabs)
    assert any("Phân Rã STL" in t for t in business_tabs)
    assert any("Mô Hình VAR" in t for t in business_tabs)
    assert any("Giả Lập What-if" in t for t in business_tabs)

    # Tabs quan tri phai chua Lakehouse va Tinh dung
    assert any("Hồ Dữ Liệu" in t for t in governance_tabs)
    assert any("Tính Dừng" in t for t in governance_tabs)


# ==============================================================================
# CA KIEM THU BO SUNG: TOAN VEN DU LIEU THAT, CACHE THEO MTIME, KHONG GO CUNG
# ==============================================================================
def test_health_summary_without_report_is_not_reported_as_pass(tmp_path):
    """16. Thieu bao cao Pandera thi KHONG duoc mac dinh la 100% dat chuan."""
    b = DashboardBackend(db_path=tmp_path / "khong_ton_tai.duckdb")
    b.report_path = tmp_path / "missing.json"
    health = b.get_data_health_summary()
    assert health["available"] is False
    assert health["pass_pct"] == 0.0


def test_governance_integrity_from_sql(backend):
    """17. Chi so Tab 5 tinh bang SQL: khong co khoa mo coi, WTI thap nhat khong am sau xu ly."""
    integ = backend.get_governance_integrity()
    assert integ["orphan_keys"] == 0
    assert integ["fact_rows"] > 0
    assert integ["oil_min_value"] is not None and integ["oil_min_value"] > 0


def test_cached_kpis_match_direct_query(backend):
    """18. Lop @st.cache_data tra ve dung ket qua nhu truy van truc tiep."""
    from data_backend import cached_executive_kpis
    direct = DashboardBackend(db_path=backend.db_path).get_executive_kpis()
    cached = cached_executive_kpis(backend)
    assert cached["vnindex"] == direct["vnindex"]
    assert cached["usdvnd"] == direct["usdvnd"]


def test_no_hardcoded_banner_left():
    """19. Ham banner chua so lieu go cung da bi go bo khoi ui_components."""
    import ui_components
    assert not hasattr(ui_components, "render_lambda_live_banner")
