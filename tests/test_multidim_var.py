import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

P5_DIR = Path(__file__).resolve().parents[1] / "src" / "05_multidim_var"
sys.path.insert(0, str(P5_DIR))

import data_prep  # noqa: E402
from config_p5 import DEFAULT_DB_PATH, MODEL_CONFIGS  # noqa: E402

requires_gold = pytest.mark.skipif(not DEFAULT_DB_PATH.exists(), reason="Chưa có Gold DB")


class FakeLoader:
    """Giả lập DataLoader để test logic mà không cần Gold DB."""

    def __init__(self, stationary: pd.DataFrame, indicators: dict | None = None,
                 events: pd.DataFrame | None = None, chow: pd.DataFrame | None = None):
        self.stationary = stationary
        self.indicators = indicators or {}
        self.events = events
        self.chow = chow

    def get_stationary_series(self, indicator_keys=None):
        return self.stationary[self.stationary["indicator_key"].isin(indicator_keys)]

    def get_indicator(self, key, include_ohlcv=True):
        return self.indicators[key]

    def get_events(self):
        return self.events

    def get_chow_test_results(self):
        return self.chow


def make_long(key, frequency, dates, values):
    return pd.DataFrame({
        "date": pd.to_datetime(dates),
        "indicator_key": key,
        "frequency": frequency,
        "stationary_value": values,
    })

# Test logic bằng dữ liệu giả lập

def test_to_month_start():
    dates = pd.Series(pd.to_datetime(["2020-03-02", "2020-03-31", "2020-04-15"]))
    result = data_prep.to_month_start(dates)
    assert list(result) == list(pd.to_datetime(["2020-03-01", "2020-03-01", "2020-04-01"]))


def test_daily_matrix_keeps_cholesky_order_and_drops_unshared_dates():
    stationary = pd.concat([
        make_long("VNINDEX", "Daily", ["2020-01-02", "2020-01-03"], [0.01, 0.02]),
        make_long("SP500", "Daily", ["2020-01-02", "2020-01-03", "2020-01-06"], [0.03, 0.04, 0.05]),
    ])
    wide = data_prep.load_stationary_matrix(["SP500", "VNINDEX"], "Daily", FakeLoader(stationary))

    assert list(wide.columns) == ["SP500", "VNINDEX"]
    assert list(wide.index) == list(pd.to_datetime(["2020-01-02", "2020-01-03"]))
    assert not wide.isna().any().any()


def test_monthly_matrix_sums_daily_log_returns():
    stationary = pd.concat([
        make_long("SP500", "Daily", ["2020-01-02", "2020-01-15", "2020-02-03"], [0.01, 0.02, 0.04]),
        make_long("CPI", "Monthly", ["2020-01-01", "2020-02-01"], [0.001, 0.002]),
    ])
    wide = data_prep.load_stationary_matrix(["CPI", "SP500"], "Monthly", FakeLoader(stationary))

    assert wide.loc["2020-01-01", "SP500"] == pytest.approx(0.03)
    assert wide.loc["2020-02-01", "SP500"] == pytest.approx(0.04)
    assert wide.loc["2020-01-01", "CPI"] == pytest.approx(0.001)

# Test biến ngoại sinh, kiểm tra đầu vào và chạy trên Gold
def test_missing_stationary_series_raises():
    stationary = make_long("SP500", "Daily", ["2020-01-02"], [0.01])
    with pytest.raises(ValueError, match="FEDFUNDS"):
        data_prep.load_stationary_matrix(["SP500", "FEDFUNDS"], "Daily", FakeLoader(stationary))

def test_exog_diff_is_aligned_and_never_filled():
    fedfunds = pd.DataFrame({
        "date": pd.to_datetime(["2020-01-01", "2020-02-01", "2020-03-01"]),
        "raw_value": [1.50, 1.75, 0.25],
    })
    loader = FakeLoader(pd.DataFrame(), {"FEDFUNDS": fedfunds})

    index = pd.to_datetime(["2020-02-01", "2020-03-01"])
    exog = data_prep.load_exog_matrix(["FEDFUNDS"], "diff", index, loader)
    assert exog["FEDFUNDS"].tolist() == pytest.approx([0.25, -1.50])

    with pytest.raises(ValueError, match="thiếu"):
        data_prep.load_exog_matrix(["FEDFUNDS"], "diff", pd.to_datetime(["2020-01-01"]), loader)


