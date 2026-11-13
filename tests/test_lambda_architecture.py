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
