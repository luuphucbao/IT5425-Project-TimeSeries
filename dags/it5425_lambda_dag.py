# ==============================================================================
# TỆP: dags/it5425_lambda_dag.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Điều phối Production (Airflow Blueprint)
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Định nghĩa DAG Apache Airflow 2.x mẫu cho môi trường Production (Linux/Docker),
#          điều phối chuỗi phụ thuộc: P1 (Nạp API) -> P2 (Pandera Gate) -> P3 (ADF/KPSS)
#          -> P8 (Kiểm tra Model Drift MAD + KS-test và cảnh báo quản trị viên duyệt Retrain).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P1-AIRFLOW-DAG] Chuỗi điều phối Production DAG (P1 -> P2 -> P3 -> Drift Check)
# ==============================================================================

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for _sub in ("01_data_engineering", "02_data_governance", "03_stationarity", "08_web_dashboard"):
    _path = str(PROJECT_ROOT / "src" / _sub)
    if _path not in sys.path:
        sys.path.insert(0, _path)

LIVE_DB_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro_live.duckdb"


def task_p1_sync_speed_layer() -> dict:
    """Bước 1 (P1): Kéo dữ liệu vi sai từ API vào Replay Buffer và nạp vào Live Sandbox DB."""
    from ingest_incremental import IncrementalIngestionPipeline
    from run_daily_sync import ensure_live_sandbox_exists, setup_logger

    logger = setup_logger(PROJECT_ROOT / "logs" / "airflow_sync.log")
    live_db = ensure_live_sandbox_exists(logger)
    pipeline = IncrementalIngestionPipeline(db_path=live_db)
    added = pipeline.sync_online_delta_to_replay_buffer()
    replay = pipeline.step_streaming_replay(n_sessions=None, target_db_path=live_db)
    pipeline.sync_monthly_macro_to_live_db(target_db_path=live_db)
    return {"added_api": added, "replay": replay}


def task_p2_pandera_quality_gate() -> None:
    """Bước 2 (P2 - Cổng chặn): Chạy kiểm toán Pandera; nếu lỗi sẽ dừng toàn bộ nhánh sau."""
    from quality_check import run_audit

    report = run_audit()
    if isinstance(report, dict) and report.get("overall_status") == "FAILED":
        raise ValueError("Cổng chặn Pandera (P2) phát hiện lỗi dữ liệu — dừng pipeline!")


def task_p3_refresh_stationarity() -> None:
    """Bước 3 (P3): Làm mới kiểm định tính dừng ADF/KPSS và dải Bartlett trên Live DB."""
    from data_transformation import run_pipeline as run_p3_pipeline

    run_p3_pipeline(db_path=LIVE_DB_PATH)


def task_p8_check_model_drift() -> int:
    """Bước 4 (P8): Quét Model Drift 2 lớp (Z-MAD > 2.5 & KS-test) trượt theo Batch Watermark."""
    from data_backend import DashboardBackend

    backend = DashboardBackend(db_path=LIVE_DB_PATH, live_mode=True)
    alerts = backend.compute_speed_layer_drift()
    if alerts:
        # Không tự động ghi đè VAR; ghi cảnh báo để quản trị viên duyệt Retrain (Human-in-the-loop)
        print(f"[DRIFT ALERT] Phát hiện {len(alerts)} cảnh báo mới — chờ quản trị viên duyệt Retrain VAR.")
        for item in alerts:
            print(f"  - {item['symbol']}: {item['message']}")
    return len(alerts)


# [P1-AIRFLOW-DAG] Chuỗi điều phối Production DAG (P1 -> P2 -> P3 -> Drift Check)
default_args = {
    "owner": "nhom8_it5425",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="it5425_lambda_speed_layer_daily",
    description="Đồng bộ định kỳ Speed Layer IT5425 có cổng chặn Pandera & cảnh báo Model Drift",
    default_args=default_args,
    start_date=datetime(2025, 1, 2),
    # 15:15 giờ VN Thứ 2–Thứ 6 (sau đóng cửa HOSE); có thể nhân bản lịch 04:15 Thứ 3–Thứ 7 cho NYSE
    schedule="15 15 * * 1-5",
    catchup=False,
    tags=["it5425", "nhom8", "lambda", "speed-layer"],
) as dag:
    t1_ingest = PythonOperator(
        task_id="p1_sync_speed_layer",
        python_callable=task_p1_sync_speed_layer,
    )
    t2_pandera = PythonOperator(
        task_id="p2_pandera_quality_gate",
        python_callable=task_p2_pandera_quality_gate,
    )
    t3_stationarity = PythonOperator(
        task_id="p3_refresh_stationarity",
        python_callable=task_p3_refresh_stationarity,
    )
    t4_drift = PythonOperator(
        task_id="p8_check_model_drift",
        python_callable=task_p8_check_model_drift,
    )

    # Luồng phụ thuộc tuần tự: chỉ chạy tiếp khi cổng chặn Pandera (t2) đạt 100%
    t1_ingest >> t2_pandera >> t3_stationarity >> t4_drift