def test_validate_model_input_rejects_bad_data():
    index = pd.date_range("2020-01-01", periods=30, freq="D")
    good = pd.DataFrame(np.random.default_rng(0).normal(size=(30, 2)), index=index)
    data_prep.validate_model_input(good, maxlags=2)

    with_nan = good.copy()
    with_nan.iloc[5, 0] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        data_prep.validate_model_input(with_nan, maxlags=2)

    with pytest.raises(ValueError, match="Không đủ quan sát"):
        data_prep.validate_model_input(good, maxlags=20)


@requires_gold
@pytest.mark.parametrize("model_key", list(MODEL_CONFIGS))
def test_build_model_input_on_gold(model_key):
    model_input = data_prep.build_model_input(model_key)
    endog, exog, config = model_input["endog"], model_input["exog"], model_input["config"]

    assert list(endog.columns) == config["endog"]
    assert endog.index.is_monotonic_increasing and endog.index.is_unique
    assert np.isfinite(endog.to_numpy()).all()
    if config["exog"] or config.get("event_dummies"):
        assert exog.index.equals(endog.index)
        assert list(exog.columns[: len(config["exog"])]) == config["exog"]
        assert np.isfinite(exog.to_numpy()).all()
    else:
        assert exog is None

def test_event_dummies_follow_chow_breaks():
    events = pd.DataFrame({
        "event_key": ["EVT_A", "EVT_B"],
        "event_date": pd.to_datetime(["2020-03-11", "2020-05-20"]),
    })
    chow = pd.DataFrame({
        "indicator_key": ["SP500", "SP500"],
        "event_key": ["EVT_A", "EVT_B"],
        "significant_05": [True, False],
    })
    loader = FakeLoader(pd.DataFrame(), events=events, chow=chow)

    monthly = pd.date_range("2020-01-01", periods=6, freq="MS")
    dummies = data_prep.load_event_dummies(["SP500"], monthly, "Monthly", loader)
    assert list(dummies.columns) == ["EVT_A"]
    assert dummies.loc["2020-03-01", "EVT_A"] == 1.0
    assert dummies["EVT_A"].sum() == 1.0

    daily = pd.to_datetime(["2020-03-10", "2020-03-12", "2020-03-13"])
    dummies = data_prep.load_event_dummies(["SP500"], daily, "Daily", loader)
    assert dummies.loc["2020-03-12", "EVT_A"] == 1.0

    assert data_prep.load_event_dummies(["CPI"], monthly, "Monthly", loader).empty


# Test var_model, analytics, gold_writer

import duckdb  # noqa: E402
import analytics  # noqa: E402
import gold_writer  # noqa: E402
import var_model  # noqa: E402

KNOWN_A = np.array([[0.5, 0.0], [0.4, 0.2]])
KNOWN_MEAN = np.array([1.0, -1.0])


@pytest.fixture(scope="module")
def simulated_var():
    """VAR(1) giả lập với hệ số đã biết: X1 Granger-cause X2, X2 không tác động X1."""
    rng = np.random.default_rng(42)
    n = 2000
    data = np.zeros((n, 2))
    data[0] = KNOWN_MEAN
    for t in range(1, n):
        data[t] = KNOWN_MEAN + KNOWN_A @ (data[t - 1] - KNOWN_MEAN) + rng.normal(scale=0.1, size=2)
    index = pd.date_range("2000-01-01", periods=n, freq="D")
    endog = pd.DataFrame(data, index=index, columns=["X1", "X2"])
    results, lag_info = var_model.fit_best_var(endog, maxlags=5)
    return endog, results, lag_info

def test_fit_best_var_recovers_known_model(simulated_var):
    endog, results, lag_info = simulated_var
    assert lag_info["final"] == 1
    assert lag_info["reason"] == "first_white_noise_lag"
    assert np.allclose(results.coefs[0], KNOWN_A, atol=0.05)

    summary = var_model.build_model_summary("sim", results, lag_info)
    assert summary["is_stable"]
    assert summary["max_eigen_modulus"] < 1
    assert summary["is_white_noise"]
    assert summary["nobs"] == len(endog) - 1


