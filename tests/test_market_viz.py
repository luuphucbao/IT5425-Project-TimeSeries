# test_market_viz.py - Bo kiem thu tu dong toan dien cho Module 06: Market Viz
# Nhom 7 - IT5425: Quan tri du lieu va Truc quan hoa chuoi thoi gian
# Tuan thu nghiem ngat pytest testing standard, kiem thu toan ven tu toan hoc toi Plotly Figure

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import plotly.graph_objects as go

# ------------------------------------------------------------------------------
# 1. NAP DUONG DAN HE THONG VA CAC MODULE CUA DU AN
# ------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
VIZ_DIR = PROJECT_ROOT / "src" / "06_market_viz"
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

if str(VIZ_DIR) in sys.path:
    sys.path.remove(str(VIZ_DIR))
sys.path.insert(0, str(VIZ_DIR))

for path_dir in [str(DE_DIR), str(PROJECT_ROOT)]:
    if path_dir not in sys.path:
        sys.path.insert(0, path_dir)

for mod_name in ["constants", "sector_performance", "candlestick_regimes", "multi_asset_correlation", "market_microstructure"]:
    if mod_name in sys.modules:
        mod_file = getattr(sys.modules[mod_name], "__file__", "")
        if "06_market_viz" not in str(mod_file):
            del sys.modules[mod_name]

try:
    from constants import (
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_SMA20,
        COLOR_SMA50,
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_BG,
        DEFAULT_ASSETS,
        BLUECHIP_ASSETS,
        ALL_DAILY_ASSETS,
        PSYCHOLOGICAL_LEVELS,
        ECONOMIC_REGIMES,
        KEY_HISTORICAL_EVENTS,
        get_tufte_layout,
        get_available_assets,
        get_asset_metadata,
    )
    from sector_performance import (
        load_sector_data,
        compute_sector_macro_betas,
        build_sector_relative_strength_chart,
        build_sector_beta_chart,
        build_sector_domain_takeaway,
        build_sector_performance_takeaway,
        build_sector_macro_beta_takeaway,
    )
    from candlestick import (
        load_candlestick_data,
        resample_ohlcv,
        calculate_technical_indicators,
        plot_candlestick,
        create_candlestick_chart,
    )
    from correlation import (
        load_aligned_returns,
        calculate_rolling_correlations,
        calculate_pairwise_rolling_correlation,
        get_correlation_matrix_at_date,
        validate_correlation_matrix,
        plot_correlation_heatmap,
        plot_rolling_correlation_series,
    )
    from distribution import (
        assign_economic_regime,
        compute_distribution_statistics,
        load_distribution_data,
        load_multi_asset_returns,
        plot_distribution_violin,
        plot_ridgeline_distribution,
    )
    from events_linked import (
        load_macro_events,
        load_multi_asset_prices,
        calculate_event_window_metrics,
        calculate_all_events_impact,
        add_event_annotations_to_figure,
        plot_linked_event_view,
        filter_event_window,
    )
    from market_explorer import (
        compute_summary_kpis,
        MarketExplorerComponent,
    )
except ImportError as e:
    pytest.fail(f"Loi import module tu src/06_market_viz: {e}")


# ==============================================================================
# FIXTURES DUNG CHUNG CHO TOAN BO TEST SUITE
# ==============================================================================
@pytest.fixture(scope="module")
def sample_daily_ohlcv():
    """Sinh chuoi du lieu OHLCV hang ngay gia lap chuan xac ve mat toan hoc."""
    np.random.seed(42)
    n_days = 120
    dates = pd.date_range(start="2023-01-01", periods=n_days, freq="B")

    # Sinh Random Walk cho gia
    returns = np.random.normal(loc=0.0005, scale=0.015, size=n_days)
    close_prices = 1000.0 * np.exp(np.cumsum(returns))

    opens = close_prices * (1 + np.random.normal(0, 0.005, n_days))
    highs = np.maximum(opens, close_prices) * (1 + np.abs(np.random.normal(0, 0.008, n_days)))
    lows = np.minimum(opens, close_prices) * (1 - np.abs(np.random.normal(0, 0.008, n_days)))
    volumes = np.random.randint(500000, 5000000, size=n_days).astype(float)

    df = pd.DataFrame(
        {
            "date": dates,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": close_prices,
            "volume": volumes,
        }
    )
    return df


