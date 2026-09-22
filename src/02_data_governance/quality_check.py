# quality_check.py - Script kiem tra chat luong du lieu tu dong bang Pandera
# Nhom 8 - IT5425 | Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import sys
import importlib.util
from pathlib import Path
import pandas as pd
import duckdb
import pandera as pa

# 1. Thiet lap sys.path cho module 01 va 02
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

for d in [CURRENT_DIR, DE_DIR, PROJECT_ROOT]:
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

# 2. Nap module an toan tranh canh bao Pylance/IDE
try:
    from schemas import (  # type: ignore
        MarketSeriesCleanSchema,
        AlignedMarketDailySchema,
        MacroMonthlySchema,
        FactTimeseriesSchema,
    )
except (ImportError, ValueError):
    def _load_mod(name, path):
        spec = importlib.util.spec_from_file_location(name, str(path))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    schemas_mod = _load_mod("schemas", CURRENT_DIR / "schemas.py")
    MarketSeriesCleanSchema = schemas_mod.MarketSeriesCleanSchema
    AlignedMarketDailySchema = schemas_mod.AlignedMarketDailySchema
    MacroMonthlySchema = schemas_mod.MacroMonthlySchema
    FactTimeseriesSchema = schemas_mod.FactTimeseriesSchema

try:
    from config import SILVER_DIR, DUCKDB_DATABASE_PATH  # type: ignore
except (ImportError, ValueError):
    SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
    DUCKDB_DATABASE_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"


