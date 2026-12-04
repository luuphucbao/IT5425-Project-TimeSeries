# ==============================================================================
# TỆP: src/06_market_viz/events_linked.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Biểu đồ gắn sự kiện vĩ mô liên kết đa tài sản theo trục thời gian.
# ==============================================================================
# events_linked.py - Tích hợp lọc liên kết Linked Views và chú thích sự kiện vĩ mô
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
import datetime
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
        KEY_HISTORICAL_EVENTS,
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_VOL_BULLISH,
        COLOR_VOL_BEARISH,
        COLOR_SMA20,
        COLOR_SMA50,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_PRIMARY,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        get_tufte_layout,
        get_asset_metadata,
        get_available_assets,
    )
except (ImportError, ValueError):
    from constants import (
        KEY_HISTORICAL_EVENTS,
        COLOR_BULLISH,
        COLOR_BEARISH,
        COLOR_VOL_BULLISH,
        COLOR_VOL_BEARISH,
        COLOR_SMA20,
        COLOR_SMA50,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_PRIMARY,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        get_tufte_layout,
        get_asset_metadata,
        get_available_assets,
    )


# ------------------------------------------------------------------------------
# 2. TRUY VẤN VÀ HỢP NHẤT DANH MỤC SỰ KIỆN VĨ MÔ
# ------------------------------------------------------------------------------
def load_macro_events(loader: Optional[Any] = None) -> pd.DataFrame:
    """
    Truy vấn danh mục sự kiện từ bảng dim_events trong DuckDB Lakehouse,
    kết hợp bổ sung các mốc bước ngoặt then chốt từ KEY_HISTORICAL_EVENTS.

    Màu sắc được mã hóa theo mức độ tác động (Impact Level):
    - Severe / Critical: Đỏ thẫm (#DC2626)
    - High: Cam hổ phách (#F59E0B)
    - Medium / Policy Shock: Xanh dương (#2563EB)
    - Default: Xám trung tính (#64748B)

    Parameters
    ----------
    loader : DataLoader, optional
        Đối tượng DataLoader tái sử dụng; nếu None sẽ tự khởi tạo.

    Returns
    -------
    pd.DataFrame
        DataFrame chứa các cột: event_key, event_date, event_name, category, impact_level, description, color.
    """
    owns_loader = False
    events_list = []
    seen_dates = set()

    if loader is None:
        if DataLoader is not None:
            loader = DataLoader()
            owns_loader = True

    try:
        if loader is not None and hasattr(loader, "get_events"):
            db_events = loader.get_events()
            if not db_events.empty:
                for _, row in db_events.iterrows():
                    d_dt = pd.to_datetime(row["event_date"])
                    d_str = d_dt.strftime("%Y-%m-%d")
                    seen_dates.add(d_str)

                    level = str(row.get("impact_level", "High"))
                    events_list.append({
                        "event_key": str(row.get("event_key", f"EVT_{d_str}")),
                        "event_date": d_dt,
                        "event_name": str(row.get("event_name", "Macro Shock")),
                        "category": str(row.get("category", "Crisis")),
                        "impact_level": level,
                        "description": str(row.get("description", row.get("event_name", ""))),
                        "source": "DuckDB dim_events",
                    })
    except Exception:
        pass
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    # Bổ sung các mốc sự kiện bổ trợ từ KEY_HISTORICAL_EVENTS (nếu chưa có trong DB)
    for item in KEY_HISTORICAL_EVENTS:
        d_str = item["date"]
        if d_str not in seen_dates:
            seen_dates.add(d_str)
            d_dt = pd.to_datetime(d_str)
            level = item.get("level", "High")
            events_list.append({
                "event_key": f"EVT_{d_str.replace('-', '_')}",
                "event_date": d_dt,
                "event_name": item["title"],
                "category": "Macro Turning Point",
                "impact_level": level,
                "description": item.get("desc", item["title"]),
                "source": "Domain Catalog",
            })

    df_out = pd.DataFrame(events_list)
    if df_out.empty:
        # Fallback mặc định nếu không có dữ liệu
        df_out = pd.DataFrame([
            {
                "event_key": "EVT_COVID19",
                "event_date": pd.to_datetime("2020-03-11"),
                "event_name": "Covid-19 Crash",
                "category": "Crisis",
                "impact_level": "Severe",
                "description": "WHO cong bo dai dich Covid-19",
                "source": "Fallback",
            }
        ])

    df_out["event_date"] = pd.to_datetime(df_out["event_date"])
    df_out = df_out.sort_values("event_date").reset_index(drop=True)

    # Gán màu sắc theo mức độ tác động (Design Tokens)
    def assign_color(level: str) -> str:
        """Ánh xạ mức độ tác động sự kiện sang mã màu cảnh báo tương ứng."""
        lvl = level.lower().strip()
        if lvl in ("severe", "critical"):
            return "#DC2626"  # Đỏ cảnh báo khủng hoảng
        elif lvl in ("high", "policy shock"):
            return "#F59E0B"  # Cam biến động mạnh
        elif lvl in ("medium", "moderate"):
            return "#2563EB"  # Xanh royal
        else:
            return "#64748B"  # Xám trung tính

    df_out["color"] = df_out["impact_level"].apply(assign_color)
    return df_out