@pytest.fixture(scope="module")
def sample_aligned_returns():
    """Sinh ma tran loi suat gia lap da can chinh cho 4 tai san co cot date."""
    np.random.seed(42)
    n_days = 200
    dates = pd.date_range(start="2023-01-01", periods=n_days, freq="B")

    # Tao ma tran hiep phuong sai hop le
    mean = [0.0004, 0.0005, 0.0002, 0.0001]
    cov = [
        [0.00040, 0.00015, 0.00008, -0.00005],
        [0.00015, 0.00035, 0.00005, -0.00004],
        [0.00008, 0.00005, 0.00050, 0.00002],
        [-0.00005, -0.00004, 0.00002, 0.00020],
    ]
    returns = np.random.multivariate_normal(mean, cov, size=n_days)

    df = pd.DataFrame(
        returns,
        columns=["VNINDEX", "SP500", "OIL", "US10Y"],
    )
    df.insert(0, "date", dates)
    return df


# ==============================================================================
# PHAN 1: KIEM THU CONSTANTS, DESIGN TOKENS & METADATA
# ==============================================================================
class TestMarketVizConstants:
    """Kiem thu cac hang so truc quan, design tokens theo Tufte va Stephen Few."""

    def test_color_tokens_hex_format(self):
        """Kiem tra cac ma mau chu dao co dung dinh dang Hex RGB/RGBA."""
        colors = [
            COLOR_BULLISH,
            COLOR_BEARISH,
            COLOR_SMA20,
            COLOR_SMA50,
            COLOR_PRIMARY,
            COLOR_SECONDARY,
        ]
        for c in colors:
            assert isinstance(c, str)
            assert c.startswith("#")
            assert len(c) in (7, 9)

    def test_tufte_layout_structure(self):
        """Kiem tra layout mac dinh Tufte: phong chu, nen trong suot/trang va typography."""
        layout = get_tufte_layout(title="Test Chart")
        assert isinstance(layout, dict)
        assert layout.get("paper_bgcolor") in (COLOR_BG, "#FFFFFF", "rgba(0,0,0,0)")
        assert "font" in layout
        assert "sans-serif" in layout["font"]["family"]
        assert "Test Chart" in layout["title"]["text"]

    def test_get_available_assets(self):
        """Kiem tra ham quet danh muc tai san tu Silver / dim_indicator."""
        assets = get_available_assets()
        assert isinstance(assets, list)
        assert len(assets) > 0
        assert "VNINDEX" in assets

    def test_get_asset_metadata(self):
        """Kiem tra truy van metadata tai san (ten day du, don vi, nhom)."""
        meta_vn = get_asset_metadata("VNINDEX")
        assert isinstance(meta_vn, dict)
        assert "name" in meta_vn
        assert "unit" in meta_vn
        assert meta_vn["unit"] in ("Diem", "Điểm")

        # Kiem tra co che fallback cho tai san chua dinh nghia truoc
        meta_unknown = get_asset_metadata("UNKNOWN_XYZ")
        assert meta_unknown["name"] == "UNKNOWN_XYZ"
        assert meta_unknown["unit"] in ("Diem", "Điểm")

    def test_economic_regimes_configuration(self):
        """Kiem tra tinh hop le cua 4 chu ky kinh te vi mo."""
        assert isinstance(ECONOMIC_REGIMES, list)
        assert len(ECONOMIC_REGIMES) >= 4
        for regime in ECONOMIC_REGIMES:
            assert "name" in regime
            assert "start" in regime
            assert "end" in regime
            assert "color" in regime
            assert pd.to_datetime(regime["start"]) <= pd.to_datetime(regime["end"])


