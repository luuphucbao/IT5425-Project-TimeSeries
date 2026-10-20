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

# Thứ tự biến trong "endog" = thứ tự Cholesky
MODEL_CONFIGS = {
    "daily_market": {
        "frequency": "Daily",
        "endog": ["US10Y", "OIL_WTI", "DXY", "SP500", "VNINDEX"],
        "exog": [],
        "event_dummies": True,
        "maxlags": 10,
        "horizon": 12,
    },
    "monthly_macro" : {
        "frequency": "Monthly",
        "endog": ["CPI", "INDPRO", "SP500", "VNINDEX"],
        "exog": ["FEDFUNDS"],
        "exog_transform": "diff",
        "event_dummies": True,
        "maxlags": 6,
        "horizon": 12,
    },
}

LAG_SELECTION_CRITERION = "bic"
SIGNIFICANCE_LEVEL = 0.05
FORECAST_CI_LEVELS = (0.50, 0.80, 0.95)
IRF_CI_LEVEL = 0.95