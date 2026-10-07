import numpy as np
import pandas as pd
import pytest
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1] / "src" / "04_decomposition"))

from decomposition import decomposition_metrics, robust_stl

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