# ==============================================================================
# PHAN 2: KIEM THU CANDLESTICK & TECHNICAL INDICATORS
# ==============================================================================
class TestCandlestickModule:
    """Kiem thu tinh toan ven cua du lieu nen, resample va chi bao ky thuat."""

    def test_load_candlestick_data_schema(self):
        """Kiem tra tai du lieu nen that tu Silver Layer co du cac cot chuan OHLCV."""
        df = load_candlestick_data("VNINDEX", timeframe="D", compute_ta=False)
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        required_cols = {"date", "open", "high", "low", "close", "volume"}
        assert required_cols.issubset(set(df.columns))

        # Kiem tra tinh chat co ban cua du lieu nhat ky gia
        valid_rows = df.dropna(subset=["open", "high", "low", "close"])
        assert (valid_rows["high"] >= valid_rows["low"] - 1e-4).all()
        assert (valid_rows["close"] > 0).all()

    def test_resample_ohlcv_logic(self, sample_daily_ohlcv):
        """Kiem tra tinh dung dan toan hoc khi gop nen sang Tuan (W)."""
        weekly_df = resample_ohlcv(sample_daily_ohlcv, timeframe="W")
        assert not weekly_df.empty
        assert len(weekly_df) < len(sample_daily_ohlcv)

        # Kiem tra logic tong hop tuan dau tien
        first_week_end = weekly_df.iloc[0]["date"]
        week_days = sample_daily_ohlcv[sample_daily_ohlcv["date"] <= first_week_end]
        if not week_days.empty:
            assert np.isclose(weekly_df.iloc[0]["high"], week_days["high"].max())
            assert np.isclose(weekly_df.iloc[0]["low"], week_days["low"].min())
            assert np.isclose(weekly_df.iloc[0]["volume"], week_days["volume"].sum())

    def test_calculate_technical_indicators(self, sample_daily_ohlcv):
        """Kiem tra cong thuc tinh SMA va Bollinger Bands (20, 2σ)."""
        df_ta = calculate_technical_indicators(
            sample_daily_ohlcv, sma_periods=[20, 50], bb_period=20, bb_std=2.0
        )
        assert "sma_20" in df_ta.columns
        assert "sma_50" in df_ta.columns
        assert "bb_mid" in df_ta.columns
        assert "bb_upper" in df_ta.columns
        assert "bb_lower" in df_ta.columns

        # Kiem tra 19 phien dau tien phai la NaN cho SMA 20
        assert df_ta.iloc[:19]["sma_20"].isna().all()
        assert not np.isnan(df_ta.iloc[19]["sma_20"])

        # Kiem tra tinh dung dan toan hoc cua Bollinger Bands
        valid_bb = df_ta.dropna(subset=["bb_upper", "bb_mid", "bb_lower"])
        assert (valid_bb["bb_upper"] >= valid_bb["bb_mid"]).all()
        assert (valid_bb["bb_mid"] >= valid_bb["bb_lower"]).all()

        # Upper - Mid phai bang Mid - Lower (tinh doi xung 2 * sigma)
        diff_upper = valid_bb["bb_upper"] - valid_bb["bb_mid"]
        diff_lower = valid_bb["bb_mid"] - valid_bb["bb_lower"]
        np.testing.assert_allclose(diff_upper, diff_lower, rtol=1e-5, atol=1e-5)

    def test_candlestick_figure_validity(self, sample_daily_ohlcv):
        """Kiem tra doi tuong do hoa Plotly Figure tra ve tu plot_candlestick."""
        df_ta = calculate_technical_indicators(sample_daily_ohlcv)
        fig = plot_candlestick(df_ta, title="VNINDEX Test Candlestick", show_volume=True)

        assert isinstance(fig, go.Figure)
        trace_types = [t.type for t in fig.data]
        assert "candlestick" in trace_types
        assert "bar" in trace_types  # Volume subplot
        assert "scatter" in trace_types  # SMA / Bollinger traces

        # Kiem tra cau truc layout: 2 truc tung yaxis (Price) va yaxis2 (Volume)
        assert "yaxis" in fig.layout
        assert "yaxis2" in fig.layout