def test_granger_detects_known_causality(simulated_var):
    _, results, _ = simulated_var
    granger = analytics.granger_matrix(results, "sim", alpha=0.05).set_index(["cause_key", "effect_key"])
    assert granger.loc[("X1", "X2"), "is_significant"]
    assert not granger.loc[("X2", "X1"), "is_significant"]
    assert len(granger) == 2


def test_irf_respects_cholesky_order(simulated_var):
    _, results, _ = simulated_var
    irf = analytics.irf_table(results, "sim", horizon=10, ci_level=0.95)
    impact = irf[irf["horizon"] == 0].set_index(["impulse_key", "response_key"])["irf_value"]
    assert impact[("X2", "X1")] == pytest.approx(0.0)
    assert impact[("X1", "X1")] > 0
    assert (irf["lower_ci"] <= irf["irf_value"]).all() and (irf["irf_value"] <= irf["upper_ci"]).all()


def test_fevd_shares_sum_to_one(simulated_var):
    _, results, _ = simulated_var
    fevd = analytics.fevd_table(results, "sim", horizon=12)
    totals = fevd.groupby(["response_key", "horizon"])["variance_share"].sum()
    assert np.allclose(totals, 1.0)
    assert fevd["horizon"].min() == 1 and fevd["horizon"].max() == 12

def test_forecast_rows_match_variables_and_bands_are_nested(simulated_var):
    _, results, _ = simulated_var
    forecast = analytics.forecast_table(results, "sim", horizon=12, ci_levels=(0.50, 0.80, 0.95))

    far = forecast[forecast["horizon"] == 12].set_index("indicator_key")["point_forecast"]
    assert far["X1"] == pytest.approx(KNOWN_MEAN[0], abs=0.1)
    assert far["X2"] == pytest.approx(KNOWN_MEAN[1], abs=0.1)

    f = forecast
    assert (f["lower_95"] <= f["lower_80"]).all() and (f["lower_80"] <= f["lower_50"]).all()
    assert (f["lower_50"] <= f["point_forecast"]).all() and (f["point_forecast"] <= f["upper_50"]).all()
    assert (f["upper_50"] <= f["upper_80"]).all() and (f["upper_80"] <= f["upper_95"]).all()

def test_ordering_sensitivity_compares_fevd(simulated_var):
    endog, results, _ = simulated_var
    table = analytics.ordering_sensitivity(endog, None, results.k_ar, "X2", horizon=12)

    assert list(table.index) == ["X1", "X2"]
    assert np.allclose(table[["original", "reversed"]].sum(), 1.0)
    assert np.allclose(table["change"], table["reversed"] - table["original"])

    fevd = analytics.fevd_table(results, "sim", 12)
    original = fevd[(fevd["response_key"] == "X2") & (fevd["horizon"] == 12)].set_index("shock_key")["variance_share"]
    assert np.allclose(table["original"], original[table.index])


def test_gold_writer_is_idempotent_and_guarded(simulated_var, tmp_path):
    _, results, _ = simulated_var
    db_path = tmp_path / "p5_test.duckdb"
    duckdb.connect(str(db_path)).close()

    outputs = {
        "fact_var_forecast": analytics.forecast_table(results, "sim", 12, (0.50, 0.80, 0.95)),
        "fact_granger_causality": analytics.granger_matrix(results, "sim", 0.05),
        "fact_fevd": analytics.fevd_table(results, "sim", 12),
        "fact_irf": analytics.irf_table(results, "sim", 12, 0.95),
    }
    first = gold_writer.write_outputs(outputs, "sim", db_path=db_path)
    second = gold_writer.write_outputs(outputs, "sim", db_path=db_path)
    assert first == second

    with duckdb.connect(str(db_path), read_only=True) as con:
        for table, frame in outputs.items():
            assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == len(frame)

    with pytest.raises(ValueError, match="không được ghi"):
        gold_writer.write_outputs({"fact_timeseries": outputs["fact_fevd"]}, "sim", db_path=db_path)


