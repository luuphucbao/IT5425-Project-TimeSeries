# test_data_governance.py - Unit Tests kiem soat chat luong du lieu bang Pandera
# Nhom 8 - IT5425 | Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import sys
import importlib.util
from pathlib import Path
import pytest
import pandas as pd
import duckdb

# 1. Thiet lap duong dan import
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
DG_DIR = PROJECT_ROOT / "src" / "02_data_governance"

for d in [PROJECT_ROOT, DE_DIR, DG_DIR]:
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

# 2. Nap module an toan tranh canh bao Pylance/IDE
try:
    from schemas import (  # type: ignore
        MarketSeriesCleanSchema,
        AlignedMarketDailySchema,
        MacroMonthlySchema,
        FactTimeseriesSchema,
        DecompositionSchema,
        ChowTestSchema,
    )
except (ImportError, ValueError):
    def _load_mod(name, path):
        spec = importlib.util.spec_from_file_location(name, str(path))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    schemas_mod = _load_mod("schemas", DG_DIR / "schemas.py")
    MarketSeriesCleanSchema = schemas_mod.MarketSeriesCleanSchema
    AlignedMarketDailySchema = schemas_mod.AlignedMarketDailySchema
    MacroMonthlySchema = schemas_mod.MacroMonthlySchema
    FactTimeseriesSchema = schemas_mod.FactTimeseriesSchema
    DecompositionSchema = schemas_mod.DecompositionSchema
    ChowTestSchema = schemas_mod.ChowTestSchema

try:
    from config import SILVER_DIR, DUCKDB_DATABASE_PATH  # type: ignore
except (ImportError, ValueError):
    SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
    DUCKDB_DATABASE_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"


