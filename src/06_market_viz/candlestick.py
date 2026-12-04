# ==============================================================================
# TỆP: src/06_market_viz/candlestick.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Tổng hợp nến OHLCV (Ngày/Tuần/Tháng), SMA, Bollinger Bands và biểu đồ kỹ thuật.
# ==============================================================================
# candlestick.py - Biểu đồ nến kỹ thuật OHLCV và Volume Subplot đa khung thời gian
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ------------------------------------------------------------------------------
# 1. NẠP CẤU HÌNH VÀ KẾT NỐI SDK DATALOADER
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

# Nạp Design Tokens và Layout Template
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
# 2. HÀM RESAMPLING GỘP NẾN ĐA KHUNG THỜI GIAN (DAILY -> WEEKLY / MONTHLY)
# ------------------------------------------------------------------------------
def resample_ohlcv(df: pd.DataFrame, timeframe: str = "W") -> pd.DataFrame:
    """
    Gộp nến OHLCV từ khung thời gian Ngày (Daily) sang Tuần (Weekly) hoặc Tháng (Monthly).

    Quy tắc tổng hợp chuẩn tài chính:
    - Open: Giá mở cửa của phiên đầu tiên trong chu kỳ.
    - High: Giá cao nhất trong toàn bộ chu kỳ.
    - Low: Giá thấp nhất trong toàn bộ chu kỳ.
    - Close: Giá đóng cửa của phiên cuối cùng trong chu kỳ.
    - Volume: Tổng khối lượng giao dịch trong chu kỳ.
    - Returns: Tính lại lợi suất chu kỳ (period return) và log return.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa các cột bắt buộc: date, open, high, low, close, volume.
    timeframe : str
        Khung thời gian cần gộp:
        - 'D', 'DAILY', '1D': Giữ nguyên khung ngày.
        - 'W', 'WEEKLY', '1W': Gộp thành nến tuần (kết thúc vào Thứ Sáu).
        - 'M', 'MONTHLY', '1M': Gộp thành nến tháng (kết thúc cuối tháng).

    Returns
    -------
    pd.DataFrame
        DataFrame đã được resample với đầy đủ các cột OHLCV và returns chu kỳ.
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

    # Xác định quy tắc resample
    if tf in ("W", "WEEKLY", "1W"):
        rule = "W-FRI"
    elif tf in ("M", "MONTHLY", "1M"):
        # Sử dụng 'ME' (Month End) tương thích pandas >= 2.2, fallback sang 'M' nếu cần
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
        # Fallback cho phiên bản pandas cũ hơn nếu 'ME' chưa được hỗ trợ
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

    # Loại bỏ các chu kỳ không có giao dịch (dòng trống)
    resampled = resampled.dropna(subset=["close"]).reset_index()

    # Tính toán lại lợi suất cho chu kỳ mới
    resampled["daily_return"] = resampled["close"].pct_change()
    resampled["log_return"] = np.log(resampled["close"] / resampled["close"].shift(1))

    return resampled


# ------------------------------------------------------------------------------
# 3. TÍNH TOÁN CHỈ BÁO KỸ THUẬT (SMA & BOLLINGER BANDS)
# ------------------------------------------------------------------------------
def calculate_technical_indicators(
    df: pd.DataFrame,
    sma_periods: Tuple[int, ...] = (20, 50),
    bb_period: int = 20,
    bb_std: float = 2.0,
) -> pd.DataFrame:
    """
    Tính toán các chỉ báo xu hướng và biến động kỹ thuật trên chuỗi giá Close:
    - Đường trung bình động giản đơn (SMA 20, SMA 50).
    - Dải biến động Bollinger Bands (Middle = SMA 20, Upper/Lower = Mid +- 2 * Std).

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa cột 'close'.
    sma_periods : Tuple[int, ...]
        Các chu kỳ SMA cần tính, mặc định (20, 50).
    bb_period : int
        Chu kỳ tính Bollinger Bands, mặc định 20 phiên.
    bb_std : float
        Số độ lệch chuẩn (sigma) của dải biến động, mặc định 2.0.

    Returns
    -------
    pd.DataFrame
        DataFrame gốc được bổ sung các cột: sma_20, sma_50, bb_mid, bb_upper, bb_lower.
    """
    if "close" not in df.columns:
        raise ValueError("DataFrame phai co cot 'close' de tinh chi bao ky thuat.")

    out = df.copy()

    # 1. Tính các đường SMA
    for period in sma_periods:
        out[f"sma_{period}"] = out["close"].rolling(window=period).mean()

    # 2. Tính Bollinger Bands
    bb_mid = out["close"].rolling(window=bb_period).mean()
    bb_sigma = out["close"].rolling(window=bb_period).std()
    out["bb_mid"] = bb_mid
    out["bb_upper"] = bb_mid + (bb_std * bb_sigma)
    out["bb_lower"] = bb_mid - (bb_std * bb_sigma)

    return out


# ------------------------------------------------------------------------------
# 4. TRUY XUẤT VÀ ĐÓNG GÓI DỮ LIỆU QUA DATALOADER SDK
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
    Nạp dữ liệu OHLCV sạch từ DataLoader SDK, hỗ trợ resample và tính toán chỉ báo.

    Parameters
    ----------
    indicator_key : str
        Mã chỉ số cần lấy (VNINDEX, SP500, OIL_WTI, US10Y, DXY).
    start : str or pd.Timestamp, optional
        Ngày bắt đầu lấy dữ liệu (ví dụ: '2020-01-01').
    end : str or pd.Timestamp, optional
        Ngày kết thúc lấy dữ liệu.
    timeframe : str
        Khung thời gian: 'D' (Ngày), 'W' (Tuần), 'M' (Tháng).
    loader : DataLoader, optional
        Đối tượng DataLoader tái sử dụng; nếu None sẽ tự khởi tạo.
    compute_ta : bool
        Tự động tính SMA và Bollinger Bands hay không.
    sma_periods : Tuple[int, ...]
        Các chu kỳ SMA (mặc định 20, 50).
    bb_period : int
        Chu kỳ Bollinger Bands (mặc định 20).
    bb_std : float
        Độ lệch chuẩn Bollinger Bands (mặc định 2.0).

    Returns
    -------
    pd.DataFrame
        DataFrame dữ liệu đã qua xử lý sẵn sàng trực quan hóa.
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

    # Đảm bảo định dạng datetime
    raw_df["date"] = pd.to_datetime(raw_df["date"])

    # 1. Gộp nến đa khung thời gian nếu cần
    if timeframe.upper().strip() not in ("D", "DAILY", "1D"):
        df = resample_ohlcv(raw_df, timeframe=timeframe)
    else:
        df = raw_df.sort_values("date").reset_index(drop=True)

    # 2. Tính toán chỉ báo kỹ thuật
    if compute_ta:
        df = calculate_technical_indicators(
            df,
            sma_periods=sma_periods,
            bb_period=bb_period,
            bb_std=bb_std,
        )

    return df


# ------------------------------------------------------------------------------
# 5. XÂY DỰNG BIỂU ĐỒ NẾN TƯƠNG TÁC OHLCV & VOLUME SUBPLOT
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
    Tạo biểu đồ nến tương tác 2 tầng chia sẻ trục X (Shared X-axis) bằng Plotly Graph Objects.

    Biểu đồ gồm:
    - Tầng 1 (70% chiều cao):
      * Nến Nhật Bản (Candlestick) với màu sắc chuẩn Claus Wilke: Bullish (#00A86B), Bearish (#D32F2F).
      * Dải biến động Bollinger Bands (vùng phủ mờ fillcolor).
      * Đường trung bình động SMA 20 (Cam) và SMA 50 (Xanh royal).
      * Direct Labeling: Thẻ giá đóng cửa phiên mới nhất tại mép phải.
    - Tầng 2 (30% chiều cao):
      * Cột Volume Bar mã hóa màu theo phiên tăng (xanh) hoặc giảm (đỏ).
    - Tích hợp thanh trượt thời gian (Range Slider) và nút chọn nhanh (1M, 6M, 1Y, 5Y, ALL).

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa dữ liệu OHLCV và các chỉ báo.
    title : str, optional
        Tiêu đề biểu đồ. Nếu None sẽ tự tạo tiêu đề chuẩn nghiệp vụ.
    indicator_key : str
        Mã chỉ số để tra cứu metadata (tên đầy đủ, đơn vị đo).
    timeframe : str
        Khung thời gian đang hiển thị ('D', 'W', 'M').
    show_sma : bool
        Hiển thị các đường SMA 20 và SMA 50.
    show_bollinger : bool
        Hiển thị dải biến động Bollinger Bands.
    show_volume : bool
        Hiển thị subplot khối lượng giao dịch tầng 2.
    show_slider : bool
        Hiển thị thanh trượt thời gian Range Slider.
    show_rangeselector : bool
        Hiển thị các nút lọc nhanh (1M, 6M, 1Y, 5Y, ALL).
    exclude_weekends : bool, optional
        Loại bỏ khoảng trống Thứ Bảy & Chủ Nhật trên trục X (chỉ áp dụng cho khung Ngày).
    height : int
        Chiều cao tổng thể của biểu đồ (pixels).

    Returns
    -------
    plotly.graph_objects.Figure
        Đối tượng đồ họa tương tác Plotly sẵn sàng render hoặc nhúng vào Streamlit.
    """
    if df.empty:
        raise ValueError("DataFrame truyen vao plot_candlestick khong chua du lieu.")

    plot_df = df.copy()
    plot_df["date"] = pd.to_datetime(plot_df["date"])

    # Tự động bổ sung các chỉ báo nếu chưa có trong DataFrame
    needed_indicators = False
    if show_sma and ("sma_20" not in plot_df.columns or "sma_50" not in plot_df.columns):
        needed_indicators = True
    if show_bollinger and ("bb_upper" not in plot_df.columns or "bb_lower" not in plot_df.columns):
        needed_indicators = True

    if needed_indicators:
        plot_df = calculate_technical_indicators(plot_df)

    # Lấy metadata chỉ số động từ Lakehouse / dim_indicator
    key_upper = indicator_key.upper().strip()
    meta = get_asset_metadata(key_upper)
    asset_name = meta.get("name", key_upper)
    unit = meta.get("unit", "Diem")

    # Thiết lập Subplot 2 tầng chia sẻ trục X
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
    # TẦNG 1: BOLLINGER BANDS, ĐƯỜNG SMA VÀ NẾN CANDLESTICK
    # --------------------------------------------------------------------------

    # 1. Dải Bollinger Bands (Vẽ trước để nến và đường SMA nổi lên trên)
    if show_bollinger and "bb_upper" in plot_df.columns and "bb_lower" in plot_df.columns:
        # Đường biên trên (+2 std)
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
        # Đường biên dưới (-2 std) kèm vùng phủ mờ (tonexty)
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

    # 2. Đường trung bình động SMA 20 và SMA 50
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

    # 3. Biểu đồ nến Candlestick (Claus Wilke tokens)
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

    # 4. Direct Labeling: Nhãn giá đóng cửa mới nhất tại phiên giao dịch cuối cùng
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
    # TẦNG 2: VOLUME SUBPLOT MÃ HÓA MÀU THEO PHIÊN TĂNG / GIẢM
    # --------------------------------------------------------------------------
    if show_volume:
        vol_colors = [
            COLOR_VOL_BULLISH if c >= o else COLOR_VOL_BEARISH
            for c, o in zip(plot_df["close"], plot_df["open"])
        ]
        # Kiểm tra đột biến khối lượng ở phiên/tuần cuối (>= +30% so với TB 20 kỳ) để tạo Visual Pop-out (L8)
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
    # 6. CẤU HÌNH LAYOUT, TUFTE RATIO, RANGE SELECTOR VÀ SLIDER
    # --------------------------------------------------------------------------

    # Tiêu đề biểu đồ
    if title is None:
        tf_name_map = {"D": "Ngày (Daily)", "W": "Tuần (Weekly)", "M": "Tháng (Monthly)"}
        tf_label = tf_name_map.get(timeframe.upper()[:1], timeframe)
        title = (
            f"<b>{asset_name} ({key_upper})</b> - Biểu đồ Kỹ thuật OHLCV "
            f"<span style='font-size:12px; color:{COLOR_SUBTEXT};'>| Khung: {tf_label} | Đơn vị: {unit}</span>"
        )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout, uirevision=f"candle_{key_upper}")

    # Nút chọn nhanh thời gian (Range Selector Buttons)
    rangeselector_buttons = [
        dict(count=1, label="1M", step="month", stepmode="backward"),
        dict(count=6, label="6M", step="month", stepmode="backward"),
        dict(count=1, label="1Y", step="year", stepmode="backward"),
        dict(count=5, label="5Y", step="year", stepmode="backward"),
        dict(step="all", label="ALL"),
    ]

    # Đường ngưỡng tâm lý (Psychological Levels) - Đặt ở top left để không che khuất thẻ giá ở mép phải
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

    # Cấu hình trục Y tầng 1 (Giá)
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

    # Cấu hình trục X tầng 1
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

    # Cấu hình tầng 2 (nếu có Volume)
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
        # Range slider đặt ở tầng 2 (đáy biểu đồ)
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

    # Loại bỏ khoảng trống cuối tuần nếu là dữ liệu hàng ngày
    if exclude_weekends is None:
        exclude_weekends = (timeframe.upper().strip() in ("D", "DAILY", "1D"))

    if exclude_weekends:
        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])

    # Khóa trục X vừa khít theo tập nến hiển thị, giúp nến luôn trải đều 100% chiều ngang
    if len(plot_df) > 0 and "date" in plot_df.columns:
        x_min = plot_df["date"].min()
        x_max = plot_df["date"].max()
        fig.update_xaxes(range=[x_min, x_max])

    # Tối ưu hóa vị trí chú thích (Legend) và margin chống đè chữ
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


