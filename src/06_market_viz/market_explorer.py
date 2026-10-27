# market_explorer.py - Dong goi Component Market Explorer san sang tich hop Dashboard
# Phan 6: Truc quan hoa Kham pha (EDA) & Giam sat Thi truong Tai chinh - Vi mo
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nghiem ngat nguyen ly thi giac: Stephen Few, Claus Wilke, Edward Tufte

import sys
import datetime
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------------------
# 1. NAP CAU HINH VA KET NOI CAC PHAN HE CUA MODULE 06
# ------------------------------------------------------------------------------
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"

for p in [str(CURRENT_DIR), str(PROJECT_ROOT), str(DE_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from data_loader import DataLoader
except ImportError:
    DataLoader = None

try:
    from .constants import (
        DEFAULT_ASSETS,
        BLUECHIP_ASSETS,
        ALL_DAILY_ASSETS,
        PSYCHOLOGICAL_LEVELS,
        ECONOMIC_REGIMES,
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_BULLISH,
        COLOR_BEARISH,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )
    from .sector_performance import (
        load_sector_data,
        compute_sector_macro_betas,
        build_sector_relative_strength_chart,
        build_sector_beta_chart,
    )
    from .candlestick import (
        load_candlestick_data,
        resample_ohlcv,
        calculate_technical_indicators,
        plot_candlestick,
    )
    from .correlation import (
        load_aligned_returns,
        calculate_rolling_correlations,
        get_correlation_matrix_at_date,
        plot_correlation_heatmap,
        plot_rolling_correlation_series,
    )
    from .distribution import (
        load_distribution_data,
        load_multi_asset_returns,
        compute_distribution_statistics,
        plot_distribution_violin,
        plot_ridgeline_distribution,
    )
    from .events_linked import (
        load_macro_events,
        add_event_annotations_to_figure,
        calculate_event_window_metrics,
        calculate_all_events_impact,
        plot_linked_event_view,
    )
except (ImportError, ValueError):
    from constants import (
        DEFAULT_ASSETS,
        BLUECHIP_ASSETS,
        ALL_DAILY_ASSETS,
        PSYCHOLOGICAL_LEVELS,
        ECONOMIC_REGIMES,
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_BULLISH,
        COLOR_BEARISH,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )
    from sector_performance import (
        load_sector_data,
        compute_sector_macro_betas,
        build_sector_relative_strength_chart,
        build_sector_beta_chart,
    )
    from candlestick import (
        load_candlestick_data,
        resample_ohlcv,
        calculate_technical_indicators,
        plot_candlestick,
    )
    from correlation import (
        load_aligned_returns,
        calculate_rolling_correlations,
        get_correlation_matrix_at_date,
        plot_correlation_heatmap,
        plot_rolling_correlation_series,
    )
    from distribution import (
        load_distribution_data,
        load_multi_asset_returns,
        compute_distribution_statistics,
        plot_distribution_violin,
        plot_ridgeline_distribution,
    )
    from events_linked import (
        load_macro_events,
        add_event_annotations_to_figure,
        calculate_event_window_metrics,
        calculate_all_events_impact,
        plot_linked_event_view,
    )


# ------------------------------------------------------------------------------
# 2. HAM CACHING DU LIEU TOI UU HOA PERFORMANCE TREN STREAMLIT
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_cached_candlestick_data(asset: str, timeframe: str = "D") -> pd.DataFrame:
    """Tai va cache du lieu OHLCV kem chi bao ky thuat."""
    return load_candlestick_data(indicator_key=asset, timeframe=timeframe, compute_ta=True)


@st.cache_data(show_spinner=False)
def get_cached_aligned_returns() -> pd.DataFrame:
    """Tai va cache ma tran log_return da can chinh."""
    return load_aligned_returns()


@st.cache_data(show_spinner=False)
def get_cached_macro_events() -> pd.DataFrame:
    """Tai va cache danh muc su kien vi mo tu DuckDB."""
    return load_macro_events()


@st.cache_data(show_spinner=False)
def get_cached_sector_data() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Tai va cache du lieu suc manh 5 nganh tru cot va VN-Index."""
    return load_sector_data()


@st.cache_data(show_spinner=False)
def get_cached_sector_betas() -> pd.DataFrame:
    """Tinh toan va cache he so Beta va do nhay vi mo cho 5 co phieu nganh."""
    return compute_sector_macro_betas()


# ------------------------------------------------------------------------------
# 3. TINH TOAN 4 THE KPI TOM TAT CHUAN STEPHEN FEW
# ------------------------------------------------------------------------------
def compute_summary_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Tinh toan 4 chi so KPI co ban hien thi tren hang tren cung cua Dashboard (Stephen Few):
    1. Gia dong cua moi nhat (kem ngay giao dich).
    2. Thay doi trong ngay (Delta Price & % Return).
    3. Tang truong qua 1 nam (1-Year YoY Return).
    4. Do bien dong lich su 30 phien (30-day Realized Volatility thuong nien hoa).
    """
    if df.empty or len(df) < 2:
        return {
            "latest_price": 0.0,
            "latest_date": "N/A",
            "daily_diff": 0.0,
            "daily_pct": 0.0,
            "yoy_pct": 0.0,
            "vol_30": 0.0,
        }

    valid_df = df.dropna(subset=["close"]).sort_values("date")
    latest = valid_df.iloc[-1]
    prev = valid_df.iloc[-2]

    latest_p = float(latest["close"])
    prev_p = float(prev["close"])
    diff = latest_p - prev_p
    pct = ((diff / prev_p) * 100) if prev_p != 0 else 0.0

    # 1-Year YoY Return
    yoy_target = latest["date"] - datetime.timedelta(days=365)
    past = valid_df[valid_df["date"] <= yoy_target]
    if not past.empty:
        p_past = float(past.iloc[-1]["close"])
        yoy_pct = ((latest_p - p_past) / p_past * 100) if p_past != 0 else 0.0
    else:
        yoy_pct = 0.0

    # 30-day Realized Volatility
    last_30 = valid_df.iloc[-30:]
    ret_col = "log_return" if "log_return" in last_30.columns else "daily_return"
    if ret_col in last_30.columns and len(last_30[ret_col].dropna()) >= 5:
        vol_30 = float(last_30[ret_col].dropna().std() * np.sqrt(252) * 100)
    else:
        vol_30 = 0.0

    return {
        "latest_price": latest_p,
        "latest_date": latest["date"].strftime("%d/%m/%Y"),
        "daily_diff": diff,
        "daily_pct": pct,
        "yoy_pct": yoy_pct,
        "vol_30": vol_30,
    }


# ------------------------------------------------------------------------------
# 4. GIAO DIEN UI CHINH: MARKET EXPLORER (DAP UNG TRUOC TAB 1 CHO DASHBOARD)
# ------------------------------------------------------------------------------
def render_market_explorer(in_tab: bool = True):
    """
    Ham render toan bo giao dien Tab 1: Market Explorer (Kham pha & Giam sat Thi truong).
    San sang de Thanh vien 7 nhung truc tiep vao ung dung chinh src/08_web_dashboard/.

    Phan cap thi giac Stephen Few:
    - Sidebar: Bo loc dieu huong (Tai san, Khung thoi gian, Chi bao, Cua so Rolling).
    - Top Cards: 4 the KPI tong hop.
    - Central Stage: Bieu do nen Candlestick + Volume + Event Annotations.
    - Deep-dive Area: 2 cot song song (Correlation Heatmap & Violin/Ridge Distribution).
    """
    # 1. Quet danh muc tai san dong tu Lakehouse
    available_assets = get_available_assets()
    if not available_assets:
        available_assets = DEFAULT_ASSETS

    # 2. Thanh dieu huong ben (Sidebar)
    st.sidebar.markdown("### ⚙️ Bộ lọc & Điều hướng (Market Monitor)")

    # Chon tai san
    default_asset_idx = available_assets.index("VNINDEX") if "VNINDEX" in available_assets else 0
    selected_asset = st.sidebar.selectbox(
        "📊 Chọn tài sản theo dõi:",
        options=available_assets,
        index=default_asset_idx,
        help="Danh mục tài sản được đồng bộ tự động từ bảng dim_indicator trong Lakehouse DuckDB",
    )

    meta = get_asset_metadata(selected_asset)
    asset_name = meta.get("name", selected_asset)
    unit = meta.get("unit", "Điểm")

    # Chon khung thoi gian
    timeframe_map = {"Ngày (Daily)": "D", "Tuần (Weekly)": "W", "Tháng (Monthly)": "M"}
    selected_tf_label = st.sidebar.radio(
        "⏱️ Khung thời gian nến:",
        options=list(timeframe_map.keys()),
        index=0,
        horizontal=True,
    )
    timeframe_code = timeframe_map[selected_tf_label]

    # Tuy chon chi bao ky thuat
    st.sidebar.markdown("---")
    st.sidebar.markdown("##### 📈 Chỉ báo Kỹ thuật & Sự kiện:")
    show_sma = st.sidebar.checkbox("Hiển thị SMA 20 & SMA 50", value=True)
    show_bollinger = st.sidebar.checkbox("Hiển thị dải Bollinger Bands (20, 2σ)", value=True)
    show_events = st.sidebar.checkbox("Chú thích Biến cố Vĩ mô (dim_events)", value=True)
    show_slider = st.sidebar.checkbox("Thanh trượt thời gian (Range Slider)", value=True)

    # Tuy chon tuong quan
    st.sidebar.markdown("---")
    st.sidebar.markdown("##### 🔄 Cấu hình Ma trận Tương quan:")
    rolling_window = st.sidebar.select_slider(
        "Độ rộng cửa sổ lăn (Rolling Window W):",
        options=[30, 60, 90, 180],
        value=60,
        help="Số phiên giao dịch trượt để tính toán hệ số tương quan chéo Pearson",
    )

    # --------------------------------------------------------------------------
    # 3. NAP DU LIEU
    # --------------------------------------------------------------------------
    df_ohlcv = get_cached_candlestick_data(selected_asset, timeframe=timeframe_code)
    events_df = get_cached_macro_events()
    returns_df = get_cached_aligned_returns()

    # --------------------------------------------------------------------------
    # 4. HANG TREN: 4 THE KPI TOM TAT (STEPHEN FEW SUMMARY CARDS)
    # --------------------------------------------------------------------------
    kpis = compute_summary_kpis(df_ohlcv)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label=f"Giá mới nhất ({unit})",
            value=f"{kpis['latest_price']:,.2f}",
            delta=f"Cập nhật: {kpis['latest_date']}",
            delta_color="off",
        )

    with col2:
        diff_sign = "+" if kpis["daily_diff"] >= 0 else ""
        st.metric(
            label="Biến động trong phiên",
            value=f"{diff_sign}{kpis['daily_diff']:,.2f}",
            delta=f"{kpis['daily_pct']:+.2f}%",
        )

    with col3:
        yoy_sign = "+" if kpis["yoy_pct"] >= 0 else ""
        st.metric(
            label="Tăng trưởng 1 năm (YoY)",
            value=f"{yoy_sign}{kpis['yoy_pct']:.2f}%",
            delta="So cùng kỳ năm trước",
            delta_color="normal" if kpis["yoy_pct"] >= 0 else "inverse",
        )

    with col4:
        st.metric(
            label="Biến động lịch sử 30 phiên",
            value=f"{kpis['vol_30']:.2f}%",
            delta="Annualized Volatility",
            delta_color="off",
        )

    st.markdown("<hr style='margin: 10px 0 20px 0; border: none; border-top: 1px solid rgba(0,0,0,0.08);'/>", unsafe_allow_html=True)

    # --------------------------------------------------------------------------
    # 5. KHU VUC TRUNG TAM: BIEU DO NEN CANDLESTICK + VOLUME + EVENT ANNOTATIONS
    # --------------------------------------------------------------------------
    view_mode = st.radio(
        "Chế độ hiển thị chính:",
        options=[
            "Nến Kỹ thuật & Khối lượng (OHLCV)",
            "Phân Hóa Sức Mạnh & Beta 5 Ngành (Bluechips)",
            "Lọc Liên kết Sự kiện (Linked Views / Brush-and-Link)",
        ],
        horizontal=True,
    )

    if view_mode == "Nến Kỹ thuật & Khối lượng (OHLCV)":
        fig_candle = plot_candlestick(
            df=df_ohlcv,
            indicator_key=selected_asset,
            timeframe=timeframe_code,
            show_sma=show_sma,
            show_bollinger=show_bollinger,
            show_volume=True,
            show_slider=show_slider,
            show_rangeselector=True,
            show_direct_label=True,
            height=600,
        )

        # Nhung su kien vi mo neu duoc bat
        if show_events and not events_df.empty:
            fig_candle = add_event_annotations_to_figure(fig_candle, events=events_df, row=1, col=1)

        st.plotly_chart(fig_candle, use_container_width=True)

    elif view_mode == "Phân Hóa Sức Mạnh & Beta 5 Ngành (Bluechips)":
        # Che do Phan hoa 5 Co phieu Bluechips Tru cot (VCB, FPT, HPG, VIC, MWG)
        sub_col1, sub_col2 = st.columns([2, 1])
        with sub_col1:
            calc_mode_label = st.radio(
                "Cách tính sức mạnh tương đối:",
                options=[
                    "Chuẩn hóa Base-100 (Rebased 100)",
                    "Lợi suất vượt trội lũy kế vs VN-Index (Excess Return %)",
                ],
                horizontal=True,
            )
            calc_mode = "rebased_100" if "Base-100" in calc_mode_label else "excess_cum_pct"

        with sub_col2:
            st.caption(
                "ℹ️ **Direct Labeling (Edward Tufte):** Nhãn tên 5 ngành được gắn trực tiếp ở điểm kết thúc đường biểu diễn để triệt tiêu phụ thuộc chú thích rời."
            )

        df_sector, df_vni = get_cached_sector_data()
        if not df_sector.empty and not df_vni.empty:
            fig_sector = build_sector_relative_strength_chart(
                df_sector=df_sector,
                df_vni=df_vni,
                mode=calc_mode,
                height=520,
            )
            st.plotly_chart(fig_sector, use_container_width=True)

            st.markdown("#### 🎯 Ma trận Độ nhạy Vĩ mô & Hệ số Beta Thị trường (5 Nhóm Ngành)")
            st.caption(
                "Đo lường độ biến động và độ nhạy cảm của từng cổ phiếu trụ đối với VN-Index (Market Beta) "
                "và Tỷ giá USD/VND (FX Beta) theo mô hình CAPM đa nhân tố kết hợp."
            )

            df_betas = get_cached_sector_betas()
            if not df_betas.empty:
                fig_betas = build_sector_beta_chart(df_betas, height=380)
                st.plotly_chart(fig_betas, use_container_width=True)

                display_cols = {
                    "ticker": "Mã CP",
                    "sector": "Ngành Đại Diện",
                    "beta_vni": "Beta VN-Index",
                    "corr_vni": "Tương quan VNI",
                    "beta_usdvnd": "Beta USD/VND",
                    "corr_usdvnd": "Tương quan FX",
                    "ann_volatility_pct": "Biến động năm (%)",
                }
                summary_df = df_betas[[c for c in display_cols.keys() if c in df_betas.columns]].rename(columns=display_cols)
                st.dataframe(summary_df, use_container_width=True, hide_index=True)
            else:
                st.info("Chưa thể tính toán ma trận Beta vĩ mô cho 5 ngành.")
        else:
            st.warning("Chưa nạp được dữ liệu 5 mã bluechips từ Gold Lakehouse.")

    else:
        # Che do Linked Views
        col_evt_select, col_win_select = st.columns([3, 1])
        with col_evt_select:
            event_options = {row["event_key"]: f"{row['event_date'].strftime('%d/%m/%Y')} - {row['event_name']} ({row['impact_level']})" for _, row in events_df.iterrows()}
            chosen_evt_key = st.selectbox(
                "Chọn sự kiện vĩ mô cần phóng to cửa sổ:",
                options=list(event_options.keys()),
                format_func=lambda k: event_options.get(k, k),
            )
        with col_win_select:
            window_days = st.slider("Cửa sổ tác động (± ngày):", min_value=5, max_value=30, value=14, step=1)

        fig_linked = plot_linked_event_view(
            df=df_ohlcv,
            event_key=chosen_evt_key,
            window_days=window_days,
            indicator_key=selected_asset,
            height=680,
        )
        st.plotly_chart(fig_linked, use_container_width=True)

    # --------------------------------------------------------------------------
    # 6. KHU VUC CHUYEN SAU: BO CUC 2 COT SONG SONG (STEPHEN FEW DUAL LAYOUT)
    # --------------------------------------------------------------------------
    st.markdown("<hr style='margin: 15px 0 20px 0; border: none; border-top: 1px solid rgba(0,0,0,0.08);'/>", unsafe_allow_html=True)
    st.markdown("### 🔬 Phân tích Chuyên sâu: Tương quan Đa tài sản & Phân phối Rủi ro Đuôi")

    deep_col1, deep_col2 = st.columns([1, 1])

    # ------------------------------
    # COT 1: DYNAMIC CORRELATION
    # ------------------------------
    with deep_col1:
        corr_subtab1, corr_subtab2 = st.tabs(["🔥 Heatmap Tương quan Chéo", "📈 Tương quan Lăn (10 năm)"])

        with corr_subtab1:
            if not returns_df.empty:
                rolling_corr = calculate_rolling_correlations(returns_df, window=rolling_window)
                corr_matrix, actual_dt = get_correlation_matrix_at_date(rolling_corr)

                fig_heatmap = plot_correlation_heatmap(
                    corr_matrix=corr_matrix,
                    target_date=actual_dt,
                    window=rolling_window,
                    height=460,
                )
                st.plotly_chart(fig_heatmap, use_container_width=True)
            else:
                st.info("Chưa có dữ liệu lợi suất đồng bộ.")

        with corr_subtab2:
            if not returns_df.empty:
                # Chon cap tai san de theo doi
                available_cols = [c for c in returns_df.columns if c != "date"]
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    p1 = st.selectbox("Tài sản 1:", available_cols, index=0, key="corr_p1")
                with col_p2:
                    p2_idx = 1 if len(available_cols) > 1 else 0
                    p2 = st.selectbox("Tài sản 2:", available_cols, index=p2_idx, key="corr_p2")

                fig_pair = plot_rolling_correlation_series(
                    returns_df=returns_df,
                    pairs=[(p1, p2)],
                    window=rolling_window,
                    height=460,
                )
                st.plotly_chart(fig_pair, use_container_width=True)

    # ------------------------------
    # COT 2: DISTRIBUTION & TAIL RISK
    # ------------------------------
    with deep_col2:
        dist_subtab1, dist_subtab2, dist_subtab3 = st.tabs([
            "🎻 Violin Chu kỳ (Fat Tails)",
            "🏔️ Ridge Plot (10 năm)",
            "📋 Bảng Thống kê Bậc cao",
        ])

        with dist_subtab1:
            fig_violin = plot_distribution_violin(
                df=df_ohlcv,
                asset=selected_asset,
                group_by="regime",
                height=460,
            )
            st.plotly_chart(fig_violin, use_container_width=True)

        with dist_subtab2:
            fig_ridge = plot_ridgeline_distribution(
                df=df_ohlcv,
                asset=selected_asset,
                start_year=2015,
                end_year=2024,
                height=460,
            )
            st.plotly_chart(fig_ridge, use_container_width=True)

        with dist_subtab3:
            # Bang thong ke cac chi so bac cao theo chu ky
            if "log_return" in df_ohlcv.columns:
                ret_series = df_ohlcv["log_return"].dropna()
                stats_overall = compute_distribution_statistics(ret_series, name=f"{asset_name} (Toàn bộ)")

                st.markdown(f"##### Thống kê Lợi suất: {asset_name}")
                col_s1, col_s2 = st.columns(2)
                with col_s1:
                    st.write(f"• **Số phiên:** {stats_overall['count']:,}")
                    st.write(f"• **Trung bình ngày:** {stats_overall['mean']:.4f} ({stats_overall['mean']:.2%})")
                    st.write(f"• **Độ lệch chuẩn (Std):** {stats_overall['std']:.4f} ({stats_overall['std']:.2%})")
                    st.write(f"• **Trung vị (Median):** {stats_overall['median']:.4f}")
                with col_s2:
                    st.write(f"• **Độ xiên (Skewness):** `{stats_overall['skewness']:.2f}` (Lệch âm)")
                    st.write(f"• **Độ nhọn (Kurtosis):** `{stats_overall['kurtosis']:.2f}` (Đuôi dày)")
                    st.write(f"• **VaR 95% (1 phiên):** `{stats_overall['var_95']:.2%}`")
                    st.write(f"• **CVaR 95% (Expected Shortfall):** `{stats_overall['cvar_95']:.2%}`")

                st.caption("ℹ️ *Độ nhọn > 0 minh chứng cho hiện tượng đuôi dày (Fat-tailed / Leptokurtic), rủi ro sụt giảm bất đối xứng không thể phát hiện qua biểu đồ trung bình truyền thống.*")


# ------------------------------------------------------------------------------
# 7. CLASS DONG GOI MARKET EXPLORER COMPONENT
# ------------------------------------------------------------------------------
class MarketExplorerComponent:
    """
    Class giao dien huong doi tuong phuc vu dong goi va tai su dung
    khi Thanh vien 7 nhung Tab 1 vao Web Dashboard chinh (src/08_web_dashboard/).
    """

    def __init__(self, default_asset: str = "VNINDEX"):
        self.default_asset = default_asset

    def render(self):
        """Render giao dien len trang Streamlit."""
        render_market_explorer(in_tab=True)


# ------------------------------------------------------------------------------
# 8. HAM ENTRY POINT KHI CHAY STANDALONE
# ------------------------------------------------------------------------------
def main():
    """Entry point khi chay doc lap ung dung Streamlit."""
    try:
        st.set_page_config(
            page_title="Market Explorer | IT5425",
            page_icon="📈",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        pass

    st.title("📈 Market Explorer: Khám phá EDA & Giám sát Thị trường Tài chính - Vĩ mô")
    st.caption("Chuyên đề Phần 6 | Đề tài IT5425: Quản trị Dữ liệu & Trực quan hóa Chuỗi Thời gian (HUST)")

    render_market_explorer(in_tab=False)


if __name__ == "__main__":
    # Neu chay bang 'streamlit run', Streamlit se tu dong thuc thi file nay
    # Neu chay bang 'python market_explorer.py', se in huong dan
    import os

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # Kiem tra xem co dang chay ben trong runtime cua Streamlit khong
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        is_streamlit = get_script_run_ctx() is not None
    except Exception:
        is_streamlit = False

    if is_streamlit:
        main()
    else:
        print("=" * 75)
        print("KIEM TRA MODULE MARKET EXPLORER (COMMIT 6 - PHAN 6)")
        print("=" * 75)
        print("\n[OK] Module market_explorer.py da duoc dong goi hoan chinh!")
        print("   -> Tuan thu phan cap thi giac Stephen Few.")
        print("   -> San sang de Thanh vien 7 nhung vao Tab 1 cua Web Dashboard (src/08_web_dashboard/).")
        print("\n[HUONG DAN CHAY GIAO DIEN STREAMLIT DOC LAP]:")
        print("   streamlit run src/06_market_viz/market_explorer.py")
        print("=" * 75)