class TestDataGovernancePipeline:
    """Kiem thu 18 quy tac kiem soat chat luong du lieu theo BaoCao.tex va README.md."""

    def test_governance_directory_and_schemas(self):
        """Kiem tra ton tai module 02_data_governance va cac script."""
        assert DG_DIR.exists(), "Thieu thu muc src/02_data_governance"
        assert (DG_DIR / "schemas.py").exists(), "Thieu schemas.py"
        assert (DG_DIR / "quality_check.py").exists(), "Thieu quality_check.py"
        assert (DG_DIR / "outlier_detector.py").exists(), "Thieu outlier_detector.py"
        assert (DG_DIR / "visualize_data_health.py").exists(), "Thieu visualize_data_health.py"

    @pytest.mark.parametrize("symbol", ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"])
    def test_market_individual_series_schema(self, symbol):
        """Kiem tra schema cho tung chuoi thi truong rieng le (Rule 1-4, 6-8, 12-14, 17)."""
        file_path = SILVER_DIR / f"{symbol}_clean.parquet"
        assert file_path.exists(), f"Thieu tep: {file_path.name}"

        df = pd.read_parquet(file_path)
        assert len(df) > 2000, f"So dong {symbol} qua it: {len(df)}"

        validated_df = MarketSeriesCleanSchema.validate(df, lazy=True)
        assert validated_df is not None
        assert df["close"].isnull().sum() == 0, f"Ton tai Null o {symbol}.close"

    def test_calendar_aligned_market_daily_schema(self):
        """Kiem tra market_daily.parquet da forward-fill (Rule 9, 15, 16)."""
        file_path = SILVER_DIR / "market_daily.parquet"
        assert file_path.exists(), "Thieu market_daily.parquet"

        df = pd.read_parquet(file_path)
        assert len(df) >= 2500, f"So ngay dong bo qua it: {len(df)}"

        close_cols = [c for c in df.columns if c.endswith("_close")]
        assert len(close_cols) == 5, f"Thieu cot close: {close_cols}"
        assert df[close_cols].isnull().sum().sum() == 0, "Null rate tren cac cot close phai bang 0%"

        max_gap = df["date"].diff().dt.days.max()
        assert max_gap <= 10, f"Lo hong thoi gian vuot 10 ngay: {max_gap}"

        validated_df = AlignedMarketDailySchema.validate(df, lazy=True)
        assert validated_df is not None

    def test_macro_monthly_schema(self):
        """Kiem tra macro_monthly.parquet tu FRED (Rule 10, 11)."""
        file_path = SILVER_DIR / "macro_monthly.parquet"
        assert file_path.exists(), "Thieu macro_monthly.parquet"

        df = pd.read_parquet(file_path)
        assert len(df) == 120, f"Phai du 120 thang, thuc te: {len(df)}"

        core_cols = ["cpi", "fedfunds", "indpro"]
        assert df[core_cols].isnull().sum().sum() == 0, "Null o cac cot vi mo co ban"

        validated_df = MacroMonthlySchema.validate(df, lazy=True)
        assert validated_df is not None

    def test_gold_fact_timeseries_schema(self):
        """Kiem tra bang fact_timeseries tren DuckDB Gold (Rule 5, 6, 18)."""
        assert DUCKDB_DATABASE_PATH.exists(), "Thieu file CSDL DuckDB"

        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            df_fact = conn.execute("SELECT * FROM fact_timeseries;").fetchdf()
            assert len(df_fact) > 12000, f"Bang Fact qua it ban ghi: {len(df_fact)}"
            assert (df_fact["raw_value"] > 0).all(), "Ton tai raw_value <= 0"

            unique_keys = set(df_fact["indicator_key"].unique())
            expected_keys = {"VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"}
            assert unique_keys == expected_keys, f"Danh muc chi so khong dung: {unique_keys}"

            validated_df = FactTimeseriesSchema.validate(df_fact, lazy=True)
            assert validated_df is not None
        finally:
            conn.close()

    def test_star_schema_referential_integrity(self):
        """Kiem tra toan ven tham chieu khoa ngoai Star Schema (Rule 18)."""
        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            orphaned_dates = conn.execute("""
                SELECT COUNT(*) FROM fact_timeseries f
                LEFT JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.date_key IS NULL;
            """).fetchone()[0]
            assert orphaned_dates == 0, f"Co {orphaned_dates} ban ghi mo coi ve date_key"

            orphaned_indicators = conn.execute("""
                SELECT COUNT(*) FROM fact_timeseries f
                LEFT JOIN dim_indicator i ON f.indicator_key = i.indicator_key
                WHERE i.indicator_key IS NULL;
            """).fetchone()[0]
            assert orphaned_indicators == 0, f"Co {orphaned_indicators} ban ghi mo coi ve indicator_key"
        finally:
            conn.close()

    def test_rolling_hampel_outlier_detection(self):
        """Kiem tra thuat toan Rolling Hampel Filter phat hien dung cu soc Dau WTI thang 4/2020."""
        try:
            from outlier_detector import detect_series_outliers
        except ImportError:
            mod = _load_mod("outlier_detector", DG_DIR / "outlier_detector.py")
            detect_series_outliers = mod.detect_series_outliers

        file_path = SILVER_DIR / "OIL_WTI_clean.parquet"
        assert file_path.exists()
        df = pd.read_parquet(file_path)

        res = detect_series_outliers(df, column="log_return", symbol="OIL_WTI")
        assert "OutlierFlag" in res.columns
        assert "hampel_median" in res.columns
        assert "hampel_lower" in res.columns
        assert "hampel_upper" in res.columns

        # Kiem tra cu soc ngay 2020-04-21 bi bat la outlier
        shock_row = res[res["date"] == pd.Timestamp("2020-04-21")]
        assert len(shock_row) == 1
        assert shock_row["OutlierFlag"].values[0] == 1
        assert shock_row["log_return"].values[0] < -0.5

    def test_data_health_visualizations_and_json_report(self):
        """Kiem tra sinh day du bo ba bieu do va bien ban nghiem thu JSON."""
        figures_dir = PROJECT_ROOT / "deliverables" / "figures" / "02_data_governance"
        report_json = PROJECT_ROOT / "deliverables" / "docs" / "02_p02" / "data_health_report.json"

        assert (figures_dir / "missing_matrix.png").exists(), "Thieu missing_matrix.png"
        assert (figures_dir / "return_distribution_yearly.png").exists(), "Thieu return_distribution_yearly.png"
        assert (figures_dir / "hampel_oil_wti.png").exists(), "Thieu hampel_oil_wti.png"
        assert report_json.exists(), "Thieu data_health_report.json"

        import json
        with open(report_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["status"] == "VALIDATED"
        assert data["summary"]["passed_targets"] == 8

    def test_decomposition_and_chow_schemas(self):
        """Kiem tra hop dong du lieu Pandera cho fact_decomposition va fact_chow_test."""
        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            df_decomp = conn.execute("SELECT * FROM fact_decomposition;").df()
            assert len(df_decomp) == 12914
            validated_decomp = DecompositionSchema.validate(df_decomp, lazy=True)
            assert validated_decomp is not None

            df_chow = conn.execute("SELECT * FROM fact_chow_test;").df()
            assert len(df_chow) == 21
            validated_chow = ChowTestSchema.validate(df_chow, lazy=True)
            assert validated_chow is not None
        finally:
            conn.close()


if __name__ == "__main__":
    pytest.main(["-v", __file__])
