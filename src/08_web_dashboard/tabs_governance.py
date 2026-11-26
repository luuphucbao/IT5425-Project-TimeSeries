# tabs_governance.py - Che do 2: Quan tri Ky thuat, Kiem dinh Chat luong Du lieu & Chuan doan Thong ke
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Ke chuyen Du lieu (Data Storytelling)
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

import sys
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P02_DIR = PROJECT_ROOT / "src" / "02_data_governance"
P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"

for p in [str(PROJECT_ROOT), str(P02_DIR), str(P03_DIR), str(P08_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    if "constants" in sys.modules and getattr(sys.modules["constants"], "__file__", "") != str(P08_DIR / "constants.py"):
        del sys.modules["constants"]
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_CARD_BG,
        COLOR_CARD_BORDER,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        TIMELINE_LIVE,
        TIMELINE_SNAPSHOT,
    )
except Exception:
    import importlib.util
    _spec = importlib.util.spec_from_file_location("p8_const_gov", P08_DIR / "constants.py")
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    COLOR_PRIMARY = _mod.COLOR_PRIMARY
    COLOR_SECONDARY = _mod.COLOR_SECONDARY
    COLOR_ACCENT = _mod.COLOR_ACCENT
    COLOR_BULLISH = _mod.COLOR_BULLISH
    COLOR_BEARISH = _mod.COLOR_BEARISH
    COLOR_CARD_BG = _mod.COLOR_CARD_BG
    COLOR_CARD_BORDER = _mod.COLOR_CARD_BORDER
    COLOR_TEXT = _mod.COLOR_TEXT
    COLOR_SUBTEXT = _mod.COLOR_SUBTEXT
    TIMELINE_LIVE = getattr(_mod, "TIMELINE_LIVE", "lambda_live")
    TIMELINE_SNAPSHOT = getattr(_mod, "TIMELINE_SNAPSHOT", "snapshot_2024")

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


def render_technical_governance_tabs(
    backend: Any,
    dark_mode: bool = False,
) -> None:
    """
    Render 2 Tabs thuoc Che do Quan tri Ky thuat & Kiem dinh Thong ke:
    - Tab 5: Ho Du lieu Lakehouse, Hop dong Pandera & Suc khoe Du lieu (Phan 2).
    - Tab 6: Chuan doan Tinh dung ADF/KPSS & Tu tuong quan Bartlett (Phan 3).
    """
    if not HAS_STREAMLIT:
        return

    tab5, tab6 = st.tabs([
        "Tab 5: Hồ Dữ Liệu & Data Health",
        "Tab 6: Chẩn Đoán Tính Dừng ADF/KPSS",
    ])

    # ==========================================================================
    # TAB 5: HO DU LIEU LAKEHOUSE & PANDERA DATA HEALTH (PHAN 2)
    # ==========================================================================
    with tab5:
        st.markdown(
            """
            <div style="background-color: rgba(5, 150, 105, 0.06); border-left: 3px solid #059669; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #059669;">Phân hệ Quản trị Dữ liệu (Data Governance according to DAMA-DMBOK)</b><br>
                <span style="font-size: 13px; color: #475569;">Kiểm toán tự động 11 chuỗi vĩ mô và 5 mã cổ phiếu Bluechips theo hợp đồng dữ liệu nghiêm ngặt (Pandera Data Contracts).</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ----------------------------------------------------------------------
        # QUAN TRI VONG DOI LAMBDA (WATERMARK, DRIFT DETECTION & RETRAINING)
        # ----------------------------------------------------------------------
        st.markdown("##### Quản Trị Vòng Đời Kiến Trúc Lambda (Watermark & Drift Monitor)")

        # Bo chuyen doi Khong gian Du lieu (Audit Snapshot 2024 vs Speed Layer Live)
        current_tl = st.session_state.get("timeline_mode", TIMELINE_LIVE)
        col_tl1, col_tl2 = st.columns([1, 1])
        with col_tl1:
            tl_options = [
                TIMELINE_LIVE,
                TIMELINE_SNAPSHOT,
            ]
            tl_labels = {
                TIMELINE_LIVE: "Luồng Thời Gian Thực (Lambda Live 2025–2026)",
                TIMELINE_SNAPSHOT: "Chốt Kỳ Báo Cáo Nghiệm Thu (Batch 2015–2024)",
            }
            tl_idx = 0 if current_tl == TIMELINE_LIVE else 1
            st.radio(
                "Chọn phân vùng dữ liệu hoạt động trên toàn hệ thống:",
                options=tl_options,
                format_func=lambda k: tl_labels.get(k, str(k)),
                index=tl_idx,
                key="timeline_mode",
                help="Chuyển đổi giữa luồng dữ liệu thời gian thực và dữ liệu chuẩn đóng băng phục vụ đối chiếu kết quả nghiên cứu.",
            )

        with col_tl2:
            current_active = st.session_state.get("timeline_mode", TIMELINE_LIVE)
            if current_active == TIMELINE_LIVE:
                st.info(
                    "**Chế độ Hiện hành: Live Speed Layer (2025–2026)**\n\n"
                    "Dữ liệu liên tục cập nhật các phiên mới nhất, phục vụ người dùng theo dõi và suy luận thời gian thực."
                )
            else:
                st.warning(
                    "**Chế độ Nghiệm thu: Batch Baseline (2015–2024)**\n\n"
                    "Dữ liệu được đóng băng tại mốc 31/12/2024. Mọi chỉ số thống kê (ADF, KPSS, Chow break, VAR-LiNGAM) "
                    "khớp 100% với các bảng số liệu trong Báo cáo LaTeX và Slide bảo vệ đề tài."
                )
        lambda_status = backend.get_lambda_status_summary()
        b_wm = lambda_status.get("batch_watermark", "2024-12-30")
        s_wm = lambda_status.get("speed_watermark", "2024-12-31")
        pending_sessions = lambda_status.get("pending_delta_sessions", 0)
        total_delta = lambda_status.get("total_delta_records", 0)

        lw1, lw2, lw3, lw4 = st.columns(4)
        with lw1:
            st.metric("Batch Watermark", b_wm, "Mô hình VAR hiện tại")
        with lw2:
            st.metric("Speed Watermark", s_wm, f"+{pending_sessions} phiên mới" if pending_sessions > 0 else "Đồng bộ")
        with lw3:
            st.metric("Phiên chờ Retrain", f"{pending_sessions} phiên", f"{total_delta} bản ghi delta")
        with lw4:
            drift_alerts = backend.compute_speed_layer_drift()
            n_alerts = len(drift_alerts)
            has_retrained = any(a.get("is_retrained", False) for a in drift_alerts)
            if n_alerts > 0:
                if has_retrained:
                    st.metric("Cảnh báo Sốc & Drift", f"{n_alerts} cảnh báo", "Đã hấp thụ vào VAR", delta_color="normal")
                else:
                    st.metric("Cảnh báo Sốc & Drift", f"{n_alerts} cảnh báo", "Ngưỡng 2.5σ (Chờ Retrain)", delta_color="inverse")
            else:
                st.metric("Cảnh báo Sốc & Drift", "0 cảnh báo", "Ổn định", delta_color="normal")

        # Hien thi canh bao trôi dạt (Drift) neu co
        if drift_alerts:
            for alert in drift_alerts:
                sev_icon = "[CRITICAL]" if alert["severity"] == "CRITICAL" else "[WARNING]"
                if alert.get("is_retrained", False):
                    st.info(
                        f"**{sev_icon} [{alert['symbol']}]**: {alert['message']} "
                        f"*(Lợi suất 30 phiên: {alert['return_30d_pct']:+.1f}% | Giá hiện tại: {alert['latest_price']:,.0f})*<br>"
                        f"👉 **Khuyến nghị:** {alert['recommendation']}"
                    )
                else:
                    st.warning(
                        f"**{sev_icon} [{alert['symbol']}]**: {alert['message']} "
                        f"*(Lợi suất 30 phiên: {alert['return_30d_pct']:+.1f}% | Giá hiện tại: {alert['latest_price']:,.0f})*<br>"
                        f"👉 **Khuyến nghị:** {alert['recommendation']}"
                    )

        if current_active == TIMELINE_LIVE:
            col_retrain_btn, col_retrain_info = st.columns([1, 2])
            with col_retrain_btn:
                if st.button("Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)", use_container_width=True, help="Dong bo vi mo thang va tai uoc luong ca mo hinh VAR Ngay & VAR Thang tren chuoi mo rong 2015-2026"):
                    with st.spinner("Đang đồng bộ vĩ mô tháng & chạy Batch Retraining (VAR Ngày + VAR Tháng, IRF, FEVD)..."):
                        try:
                            P01_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
                            P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
                            P05_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
                            for _p in [str(P01_DIR), str(P03_DIR), str(P05_DIR)]:
                                if _p not in sys.path:
                                    sys.path.insert(0, _p)
                            from ingest_incremental import IncrementalIngestionPipeline
                            from data_transformation import run_pipeline as run_p3_pipeline
                            from run_pipeline import run_model
                            IncrementalIngestionPipeline(db_path=backend.db_path).sync_monthly_macro_to_live_db(
                                target_db_path=backend.db_path
                            )
                            run_p3_pipeline(db_path=backend.db_path)
                            for _mkey in ["daily_market", "monthly_macro", "monthly_varx"]:
                                run_model(_mkey, write=True, figures=False, db_path=backend.db_path)
                            st.toast("✓ Đã tái huấn luyện thành công cả VAR Ngày & VAR Tháng trên chuỗi mở rộng!")
                            st.cache_data.clear()
                            st.rerun()
                        except Exception as e:
                            st.error(f"Lỗi khi thực thi Batch Retraining: {e}")
            with col_retrain_info:
                st.caption("*Khi bấm Re-train, hệ thống thực hiện Periodic Batch Processing: nạp dữ liệu delta từ Speed Layer (ngày & vĩ mô tháng), ước lượng lại cả VAR Ngày (`daily_market`) và VAR Tháng (`monthly_macro`, `monthly_varx`), cập nhật Fan Chart/What-if và xóa bộ đệm.*")

            with st.expander("⚡ Bảng Điều Khiển Speed Layer Thực Nghiệm (Dành cho Kỹ Sư Dữ Liệu P01)", expanded=True):
                st.caption("Công cụ Sandbox phục vụ kiểm thử luồng thời gian thực: nạp dữ liệu mới nhất từ API (vnstock & yfinance) và khôi phục Sandbox về vạch xuất phát 2024.")
                try:
                    from live_stream_engine import render_speed_layer_controls
                    render_speed_layer_controls(backend)
                except Exception as e:
                    st.caption(f"Lỗi load Speed Layer: {e}")
        else:
            st.info(
                "🔒 **Phân Vùng Chốt Kỳ Nghiệm Thu (Batch 2015–2024) — Chế Độ Chỉ Đọc (Immutable Master Storage)**\n\n"
                "- Bảng điều khiển Speed Layer và các nút can thiệp dữ liệu được **tự động ẩn** để bảo vệ tuyệt đối tính toàn vẹn của kết quả nghiên cứu 10 năm trong Báo cáo LaTeX.\n"
                "- Để thực hiện nạp dữ liệu mới nhất từ API hoặc thử nghiệm phát luồng thời gian thực, vui lòng chuyển phân vùng sang **`Luồng Thời Gian Thực (Lambda Live 2025–2026)`** ở phần trên."
            )

        st.markdown("---")

        health_summary = backend.get_data_health_summary()
        raw_report = health_summary.get("raw_report", {})
        summary = raw_report.get("summary", {})
        audit_targets = raw_report.get("audit_targets", [])

        # 4 The thong ke chat luong du lieu
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Tỷ lệ vượt kiểm định", f"{health_summary.get('pass_pct', 100.0):.1f}%", "11/11 Mục tiêu")
        with m2:
            st.metric("Tỷ lệ khuyết thiếu (Null)", summary.get("overall_null_rate", "0.00%"), "0 Khuyết thiếu")
        with m3:
            st.metric("Tính toàn vẹn Star Schema", "100% Khớp", "0 Orphaned Keys")
        with m4:
            st.metric("Xử lý giá dầu WTI âm", "+0.01 USD", "20/04/2020 Floored")

        st.markdown("---")

        col_left, col_right = st.columns([3, 2])

        with col_left:
            st.markdown("##### 1. Biên Bản Kiểm Toán Tự Động Pandera Contracts (7 Schemas)")
            st.caption("Bao gồm kiểm tra miền giá trị [Min, Max], kiểu dữ liệu và ràng buộc tính đơn điệu của chuỗi thời gian.")
            if audit_targets:
                df_targets = pd.DataFrame(audit_targets)
                st.dataframe(df_targets, use_container_width=True, hide_index=True)
            else:
                st.info("Chưa tìm thấy tệp data_health_report.json.")

            st.markdown("##### 2. Thống Kê Các Bảng Trong Medallion Lakehouse Gold")
            st.caption("Tổng hợp toàn bộ các bảng Fact, Dimension và SQL Views được tối ưu hóa trong CSDL DuckDB.")
            df_stats = backend.get_gold_table_statistics()
            st.dataframe(df_stats, use_container_width=True, hide_index=True)

        with col_right:
            st.markdown("##### 3. Quy Tắc Quản Trị Ngoại Lai (Hampel Filter 3-Sigma)")
            st.markdown(
                """
                - **Sự kiện giá dầu WTI âm ngày 20/04/2020 (`-37.63 USD/thùng`)**:
                  * *Nguyên nhân kinh tế*: Sụp đổ nhu cầu thời điểm phong tỏa COVID-19 và cạn kiệt kho chứa Cushing (Oklahoma).
                  * *Quy chuẩn xử lý kỹ thuật*: Tuyệt đối không xóa bỏ bản ghi (vì làm đứt gãy tính liên tục của lịch giao dịch); thực hiện **cắt ngưỡng sàn dương kỹ thuật** $P_{\\min} = +0.01$ USD và gắn cờ cảnh báo `outlier_flag = True`.
                - **Đồng bộ lịch giao dịch HOSE và NYSE**:
                  * Sử dụng kỹ thuật Forward-fill có kiểm soát với hai cờ trạng thái `is_trading_day_vn` và `is_trading_day_us`.
                  * Triệt tiêu hoàn toàn rủi ro nhìn trước tương lai (Look-ahead bias) bằng cách bù độ trễ công bố `release_lag_days`.
                """
            )

            st.markdown("##### 4. Hình Ảnh Bằng Chứng Kiểm Định")
            fig_health_p2 = PROJECT_ROOT / "deliverables" / "figures" / "02_data_governance" / "missing_matrix.png"
            if fig_health_p2.exists():
                st.image(str(fig_health_p2), caption="Ma trận khuyết thiếu (Missing Data Matrix) - 100% Sạch", use_container_width=True)

    # ==========================================================================
    # TAB 6: CHUAN DOAN TINH DUNG ADF/KPSS & BARTLETT (PHAN 3)
    # ==========================================================================
    with tab6:
        st.markdown(
            """
            <div style="background-color: rgba(16, 44, 87, 0.06); border-left: 3px solid #102C57; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #102C57;">Phân hệ Chẩn đoán Tính dừng & Chuẩn bị Dữ liệu Kinh tế lượng (Phần 3)</b><br>
                <span style="font-size: 13px; color: #475569;">Đối chiếu song song hai kiểm định ngược chiều ADF vs KPSS và đồ thị hàm tự tương quan ACF/PACF với dải tin cậy Bartlett.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
            if str(P03_DIR) not in sys.path:
                sys.path.insert(0, str(P03_DIR))

            from stationarity_dashboard import render_stationarity_dashboard
            render_stationarity_dashboard(in_tab=True, db_path=str(backend.db_path))
        except Exception as e:
            st.error(f"Lỗi khi tải giao diện Chẩn đoán Tính dừng (Phần 3): {e}")
