# ==============================================================================
# TỆP: src/05_multidim_var/analytics.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Tính ma trận Granger, IRF trực giao, FEVD và Fan Chart đa biến từ kết quả VAR.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P5-FEVD-FANCHART] Phân rã phương sai sai số dự báo FEVD & hành lang Fan Chart
# ==============================================================================
"""Tính Granger, IRF trực giao (Cholesky), FEVD và dự báo h-bước kèm dải tin cậy.

Mỗi hàm trả về DataFrame dạng long khớp lược đồ bảng Gold trong gold_writer.py.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.tsa.vector_ar.var_model import VARResults

from config_p5 import LEVEL_RECONSTRUCTION_MODE, MODEL_CONFIGS, MODEL_FREQUENCY_ALIASES
from var_model import fit_var


def cumulative_forecast_error_std(results: VARResults, horizon: int) -> np.ndarray:
    """Tính mảng độ lệch chuẩn sai số dự báo tích lũy sigma_cum(s, i) cho s=1..horizon.

    Công thức kinh tế lượng chuẩn (Lütkepohl 2005):
    Omega_cum(s) = sum_{m=0}^{s-1} Xi_m . Sigma_u . Xi_m^T
    với Xi_m = sum_{j=0}^m Psi_j (ma trận hệ số tích lũy của biểu diễn VMA(infinity)).
    """
    ma_rep = results.ma_rep(horizon)
    sigma_u = results.sigma_u
    K = len(results.names)
    cum_std = np.zeros((horizon, K))

    xi_m = np.zeros((K, K))
    omega_cum = np.zeros((K, K))

    for m in range(horizon):
        xi_m = xi_m + ma_rep[m]
        omega_cum = omega_cum + xi_m @ sigma_u @ xi_m.T
        cum_std[m] = np.sqrt(np.maximum(np.diag(omega_cum), 0.0))

    return cum_std


def reconstruct_index_level(
    forecast_df: pd.DataFrame,
    baseline_levels: dict[str, float] | None = None,
    cum_std_matrix: np.ndarray | None = None,
    variable_names: list[str] | None = None,
    ci_levels: tuple[float, ...] = (0.50, 0.80, 0.95),
    reconstruction_modes: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Quy đổi dự báo lợi suất dừng về mức điểm chỉ số kèm dải tin cậy tích lũy."""
    modes = reconstruction_modes or LEVEL_RECONSTRUCTION_MODE
    df = forecast_df.copy()

    for level in ci_levels:
        pct = round(level * 100)
        if f"lower_level_{pct}" not in df.columns:
            df[f"lower_level_{pct}"] = np.nan
        if f"upper_level_{pct}" not in df.columns:
            df[f"upper_level_{pct}"] = np.nan
    if "baseline_level" not in df.columns:
        df["baseline_level"] = np.nan
    if "forecast_level" not in df.columns:
        df["forecast_level"] = np.nan

    if baseline_levels is None:
        return df

    for key in df["indicator_key"].unique():
        mask = df["indicator_key"] == key
        sub = df.loc[mask].sort_values("horizon")
        base = baseline_levels.get(key, 100.0)
        mode = modes.get(key, "log_return")

        col_std = None
        if cum_std_matrix is not None and variable_names and key in variable_names:
            idx = variable_names.index(key)
            col_std = cum_std_matrix[:, idx]

        returns = sub["point_forecast"].to_numpy()
        cum_returns = np.cumsum(returns)

        if mode == "log_return":
            level_point = base * np.exp(cum_returns)
        else:
            level_point = base + cum_returns

        df.loc[mask, "baseline_level"] = base
        df.loc[mask, "forecast_level"] = level_point

        for level in ci_levels:
            pct = round(level * 100)
            z = norm.ppf(0.5 + level / 2)
            if col_std is not None and len(col_std) >= len(sub):
                margin = z * col_std[: len(sub)]
            else:
                margin = z * np.abs(sub[f"upper_{pct}"].to_numpy() - sub["point_forecast"].to_numpy())

            if mode == "log_return":
                df.loc[mask, f"lower_level_{pct}"] = base * np.exp(cum_returns - margin)
                df.loc[mask, f"upper_level_{pct}"] = base * np.exp(cum_returns + margin)
            else:
                df.loc[mask, f"lower_level_{pct}"] = level_point - margin
                df.loc[mask, f"upper_level_{pct}"] = level_point + margin

    return df


def _resolve_model_frequency(model_key: str, model_frequency: str | None = None) -> str:
    """Xác định tần suất chuẩn hóa (DAILY/MONTHLY) từ model_key hoặc tham số truyền vào."""
    if model_frequency is not None:
        return model_frequency
    cfg = MODEL_CONFIGS.get(model_key, {})
    return cfg.get("model_frequency", "DAILY" if "daily" in model_key.lower() else "MONTHLY")


def granger_matrix(
    results: VARResults,
    model_key: str,
    alpha: float,
    model_frequency: str | None = None,
) -> pd.DataFrame:
    """Kiểm định Granger từng cặp trong hệ VAR đã fit (F-test, H0: cause không giúp dự báo effect)"""
    freq = _resolve_model_frequency(model_key, model_frequency)
    rows = []
    for cause in results.names:
        for effect in results.names:
            if cause == effect:
                continue
            test = results.test_causality(caused=effect, causing=[cause], kind="f")
            rows.append({
                "model_frequency": freq,
                "model_key": model_key,
                "cause_key": cause,
                "effect_key": effect,
                "lag_order": int(results.k_ar),
                "lag_p": int(results.k_ar),
                "f_stat": float(test.test_statistic),
                "p_value": float(test.pvalue),
                "df_num": int(test.df[0]),
                "df_denom": int(test.df[1]),
                "is_significant": bool(test.pvalue < alpha),
            })
    return pd.DataFrame(rows)


