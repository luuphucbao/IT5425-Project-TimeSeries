# ==============================================================================
# TỆP: src/05_multidim_var/config_p5.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Cấu hình 3 hệ VAR/VARX (daily_market, monthly_macro, monthly_varx) và thứ tự Cholesky.
# ==============================================================================
"""Cấu hình Phần 5: đường dẫn, cấu hình mô hình VAR và tham số trực quan hóa.

Chỉ chứa tham số thiết kế (danh sách biến, thứ tự Cholesky, chân trời dự báo...),
không chứa số liệu thống kê tĩnh lấy từ dữ liệu.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ENGINEERING_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
FIGURE_DIR = PROJECT_ROOT / "deliverables" / "figures" / "05_multidim_var"
PLOTLY_JS_PATH = PROJECT_ROOT / "deliverables" / "figures" / "04_decomposition" / "plotly.min.js"
CHAPTER_PATH = PROJECT_ROOT / "deliverables" / "chapters" / "05_multidim_var.tex"
DOCS_DIR = PROJECT_ROOT / "deliverables" / "docs" / "05_p05"

# Ánh xạ bí danh tần suất / mã mô hình
MODEL_FREQUENCY_ALIASES = {
    "DAILY": "daily_market",
    "MONTHLY": "monthly_macro",
    "MONTHLY_VARX": "monthly_varx",
    "daily_market": "daily_market",
    "monthly_macro": "monthly_macro",
    "monthly_varx": "monthly_varx",
}

# Phương thức quy đổi ngược mức điểm chỉ số từ chuỗi dừng
LEVEL_RECONSTRUCTION_MODE = {
    "VNINDEX": "log_return",
    "SP500": "log_return",
    "OIL_WTI": "log_return",
    "DXY": "log_return",
    "USDVND": "log_return",
    "CPI": "log_return",
    "INDPRO": "log_return",
    "VN_CPI": "log_return",
    "US10Y": "diff",
    "FEDFUNDS": "diff",
    "VN_RATE": "diff",
}

# Thứ tự biến trong "endog" = thứ tự Cholesky
MODEL_CONFIGS = {
    "daily_market": {
        "frequency": "Daily",
        "model_frequency": "DAILY",
        "endog": ["OIL_WTI", "US10Y", "DXY", "SP500", "USDVND", "VNINDEX"],
        "exog": [],
        "event_dummies": True,
        "maxlags": 10,
        "horizon": 12,
        "lock_bic_lag": False,
        "only_vn_trading_days": True,
    },
    "monthly_macro": {
        "frequency": "Monthly",
        "model_frequency": "MONTHLY",
        "endog": [
            "FEDFUNDS",
            "CPI",
            "INDPRO",
            "US10Y",
            "OIL_WTI",
            "DXY",
            "SP500",
            "USDVND",
            "VN_RATE",
            "VN_CPI",
            "VNINDEX",
        ],
        "exog": [],
        "event_dummies": True,
        "maxlags": 3,
        "horizon": 12,
        "lock_bic_lag": True,
        "only_vn_trading_days": False,
    },
    "monthly_varx": {
        "frequency": "Monthly",
        "model_frequency": "MONTHLY_VARX",
        "endog": [
            "OIL_WTI",
            "US10Y",
            "DXY",
            "SP500",
            "USDVND",
            "VN_RATE",
            "VN_CPI",
            "VNINDEX",
        ],
        "exog": ["FEDFUNDS", "CPI", "INDPRO"],
        "exog_transform": "stationary",
        "event_dummies": True,
        "maxlags": 4,
        "horizon": 12,
        "lock_bic_lag": True,
        "only_vn_trading_days": False,
    },
}

LAG_SELECTION_CRITERION = "bic"
SIGNIFICANCE_LEVEL = 0.05
FORECAST_CI_LEVELS = (0.50, 0.80, 0.95)
IRF_CI_LEVEL = 0.95
