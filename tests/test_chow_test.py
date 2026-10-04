import numpy as np
import pandas as pd
import pytest
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1] / "src" / "04_decomposition"))

from chow_test import chow_test

def test_chow_synthetic():
    np.random.seed(42)
    dates = pd.date_range("2010-01-01", periods=200, freq="D")

    y = np.zeros(200)
    for t in range(1, 200):
        if t < 100:
            y[t] = 1 + 0.5 * y[t-1] + np.random.normal(0, 0.1)
        else:
            y[t] = 5 + 0.5 * y[t-1] + np.random.normal(0, 0.1)

    df = pd.DataFrame({
        "date_key": dates,
        "raw_value": y
    })

    break_date = dates[100]
    res = chow_test(df, break_date, min_segment=30)

    assert res is not None
    assert res["significant_01"] is True

def test_chow_negative_control():
    np.random.seed(42)
    dates = pd.date_range("2010-01-01", periods=200, freq="D")

    y = np.zeros(200)
    for t in range(1, 200):
        y[t] = 1 + 0.5 * y[t-1] + np.random.normal(0, 0.1)

    df = pd.DataFrame({
        "date_key": dates,
        "raw_value": y
    })

    break_date = dates[100]
    res = chow_test(df, break_date, min_segment=30)

    assert res is not None
    # Should generally not be significant at 0.01 level for no break
    assert res["significant_01"] is False


def test_chow_returns_none_for_short_segments():
    frame = pd.DataFrame(
        {
            "date_key": pd.date_range("2020-01-01", periods=40, freq="D"),
            "raw_value": np.arange(40, dtype=float),
        }
    )
    assert chow_test(frame, frame.loc[20, "date_key"], min_segment=30) is None


def test_chow_rejects_missing_target():
    frame = pd.DataFrame(
        {
            "date_key": pd.date_range("2020-01-01", periods=100, freq="D"),
            "raw_value": np.arange(100, dtype=float),
        }
    )
    with pytest.raises(ValueError, match="Missing required columns"):
        chow_test(frame, frame.loc[50, "date_key"], target_col="daily_return")