# ==============================================================================
# PHAN 3: KIEM THU CORRELATION & MA TRAN TUONG QUAN
# ==============================================================================
class TestCorrelationModule:
    """Kiem thu tinh toan hoc cua ma tran tuong quan va bieu do tuong quan lan."""

    def test_load_aligned_returns_integrity(self):
        """Kiem tra ma tran loi suat can chinh khong bi thieu hut cot."""
        df_ret = load_aligned_returns(indicator_keys=["VNINDEX", "SP500"])
        assert isinstance(df_ret, pd.DataFrame)
        assert not df_ret.empty
        assert "VNINDEX" in df_ret.columns
        assert "SP500" in df_ret.columns

    def test_correlation_matrix_mathematical_properties(self, sample_aligned_returns):
        """
        Kiem tra 3 tinh chat toan hoc tien de cua Ma tran Tuong quan (Correlation Matrix):
        1. Tinh doi xung: C[i, j] == C[j, i]
        2. Duong cheo chinh: C[i, i] == 1.0
        3. Mien gia tri bi chan: -1.0 <= C[i, j] <= 1.0
        """
        numeric_df = sample_aligned_returns.drop(columns=["date"])
        corr_matrix = numeric_df.corr()

        # 1. Tinh doi xung
        np.testing.assert_allclose(corr_matrix.values, corr_matrix.values.T, atol=1e-7)

        # 2. Duong cheo chinh bang 1.0
        diag_values = np.diag(corr_matrix.values)
        np.testing.assert_allclose(diag_values, 1.0, atol=1e-7)

        # 3. Mien gia tri trong [-1.0, 1.0]
        assert (corr_matrix.values >= -1.0 - 1e-7).all()
        assert (corr_matrix.values <= 1.0 + 1e-7).all()

    def test_validate_correlation_matrix_function(self, sample_aligned_returns):
        """Kiem tra ham validate_correlation_matrix xac thuc va phat hien ma tran vi pham."""
        numeric_df = sample_aligned_returns.drop(columns=["date"])
        corr_matrix = numeric_df.corr()
        assert validate_correlation_matrix(corr_matrix) is True

        # Thu nghiem ma tran bat doi xung (phai nem loi ValueError)
        broken_corr = corr_matrix.copy()
        broken_corr.iloc[0, 1] = 0.99
        broken_corr.iloc[1, 0] = -0.50
        with pytest.raises(ValueError, match="doi xung"):
            validate_correlation_matrix(broken_corr)

    def test_pairwise_rolling_correlation(self, sample_aligned_returns):
        """Kiem tra chuoi tuong quan lan giua 2 tai san."""
        rolling_series = calculate_pairwise_rolling_correlation(
            sample_aligned_returns, "VNINDEX", "SP500", window=30
        )
        assert isinstance(rolling_series, pd.Series)
        valid_vals = rolling_series.dropna()
        assert not valid_vals.empty
        assert (valid_vals >= -1.0 - 1e-6).all()
        assert (valid_vals <= 1.0 + 1e-6).all()

    def test_plot_correlation_heatmap_figure(self, sample_aligned_returns):
        """Kiem tra cau truc Plotly Figure cua Heatmap ma tran tuong quan."""
        numeric_df = sample_aligned_returns.drop(columns=["date"])
        corr_matrix = numeric_df.corr()
        fig = plot_correlation_heatmap(corr_matrix, title="Test Heatmap")

        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1
        assert fig.data[0].type == "heatmap"
        assert fig.data[0].zmin == -1.0
        assert fig.data[0].zmax == 1.0


