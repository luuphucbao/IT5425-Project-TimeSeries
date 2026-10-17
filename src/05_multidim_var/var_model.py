"""Ước lượng VAR(p) bằng statsmodels và các kiểm tra chẩn đoán mô hình."""

from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import ValueWarning
from statsmodels.tsa.api import VAR
from statsmodels.tsa.vector_ar.var_model import VARResults
from config_p5 import LAG_SELECTION_CRITERION, SIGNIFICANCE_LEVEL

WHITENESS_EXTRA_LAGS = 10

def build_var(endog: pd.DataFrame, exog: pd.DataFrame | None = None) -> VAR:
    '''Khởi tạo VAR, bỏ cảnh báo tần suất vì lịch giao dịch không đều'''
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ValueWarning)
        return VAR(endog, exog=exog)

def select_lag_order(
        endog:pd.DataFrame,
        maxlags: int,
        exog: pd.DataFrame | None = None,
        criterion: str = LAG_SELECTION_CRITERION,
) -> dict:
    '''Bậc trễ tối ưu theo AIC/BIC/HQIC/FPE; 'selected' là bậc theo criterion (tối thiểu là 1)'''
    orders = build_var(endog, exog).select_order(maxlags).selected_orders
    lag_info = {name: int(order) for name, order in orders.items()}
    lag_info["criterion"] = criterion
    lag_info["selected"] = max(lag_info[criterion], 1)
    return lag_info

'''Fit, kiểm tra ổn định, kiểm định phần dư'''
def fit_var(endog: pd.DataFrame, lag_order: int, exog: pd.DataFrame | None = None) -> VARResults:
    '''Fit VAR(p) có hằng số bằng OLS từng phương trình'''
    return build_var(endog, exog).fit(lag_order, trend = "c")

def check_stability(results: VARResults) -> dict:
    '''Ổn định khi mọi trị riêng của ma trận đồng hành có |lambda| < 1'''
    eigen_modulus = 1.0 / np.abs(results.roots)
    return {
        "is_stable": bool(results.is_stable()),
        "max_eigen_modulus": float(eigen_modulus.max()),
    }

def residual_diagnostics(results: VARResults, alpha: float = SIGNIFICANCE_LEVEL) -> dict:
    '''Portmanteau (H0: phần dư là nhiễu trắng) và Jarque-Bera đa biến (H0: phần dư chuẩn)'''
    nlags = results.k_ar + WHITENESS_EXTRA_LAGS
    whiteness = results.test_whiteness(nlags=nlags, adjusted=True)
    normality = results.test_normality()
    return {
        "whiteness_nlags": nlags,
        "whiteness_pvalue": float(whiteness.pvalue),
        "is_white_noise": bool(whiteness.pvalue >= alpha),
        "normality_pvalue": float(normality.pvalue),
    }

'''Chọn mô hình cuối cùng'''
def fit_best_var(
        endog: pd.DataFrame,
        maxlags: int,
        exog: pd.DataFrame | None = None,
) -> tuple[VARResults, dict]:
    '''Bắt đầu từ bậc theo BIC; tăng p tới khi phần dư là nhiễu trắng hoặc chạm maxlags.
    Nếu không bậc nào đạt, giữ bậc theo BIC và ghi nhận trung thực trong lag_info.'''
    lag_info = select_lag_order(endog, maxlags, exog)
    for lag_order in range(lag_info["selected"], maxlags + 1):
        results = fit_var(endog, lag_order, exog)
        if residual_diagnostics(results)["is_white_noise"]:
            lag_info["final"] = lag_order
            lag_info["reason"] = "first_white_noise_lag"
            return results, lag_info

    lag_info["final"] = lag_info["selected"]
    lag_info["reason"] = "no_lag_passed_whiteness"
    return fit_var(endog, lag_info["selected"], exog), lag_info

def build_model_summary(model_key: str, results: VARResults, lag_info: dict) -> dict:
    index = results.model.data.row_labels
    return {
        "model_key": model_key,
        "variables": list(results.names),
        "nobs": int(results.nobs),
        "sample_start": index[results.k_ar].date(),
        "sample_end": index[-1].date(),
        "lag_order": int(results.k_ar),
        "lag_info": lag_info,
        "aic": float(results.aic),
        "bic": float(results.bic),
        "hqic": float(results.hqic),
        **check_stability(results),
        **residual_diagnostics(results),
    }