# ------------------------------------------------------------------------------
# 3. TÍNH TOÁN THỐNG KÊ CỬA SỔ TÁC ĐỘNG SỰ KIỆN (EVENT WINDOW IMPACT)
# ------------------------------------------------------------------------------
def calculate_event_window_metrics(
    df: pd.DataFrame,
    event_date: Union[str, pd.Timestamp],
    window_days: int = 7,
) -> Dict[str, Any]:
    """
    Tính toán nhanh các đặc trưng kinh tế lượng trong cửa sổ sự kiện: [T - window_days, T + window_days].

    Các chỉ số tính toán:
    - Cumulative Return (%): Lợi suất tích lũy toàn bộ cửa sổ sự kiện.
    - Pre-event Return vs Post-event Return: Lợi suất trước và sau sự kiện.
    - Realized Volatility (%): Độ biến động thường niên hóa trong cửa sổ.
    - Max Drawdown (%): Mức sụt giảm tối đa từ đỉnh xuống đáy trong cửa sổ.
    - Volume Surge Ratio: Tỷ lệ thanh khoản giao dịch so với trung bình 30 phiên trước đó.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa dữ liệu giá có các cột: date, close, open, volume, log_return (hoặc daily_return).
    event_date : str or pd.Timestamp
        Ngày diễn ra sự kiện (Mốc T).
    window_days : int
        Số ngày trước và sau sự kiện để khoanh vùng cửa sổ (mặc định 7 ngày = 1 tuần).

    Returns
    -------
    Dict[str, Any]
        Từ điển chứa toàn bộ các chỉ số đo lường tác động của sự kiện.
    """
    work_df = df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"]).dt.tz_localize(None)
    work_df = work_df.sort_values("date").reset_index(drop=True)

    evt_dt = pd.to_datetime(event_date).tz_localize(None) if pd.to_datetime(event_date).tzinfo else pd.to_datetime(event_date)
    start_dt = evt_dt - datetime.timedelta(days=int(window_days))
    end_dt = evt_dt + datetime.timedelta(days=int(window_days))

    # 1. Trích xuất các phân đoạn
    full_win = work_df[(work_df["date"] >= start_dt) & (work_df["date"] <= end_dt)]
    pre_win = work_df[(work_df["date"] >= start_dt) & (work_df["date"] < evt_dt)]
    post_win = work_df[(work_df["date"] >= evt_dt) & (work_df["date"] <= end_dt)]

    if full_win.empty or len(full_win) < 2:
        return {
            "event_date": evt_dt.strftime("%Y-%m-%d"),
            "sessions_count": 0,
            "cumulative_return": 0.0,
            "post_return": 0.0,
            "post_shock_return": 0.0,
            "realized_volatility": 0.0,
            "max_drawdown": 0.0,
            "volume_surge": 1.0,
        }

    # 2. Tính toán lợi suất
    p_start = float(full_win.iloc[0]["close"])
    p_end = float(full_win.iloc[-1]["close"])
    cum_ret = ((p_end - p_start) / p_start) if p_start != 0 else 0.0

    post_ret = 0.0
    if not post_win.empty and len(post_win) >= 2:
        p_t0 = float(post_win.iloc[0]["close"])
        p_post_end = float(post_win.iloc[-1]["close"])
        post_ret = ((p_post_end - p_t0) / p_t0) if p_t0 != 0 else 0.0

    # 3. Tính độ biến động thường niên hóa (Realized Volatility)
    ret_col = "log_return" if "log_return" in full_win.columns else "daily_return"
    if ret_col in full_win.columns and len(full_win[ret_col].dropna()) >= 2:
        vol_ann = float(full_win[ret_col].dropna().std() * np.sqrt(252))
    else:
        vol_ann = 0.0

    # 4. Tính Max Drawdown trong cửa sổ
    close_series = full_win["close"].values
    running_max = np.maximum.accumulate(close_series)
    drawdowns = (close_series - running_max) / running_max
    max_dd = float(np.min(drawdowns)) if len(drawdowns) > 0 else 0.0

    # 5. Tính Volume Surge (so với 30 phiên trước đó)
    vol_surge = 1.0
    if "volume" in work_df.columns:
        baseline_df = work_df[(work_df["date"] < start_dt) & (work_df["date"] >= start_dt - datetime.timedelta(days=45))]
        if not baseline_df.empty and baseline_df["volume"].mean() > 0:
            avg_base_vol = baseline_df["volume"].mean()
            win_vol = full_win["volume"].mean()
            vol_surge = float(win_vol / avg_base_vol)

    return {
        "event_date": evt_dt.strftime("%Y-%m-%d"),
        "window_start": full_win.iloc[0]["date"].strftime("%Y-%m-%d"),
        "window_end": full_win.iloc[-1]["date"].strftime("%Y-%m-%d"),
        "sessions_count": len(full_win),
        "cumulative_return": cum_ret,
        "post_return": post_ret,
        "post_shock_return": post_ret,
        "realized_volatility": vol_ann,
        "max_drawdown": max_dd,
        "volume_surge": vol_surge,
        "price_start": p_start,
        "price_end": p_end,
        "price_min": float(full_win["close"].min()),
        "price_max": float(full_win["close"].max()),
    }


