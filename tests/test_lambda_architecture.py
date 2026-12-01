# test_lambda_architecture.py - Bo kiem thu tu dong cho Kien truc Lambda (Batch, Speed & Serving)
# Nhom 7 - IT5425: Quan tri du lieu va Truc quan hoa

import os
import shutil
import tempfile
import sys
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
P01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

for p in [str(P01_DIR), str(P05_DIR), str(P08_DIR), str(PROJECT_ROOT)]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Clear any foreign constants from sys.modules
if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
    del sys.modules["constants"]

import importlib.util

def _import_from_path(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

p01_mod = _import_from_path("ingest_incremental_p01", P01_DIR / "ingest_incremental.py")
IncrementalIngestionPipeline = p01_mod.IncrementalIngestionPipeline
REPLAY_BUFFER_PATH = p01_mod.REPLAY_BUFFER_PATH
generate_stream_replay_buffer = p01_mod.generate_stream_replay_buffer

p08_data = _import_from_path("data_backend_p08", P08_DIR / "data_backend.py")
DashboardBackend = p08_data.DashboardBackend

p07_sim = _import_from_path("scenario_sim_p07", P07_DIR / "scenario_simulator.py")
get_recent_speed_shocks = p07_sim.get_recent_speed_shocks


@pytest.fixture(scope="session")
def baseline_db_path() -> Path:
    p = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
    assert p.exists(), f"Tệp CSDL chuẩn không tồn tại: {p}"
    return p


@pytest.fixture
def temp_live_db(baseline_db_path) -> Path:
    """Tạo một bản sao CSDL tạm thời cho Speed Layer để kiểm thử độc lập."""
    tmp_dir = Path(tempfile.mkdtemp())
    tmp_db = tmp_dir / "financial_macro_temp.duckdb"
    shutil.copy2(str(baseline_db_path), str(tmp_db))
    yield tmp_db
    try:
        shutil.rmtree(str(tmp_dir), ignore_errors=True)
    except Exception:
        pass


class TestLambdaArchitecture:
    """Bộ kiểm thử tính toàn vẹn và vận hành của Kiến trúc Lambda."""

    def test_immutable_baseline_duckdb_preserved(self, baseline_db_path):
        """Đảm bảo CSDL chuẩn 2015-2024 không bị ghi đè hay thay đổi ngày chốt kỳ."""
        con = duckdb.connect(str(baseline_db_path), read_only=True)
        try:
            max_d = con.execute("SELECT MAX(full_date) FROM dim_date").fetchone()[0]
            assert str(max_d) == "2024-12-31", f"Ngày lớn nhất của dim_date phải là 2024-12-31, hiện tại: {max_d}"

            max_fact = con.execute("""
                SELECT MAX(d.full_date) FROM fact_timeseries f
                JOIN dim_date d ON f.date_key = d.date_key
            """).fetchone()[0]
            assert str(max_fact) == "2024-12-31", f"Ngày lớn nhất của fact_timeseries phải là 2024-12-31, hiện tại: {max_fact}"
        finally:
            con.close()

    def test_stream_replay_buffer_validity(self):
        """Kiểm tra tệp buffer phát lại 2025-2026 có đầy đủ 11 tài sản và không rỗng."""
        if not REPLAY_BUFFER_PATH.exists():
            generate_stream_replay_buffer(REPLAY_BUFFER_PATH)

        assert REPLAY_BUFFER_PATH.exists()
        df = pd.read_parquet(REPLAY_BUFFER_PATH)
        assert len(df) > 1000
        assert "date" in df.columns and "symbol" in df.columns and "close" in df.columns
        symbols = set(df["symbol"].unique())
        for exp in ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND", "VCB", "FPT", "HPG", "VIC", "MWG"]:
            assert exp in symbols, f"Thiếu mã {exp} trong stream replay buffer"

        # Kiểm tra ngày kéo dài sang 2026
        max_date = pd.to_datetime(df["date"]).max()
        assert max_date.year == 2026

    def test_incremental_step_advances_watermark_and_computes_returns(self, temp_live_db):
        """Kiểm tra Speed Layer đẩy Watermark tiến lên và tính daily_return, log_return đầy đủ."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        con = duckdb.connect(str(temp_live_db), read_only=True)
        init_wm = pipeline.get_watermark(con, "VNINDEX")
        con.close()
        assert str(init_wm) == "2024-12-31"

        res = pipeline.step_streaming_replay(n_sessions=5, target_db_path=temp_live_db)
        assert res["status"] == "SUCCESS"
        assert res["sessions_added"] == 5
        assert res["watermark"] > "2024-12-31"

        con2 = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            df_new = con2.execute("""
                SELECT f.raw_value, f.daily_return, f.log_return 
                FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
                WHERE f.indicator_key = 'VNINDEX' AND d.full_date > DATE '2024-12-31'
            """).df()
            assert len(df_new) == 5
            # Không được có giá trị null hoặc nan ở return
            assert not df_new["daily_return"].isna().any()
            assert not df_new["log_return"].isna().any()
            assert np.all(np.isfinite(df_new["log_return"]))
        finally:
            con2.close()

    def test_bluechip_incremental_insertion(self, temp_live_db):
        """Kiểm tra việc nạp dữ liệu tăng dần cho cổ phiếu Bluechip (FPT, VCB...)."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        res = pipeline.step_streaming_replay(n_sessions=5, target_db_path=temp_live_db)
        assert res["bluechips_inserted"] >= 25  # 5 ma x 5 phien

        con = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            df_bc = con.execute("""
                SELECT b.ticker, b.sector_name, b.close, b.daily_return, b.log_return
                FROM fact_vn_bluechips b JOIN dim_date d ON b.date_key = d.date_key
                WHERE d.full_date > DATE '2024-12-31' AND b.ticker = 'FPT'
            """).df()
            assert len(df_bc) == 5
            assert not df_bc["close"].isna().any()
            assert not df_bc["log_return"].isna().any()
            assert df_bc["sector_name"].iloc[0] == "Technology"
        finally:
            con.close()

    def test_lambda_status_summary_reporting(self, temp_live_db):
        """Kiểm tra hàm get_lambda_status_summary theo dõi chính xác delta sessions."""
        backend = DashboardBackend(db_path=temp_live_db)
        status_init = backend.get_lambda_status_summary()
        assert status_init["batch_watermark"] <= "2024-12-31"

        # Bơm 10 phiên
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        pipeline.step_streaming_replay(n_sessions=10, target_db_path=temp_live_db)

        status_after = backend.get_lambda_status_summary()
        assert status_after["speed_watermark"] > "2024-12-31"
        assert status_after["pending_delta_sessions"] >= 10
        assert status_after["total_delta_records"] >= 50

    def test_speed_layer_drift_detection(self, temp_live_db):
        """Kiểm tra hệ thống phát hiện chính xác cú sốc FPT khi nạp dữ liệu 2025-2026."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        # Bơm nhiều phiên sang 2026 để kích hoạt cú sốc FPT
        pipeline.step_streaming_replay(n_sessions=350, target_db_path=temp_live_db)

        backend = DashboardBackend(db_path=temp_live_db)
        alerts = backend.compute_speed_layer_drift()
        assert isinstance(alerts, list)
        # Kiểm tra xem có cảnh báo cho FPT hoặc Market Volatility
        symbols_alerted = [a["symbol"] for a in alerts]
        assert "FPT" in symbols_alerted or "VNINDEX" in symbols_alerted

    def test_batch_retraining_reconciliation(self, temp_live_db):
        """Kiểm tra chu trình Batch Retraining cập nhật bảng fact_var_forecast trên DB live."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        pipeline.step_streaming_replay(n_sessions=30, target_db_path=temp_live_db)

        from run_pipeline import run_model
        res = run_model("daily_market", write=True, figures=False, db_path=temp_live_db)
        assert "summary" in res
        assert res["summary"]["is_stable"] is True

        con = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            # Kiểm tra origin_date được cập nhật
            max_origin = con.execute("SELECT MAX(origin_date) FROM fact_var_forecast WHERE model_key = 'daily_market'").fetchone()[0]
            assert str(max_origin) > "2024-12-30", f"Origin date phải tiến lên sau retrain: {max_origin}"
        finally:
            con.close()

    def test_recent_speed_shocks_helper(self, temp_live_db):
        """Kiểm tra hàm get_recent_speed_shocks trích xuất được biến động thực tế."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        pipeline.step_streaming_replay(n_sessions=35, target_db_path=temp_live_db)

        shocks = get_recent_speed_shocks(db_path=temp_live_db)
        assert isinstance(shocks, dict)
        assert "USDVND" in shocks or "OIL_WTI" in shocks or "SP500" in shocks

    def test_market_timezone_awareness(self):
        """Kiểm tra tách biệt múi giờ VN (Asia/Ho_Chi_Minh) và Mỹ (America/New_York) cho watermark."""
        from datetime import datetime, timezone
        get_market_today = p01_mod.get_market_today
        normalize_market_timestamp = p01_mod.normalize_market_timestamp

        # 2026-11-24 01:30 UTC == 2026-11-24 08:30 VN (+07:00) == 2026-11-23 20:30 NY (-05:00)
        now_utc = datetime(2026, 11, 24, 1, 30, tzinfo=timezone.utc)
        assert get_market_today("VNINDEX", now_utc=now_utc) == pd.Timestamp("2026-11-24")
        assert get_market_today("FPT", now_utc=now_utc) == pd.Timestamp("2026-11-24")
        assert get_market_today("SP500", now_utc=now_utc) == pd.Timestamp("2026-11-23")
        assert get_market_today("OIL_WTI", now_utc=now_utc) == pd.Timestamp("2026-11-23")

        # Chốt phiên Mỹ 16:00 EST (= 21:00 UTC) ngày 23/11 phải giữ nguyên ngày 23/11 thay vì nhảy sang 24/11
        us_close_utc = pd.Timestamp("2026-11-23 21:00:00+00:00")
        assert normalize_market_timestamp(us_close_utc, "SP500") == pd.Timestamp("2026-11-23")

    def test_sync_online_delta_per_symbol_timezone_catchup(self, monkeypatch, tmp_path):
        """Kiểm tra SP500 trễ 1 ngày vẫn được đồng bộ bù khi VNINDEX đã tiến sang ngày hôm sau."""
        from datetime import datetime, timezone
        import types

        buf_path = tmp_path / "replay_buf.parquet"
        df_init = pd.DataFrame([
            {"date": pd.Timestamp("2026-11-24"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1700.0, "high": 1705.0, "low": 1695.0, "close": 1702.0, "volume": 100},
            {"date": pd.Timestamp("2026-11-20"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 6900.0, "high": 6920.0, "low": 6890.0, "close": 6910.0, "volume": 200},
        ])
        df_init.to_parquet(buf_path, index=False)

        class _FakeQuote:
            def __init__(self, symbol, source="VCI"):
                self.symbol = symbol
            def history(self, start, end):
                return pd.DataFrame()

        class _FakeTicker:
            def __init__(self, ticker):
                self.ticker = ticker
            def history(self, start, end):
                if self.ticker == "^GSPC" and start <= "2026-11-23" and end >= "2026-11-24":
                    idx = pd.DatetimeIndex([pd.Timestamp("2026-11-23 00:00:00-05:00")])
                    return pd.DataFrame(
                        {"Open": [6920.0], "High": [6950.0], "Low": [6910.0], "Close": [6945.0], "Volume": [300]},
                        index=idx,
                    )
                return pd.DataFrame()

        monkeypatch.setitem(sys.modules, "vnstock", types.SimpleNamespace(Quote=_FakeQuote))
        monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=_FakeTicker))

        pipeline = IncrementalIngestionPipeline()
        # 2026-11-24 08:30 VN / 2026-11-23 20:30 NY
        now_utc = datetime(2026, 11, 24, 1, 30, tzinfo=timezone.utc)
        added = pipeline.sync_online_delta_to_replay_buffer(replay_buffer_path=buf_path, now_utc=now_utc)
        assert added >= 1

        df_after = pd.read_parquet(buf_path)
        sp_dates = pd.to_datetime(df_after[df_after["symbol"] == "SP500"]["date"])
        assert pd.Timestamp("2026-11-23") in set(sp_dates)

    def test_step_streaming_replay_catches_up_lagged_us_asset(self, temp_live_db, tmp_path):
        """Kiểm tra step_streaming_replay vẫn nạp bù cho SP500 khi VNINDEX đã ở mốc ngày mới hơn."""
        buf_path = tmp_path / "replay_buf_lag.parquet"
        df_buf = pd.DataFrame([
            {"date": pd.Timestamp("2025-01-02"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1265.0, "high": 1272.0, "low": 1264.0, "close": 1270.0, "volume": 100},
            {"date": pd.Timestamp("2025-01-03"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1270.0, "high": 1275.0, "low": 1268.0, "close": 1273.0, "volume": 110},
            {"date": pd.Timestamp("2025-01-02"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5880.0, "high": 5900.0, "low": 5870.0, "close": 5890.0, "volume": 200},
        ])
        df_buf.to_parquet(buf_path, index=False)

        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        # Bước 1: buffer mới chỉ có VNINDEX 01-02 & 01-03, SP500 mới có 01-02 -> VNINDEX tiến lên 2025-01-03, SP500 dừng ở 2025-01-02
        res1 = pipeline.step_streaming_replay(n_sessions=None, target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res1["status"] == "SUCCESS"

        con = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            assert pipeline.get_watermark(con, "VNINDEX") == "2025-01-03"
            assert pipeline.get_watermark(con, "SP500") == "2025-01-02"
        finally:
            con.close()

        # Bước 2: Sau phiên Mỹ, buffer nhận thêm SP500 ngày 2025-01-03 (VNINDEX không có phiên mới)
        df_buf2 = pd.concat([
            df_buf,
            pd.DataFrame([{"date": pd.Timestamp("2025-01-03"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5890.0, "high": 5915.0, "low": 5885.0, "close": 5910.0, "volume": 210}]),
        ], ignore_index=True)
        df_buf2.to_parquet(buf_path, index=False)

        res2 = pipeline.step_streaming_replay(n_sessions=None, target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res2["status"] == "SUCCESS"
        assert res2["indicators_inserted"] >= 1

        con2 = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            assert pipeline.get_watermark(con2, "SP500") == "2025-01-03"
        finally:
            con2.close()

    def test_step_streaming_replay_reverts_non_vn_assets_past_target_date(self, temp_live_db, tmp_path):
        """Kiểm tra tua về target_date vẫn xóa SP500 vượt mốc dù VNINDEX đã dừng ở đúng target_date (VN nghỉ lễ)."""
        buf_path = tmp_path / "replay_buf_holiday_revert.parquet"
        df_buf = pd.DataFrame([
            {"date": pd.Timestamp("2025-01-02"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1265.0, "high": 1272.0, "low": 1264.0, "close": 1270.0, "volume": 100},
            {"date": pd.Timestamp("2025-01-02"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5880.0, "high": 5900.0, "low": 5870.0, "close": 5890.0, "volume": 200},
            # Ngày 2025-01-03 chỉ có SP500 (giả lập VN nghỉ lễ, Mỹ vẫn mở cửa)
            {"date": pd.Timestamp("2025-01-03"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5890.0, "high": 5915.0, "low": 5885.0, "close": 5910.0, "volume": 210},
        ])
        df_buf.to_parquet(buf_path, index=False)

        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        # Nạp tới 2025-01-03 -> VNINDEX=2025-01-02, SP500=2025-01-03
        res_fwd = pipeline.step_streaming_replay(target_date="2025-01-03", target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res_fwd["status"] == "SUCCESS"

        con = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            assert pipeline.get_watermark(con, "VNINDEX") == "2025-01-02"
            assert pipeline.get_watermark(con, "SP500") == "2025-01-03"
        finally:
            con.close()

        # Tua về 2025-01-02 -> phải thu hồi cả SP500 từ 2025-01-03 về 2025-01-02
        res_rev = pipeline.step_streaming_replay(target_date="2025-01-02", target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res_rev["status"] == "SUCCESS"
        assert res_rev.get("sessions_reverted") is True

        con2 = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            assert pipeline.get_watermark(con2, "VNINDEX") == "2025-01-02"
            assert pipeline.get_watermark(con2, "SP500") == "2025-01-02"
        finally:
            con2.close()

    def test_step_streaming_replay_target_datetime_market_close_cutoffs(self, temp_live_db, tmp_path):
        """Kiểm tra nạp vi sai theo mốc ngày + giờ VN (UTC+7) tách đúng giờ chốt phiên VN (15:00) và Mỹ (04:00 sáng hôm sau mùa đông)."""
        get_market_eod_cutoff_date = p01_mod.get_market_eod_cutoff_date

        # Kiểm tra cutoff tại các khung giờ VN (mùa đông EST = UTC-5, lệch 12 tiếng)
        # 1) 2025-01-03 01:00 VN -> VN chưa đóng phiên 03/01 (<= 02/01), Mỹ mới 13:00 ngày 02/01 nên phiên Mỹ 02/01 chưa đóng (<= 01/01)
        assert get_market_eod_cutoff_date("VNINDEX", "2025-01-03 01:00") == pd.Timestamp("2025-01-02")
        assert get_market_eod_cutoff_date("SP500", "2025-01-03 01:00") == pd.Timestamp("2025-01-01")
        # 2) 2025-01-03 05:00 VN -> Mỹ là 17:00 ngày 02/01 (đã đóng phiên 02/01), VN vẫn chưa mở phiên 03/01 (<= 02/01)
        assert get_market_eod_cutoff_date("VNINDEX", "2025-01-03 05:00") == pd.Timestamp("2025-01-02")
        assert get_market_eod_cutoff_date("SP500", "2025-01-03 05:00") == pd.Timestamp("2025-01-02")
        # 3) 2025-01-03 15:00 VN -> VN vừa đóng phiên 03/01, Mỹ mới 03:00 sáng 03/01 (chưa mở phiên 03/01 -> <= 02/01)
        assert get_market_eod_cutoff_date("VNINDEX", "2025-01-03 15:00") == pd.Timestamp("2025-01-03")
        assert get_market_eod_cutoff_date("SP500", "2025-01-03 15:00") == pd.Timestamp("2025-01-02")
        # 4) 2025-01-04 08:30 VN -> cả VN và Mỹ đều đã chốt phiên 03/01
        assert get_market_eod_cutoff_date("VNINDEX", "2025-01-04 08:30") == pd.Timestamp("2025-01-03")
        assert get_market_eod_cutoff_date("SP500", "2025-01-04 08:30") == pd.Timestamp("2025-01-03")
        assert get_market_eod_cutoff_date("USDVND", "2025-01-04 08:30") == pd.Timestamp("2025-01-03")

        # Kiểm tra thực tế step_streaming_replay với target_datetime (cả tiến và lùi riêng từng sàn)
        buf_path = tmp_path / "replay_buf_dt.parquet"
        df_buf = pd.DataFrame([
            {"date": pd.Timestamp("2025-01-02"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1265.0, "high": 1272.0, "low": 1264.0, "close": 1270.0, "volume": 100},
            {"date": pd.Timestamp("2025-01-03"), "symbol": "VNINDEX", "is_bluechip": False, "sector_name": "Index", "open": 1270.0, "high": 1275.0, "low": 1268.0, "close": 1273.0, "volume": 110},
            {"date": pd.Timestamp("2025-01-02"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5880.0, "high": 5900.0, "low": 5870.0, "close": 5890.0, "volume": 200},
            {"date": pd.Timestamp("2025-01-03"), "symbol": "SP500", "is_bluechip": False, "sector_name": "Macro", "open": 5890.0, "high": 5915.0, "low": 5885.0, "close": 5910.0, "volume": 210},
        ])
        df_buf.to_parquet(buf_path, index=False)

        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)

        # Nạp tới 2025-01-03 15:00 VN -> VN=01-03, US=01-02
        res1 = pipeline.step_streaming_replay(target_datetime="2025-01-03 15:00", target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res1["status"] == "SUCCESS"
        assert res1["watermark"] == "2025-01-03"
        assert res1["us_watermark"] == "2025-01-02"

        # Tua tiến tới 2025-01-04 08:30 VN -> VN=01-03, US=01-03
        res2 = pipeline.step_streaming_replay(target_datetime="2025-01-04 08:30", target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res2["status"] == "SUCCESS"
        assert res2["watermark"] == "2025-01-03"
        assert res2["us_watermark"] == "2025-01-03"

        # Tua lùi về 2025-01-03 15:00 VN -> VN giữ nguyên 01-03, chỉ thu hồi US về 01-02
        res3 = pipeline.step_streaming_replay(target_datetime="2025-01-03 15:00", target_db_path=temp_live_db, replay_buffer_path=buf_path)
        assert res3["status"] == "SUCCESS"
        assert res3["sessions_reverted"] is True
        assert res3["watermark"] == "2025-01-03"
        assert res3["us_watermark"] == "2025-01-02"

    def test_monthly_macro_live_sync_and_retrain(self, temp_live_db):
        """Kiểm tra đồng bộ 5 biến vĩ mô tháng 2025-2026 vào Speed DB và retrain cả monthly_macro / monthly_varx."""
        pipeline = IncrementalIngestionPipeline(db_path=temp_live_db)
        pipeline.step_streaming_replay(n_sessions=None, target_db_path=temp_live_db)
        counts = pipeline.sync_monthly_macro_to_live_db(target_db_path=temp_live_db)

        for k in ["CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"]:
            assert counts.get(k, 0) >= 20, f"Chuỗi tháng {k} phải có thêm bản ghi 2025-2026: {counts}"

        from run_pipeline import run_model
        res_m = run_model("monthly_macro", write=True, figures=False, db_path=temp_live_db)
        res_x = run_model("monthly_varx", write=True, figures=False, db_path=temp_live_db)
        assert res_m["summary"]["is_stable"] is True
        assert res_x["summary"]["is_stable"] is True

        con = duckdb.connect(str(temp_live_db), read_only=True)
        try:
            for mkey in ["monthly_macro", "monthly_varx"]:
                max_origin = con.execute(
                    "SELECT MAX(origin_date) FROM fact_var_forecast WHERE model_key = ?", [mkey]
                ).fetchone()[0]
                assert str(max_origin) > "2024-12-01", f"{mkey} origin_date phải vượt 2024-12-01: {max_origin}"
        finally:
            con.close()