class DataQualityAuditor:
    """Kiem toan chat luong du lieu Silver va Gold bang Pandera Schema Contracts."""

    def __init__(self):
        self.silver_dir = SILVER_DIR
        self.duckdb_path = DUCKDB_DATABASE_PATH
        self.results = []

    def log_result(self, target_name, total_rows, null_rate, status, message):
        self.results.append({
            "Target": target_name,
            "Rows": total_rows,
            "Null Rate": f"{null_rate:.2%}",
            "Pandera Status": status,
            "Audit Detail": message
        })

    def validate_market_individual(self):
        """Kiem tra 5 chuoi tai chinh rieng le tai data/02_silver/{key}_clean.parquet."""
        market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
        print("\n" + "=" * 65)
        print("[1/4] KIEM TRA 5 CHUOI TAI CHINH RIENG LE (SILVER LAYER)")
        print("=" * 65)

        for key in market_keys:
            file_path = self.silver_dir / f"{key}_clean.parquet"
            if not file_path.exists():
                self.log_result(f"{key}_clean.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
                print(f" [FAIL] Khong tim thay: {file_path.name}")
                continue

            df = pd.read_parquet(file_path)
            null_count = df["close"].isnull().sum()
            null_rate = null_count / len(df) if len(df) > 0 else 1.0

            try:
                MarketSeriesCleanSchema.validate(df, lazy=True)
                msg = f"Hop le | Min: {df['close'].min():.2f}, Max: {df['close'].max():.2f}"
                self.log_result(f"{key}_clean.parquet", len(df), null_rate, "PASSED", msg)
                print(f" [PASS] {key:10}: {len(df):5d} dong | Null: {null_rate:.2%} | Min: {df['close'].min():8.2f} | Max: {df['close'].max():8.2f}")
            except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
                failure_cases = getattr(err, "failure_cases", None)
                count = len(failure_cases) if failure_cases is not None else 1
                err_msg = f"Vi pham {count} quy tac"
                self.log_result(f"{key}_clean.parquet", len(df), null_rate, "FAILED", err_msg)
                print(f" [FAIL] {key:10}: {err_msg}")

    def validate_aligned_daily(self):
        """Kiem tra market_daily.parquet da dong bo lich giao dich bang forward-fill."""
        print("\n" + "=" * 65)
        print("[2/4] KIEM TRA TEP DONG BO LICH GIAO DICH (market_daily.parquet)")
        print("=" * 65)

        file_path = self.silver_dir / "market_daily.parquet"
        if not file_path.exists():
            self.log_result("market_daily.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
            print(f" [FAIL] Khong tim thay {file_path.name}")
            return

        df = pd.read_parquet(file_path)
        close_cols = [c for c in df.columns if c.endswith("_close")]
        null_cells = df[close_cols].isnull().sum().sum()
        null_rate = null_cells / (len(df) * len(close_cols)) if len(df) > 0 else 1.0

        try:
            AlignedMarketDailySchema.validate(df, lazy=True)
            max_gap = df["date"].diff().dt.days.max()
            msg = f"Dong bo {len(close_cols)} chi so | Max gap: {max_gap:.0f} ngay"
            self.log_result("market_daily.parquet", len(df), null_rate, "PASSED", msg)
            print(f" [PASS] market_daily.parquet: {len(df):5d} dong | Null: {null_rate:.2%} | Max gap: {max_gap:.0f} ngay")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("market_daily.parquet", len(df), null_rate, "FAILED", "Loi rang buoc lich")
            print(f" [FAIL] market_daily.parquet: {err}")

    def validate_macro_monthly(self):
        """Kiem tra macro_monthly.parquet tu FRED."""
        print("\n" + "=" * 65)
        print("[3/4] KIEM TRA DU LIEU VI MO HANG THANG (macro_monthly.parquet)")
        print("=" * 65)

        file_path = self.silver_dir / "macro_monthly.parquet"
        if not file_path.exists():
            self.log_result("macro_monthly.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
            print(f" [FAIL] Khong tim thay {file_path.name}")
            return

        df = pd.read_parquet(file_path)
        core_cols = ["cpi", "fedfunds", "indpro"]
        null_count = df[core_cols].isnull().sum().sum()
        null_rate = null_count / (len(df) * len(core_cols))

        try:
            MacroMonthlySchema.validate(df, lazy=True)
            min_date = df["date"].min().strftime("%Y-%m")
            max_date = df["date"].max().strftime("%Y-%m")
            msg = f"Tu {min_date} den {max_date} | Du {len(df)} thang"
            self.log_result("macro_monthly.parquet", len(df), null_rate, "PASSED", msg)
            print(f" [PASS] macro_monthly.parquet: {len(df):5d} thang | Null core: {null_rate:.2%} ({min_date} -> {max_date})")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("macro_monthly.parquet", len(df), null_rate, "FAILED", "Loi chi so vi mo")
            print(f" [FAIL] macro_monthly.parquet: {err}")

    def validate_gold_lakehouse(self):
        """Kiem tra toan ven bang Fact tren CSDL DuckDB Gold."""
        print("\n" + "=" * 65)
        print("[4/4] KIEM TRA DU LIEU HO DUCKDB GOLD (fact_timeseries)")
        print("=" * 65)

        if not self.duckdb_path.exists():
            self.log_result("fact_timeseries (DuckDB)", 0, 1.0, "FAILED", "Database khong ton tai")
            print(f" [FAIL] Khong tim thay database: {self.duckdb_path.name}")
            return

        conn = duckdb.connect(str(self.duckdb_path), read_only=True)
        try:
            df_fact = conn.execute("SELECT * FROM fact_timeseries;").fetchdf()
            null_count = df_fact["raw_value"].isnull().sum()
            null_rate = null_count / len(df_fact) if len(df_fact) > 0 else 1.0

            FactTimeseriesSchema.validate(df_fact, lazy=True)

            indicators = set(df_fact["indicator_key"].unique())
            msg = f"Toan ven Star Schema ({len(indicators)} chi so) | {len(df_fact):,} ban ghi"
            self.log_result("fact_timeseries (DuckDB)", len(df_fact), null_rate, "PASSED", msg)
            print(f" [PASS] fact_timeseries: {len(df_fact):5d} ban ghi | 100% dat tieu chuan Star Schema")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("fact_timeseries (DuckDB)", len(df_fact), null_rate, "FAILED", "Loi rang buoc bang Fact")
            print(f" [FAIL] fact_timeseries: {err}")
        except Exception as e:
            self.log_result("fact_timeseries (DuckDB)", 0, 1.0, "FAILED", str(e))
            print(f" [FAIL] fact_timeseries: {e}")
        finally:
            conn.close()

    def print_summary_report(self):
        """In bang tong hop kiem toan Data Governance."""
        df_report = pd.DataFrame(self.results)
        print("\n" + "=" * 85)
        print("      BAO CAO KIEM SOAT CHAT LUONG DU LIEU (DATA QUALITY AUDIT REPORT - PHAN 2)")
        print("      Sinh vien thuc hien: Nguyen Thanh Long - MSSV: 20235142")
        print("=" * 85)
        print(df_report.to_string(index=False))
        print("=" * 85)

        failed_count = sum(1 for r in self.results if r["Pandera Status"] == "FAILED")
        if failed_count == 0:
            print("\n>>> KET LUAN: DU LIEU DAT CHUAN 100% THEO BO 18 QUY TAC HOP DONG (CONTRACT PASSED)!")
            print(">>> SAN SANG BAN GIAO CHO PHAN 3 (STATIONARY) VA PHAN 5 (VAR MODEL).\n")
        else:
            print(f"\n>>> CANH BAO: Co {failed_count} tap du lieu khong dat chuan! Vui long kiem tra lai.\n")


def run_audit():
    auditor = DataQualityAuditor()
    auditor.validate_market_individual()
    auditor.validate_aligned_daily()
    auditor.validate_macro_monthly()
    auditor.validate_gold_lakehouse()
    auditor.print_summary_report()


if __name__ == "__main__":
    run_audit()