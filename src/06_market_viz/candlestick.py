# candlestick.py - Bieu do nen ky thuat OHLCV va Volume Subplot da khung thoi gian
# Phan 6: Truc quan hoa Kham pha (EDA) & Giam sat Thi truong Tai chinh - Vi mo
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nghiem ngat nguyen ly thi giac: Claus Wilke, Edward Tufte, Stephen Few

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ------------------------------------------------------------------------------
# 1. NAP CAU HINH VA KET NOI SDK DATALOADER
# ------------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
if str(DE_DIR) not in sys.path:
    sys.path.insert(0, str(DE_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from data_loader import DataLoader
except ImportError:
    import importlib.util
    loader_path = DE_DIR / "data_loader.py"
    if loader_path.exists():
        spec = importlib.util.spec_from_file_location("data_loader", str(loader_path))
        data_loader_mod = importlib.util.module_from_spec(spec)
        sys.modules["data_loader"] = data_loader_mod
        spec.loader.exec_module(data_loader_mod)
        DataLoader = data_loader_mod.DataLoader
    else:
        DataLoader = None

# Nap Design Tokens va Layout Template
try:
    from .constants import (
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_VOL_BULLISH,
        COLOR_VOL_BEARISH,
        COLOR_SMA20,
        COLOR_SMA50,
        COLOR_BB_LINE,
        COLOR_BB_FILL,
        COLOR_PRIMARY,
        COLOR_GRID,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        ASSET_METADATA,
        BLUECHIP_ASSETS,
        PSYCHOLOGICAL_LEVELS,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )
except (ImportError, ValueError):
    from constants import (
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_VOL_BULLISH,
        COLOR_VOL_BEARISH,
        COLOR_SMA20,
        COLOR_SMA50,
        COLOR_BB_LINE,
        COLOR_BB_FILL,
        COLOR_PRIMARY,
        COLOR_GRID,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        ASSET_METADATA,
        BLUECHIP_ASSETS,
        PSYCHOLOGICAL_LEVELS,
        get_available_assets,
        get_asset_metadata,
        get_tufte_layout,
    )


# ------------------------------------------------------------------------------
# 2. HAM RESAMPLING GOM NEN DA KHUNG THOI GIAN (DAILY -> WEEKLY / MONTHLY)
# ------------------------------------------------------------------------------
def resample_ohlcv(df: pd.DataFrame, timeframe: str = "W") -> pd.DataFrame:
    """
    Gop nen OHLCV tu khung thoi gian Ngay (Daily) sang Tuan (Weekly) hoac Thang (Monthly).
    
    Quy tac tong hop chuan tai chinh:
    - Open: Gia mo cua cua phien dau tien trong chu ky.
    - High: Gia cao nhat trong toan bo chu ky.
    - Low: Gia thap nhat trong toan bo chu ky.
    - Close: Gia dong cua cua phien cuoi cung trong chu ky.
    - Volume: Tong khoi luong giao dich trong chu ky.
    - Returns: Tinh lai loi suat chu ky (period return) va log return.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chua cac cot bat buoc: date, open, high, low, close, volume.
    timeframe : str
        Khung thoi gian can gop:
        - 'D', 'DAILY', '1D': Giu nguyen khung ngay.
        - 'W', 'WEEKLY', '1W': Gop thanh nen tuan (ket thuc vao Thu Sau).
        - 'M', 'MONTHLY', '1M': Gop thanh nen thang (ket thuc cuoi thang).

    Returns
    -------
    pd.DataFrame
        DataFrame da duoc resample voi day du cac cot OHLCV va returns chu ky.
    """
    tf = timeframe.upper().strip()
    if tf in ("D", "DAILY", "1D"):
        out = df.copy()
        out["date"] = pd.to_datetime(out["date"])
        return out.sort_values("date").reset_index(drop=True)

    required_cols = ["date", "open", "high", "low", "close", "volume"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"DataFrame thieu cac cot bat buoc de resample: {missing}")

    work_df = df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"])
    work_df = work_df.sort_values("date").set_index("date")

    # Xac dinh quy tac resample
    if tf in ("W", "WEEKLY", "1W"):
        rule = "W-FRI"
    elif tf in ("M", "MONTHLY", "1M"):
        # Su dung 'ME' (Month End) tuong thich pandas >= 2.2, fallback sang 'M' neu can
        rule = "ME"
    else:
        raise ValueError(f"Timeframe khong hop le: {timeframe}. Ho tro: 'D', 'W', 'M'.")

    import warnings
    try:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=DeprecationWarning, message=".*The 'generic' unit.*")
            resampled = work_df.resample(rule).agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            })
    except ValueError:
        # Fallback cho phien ban pandas cu hon neu 'ME' chua duoc ho tro
        if rule == "ME":
            resampled = work_df.resample("M").agg({
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            })
        else:
            raise

    # Loai bo cac chu ky khong co giao dich (dong trong)
    resampled = resampled.dropna(subset=["close"]).reset_index()

    # Tinh toan lai loi suat cho chu ky moi
    resampled["daily_return"] = resampled["close"].pct_change()
    resampled["log_return"] = np.log(resampled["close"] / resampled["close"].shift(1))

    return resampled