def calculate_all_events_impact(
    df: pd.DataFrame,
    events_df: Optional[pd.DataFrame] = None,
    window_days: int = 7,
) -> pd.DataFrame:
    """
    Tổng hợp và so sánh tác động định lượng của TOÀN BỘ các sự kiện vĩ mô lên tài sản.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chuỗi giá tài sản.
    events_df : pd.DataFrame, optional
        Danh mục sự kiện (nếu None sẽ tự động gọi load_macro_events).
    window_days : int
        Độ rộng cửa sổ (mặc định 7 ngày).

    Returns
    -------
    pd.DataFrame
        Bảng tổng hợp các chỉ số tác động của từng sự kiện.
    """
    if events_df is None:
        events_df = load_macro_events()

    rows = []
    for _, evt in events_df.iterrows():
        metrics = calculate_event_window_metrics(df, evt["event_date"], window_days=window_days)
        rows.append({
            "event_key": evt["event_key"],
            "event_date": evt["event_date"].strftime("%Y-%m-%d"),
            "event_name": evt["event_name"],
            "category": evt.get("category", "Macro"),
            "impact_level": evt.get("impact_level", "High"),
            "cumulative_return": metrics["cumulative_return"],
            "post_return": metrics["post_return"],
            "volatility": metrics["realized_volatility"],
            "max_drawdown": metrics["max_drawdown"],
            "volume_surge": metrics["volume_surge"],
            "sessions": metrics["sessions_count"],
        })

    summary_df = pd.DataFrame(rows).sort_values("event_date").reset_index(drop=True)
    return summary_df