# ==============================================================================
# PHAN 4: KIEM THU DISTRIBUTION (VIOLIN & RIDGELINE PLOT)
# ==============================================================================
class TestDistributionModule:
    """Kiem thu tinh toan cac chi so thong ke mo ta va bieu do phan phoi."""

    def test_assign_economic_regime(self):
        """Kiem tra gan nhan chu ky kinh te vao cac moc thoi gian."""
        dates = pd.to_datetime(["2018-05-10", "2020-04-15", "2022-06-01", "2024-05-01"])
        df_in = pd.DataFrame({"date": dates})
        regimes_df = assign_economic_regime(df_in)
        assert "regime_id" in regimes_df.columns
        assert "regime_name" in regimes_df.columns
        assert len(regimes_df) == 4
        # 2020-04-15 thuoc giai doan Covid-19
        assert "Covid-19" in regimes_df.iloc[1]["regime_name"]

    def test_compute_distribution_statistics(self):
        """
        Kiem tra cac chi so thong ke mo ta nang cao:
        Skewness, Kurtosis, VaR 95%, CVaR 95% (Expected Shortfall).
        """
        np.random.seed(42)
        # Sinh chuoi loi suat lech am va duoi day (Fat-tailed)
        normal_data = np.random.normal(0.001, 0.02, 1000)
        crashes = np.random.uniform(-0.08, -0.04, 20)
        fat_tailed_data = pd.Series(np.concatenate([normal_data, crashes]))

        stats = compute_distribution_statistics(fat_tailed_data)
        assert isinstance(stats, dict)
        assert "mean" in stats
        assert "std" in stats
        assert "skewness" in stats
        assert "kurtosis" in stats
        assert "var_95" in stats
        assert "cvar_95" in stats

        # Tinh chat toan hoc: CVaR (ton that ky vong o duoi) luon xau hon hoac bang VaR
        assert stats["cvar_95"] <= stats["var_95"] + 1e-6
        # Co cu soc manh nen Skewness phai am
        assert stats["skewness"] < 0

    def test_plot_distribution_violin_figure(self):
        """Kiem tra bieu do Violin Plot chua hop Boxplot ben trong."""
        np.random.seed(42)
        df_dist = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=100, freq="B"),
                "log_return": np.random.normal(0, 0.02, 100),
            }
        )
        fig = plot_distribution_violin(df_dist, asset="VNINDEX", title="Test Violin")
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1
        assert fig.data[0].type == "violin"
        # Dam bao hop Boxplot duoc nhung ben trong theo yeu cau Stephen Few / Wilke
        assert fig.data[0].box.visible is True

    def test_plot_ridgeline_distribution_figure(self):
        """Kiem tra bieu do Ridgeline Plot sinh ra nhieu duong mat do KDE."""
        np.random.seed(42)
        df_dist = pd.DataFrame(
            {
                "date": pd.date_range("2021-01-01", periods=200, freq="B"),
                "log_return": np.random.normal(0, 0.02, 200),
            }
        )
        fig = plot_ridgeline_distribution(df_dist, title="Test Ridgeline")
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1


