# ==============================================================================
# TỆP: src/08_web_dashboard/benchmark_latency.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Nhóm 8 — IT5425
# VAI TRÒ: ĐO THẬT độ trễ thực thi từng Tab (bộ đệm trống vs. đã nạp) -> latency_benchmark.json
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-BENCHMARK] Phương pháp đo: AppTest headless, trung vị nhiều lần, xóa cache trước lần "cold"
# ==============================================================================
"""
Cách chạy (cần data/03_gold/financial_macro.duckdb):
    python src/08_web_dashboard/benchmark_latency.py            # mặc định 3 lần cold, 5 lần warm
    python src/08_web_dashboard/benchmark_latency.py --cold 5 --warm 10

Phạm vi đo: thời gian Streamlit thực thi script phía máy chủ cho Tab đang chọn (truy vấn DuckDB,
tính toán, dựng đối tượng Plotly). KHÔNG gồm thời gian truyền mạng và vẽ trên trình duyệt.
- cold: xóa st.cache_data + st.cache_resource ngay trước lần chạy (mô phỏng lần mở Tab đầu tiên).
- warm: chạy lại cùng Tab khi bộ đệm đã có dữ liệu (mô phỏng quay lại Tab hoặc thao tác lặp).
"""

import argparse
import json
import platform
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
APP_PATH = str(P08_DIR / "app.py")
DB_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
OUT_PATH = PROJECT_ROOT / "deliverables" / "docs" / "08_p08" / "latency_benchmark.json"

TABS: List[Dict[str, str]] = [
    {"key": "tab1", "mode": "business", "nav": "nav_business", "label": "Tab 1: Thị trường & 5 Ngành"},
    {"key": "tab2", "mode": "business", "nav": "nav_business", "label": "Tab 2: Phân rã STL & Chow"},
    {"key": "tab3", "mode": "business", "nav": "nav_business", "label": "Tab 3: VAR & Fan Chart"},
    {"key": "tab4", "mode": "business", "nav": "nav_business", "label": "Tab 4: What-if & Mạng lưới"},
    {"key": "tab5", "mode": "governance", "nav": "nav_governance", "label": "Tab 5: Lakehouse & Data Health"},
    {"key": "tab6", "mode": "governance", "nav": "nav_governance", "label": "Tab 6: Tính dừng ADF/KPSS"},
]


def _new_app(tab: Dict[str, str]):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP_PATH, default_timeout=600)
    at.session_state["auth_user"] = {"username": "benchmark", "display_name": "Benchmark", "role": "admin"}
    at.session_state["auth_last_seen"] = time.time()
    at.session_state["timeline_mode"] = "snapshot_2024"  # Đo trên tập Batch cố định để tái lập được
    at.session_state["view_mode"] = tab["mode"]
    at.session_state[tab["nav"]] = tab["key"]
    return at


def _timed_run(at, errors: List[str] = None) -> float:
    """Chạy một lượt và đo thời gian; ghi lại thông báo st.error để loại Tab đang hỏng khỏi kết quả."""
    at.session_state["auth_last_seen"] = time.time()
    t0 = time.perf_counter()
    at.run()
    elapsed = (time.perf_counter() - t0) * 1000.0
    if errors is not None:
        errors.extend(e.value for e in at.error)
        errors.extend(str(e.value) for e in at.exception)
    return elapsed


def _clear_caches() -> None:
    import streamlit as st

    st.cache_data.clear()
    st.cache_resource.clear()


# [P8-BENCHMARK] Phương pháp đo
def run_benchmark(repeats_cold: int, repeats_warm: int) -> Dict:
    if not DB_PATH.exists():
        raise SystemExit(f"[LOI] Chua co CSDL Gold: {DB_PATH}")

    # Lần mồi: nạp sẵn các module Python để "cold" chỉ phản ánh bộ đệm dữ liệu, không phản ánh import
    _timed_run(_new_app(TABS[0]))

    results = []
    for tab in TABS:
        errors: List[str] = []
        cold = []
        for _ in range(repeats_cold):
            _clear_caches()
            cold.append(_timed_run(_new_app(tab), errors))

        at = _new_app(tab)
        _timed_run(at, errors)  # nạp bộ đệm
        warm = [_timed_run(at, errors) for _ in range(repeats_warm)]
        # Tab hiển thị lỗi thì thời gian đo không phản ánh trang hoạt động -> đánh dấu không hợp lệ
        unique_errors = sorted(set(errors))

        row = {
            "key": tab["key"],
            "label": tab["label"],
            "cold_ms_median": round(statistics.median(cold), 1),
            "warm_ms_median": round(statistics.median(warm), 1),
            "cold_ms_all": [round(v, 1) for v in cold],
            "warm_ms_all": [round(v, 1) for v in warm],
            "valid": not unique_errors,
            "errors": [e[:300] for e in unique_errors],
        }
        results.append(row)
        flag = "" if row["valid"] else "   [KHONG HOP LE: Tab bao loi -> loai khoi hinh]"
        print(f"{tab['label']:<34} cold={row['cold_ms_median']:>8.1f} ms   warm={row['warm_ms_median']:>8.1f} ms{flag}")

    import duckdb
    import streamlit

    return {
        "meta": {
            "measured_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "method": "streamlit.testing.v1.AppTest; median; server-side script execution only",
            "repeats_cold": repeats_cold,
            "repeats_warm": repeats_warm,
            "timeline": "snapshot_2024",
            "python": platform.python_version(),
            "streamlit": streamlit.__version__,
            "duckdb": duckdb.__version__,
            "machine": f"{platform.system()} {platform.machine()}",
        },
        "tabs": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Do do tre thuc thi tung Tab cua Dashboard Phan 8.")
    parser.add_argument("--cold", type=int, default=3, help="So lan do khi bo dem trong")
    parser.add_argument("--warm", type=int, default=5, help="So lan do khi bo dem da nap")
    args = parser.parse_args()

    bench = run_benchmark(args.cold, args.warm)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(bench, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Da luu ket qua do: {OUT_PATH}")
    print("Tiep theo: python src/08_web_dashboard/export_figures.py de ve lai Hinh p08_multi_tier_caching_latency.png")


if __name__ == "__main__":
    main()
