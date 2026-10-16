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

    def __init__(self, stationary: pd.DataFrame, indicators: dict | None = None):
        self.stationary = stationary
        self.indicators = indicators or {}

    def get_stationary_series(self, indicator_keys=None):
        return self.stationary[self.stationary["indicator_key"].isin(indicator_keys)]

    def get_indicator(self, key, include_ohlcv=True):
        return self.indicators[key]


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
    if config["exog"]:
        assert exog.index.equals(endog.index)
        assert list(exog.columns) == config["exog"]
    else:
        assert exog is None

