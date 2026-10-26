import numpy as np
import pandas as pd
import pytest
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src" / "04_decomposition"))

from decomposition import (
    compare_additive_vs_multiplicative_stl,
    decomposition_metrics,
    robust_stl,
    robust_stl_log,
)
from main import choose_period


def test_stl_reconstruction():
    dates = pd.date_range("2015-01-01", periods=100, freq="ME")
    vals = np.sin(np.arange(100) * 2 * np.pi / 12) * 10 + np.arange(100) * 0.1
    df = pd.DataFrame({"date_key": dates, "indicator_key": "TEST", "raw_value": vals})

    result = robust_stl(df, period=12)

    error = (
        result["raw_value"]
        - result["trend_component"]
        - result["seasonal_component"]
        - result["residual_component"]
    )
    assert np.max(np.abs(error)) < 1e-8

    assert np.allclose(
        result["seasonally_adjusted"],
        result["raw_value"] - result["seasonal_component"],
        atol=1e-10,
    )

    key = ["date_key", "indicator_key"]
    assert not result.duplicated(key).any()

    metrics = decomposition_metrics(result)
    assert metrics["max_abs_error"] < 1e-8


def test_robust_stl_log_multiplicative_seasonally_adjusted():
    """Verify log-multiplicative STL decomposition and seasonal adjustment."""
    dates = pd.date_range("2015-01-01", periods=120, freq="ME")
    # Exponential trend with 5% annual seasonal swing
    trend = 100.0 * np.exp(np.arange(120) * 0.01)
    seasonal_mult = 1.0 + 0.05 * np.sin(np.arange(120) * 2 * np.pi / 12)
    raw = trend * seasonal_mult

    df = pd.DataFrame({"date_key": dates, "indicator_key": "LOG_TEST", "raw_value": raw})

    result = robust_stl_log(df, period=12)

    assert "log_value" in result.columns
    assert "log_trend" in result.columns
    assert "log_seasonal" in result.columns
    assert "seasonal_factor" in result.columns
    assert "seasonally_adjusted" in result.columns

    # Log-space exact reconstruction
    assert np.max(np.abs(result["log_reconstruction_error"])) < 1e-8

    # Multiplicative adjustment relation: seasonally_adjusted = raw / seasonal_factor
    expected_sa = raw / result["seasonal_factor"]
    assert np.allclose(result["seasonally_adjusted"], expected_sa, atol=1e-8)

    # Comparison helper
    comparison = compare_additive_vs_multiplicative_stl(df, period=12)
    assert "additive_max_abs_error" in comparison
    assert "log_max_abs_error" in comparison
    assert comparison["log_max_abs_error"] < 1e-8


def test_choose_period_multi_temporal():
    """Verify period assignment across monthly, daily-annual, and daily-monthly trading cycles."""
    assert choose_period("CPI", "monthly") == 12
    assert choose_period("VNINDEX", "daily") == 252
    assert choose_period("VNINDEX", "daily", mode="monthly_trading") == 21
    with pytest.raises(ValueError, match="Unsupported frequency"):
        choose_period("UNKNOWN", "quarterly")


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda frame: pd.concat([frame, frame.iloc[[0]]]), "Duplicate dates"),
        (lambda frame: frame.assign(raw_value=np.nan), "Missing or non-finite"),
        (lambda frame: frame.assign(raw_value=np.inf), "Missing or non-finite"),
    ],
)
def test_stl_rejects_invalid_input(mutation, message):
    dates = pd.date_range("2020-01-01", periods=30, freq="ME")
    frame = pd.DataFrame(
        {
            "date_key": dates,
            "indicator_key": "TEST",
            "raw_value": np.arange(30, dtype=float),
        }
    )

    with pytest.raises(ValueError, match=message):
        robust_stl(mutation(frame), period=12)


def test_stl_rejects_short_series():
    frame = pd.DataFrame(
        {
            "date_key": pd.date_range("2020-01-01", periods=23, freq="ME"),
            "indicator_key": "TEST",
            "raw_value": np.arange(23, dtype=float),
        }
    )

    with pytest.raises(ValueError, match="Not enough observations"):
        robust_stl(frame, period=12)