@requires_gold
def test_run_pipeline_on_gold_without_writing():
    import run_pipeline

    runs = run_pipeline.main(["--no-write", "--no-figures"])
    for model_key, run in runs.items():
        assert run["written"] == {}
        assert run["figures"] == []
        assert run["summary"]["is_stable"]
        assert list(run["outputs"]) == list(gold_writer.P5_TABLES)
        assert np.allclose(run["sensitivity"][["original", "reversed"]].sum(), 1.0)



# test var_service, visualizations

import matplotlib.pyplot as plt  # noqa: E402

import visualizations  # noqa: E402
from var_service import VARAnalyticsService  # noqa: E402


@pytest.fixture(scope="module")
def service(simulated_var, tmp_path_factory):
    """Ghi kết quả mô hình giả lập vào DuckDB tạm rồi mở VARAnalyticsService trên đó."""
    _, results, _ = simulated_var
    db_path = tmp_path_factory.mktemp("p5_service") / "service.duckdb"
    duckdb.connect(str(db_path)).close()
    outputs = {
        "fact_var_forecast": analytics.forecast_table(results, "sim", 12, (0.50, 0.80, 0.95)),
        "fact_granger_causality": analytics.granger_matrix(results, "sim", 0.05),
        "fact_fevd": analytics.fevd_table(results, "sim", 12),
        "fact_irf": analytics.irf_table(results, "sim", 12, 0.95),
    }
    gold_writer.write_outputs(outputs, "sim", db_path=db_path)
    return VARAnalyticsService("sim", db_path=db_path)


def test_service_loads_tables(service):
    assert service.variables == ["X1", "X2"]
    assert service.max_horizon == 12
    assert len(service.get_forecast_table("X2")) == 12
    assert set(service.get_fevd_table("X2")["response_key"]) == {"X2"}

    matrix = service.get_granger_matrix(as_matrix=True)
    assert list(matrix.index) == list(matrix.columns) == ["X1", "X2"]
    assert np.isnan(np.diag(matrix.to_numpy())).all()


def test_simulate_shock_scales_irf_and_respects_cholesky(service):
    response = service.simulate_shock("X1", 0.5, horizon=6).set_index(["horizon", "indicator_key"])["response"]
    assert response[(0, "X1")] == pytest.approx(0.5)
    assert response[(1, "X2")] == pytest.approx(0.4 * 0.5 + 0.2 * response[(0, "X2")], abs=0.05)

    doubled = service.simulate_shock("X1", 1.0, horizon=6).set_index(["horizon", "indicator_key"])["response"]
    assert np.allclose(doubled, 2 * response)

    shock_x2 = service.simulate_shock("X2", 0.5, horizon=6).set_index(["horizon", "indicator_key"])["response"]
    assert shock_x2[(0, "X1")] == pytest.approx(0.0)


def test_simulate_shock_rejects_bad_input(service):
    with pytest.raises(ValueError, match="không có trong mô hình"):
        service.simulate_shock("FEDFUNDS", 0.25)
    with pytest.raises(ValueError, match="horizon"):
        service.simulate_shock("X1", 0.25, horizon=99)


def test_plot_functions_return_figures(simulated_var, service):
    endog, results, _ = simulated_var
    figures = [
        visualizations.plot_fan_chart(endog["X2"].iloc[-36:], service.get_forecast_table("X2"), "X2", "đơn vị"),
        visualizations.plot_fevd_stacked_area(service.get_fevd_table(), "X2"),
        visualizations.plot_granger_heatmap(service.get_granger_matrix(as_matrix=True)),
        visualizations.plot_irf_grid(service.irf, "X2"),
        visualizations.plot_unit_circle(1 / results.roots),
    ]
    for fig in figures:
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


@requires_gold
def test_export_figures_writes_png_to_given_folder(tmp_path):
    import run_pipeline

    run = run_pipeline.run_model("monthly_macro", write=False, figures=False)
    endog = data_prep.build_model_input("monthly_macro")["endog"]
    paths = run_pipeline.export_figures("monthly_macro", endog, run["results"], run["outputs"], out_dir=tmp_path)

    assert len(paths) == len(run["results"].names) + 4
    assert all(path.parent == tmp_path and path.suffix == ".png" and path.stat().st_size > 0 for path in paths)