# ------------------------------------------------------------------------------
# 3. TINH TOAN CHI BAO KY THUAT (SMA & BOLLINGER BANDS)
# ------------------------------------------------------------------------------
def calculate_technical_indicators(
    df: pd.DataFrame,
    sma_periods: Tuple[int, ...] = (20, 50),
    bb_period: int = 20,
    bb_std: float = 2.0,
) -> pd.DataFrame:
    """
    Tinh toan cac chi bao xu huong va bien dong ky thuat tren chuoi gia Close:
    - Duong trung binh dong gian don (SMA 20, SMA 50).
    - Dai bien dong Bollinger Bands (Middle = SMA 20, Upper/Lower = Mid +- 2 * Std).

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chua cot 'close'.
    sma_periods : Tuple[int, ...]
        Cac chu ky SMA can tinh, mac dinh (20, 50).
    bb_period : int
        Chu ky tinh Bollinger Bands, mac dinh 20 phien.
    bb_std : float
        So do lech chuan (sigma) cua dai bien dong, mac dinh 2.0.

    Returns
    -------
    pd.DataFrame
        DataFrame goc duoc bo sung cac cot: sma_20, sma_50, bb_mid, bb_upper, bb_lower.
    """
    if "close" not in df.columns:
        raise ValueError("DataFrame phai co cot 'close' de tinh chi bao ky thuat.")

    out = df.copy()

    # 1. Tinh cac duong SMA
    for period in sma_periods:
        out[f"sma_{period}"] = out["close"].rolling(window=period).mean()

    # 2. Tinh Bollinger Bands
    bb_mid = out["close"].rolling(window=bb_period).mean()
    bb_sigma = out["close"].rolling(window=bb_period).std()
    out["bb_mid"] = bb_mid
    out["bb_upper"] = bb_mid + (bb_std * bb_sigma)
    out["bb_lower"] = bb_mid - (bb_std * bb_sigma)

    return out


