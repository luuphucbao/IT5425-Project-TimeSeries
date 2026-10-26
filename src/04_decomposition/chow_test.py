import numpy as np
import pandas as pd
import scipy._lib._util
from scipy.stats import f

# Compatibility fix for SciPy >= 1.15 where _lazywhere was relocated
if not hasattr(scipy._lib._util, "_lazywhere"):
    def _lazywhere(cond, arrays, f, fillvalue=None, f2=None):
        arrays = np.broadcast_arrays(*arrays)
        cond = np.broadcast_to(cond, arrays[0].shape)
        out = np.empty(arrays[0].shape, dtype=float)
        if fillvalue is not None:
            out = np.full(arrays[0].shape, fillvalue)
        if f2 is not None:
            out[~cond] = f2(*[arr[~cond] for arr in arrays])
        out[cond] = f(*[arr[cond] for arr in arrays])
        return out
    scipy._lib._util._lazywhere = _lazywhere

from statsmodels.regression.linear_model import OLS
from statsmodels.tools.tools import add_constant


def chow_test(
    df: pd.DataFrame,
    break_date,
    target_col: str = "raw_value",
    min_segment: int = 30,
) -> dict[str, float | int | bool] | None:
    required = {"date_key", target_col}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")
    if min_segment < 3:
        raise ValueError("min_segment must be at least 3 for an AR(1) Chow test.")

    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"], errors="raise")
    work = work.sort_values("date_key")
    work[target_col] = pd.to_numeric(work[target_col], errors="coerce")
    work[target_col] = work[target_col].replace([np.inf, -np.inf], np.nan)

    work["lag_1"] = work[target_col].shift(1)
    work = work.dropna(subset=[target_col, "lag_1"])

    break_date = pd.Timestamp(break_date)

    before = work[work["date_key"] < break_date]
    after = work[work["date_key"] >= break_date]

    if len(before) < min_segment or len(after) < min_segment:
        return None

    X_full = add_constant(work[["lag_1"]], has_constant="add")
    X_before = add_constant(before[["lag_1"]], has_constant="add")
    X_after = add_constant(after[["lag_1"]], has_constant="add")

    model_full = OLS(work[target_col], X_full).fit()
    model_before = OLS(before[target_col], X_before).fit()
    model_after = OLS(after[target_col], X_after).fit()

    rss_p = float(model_full.ssr)
    rss_1 = float(model_before.ssr)
    rss_2 = float(model_after.ssr)

    k = X_full.shape[1]
    n1 = len(before)
    n2 = len(after)

    numerator = (rss_p - rss_1 - rss_2) / k
    denominator = (rss_1 + rss_2) / (n1 + n2 - 2 * k)

    if denominator <= 0:
        return None

    f_stat = numerator / denominator

    if f_stat < 0 and abs(f_stat) < 1e-10:
        f_stat = 0.0

    if f_stat < 0:
        return None

    df1 = k
    df2 = n1 + n2 - 2 * k

    p_value = float(f.sf(f_stat, df1, df2))

    return {
        "f_stat": float(f_stat),
        "p_value": p_value,
        "df1": int(df1),
        "df2": int(df2),
        "n_before": int(n1),
        "n_after": int(n2),
        "significant_05": bool(p_value < 0.05),
        "significant_01": bool(p_value < 0.01),
    }
