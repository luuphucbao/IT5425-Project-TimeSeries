# test_data_governance.py - Unit Tests kiem soat chat luong du lieu bang Pandera
# Nhom 7 (Nhom 8 cu) - IT5425 | Nguyen Thanh Long (20235142)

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
        BluechipsSchema,
        DecompositionSchema,
        ChowTestSchema,
        VALID_INDICATORS_11,
        VALID_BLUECHIPS_5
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
    BluechipsSchema = schemas_mod.BluechipsSchema
    DecompositionSchema = schemas_mod.DecompositionSchema
    ChowTestSchema = schemas_mod.ChowTestSchema
    VALID_INDICATORS_11 = schemas_mod.VALID_INDICATORS_11
    VALID_BLUECHIPS_5 = schemas_mod.VALID_BLUECHIPS_5

try:
    from config import SILVER_DIR, DUCKDB_DATABASE_PATH  # type: ignore
except (ImportError, ValueError):
    SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
    DUCKDB_DATABASE_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"


class TestDataGovernancePipeline:
    """Kiem thu he thong kiem soat chat luong du lieu va hop dong Pandera mo rong (11 chi so + 5 Bluechips)."""

    def test_governance_directory_and_schemas(self):
        """Kiem tra ton tai module 02_data_governance va cac script."""
        assert DG_DIR.exists(), "Thieu thu muc src/02_data_governance"
        assert (DG_DIR / "schemas.py").exists(), "Thieu schemas.py"
        assert (DG_DIR / "quality_check.py").exists(), "Thieu quality_check.py"
        assert (DG_DIR / "outlier_detector.py").exists(), "Thieu outlier_detector.py"
        assert (DG_DIR / "visualize_data_health.py").exists(), "Thieu visualize_data_health.py"

    @pytest.mark.parametrize("symbol", ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"])
    def test_market_individual_series_schema(self, symbol):
        """Kiem tra schema cho tung chuoi thi truong rieng le (bao gom ca USDVND va OIL_WTI cat san duong)."""
        file_path = SILVER_DIR / f"{symbol}_clean.parquet"
        assert file_path.exists(), f"Thieu tep: {file_path.name}"

        df = pd.read_parquet(file_path)
        assert len(df) > 2000, f"So dong {symbol} qua it: {len(df)}"

        validated_df = MarketSeriesCleanSchema.validate(df, lazy=True)
        assert validated_df is not None
        assert df["close"].isnull().sum() == 0, f"Ton tai Null o {symbol}.close"

    def test_calendar_aligned_market_daily_schema(self):
        """Kiem tra market_daily.parquet da forward-fill (6 chuoi + co lich giao dich)."""
        file_path = SILVER_DIR / "market_daily.parquet"
        assert file_path.exists(), "Thieu market_daily.parquet"

        df = pd.read_parquet(file_path)
        assert len(df) >= 2500, f"So ngay dong bo qua it: {len(df)}"

        close_cols = [c for c in df.columns if c.endswith("_close")]
        assert len(close_cols) == 6, f"Thieu cot close (phai du 6 chuoi): {close_cols}"
        assert df[close_cols].isnull().sum().sum() == 0, "Null rate tren cac cot close phai bang 0%"

        # Kiem tra co ngay giao dich thuc te (phuc vu loai bo phien nghi Tet Nguyen Dan/Le khi chay VAR)
        assert "is_trading_day_vn" in df.columns, "Thieu cot is_trading_day_vn"
        assert "is_trading_day_us" in df.columns, "Thieu cot is_trading_day_us"

        max_gap = df["date"].diff().dt.days.max()
        assert max_gap <= 10, f"Lo hong thoi gian vuot 10 ngay: {max_gap}"

        validated_df = AlignedMarketDailySchema.validate(df, lazy=True)
        assert validated_df is not None

    def test_macro_monthly_schema(self):
        """Kiem tra macro_monthly.parquet tu FRED va IMF/GSO (5 bien vi mo goc)."""
        file_path = SILVER_DIR / "macro_monthly.parquet"
        assert file_path.exists(), "Thieu macro_monthly.parquet"

        df = pd.read_parquet(file_path)
        assert len(df) == 120, f"Phai du 120 thang, thuc te: {len(df)}"

        core_cols = ["cpi", "fedfunds", "indpro", "vn_cpi", "vn_rate"]
        assert df[core_cols].isnull().sum().sum() == 0, "Null o cac cot vi mo co ban"

        validated_df = MacroMonthlySchema.validate(df, lazy=True)
        assert validated_df is not None

    def test_gold_fact_timeseries_schema(self):
        """Kiem tra bang fact_timeseries tren DuckDB Gold (11 chi so, co outlier_flag)."""
        assert DUCKDB_DATABASE_PATH.exists(), "Thieu file CSDL DuckDB"

        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            df_fact = conn.execute("SELECT * FROM fact_timeseries;").fetchdf()
            assert len(df_fact) == 15762, f"Bang Fact phai co 15,762 ban ghi: {len(df_fact)}"
            assert (df_fact["raw_value"] > 0).all(), "Ton tai raw_value <= 0"

            unique_keys = set(df_fact["indicator_key"].unique())
            expected_keys = set(VALID_INDICATORS_11)
            assert unique_keys == expected_keys, f"Danh muc chi so khong dung: {unique_keys}"

            assert "outlier_flag" in df_fact.columns, "Thieu cot outlier_flag trong fact_timeseries"

            validated_df = FactTimeseriesSchema.validate(df_fact, lazy=True)
            assert validated_df is not None
        finally:
            conn.close()

    def test_bluechips_silver_and_gold_schema(self):
        """Kiem tra hop dong du lieu BluechipsSchema cho ca vn_bluechips_daily.parquet va fact_vn_bluechips."""
        # 1. Kiem tra Silver
        file_silver = SILVER_DIR / "vn_bluechips_daily.parquet"
        assert file_silver.exists(), "Thieu vn_bluechips_daily.parquet"
        df_silver = pd.read_parquet(file_silver)
        assert len(df_silver) == 12911, f"So dong Silver phai la 12,911: {len(df_silver)}"
        val_silver = BluechipsSchema.validate(df_silver, lazy=True)
        assert val_silver is not None

        # 2. Kiem tra Gold
        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            df_gold = conn.execute("SELECT * FROM fact_vn_bluechips;").fetchdf()
            assert len(df_gold) == 12911, f"So dong Gold phai la 12,911: {len(df_gold)}"
            assert set(df_gold["ticker"].unique()) == set(VALID_BLUECHIPS_5)
            val_gold = BluechipsSchema.validate(df_gold, lazy=True)
            assert val_gold is not None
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

            orphaned_bc_dates = conn.execute("""
                SELECT COUNT(*) FROM fact_vn_bluechips b
                LEFT JOIN dim_date d ON b.date_key = d.date_key
                WHERE d.date_key IS NULL;
            """).fetchone()[0]
            assert orphaned_bc_dates == 0, f"Co {orphaned_bc_dates} ban ghi Bluechips mo coi ve date_key"
        finally:
            conn.close()

    def test_rolling_hampel_outlier_detection(self):
        """Kiem tra thuat toan Rolling Hampel Filter phat hien dung cu soc Dau WTI ngay 2020-04-20 va 2020-04-21."""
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

        # Kiem tra cu soc ngay 2020-04-20: duoc cat san duong +0.01 USD, bi bat boi Hampel Filter
        shock_row = res[res["date"] == pd.Timestamp("2020-04-20")]
        assert len(shock_row) == 1
        assert shock_row["OutlierFlag"].values[0] == 1
        assert shock_row["close"].values[0] == 0.01
        assert shock_row["log_return"].values[0] < -0.5
        assert shock_row["outlier_flag"].values[0] == True

        # Kiem tra phien hoi phuc 2020-04-21: gia tro lai 10.01 USD
        rebound_row = res[res["date"] == pd.Timestamp("2020-04-21")]
        assert len(rebound_row) == 1
        assert rebound_row["OutlierFlag"].values[0] == 1
        assert rebound_row["log_return"].values[0] > 0.5

    def test_wti_flooring_governance_contract(self):
        """Kiem chung hop dong quan tri giua Phan 1 va Phan 2 tai phien gia dau am 2020-04-20."""
        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            row_gold = conn.execute("""
                SELECT raw_value, log_value, log_return, outlier_flag
                FROM fact_timeseries
                WHERE indicator_key = 'OIL_WTI' AND date_key = 20200420;
            """).fetchdf()
            assert len(row_gold) == 1, "Thieu ngay 2020-04-20 trong fact_timeseries"
            assert row_gold["raw_value"].values[0] == 0.01, "Gia WTI ngay 2020-04-20 phai duoc cat san 0.01 USD"
            assert row_gold["outlier_flag"].values[0] == True, "outlier_flag phai la True"
            assert not pd.isna(row_gold["log_value"].values[0]), "log_value khong duoc phep la NaN"
            assert not pd.isna(row_gold["log_return"].values[0]), "log_return khong duoc phep la NaN"
        finally:
            conn.close()

    def test_data_health_visualizations_and_json_report(self):
        """Kiem tra sinh day du bo bieu do 300 DPI va bien ban nghiem thu JSON/MD."""
        figures_dir = PROJECT_ROOT / "deliverables" / "figures" / "02_data_governance"
        report_json = PROJECT_ROOT / "deliverables" / "docs" / "02_p02" / "data_health_report.json"
        report_md = PROJECT_ROOT / "deliverables" / "docs" / "02_p02" / "data_health_report.md"

        assert (figures_dir / "missing_matrix.png").exists(), "Thieu missing_matrix.png"
        assert (figures_dir / "return_distribution_yearly.png").exists(), "Thieu return_distribution_yearly.png"
        assert (figures_dir / "hampel_oil_wti.png").exists(), "Thieu hampel_oil_wti.png"
        assert (figures_dir / "hampel_vnindex.png").exists(), "Thieu hampel_vnindex.png"
        assert (figures_dir / "hampel_sp500.png").exists(), "Thieu hampel_sp500.png"
        assert (figures_dir / "hampel_usdvnd.png").exists(), "Thieu hampel_usdvnd.png"
        assert report_json.exists(), "Thieu data_health_report.json"
        assert report_md.exists(), "Thieu data_health_report.md"

        import json
        with open(report_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["status"] == "VALIDATED"
        assert data["summary"]["passed_targets"] == 11
        assert data["summary"]["failed_targets"] == 0

    def test_decomposition_and_chow_schemas(self):
        """Kiem tra hop dong du lieu Pandera cho fact_decomposition va fact_chow_test."""
        conn = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            df_decomp = conn.execute("SELECT * FROM fact_decomposition;").df()
            assert len(df_decomp) == 15762
            assert len(df_decomp["indicator_key"].unique()) == 11
            validated_decomp = DecompositionSchema.validate(df_decomp, lazy=True)
            assert validated_decomp is not None

            df_chow = conn.execute("SELECT * FROM fact_chow_test;").df()
            assert len(df_chow) == 28
            assert len(df_chow["indicator_key"].unique()) == 11
            validated_chow = ChowTestSchema.validate(df_chow, lazy=True)
            assert validated_chow is not None
        finally:
            conn.close()


if __name__ == "__main__":
    pytest.main(["-v", __file__])