# ------------------------------------------------------------------------------
# 4. TRUY XUAT VA DONG GOI DU LIEU QUA DATALOADER SDK
# ------------------------------------------------------------------------------
def load_candlestick_data(
    indicator_key: str = "VNINDEX",
    start: Optional[Union[str, pd.Timestamp]] = None,
    end: Optional[Union[str, pd.Timestamp]] = None,
    timeframe: str = "D",
    loader: Optional[Any] = None,
    compute_ta: bool = True,
    sma_periods: Tuple[int, ...] = (20, 50),
    bb_period: int = 20,
    bb_std: float = 2.0,
) -> pd.DataFrame:
    """
    Nap du lieu OHLCV sach tu DataLoader SDK, ho tro resample va tinh toan chi bao.

    Parameters
    ----------
    indicator_key : str
        Ma chi so can lay (VNINDEX, SP500, OIL_WTI, US10Y, DXY).
    start : str or pd.Timestamp, optional
        Ngay bat dau lay du lieu (vi du: '2020-01-01').
    end : str or pd.Timestamp, optional
        Ngay ket thuc lay du lieu.
    timeframe : str
        Khung thoi gian: 'D' (Ngay), 'W' (Tuan), 'M' (Thang).
    loader : DataLoader, optional
        Doi tuong DataLoader tai su dung; neu None se tu khoi tao.
    compute_ta : bool
        Tu dong tinh SMA va Bollinger Bands hay khong.
    sma_periods : Tuple[int, ...]
        Cac chu ky SMA (mac dinh 20, 50).
    bb_period : int
        Chu ky Bollinger Bands (mac dinh 20).
    bb_std : float
        Do lech chuan Bollinger Bands (mac dinh 2.0).

    Returns
    -------
    pd.DataFrame
        DataFrame du lieu da qua xu ly san sang truc quan hoa.
    """
    key = indicator_key.upper().strip()
    owns_loader = False

    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        if key in BLUECHIP_ASSETS or key in ("VCB", "FPT", "HPG", "VIC", "MWG"):
            raw_df = loader.get_bluechips(tickers=[key], start=start, end=end)
            if not raw_df.empty and "outlier_flag" not in raw_df.columns:
                raw_df["outlier_flag"] = False
        else:
            raw_df = loader.get_indicator(key, start=start, end=end, include_ohlcv=True)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if raw_df.empty:
        return raw_df

    # Dam bao dinh dang datetime
    raw_df["date"] = pd.to_datetime(raw_df["date"])

    # 1. Gop nen da khung thoi gian neu can
    if timeframe.upper().strip() not in ("D", "DAILY", "1D"):
        df = resample_ohlcv(raw_df, timeframe=timeframe)
    else:
        df = raw_df.sort_values("date").reset_index(drop=True)

    # 2. Tinh toan chi bao ky thuat
    if compute_ta:
        df = calculate_technical_indicators(
            df,
            sma_periods=sma_periods,
            bb_period=bb_period,
            bb_std=bb_std,
        )

    return df