# ------------------------------------------------------------------------------
# 4. CHÚ THÍCH SỰ KIỆN TRỰC TIẾP TREN BIỂU ĐỒ NẾN (DIRECT EVENT ANNOTATIONS)
# ------------------------------------------------------------------------------
def add_event_annotations_to_figure(
    fig: go.Figure,
    events: Optional[Union[pd.DataFrame, List[Dict[str, Any]]]] = None,
    row: int = 1,
    col: int = 1,
) -> go.Figure:
    """
    Thêm các đường thẳng đứng đứt nét (Vertical Dashed Lines) và thẻ ghi chú (Badge Annotations)
    trực tiếp trên biểu đồ nến kỹ thuật tại các mốc sự kiện vĩ mô.

    Các thẻ ghi chú được xếp so le (staggered) để chống đè nét chữ lên nhau khi 2 sự kiện sát nhau.

    Parameters
    ----------
    fig : plotly.graph_objects.Figure
        Figure Plotly đã tạo sẵn (ví dụ từ candlestick.py).
    events : pd.DataFrame or List[Dict], optional
        Danh sách sự kiện cần chú thích.
    row : int
        Chỉ số hàng của subplot (mặc định: 1).
    col : int
        Chỉ số cột của subplot (mặc định: 1).

    Returns
    -------
    plotly.graph_objects.Figure
        Figure đã được tích hợp annotations.
    """
    if events is None:
        events_df = load_macro_events()
    elif isinstance(events, list):
        events_df = pd.DataFrame(events)
    else:
        events_df = events.copy()

    events_df["event_date"] = pd.to_datetime(events_df["event_date"])
    events_df = events_df.sort_values("event_date").reset_index(drop=True)

    # Giới hạn sự kiện nằm trong khoảng thời gian thực tế của Figure để tránh add_vline kéo lệch trục X
    fig_dates = None
    for tr in getattr(fig, "data", []):
        if hasattr(tr, "x") and tr.x is not None and len(tr.x) > 0:
            try:
                fig_dates = pd.to_datetime(tr.x)
                break
            except Exception:
                continue

    if fig_dates is not None and len(fig_dates) > 0:
        f_min = fig_dates.min()
        f_max = fig_dates.max()
        events_df = events_df[(events_df["event_date"] >= f_min) & (events_df["event_date"] <= f_max)].reset_index(drop=True)

    if events_df.empty:
        return fig

    last_annotated_date = None
    annot_idx = 0
    for idx, row_data in events_df.iterrows():
        dt = row_data["event_date"]
        title = row_data.get("event_name", row_data.get("title", "Event"))
        color = row_data.get("color", "#DC2626")
        level = str(row_data.get("impact_level", row_data.get("level", "High")))

        # 1. Đường thẳng đứng đứt nét xuyên suốt biểu đồ
        grid_kwargs = {"row": row, "col": col} if getattr(fig, "_grid_ref", None) is not None else {}
        fig.add_vline(
            x=dt,
            line_dash="dash",
            line_color=color,
            line_width=1.2,
            opacity=0.6,
            **grid_kwargs,
        )

        # 2. Lọc chống đè chữ trên khung dài: Ưu tiên Critical/Severe hoặc cách >= 150 ngày
        is_major = level.lower() in ("critical", "severe")
        is_spaced = (last_annotated_date is None) or ((dt - last_annotated_date).days >= 150)

        if is_major or is_spaced:
            offset_y = -22 - ((annot_idx % 4) * 24)
            annot_idx += 1
            last_annotated_date = dt

            fig.add_annotation(
                x=dt,
                y=1.0,
                yref="paper",
                text=f"<b>{title}</b>",
                showarrow=True,
                arrowhead=2,
                arrowsize=0.9,
                arrowwidth=1.0,
                arrowcolor=color,
                ax=0,
                ay=offset_y,
                font=dict(size=9, color="#FFFFFF", family="system-ui, sans-serif"),
                bgcolor=color,
                bordercolor="rgba(0, 0, 0, 0.2)",
                borderwidth=1,
                borderpad=3,
                opacity=0.92,
                hovertext=f"<b>{title}</b><br>Ngày: {dt.strftime('%d/%m/%Y')}<br>Mức độ: {level}",
                **grid_kwargs,
            )

    return fig


