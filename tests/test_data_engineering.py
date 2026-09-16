# test_data_engineering.py - unit test kiem tra tinh toan ven cua pipeline thu thap va xu ly du lieu
# Nhom 8 - IT5425

import sys
import importlib.util
from pathlib import Path
import pandas as pd
import duckdb

# 1. Them duong dan goc cua project va module 01_data_engineering vao sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
if str(DE_DIR) not in sys.path:
    sys.path.insert(0, str(DE_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 2. Import an toan tu config va data_loader
try:
    from config import (
        DATA_DIR,
        BRONZE_DIR,
        SILVER_DIR,
        GOLD_DIR,
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        KEY_ECONOMIC_EVENTS,
    )
    from data_loader import DataLoader
except (ImportError, ValueError):
    # Du phong nap dong neu IDE/Pylance chua nhan extraPaths
    def _load_module(name, filepath):
        spec = importlib.util.spec_from_file_location(name, str(filepath))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    cfg = _load_module("config", DE_DIR / "config.py")
    DATA_DIR = cfg.DATA_DIR
    BRONZE_DIR = cfg.BRONZE_DIR
    SILVER_DIR = cfg.SILVER_DIR
    GOLD_DIR = cfg.GOLD_DIR
    DUCKDB_DATABASE_PATH = cfg.DUCKDB_DATABASE_PATH
    INDICATORS = cfg.INDICATORS
    KEY_ECONOMIC_EVENTS = cfg.KEY_ECONOMIC_EVENTS

    dl = _load_module("data_loader", DE_DIR / "data_loader.py")
    DataLoader = dl.DataLoader


class TestDataEngineeringPipeline:
    """Bo kiem thu tu dong (Unit Tests) cho toan bo Pipeline Data Engineering."""

    def test_directory_structure(self):
        """Kiem tra cay thu muc data ton tai day du."""
        assert DATA_DIR.exists(), "Thu muc data/ khong ton tai!"
        assert BRONZE_DIR.exists(), "Thu muc data/01_bronze/ khong ton tai!"
        assert SILVER_DIR.exists(), "Thu muc data/02_silver/ khong ton tai!"
        assert GOLD_DIR.exists(), "Thu muc data/03_gold/ khong ton tai!"

    def test_bronze_files_exist_and_non_empty(self):
        """Kiem tra cac file CSV tho da tai ve du va khong bi rong."""
        for key in INDICATORS.keys():
            raw_file = BRONZE_DIR / f"{key}_raw.csv"
            assert raw_file.exists(), f"Thieu file raw CSV cho: {key}"
            assert raw_file.stat().st_size > 0, f"File raw CSV bi rong: {raw_file.name}"

    def test_silver_parquet_files(self):
        """Kiem tra cac file Parquet tang Silver co du va dung schema."""
        expected_parquets = [
            "VNINDEX_clean.parquet",
            "SP500_clean.parquet",
            "OIL_WTI_clean.parquet",
            "US10Y_clean.parquet",
            "DXY_clean.parquet",
            "market_daily.parquet",
            "macro_monthly.parquet",
            "aligned_monthly.parquet",
        ]
        for fname in expected_parquets:
            pq_file = SILVER_DIR / fname
            assert pq_file.exists(), f"Thieu file Parquet: {fname}"
            df = pd.read_parquet(pq_file)
            assert len(df) > 0, f"File Parquet bi rong: {fname}"
            assert "date" in df.columns, f"File {fname} thieu cot 'date'"

    def test_calendar_alignment_integrity(self):
        """Kiem tra bang dong bo lich giao dich market_daily.parquet."""
        df_daily = pd.read_parquet(SILVER_DIR / "market_daily.parquet")
        # Khong duoc co gia tri null/NaN o cac cot close do da ffill
        close_cols = [c for c in df_daily.columns if c.endswith("_close")]
        assert len(close_cols) == 5, f"So luong cot close khong du 5, tim thay: {close_cols}"
        for col in close_cols:
            assert df_daily[col].isnull().sum() == 0, f"Cot {col} co gia tri NaN sau khi dong bo lich!"

    def test_gold_duckdb_schema(self):
        """Kiem tra CSDL DuckDB Gold co du 4 bang Star Schema va dung so luong dong."""
        assert DUCKDB_DATABASE_PATH.exists(), "CSDL DuckDB financial_macro.duckdb khong ton tai!"

        con = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            tables = [r[0] for r in con.execute("SHOW TABLES;").fetchall()]
            assert "dim_date" in tables, "Thieu bang dim_date trong DuckDB!"
            assert "dim_indicator" in tables, "Thieu bang dim_indicator trong DuckDB!"
            assert "dim_events" in tables, "Thieu bang dim_events trong DuckDB!"
            assert "fact_timeseries" in tables, "Thieu bang fact_timeseries trong DuckDB!"

            # Kiem tra so luong ban ghi hop ly
            dim_ind_count = con.execute("SELECT COUNT(*) FROM dim_indicator;").fetchone()[0]
            assert dim_ind_count == len(INDICATORS), f"dim_indicator co {dim_ind_count} dong, mong doi {len(INDICATORS)}"

            dim_evt_count = con.execute("SELECT COUNT(*) FROM dim_events;").fetchone()[0]
            assert dim_evt_count == len(KEY_ECONOMIC_EVENTS), f"dim_events co {dim_evt_count} dong, mong doi {len(KEY_ECONOMIC_EVENTS)}"

            fact_count = con.execute("SELECT COUNT(*) FROM fact_timeseries;").fetchone()[0]
            assert fact_count > 10000, f"fact_timeseries chi co {fact_count} dong (mong doi > 10000)"
        finally:
            con.close()

    def test_data_loader_sdk(self):
        """Kiem tra lop SDK DataLoader hoat dong chinh xac."""
        with DataLoader() as loader:
            # 1. Lay chi so kem OHLCV
            df_vn = loader.get_indicator("VNINDEX", start="2022-01-01", end="2022-12-31")
            assert not df_vn.empty, "DataLoader.get_indicator('VNINDEX') tra ve rong!"
            assert "close" in df_vn.columns, "get_indicator thieu cot 'close'"
            assert "log_return" in df_vn.columns, "get_indicator thieu cot 'log_return'"

            # 2. Lay ma tran return da dong bo
            df_ret = loader.get_aligned_returns(["VNINDEX", "SP500"], freq="D")
            assert not df_ret.empty, "DataLoader.get_aligned_returns('D') tra ve rong!"
            assert "VNINDEX_log_return" in df_ret.columns

            # 3. Lay ma tran thang phuc vu VAR
            df_var = loader.get_aligned_returns(freq="M")
            assert not df_var.empty, "DataLoader.get_aligned_returns('M') tra ve rong!"
            assert "cpi" in df_var.columns
            assert "fedfunds" in df_var.columns

            # 4. Chay query tuy bien
            df_q = loader.query("SELECT COUNT(*) AS total FROM fact_timeseries;")
            assert df_q["total"].iloc[0] > 10000


if __name__ == "__main__":
    print("=" * 65)
    print("CHAY KIEM THU TRUC TIEP: test_data_engineering.py")
    print("=" * 65)

    tester = TestDataEngineeringPipeline()
    tests = [
        ("Kiem tra cau truc thu muc data", tester.test_directory_structure),
        ("Kiem tra file tho CSV (Bronze)", tester.test_bronze_files_exist_and_non_empty),
        ("Kiem tra file Parquet (Silver)", tester.test_silver_parquet_files),
        ("Kiem tra tinh toan ven lich giao dich", tester.test_calendar_alignment_integrity),
        ("Kiem tra Star Schema CSDL DuckDB (Gold)", tester.test_gold_duckdb_schema),
        ("Kiem tra SDK DataLoader", tester.test_data_loader_sdk),
    ]

    passed = 0
    for name, test_fn in tests:
        try:
            test_fn()
            print(f"  [PASS] {name}")
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {name}: {e}")

    print("=" * 65)
    print(f"KET QUA: {passed}/{len(tests)} tests passed!")
    print("=" * 65)