# Alias phục vụ đồng nhất tên gọi
create_candlestick_chart = plot_candlestick


# ------------------------------------------------------------------------------
# 7. CHẠY THỬ NGHIỆM STANDALONE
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

    # 1. Kiểm tra danh mục tài sản (tự động nhận diện từ Lakehouse)
    print(f"\n[1] Tu dong nhan dien {len(available_assets)} tai san co san tu Lakehouse / Silver Parquet:")
    target_assets = available_assets if args.all else available_assets

    for key in target_assets:
        df_test = load_candlestick_data(key, start="2023-01-01", end="2024-12-31", timeframe=args.timeframe)
        fig_test = plot_candlestick(df_test, indicator_key=key, timeframe=args.timeframe)
        meta = get_asset_metadata(key)
        full_name = meta.get("full_name", key)
        print(f"   [OK] {key:8s} ({full_name:<42s}) -> {len(df_test):4d} nens, {len(fig_test.data)} traces")

    # 2. Chi tiết về tài sản được chọn
    selected = args.asset.upper().strip()
    meta_selected = get_asset_metadata(selected)
    full_name_sel = meta_selected.get("full_name", selected)
    print(f"\n[2] Chi tiet tai san duoc chon: {selected} ({full_name_sel}) (Khung: {args.timeframe}):")
    df_selected = load_candlestick_data(selected, start="2023-01-01", end="2024-12-31", timeframe=args.timeframe)
    print(f"   -> So phien giao dich: {len(df_selected)}")
    print(f"   -> Cac cot: {list(df_selected.columns)}")
    print(df_selected[["date", "close", "open", "volume", "sma_20", "sma_50", "bb_upper", "bb_lower"]].tail(2))

    # 3. Kiểm tra Resampling
    if args.timeframe == "D":
        print(f"\n[3] Kiem tra Resampling da khung thoi gian cho {selected}:")
        df_w = resample_ohlcv(df_selected, timeframe="W")
        df_m = resample_ohlcv(df_selected, timeframe="M")
        print(f"   -> Tu {len(df_selected)} phien Ngay (Daily) => {len(df_w)} nens Tuan (Weekly) => {len(df_m)} nens Thang (Monthly)")

    # 4. Khởi tạo Figure Plotly
    fig = plot_candlestick(df_selected, indicator_key=selected, timeframe=args.timeframe)
    print(f"\n[4] Khoi tao Figure Plotly cho {selected}:")
    print(f"   -> So luong traces: {len(fig.data)}")
    for i, trace in enumerate(fig.data):
        print(f"      Trace {i+1}: {trace.name} (type: {trace.type})")
    print(f"   -> Rangeslider visible tren xaxis2: {fig.layout.xaxis2.rangeslider.visible}")
    print(f"   -> Annotations count (Direct Labeling): {len(fig.layout.annotations)}")

    # 5. Mở trình duyệt nếu có cờ --show
    if args.show:
        print(f"\n[5] Dang mo bieu do tuong tac cua {selected} tren trinh duyet...")
        fig.show()

    print("\n" + "=" * 75)
    print("HOAN THANH THANH CONG TOAN BO TINH NANG COMMIT 2!")
    print("=" * 75)
