import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL


def robust_stl(
    df: pd.DataFrame,
    period: int,
    value_col: str = "raw_value",
) -> pd.DataFrame:
    required = {"date_key", "indicator_key", value_col}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")
    if period < 2:
        raise ValueError("STL period must be at least 2.")

    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"], errors="raise")
    work = work.sort_values("date_key")

    if work["date_key"].duplicated().any():
        raise ValueError("Duplicate dates detected.")

    numeric_values = pd.to_numeric(work[value_col], errors="coerce")
    if numeric_values.isna().any() or not np.isfinite(numeric_values).all():
        raise ValueError(
            f"Missing or non-finite values remain in {value_col}; "
            "resolve them before STL."
        )

    y = numeric_values.astype(float)

    if len(y) < 2 * period:
        raise ValueError(f"Not enough observations: n={len(y)}, period={period}")

    result = STL(
        y,
        period=period,
        robust=True,
    ).fit()

    out = work[["date_key", "indicator_key", value_col]].copy()

    out["trend_component"] = result.trend
    out["seasonal_component"] = result.seasonal
    out["residual_component"] = result.resid

    out["seasonally_adjusted"] = out[value_col] - out["seasonal_component"]

    out["stl_reconstruction"] = (
        out["trend_component"]
        + out["seasonal_component"]
        + out["residual_component"]
    )

    out["reconstruction_error"] = out[value_col] - out["stl_reconstruction"]

    return out


def decomposition_metrics(df: pd.DataFrame) -> dict[str, float]:
    e = df["reconstruction_error"].to_numpy(dtype=float)

    return {
        "rmse": float(np.sqrt(np.mean(e ** 2))),
        "mae": float(np.mean(np.abs(e))),
        "max_abs_error": float(np.max(np.abs(e))),
        "mean_residual": float(df["residual_component"].mean()),
        "std_residual": float(df["residual_component"].std()),
    }
