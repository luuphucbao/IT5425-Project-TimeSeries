# live_stream_engine.py - Bo dieu khien Speed Layer, Stream Replay & Incremental Pull cho Web Dashboard
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Kien truc Lambda
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

import sys
import time
from pathlib import Path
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


def render_speed_layer_controls(backend: Any) -> None:
    """
    Render bo dieu khien Speed Layer truc tiep tren Sidebar hoac Dashboard:
    - Xem High-Water Mark thuc te.
    - Keo vi sai delta (+5, +20 phien hoac chay thang den 2026).
    - Mo phong luong nhat gia thoi gian thuc (@st.fragment 1.5s/phien).
    - Khoi phuc CSDL ve nguyen trang Baseline 2015-2024.
    """
    if not HAS_STREAMLIT:
        return

    st.markdown("##### Điều Khiển Speed Layer (Real-time Stream)")
    
    # 1. Hien thi Watermark hien tai
    lambda_status = backend.get_lambda_status_summary()
    speed_wm = lambda_status.get("speed_watermark", "2024-12-31")
    batch_wm = lambda_status.get("batch_watermark", "2024-12-30")
    pending = lambda_status.get("pending_delta_sessions", 0)

    is_beyond_baseline = speed_wm > "2024-12-31"
    status_color = "#059669" if is_beyond_baseline else "#0284C7"
    badge_text = f"LIVE ({speed_wm})" if is_beyond_baseline else f"BATCH ({speed_wm})"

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

    # 2. Cac nut bam thao tac nạp gia tang
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Kéo +5 phiên", use_container_width=True, help="Mô phỏng nạp tăng dần 5 phiên giao dịch thực tế tiếp theo vào Speed Layer."):
            with st.spinner("Đang nạp delta 5 phiên..."):
                res = pipeline.step_streaming_replay(n_sessions=5, target_db_path=backend.db_path)
                if res.get("status") == "SUCCESS":
                    st.toast(f"✓ Đã nạp thành công 5 phiên! Watermark mới: {res['watermark']}")
                    backend.clear_cache()
                    if HAS_STREAMLIT:
                        st.cache_data.clear()
                        st.cache_resource.clear()
                        st.rerun()
                else:
                    st.info("Dữ liệu đã ở mốc mới nhất.")

    with col_b:
        if st.button("Kéo +20 phiên", use_container_width=True, help="Nạp nhanh 1 tháng giao dịch thực tế vào Speed Layer."):
            with st.spinner("Đang nạp delta 20 phiên..."):
                res = pipeline.step_streaming_replay(n_sessions=20, target_db_path=backend.db_path)
                if res.get("status") == "SUCCESS":
                    st.toast(f"✓ Đã nạp thành công 20 phiên! Watermark: {res['watermark']}")
                    backend.clear_cache()
                    if HAS_STREAMLIT:
                        st.cache_data.clear()
                        st.cache_resource.clear()
                        st.rerun()

    col_c, col_d = st.columns(2)
    with col_c:
        if st.button("Kéo hết 2026", use_container_width=True, help="Nạp toàn bộ luồng dữ liệu 2025–2026 (phản ánh cú sập FPT và áp lực tỷ giá)."):
            with st.spinner("Đang nạp dữ liệu đến năm 2026..."):
                res = pipeline.step_streaming_replay(n_sessions=460, target_db_path=backend.db_path)
                st.toast(f"✓ Đã nạp hoàn tất đến phiên: {res.get('watermark', '2026-11-06')}")
                backend.clear_cache()
                if HAS_STREAMLIT:
                    st.cache_data.clear()
                    st.cache_resource.clear()
                    st.rerun()

    with col_d:
        if st.button("Reset về 2024", use_container_width=True, help="Khôi phục CSDL Live về đúng mốc chuẩn 31/12/2024 của Báo cáo LaTeX."):
            backend.reset_live_db_to_baseline()
            st.toast("✓ Đã khôi phục CSDL Live về mốc chuẩn 2024!")
            backend.clear_cache()
            if HAS_STREAMLIT:
                st.cache_data.clear()
                st.cache_resource.clear()
                st.rerun()

    # 3. Cong tac Auto-Streaming Replay (@st.fragment)
    stream_active = st.toggle("Tự động phát luồng (1.5s/phiên)", value=st.session_state.get("auto_stream_active", False))
    st.session_state["auto_stream_active"] = stream_active

    if stream_active:
        render_live_stream_fragment(backend, pipeline)


if HAS_STREAMLIT:
    @st.fragment(run_every="1.5s")
    def render_live_stream_fragment(backend: Any, pipeline: IncrementalIngestionPipeline) -> None:
        """Fragment tu dong lam tuoi va bom 1 phien giao dich sau moi 1.5 giay ma khong giat trang."""
        res = pipeline.step_streaming_replay(n_sessions=1, target_db_path=backend.db_path)
        if res.get("status") == "SUCCESS":
            st.caption(f"[Streaming] Đang bơm luồng: **Phiên {res['watermark']}** (+{res['indicators_inserted'] + res['bluechips_inserted']} ticks)")
            backend.clear_cache()
            st.cache_data.clear()
        else:
            st.caption(f"[Completed] Đã phát hết dữ liệu trong bộ đệm (Watermark: {res.get('watermark')})")
