# ==============================================================================
# TỆP: src/01_data_engineering/run_daily_sync.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Kiến trúc Lambda
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Script CLI sẵn sàng chạy định kỳ (cron / Windows Task Scheduler) để đồng bộ
#          Speed Layer vào financial_macro_live.duckdb (có retry khóa tệp & ghi log).
#          MẶC ĐỊNH CHƯA KÍCH HOẠT LỊCH TỰ ĐỘNG — chỉ chạy khi kỹ sư gọi hoặc đăng ký lịch.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P1-SCHEDULED-SYNC] Luồng đồng bộ định kỳ Speed Layer (API -> Live DB -> P3) có retry
#
# HƯỚNG DẪN BẬT LỊCH KHI LÊN PRODUCTION (TẠM THỜI CHƯA BẬT):
#   * Linux/macOS (cron - giờ Việt Nam UTC+7):
#       15 15 * * 1-5 python /path/to/src/01_data_engineering/run_daily_sync.py
#       15 4  * * 2-6 python /path/to/src/01_data_engineering/run_daily_sync.py
#   * Windows (Task Scheduler - chạy bằng PowerShell khi muốn kích hoạt):
#       schtasks /create /tn "IT5425_Sync_VN" /tr "python D:\...\run_daily_sync.py" /sc weekly /d MON,TUE,WED,THU,FRI /st 15:15
#       schtasks /create /tn "IT5425_Sync_US" /tr "python D:\...\run_daily_sync.py" /sc weekly /d TUE,WED,THU,FRI,SAT /st 04:15
# ==============================================================================

from __future__ import annotations

import argparse
import logging
import shutil
import sys
import time
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
LOG_DIR = PROJECT_ROOT / "logs"

for _p in (str(P01_DIR), str(P03_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import duckdb
from config import DUCKDB_DATABASE_PATH
from ingest_incremental import IncrementalIngestionPipeline

LIVE_DB_PATH = DUCKDB_DATABASE_PATH.parent / "financial_macro_live.duckdb"


def setup_logger(log_path: Path) -> logging.Logger:
    """Khởi tạo bộ ghi log song song ra màn hình và tệp logs/daily_sync.log."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("it5425_daily_sync")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S")
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)
    return logger


def ensure_live_sandbox_exists(logger: logging.Logger) -> Path:
    """Đảm bảo tệp financial_macro_live.duckdb tồn tại bằng cách sao chép từ Gold gốc nếu thiếu."""
    if not LIVE_DB_PATH.exists():
        if not DUCKDB_DATABASE_PATH.exists():
            raise FileNotFoundError(f"Không tìm thấy CSDL Gold gốc tại: {DUCKDB_DATABASE_PATH}")
        shutil.copy2(DUCKDB_DATABASE_PATH, LIVE_DB_PATH)
        logger.info("Đã khởi tạo bản sao Live Sandbox từ Gold gốc: %s", LIVE_DB_PATH)
    return LIVE_DB_PATH


# [P1-SCHEDULED-SYNC] Luồng đồng bộ định kỳ Speed Layer (API -> Live DB -> P3) có retry
def run_scheduled_speed_sync(
    dry_run: bool = False,
    skip_online_api: bool = False,
    max_retries: int = 3,
    retry_delay_sec: float = 5.0,
) -> Dict[str, Any]:
    """
    Thực thi trọn vẹn 1 chu kỳ đồng bộ định kỳ Speed Layer vào financial_macro_live.duckdb.
    - Không bao giờ ghi đè lên CSDL Gold bất biến financial_macro.duckdb (2015–2024).
    - Tự động thử lại tối đa max_retries lần nếu gặp lỗi khóa tệp DuckDB hoặc lỗi mạng tạm thời.
    - Hỗ trợ chế độ dry_run=True để kiểm tra Watermark mà không sửa đổi dữ liệu.
    """
    logger = setup_logger(LOG_DIR / "daily_sync.log")
    live_db = ensure_live_sandbox_exists(logger)
    pipeline = IncrementalIngestionPipeline(db_path=live_db)

    if dry_run:
        con = duckdb.connect(str(live_db), read_only=True)
        try:
            vn_wm = pipeline.get_watermark(con, "VNINDEX")
            us_wm = pipeline.get_watermark(con, "SP500")
        finally:
            con.close()
        logger.info("[DRY-RUN] Live DB sẵn sàng (%s) | VN Watermark=%s | US Watermark=%s", live_db.name, vn_wm, us_wm)
        return {"status": "dry_run", "vn_watermark": vn_wm, "us_watermark": us_wm}

    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("Bắt đầu đồng bộ Speed Layer (lần thử %d/%d)...", attempt, max_retries)
            added_api = 0
            if not skip_online_api:
                added_api = pipeline.sync_online_delta_to_replay_buffer()
                logger.info("Đã đồng bộ %d bản ghi delta mới từ API vào Replay Buffer.", added_api)

            replay_res = pipeline.step_streaming_replay(n_sessions=None, target_db_path=live_db)
            pipeline.sync_monthly_macro_to_live_db(target_db_path=live_db)

            from data_transformation import run_pipeline as run_p3_pipeline
            run_p3_pipeline(db_path=live_db)

            logger.info("Hoàn tất đồng bộ định kỳ Speed Layer & làm mới P3 thành công: %s", replay_res)
            return {"status": "ok", "added_api": added_api, "replay": replay_res}
        except (duckdb.IOException, duckdb.ConnectionException, OSError) as exc:
            last_err = exc
            logger.warning("Gặp lỗi khóa tệp/kết nối (lần %d/%d): %s", attempt, max_retries, exc)
            if attempt < max_retries:
                time.sleep(retry_delay_sec)
        except Exception as exc:
            last_err = exc
            logger.error("Lỗi không mong muốn trong quá trình đồng bộ: %s", exc)
            break

    raise RuntimeError(f"Đồng bộ Speed Layer thất bại sau {max_retries} lần thử: {last_err}")


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho script đồng bộ định kỳ."""
    parser = argparse.ArgumentParser(description="Đồng bộ định kỳ Speed Layer (IT5425 — Nhóm 8).")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ kiểm tra Watermark, không ghi DB.")
    parser.add_argument("--offline", action="store_true", help="Bỏ qua gọi API, chỉ nạp từ Replay Buffer.")
    parser.add_argument("--retries", type=int, default=3, help="Số lần thử lại khi đụng khóa DuckDB.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_scheduled_speed_sync(dry_run=args.dry_run, skip_online_api=args.offline, max_retries=args.retries)
