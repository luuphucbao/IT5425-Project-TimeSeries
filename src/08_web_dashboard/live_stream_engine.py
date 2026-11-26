# live_stream_engine.py - Bo dieu khien Speed Layer, Stream Replay & Incremental Pull cho Web Dashboard
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Kien truc Lambda
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

import sys
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

for p in [str(PROJECT_ROOT), str(P01_DIR), str(P08_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

try:
    from ingest_incremental import IncrementalIngestionPipeline, REPLAY_BUFFER_PATH
except ImportError:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("ingest_incremental", P01_DIR / "ingest_incremental.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    IncrementalIngestionPipeline = _mod.IncrementalIngestionPipeline
    REPLAY_BUFFER_PATH = _mod.REPLAY_BUFFER_PATH


def _refresh_part3_stationarity(db_path: Any) -> None:
    """Cap nhat bang kiem dinh Phan 3 khop voi du lieu Fact hien tai (tranh lech nobs o Tab 6)."""
    try:
        P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
        if str(P03_DIR) not in sys.path:
            sys.path.insert(0, str(P03_DIR))
        from data_transformation import run_pipeline as run_p3_pipeline
        run_p3_pipeline(db_path=db_path)
    except Exception:
        pass


def render_speed_layer_controls(backend: Any) -> None:
    """
    Render bo dieu khien Speed Layer truc tiep tren Dashboard:
    - Xem High-Water Mark thuc te va trang thai phien cho Retrain.
    - Keo dong bo toan bo vi sai delta tu API moi nhat den hien tai.
    - Khoi phuc CSDL Sandbox Live ve vach xuat phat Baseline 2015-2024.
    """
    if not HAS_STREAMLIT:
        return

    st.markdown("##### Điều Khiển Speed Layer (Real-time Stream)")
    
    # 1. Hien thi Watermark hien tai
    lambda_status = backend.get_lambda_status_summary()
    speed_wm = lambda_status.get("speed_watermark", "2024-12-31")
    us_wm = lambda_status.get("us_watermark", speed_wm)
    batch_wm = lambda_status.get("batch_watermark", "2024-12-30")
    pending = lambda_status.get("pending_delta_sessions", 0)

    is_beyond_baseline = speed_wm > "2024-12-31"
    status_color = "#059669" if is_beyond_baseline else "#0284C7"
    badge_text = f"LIVE (VN: {speed_wm} | US: {us_wm})" if is_beyond_baseline else f"BATCH ({speed_wm})"

    st.markdown(
        f"""
        <div style="background-color: rgba(2, 132, 199, 0.06); border-left: 3px solid {status_color}; padding: 6px 10px; border-radius: 4px; font-size: 11px; margin-bottom: 8px;">
            <b>Trạng thái Watermark:</b> <span style="color: {status_color}; font-weight: 700;">{badge_text}</span><br>
            <span>Batch Watermark: {batch_wm}</span><br>
            <span>Phiên chờ Retrain: <b>{pending} phiên</b></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    pipeline = IncrementalIngestionPipeline(db_path=backend.db_path)

    # 2. Tua nhanh den moc ngay su kien (Seek / Step to Date)
    st.markdown("###### 🎯 Nạp Vi Sai Đến Mốc Ngày Chỉ Định")
    c_seek_date, c_seek_btn = st.columns([3, 2])
    with c_seek_date:
        seek_target = st.date_input(
            "Chọn ngày mốc sự kiện:",
            value=pd.to_datetime("2026-06-15").date(),
            min_value=pd.to_datetime("2025-01-02").date(),
            max_value=pd.to_datetime(datetime.now().strftime("%Y-%m-%d")).date(),
            key="speed_layer_seek_date_input",
            label_visibility="collapsed",
            help="Chọn bất kỳ mốc ngày nào trong giai đoạn 2025–2026. Hệ thống hỗ trợ cả tua tiến (nạp thêm) và tua lùi (thu hồi sandbox)."
        )
    with c_seek_btn:
        if st.button("⏩ Nạp đến ngày này", use_container_width=True, help="Bơm/tua dữ liệu vi sai đến đúng ngày đã chọn để khảo sát cú sốc và kiểm tra cảnh báo Drift."):
            with st.spinner(f"Đang đồng bộ dữ liệu đến mốc {seek_target}..."):
                res = pipeline.step_streaming_replay(target_date=seek_target, target_db_path=backend.db_path)
                wm = res.get("watermark", str(seek_target))
                added = res.get("sessions_added", 0)
                reverted = res.get("sessions_reverted", False)
                if reverted or added > 0:
                    _refresh_part3_stationarity(backend.db_path)
                if reverted:
                    st.toast(f"✓ Đã thu hồi Sandbox về mốc: {wm}")
                elif added > 0:
                    st.toast(f"✓ Đã nạp thành công {added} phiên đến mốc: {wm}")
                else:
                    st.info(f"Dữ liệu đã ở mốc {wm}.")
                backend.clear_cache()
                if HAS_STREAMLIT:
                    st.cache_data.clear()
                    st.cache_resource.clear()
                    st.rerun()

    st.markdown("---")

    # 3. Thao tac toan phan (Full-scale actions)
    st.markdown("###### ⚡ Thao Tác Toàn Phần")
    col_pull, col_reset = st.columns(2)
    with col_pull:
        if st.button("Kéo dữ liệu mới nhất", use_container_width=True, help="Tự động đồng bộ các phiên còn thiếu từ API (vnstock, yfinance) vào kho đệm rồi nạp lên Speed Layer."):
            with st.spinner("Đang kết nối API (vnstock & yfinance) và nạp dữ liệu mới nhất..."):
                try:
                    added_api = pipeline.sync_online_delta_to_replay_buffer()
                except Exception as e:
                    added_api = 0
                    pipeline.last_sync_errors = [f"sync: {e!r}"]
                api_errors = list(getattr(pipeline, "last_sync_errors", []) or [])

                res = pipeline.step_streaming_replay(n_sessions=None, target_db_path=backend.db_path)
                try:
                    pipeline.sync_monthly_macro_to_live_db(target_db_path=backend.db_path)
                except Exception:
                    pass
                _refresh_part3_stationarity(backend.db_path)

            # Luu ket qua vao session_state de van hien thi sau st.rerun()
            st.session_state["last_pull_report"] = {
                "added_api": added_api,
                "api_errors": api_errors,
                "watermark": res.get("watermark", "Mới nhất"),
                "sessions_added": res.get("sessions_added", 0),
                "status": res.get("status", "SUCCESS"),
            }
            backend.clear_cache()
            if HAS_STREAMLIT:
                st.cache_data.clear()
                st.cache_resource.clear()
                st.rerun()

    with col_reset:
        if st.button("Reset Sandbox về 2024", use_container_width=True, help="Khôi phục CSDL Live Sandbox về vạch xuất phát 31/12/2024 để sẵn sàng thử nghiệm nạp lại từ đầu."):
            backend.reset_live_db_to_baseline()
            st.session_state.pop("last_pull_report", None)
            st.toast("✓ Đã khôi phục Sandbox Live về mốc xuất phát 2024!")
            backend.clear_cache()
            if HAS_STREAMLIT:
                st.cache_data.clear()
                st.cache_resource.clear()
                st.rerun()

    # Bao cao trang thai lan keo gan nhat
    report = st.session_state.get("last_pull_report")
    if report:
        if report["api_errors"]:
            st.error(
                f"Đồng bộ API lỗi ({len(report['api_errors'])} nguồn) — chỉ dùng kho đệm sẵn có:\n\n"
                + "\n".join(f"- `{err}`" for err in report["api_errors"][:11])
            )
        if report.get("status") == "INTRADAY_UPDATED":
            st.success(
                f"✓ **Đã cập nhật lại phiên hôm nay ({report['watermark']}) thành công!** (Ghi đè nến đóng cửa ATC & Khối lượng mới nhất)"
            )
        else:
            st.success(
                f"API: +{report['added_api']} bản ghi | Đã nạp {report['sessions_added']} phiên | "
                f"Watermark: **{report['watermark']}**"
            )