# ------------------------------------------------------------------------------
# 5. XAY DUNG BIEU DO NEN TUONG TAC OHLCV & VOLUME SUBPLOT
# ------------------------------------------------------------------------------
def plot_candlestick(
    df: pd.DataFrame,
    title: Optional[str] = None,
    indicator_key: str = "VNINDEX",
    timeframe: str = "D",
    show_sma: bool = True,
    show_bollinger: bool = True,
    show_volume: bool = True,
    show_slider: bool = False,
    show_rangeselector: bool = True,
    show_direct_label: bool = True,
    exclude_weekends: Optional[bool] = None,
    height: int = 700,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Tao bieu do nen tuong tac 2 tang chia se truc X (Shared X-axis) bang Plotly Graph Objects.

    Bieu do gom:
    - Tang 1 (70% chieu cao):
      * Nen Nhat ban (Candlestick) voi mau sac chuan Claus Wilke: Bullish (#00A86B), Bearish (#D32F2F).
      * Dai bien dong Bollinger Bands (vung phu mo mo fillcolor).
      * Duong trung binh dong SMA 20 (Cam) va SMA 50 (Xanh royal).
      * Direct Labeling: The gia dong cua phien moi nhat tai mep phai.
    - Tang 2 (30% chieu cao):
      * Cot Volume Bar ma hoa mau theo phien tang (xanh) hoac giam (do).
    - Tich hop thanh truot thoi gian (Range Slider) va nut chon nhanh (1M, 6M, 1Y, 5Y, ALL).

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chua du lieu OHLCV va cac chi bao.
    title : str, optional
        Tieu de bieu do. Neu None se tu tao tieu de chuan nghiep vu.
    indicator_key : str
        Ma chi so de tra cuu metadata (ten day du, don vi do).
    timeframe : str
        Khung thoi gian dang hien thi ('D', 'W', 'M').
    show_sma : bool
        Hien thi cac duong SMA 20 va SMA 50.
    show_bollinger : bool
        Hien thi dai bien dong Bollinger Bands.
    show_volume : bool
        Hien thi subplot khoi luong giao dich tang 2.
    show_slider : bool
        Hien thi thanh truot thoi gian Range Slider.
    show_rangeselector : bool
        Hien thi cac nut loc nhanh (1M, 6M, 1Y, 5Y, ALL).
    exclude_weekends : bool, optional
        Loai bo khoang trong Thu Bay & Chu Nhat tren truc X (chi ap dung cho khung Ngay).
    height : int
        Chieu cao tong the cua bieu do (pixels).

    Returns
    -------
    plotly.graph_objects.Figure
        Doi tuong do hoa tuong tac Plotly san sang render hoac nhung vao Streamlit.
    """
    if df.empty:
        raise ValueError("DataFrame truyen vao plot_candlestick khong chua du lieu.")

    plot_df = df.copy()
    plot_df["date"] = pd.to_datetime(plot_df["date"])

    # Tu dong bo sung cac chi bao neu chua co trong DataFrame
    needed_indicators = False
    if show_sma and ("sma_20" not in plot_df.columns or "sma_50" not in plot_df.columns):
        needed_indicators = True
    if show_bollinger and ("bb_upper" not in plot_df.columns or "bb_lower" not in plot_df.columns):
        needed_indicators = True

    if needed_indicators:
        plot_df = calculate_technical_indicators(plot_df)

    # Lay metadata chi so dong tu Lakehouse / dim_indicator
    key_upper = indicator_key.upper().strip()
    meta = get_asset_metadata(key_upper)
    asset_name = meta.get("name", key_upper)
    unit = meta.get("unit", "Diem")

    # Thiet lap Subplot 2 tang chia se truc X
    if show_volume and "volume" in plot_df.columns:
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.70, 0.30],
        )
    else:
        fig = make_subplots(rows=1, cols=1)
        show_volume = False

    # --------------------------------------------------------------------------
    # TANG 1: BOLLINGER BANDS, DUONG SMA VA NEN CANDLESTICK
    # --------------------------------------------------------------------------

    # 1. Dai Bollinger Bands (Ve truoc de nen va duong SMA noi len tren)
    if show_bollinger and "bb_upper" in plot_df.columns and "bb_lower" in plot_df.columns:
        # Duong bien tren (+2 std)
        fig.add_trace(
            go.Scatter(
                x=plot_df["date"],
                y=plot_df["bb_upper"],
                line=dict(color=COLOR_BB_LINE, width=1, dash="dot"),
                name="BB Upper (+2 std)",
                legendgroup="bollinger",
                hovertemplate="<b>BB Upper:</b> %{y:,.2f}<extra></extra>",
            ),
            row=1,
            col=1,
        )
        # Duong bien duoi (-2 std) kem vung phu mo mo (tonexty)
        fig.add_trace(
            go.Scatter(
                x=plot_df["date"],
                y=plot_df["bb_lower"],
                line=dict(color=COLOR_BB_LINE, width=1, dash="dot"),
                fill="tonexty",
                fillcolor=COLOR_BB_FILL,
                name="BB Lower (-2 std)",
                legendgroup="bollinger",
                hovertemplate="<b>BB Lower:</b> %{y:,.2f}<extra></extra>",
            ),
            row=1,
            col=1,
        )

    # 2. Duong trung binh dong SMA 20 va SMA 50
    if show_sma:
        if "sma_20" in plot_df.columns:
            fig.add_trace(
                go.Scatter(
                    x=plot_df["date"],
                    y=plot_df["sma_20"],
                    line=dict(color=COLOR_SMA20, width=1.5),
                    name="SMA 20",
                    hovertemplate="<b>SMA 20:</b> %{y:,.2f}<extra></extra>",
                ),
                row=1,
                col=1,
            )
        if "sma_50" in plot_df.columns:
            fig.add_trace(
                go.Scatter(
                    x=plot_df["date"],
                    y=plot_df["sma_50"],
                    line=dict(color=COLOR_SMA50, width=1.5),
                    name="SMA 50",
                    hovertemplate="<b>SMA 50:</b> %{y:,.2f}<extra></extra>",
                ),
                row=1,
                col=1,
            )

    # 3. Bieu do nen Candlestick (Claus Wilke tokens)
    fig.add_trace(
        go.Candlestick(
            x=plot_df["date"],
            open=plot_df["open"],
            high=plot_df["high"],
            low=plot_df["low"],
            close=plot_df["close"],
            increasing_line_color=COLOR_BULLISH,
            decreasing_line_color=COLOR_BEARISH,
            increasing_fillcolor=COLOR_BULLISH,
            decreasing_fillcolor=COLOR_BEARISH,
            name=f"{asset_name} OHLC",
            hoverlabel=dict(font=dict(family="system-ui, sans-serif")),
        ),
        row=1,
        col=1,
    )

    # 4. Direct Labeling: Nhan gia dong cua moi nhat tai phien giao dich cuoi cung
    if show_direct_label and len(plot_df) > 0:
        valid_df = plot_df.dropna(subset=["close"])
        if not valid_df.empty:
            last_row = valid_df.iloc[-1]
            last_date = last_row["date"]
            last_close = float(last_row["close"])
            last_open = float(last_row["open"]) if "open" in last_row and pd.notna(last_row["open"]) else last_close
            is_bullish = last_close >= last_open
            pct_change = ((last_close - last_open) / last_open * 100) if last_open != 0 else 0.0
            sign = "+" if pct_change >= 0 else ""

            badge_text = f"<b>{last_close:,.2f}</b> ({sign}{pct_change:.2f}%)"
            badge_color = COLOR_BULLISH if is_bullish else COLOR_BEARISH

            fig.add_annotation(
                x=last_date,
                y=last_close,
                text=badge_text,
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1.2,
                arrowcolor=badge_color,
                ax=12,
                ay=0,
                xanchor="left",
                yanchor="middle",
                font=dict(size=10, color="#FFFFFF", family="system-ui, sans-serif"),
                bgcolor=badge_color,
                bordercolor="rgba(0, 0, 0, 0.2)",
                borderwidth=1,
                borderpad=4,
                opacity=0.95,
                row=1,
                col=1,
            )

    # --------------------------------------------------------------------------
    # TANG 2: VOLUME SUBPLOT MA HOA MAU THEO PHIEN TANG / GIAM
    # --------------------------------------------------------------------------
    if show_volume:
        vol_colors = [
            COLOR_VOL_BULLISH if c >= o else COLOR_VOL_BEARISH
            for c, o in zip(plot_df["close"], plot_df["open"])
        ]
        # Kiem tra dot bien khoi luong o phien/tuan cuoi (>= +30% so voi TB 20 ky) de tao Visual Pop-out (L8)
        vol_ma20 = plot_df["volume"].rolling(20, min_periods=5).mean()
        last_vol = float(plot_df["volume"].iloc[-1]) if len(plot_df) > 0 and pd.notna(plot_df["volume"].iloc[-1]) else 0.0
        last_ma20 = float(vol_ma20.iloc[-1]) if len(vol_ma20) > 0 and pd.notna(vol_ma20.iloc[-1]) else 0.0
        vol_surge_pct = ((last_vol / last_ma20) - 1.0) * 100.0 if last_ma20 > 0 else 0.0
        has_last_vol_surge = last_vol > 0 and vol_surge_pct >= 30.0

        accent_ring = "#F97316" if dark_mode else "#EA580C"
        bar_line_widths = [0] * len(plot_df)
        bar_line_colors = ["rgba(0,0,0,0)"] * len(plot_df)
        if has_last_vol_surge:
            bar_line_widths[-1] = 2.0
            bar_line_colors[-1] = accent_ring

        fig.add_trace(
            go.Bar(
                x=plot_df["date"],
                y=plot_df["volume"],
                marker=dict(color=vol_colors, line=dict(color=bar_line_colors, width=bar_line_widths)),
                name="Khối lượng",
                hovertemplate="<b>Ngày:</b> %{x|%Y-%m-%d}<br><b>Khối lượng:</b> %{y:,.0f}<extra></extra>",
                showlegend=False,
            ),
            row=2,
            col=1,
        )

        if has_last_vol_surge:
            last_dt = plot_df["date"].iloc[-1]
            vol_fmt = f"{last_vol / 1e6:.1f}M" if last_vol >= 1e6 else f"{last_vol:,.0f}"
            tf_unit = "tuần cuối" if timeframe.upper().startswith("W") else ("tháng cuối" if timeframe.upper().startswith("M") else "phiên cuối")
            fig.add_trace(
                go.Scatter(
                    x=[last_dt],
                    y=[last_vol],
                    mode="markers",
                    marker=dict(
                        symbol="circle-open",
                        size=18,
                        color=accent_ring,
                        line=dict(width=2.2, color=accent_ring),
                    ),
                    hoverinfo="skip",
                    showlegend=False,
                ),
                row=2,
                col=1,
            )
            fig.add_annotation(
                x=last_dt,
                y=last_vol,
                text=f"<b>{vol_fmt} ({vol_surge_pct:+.1f}%)</b><br>Đột biến KL {tf_unit}",
                showarrow=True,
                arrowhead=2,
                arrowsize=0.9,
                arrowwidth=1.6,
                arrowcolor=accent_ring,
                ax=-82,
                ay=-28,
                font=dict(size=10, color="#F8FAFC" if dark_mode else "#9A3412", family="system-ui, sans-serif"),
                bgcolor="rgba(30, 41, 59, 0.92)" if dark_mode else "rgba(255, 247, 237, 0.96)",
                bordercolor=accent_ring,
                borderwidth=1.2,
                borderpad=3,
                row=2,
                col=1,
            )

    # --------------------------------------------------------------------------
    # 6. CAU HINH LAYOUT, TUFTE RATIO, RANGE SELECTOR VA SLIDER
    # --------------------------------------------------------------------------

    # Tieu de bieu do
    if title is None:
        tf_name_map = {"D": "Ngày (Daily)", "W": "Tuần (Weekly)", "M": "Tháng (Monthly)"}
        tf_label = tf_name_map.get(timeframe.upper()[:1], timeframe)
        title = (
            f"<b>{asset_name} ({key_upper})</b> - Biểu đồ Kỹ thuật OHLCV "
            f"<span style='font-size:12px; color:{COLOR_SUBTEXT};'>| Khung: {tf_label} | Đơn vị: {unit}</span>"
        )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout, uirevision=f"candle_{key_upper}")

    # Nut chon nhanh thoi gian (Range Selector Buttons)
    rangeselector_buttons = [
        dict(count=1, label="1M", step="month", stepmode="backward"),
        dict(count=6, label="6M", step="month", stepmode="backward"),
        dict(count=1, label="1Y", step="year", stepmode="backward"),
        dict(count=5, label="5Y", step="year", stepmode="backward"),
        dict(step="all", label="ALL"),
    ]

    # Duong nguong tam ly (Psychological Levels) - Dat o top left de khong che khuat the gia o mep phai
    if key_upper in PSYCHOLOGICAL_LEVELS and len(plot_df) > 0:
        min_p = float(plot_df["low"].min()) if "low" in plot_df.columns else float(plot_df["close"].min())
        max_p = float(plot_df["high"].max()) if "high" in plot_df.columns else float(plot_df["close"].max())
        for lvl in PSYCHOLOGICAL_LEVELS[key_upper]:
            if min_p * 0.95 <= lvl <= max_p * 1.05:
                fig.add_hline(
                    y=lvl,
                    line_dash="dot",
                    line_color="rgba(148, 163, 184, 0.55)" if dark_mode else "rgba(100, 116, 139, 0.45)",
                    line_width=1,
                    annotation_text=f"Ngưỡng {lvl:,.0f}",
                    annotation_position="top left",
                    annotation_font=dict(size=10, color=COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT),
                    row=1,
                    col=1,
                )

    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    # Cau hinh truc Y tang 1 (Gia)
    fig.update_yaxes(
        title=dict(text=f"Giá ({unit})", font=dict(size=12, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        row=1,
        col=1,
    )

    # Cau hinh truc X tang 1
    if show_rangeselector:
        bg_rs = "rgba(30, 41, 59, 0.85)" if dark_mode else "rgba(241, 245, 249, 0.85)"
        active_rs = "#475569" if dark_mode else "#CBD5E1"
        fig.update_xaxes(
            rangeselector=dict(
                buttons=rangeselector_buttons,
                bgcolor=bg_rs,
                activecolor=active_rs,
                font=dict(size=10, color=text_color, family="system-ui, sans-serif"),
                x=0.0,
                y=1.02,
                xanchor="left",
                yanchor="bottom",
            ),
            showgrid=True,
            gridcolor=grid_color,
            gridwidth=1,
            zeroline=False,
            linecolor=line_border,
            tickfont=dict(color=text_color),
            row=1,
            col=1,
        )
    else:
        fig.update_xaxes(
            showgrid=True,
            gridcolor=grid_color,
            gridwidth=1,
            zeroline=False,
            linecolor=line_border,
            tickfont=dict(color=text_color),
            row=1,
            col=1,
        )

    # Cau hinh tang 2 (neu co Volume)
    if show_volume:
        fig.update_yaxes(
            title=dict(text="Khối lượng", font=dict(size=11, color=text_color)),
            showgrid=True,
            gridcolor=grid_color,
            gridwidth=1,
            zeroline=False,
            linecolor=line_border,
            tickfont=dict(color=text_color),
            row=2,
            col=1,
        )
        fig.update_xaxes(
            showgrid=True,
            gridcolor=grid_color,
            gridwidth=1,
            zeroline=False,
            linecolor=line_border,
            tickfont=dict(color=text_color),
            row=2,
            col=1,
        )
        # Range slider dat o tang 2 (day bieu do)
        fig.update_layout(
            xaxis_rangeslider_visible=False,
            xaxis2_rangeslider_visible=show_slider,
            xaxis2_rangeslider_thickness=0.05,
        )
    else:
        fig.update_layout(
            xaxis_rangeslider_visible=show_slider,
            xaxis_rangeslider_thickness=0.05,
        )

    # Loai bo khoang trong cuoi tuan neu la du lieu hang ngay
    if exclude_weekends is None:
        exclude_weekends = (timeframe.upper().strip() in ("D", "DAILY", "1D"))

    if exclude_weekends:
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])

    # Khoa truc X vua khit theo tap nen hien thi, giup nen luon trai deu 100% chieu ngang
    if len(plot_df) > 0 and "date" in plot_df.columns:
        x_min = plot_df["date"].min()
        x_max = plot_df["date"].max()
        fig.update_xaxes(range=[x_min, x_max])

    # Toi uu hoa vi tri chu thich (Legend) va margin chong de chu
    fig.update_layout(
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, color=text_color),
            bgcolor="rgba(14, 17, 23, 0.75)" if dark_mode else "rgba(255, 255, 255, 0.75)",
        ),
        margin=dict(l=60, r=105, t=92, b=40),
    )

    return fig


# Alias phuc vu dong nhat ten goi
create_candlestick_chart = plot_candlestick


# ------------------------------------------------------------------------------
# 7. CHAY THU NGHIEM STANDALONE
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    available_assets = get_available_assets()
    assets_str = ", ".join(available_assets)

    parser = argparse.ArgumentParser(
        description="Chay thu nghiem bieu do nen tuong tac OHLCV & Volume Subplot (Phan 6)"
    )
    parser.add_argument(
        "--asset",
        default="VNINDEX",
        help=f"Ma tai san can truc quan hoa (Co san trong Lakehouse: {assets_str})",
    )
    parser.add_argument(
        "--timeframe",
        default="D",
        choices=["D", "W", "M"],
        help="Khung thoi gian: D (Ngay), W (Tuan), M (Thang) (Mac dinh: D)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Mo truc tiep bieu do tren trinh duyet web",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Kiem tra toan bo cac tai san co san trong Lakehouse",
    )
    args = parser.parse_args()

    print("=" * 75)
    print("KIEM TRA MODULE CANDLESTICK & VOLUME SUBPLOT (COMMIT 2 - PHAN 6)")
    print("=" * 75)

    # 1. Kiem tra danh muc tai san (tu dong nhan dien tu Lakehouse)
    print(f"\n[1] Tu dong nhan dien {len(available_assets)} tai san co san tu Lakehouse / Silver Parquet:")
    target_assets = available_assets if args.all else available_assets

    for key in target_assets:
        df_test = load_candlestick_data(key, start="2023-01-01", end="2024-12-31", timeframe=args.timeframe)
        fig_test = plot_candlestick(df_test, indicator_key=key, timeframe=args.timeframe)
        meta = get_asset_metadata(key)
        full_name = meta.get("full_name", key)
        print(f"   [OK] {key:8s} ({full_name:<42s}) -> {len(df_test):4d} nens, {len(fig_test.data)} traces")

    # 2. Chi tiet ve tai san duoc chon
    selected = args.asset.upper().strip()
    meta_selected = get_asset_metadata(selected)
    full_name_sel = meta_selected.get("full_name", selected)
    print(f"\n[2] Chi tiet tai san duoc chon: {selected} ({full_name_sel}) (Khung: {args.timeframe}):")
    df_selected = load_candlestick_data(selected, start="2023-01-01", end="2024-12-31", timeframe=args.timeframe)
    print(f"   -> So phien giao dich: {len(df_selected)}")
    print(f"   -> Cac cot: {list(df_selected.columns)}")
    print(df_selected[["date", "close", "open", "volume", "sma_20", "sma_50", "bb_upper", "bb_lower"]].tail(2))

    # 3. Kiem tra Resampling
    if args.timeframe == "D":
        print(f"\n[3] Kiem tra Resampling da khung thoi gian cho {selected}:")
        df_w = resample_ohlcv(df_selected, timeframe="W")
        df_m = resample_ohlcv(df_selected, timeframe="M")
        print(f"   -> Tu {len(df_selected)} phien Ngay (Daily) => {len(df_w)} nens Tuan (Weekly) => {len(df_m)} nens Thang (Monthly)")

    # 4. Khoi tao Figure Plotly
    fig = plot_candlestick(df_selected, indicator_key=selected, timeframe=args.timeframe)
    print(f"\n[4] Khoi tao Figure Plotly cho {selected}:")
    print(f"   -> So luong traces: {len(fig.data)}")
    for i, trace in enumerate(fig.data):
        print(f"      Trace {i+1}: {trace.name} (type: {trace.type})")
    print(f"   -> Rangeslider visible tren xaxis2: {fig.layout.xaxis2.rangeslider.visible}")
    print(f"   -> Annotations count (Direct Labeling): {len(fig.layout.annotations)}")

    # 5. Mo trinh duyet neu co co --show
    if args.show:
        print(f"\n[5] Dang mo bieu do tuong tac cua {selected} tren trinh duyet...")
        fig.show()

    print("\n" + "=" * 75)
    print("HOAN THANH THANH CONG TOAN BO TINH NANG COMMIT 2!")
    print("=" * 75)
