# ==============================================================================
# TỆP: src/05_multidim_var/var_model.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Ước lượng VAR(p), chọn bậc trễ BIC + Portmanteau và kiểm tra ổn định vòng tròn đơn vị.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P5-LAG-PORTMANTEAU] Chọn bậc trễ từ BIC tăng dần đạt nhiễu trắng Portmanteau (p=3)
#   - [P5-STABILITY-ROOTS] Kiểm tra điều kiện ổn định vòng tròn đơn vị max|λ| < 1
# ==============================================================================
"""Ước lượng VAR(p) bằng statsmodels và các kiểm tra chẩn đoán mô hình."""

from __future__ import annotations

import warnings
import numpy as np
import pandas as pd

# Shim tương thích SciPy >= 1.15 trên Python 3.12 cho statsmodels
try:
    import scipy._lib._util as _scipy_util
    if not hasattr(_scipy_util, "_lazywhere"):
        def _lazywhere(cond, arrays, f, fillvalue=None, f2=None):
            """Hàm thay thế tương thích _lazywhere cho SciPy >= 1.15 khi gọi statsmodels."""
            if fillvalue is None:
                if f2 is None:
                    raise ValueError("Either fillvalue or f2 must be given")
                return np.where(cond, f(*arrays), f2(*arrays))
            return np.where(cond, f(*arrays), fillvalue)
        _scipy_util._lazywhere = _lazywhere
except Exception:
    pass

from statsmodels.tools.sm_exceptions import ValueWarning
from statsmodels.tsa.api import VAR
from statsmodels.tsa.vector_ar.var_model import VARResults
from config_p5 import LAG_SELECTION_CRITERION, SIGNIFICANCE_LEVEL

WHITENESS_EXTRA_LAGS = 10


def build_var(endog: pd.DataFrame, exog: pd.DataFrame | None = None) -> VAR:
    """Khởi tạo VAR, bỏ cảnh báo tần suất vì lịch giao dịch không đều"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ValueWarning)
        return VAR(endog, exog=exog)


def select_lag_order(
    endog: pd.DataFrame,
    maxlags: int,
    exog: pd.DataFrame | None = None,
    criterion: str = LAG_SELECTION_CRITERION,
) -> dict:
    """Bậc trễ tối ưu theo AIC/BIC/HQIC/FPE; 'selected' là bậc theo criterion (tối thiểu là 1)"""
    orders = build_var(endog, exog).select_order(maxlags).selected_orders
    lag_info = {name: int(order) for name, order in orders.items()}
    lag_info["criterion"] = criterion
    lag_info["selected"] = max(lag_info.get(criterion, 1), 1)
    return lag_info


def fit_var(endog: pd.DataFrame, lag_order: int, exog: pd.DataFrame | None = None) -> VARResults:
    """Fit VAR(p) có hằng số bằng OLS từng phương trình"""
    return build_var(endog, exog).fit(lag_order, trend="c")


# [P5-STABILITY-ROOTS] Kiểm tra điều kiện ổn định vòng tròn đơn vị max|λ| < 1
def check_stability(results: VARResults) -> dict:
    """Ổn định khi mọi trị riêng của ma trận đồng hành có |lambda| < 1"""
    eigen_modulus = 1.0 / np.abs(results.roots)
    return {
        "is_stable": bool(results.is_stable()),
        "max_eigen_modulus": float(eigen_modulus.max()),
    }


def residual_diagnostics(results: VARResults, alpha: float = SIGNIFICANCE_LEVEL) -> dict:
    """Portmanteau (H0: phần dư là nhiễu trắng) và Jarque-Bera đa biến (H0: phần dư chuẩn)"""
    nlags = results.k_ar + WHITENESS_EXTRA_LAGS
    whiteness = results.test_whiteness(nlags=nlags, adjusted=True)
    normality = results.test_normality()
    return {
        "whiteness_nlags": nlags,
        "whiteness_pvalue": float(whiteness.pvalue),
        "is_white_noise": bool(whiteness.pvalue >= alpha),
        "normality_pvalue": float(normality.pvalue),
    }


# [P5-LAG-PORTMANTEAU] Chọn bậc trễ từ BIC tăng dần đạt nhiễu trắng Portmanteau (p=3)
def fit_best_var(
    endog: pd.DataFrame,
    maxlags: int,
    exog: pd.DataFrame | None = None,
    lock_bic_lag: bool = False,
) -> tuple[VARResults, dict]:
    """Bắt đầu từ bậc theo BIC; nếu lock_bic_lag=True thì khóa luôn bậc theo BIC (tối thiểu là 1).
    Nếu không, tăng p tới khi phần dư là nhiễu trắng hoặc chạm maxlags.
    Nếu không bậc nào đạt, giữ bậc theo BIC và ghi nhận trung thực trong lag_info."""
    lag_info = select_lag_order(endog, maxlags, exog)
    if lock_bic_lag:
        lag_order = lag_info["selected"]
        lag_info["final"] = lag_order
        lag_info["reason"] = "locked_bic_to_preserve_dof"
        return fit_var(endog, lag_order, exog), lag_info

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
    """Tổng hợp thông số mô hình VAR, tiêu chí chọn trễ, tính ổn định và kiểm định phần dư."""
    index = results.model.data.row_labels
    return {
        "model_key": model_key,
        "variables": list(results.names),
        "nobs": int(results.nobs),
        "sample_start": index[results.k_ar].date() if hasattr(index[results.k_ar], "date") else index[results.k_ar],
        "sample_end": index[-1].date() if hasattr(index[-1], "date") else index[-1],
        "lag_order": int(results.k_ar),
        "lag_info": lag_info,
        "aic": float(results.aic),
        "bic": float(results.bic),
        "hqic": float(results.hqic),
        **check_stability(results),
        **residual_diagnostics(results),
    }