# ==============================================================================
# PHAN 5: KIEM THU MACRO EVENTS & LINKED VIEWS
# ==============================================================================
class TestMacroEventsModule:
    """Kiem thu truy van su kien vi mo tu DuckDB va co che loc lien ket."""

    def test_load_macro_events_schema(self):
        """Kiem tra danh muc su kien tu dim_events qua DataLoader."""
        events_df = load_macro_events()
        assert isinstance(events_df, pd.DataFrame)
        assert not events_df.empty
        expected_cols = {"event_key", "event_name", "event_date", "impact_level", "color"}
        assert expected_cols.issubset(set(events_df.columns))

    def test_filter_event_window(self, sample_daily_ohlcv):
        """Kiem tra callback trich xuat cua so T +- k ngay quanh su kien."""
        event_dt = sample_daily_ohlcv.iloc[50]["date"]
        window_df, metrics = filter_event_window(
            sample_daily_ohlcv, event_key_or_date=event_dt, window_days=10
        )
        assert isinstance(window_df, pd.DataFrame)
        assert not window_df.empty
        assert isinstance(metrics, dict)
        assert "cumulative_return" in metrics
        assert "realized_volatility" in metrics

    def test_calculate_event_window_metrics(self, sample_daily_ohlcv):
        """Kiem tra tinh toan ty suat sinh loi va do bien dong trong cua so su kien."""
        sample_daily_ohlcv["log_return"] = np.log(
            sample_daily_ohlcv["close"] / sample_daily_ohlcv["close"].shift(1)
        )
        event_dt = sample_daily_ohlcv.iloc[50]["date"]
        metrics = calculate_event_window_metrics(
            sample_daily_ohlcv, event_date=event_dt, window_days=10
        )
        assert isinstance(metrics, dict)
        assert "cumulative_return" in metrics
        assert "post_return" in metrics
        assert "post_shock_return" in metrics
        assert "realized_volatility" in metrics
        assert "max_drawdown" in metrics
        assert "volume_surge" in metrics

    def test_add_event_annotations_to_figure(self, sample_daily_ohlcv):
        """Kiem tra them chu thich duong thang dung va nhan su kien vao Plotly Figure."""
        fig = go.Figure(
            data=[
                go.Scatter(
                    x=sample_daily_ohlcv["date"],
                    y=sample_daily_ohlcv["close"],
                    name="Price",
                )
            ]
        )
        events_df = pd.DataFrame(
            [
                {
                    "event_name": "Covid Outbreak",
                    "event_date": sample_daily_ohlcv.iloc[20]["date"],
                    "color": "#EF4444",
                }
            ]
        )
        updated_fig = add_event_annotations_to_figure(fig, events_df)
        assert isinstance(updated_fig, go.Figure)
        shapes = updated_fig.layout.shapes or []
        annotations = updated_fig.layout.annotations or []
        assert len(shapes) > 0 or len(annotations) > 0

    def test_plot_linked_event_view_figure(self, sample_daily_ohlcv):
        """Kiem tra bieu do 2 tang linked view (toan canh + chi tiet cua so)."""
        sample_daily_ohlcv["log_return"] = np.log(
            sample_daily_ohlcv["close"] / sample_daily_ohlcv["close"].shift(1)
        )
        fig = plot_linked_event_view(sample_daily_ohlcv, event_key="EVT_COVID19_CRASH")
        assert isinstance(fig, go.Figure)
        # Bieu do 2 tang co ca yaxis va yaxis2
        assert "yaxis" in fig.layout
        assert "yaxis2" in fig.layout

    def test_load_multi_asset_prices(self):
        """Kiem tra load_multi_asset_prices nap ca chi so lan co phieu dau nganh."""
        df_multi = load_multi_asset_prices(
            indicators=["VNINDEX", "SP500", "USDVND", "FPT", "VCB"],
            start_date="2023-01-01",
            end_date="2023-01-31",
        )
        assert not df_multi.empty
        assert "date" in df_multi.columns
        assert "VNINDEX_close" in df_multi.columns
        assert "FPT_close" in df_multi.columns


