# quality_check.py - Script thuc thi kiem tra chat luong du lieu tu dong (Data Quality Audit Engine)
# Nhom 8 - IT5425 | Thanh vien 2: Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import sys
from pathlib import Path
import pandas as pd
import duckdb
import pandera as pa

# Thiet lap duong dan import
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))
if str(DE_DIR) not in sys.path:
    sys.path.insert(0, str(DE_DIR))

from schemas import (
    MarketSeriesCleanSchema,
    AlignedMarketDailySchema,
    MacroMonthlySchema,
    FactTimeseriesSchema,
)

try:
    from config import SILVER_DIR, DUCKDB_DATABASE_PATH, INDICATORS
except (ImportError, ValueError):
    SILVER_DIR = PROJECT_ROOT / "data" / "02_silver"
    DUCKDB_DATABASE_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
    INDICATORS = {}


class DataQualityAuditor:
    """
    Bo kiem toan chat luong du lieu tu dong su dung Pandera Schema Contracts.
    Kiem tra toan dien 8 chuoi so lieu o tang Silver va bang Fact o tang Gold.
    """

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
        """
        Kiem tra 5 chuoi tai chinh rieng le tai data/02_silver/{key}_clean.parquet
        Doi chieu: Rule 1, 2, 3, 4, 6, 7, 8, 12, 13, 14, 17
        """
        market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
        print("\n" + "=" * 70)
        print("[1/4] KIEM TRA 5 CHUOI TAI CHINH RIENG LE (SILVER LAYER)")
        print("=" * 70)

        for key in market_keys:
            file_path = self.silver_dir / f"{key}_clean.parquet"
            if not file_path.exists():
                self.log_result(f"{key}_clean.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
                print(f" [FAIL] Khong tim thay tệp: {file_path.name}")
                continue

            df = pd.read_parquet(file_path)
            null_count = df["close"].isnull().sum()
            null_rate = null_count / len(df) if len(df) > 0 else 1.0

            try:
                MarketSeriesCleanSchema.validate(df, lazy=True)
                msg = f"Hop le 100% | Gia min: {df['close'].min():.2f} - max: {df['close'].max():.2f}"
                self.log_result(f"{key}_clean.parquet", len(df), null_rate, "PASSED", msg)
                print(f" [PASS] {key:10}: {len(df):5d} dong | Null rate: {null_rate:.2%} | Min: {df['close'].min():8.2f} | Max: {df['close'].max():8.2f}")
            except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
                failure_cases = getattr(err, "failure_cases", None)
                count = len(failure_cases) if failure_cases is not None else 1
                err_msg = f"Vi pham {count} quy tac schema"
                self.log_result(f"{key}_clean.parquet", len(df), null_rate, "FAILED", err_msg)
                print(f" [FAIL] {key:10}: Vi pham schema -> {err_msg}")

    def validate_aligned_daily(self):
        """
        Kiem tra tep market_daily.parquet da dong bo lich giao dich bang forward-fill
        Doi chieu: Rule 9, 15, 16 (Null rate sau ffill phai bang 0%)
        """
        print("\n" + "=" * 70)
        print("[2/4] KIEM TRA TEP DONG BO LICH GIAO DICH (market_daily.parquet)")
        print("=" * 70)

        file_path = self.silver_dir / "market_daily.parquet"
        if not file_path.exists():
            self.log_result("market_daily.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
            print(f" [FAIL] Khong tim thay {file_path.name}")
            return

        df = pd.read_parquet(file_path)
        close_cols = [c for c in df.columns if c.endswith("_close")]
        total_cells = len(df) * len(close_cols)
        null_cells = df[close_cols].isnull().sum().sum()
        null_rate = null_cells / total_cells if total_cells > 0 else 1.0

        try:
            AlignedMarketDailySchema.validate(df, lazy=True)
            max_gap = df["date"].diff().dt.days.max()
            msg = f"Dong bo {len(close_cols)} chi so | Max gap: {max_gap:.0f} ngay"
            self.log_result("market_daily.parquet", len(df), null_rate, "PASSED", msg)
            print(f" [PASS] market_daily.parquet: {len(df):5d} ngay giao dich hop nhat | Null rate: {null_rate:.2%} | Max gap: {max_gap:.0f} ngay")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("market_daily.parquet", len(df), null_rate, "FAILED", "Loi rang buoc lich")
            print(f" [FAIL] market_daily.parquet: {err}")

    def validate_macro_monthly(self):
        """
        Kiem tra du lieu vi mo FRED (macro_monthly.parquet)
        Doi chieu: Rule 10, 11 (Chi so CPI, INDPRO, FEDFUNDS va Lam phat YoY)
        """
        print("\n" + "=" * 70)
        print("[3/4] KIEM TRA DU LIEU VI MO HANG THANG (macro_monthly.parquet)")
        print("=" * 70)

        file_path = self.silver_dir / "macro_monthly.parquet"
        if not file_path.exists():
            self.log_result("macro_monthly.parquet", 0, 1.0, "FAILED", "Tep khong ton tai")
            print(f" [FAIL] Khong tim thay {file_path.name}")
            return

        df = pd.read_parquet(file_path)
        # Kiem tra null tren cac cot chi so goc (cpi, fedfunds, indpro)
        core_cols = ["cpi", "fedfunds", "indpro"]
        null_count = df[core_cols].isnull().sum().sum()
        null_rate = null_count / (len(df) * len(core_cols))

        try:
            MacroMonthlySchema.validate(df, lazy=True)
            min_date = df["date"].min().strftime("%Y-%m")
            max_date = df["date"].max().strftime("%Y-%m")
            msg = f"Tu {min_date} den {max_date} | Day du 120 thang quan sat"
            self.log_result("macro_monthly.parquet", len(df), null_rate, "PASSED", msg)
            print(f" [PASS] macro_monthly.parquet: {len(df):5d} thang quan sat | Core null rate: {null_rate:.2%} ({min_date} -> {max_date})")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("macro_monthly.parquet", len(df), null_rate, "FAILED", "Loi chi so vi mo")
            print(f" [FAIL] macro_monthly.parquet: {err}")

    def validate_gold_lakehouse(self):
        """
        Kiem tra toan ven bang Fact trung tam tren CSDL DuckDB Gold
        Doi chieu: Rule 5, 18 (Khoa ngoai va Star Schema Integrity)
        """
        print("\n" + "=" * 70)
        print("[4/4] KIEM TRA DU LIEU HO DUCKDB GOLD (fact_timeseries)")
        print("=" * 70)

        if not self.duckdb_path.exists():
            self.log_result("fact_timeseries (DuckDB)", 0, 1.0, "FAILED", "Database khong ton tai")
            print(f" [FAIL] Khong tim thay database: {self.duckdb_path.name}")
            return

        conn = duckdb.connect(str(self.duckdb_path), read_only=True)
        try:
            df_fact = conn.execute("SELECT * FROM fact_timeseries").fetchdf()
            null_count = df_fact["raw_value"].isnull().sum()
            null_rate = null_count / len(df_fact) if len(df_fact) > 0 else 1.0

            FactTimeseriesSchema.validate(df_fact, lazy=True)

            indicators_in_fact = set(df_fact["indicator_key"].unique())
            msg = f"Toan ven Star Schema ({len(indicators_in_fact)} chi so) | {len(df_fact):,} ban ghi"
            self.log_result("fact_timeseries (DuckDB)", len(df_fact), null_rate, "PASSED", msg)
            print(f" [PASS] fact_timeseries: {len(df_fact):5d} ban ghi | 100% dat tieu chuan khoa chinh/ngoai Star Schema")
        except (pa.errors.SchemaErrors, pa.errors.SchemaError) as err:
            self.log_result("fact_timeseries (DuckDB)", len(df_fact), null_rate, "FAILED", "Loi rang buoc bang Fact")
            print(f" [FAIL] fact_timeseries: {err}")
        except Exception as e:
            self.log_result("fact_timeseries (DuckDB)", 0, 1.0, "FAILED", str(e))
            print(f" [FAIL] fact_timeseries: {e}")
        finally:
            conn.close()

    def print_summary_report(self):
        """
        In bang tong hop kiem toan Data Governance (Data Quality Audit Report)
        """
        df_report = pd.DataFrame(self.results)
        print("\n" + "=" * 90)
        print("      BAO CAO KIEM SOAT CHAT LUONG DU LIEU (DATA QUALITY AUDIT REPORT - PHAN 2)")
        print("      Sinh vien thuc hien: Nguyen Thanh Long - MSSV: 20235142")
        print("=" * 90)
        print(df_report.to_string(index=False))
        print("=" * 90)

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