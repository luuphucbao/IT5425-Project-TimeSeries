# ==============================================================================
# TỆP: src/08_web_dashboard/tabs_governance.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Luồng 2 Tab Chế độ Quản trị Kỹ thuật (Tab 5 Lambda/Pandera & Tab 6 ADF/KPSS, nút Retrain VAR).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P8-RETRAIN-TRIGGER] Tab 5–6 quản trị Lambda & luồng bấm Retrain VAR (P1 -> P3 -> P5)
# ==============================================================================
# tabs_governance.py - Chế độ 2: Quản trị Kỹ thuật, Kiểm định Chất lượng Dữ liệu & Chẩn đoán Thống kê
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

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
        GOVERNANCE_STEPS,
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
    GOVERNANCE_STEPS = _mod.GOVERNANCE_STEPS

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

from ui_components import render_section_nav
from data_backend import (
    cached_drift_alerts,
    cached_governance_integrity,
    cached_lambda_status,
    cached_table_statistics,
)


def _render_tab5_lakehouse(backend: Any, dark_mode: bool) -> None:
    """Tab 5: Quản trị vòng đời Lambda, Pandera Health và toàn vẹn Star Schema."""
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
    # QUẢN TRỊ VÒNG ĐỜI LAMBDA (WATERMARK, DRIFT DETECTION & RETRAINING)
    # ----------------------------------------------------------------------
    st.markdown("##### Quản Trị Vòng Đời Kiến Trúc Lambda (Watermark & Drift Monitor)")

    # Bộ chuyển đổi Không gian Dữ liệu (Audit Snapshot 2024 vs Speed Layer Live)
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
    lambda_status = cached_lambda_status(backend)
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
        drift_alerts, drift_error = cached_drift_alerts(backend)
        n_alerts = len(drift_alerts)
        has_retrained = any(a.get("is_retrained", False) for a in drift_alerts)
        if n_alerts > 0:
            if has_retrained:
                st.metric("Cảnh báo Sốc & Drift", f"{n_alerts} cảnh báo", "Đã hấp thụ vào VAR", delta_color="normal")
            else:
                st.metric("Cảnh báo Sốc & Drift", f"{n_alerts} cảnh báo", "MAD > 2.5 | KS-test (Chờ Retrain)", delta_color="inverse")
        else:
            st.metric("Cảnh báo Sốc & Drift", "0 cảnh báo", "Ổn định", delta_color="normal")

    if drift_error:
        st.error(f"Không tính được Model Drift: {drift_error}")

    # Hiển thị cảnh báo trôi dạt phân phối (Model Drift) nếu có
    if drift_alerts:
        for alert in drift_alerts:
            sev_icon = "[CRITICAL]" if alert["severity"] == "CRITICAL" else "[WARNING]"
            ks_info = (
                f" | KS p={alert['ks_pvalue']:.4f} (n={alert['live_sessions']})"
                if alert.get("ks_pvalue") is not None
                else ""
            )
            detail_line = (
                f"*(Lợi suất 30p: {alert['return_30d_pct']:+.1f}% | "
                f"Z-MAD: {alert.get('mad_z', 0.0):+.2f}{ks_info} | Giá hiện tại: {alert['latest_price']:,.0f})*"
            )
            st.warning(
                f"**{sev_icon} [{alert['symbol']}]**: {alert['message']} {detail_line}\n\n"
                f"**Khuyến nghị:** {alert['recommendation']}"
            )
    elif current_active == TIMELINE_LIVE and pending_sessions == 0 and s_wm > "2024-12-31":
        st.success(
            f"✓ **Mô hình VAR đã tái huấn luyện đồng bộ đến mốc `{b_wm}`** "
            f"(0 phiên delta chờ xử lý — không phát hiện Model Drift mới)."
        )

    if current_active == TIMELINE_LIVE:
        col_retrain_btn, col_retrain_info = st.columns([1, 2])
        with col_retrain_btn:
            if st.button("Kích hoạt Tái Huấn Luyện Batch (Retrain VAR)", width="stretch", help="Dong bo vi mo thang va tai uoc luong ca mo hinh VAR Ngay & VAR Thang tren chuoi mo rong 2015-2026"):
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
                        st.toast("Đã tái huấn luyện thành công cả VAR Ngày & VAR Tháng trên chuỗi mở rộng!")
                        st.cache_data.clear()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Lỗi khi thực thi Batch Retraining: {e}")
        with col_retrain_info:
            st.caption("*Khi bấm Re-train, hệ thống thực hiện Periodic Batch Processing: nạp dữ liệu delta từ Speed Layer (ngày & vĩ mô tháng), ước lượng lại cả VAR Ngày (`daily_market`) và VAR Tháng (`monthly_macro`, `monthly_varx`), cập nhật Fan Chart/What-if và xóa bộ đệm.*")

        with st.expander("Bảng Điều Khiển Speed Layer Thực Nghiệm (Dành cho Kỹ Sư Dữ Liệu P01)", expanded=True):
            st.caption("Công cụ Sandbox phục vụ kiểm thử luồng thời gian thực: nạp dữ liệu mới nhất từ API (vnstock & yfinance) và khôi phục Sandbox về vạch xuất phát 2024.")
            try:
                from live_stream_engine import render_speed_layer_controls
                render_speed_layer_controls(backend)
            except Exception as e:
                st.caption(f"Lỗi load Speed Layer: {e}")
    else:
        st.info(
            "**Phân Vùng Chốt Kỳ Nghiệm Thu (Batch 2015–2024) — Chế Độ Chỉ Đọc (Immutable Master Storage)**\n\n"
            "- Bảng điều khiển Speed Layer và các nút can thiệp dữ liệu được **tự động ẩn** để bảo vệ tuyệt đối tính toàn vẹn của kết quả nghiên cứu 10 năm trong Báo cáo LaTeX.\n"
            "- Để thực hiện nạp dữ liệu mới nhất từ API hoặc thử nghiệm phát luồng thời gian thực, vui lòng chuyển phân vùng sang **`Luồng Thời Gian Thực (Lambda Live 2025–2026)`** ở phần trên."
        )

    st.markdown("---")

    health_summary = backend.get_data_health_summary()
    raw_report = health_summary.get("raw_report", {})
    summary = raw_report.get("summary", {})
    audit_targets = raw_report.get("audit_targets", [])

    # 4 thẻ thống kê chất lượng dữ liệu — lấy từ báo cáo Pandera (P2) và truy vấn SQL trực tiếp
    integrity = cached_governance_integrity(backend)
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        if health_summary.get("available"):
            st.metric(
                "Tỷ lệ vượt kiểm định",
                f"{health_summary['pass_pct']:.1f}%",
                f"{health_summary['passed_targets']}/{health_summary['total_targets']} mục tiêu",
                delta_color="off",
            )
        else:
            st.metric("Tỷ lệ vượt kiểm định", "N/A", "Chưa có báo cáo Pandera", delta_color="off")
    with m2:
        st.metric("Tỷ lệ khuyết thiếu (Null)", str(summary.get("overall_null_rate", "N/A")), "Theo báo cáo P2", delta_color="off")
    with m3:
        n_orphan = integrity["orphan_keys"]
        st.metric(
            "Toàn vẹn Star Schema",
            "100% khớp" if n_orphan == 0 else f"{n_orphan} khóa mồ côi",
            f"{integrity['fact_rows']:,} bản ghi fact được kiểm tra",
            delta_color="off",
        )
    with m4:
        if integrity["oil_min_value"] is not None:
            st.metric(
                "Giá dầu WTI thấp nhất",
                f"{integrity['oil_min_value']:+.2f} USD",
                f"{integrity['oil_min_date']} · {integrity['outlier_rows']} bản ghi gắn cờ ngoại lai",
                delta_color="off",
            )
        else:
            st.metric("Giá dầu WTI thấp nhất", "N/A", "Không có dữ liệu OIL_WTI", delta_color="off")

    st.markdown("---")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown("##### 1. Biên Bản Kiểm Toán Tự Động Pandera Contracts (7 Schemas)")
        st.caption("Bao gồm kiểm tra miền giá trị [Min, Max], kiểu dữ liệu và ràng buộc tính đơn điệu của chuỗi thời gian.")
        if audit_targets:
            df_targets = pd.DataFrame(audit_targets)
            st.dataframe(df_targets, width="stretch", hide_index=True)
        else:
            st.info("Chưa tìm thấy tệp data_health_report.json.")

        st.markdown("##### 2. Thống Kê Các Bảng Trong Medallion Lakehouse Gold")
        st.caption("Tổng hợp toàn bộ các bảng Fact, Dimension và SQL Views được tối ưu hóa trong CSDL DuckDB.")
        df_stats = cached_table_statistics(backend)
        st.dataframe(df_stats, width="stretch", hide_index=True)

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
            st.image(str(fig_health_p2), caption="Ma trận khuyết thiếu (Missing Data Matrix) — ảnh xuất bởi Phần 2", width="stretch")


def _render_tab6_stationarity(backend: Any, dark_mode: bool) -> None:
    """Tab 6: Chẩn đoán tính dừng ADF/KPSS & Bartlett (Phần 3)."""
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


# [P8-RETRAIN-TRIGGER] Tab 5–6 quản trị Lambda & luồng bấm Retrain VAR (P1 -> P3 -> P5)
def render_technical_governance_tabs(
    backend: Any,
    dark_mode: bool = False,
) -> None:
    """
    Chế độ Quản trị Kỹ thuật (chỉ vai trò admin):
    Tab 5 (Lakehouse, Watermark Lambda, Pandera) và Tab 6 (ADF/KPSS). Chỉ Tab đang chọn được thực thi.
    """
    if not HAS_STREAMLIT:
        return

    current = render_section_nav(GOVERNANCE_STEPS, state_key="nav_governance")
    if current == "tab5":
        _render_tab5_lakehouse(backend, dark_mode)
    else:
        _render_tab6_stationarity(backend, dark_mode)