# ==============================================================================
# PHAN 6: KIEM THU MARKET EXPLORER COMPONENT
# ==============================================================================
class TestMarketExplorerComponent:
    """Kiem thu tinh toan cac the KPI tong hop va dong goi Component."""

    def test_compute_summary_kpis_valid_data(self, sample_daily_ohlcv):
        """Kiem tra tinh toan 4 the KPI: Latest Price, Daily Delta, YoY, 30d Volatility."""
        sample_daily_ohlcv["log_return"] = np.log(
            sample_daily_ohlcv["close"] / sample_daily_ohlcv["close"].shift(1)
        )
        kpis = compute_summary_kpis(sample_daily_ohlcv)
        assert isinstance(kpis, dict)
        assert "latest_price" in kpis
        assert "daily_diff" in kpis
        assert "daily_pct" in kpis
        assert "yoy_pct" in kpis
        assert "vol_30" in kpis

        assert kpis["latest_price"] == sample_daily_ohlcv.iloc[-1]["close"]
        assert kpis["vol_30"] >= 0.0

    def test_compute_summary_kpis_edge_case(self):
        """Kiem tra xu ly du lieu rong hoac chi co 1 ban ghi khong bi crash."""
        empty_df = pd.DataFrame(columns=["date", "close"])
        kpis = compute_summary_kpis(empty_df)
        assert kpis["latest_price"] == 0.0
        assert kpis["daily_pct"] == 0.0

    def test_component_class_interface(self):
        """Kiem tra class MarketExplorerComponent san sang de nhung vao Dashboard."""
        comp = MarketExplorerComponent(default_asset="VNINDEX")
        assert comp.default_asset == "VNINDEX"
        assert hasattr(comp, "render")


