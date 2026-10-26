# test_data_engineering.py - unit test kiem tra tinh toan ven cua pipeline thu thap va xu ly du lieu
# Nhom 7 - IT5425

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
        VN_BLUECHIPS,
        WTI_PRICE_FLOOR,
    )
    from data_loader import DataLoader
    from ingest_incremental import IncrementalIngestionPipeline
except (ImportError, ValueError):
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
    VN_BLUECHIPS = cfg.VN_BLUECHIPS
    WTI_PRICE_FLOOR = getattr(cfg, "WTI_PRICE_FLOOR", 0.01)

    dl = _load_module("data_loader", DE_DIR / "data_loader.py")
    DataLoader = dl.DataLoader

    inc = _load_module("ingest_incremental", DE_DIR / "ingest_incremental.py")
    IncrementalIngestionPipeline = inc.IncrementalIngestionPipeline


class TestDataEngineeringPipeline:
    """Bo kiem thu tu dong (Unit Tests) cho toan bo Pipeline Data Engineering (Phan 1)."""

    def test_directory_structure(self):
        """Kiem tra cay thu muc data ton tai day du."""
        assert DATA_DIR.exists(), "Thu muc data/ khong ton tai!"
        assert BRONZE_DIR.exists(), "Thu muc data/01_bronze/ khong ton tai!"
        assert SILVER_DIR.exists(), "Thu muc data/02_silver/ khong ton tai!"
        assert GOLD_DIR.exists(), "Thu muc data/03_gold/ khong ton tai!"

    def test_bronze_files_exist_and_non_empty(self):
        """Kiem tra du 16 file CSV tho (11 chi so + 5 Bluechips) va khong bi rong."""
        for key in INDICATORS.keys():
            raw_file = BRONZE_DIR / f"{key}_raw.csv"
            assert raw_file.exists(), f"Thieu file raw CSV cho: {key}"
            assert raw_file.stat().st_size > 0, f"File raw CSV bi rong: {raw_file.name}"

        for ticker in VN_BLUECHIPS:
            bc_raw = BRONZE_DIR / f"BLUECHIP_{ticker}_raw.csv"
            assert bc_raw.exists(), f"Thieu file raw CSV cho Bluechip: {ticker}"
            assert bc_raw.stat().st_size > 0, f"File raw CSV bi rong: {bc_raw.name}"

    def test_silver_parquet_files(self):
        """Kiem tra cac file Parquet tang Silver co du va dung schema."""
        expected_parquets = [
            "VNINDEX_clean.parquet",
            "SP500_clean.parquet",
            "OIL_WTI_clean.parquet",
            "US10Y_clean.parquet",
            "DXY_clean.parquet",
            "USDVND_clean.parquet",
            "market_daily.parquet",
            "macro_monthly.parquet",
            "aligned_monthly.parquet",
            "vn_bluechips_daily.parquet",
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
        market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
        common_start = max(
            pd.read_parquet(SILVER_DIR / f"{key}_clean.parquet")["date"].min()
            for key in market_keys
        )
        assert df_daily["date"].min() >= common_start, "Phat hien backfill du lieu tu tuong lai ve dau ky (Look-ahead bias)!"

        close_cols = [c for c in df_daily.columns if c.endswith("_close")]
        assert len(close_cols) == 6, f"So luong cot close khong du 6, tim thay: {close_cols}"
        for col in close_cols:
            assert df_daily[col].isnull().sum() == 0, f"Cot {col} co gia tri NaN sau khi dong bo lich!"

        # Kiem tra co danh dau ngay giao dich thuc te cho HOSE va NYSE
        assert "is_trading_day_vn" in df_daily.columns, "Thieu cot is_trading_day_vn trong market_daily!"
        assert "is_trading_day_us" in df_daily.columns, "Thieu cot is_trading_day_us trong market_daily!"

    def test_gold_duckdb_schema(self):
        """Kiem tra CSDL DuckDB Gold co du 5 bang Star Schema va dung so luong dong."""
        assert DUCKDB_DATABASE_PATH.exists(), "CSDL DuckDB financial_macro.duckdb khong ton tai!"

        con = duckdb.connect(str(DUCKDB_DATABASE_PATH), read_only=True)
        try:
            tables = [r[0] for r in con.execute("SHOW TABLES;").fetchall()]
            assert "dim_date" in tables, "Thieu bang dim_date trong DuckDB!"
            assert "dim_indicator" in tables, "Thieu bang dim_indicator trong DuckDB!"
            assert "dim_events" in tables, "Thieu bang dim_events trong DuckDB!"
            assert "fact_timeseries" in tables, "Thieu bang fact_timeseries trong DuckDB!"
            assert "fact_vn_bluechips" in tables, "Thieu bang fact_vn_bluechips trong DuckDB!"

            dim_ind_count = con.execute("SELECT COUNT(*) FROM dim_indicator;").fetchone()[0]
            assert dim_ind_count == len(INDICATORS), f"dim_indicator co {dim_ind_count} dong, mong doi {len(INDICATORS)}"

            dim_evt_count = con.execute("SELECT COUNT(*) FROM dim_events;").fetchone()[0]
            assert dim_evt_count == len(KEY_ECONOMIC_EVENTS), f"dim_events co {dim_evt_count} dong, mong doi {len(KEY_ECONOMIC_EVENTS)}"

            fact_count = con.execute("SELECT COUNT(*) FROM fact_timeseries;").fetchone()[0]
            assert fact_count > 15000, f"fact_timeseries chi co {fact_count} dong (mong doi > 15000)"

            bc_count = con.execute("SELECT COUNT(*) FROM fact_vn_bluechips;").fetchone()[0]
            assert bc_count > 12000, f"fact_vn_bluechips chi co {bc_count} dong (mong doi > 12000)"
        finally:
            con.close()

    def test_wti_negative_price_flooring(self):
        """Kiem tra diem di biet gia dau WTI am ngay 20/04/2020 duoc cat san duong dung chuan."""
        df_wti = pd.read_parquet(SILVER_DIR / "OIL_WTI_clean.parquet")
        df_wti["date"] = pd.to_datetime(df_wti["date"])
        row = df_wti[df_wti["date"] == "2020-04-20"]
        assert not row.empty, "Khong tim thay ban ghi ngay 20/04/2020 trong OIL_WTI_clean.parquet!"
        assert row["close"].iloc[0] == WTI_PRICE_FLOOR, f"Gia WTI ngay 20/04/2020 khong duoc cat san tai {WTI_PRICE_FLOOR}"
        assert row["outlier_flag"].iloc[0] == True, "outlier_flag cua ngay 20/04/2020 khong phai la True!"
        assert not pd.isna(row["log_return"].iloc[0]), "log_return bi NaN tai ngay 20/04/2020!"

    def test_data_loader_sdk(self):
        """Kiem tra lop SDK DataLoader hoat dong chinh xac."""
        with DataLoader() as loader:
            # 1. Lay chi so kem OHLCV
            df_vn = loader.get_indicator("VNINDEX", start="2022-01-01", end="2022-12-31")
            assert not df_vn.empty, "DataLoader.get_indicator('VNINDEX') tra ve rong!"
            assert "close" in df_vn.columns, "get_indicator thieu cot 'close'"
            assert "log_return" in df_vn.columns, "get_indicator thieu cot 'log_return'"

            # 2. Lay ma tran return da dong bo
            df_ret = loader.get_aligned_returns(["VNINDEX", "SP500", "USDVND"], freq="D")
            assert not df_ret.empty, "DataLoader.get_aligned_returns('D') tra ve rong!"
            assert "VNINDEX_log_return" in df_ret.columns
            assert "USDVND_log_return" in df_ret.columns

            # 3. Lay ma tran return co loc ngay giao dich HOSE (loai bo return 0.0 nghi Tet)
            df_ret_vn = loader.get_aligned_returns(["VNINDEX", "SP500"], freq="D", only_vn_trading_days=True)
            assert not df_ret_vn.empty
            assert len(df_ret_vn) < len(df_ret)

            # 4. Lay ma tran thang phuc vu VAR
            df_var = loader.get_aligned_returns(freq="M")
            assert not df_var.empty, "DataLoader.get_aligned_returns('M') tra ve rong!"
            assert "cpi" in df_var.columns
            assert "fedfunds" in df_var.columns

            # 5. Chay query tuy bien
            df_q = loader.query("SELECT COUNT(*) AS total FROM fact_timeseries;")
            assert df_q["total"].iloc[0] > 15000

            # 6. Lay chuoi phan ra va ket qua Chow test
            df_decomp = loader.get_decomposition_series("VNINDEX")
            assert not df_decomp.empty, "DataLoader.get_decomposition_series('VNINDEX') tra ve rong!"
            assert "seasonally_adjusted" in df_decomp.columns
            df_chow = loader.get_chow_test_results("VNINDEX")
            assert not df_chow.empty, "DataLoader.get_chow_test_results('VNINDEX') tra ve rong!"

    def test_bluechips_table_and_sdk(self):
        """Kiem tra bang fact_vn_bluechips va cac phuong thuc SDK cho co phieu Bluechips."""
        with DataLoader() as loader:
            df_bc = loader.get_bluechips(["VCB", "FPT", "HPG", "VIC", "MWG"])
            assert not df_bc.empty, "DataLoader.get_bluechips() tra ve DataFrame rong!"
            assert "ticker" in df_bc.columns
            assert "sector_name" in df_bc.columns
            assert "close" in df_bc.columns
            assert "volume" in df_bc.columns
            found_tickers = set(df_bc["ticker"].unique())
            assert found_tickers == set(VN_BLUECHIPS), f"Thieu ma co phieu Bluechips: {found_tickers}"

            df_sec = loader.get_sector_relative_strength(["VCB", "FPT"])
            assert not df_sec.empty, "DataLoader.get_sector_relative_strength() tra ve rong!"
            assert "normalized_score_100" in df_sec.columns
            assert "excess_return_vs_vnindex" in df_sec.columns

    def test_hive_partitioning(self):
        """Kiem tra kho Parquet phan vung Hive-style tang Silver (11 chi so x 10 nam)."""
        assert SILVER_PARTITIONED_DIR.exists(), "Thu muc data/02_silver/partitioned khong ton tai!"
        part_files = list(SILVER_PARTITIONED_DIR.glob("*/*/*.parquet"))
        assert len(part_files) >= 110, f"So luong tap tin phan vung Parquet khong du 110, tim thay {len(part_files)}"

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
            assert "usdvnd_close" in df_asof.columns
            assert "cpi_index" in df_asof.columns
            assert "fedfunds_rate" in df_asof.columns
            assert "vn_cpi_index" in df_asof.columns
            assert "vn_rate" in df_asof.columns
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
            wm_vcb = pipeline.get_bluechip_watermark(con, "VCB")
            assert wm_vcb == "2024-12-30", f"Watermark cua VCB khong dung, tim thay {wm_vcb}"
        finally:
            con.close()


if __name__ == "__main__":
    print("=" * 65)
    print("CHAY KIEM THU TRUC TIEP: test_data_engineering.py")
    print("=" * 65)

    tester = TestDataEngineeringPipeline()
    tests = [
        ("Kiem tra cau truc thu muc data", tester.test_directory_structure),
        ("Kiem tra 16 file tho CSV (Bronze)", tester.test_bronze_files_exist_and_non_empty),
        ("Kiem tra file Parquet (Silver)", tester.test_silver_parquet_files),
        ("Kiem tra tinh toan ven lich giao dich", tester.test_calendar_alignment_integrity),
        ("Kiem tra Star Schema CSDL DuckDB (Gold)", tester.test_gold_duckdb_schema),
        ("Kiem tra cat san WTI ngay 20/04/2020", tester.test_wti_negative_price_flooring),
        ("Kiem tra SDK DataLoader", tester.test_data_loader_sdk),
        ("Kiem tra bang Bluechips va SDK", tester.test_bluechips_table_and_sdk),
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
