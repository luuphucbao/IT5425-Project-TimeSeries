# ==============================================================================
# TỆP: src/08_web_dashboard/live_stream_engine.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Bảng điều khiển Speed Layer thực nghiệm (nạp API, tua Replay Buffer, Reset Sandbox).
# ==============================================================================
# live_stream_engine.py - Bộ điều khiển Speed Layer, Stream Replay & Incremental Pull cho Web Dashboard
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kiến trúc Lambda
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

import sys
import time
from pathlib import Path
from datetime import datetime, time as dt_time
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
    from ingest_incremental import (
        IncrementalIngestionPipeline,
        REPLAY_BUFFER_PATH,
        get_market_eod_cutoff_date,
    )
except ImportError:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("ingest_incremental", P01_DIR / "ingest_incremental.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    IncrementalIngestionPipeline = _mod.IncrementalIngestionPipeline
    REPLAY_BUFFER_PATH = _mod.REPLAY_BUFFER_PATH
    get_market_eod_cutoff_date = _mod.get_market_eod_cutoff_date


def _refresh_part3_stationarity(db_path: Any) -> None:
    """Cập nhật bảng kiểm định Phần 3 khớp với dữ liệu Fact hiện tại (tránh lệch nobs ở Tab 6)."""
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
    Hiển thị bộ điều khiển Speed Layer trực tiếp trên Web Dashboard: xem Watermark,
    tua nhanh/lùi dữ liệu vi sai theo mốc giờ VN, kéo đồng bộ API và khôi phục Sandbox 2024.
    """
    if not HAS_STREAMLIT:
        return

    st.markdown("##### Điều Khiển Speed Layer (Real-time Stream)")
    
    # 1. Hiển thị Watermark hiện tại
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

    # 2. Tua nhanh đến mốc ngày giờ sự kiện (Seek / Step to Date & Time, giờ VN UTC+7)
    st.markdown("###### Nạp Vi Sai Đến Mốc Ngày & Giờ (VN)")
    today_date = pd.to_datetime(datetime.now().strftime("%Y-%m-%d")).date()
    default_seek_date = min(pd.to_datetime("2026-11-24").date(), today_date)

    c_seek_date, c_seek_time = st.columns([3, 2])
    with c_seek_date:
        seek_date = st.date_input(
            "Ngày (VN)",
            value=default_seek_date,
            min_value=pd.to_datetime("2025-01-02").date(),
            max_value=today_date,
            key="speed_layer_seek_date_input",
            help="Chọn ngày theo giờ Việt Nam (UTC+7). Hệ thống hỗ trợ cả tua tiến (nạp thêm) và tua lùi (thu hồi sandbox).",
        )
    with c_seek_time:
        seek_time = st.time_input(
            "Giờ VN",
            value=dt_time(8, 30),
            step=900,
            key="speed_layer_seek_time_input",
            help="Giờ Việt Nam (UTC+7). Sàn VN chốt phiên lúc 15:00 VN; sàn Mỹ chốt 16:00 NY (04:00 sáng VN mùa đông / 03:00 sáng VN mùa hè).",
        )

    seek_dt = datetime.combine(seek_date, seek_time)
    vn_cutoff = get_market_eod_cutoff_date("VNINDEX", seek_dt).strftime("%Y-%m-%d")
    us_cutoff = get_market_eod_cutoff_date("SP500", seek_dt).strftime("%Y-%m-%d")
    st.caption(f"Chốt sổ tại **{seek_dt.strftime('%d/%m/%Y %H:%M')} VN** → VN ≤ `{vn_cutoff}` | US ≤ `{us_cutoff}`")

    if st.button(
        "Nạp đến mốc thời gian này",
        use_container_width=True,
        help="Bơm/tua dữ liệu vi sai đến đúng thời điểm giờ Việt Nam đã chọn, tách riêng giờ đóng cửa sàn VN (15:00 VN) và sàn Mỹ (16:00 NY).",
    ):
        with st.spinner(f"Đang đồng bộ dữ liệu đến mốc {seek_dt.strftime('%Y-%m-%d %H:%M')} VN..."):
            res = pipeline.step_streaming_replay(target_datetime=seek_dt, target_db_path=backend.db_path)
            wm = res.get("watermark", vn_cutoff)
            us_wm_res = res.get("us_watermark", us_cutoff)
            added = res.get("sessions_added", 0)
            reverted = res.get("sessions_reverted", False)
            if reverted or added > 0:
                _refresh_part3_stationarity(backend.db_path)
            if reverted:
                st.toast(f"Đã thu hồi Sandbox về VN: {wm} | US: {us_wm_res}")
            elif added > 0:
                st.toast(f"Đã nạp thành công {added} phiên (VN: {wm} | US: {us_wm_res})")
            else:
                st.info(f"Dữ liệu đã ở mốc VN: {wm} | US: {us_wm_res}.")
            backend.clear_cache()
            if HAS_STREAMLIT:
                st.cache_data.clear()
                st.cache_resource.clear()
                st.rerun()

    st.markdown("---")

    # 3. Thao tác toàn phần (Full-scale actions)
    st.markdown("###### Thao Tác Toàn Phần")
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

            # Lưu kết quả vào session_state để vẫn hiển thị sau st.rerun()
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
            st.toast("Đã khôi phục Sandbox Live về mốc xuất phát 2024!")
            backend.clear_cache()
            if HAS_STREAMLIT:
                st.cache_data.clear()
                st.cache_resource.clear()
                st.rerun()

    # Báo cáo trạng thái lần kéo dữ liệu gần nhất
    report = st.session_state.get("last_pull_report")
    if report:
        if report["api_errors"]:
            st.error(
                f"Đồng bộ API lỗi ({len(report['api_errors'])} nguồn) — chỉ dùng kho đệm sẵn có:\n\n"
                + "\n".join(f"- `{err}`" for err in report["api_errors"][:11])
            )
        if report.get("status") == "INTRADAY_UPDATED":
            st.success(
                f"**Đã cập nhật lại phiên hôm nay ({report['watermark']}) thành công!** (Ghi đè nến đóng cửa ATC & Khối lượng mới nhất)"
            )
        else:
            st.success(
                f"API: +{report['added_api']} bản ghi | Đã nạp {report['sessions_added']} phiên | "
                f"Watermark: **{report['watermark']}**"
            )