# ==============================================================================
# PHAN 7: KIEM THU SECTOR PERFORMANCE & BETA SENSITIVITY (COMMIT 2 & 5)
# ==============================================================================
class TestSectorPerformanceModule:
    """Kiem thu module sector_performance phan tich 5 nganh tru cot va Beta vi mo."""

    def test_load_sector_data_schema_and_rebased(self):
        """Kiem tra nạp và chuẩn hóa Base-100 cho 5 cổ phiếu ngành."""
        df_sector, df_vni = load_sector_data(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-12-31",
        )
        assert isinstance(df_sector, pd.DataFrame)
        assert isinstance(df_vni, pd.DataFrame)
        assert not df_sector.empty
        assert not df_vni.empty

        expected_cols = {"date", "ticker", "sector_name", "close", "rebased_100", "excess_cum_pct"}
        assert expected_cols.issubset(set(df_sector.columns))
        assert "rebased_100" in df_vni.columns

    def test_build_sector_relative_strength_chart_rebased(self):
        """Kiem tra bieu do Suc manh Tuong doi o che do Rebased Base-100."""
        df_sector, df_vni = load_sector_data(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-06-30",
        )
        fig = build_sector_relative_strength_chart(df_sector, df_vni, mode="rebased_100")
        assert isinstance(fig, go.Figure)
        # 5 nganh + 1 VN-Index = 6 traces
        assert len(fig.data) == 6
        # Direct Labeling annotations
        assert len(fig.layout.annotations) >= 5

    def test_build_sector_relative_strength_chart_excess(self):
        """Kiem tra bieu do Suc manh Tuong doi o che do Excess Cumulative Return."""
        df_sector, df_vni = load_sector_data(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-06-30",
        )
        fig = build_sector_relative_strength_chart(df_sector, df_vni, mode="excess_cum_pct")
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 6

    def test_compute_sector_macro_betas_values(self):
        """Kiem tra uoc luong Beta thi truong va Beta ty gia cho 5 nganh."""
        df_betas = compute_sector_macro_betas(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2020-01-01",
            end_date="2024-12-31",
        )
        assert isinstance(df_betas, pd.DataFrame)
        assert len(df_betas) == 5
        assert "beta_vni" in df_betas.columns
        assert "beta_usdvnd" in df_betas.columns
        assert "corr_vni" in df_betas.columns

        # Kiem tra gia tri Beta thi truong nam trong khoang hop ly tai chinh (0.5 - 1.5)
        for _, row in df_betas.iterrows():
            assert 0.4 <= row["beta_vni"] <= 1.8
            assert 0.3 <= row["corr_vni"] <= 0.95

    def test_build_sector_beta_chart_structure(self):
        """Kiem tra bieu do 2 panel Heatmap + Bar chart."""
        df_betas = compute_sector_macro_betas(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-12-31",
        )
        fig = build_sector_beta_chart(df_betas)
        assert isinstance(fig, go.Figure)
        # Heatmap + 2 Bar traces = 3 traces
        assert len(fig.data) == 3
        assert "yaxis" in fig.layout
        assert "yaxis2" in fig.layout
        # Mac dinh sap xep theo Market Beta giam dan tu tren xuong duoi (phan tu cuoi o tren cung)
        vni_vals = list(fig.data[0].x)
        assert vni_vals == sorted(vni_vals)

        # Che do sap xep theo FX Beta am sau nhat o tren cung
        fig_fx = build_sector_beta_chart(df_betas, sort_by="beta_usdvnd")
        fx_vals = list(fig_fx.data[1].x)
        assert fx_vals == sorted(fx_vals, reverse=True)

        # Che do co dinh theo ma A-Z tu tren xuong duoi (FPT o tren cung)
        fig_tk = build_sector_beta_chart(df_betas, sort_by="ticker")
        y_tickers = [lbl.split(" - ")[0] for lbl in fig_tk.data[0].y]
        assert y_tickers == sorted(y_tickers, reverse=True)

    def test_build_sector_domain_takeaway_dynamic(self):
        """Kiem tra sinh phan tich tong ket dong tu so lieu 5 nganh."""
        df_sector, df_vni = load_sector_data(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-12-31",
        )
        df_betas = compute_sector_macro_betas(
            tickers=["VCB", "FPT", "HPG", "VIC", "MWG"],
            start_date="2023-01-01",
            end_date="2023-12-31",
        )
        takeaway = build_sector_domain_takeaway(df_sector, df_betas, df_vni=df_vni, is_excess_mode=False)
        assert isinstance(takeaway, str)
        assert len(takeaway) > 50
        assert "Đánh giá Phân hóa Sức mạnh Ngành" in takeaway
        assert "Kết luận Độ nhạy Vĩ mô" in takeaway
        assert "Tăng trưởng mạnh nhất" in takeaway
        assert "Market Beta" in takeaway

        # Kiem tra che do Excess Return
        takeaway_excess = build_sector_domain_takeaway(df_sector, df_betas, df_vni=df_vni, is_excess_mode=True)
        assert isinstance(takeaway_excess, str)
        assert len(takeaway_excess) > 50
        assert "Lợi suất vượt trội" in takeaway_excess
        assert "Alpha vs Thị trường" in takeaway_excess

        # Kiem tra rieng le 2 phan nhan dinh
        perf_part = build_sector_performance_takeaway(df_sector, df_vni=df_vni, is_excess_mode=True)
        assert "Lợi suất vượt trội" in perf_part
        assert "Market Beta" not in perf_part

        beta_part = build_sector_macro_beta_takeaway(df_betas)
        assert "Market Beta" in beta_part
        assert "Tác động tỷ giá USD/VND" in beta_part


# ==============================================================================
# PHAN 8: KIEM THU XUAT BAN ANH DO HOA MAU (FIGURES INTEGRITY)
# ==============================================================================
class TestExportFiguresIntegrity:
    """Kiem tra toan ven 6 bieu do xuat ban phuc vu bao cao LaTeX."""

    def test_all_six_figures_exist_and_non_empty(self):
        fig_dir = PROJECT_ROOT / "deliverables" / "figures" / "06_market_viz"
        expected_files = [
            "p06_candlestick_vnindex.png",
            "p06_rolling_correlation_heatmap.png",
            "p06_return_distribution_violin.png",
            "p06_macro_event_linked_view.png",
            "p06_sector_relative_beta.png",
            "p06_return_ridgeline_10y.png",
        ]
        for fname in expected_files:
            fpath = fig_dir / fname
            assert fpath.exists(), f"Thieu file anh: {fname}"
            assert fpath.stat().st_size > 30 * 1024, f"File {fname} dung luong qua nho: {fpath.stat().st_size} bytes"
