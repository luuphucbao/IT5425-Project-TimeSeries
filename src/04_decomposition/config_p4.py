from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_INDICATOR_KEYS = (
    "VNINDEX",
    "SP500",
    "OIL_WTI",
    "US10Y",
    "DXY",
    "USDVND",
    "CPI",
    "FEDFUNDS",
    "INDPRO",
    "VN_CPI",
    "VN_RATE",
)

LOG_MULTIPLICATIVE_INDICATORS = (
    "VNINDEX",
    "SP500",
    "USDVND",
    "CPI",
    "INDPRO",
    "VN_CPI",
)

ADDITIVE_INDICATORS = (
    "OIL_WTI",
    "US10Y",
    "DXY",
    "FEDFUNDS",
    "VN_RATE",
)

SUPPORTED_DAILY_PERIODS = (252, 21)
SUPPORTED_MONTHLY_PERIODS = (12,)

DEFAULT_DB_PATH = (
    PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
)

FIGURE_DIR = (
    PROJECT_ROOT / "deliverables" / "figures" / "04_decomposition"
)

CHAPTER_PATH = (
    PROJECT_ROOT / "deliverables" / "chapters" / "04_decomposition.tex"
)

REPORT_PATH = (
    PROJECT_ROOT
    / "deliverables"
    / "docs"
    / "04_p04"
    / "04_decomposition_implementation_report.md"
)
