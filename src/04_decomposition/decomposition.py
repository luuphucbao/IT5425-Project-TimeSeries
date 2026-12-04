# ==============================================================================
# TỆP: src/04_decomposition/decomposition.py
# PHÂN HỆ: Phần 4 — Phân rã Xu thế, Mùa vụ & Điểm gãy
# PHỤ TRÁCH: Nguyễn Minh Tuấn (20232356) | Nhóm 8 — IT5425
# VAI TRÒ: Phân rã chuỗi thời gian bằng Robust STL (trọng số bisquare chống ngoại lai).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P4-ROBUST-STL] Phân rã Robust STL (trọng số bisquare chống ngoại lai)
# ==============================================================================
import numpy as np
import pandas as pd
from statsmodels.tsa.seasonal import STL


# [P4-ROBUST-STL] Phân rã Robust STL (trọng số bisquare chống ngoại lai)
# [P4-ROBUST-STL] Phân rã Robust STL (trọng số bisquare chống ngoại lai)
def robust_stl(
    df: pd.DataFrame,
    period: int,
    value_col: str = "raw_value",
) -> pd.DataFrame:
    """Phân rã chuỗi thời gian bằng Robust STL dạng cộng thỏa mãn đẳng thức tái tạo chính xác.

    Trả về các thành phần xu thế, mùa vụ, phần dư, chuỗi đã điều chỉnh mùa vụ và sai số tái tạo.
    """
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


def robust_stl_log(
    df: pd.DataFrame,
    period: int,
    value_col: str = "raw_value",
) -> pd.DataFrame:
    """Phân rã Robust STL dạng nhân trong không gian logarit: ln(Y_t) = Trend + Seasonal + Residual.

    Phù hợp với chuỗi tài chính tăng trưởng theo hàm mũ để biên độ mùa vụ giữ nguyên theo tỷ lệ phần trăm,
    rồi quy đổi ngược thành phần xu thế, mùa vụ và điều chỉnh mùa vụ về thang đo gốc.
    """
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

    # Chặn sàn ở mức 0.01 nếu tồn tại giá trị không dương (ví dụ dầu WTI ngày 2020-04-20)
    raw_positive = np.clip(numeric_values.to_numpy(dtype=float), a_min=0.01, a_max=None)
    log_y = np.log(raw_positive)

    if len(log_y) < 2 * period:
        raise ValueError(f"Not enough observations: n={len(log_y)}, period={period}")

    result = STL(
        log_y,
        period=period,
        robust=True,
    ).fit()

    out = work[["date_key", "indicator_key", value_col]].copy()
    out["log_value"] = log_y
    out["log_trend"] = result.trend
    out["log_seasonal"] = result.seasonal
    out["log_residual"] = result.resid

    # Sai số tái tạo chính xác trong không gian logarit
    out["log_reconstruction_error"] = log_y - (result.trend + result.seasonal + result.resid)

    # Điều chỉnh mùa vụ dạng nhân trên thang đo mức gốc
    out["seasonal_factor"] = np.exp(result.seasonal)
    out["seasonally_adjusted"] = raw_positive / out["seasonal_factor"]

    # Các thành phần quy đổi về thang đo mức gốc
    out["trend_component"] = np.exp(result.trend)
    out["seasonal_component"] = raw_positive - out["seasonally_adjusted"]
    out["residual_component"] = raw_positive - out["trend_component"] - out["seasonal_component"]
    out["reconstruction_error"] = raw_positive - (
        out["trend_component"] + out["seasonal_component"] + out["residual_component"]
    )

    return out


def compare_additive_vs_multiplicative_stl(
    df: pd.DataFrame,
    period: int,
    value_col: str = "raw_value",
) -> dict[str, float]:
    """So sánh đặc trưng tái tạo, biên độ mùa vụ và phần dư giữa STL dạng cộng và dạng nhân log."""
    add_res = robust_stl(df, period=period, value_col=value_col)
    mul_res = robust_stl_log(df, period=period, value_col=value_col)

    # Đánh giá độ biến thiên biên độ mùa vụ theo thời gian giữa hai dạng phân rã
    add_seas = add_res["seasonal_component"].to_numpy()
    mul_factor = mul_res["seasonal_factor"].to_numpy()

    return {
        "additive_max_abs_error": float(np.max(np.abs(add_res["reconstruction_error"]))),
        "log_max_abs_error": float(np.max(np.abs(mul_res["log_reconstruction_error"]))),
        "additive_seasonal_sd": float(np.std(add_seas)),
        "log_seasonal_pct_range": float((np.max(mul_factor) - np.min(mul_factor)) * 100.0),
        "additive_residual_sd": float(np.std(add_res["residual_component"])),
        "log_residual_sd": float(np.std(mul_res["log_residual"])),
    }


def decomposition_metrics(df: pd.DataFrame) -> dict[str, float]:
    """Tính các chỉ số sai số tái tạo (RMSE, MAE, sai số tuyệt đối lớn nhất) và thống kê phần dư."""
    e = df["reconstruction_error"].to_numpy(dtype=float)

    return {
        "rmse": float(np.sqrt(np.mean(e ** 2))),
        "mae": float(np.mean(np.abs(e))),
        "max_abs_error": float(np.max(np.abs(e))),
        "mean_residual": float(df["residual_component"].mean()),
        "std_residual": float(df["residual_component"].std()),
    }
