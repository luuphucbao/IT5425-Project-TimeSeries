import numpy as np
import pandas as pd
import statsmodels.api as sm


def polynomial_seasonal_dummy(
    df: pd.DataFrame,
    period: int,
    value_col: str = "raw_value",
    degree: int = 2,
) -> pd.DataFrame:
    required = {"date_key", "indicator_key", value_col}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")
    if period < 2:
        raise ValueError("Seasonal period must be at least 2.")
    if degree < 1:
        raise ValueError("Polynomial degree must be at least 1.")

    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"], errors="raise")
    work = work.sort_values("date_key").reset_index(drop=True)

    values = pd.to_numeric(work[value_col], errors="coerce")
    if values.isna().any() or not np.isfinite(values).all():
        raise ValueError(f"{value_col} contains missing or non-finite values.")
    if len(work) <= degree:
        raise ValueError("Not enough observations for the polynomial baseline.")

    y = values.astype(float).to_numpy()
    t = np.linspace(-1.0, 1.0, len(work), dtype=float)

    X = pd.DataFrame({"intercept": 1.0, "t": t})

    for d in range(2, degree + 1):
        X[f"t_pow_{d}"] = t ** d

    if period == 252:
        # Month-of-year dummies avoid a 251-column daily design matrix.
        months = work["date_key"].dt.month
        for m in range(2, 13):
            X[f"month_{m}"] = (months == m).astype(float)
    else:
        seasonal_index = np.arange(len(work)) % period
        for s in range(1, period):
            X[f"season_{s}"] = (seasonal_index == s).astype(float)

    model = sm.OLS(y, X).fit()
    fitted = model.fittedvalues

    trend_design = X[[c for c in X.columns if c == "intercept" or c.startswith("t")]]
    trend = trend_design.to_numpy() @ model.params[trend_design.columns].to_numpy()

    seasonal = fitted - trend
    residual = y - fitted

    out = work[["date_key", "indicator_key", value_col]].copy()

    out["parametric_trend"] = trend
    out["parametric_seasonal"] = seasonal
    out["parametric_residual"] = residual
    out["parametric_fitted"] = fitted

    return out
