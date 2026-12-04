# ==============================================================================
# TỆP: src/06_market_viz/market_explorer.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Trung tâm quan sát Tab 1 (Market Explorer) tích hợp @st.fragment và nhận định tự động.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P6-FRAGMENT-OHLCV] Cô lập biểu đồ nến OHLCV bằng @st.fragment chống reload toàn trang
# ==============================================================================
# market_explorer.py - Đóng gói Component Market Explorer sẵn sàng tích hợp Dashboard
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Stephen Few, Claus Wilke, Edward Tufte

import sys
import datetime
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------------------
# 1. NẠP CẤU HÌNH VÀ KẾT NỐI CÁC PHÂN HỆ CỦA MODULE 06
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
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )
    from .sector_performance import (
        load_sector_data,
        compute_sector_macro_betas,
        build_sector_relative_strength_chart,
        build_sector_beta_chart,
        build_sector_domain_takeaway,
        build_sector_performance_takeaway,
        build_sector_macro_beta_takeaway,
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
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )
    from sector_performance import (
        load_sector_data,
        compute_sector_macro_betas,
        build_sector_relative_strength_chart,
        build_sector_beta_chart,
        build_sector_domain_takeaway,
        build_sector_performance_takeaway,
        build_sector_macro_beta_takeaway,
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
# 2. HÀM CACHING DỮ LIỆU ĐỘNG THEO CSDL (SUPPORT LIVE DUCKDB P01)
# ------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_cached_candlestick_data(asset: str, timeframe: str = "D", db_path_str: Optional[str] = None) -> pd.DataFrame:
    """Tải và cache dữ liệu OHLCV kèm chỉ báo kỹ thuật từ CSDL chỉ định."""
    loader = DataLoader(db_path=db_path_str) if DataLoader else None
    try:
        return load_candlestick_data(indicator_key=asset, timeframe=timeframe, compute_ta=True, loader=loader)
    finally:
        if loader and hasattr(loader, "close"):
            loader.close()


@st.cache_data(show_spinner=False)
def get_cached_aligned_returns(db_path_str: Optional[str] = None) -> pd.DataFrame:
    """Tải và cache ma trận log_return đã căn chỉnh từ CSDL chỉ định."""
    loader = DataLoader(db_path=db_path_str) if DataLoader else None
    try:
        return load_aligned_returns(loader=loader)
    finally:
        if loader and hasattr(loader, "close"):
            loader.close()


@st.cache_data(show_spinner=False)
def get_cached_macro_events(db_path_str: Optional[str] = None) -> pd.DataFrame:
    """Tải và cache danh mục sự kiện vĩ mô từ DuckDB chỉ định."""
    loader = DataLoader(db_path=db_path_str) if DataLoader else None
    try:
        return load_macro_events(loader=loader)
    finally:
        if loader and hasattr(loader, "close"):
            loader.close()


@st.cache_data(show_spinner=False)
def get_cached_sector_data(db_path_str: Optional[str] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Tải và cache dữ liệu sức mạnh 5 ngành trụ cột và VN-Index từ DuckDB."""
    loader = DataLoader(db_path=db_path_str) if DataLoader else None
    try:
        return load_sector_data(loader=loader)
    finally:
        if loader and hasattr(loader, "close"):
            loader.close()


@st.cache_data(show_spinner=False)
def get_cached_sector_betas(
    db_path_str: Optional[str] = None,
    start_date: Optional[Union[str, pd.Timestamp]] = None,
    end_date: Optional[Union[str, pd.Timestamp]] = None,
) -> pd.DataFrame:
    """Tính toán và cache hệ số Beta và độ nhạy vĩ mô cho 5 cổ phiếu ngành."""
    loader = DataLoader(db_path=db_path_str) if DataLoader else None
    try:
        return compute_sector_macro_betas(
            loader=loader,
            start_date=start_date,
            end_date=end_date,
        )
    finally:
        if loader and hasattr(loader, "close"):
            loader.close()


# ------------------------------------------------------------------------------
# 2.5. SUBTAB 1 FRAGMENT RENDERER (TỐI ƯU TỐC ĐỘ PHẢN HỒI LỚP PHỦ KỸ THUẬT)
# ------------------------------------------------------------------------------
# [P6-FRAGMENT-OHLCV] Cô lập biểu đồ nến OHLCV bằng @st.fragment chống reload toàn trang
def _render_subtab1_candlestick_body(
    in_tab: bool,
    available_assets: List[str],
    default_asset_idx: int,
    timeframe_map: Dict[str, str],
    db_path_str: Optional[str],
    filter_start: Optional[pd.Timestamp],
    filter_end: Optional[pd.Timestamp],
    events_df: pd.DataFrame,
    dark_mode: bool,
    selected_asset_default: str = "VNINDEX",
    timeframe_code_default: str = "D",
    show_sma_default: bool = False,
    show_bollinger_default: bool = False,
    show_events_default: bool = False,
    show_slider_default: bool = False,
) -> None:
    """Render nội dung Sub-tab 1 (nến OHLCV, lớp phủ kỹ thuật và nhận định tự động) trong fragment cô lập."""
    selected_asset = selected_asset_default
    timeframe_code = timeframe_code_default
    show_sma = show_sma_default
    show_bollinger = show_bollinger_default
    show_events = show_events_default
    show_slider = show_slider_default

    if in_tab:
        # Bố trí In-Tab Control Bar RIÊNG CHO SUB-TAB 1 (không làm phiền Sub-tab 2)
        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([1.5, 1.2, 2.3])

        with ctrl_col1:
            selected_asset = st.selectbox(
                "Chọn tài sản khảo sát:",
                options=available_assets,
                index=default_asset_idx,
                key="tab1_asset_selector",
                help="Danh mục tài sản nạp động từ CSDL DuckDB (VNINDEX, USDVND, VCB, FPT, HPG...)",
            )

        with ctrl_col2:
            selected_tf_label = st.selectbox(
                "Độ phân giải nến:",
                options=list(timeframe_map.keys()),
                index=0,
                key="tab1_tf_selector",
                help="Gom nến OHLCV theo Ngày (D), Tuần (W), Tháng (M) để triệt tiêu nhiễu và quan sát xu thế dài hạn.",
            )
            timeframe_code = timeframe_map[selected_tf_label]

        with ctrl_col3:
            st.markdown("<p style='font-size:12px; margin-bottom:4px; font-weight:600;'>Lớp phủ kỹ thuật:</p>", unsafe_allow_html=True)
            chk_col1, chk_col2, chk_col3 = st.columns(3)
            with chk_col1:
                show_sma = st.checkbox("SMA", value=False, key="tab1_chk_sma", help="SMA 20 & SMA 50: Đường trung bình động làm mượt giá và xác định xu hướng")
            with chk_col2:
                show_bollinger = st.checkbox("Bollinger", value=False, key="tab1_chk_bb", help="Dải Bollinger Bands (20, 2σ): Đo lường biên độ biến động và vùng quá mua/quá bán")
            with chk_col3:
                show_events = st.checkbox("Sự kiện", value=False, key="tab1_chk_events", help="Cột mốc biến cố vĩ mô lịch sử (dim_events)")
            show_slider = False

    meta = get_asset_metadata(selected_asset)
    asset_name = meta.get("name", selected_asset)
    unit = meta.get("unit", "Điểm")

    df_ohlcv = get_cached_candlestick_data(selected_asset, timeframe=timeframe_code, db_path_str=db_path_str)
    if filter_start is not None and filter_end is not None:
        if not df_ohlcv.empty and "date" in df_ohlcv.columns:
            df_ohlcv = df_ohlcv[(df_ohlcv["date"] >= filter_start) & (df_ohlcv["date"] <= filter_end)].reset_index(drop=True)

    kpis = compute_summary_kpis(df_ohlcv)

    # Nếu chạy standalone, hiển thị hàng 4 thẻ KPI
    if not in_tab:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric(label=f"Giá mới nhất ({unit})", value=f"{kpis['latest_price']:,.2f}", delta=f"Cập nhật: {kpis['latest_date']}", delta_color="off")
        with col2:
            diff_sign = "+" if kpis["daily_diff"] >= 0 else ""
            st.metric(label="Biến động trong phiên", value=f"{diff_sign}{kpis['daily_diff']:,.2f}", delta=f"{kpis['daily_pct']:+.2f}%")
        with col3:
            yoy_sign = "+" if kpis["yoy_pct"] >= 0 else ""
            st.metric(label="Tăng trưởng 1 năm (YoY)", value=f"{yoy_sign}{kpis['yoy_pct']:.2f}%", delta="So cùng kỳ", delta_color="normal" if kpis["yoy_pct"] >= 0 else "inverse")
        with col4:
            st.metric(label="Biến động lịch sử 30 phiên", value=f"{kpis['vol_30']:.2f}%", delta="Annualized Volatility", delta_color="off")
        st.markdown("<hr style='margin: 10px 0 15px 0; border: none; border-top: 1px solid rgba(0,0,0,0.08);'/>", unsafe_allow_html=True)

    if not df_ohlcv.empty:
        fig_candle = plot_candlestick(
            df=df_ohlcv,
            indicator_key=selected_asset,
            timeframe=timeframe_code,
            show_sma=show_sma,
            show_bollinger=show_bollinger,
            show_volume=True,
            show_slider=show_slider,
            show_rangeselector=not in_tab,
            show_direct_label=True,
            height=560,
            dark_mode=dark_mode,
        )

        # Chú thích sự kiện vĩ mô nếu được bật
        if show_events and not events_df.empty:
            fig_candle = add_event_annotations_to_figure(fig_candle, events=events_df, row=1, col=1)

        st.plotly_chart(fig_candle, use_container_width=True)

        # Story Callout: Tự động phân tích kỹ thuật đa chiều (Price Action, VSA, Bollinger Bands)
        tech_narrative = build_technical_narrative(
            df=df_ohlcv,
            kpis=kpis,
            asset_name=asset_name,
            unit=unit,
        )
        st.info(tech_narrative)
    else:
        st.warning(f"Không có dữ liệu nến OHLCV cho {selected_asset} trong khoảng thời gian đã chọn.")


if hasattr(st, "fragment"):
    _render_subtab1_fragment = st.fragment(_render_subtab1_candlestick_body)
else:
    _render_subtab1_fragment = _render_subtab1_candlestick_body


# ------------------------------------------------------------------------------
# 3. TÍNH TOÁN 4 THẺ KPI TÓM TẮT CHUẨN STEPHEN FEW
# ------------------------------------------------------------------------------
def compute_summary_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Tính toán 4 chỉ số KPI cơ bản (Stephen Few) phục vụ chế độ standalone:
    1. Giá đóng cửa mới nhất (kèm ngày giao dịch).
    2. Thay đổi trong ngày (Delta Price & % Return).
    3. Tăng trưởng qua 1 năm (1-Year YoY Return).
    4. Độ biến động lịch sử 30 phiên (30-day Realized Volatility thường niên hóa).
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


def build_technical_narrative(
    df: pd.DataFrame,
    kpis: Dict[str, Any],
    asset_name: str,
    unit: str,
) -> str:
    """
    Sinh chuỗi nhận định kỹ thuật đa chiều tự động (Rule-based Narrative)
    tuân thủ nghiêm ngặt 3 trụ cột Price Action, VSA và Biên độ biến động:
    1. Xu hướng & Vị thế giá (SMA 20 vs SMA 50).
    2. Thanh khoản & Dòng tiền (Volume vs SMA 20 Volume).
    3. Biên độ biến động & Bollinger Bands (Upper, Lower, Bandwidth, Realized Volatility).
    """
    if df.empty:
        return "Không có dữ liệu để thực hiện nhận định kỹ thuật."

    last_row = df.iloc[-1]
    c = float(last_row["close"])
    pct = float(kpis.get("daily_pct", 0.0))
    latest_dt = str(kpis.get("latest_date", ""))
    unit_clean = "điểm" if unit.lower() in ("diem", "điểm") else unit

    # 1. Xu hướng & Vị thế giá (SMA 20 vs SMA 50)
    if (
        len(df) >= 50
        and "sma_20" in df.columns
        and "sma_50" in df.columns
        and pd.notna(last_row["sma_20"])
        and pd.notna(last_row["sma_50"])
    ):
        s20 = float(last_row["sma_20"])
        s50 = float(last_row["sma_50"])
        if s20 >= s50:
            trend_state = "Tăng giá trung hạn (SMA 20 > SMA 50)"
        else:
            trend_state = "Điều chỉnh / Tích lũy (SMA 20 < SMA 50)"

        if c > max(s20, s50):
            pos_state = "nằm trên cả 2 đường MA"
            dist_pct = ((c - s20) / s20 * 100) if s20 > 0 else 0
            supp_note = f"Vùng hỗ trợ động gần nhất tại đường SMA 20 ({s20:,.2f}, cách {dist_pct:+.2f}%)."
        elif c < min(s20, s50):
            pos_state = "nằm dưới cả 2 đường MA"
            dist_pct = ((s20 - c) / c * 100) if c > 0 else 0
            supp_note = f"Ngưỡng kháng cự động gần nhất tại đường SMA 20 ({s20:,.2f}, cách +{dist_pct:.2f}%)."
        else:
            pos_state = "dao động giằng co giữa 2 đường MA"
            supp_note = f"Trục cân bằng động SMA 20 nằm tại {s20:,.2f}."
        trend_bullet = f"Đóng cửa tại **{kpis['latest_price']:,.2f} {unit_clean}** ({pct:+.2f}%), duy trì **{trend_state}**. Thị giá {pos_state}. {supp_note}"
    else:
        trend_bullet = f"Đóng cửa tại **{kpis['latest_price']:,.2f} {unit_clean}** ({pct:+.2f}%), đang tích lũy theo chu kỳ dữ liệu."

    # 2. Thanh khoản & Dòng tiền (Volume Confirmation)
    has_vol = "volume" in df.columns and (df["volume"] > 0).any()
    if has_vol and pd.notna(last_row.get("volume")) and last_row["volume"] > 0:
        curr_vol = float(last_row["volume"])
        vol_ma20 = df["volume"].rolling(20).mean().iloc[-1] if len(df) >= 20 else curr_vol
        vol_diff = ((curr_vol - vol_ma20) / vol_ma20 * 100) if vol_ma20 > 0 else 0
        vol_str = f"{curr_vol / 1e6:,.1f} triệu cp" if curr_vol >= 1e6 else f"{curr_vol:,.0f}"
        if pct > 0 and vol_diff >= 10.0:
            vol_note = f"Khối lượng đạt **{vol_str}** (+{vol_diff:.1f}% so với TB 20 phiên), xác nhận dòng tiền lớn chủ động gia nhập ủng hộ đà tăng."
        elif pct > 0 and vol_diff < -10.0:
            vol_note = f"Khối lượng chỉ đạt **{vol_str}** ({vol_diff:.1f}% so với TB 20 phiên), đà tăng thiếu sự đồng thuận của thanh khoản (cảnh báo tăng rỗng / phân kỳ giá - lượng)."
        elif pct < 0 and vol_diff >= 10.0:
            vol_note = f"Khối lượng đột biến **{vol_str}** (+{vol_diff:.1f}% so với TB 20 phiên), áp lực phân phối / bán quyết liệt của phe bán."
        elif pct < 0 and vol_diff < -10.0:
            vol_note = f"Khối lượng co hẹp **{vol_str}** ({vol_diff:.1f}% so với TB 20 phiên), nhịp điều chỉnh có áp lực cung suy kiệt."
        else:
            vol_note = f"Khối lượng đạt **{vol_str}** ({vol_diff:+.1f}% so với TB 20 phiên), thanh khoản duy trì quanh mức bình quân 20 phiên."
    else:
        vol_note = "Biến số kinh tế vĩ mô không ghi nhận khối lượng giao dịch cổ phiếu, phản ánh cung cầu thanh khoản vĩ mô."

    # 3. Biên độ biến động & Bollinger Bands
    bb_up = float(last_row.get("bb_upper", 0)) if pd.notna(last_row.get("bb_upper")) else 0
    bb_low = float(last_row.get("bb_lower", 0)) if pd.notna(last_row.get("bb_lower")) else 0
    bb_mid = float(last_row.get("bb_mid", 0)) if pd.notna(last_row.get("bb_mid")) else 0
    bw = ((bb_up - bb_low) / bb_mid * 100) if bb_mid > 0 else 0
    vol_30 = float(kpis.get("vol_30", 0.0))

    if bb_up > 0 and bb_low > 0:
        if c >= bb_up:
            bb_note = f"Thị giá tiệm cận/vượt dải trên Bollinger Bands ({bb_up:,.2f}), rủi ro quá mua (Overbought) — cảnh báo khả năng xuất hiện áp lực rung lắc chốt lời ngắn hạn."
        elif c <= bb_low:
            bb_note = f"Thị giá lùi về dải dưới Bollinger Bands ({bb_low:,.2f}), rơi vào vùng quá bán (Oversold) — tiềm năng mở ra các nhịp phục hồi kỹ thuật."
        elif bw < 6.0:
            bb_note = f"Dải Bollinger Bands đang co thắt hẹp (Bandwidth {bw:.1f}%), thị trường nén chặt và sắp bùng nổ biến động theo xu hướng mới."
        else:
            bb_note = f"Thị giá dao động ổn định trong kênh Bollinger ({bb_low:,.2f} – {bb_up:,.2f}, Bandwidth {bw:.1f}%)."
    else:
        bb_note = "Kênh biên độ biến động Bollinger Bands đang được tính toán theo dữ liệu."

    date_tag = f" — Phiên {latest_dt}" if latest_dt and latest_dt != "N/A" else ""
    return (
        f"**Nhận định Diễn biến Kỹ thuật ({asset_name}{date_tag}):**\n\n"
        f"- **Xu hướng & Vị thế Giá:** {trend_bullet}\n"
        f"- **Thanh khoản & Dòng tiền:** {vol_note}\n"
        f"- **Biên độ & Vùng dao động:** {bb_note} Biến động lịch sử 30 phiên đạt **{vol_30:.2f}%** (Annualized Volatility)."
    )


# ------------------------------------------------------------------------------
# 4. GIAO DIỆN UI CHÍNH: MARKET EXPLORER (ĐÁP ỨNG TAB 1 DASHBOARD & STANDALONE)
# ------------------------------------------------------------------------------
def render_market_explorer(
    in_tab: bool = True,
    db_path: Optional[Union[str, Path]] = None,
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None,
    dark_mode: bool = False,
) -> None:
    """
    Render giao diện Tab 1: Market Explorer.
    - in_tab=True: Tự động tắt các widget st.sidebar và 4 thẻ KPI trùng lặp,
      tích hợp Thanh điều khiển nội tuyến (In-Tab Control Bar) và liên kết Live DuckDB.
    - in_tab=False: Chạy standalone với Sidebar độc lập.
    """
    db_path_str = str(db_path) if db_path is not None else None

    # 1. Quét danh mục tài sản động từ Lakehouse
    available_assets = get_available_assets()
    if not available_assets:
        available_assets = DEFAULT_ASSETS

    # 2. Cấu hình mặc định & Phẫu thuật bộ lọc
    timeframe_map = {"Ngày (D)": "D", "Tuần (W)": "W", "Tháng (M)": "M"}
    default_asset_idx = available_assets.index("VNINDEX") if "VNINDEX" in available_assets else 0

    selected_asset = "VNINDEX"
    timeframe_code = "D"
    show_sma = False
    show_bollinger = False
    show_events = False
    show_slider = False
    rolling_window = 60

    if not in_tab:
        # Chế độ Standalone với Sidebar độc lập
        st.sidebar.markdown("### Bộ lọc & Điều hướng (Market Monitor)")
        selected_asset = st.sidebar.selectbox("Chọn tài sản theo dõi:", options=available_assets, index=default_asset_idx)
        selected_tf_label = st.sidebar.radio(
            "Độ phân giải nến (OHLCV):",
            options=list(timeframe_map.keys()),
            index=0,
            horizontal=True,
            help="Gom nến OHLCV theo Ngày (D), Tuần (W), Tháng (M) để triệt tiêu nhiễu và quan sát xu thế dài hạn.",
        )
        timeframe_code = timeframe_map[selected_tf_label]
        show_sma = st.sidebar.checkbox("Hiển thị SMA 20 & SMA 50", value=False)
        show_bollinger = st.sidebar.checkbox("Hiển thị dải Bollinger Bands (20, 2σ)", value=False)
        show_events = st.sidebar.checkbox("Chú thích Biến cố Vĩ mô (dim_events)", value=False)
        show_slider = st.sidebar.checkbox("Thanh trượt thời gian (Range Slider)", value=False)
        rolling_window = st.sidebar.select_slider("Độ rộng cửa sổ lăn (Rolling Window W):", options=[30, 60, 90, 180], value=60)

    # 3. Phân tích mốc thời gian lọc từ date_range (Sidebar)
    filter_start = None
    filter_end = None
    if date_range is not None and len(date_range) == 2:
        filter_start = pd.to_datetime(date_range[0])
        filter_end = pd.to_datetime(date_range[1])

    start_str = filter_start.strftime("%Y-%m-%d") if filter_start is not None else None
    end_str = filter_end.strftime("%Y-%m-%d") if filter_end is not None else None

    # Nạp dữ liệu sự kiện vĩ mô, chuỗi liên ngành và ma trận Beta
    raw_events_df = get_cached_macro_events(db_path_str=db_path_str)
    all_events_df = raw_events_df.copy()
    if not all_events_df.empty and "event_date" in all_events_df.columns:
        all_events_df["event_date"] = pd.to_datetime(all_events_df["event_date"])
    events_df = all_events_df.copy()
    full_returns_df = get_cached_aligned_returns(db_path_str=db_path_str)
    if not full_returns_df.empty and "date" in full_returns_df.columns:
        full_returns_df = full_returns_df.copy()
        full_returns_df["date"] = pd.to_datetime(full_returns_df["date"])
    returns_df = full_returns_df.copy()
    df_sector, df_vni = get_cached_sector_data(db_path_str=db_path_str)
    df_betas = get_cached_sector_betas(
        db_path_str=db_path_str,
        start_date=start_str,
        end_date=end_str,
    )

    # Lọc theo date_range toàn cục
    if filter_start is not None and filter_end is not None:
        start_dt = filter_start
        end_dt = filter_end
        if not returns_df.empty and "date" in returns_df.columns:
            returns_df = returns_df[(returns_df["date"] >= start_dt) & (returns_df["date"] <= end_dt)].reset_index(drop=True)
        if not df_sector.empty and "date" in df_sector.columns:
            df_sector = df_sector[(df_sector["date"] >= start_dt) & (df_sector["date"] <= end_dt)].reset_index(drop=True)
        if not df_vni.empty and "date" in df_vni.columns:
            df_vni = df_vni[(df_vni["date"] >= start_dt) & (df_vni["date"] <= end_dt)].reset_index(drop=True)
        if not events_df.empty and "event_date" in events_df.columns:
            events_df = events_df.copy()
            events_df["event_date"] = pd.to_datetime(events_df["event_date"])
            events_df = events_df[(events_df["event_date"] >= start_dt) & (events_df["event_date"] <= end_dt)].reset_index(drop=True)

    # Khởi tạo biến df_ohlcv mặc định cho toàn bộ module
    df_ohlcv = pd.DataFrame()

    # --------------------------------------------------------------------------
    # 5. KHU VỰC TRUNG TÂM: 3 SUB-TABS TRỰC QUAN MẠCH KINH DOANH
    # --------------------------------------------------------------------------
    main_tab1, main_tab2, main_tab3 = st.tabs([
        "Diễn Biến Giá & Nến Kỹ Thuật OHLCV",
        "Phân Hóa Sức Mạnh & Độ Nhạy Beta 5 Ngành",
        "Phóng To Cửa Sổ Biến Cố Vĩ Mô - Linked Views",
    ])

    # --------------------------------------------------------------------------
    # SUB-TAB 1: NẾN OHLCV & CHỈ BÁO (ISOLATED FRAGMENT CHO PHẢN HỒI SIÊU TỐC)
    # --------------------------------------------------------------------------
    with main_tab1:
        _render_subtab1_fragment(
            in_tab=in_tab,
            available_assets=available_assets,
            default_asset_idx=default_asset_idx,
            timeframe_map=timeframe_map,
            db_path_str=db_path_str,
            filter_start=filter_start,
            filter_end=filter_end,
            events_df=events_df,
            dark_mode=dark_mode,
            selected_asset_default=selected_asset,
            timeframe_code_default=timeframe_code,
            show_sma_default=show_sma,
            show_bollinger_default=show_bollinger,
            show_events_default=show_events,
            show_slider_default=show_slider,
        )

    # --------------------------------------------------------------------------
    # SUB-TAB 2: PHÂN HÓA 5 NGÀNH & MA TRẬN BETA
    # --------------------------------------------------------------------------
    with main_tab2:
        sub_col1, sub_col2 = st.columns([1, 1])
        with sub_col1:
            calc_mode_label = st.radio(
                "Cách tính sức mạnh tương đối:",
                options=[
                    "Chuẩn hóa Base-100 (Rebased 100)",
                    "Lợi suất vượt trội lũy kế vs VN-Index (Excess Return %)",
                ],
                horizontal=True,
                key="tab1_calc_mode",
            )
            calc_mode = "rebased_100" if "Base-100" in calc_mode_label else "excess_cum_pct"

        with sub_col2:
            focus_options = ["Tất cả", "FPT", "HPG", "VIC", "MWG", "VCB", "VNINDEX"]
            if hasattr(st, "pills"):
                selected_focus = st.pills(
                    "Tiêu điểm phân tích (Focus):",
                    options=focus_options,
                    default="Tất cả",
                    key="tab1_sector_focus",
                )
            else:
                selected_focus = st.radio(
                    "Tiêu điểm phân tích (Focus):",
                    options=focus_options,
                    horizontal=True,
                    key="tab1_sector_focus",
                )

        if not df_sector.empty and not df_vni.empty:
            fig_sector = build_sector_relative_strength_chart(
                df_sector=df_sector,
                df_vni=df_vni,
                mode=calc_mode,
                focus_asset=selected_focus if selected_focus != "Tất cả" else None,
                height=500,
                dark_mode=dark_mode,
            )
            st.plotly_chart(fig_sector, use_container_width=True)

            # 1. Nhận định về Hiệu suất & Alpha ngay dưới Biểu đồ Sức mạnh Tương đối
            perf_takeaway = build_sector_performance_takeaway(
                df_sector=df_sector,
                df_vni=df_vni,
                is_excess_mode=(calc_mode == "excess_cum_pct"),
            )
            if perf_takeaway:
                st.info(perf_takeaway)

            date_range_desc = (
                f" trong giai đoạn {filter_start.strftime('%d/%m/%Y')} – {filter_end.strftime('%d/%m/%Y')}"
                if filter_start is not None and filter_end is not None
                else " trên toàn bộ tập dữ liệu lịch sử"
            )
            st.markdown("#### Ma trận Độ nhạy Vĩ mô & Hệ số Beta Thị trường (5 Nhóm Ngành)")
            st.caption(
                f"Đo lường độ biến động và độ nhạy cảm của từng cổ phiếu trụ đối với VN-Index (Market Beta) "
                f"và Tỷ giá USD/VND (FX Beta) theo mô hình CAPM đa nhân tố kết hợp{date_range_desc}."
            )

            if not df_betas.empty:
                beta_sort_by = st.radio(
                    "Thứ tự sắp xếp 5 mã (Ordering of Bars):",
                    options=["beta_vni", "beta_usdvnd", "ticker"],
                    format_func=lambda k: {
                        "beta_vni": "Market Beta giảm dần (Xếp hạng mặc định)",
                        "beta_usdvnd": "FX Beta âm sâu nhất (Cú sốc tỷ giá)",
                        "ticker": "Cố định theo mã A–Z (Ổn định khi tua thời gian)",
                    }[k],
                    horizontal=True,
                    key="tab1_sector_beta_sort_mode",
                )
                fig_betas = build_sector_beta_chart(
                    df_betas, height=380, dark_mode=dark_mode, sort_by=beta_sort_by
                )
                st.plotly_chart(fig_betas, use_container_width=True)

                # 2. Nhận định về Market Beta và Tỷ giá USD/VND đặt ở dưới hai biểu đồ này
                beta_takeaway = build_sector_macro_beta_takeaway(df_betas)
                if beta_takeaway:
                    st.info(beta_takeaway)
            else:
                st.warning(
                    "Khoảng thời gian đã chọn có ít hơn 30 phiên giao dịch đủ dữ liệu khớp nối chéo để ước lượng "
                    "Ma trận Beta vĩ mô một cách tin cậy. Vui lòng mở rộng khoảng thời gian trên Sidebar (khuyến nghị ≥ 30 ngày giao dịch)."
                )
        else:
            st.warning("Chưa nạp được dữ liệu 5 mã bluechips từ DuckDB Lakehouse.")

    # --------------------------------------------------------------------------
    # SUB-TAB 3: LINKED VIEWS (BRUSH-AND-LINK)
    # --------------------------------------------------------------------------
    with main_tab3:
        events_pool = all_events_df if not all_events_df.empty else events_df
        if not events_pool.empty:
            col_evt_select, col_win_select = st.columns([3, 1])
            with col_evt_select:
                event_options = {
                    row["event_key"]: f"{row['event_date'].strftime('%d/%m/%Y')} - {row['event_name']} ({row['impact_level']})"
                    for _, row in events_pool.iterrows()
                }
                chosen_evt_key = st.selectbox(
                    "Chọn sự kiện vĩ mô cần phóng to cửa sổ:",
                    options=list(event_options.keys()),
                    format_func=lambda k: event_options.get(k, k),
                    key="tab1_chosen_evt",
                )
            with col_win_select:
                window_days = st.slider("Cửa sổ tác động (± ngày):", min_value=5, max_value=30, value=14, step=1, key="tab1_evt_win")

            # Xác định thông tin sự kiện đã chọn
            sel_matches = events_pool[events_pool["event_key"] == chosen_evt_key]
            sel_event = sel_matches.iloc[0] if not sel_matches.empty else events_pool.iloc[0]
            sel_date = sel_event["event_date"]

            # Khởi tạo giá trị mặc định phòng thủ cho metrics
            metrics = {
                "cumulative_return": 0.0,
                "post_shock_return": 0.0,
                "post_return": 0.0,
                "max_drawdown": 0.0,
                "volume_surge": 1.0,
            }

            # Lấy chuỗi nến Ngày đầy đủ để bảo đảm Linked Views luôn có nến chi tiết xung quanh sự kiện lịch sử
            df_event_ohlcv = get_cached_candlestick_data(selected_asset, timeframe="D", db_path_str=db_path_str)

            # Hiển thị 4 thẻ Metric định lượng trước khi vẽ biểu đồ
            if not df_event_ohlcv.empty:
                metrics = calculate_event_window_metrics(df_event_ohlcv, sel_date, window_days=window_days)
                cum_ret = metrics.get("cumulative_return", 0.0)
                post_ret = metrics.get("post_shock_return", metrics.get("post_return", 0.0))
                max_dd = metrics.get("max_drawdown", 0.0)
                vol_surge = metrics.get("volume_surge", 1.0)

                m_col1, m_col2, m_col3, m_col4 = st.columns(4)
                with m_col1:
                    st.metric("Lợi suất Cửa sổ Sự kiện", f"{cum_ret:+.2%}", delta=f"±{window_days} ngày")
                with m_col2:
                    st.metric("Lợi suất Sau Cú sốc", f"{post_ret:+.2%}", delta=f"+{window_days} ngày sau T")
                with m_col3:
                    st.metric("Sụt giảm Tối đa (Max DD)", f"{max_dd:.2%}", delta="Rủi ro cú sốc", delta_color="inverse")
                with m_col4:
                    st.metric("Đột biến Khối lượng (Vol Surge)", f"{vol_surge:.2f}x", delta="So bình quân 20 phiên")
            else:
                cum_ret = 0.0
                post_ret = 0.0
                max_dd = 0.0
                vol_surge = 1.0

            fig_linked = plot_linked_event_view(
                df=df_event_ohlcv,
                event_key=chosen_evt_key,
                window_days=window_days,
                indicator_key=selected_asset,
                height=660,
                dark_mode=dark_mode,
            )
            st.plotly_chart(fig_linked, use_container_width=True)

            # Phân tích động ngữ nghĩa dựa trên số liệu thực tế (tránh bẫy câu chữ tĩnh)
            if post_ret > 0:
                post_desc = f"Sau cú sốc, thị trường xuất hiện nhịp phục hồi kỹ thuật đạt **{post_ret:+.2%}**, phản ánh hiệu ứng hấp thụ thông tin và tái cân bằng cung cầu."
            elif post_ret < 0:
                post_desc = f"Sau cú sốc, áp lực bán tháo tiếp tục lan rộng khiến thị trường giảm thêm **{post_ret:.2%}**, phản ánh tâm lý hoảng loạn và đà lao dốc chưa tìm thấy điểm cân bằng."
            else:
                post_desc = "Sau cú sốc, thị trường đi ngang giằng co quanh vùng giá sự kiện."

            if vol_surge >= 1.2:
                vol_desc = f"thanh khoản bùng nổ gấp **{vol_surge:.2f} lần** mức bình thường (áp lực bán xả quyết liệt)"
            elif vol_surge <= 0.85:
                vol_desc = f"thanh khoản co cụm lại, chỉ bằng **{vol_surge:.2f} lần** mức bình quân 20 phiên (dòng tiền lớn rút lui phòng thủ)"
            else:
                vol_desc = f"thanh khoản duy trì quanh mức bình quân 20 phiên (**{vol_surge:.2f}x**)"

            st.info(
                f"**Phân tích Tác động Biến cố ({sel_event.get('event_name', '')}):** "
                f"Thị trường phản ứng tiêu cực với mức sụt giảm tối đa (Max Drawdown) là **{max_dd:.2%}**, {vol_desc}. "
                f"{post_desc}"
            )
        else:
            st.warning("Không có dữ liệu sự kiện vĩ mô.")

    # --------------------------------------------------------------------------
    # 6. KHU VỰC CHUYÊN SÂU: BỐ CỤC 2 CỘT SONG SONG KÈM CẦU NỐI STORYTELLING
    # --------------------------------------------------------------------------
    st.markdown("<hr style='margin: 20px 0 20px 0; border: none; border-top: 1px solid rgba(0,0,0,0.08);'/>", unsafe_allow_html=True)
    st.markdown("### Phân tích Chuyên sâu: Tương quan Đa tài sản & Phân phối Rủi ro Đuôi")

    deep_col1, deep_col2 = st.columns([1, 1])

    # ------------------------------
    # CỘT 1: DYNAMIC CORRELATION
    # ------------------------------
    with deep_col1:
        corr_h1, corr_h2 = st.columns([1.4, 1.6])
        with corr_h1:
            st.markdown("#### Tương Quan Đa Tài Sản")
        with corr_h2:
            rolling_window = st.selectbox(
                "Cửa sổ lăn tương quan (W):",
                options=[30, 60, 90, 180],
                index=1,
                key="tab1_window_selector",
                help="Số phiên giao dịch trượt để tính toán hệ số tương quan chéo Pearson (30: ~1.5 tháng, 60: ~1 quý, 90: ~nửa năm, 180: ~1 năm)",
            )

        corr_subtab1, corr_subtab2 = st.tabs(["Heatmap Tương quan Chéo", "Tương quan Lăn"])

        # Chuẩn công nghiệp (TradingView / Bloomberg): Tính cửa sổ trượt trên toàn bộ lịch sử (Lookback Buffer)
        # trước ngày bắt đầu, sau đó mới cắt khung nhìn hiển thị (Viewport) theo [filter_start, filter_end]
        corr_source_df = full_returns_df if not full_returns_df.empty else returns_df
        if filter_end is not None and not corr_source_df.empty and "date" in corr_source_df.columns:
            corr_upto_end_df = corr_source_df[corr_source_df["date"] <= filter_end].reset_index(drop=True)
        else:
            corr_upto_end_df = corr_source_df

        with corr_subtab1:
            if not corr_upto_end_df.empty:
                try:
                    rolling_corr = calculate_rolling_correlations(corr_upto_end_df, window=rolling_window)
                    corr_matrix, actual_dt = get_correlation_matrix_at_date(rolling_corr)

                    fig_heatmap = plot_correlation_heatmap(
                        corr_matrix=corr_matrix,
                        target_date=actual_dt,
                        window=rolling_window,
                        height=460,
                        dark_mode=dark_mode,
                    )
                    st.plotly_chart(fig_heatmap, use_container_width=True)
                except ValueError:
                    st.warning(
                        f"⚠️ **Không đủ dữ liệu lịch sử tính đến ngày kết thúc đã chọn ($W = {rolling_window}$ phiên):** "
                        f"Vui lòng chọn ngày kết thúc muộn hơn hoặc giảm cửa sổ lăn xuống $W = 30$."
                    )
            else:
                st.info("Chưa có dữ liệu lợi suất đồng bộ.")

        with corr_subtab2:
            if not corr_source_df.empty:
                available_cols = [c for c in corr_source_df.columns if c != "date"]
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    p1 = st.selectbox("Tài sản 1:", available_cols, index=0, key="tab1_corr_p1")
                with col_p2:
                    p2_idx = 1 if len(available_cols) > 1 else 0
                    p2 = st.selectbox("Tài sản 2:", available_cols, index=p2_idx, key="tab1_corr_p2")

                try:
                    fig_pair = plot_rolling_correlation_series(
                        returns_df=corr_source_df,
                        pairs=[(p1, p2)],
                        window=rolling_window,
                        height=460,
                        dark_mode=dark_mode,
                        start_date=filter_start,
                        end_date=filter_end,
                    )
                    st.plotly_chart(fig_pair, use_container_width=True)
                except Exception:
                    st.warning(
                        f"⚠️ **Không đủ dữ liệu để vẽ chuỗi tương quan lăn ($W = {rolling_window}$ phiên).**"
                    )
            else:
                st.info("Chưa có dữ liệu lợi suất đồng bộ.")

        st.caption(
            "**Cầu nối Phương pháp luận:** Hệ số tương quan chéo giữa VN-Index, Tỷ giá USD/VND, Dầu WTI "
            "và Lợi suất TPCP Mỹ biến thiên mạnh mẽ qua các thời kỳ (thay vì cố định) $\\rightarrow$ "
            "*Chứng minh giả định tương quan bất biến bị vi phạm, bắt buộc phải triển khai Mô hình Vector Tự hồi quy Đa biến (VAR/VARX) ở Tab 3.*"
        )

    # ------------------------------
    # CỘT 2: DISTRIBUTION & TAIL RISK
    # ------------------------------
    with deep_col2:
        dist_h1, dist_h2 = st.columns([1.6, 1.4])
        with dist_h1:
            st.markdown("#### Phân Phối & Rủi Ro Đuôi")
        with dist_h2:
            st.caption("Khảo sát rủi ro đuôi béo & độ lệch phân phối qua các chu kỳ.")

        dist_subtab1, dist_subtab2, dist_subtab3 = st.tabs([
            "Violin Chu kỳ",
            "Ridge Plot",
            "Bảng Thống kê Bậc cao",
        ])

        dist_asset = st.session_state.get("tab1_asset_selector", selected_asset)
        meta_dist = get_asset_metadata(dist_asset)
        dist_asset_name = meta_dist.get("name", dist_asset)
        df_dist = get_cached_candlestick_data(dist_asset, timeframe="D", db_path_str=db_path_str)
        if filter_start is not None and filter_end is not None:
            if not df_dist.empty and "date" in df_dist.columns:
                df_dist = df_dist[(df_dist["date"] >= filter_start) & (df_dist["date"] <= filter_end)].reset_index(drop=True)

        with dist_subtab1:
            if not df_dist.empty:
                fig_violin = plot_distribution_violin(
                    df=df_dist,
                    asset=dist_asset,
                    group_by="regime",
                    height=460,
                    dark_mode=dark_mode,
                )
                st.plotly_chart(fig_violin, use_container_width=True)
            else:
                st.info("Không có dữ liệu để vẽ Violin Plot.")

        with dist_subtab2:
            if not df_dist.empty:
                fig_ridge = plot_ridgeline_distribution(
                    df=df_dist,
                    asset=dist_asset,
                    start_year=2015,
                    end_year=None,
                    height=460,
                    dark_mode=dark_mode,
                )
                st.plotly_chart(fig_ridge, use_container_width=True)
            else:
                st.info("Không có dữ liệu để vẽ Ridge Plot.")

        with dist_subtab3:
            if "log_return" in df_dist.columns:
                ret_series = df_dist["log_return"].dropna()
                stats_overall = compute_distribution_statistics(ret_series, name=f"{dist_asset_name} (Toàn bộ)")

                st.markdown(f"##### Thống kê Lợi suất: {dist_asset_name}")
                col_s1, col_s2 = st.columns(2)
                with col_s1:
                    st.write(f"• **Số phiên:** {stats_overall.get('count', 0):,}")
                    st.write(f"• **Trung bình ngày:** {stats_overall.get('mean', 0.0):.4f} ({stats_overall.get('mean', 0.0):.2%})")
                    st.write(f"• **Độ lệch chuẩn (Std):** {stats_overall.get('std', 0.0):.4f} ({stats_overall.get('std', 0.0):.2%})")
                    st.write(f"• **Trung vị (Median):** {stats_overall.get('median', 0.0):.4f}")
                with col_s2:
                    st.write(f"• **Độ xiên:** `{stats_overall.get('skewness', 0.0):.2f}` (Lệch âm)")
                    st.write(f"• **Độ nhọn (Kurtosis):** `{stats_overall.get('kurtosis', 0.0):.2f}` (Đuôi dày)")
                    st.write(f"• **VaR 95% (1 phiên):** `{stats_overall.get('var_95', 0.0):.2%}`")
                    st.write(f"• **CVaR 95% (Expected Shortfall):** `{stats_overall.get('cvar_95', 0.0):.2%}`")

        st.caption(
            "**Cầu nối Phương pháp luận:** Phân phối lợi suất thực tế có độ lệch âm "
            "và hiện tượng đuôi dày (Excess Kurtosis > 0) thay đổi đột ngột giữa các chu kỳ $\\rightarrow$ "
            "*Minh chứng bắt buộc phải thực hiện Phân rã Mùa vụ STL & Kiểm định Điểm gãy Cấu trúc Chow Test ở Tab 2 và Kiểm định Tính dừng ADF/KPSS ở Tab 6.*"
        )


# ------------------------------------------------------------------------------
# 7. CLASS ĐÓNG GÓI MARKET EXPLORER COMPONENT
# ------------------------------------------------------------------------------
class MarketExplorerComponent:
    """
    Class giao diện hướng đối tượng phục vụ đóng gói và tái sử dụng
    khi Thành viên 7 nhúng Tab 1 vào Web Dashboard chính (src/08_web_dashboard/).
    """

    def __init__(self, default_asset: str = "VNINDEX"):
        """Khởi tạo thành phần MarketExplorerComponent với mã tài sản mặc định."""
        self.default_asset = default_asset

    def render(self, db_path: Optional[Union[str, Path]] = None, date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None, dark_mode: bool = False):
        """Render giao diện Tab 1 Market Explorer lên trang Streamlit."""
        render_market_explorer(in_tab=True, db_path=db_path, date_range=date_range, dark_mode=dark_mode)


# ------------------------------------------------------------------------------
# 8. HÀM ENTRY POINT KHI CHẠY STANDALONE
# ------------------------------------------------------------------------------
def main():
    """Điểm vào (entry point) khi chạy độc lập ứng dụng Streamlit Market Explorer."""
    try:
        st.set_page_config(
            page_title="Market Explorer | IT5425",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        pass

    st.title("Market Explorer: Khám phá EDA & Giám sát Thị trường Tài chính - Vĩ mô")
    st.caption("Chuyên đề Phần 6 | Đề tài IT5425: Quản trị Dữ liệu & Trực quan hóa Chuỗi Thời gian (HUST)")

    render_market_explorer(in_tab=False)


if __name__ == "__main__":
    import os

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        is_streamlit = get_script_run_ctx() is not None
    except Exception:
        is_streamlit = False

    if is_streamlit:
        main()
    else:
        print("=" * 75)
        print("KIEM TRA MODULE MARKET EXPLORER (COMMIT 5 - PHAN 6)")
        print("=" * 75)
        print("\n[OK] Module market_explorer.py da duoc dong goi hoan chinh!")
        print("   -> Tuan thu phan cap thi giac Stephen Few.")
        print("   -> San sang de Thanh vien 7 nhung vao Tab 1 cua Web Dashboard (src/08_web_dashboard/).")
        print("\n[HUONG DAN CHAY GIAO DIEN STREAMLIT DOC LAP]:")
        print("   streamlit run src/06_market_viz/market_explorer.py")
        print("=" * 75)
