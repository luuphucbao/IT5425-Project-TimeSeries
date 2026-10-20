"""Tính Granger, IRF trực giao (Cholesky), FEVD và dự báo h-bước kèm dải tin cậy.

Mỗi hàm trả về DataFrame dạng long khớp lược đồ bảng Gold trong gold_writer.py.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.tsa.vector_ar.var_model import VARResults
from var_model import fit_var

def granger_matrix(results: VARResults, model_key: str, alpha: float) -> pd.DataFrame:
    '''Kiểm định Granger từng cặp trong hệ VAR đã fit (F-test, H0: cause không giúp dự báo effect)'''
    rows = []
    for cause in results.names:
        for effect in results.names:
            if cause == effect:
                continue
            test = results.test_causality(caused=effect, causing=[cause], kind="f")
            rows.append({
                "model_key": model_key,
                "cause_key": cause,
                "effect_key": effect,
                "lag_order": int(results.k_ar),
                "f_stat": float(test.test_statistic),
                "p_value": float(test.pvalue),
                "df_num": int(test.df[0]),
                "df_denom": int(test.df[1]),
                "is_significant": bool(test.pvalue < alpha),
            })
    return pd.DataFrame(rows)

'''Hàm phản ứng xung lực(IRF) và phân rã phương sai (FEVD)'''

def irf_table(results: VARResults, model_key: str, horizon: int, ci_level: float) -> pd.DataFrame:
    '''IRF trực giao hóa Cholesky theo thứ tự cột endog, kèm dải tin cậy tiệm cận +-z.SE'''
    irf = results.irf(horizon)
    values = irf.orth_irfs
    stderr = irf.stderr(orth=True)
    z = norm.ppf(0.5 + ci_level/2)

    rows = []
    for step in range(horizon + 1):
        for i, response in enumerate(results.names):
            for j, impulse in enumerate(results.names):
                rows.append({
                    "model_key": model_key,
                    "impulse_key": impulse,
                    "response_key": response,
                    "horizon": step,
                    "irf_value": float(values[step, i, j]),
                    "lower_ci": float(values[step, i, j] - z * stderr[step, i, j]),
                    "upper_ci": float(values[step, i, j] + z * stderr[step, i, j]),
                })
    return pd.DataFrame(rows)

def fevd_table(results: VARResults, model_key: str, horizon: int) -> pd.DataFrame:
    '''Tỷ lệ phân rã phương sai sai số dự báo theo từng bước h=1..horizon (mỗi response cộng lại = 1)'''
    decomp = results.fevd(horizon).decomp
    rows=[]
    for i, response in enumerate(results.names):
        for step in range(horizon):
            for j, shock in enumerate(results.names):
                rows.append({
                    "model_key": model_key,
                    "response_key": response,
                    "shock_key": shock,
                    "horizon": step + 1,
                    "variance_share": float(decomp[i, step, j]),
                })
    return pd.DataFrame(rows)

'''Dự báo h bước kèm dải tin cậy'''

def forecast_table(
    results: VARResults,
    model_key: str,
    horizon: int,
    ci_levels: tuple[float, ...],
    exog_future: np.ndarray | None = None,    
) -> pd.DataFrame:
    '''Dự báo điểm h=1..horizon và các dải tin cậy; đơn vị là đơn vị của chuỗi dừng.
    Mô hình có biến ngoại sinh mà không truyền exog_future thì dùng kịch bản cơ sở "không đổi"'''
    if results.exog is not None and exog_future is None:
        exog_future = np.zeros((horizon, results.exog.shape[1]))
    last_obs = results.endog[-results.k_ar:]
    origin_date = results.model.data.row_labels[-1].date()

    frame = pd.DataFrame({
        "model_key": model_key,
        "indicator_key": np.repeat(results.names, horizon),
        "origin_date": origin_date,
        "horizon": np.tile(np.arange(1, horizon + 1), len(results.names)),
    })
    for level in ci_levels:
        point, lower, upper = results.forecast_interval(
            last_obs, steps=horizon, alpha = 1 - level, exog_future=exog_future
        )
        pct = round(level*100)
        frame["point_forecast"] = point.T.ravel()
        frame[f"lower_{pct}"] = lower.T.ravel()
        frame[f"upper_{pct}"] = upper.T.ravel()
    return frame

def ordering_sensitivity(
        endog: pd.DataFrame,
        exog: pd.DataFrame | None,
        lag_order: int,
        target: str, 
        horizon: int, 
) -> pd.DataFrame:
    '''So sánh FEVD của target tại bước horizon giữa thứ tự Cholesky gốc và thứ tự đảo ngược'''
    orderings = {"original": list(endog.columns), "reversed": list(reversed(endog.columns))}
    shares = {}
    for label, order in orderings.items():
        decomp = fit_var(endog[order], lag_order, exog).fevd(horizon).decomp
        i = order.index(target)
        shares[label] = pd.Series(decomp[i, horizon - 1], index = order)

    table = pd.DataFrame(shares).reindex(orderings["original"])
    table["change"] = table["reversed"] - table["original"]
    return table