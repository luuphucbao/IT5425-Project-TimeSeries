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
        SILVER_PARTITIONED_DIR,
        GOLD_DIR,
        DUCKDB_DATABASE_PATH,
        INDICATORS,
        KEY_ECONOMIC_EVENTS,
    )
    from data_loader import DataLoader
    from ingest_raw import split_date_range
    from ingest_incremental import IncrementalIngestionPipeline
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
    SILVER_PARTITIONED_DIR = getattr(cfg, "SILVER_PARTITIONED_DIR", SILVER_DIR / "partitioned")
    GOLD_DIR = cfg.GOLD_DIR
    DUCKDB_DATABASE_PATH = cfg.DUCKDB_DATABASE_PATH
    INDICATORS = cfg.INDICATORS
    KEY_ECONOMIC_EVENTS = cfg.KEY_ECONOMIC_EVENTS

    dl = _load_module("data_loader", DE_DIR / "data_loader.py")
    DataLoader = dl.DataLoader

    ingestion = _load_module("ingest_raw", DE_DIR / "ingest_raw.py")
    split_date_range = ingestion.split_date_range

    inc = _load_module("ingest_incremental", DE_DIR / "ingest_incremental.py")
    IncrementalIngestionPipeline = inc.IncrementalIngestionPipeline


class TestDataEngineeringPipeline:
    """Bo kiem thu tu dong (Unit Tests) cho toan bo Pipeline Data Engineering."""

    def test_directory_structure(self):
        """Kiem tra cay thu muc data ton tai day du."""
        assert DATA_DIR.exists(), "Thu muc data/ khong ton tai!"
        assert BRONZE_DIR.exists(), "Thu muc data/01_bronze/ khong ton tai!"
        assert SILVER_DIR.exists(), "Thu muc data/02_silver/ khong ton tai!"
        assert GOLD_DIR.exists(), "Thu muc data/03_gold/ khong ton tai!"

    def test_vnindex_ingestion_contract(self):
        """Kiem tra VNINDEX duoc kich hoat va khoang 10 nam duoc chia dung gioi han API."""
        assert "VNINDEX" in INDICATORS
        assert INDICATORS["VNINDEX"]["source"] == "vnstock"
        assert split_date_range("2015-01-01", "2024-12-31") == [
            ("2015-01-01", "2021-12-31"),
            ("2022-01-01", "2024-12-31"),
        ]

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
        market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
        common_start = max(
            pd.read_parquet(SILVER_DIR / f"{key}_clean.parquet")["date"].min()
            for key in market_keys
        )
        assert df_daily["date"].min() >= common_start, "Phat hien backfill du lieu tu tuong lai ve dau ky!"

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

    def test_hive_partitioning(self):
        """Kiem tra kho Parquet phan vung Hive-style tang Silver."""
        assert SILVER_PARTITIONED_DIR.exists(), "Thu muc data/02_silver/partitioned khong ton tai!"
        part_files = list(SILVER_PARTITIONED_DIR.glob("*/*/*.parquet"))
        assert len(part_files) >= 80, f"So luong tap tin phan vung Parquet khong du 80, tim thay {len(part_files)}"

        # Kiem tra DuckDB doc duoc voi hive_partitioning=true
        con = duckdb.connect()
        part_glob = (SILVER_PARTITIONED_DIR / "*" / "*" / "*.parquet").as_posix()
        df_pruned = con.execute(f"""
            SELECT indicator, year, COUNT(*) AS cnt 
            FROM read_parquet('{part_glob}', hive_partitioning=true) 
            WHERE indicator = 'VNINDEX' AND year = 2024
            GROUP BY indicator, year;
        """).df()
        assert not df_pruned.empty, "Khong doc duoc du lieu Hive partition bang DuckDB!"
        assert df_pruned["year"].iloc[0] == 2024
        con.close()

    def test_asof_join_view(self):
        """Kiem tra khung nhin ASOF JOIN khong gay Look-ahead bias."""
        with DataLoader() as loader:
            df_asof = loader.get_asof_aligned()
            assert not df_asof.empty, "Khung nhin v_market_macro_asof tra ve DataFrame rong!"
            assert "full_date" in df_asof.columns
            assert "vnindex_close" in df_asof.columns
            assert "cpi_index" in df_asof.columns
            assert "fedfunds_rate" in df_asof.columns
            valid_cpi = df_asof["cpi_index"].dropna()
            assert len(valid_cpi) > 0, "Cot cpi_index bi rong sau khi ASOF JOIN!"

    def test_sql_window_functions(self):
        """Kiem tra cac dac trung ky thuat tinh toan day xuong CSDL (Pushdown)."""
        with DataLoader() as loader:
            df_feat = loader.get_technical_features("VNINDEX")
            assert not df_feat.empty, "Khung nhin v_technical_window_features tra ve rong!"
            assert "sma_20" in df_feat.columns
            assert "sma_50" in df_feat.columns
            assert "rolling_volatility_20d" in df_feat.columns
            assert "lag_1_return" in df_feat.columns
            valid_sma = df_feat["sma_20"].dropna()
            assert len(valid_sma) > 2000, "Cot sma_20 thieu gia tri tinh toan!"

    def test_zero_copy_arrow_streaming(self):
        """Kiem tra giao thuc Zero-copy IPC memory streaming qua pyarrow.Table."""
        with DataLoader() as loader:
            arrow_table = loader.query_arrow("SELECT * FROM fact_timeseries LIMIT 100;")
            import pyarrow as pa
            assert isinstance(arrow_table, pa.Table), "query_arrow khong tra ve pyarrow.Table!"
            assert arrow_table.num_rows == 100

    def test_incremental_watermarking(self):
        """Kiem tra co che truy van Watermark trong Incremental Ingestion."""
        pipeline = IncrementalIngestionPipeline()
        con = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            wm = pipeline.get_watermark(con, "VNINDEX")
            assert wm == "2024-12-31", f"Watermark cua VNINDEX khong dung, tim thay {wm}"
            wm_cpi = pipeline.get_watermark(con, "CPI")
            assert wm_cpi == "2024-12-01", f"Watermark cua CPI khong dung, tim thay {wm_cpi}"
        finally:
            con.close()


if __name__ == "__main__":
    print("=" * 65)
    print("CHAY KIEM THU TRUC TIEP: test_data_engineering.py")
    print("=" * 65)

    tester = TestDataEngineeringPipeline()
    tests = [
        ("Kiem tra cau truc thu muc data", tester.test_directory_structure),
        ("Kiem tra hop dong ingestion VNINDEX", tester.test_vnindex_ingestion_contract),
        ("Kiem tra file tho CSV (Bronze)", tester.test_bronze_files_exist_and_non_empty),
        ("Kiem tra file Parquet (Silver)", tester.test_silver_parquet_files),
        ("Kiem tra tinh toan ven lich giao dich", tester.test_calendar_alignment_integrity),
        ("Kiem tra Star Schema CSDL DuckDB (Gold)", tester.test_gold_duckdb_schema),
        ("Kiem tra SDK DataLoader", tester.test_data_loader_sdk),
        ("Kiem tra kho Hive Partitioning Parquet", tester.test_hive_partitioning),
        ("Kiem tra DuckDB ASOF JOIN view", tester.test_asof_join_view),
        ("Kiem tra SQL Window Functions pushdown", tester.test_sql_window_functions),
        ("Kiem tra Zero-copy Arrow streaming", tester.test_zero_copy_arrow_streaming),
        ("Kiem tra Incremental Ingestion Watermark", tester.test_incremental_watermarking),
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