# ------------------------------------------------------------------------------
# 5. TRỰC QUAN HÓA: LINKED VIEWS (BRUSH-AND-LINK MASTER/DETAIL DASHBOARD)
# ------------------------------------------------------------------------------
def plot_linked_event_view(
    df: pd.DataFrame,
    event_key: Optional[str] = None,
    window_days: int = 14,
    indicator_key: str = "VNINDEX",
    height: int = 750,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Xây dựng biểu đồ liên kết Linked Views (Brush-and-Link) chuẩn Stephen Few & Claus Wilke:
    - Tầng 1 (Master / Overview - 55% chiều cao):
      * Toàn cảnh chuỗi thời gian 10 năm (2015 – 2024) với tất cả các mốc biến cố vĩ mô.
      * Cửa sổ sự kiện được chọn được đồng bộ tô bóng nổi bật (add_vrect) kèm nhãn định vị.
    - Tầng 2 (Detail / Zoom View - 45% chiều cao):
      * Phóng to chi tiết các cây nến OHLCV và khối lượng trong cửa sổ tác động [T - k, T + k].
      * Nhúng trực tiếp các thẻ KPI đo lường tác động: Cumulative Return, Volatility, Max Drawdown.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chuỗi giá OHLCV (date, open, high, low, close, volume).
    event_key : str, optional
        Mã sự kiện muốn phóng to chi tiết; nếu None sẽ mặc định lấy sự kiện Covid-19 đầu tiên.
    window_days : int
        Độ rộng cửa sổ phóng to chi tiết (+- k ngày; mặc định 14 ngày).
    indicator_key : str
        Mã tài sản đang phân tích.
    height : int
        Chiều cao tổng thể của figure (pixels).

    Returns
    -------
    plotly.graph_objects.Figure
        Figure Plotly tương tác hoàn chỉnh.
    """
    work_df = df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"]).dt.tz_localize(None)
    work_df = work_df.sort_values("date").reset_index(drop=True)

    # 1. Lấy danh sách sự kiện
    events_df = load_macro_events()

    # Xác định sự kiện được chọn
    if event_key is not None:
        sel_matches = events_df[events_df["event_key"] == event_key]
        if not sel_matches.empty:
            sel_event = sel_matches.iloc[0]
        else:
            sel_event = events_df.iloc[0]
    else:
        # Mặc định chọn Covid-19 Crash nếu có
        covid_matches = events_df[events_df["event_key"].str.contains("COVID", case=False, na=False)]
        sel_event = covid_matches.iloc[0] if not covid_matches.empty else events_df.iloc[0]

    sel_date = sel_event["event_date"]
    sel_name = sel_event["event_name"]
    sel_color = sel_event["color"]

    # 2. Tính toán thông số tác động trong cửa sổ
    metrics = calculate_event_window_metrics(work_df, sel_date, window_days=window_days)

    # 3. Trích xuất dữ liệu phóng to (Detail window)
    start_dt = sel_date - datetime.timedelta(days=int(window_days))
    end_dt = sel_date + datetime.timedelta(days=int(window_days))
    detail_df = work_df[(work_df["date"] >= start_dt) & (work_df["date"] <= end_dt)].reset_index(drop=True)

    # Metadata tài sản
    meta = get_asset_metadata(indicator_key)
    asset_name = meta.get("name", indicator_key)

    # Khởi tạo Subplots 2 tầng liên kết
    fig = make_subplots(
        rows=2,
        cols=1,
        row_heights=[0.52, 0.48],
        shared_xaxes=False,
        vertical_spacing=0.12,
        subplot_titles=[
            f"<b>1. Toàn cảnh 10 năm ({asset_name}) & Các mốc Biến cố Vĩ mô</b>",
            f"<b>2. Phóng to Chi tiết Cửa sổ Sự kiện: {sel_name} ({sel_date.strftime('%d/%m/%Y')})</b>",
        ],
    )

    # --------------------------------------------------------------------------
    # TẦNG 1: TOÀN CẢNH MASTER (OVERVIEW) KÈM CHÚ THÍCH SỰ KIỆN
    # --------------------------------------------------------------------------
    # Đường giá đóng cửa 10 năm
    fig.add_trace(
        go.Scatter(
            x=work_df["date"],
            y=work_df["close"],
            mode="lines",
            name=f"Giá {asset_name}",
            line=dict(color=COLOR_PRIMARY, width=1.5),
            hovertemplate="Ngày: %{x|%Y-%m-%d}<br>Giá đóng cửa: <b>%{y:,.2f}</b><extra></extra>",
        ),
        row=1,
        col=1,
    )

    # Vùng bóng tô nổi bật cho cửa sổ được chọn trên Master View
    fig.add_vrect(
        x0=start_dt,
        x1=end_dt,
        fillcolor="rgba(220, 38, 38, 0.15)",
        line_color=sel_color,
        line_width=1.5,
        annotation_text="Vùng chọn",
        annotation_position="top left",
        annotation_font=dict(size=9, color=sel_color),
        row=1,
        col=1,
    )

    # Vẽ các mốc sự kiện trên Tầng 1
    for idx, evt in events_df.iterrows():
        e_dt = evt["event_date"]
        e_title = evt["event_name"]
        e_color = evt["color"]
        is_selected = (evt["event_key"] == sel_event["event_key"])

        fig.add_vline(
            x=e_dt,
            line_dash="solid" if is_selected else "dash",
            line_color=sel_color if is_selected else e_color,
            line_width=2.0 if is_selected else 1.0,
            opacity=0.9 if is_selected else 0.45,
            row=1,
            col=1,
        )

        # Chỉ vẽ hộp chữ chú thích cho đúng sự kiện được chọn để tránh đè chữ trên Master View
        if is_selected:
            fig.add_annotation(
                x=e_dt,
                y=1.0,
                yref="paper",
                text=f"<b>★ {e_title}</b>",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.0,
                arrowcolor=sel_color,
                ax=0,
                ay=-28,
                font=dict(size=10, color="#FFFFFF", family="system-ui, sans-serif"),
                bgcolor=sel_color,
                bordercolor="rgba(0,0,0,0.2)",
                borderwidth=1,
                borderpad=4,
                opacity=0.95,
                row=1,
                col=1,
            )

    # --------------------------------------------------------------------------
    # TẦNG 2: CHI TIẾT DETAIL (ZOOM VIEW) TRONG CỬA SỔ SỰ KIỆN
    # --------------------------------------------------------------------------
    if not detail_df.empty:
        # Nến Candlestick phóng to
        fig.add_trace(
            go.Candlestick(
                x=detail_df["date"],
                open=detail_df["open"],
                high=detail_df["high"],
                low=detail_df["low"],
                close=detail_df["close"],
                increasing_line_color=COLOR_BULLISH,
                decreasing_line_color=COLOR_BEARISH,
                increasing_fillcolor=COLOR_BULLISH,
                decreasing_fillcolor=COLOR_BEARISH,
                name="Nến chi tiết",
                showlegend=False,
            ),
            row=2,
            col=1,
        )

        # Mốc chính xác ngày diễn ra sự kiện ở Tầng 2
        fig.add_vline(
            x=sel_date,
            line_dash="dash",
            line_color=sel_color,
            line_width=2.0,
            row=2,
            col=1,
        )

        # KPI Callout Badge nhúng trên góc phải trên của Tầng 2 (tránh đè lên cây nến)
        cum_ret = metrics["cumulative_return"]
        sign = "+" if cum_ret >= 0 else ""
        badge_text = (
            f"<b>Lợi suất cửa sổ: {sign}{cum_ret:.2%}</b><br>"
            f"Biến động (Vol): <b>{metrics['realized_volatility']:.2%}</b><br>"
            f"Sụt giảm tối đa (Max DD): <b>{metrics['max_drawdown']:.2%}</b>"
        )
        badge_bg = COLOR_BEARISH if cum_ret < 0 else COLOR_BULLISH

        fig.add_annotation(
            xref="x2 domain",
            yref="y2 domain",
            x=0.98,
            y=0.96,
            text=badge_text,
            showarrow=False,
            xanchor="right",
            yanchor="top",
            font=dict(size=10, color="#FFFFFF", family="system-ui, sans-serif"),
            bgcolor=badge_bg,
            bordercolor="rgba(0,0,0,0.25)",
            borderwidth=1,
            borderpad=6,
            opacity=0.95,
            row=2,
            col=1,
        )

    # --------------------------------------------------------------------------
    # CẤU HÌNH LAYOUT, TUFTE RATIO VÀ AXES
    # --------------------------------------------------------------------------
    title = (
        f"<b>Trực quan hóa Lọc Liên kết (Linked Views / Brush-and-Link)</b><br>"
        f"<span style='font-size:12px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>"
        f"Đồng bộ Toàn cảnh 10 năm với Cửa sổ Tác động Sự kiện: {sel_name} (±{window_days} ngày)"
        f"</span>"
    )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)

    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    # X-axis tầng 1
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
    fig.update_yaxes(
        title=dict(text="<b>Giá đóng cửa</b>", font=dict(size=11, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        row=1,
        col=1,
    )

    # X-axis tầng 2
    fig.update_xaxes(
        title=dict(text="<b>Thời gian Cửa sổ Sự kiện</b>", font=dict(size=11, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        rangeslider=dict(visible=False),
        row=2,
        col=1,
    )
    fig.update_yaxes(
        title=dict(text="<b>Giá chi tiết</b>", font=dict(size=11, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        row=2,
        col=1,
    )

    # Cập nhật màu chữ cho các subplot titles
    for annot in fig["layout"]["annotations"]:
        if "1. Toàn cảnh" in annot["text"] or "2. Phóng to" in annot["text"]:
            annot["font"] = dict(size=13, color=text_color, family="system-ui, sans-serif")

    fig.update_layout(
        showlegend=False,
        margin=dict(l=60, r=40, t=75, b=45),
    )

    return fig


# ------------------------------------------------------------------------------
# 6. HÀM HỖ TRỢ ĐỒNG BỘ CALLBACK CHO STREAMLIT / WEB DASHBOARD
# ------------------------------------------------------------------------------
def filter_event_window(
    df: pd.DataFrame,
    event_key_or_date: Union[str, pd.Timestamp],
    window_days: int = 7,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Hàm callback đồng bộ phục vụ tích hợp trực tiếp vào Streamlit / Web Dashboard ở Commit 6:
    Khi người dùng nhấp chọn 1 sự kiện hoặc quét vùng thời gian, hệ thống gọi hàm này
    để lấy nhanh DataFrame cửa sổ và từ điển thống kê lợi suất / độ biến động.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chuỗi thời gian tài sản.
    event_key_or_date : str or pd.Timestamp
        Mã sự kiện (ví dụ 'EVT_COVID19_CRASH') hoặc chuỗi ngày ('2020-03-11').
    window_days : int
        Số ngày trước và sau sự kiện.

    Returns
    -------
    Tuple[pd.DataFrame, Dict[str, Any]]
        (DataFrame cửa sổ đã lọc, Từ điển thống kê tác động).
    """
    work_df = df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"]).dt.tz_localize(None)

    events_df = load_macro_events()
    matches = events_df[events_df["event_key"] == str(event_key_or_date)]

    if not matches.empty:
        evt_dt = matches.iloc[0]["event_date"]
    else:
        evt_dt = pd.to_datetime(event_key_or_date)

    start_dt = evt_dt - datetime.timedelta(days=int(window_days))
    end_dt = evt_dt + datetime.timedelta(days=int(window_days))

    window_df = work_df[(work_df["date"] >= start_dt) & (work_df["date"] <= end_dt)].reset_index(drop=True)
    metrics = calculate_event_window_metrics(work_df, evt_dt, window_days=window_days)

    return window_df, metrics


# ------------------------------------------------------------------------------
# 7. CHẠY THỬ NGHIỆM STANDALONE (CLI)
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    available_assets = get_available_assets()
    assets_str = ", ".join(available_assets)

    parser = argparse.ArgumentParser(
        description="Chay thu nghiem loc lien ket Linked Views & chu thich su kien vi mo (Commit 5)"
    )
    parser.add_argument(
        "--asset",
        default="VNINDEX",
        help=f"Ma tai san can truc quan hoa (Co san: {assets_str}; Mac dinh: VNINDEX)",
    )
    parser.add_argument(
        "--event",
        default="EVT_COVID19_CRASH",
        help="Ma su kien muon phong to cua so (Mac dinh: EVT_COVID19_CRASH)",
    )
    parser.add_argument(
        "--window",
        type=int,
        default=10,
        help="Do rong cua so phong to (+- k ngay; Mac dinh: 10 ngay)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Mo bieu do Linked Views tuong tac tren trinh duyet",
    )
    args = parser.parse_args()

    print("=" * 75)
    print("KIEM TRA MODULE EVENTS & LINKED VIEWS (COMMIT 5 - PHAN 6)")
    print("=" * 75)

    # 1. Truy vấn danh mục sự kiện từ DuckDB Lakehouse và Domain Catalog
    print("\n[1] Truy van danh muc su kien vi mo tu DuckDB Lakehouse & Domain Catalog:")
    events_df = load_macro_events()
    print(f"   -> Lay duoc {len(events_df)} su kien vi mo then chot:")
    for _, e in events_df.iterrows():
        print(f"      * [{e['event_date'].strftime('%Y-%m-%d')}] {e['event_key']:<24s}: {e['event_name']} ({e['impact_level']})")

    # 2. Nạp dữ liệu chuỗi giá tài sản
    sel_asset = args.asset.upper().strip()
    print(f"\n[2] Nap du lieu lich su cho tai san: {sel_asset}:")
    loader = DataLoader() if DataLoader is not None else None
    df_market = loader.get_indicator(sel_asset, include_ohlcv=True) if loader is not None else pd.DataFrame()
    if loader is not None and hasattr(loader, "close"):
        loader.close()

    print(f"   -> Lay duoc {len(df_market)} phien giao dich.")

    # 3. Tính toán bảng so sánh tác động của toàn bộ các sự kiện
    print(f"\n[3] Bang tong hop tac dong kinh te luong cua cac su kien (Cua so +- {args.window} ngay):")
    summary_df = calculate_all_events_impact(df_market, events_df=events_df, window_days=args.window)
    disp_cols = ["event_date", "event_name", "impact_level", "cumulative_return", "volatility", "max_drawdown"]
    formatted_summary = summary_df[disp_cols].copy()
    formatted_summary["cumulative_return"] = formatted_summary["cumulative_return"].apply(lambda v: f"{v:+.2%}")
    formatted_summary["volatility"] = formatted_summary["volatility"].apply(lambda v: f"{v:.2%}")
    formatted_summary["max_drawdown"] = formatted_summary["max_drawdown"].apply(lambda v: f"{v:.2%}")
    print(formatted_summary.to_string(index=False))

    # 4. Khởi tạo biểu đồ Linked Views (Master/Detail)
    print(f"\n[4] Khoi tao bieu do Linked Views (Brush-and-Link) voi su kien: {args.event}:")
    fig_linked = plot_linked_event_view(df_market, event_key=args.event, window_days=args.window, indicator_key=sel_asset)
    print(f"   -> Subplots count: {len(fig_linked.layout.annotations)} chu thich layout.")
    print(f"   -> Traces count: {len(fig_linked.data)}")

    # 5. Mở trình duyệt nếu có cờ --show
    if args.show:
        print("\n[5] Dang mo bieu do Linked Views tren trinh duyet...")
        fig_linked.show()

    print("\n" + "=" * 75)
    print("HOAN THANH THANH CONG TOAN BO TINH NANG COMMIT 5!")
    print("=" * 75)

def load_multi_asset_prices(
    indicators: Optional[List[str]] = None,
    start_date: Optional[Union[str, pd.Timestamp]] = None,
    end_date: Optional[Union[str, pd.Timestamp]] = None,
    loader: Optional[Any] = None,
) -> pd.DataFrame:
    """
    Nạp đồng thời chuỗi giá đóng cửa và khối lượng của cả chỉ số (fact_timeseries)
    lẫn 5 cổ phiếu đầu ngành (fact_vn_bluechips) để phục vụ so sánh đa khung nhìn
    trong cửa sổ biến cố [T - k, T + k].
    """
    if indicators is None:
        indicators = ["VNINDEX", "SP500", "USDVND", "VCB", "FPT", "HPG", "VIC", "MWG"]

    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        ts_indicators = [i for i in indicators if i not in ("VCB", "FPT", "HPG", "VIC", "MWG")]
        bc_indicators = [i for i in indicators if i in ("VCB", "FPT", "HPG", "VIC", "MWG")]

        frames = []
        for ind in ts_indicators:
            df_ind = loader.get_indicator(ind, start=start_date, end=end_date, include_ohlcv=True)
            if not df_ind.empty:
                df_ind["date"] = pd.to_datetime(df_ind["date"]).dt.tz_localize(None)
                c_val = "close" if "close" in df_ind.columns else "raw_value"
                sub = df_ind[["date", c_val, "volume"]].copy()
                sub = sub.rename(columns={c_val: f"{ind}_close", "volume": f"{ind}_volume"})
                frames.append(sub)

        if bc_indicators:
            df_bc = loader.get_bluechips(tickers=bc_indicators, start=start_date, end=end_date)
            if not df_bc.empty:
                df_bc["date"] = pd.to_datetime(df_bc["date"]).dt.tz_localize(None)
                for ticker in bc_indicators:
                    t_sub = df_bc[df_bc["ticker"] == ticker][["date", "close", "volume"]].copy()
                    t_sub = t_sub.rename(columns={"close": f"{ticker}_close", "volume": f"{ticker}_volume"})
                    frames.append(t_sub)

        if not frames:
            return pd.DataFrame()

        merged = frames[0]
        for f_sub in frames[1:]:
            merged = pd.merge(merged, f_sub, on="date", how="outer")

        return merged.sort_values("date").reset_index(drop=True)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()
