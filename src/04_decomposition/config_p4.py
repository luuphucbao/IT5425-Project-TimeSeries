from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

EXPECTED_INDICATOR_KEYS = (
    "VNINDEX",
    "SP500",
    "OIL_WTI",
    "US10Y",
    "DXY",
    "CPI",
    "FEDFUNDS",
    "INDPRO",
)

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

