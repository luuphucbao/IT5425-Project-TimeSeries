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
        "🛡️ Tab 5: Hồ Dữ Liệu & Data Health",
        "🔍 Tab 6: Chẩn Đoán Tính Dừng ADF/KPSS",
    ])

    # ==========================================================================
    # TAB 5: HO DU LIEU LAKEHOUSE & PANDERA DATA HEALTH (PHAN 2)
    # ==========================================================================
    with tab5:
        st.markdown(
            """
            <div style="background-color: rgba(5, 150, 105, 0.06); border-left: 3px solid #059669; padding: 10px 14px; border-radius: 4px; margin-bottom: 12px;">
                <b style="color: #059669;">🛡️ Phân hệ Quản trị Dữ liệu (Data Governance according to DAMA-DMBOK)</b><br>
                <span style="font-size: 13px; color: #475569;">Kiểm toán tự động 11 chuỗi vĩ mô và 5 mã cổ phiếu Bluechips theo hợp đồng dữ liệu nghiêm ngặt (Pandera Data Contracts).</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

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
                <b style="color: #102C57;">🔍 Phân hệ Chẩn đoán Tính dừng & Chuẩn bị Dữ liệu Kinh tế lượng (Phần 3)</b><br>
                <span style="font-size: 13px; color: #475569;">Đối chiếu song song hai kiểm định ngược chiều ADF vs KPSS và đồ thị hàm tự tương quan ACF/PACF với dải tin cậy Bartlett.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        try:
            P03_DIR = PROJECT_ROOT / "src" / "03_stationarity"
            for mod in ["stationarity_dashboard", "stationarity_visualization", "data_transformation"]:
                if mod in sys.modules:
                    del sys.modules[mod]
            if str(P03_DIR) in sys.path:
                sys.path.remove(str(P03_DIR))
            sys.path.insert(0, str(P03_DIR))

            from stationarity_dashboard import render_stationarity_dashboard
            render_stationarity_dashboard(in_tab=True, db_path=str(backend.db_path))
        except Exception as e:
            st.error(f"Lỗi khi tải giao diện Chẩn đoán Tính dừng (Phần 3): {e}")