def irf_table(
    results: VARResults,
    model_key: str,
    horizon: int,
    ci_level: float,
    model_frequency: str | None = None,
) -> pd.DataFrame:
    """IRF trực giao hóa Cholesky theo thứ tự cột endog, kèm dải tin cậy tiệm cận +-z.SE"""
    freq = _resolve_model_frequency(model_key, model_frequency)
    irf = results.irf(horizon)
    values = irf.orth_irfs
    stderr = irf.stderr(orth=True)
    z = norm.ppf(0.5 + ci_level / 2)

    rows = []
    for step in range(horizon + 1):
        for i, response in enumerate(results.names):
            for j, impulse in enumerate(results.names):
                rows.append({
                    "model_frequency": freq,
                    "model_key": model_key,
                    "impulse_key": impulse,
                    "response_key": response,
                    "horizon": step,
                    "irf_value": float(values[step, i, j]),
                    "lower_ci": float(values[step, i, j] - z * stderr[step, i, j]),
                    "upper_ci": float(values[step, i, j] + z * stderr[step, i, j]),
                })
    return pd.DataFrame(rows)


# [P5-FEVD-FANCHART] Phân rã phương sai sai số dự báo FEVD & hành lang Fan Chart
def fevd_table(
    results: VARResults,
    model_key: str,
    horizon: int,
    model_frequency: str | None = None,
) -> pd.DataFrame:
    """Tỷ lệ phân rã phương sai sai số dự báo theo từng bước h=1..horizon (mỗi response cộng lại = 1)"""
    freq = _resolve_model_frequency(model_key, model_frequency)
    decomp = results.fevd(horizon).decomp
    rows = []
    for i, response in enumerate(results.names):
        for step in range(horizon):
            for j, shock in enumerate(results.names):
                rows.append({
                    "model_frequency": freq,
                    "model_key": model_key,
                    "response_key": response,
                    "target_key": response,
                    "shock_key": shock,
                    "horizon": step + 1,
                    "variance_share": float(decomp[i, step, j]),
                })
    return pd.DataFrame(rows)


def forecast_table(
    results: VARResults,
    model_key: str,
    horizon: int,
    ci_levels: tuple[float, ...],
    exog_future: np.ndarray | None = None,
    model_frequency: str | None = None,
    baseline_levels: dict[str, float] | None = None,
    reconstruction_modes: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Dự báo điểm h=1..horizon và các dải tin cậy; bao gồm cả dải mức điểm chỉ số quy đổi."""
    freq = _resolve_model_frequency(model_key, model_frequency)
    if results.exog is not None and exog_future is None:
        exog_future = np.zeros((horizon, results.exog.shape[1]))
    last_obs = results.endog[-results.k_ar:]
    origin_date = results.model.data.row_labels[-1].date() if hasattr(results.model.data.row_labels[-1], "date") else results.model.data.row_labels[-1]

    frame = pd.DataFrame({
        "model_frequency": freq,
        "model_key": model_key,
        "indicator_key": np.repeat(results.names, horizon),
        "origin_date": origin_date,
        "horizon": np.tile(np.arange(1, horizon + 1), len(results.names)),
    })

    for level in ci_levels:
        point, lower, upper = results.forecast_interval(
            last_obs, steps=horizon, alpha=1 - level, exog_future=exog_future
        )
        pct = round(level * 100)
        frame["point_forecast"] = point.T.ravel()
        frame[f"lower_{pct}"] = lower.T.ravel()
        frame[f"upper_{pct}"] = upper.T.ravel()

    frame["forecast_return"] = frame["point_forecast"]

    # Tính dải sai số tích lũy và quy đổi mức điểm
    try:
        cum_std = cumulative_forecast_error_std(results, horizon)
        frame = reconstruct_index_level(
            frame,
            baseline_levels=baseline_levels,
            cum_std_matrix=cum_std,
            variable_names=list(results.names),
            ci_levels=ci_levels,
            reconstruction_modes=reconstruction_modes,
        )
    except Exception:
        # Giữ frame hiện tại nếu lỗi tính toán tích lũy
        pass

    return frame


def ordering_sensitivity(
    endog: pd.DataFrame,
    exog: pd.DataFrame | None,
    lag_order: int,
    target: str,
    horizon: int,
) -> pd.DataFrame:
    """So sánh FEVD của target tại bước horizon giữa thứ tự Cholesky gốc và thứ tự đảo ngược"""
    orderings = {"original": list(endog.columns), "reversed": list(reversed(endog.columns))}
    shares = {}
    for label, order in orderings.items():
        decomp = fit_var(endog[order], lag_order, exog).fevd(horizon).decomp
        i = order.index(target)
        shares[label] = pd.Series(decomp[i, horizon - 1], index=order)

    table = pd.DataFrame(shares).reindex(orderings["original"])
    table["change"] = table["reversed"] - table["original"]
    return table
