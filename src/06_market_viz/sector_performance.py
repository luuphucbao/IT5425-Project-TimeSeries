# ==============================================================================
# TỆP: src/06_market_viz/sector_performance.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Phân hóa 5 ngành (Base-100/Excess Return), Market/FX Beta và thuật toán chống đè nhãn.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P6-LABEL-RESOLVE] Thuật toán tự động giãn nhãn cuối đường chống đè chữ
#   - [P6-BETA-DUAL] Tính độ nhạy Market Beta (VNI) & FX Beta (USD/VND) 5 ngành
# ==============================================================================
# sector_performance.py - So sánh Sức mạnh Tương đối Ngành & Độ nhạy Beta Vĩ mô
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Edward Tufte (Data-Ink Ratio), Claus Wilke (Visual Encoding)

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List, Tuple
import datetime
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

try:
    from .constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_MUTED,
        COLOR_GRID,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        COOLWARM_DIVERGING_SCALE,
        QUALITATIVE_PALETTE,
        BLUECHIP_ASSETS,
        ASSET_METADATA,
        get_tufte_layout,
    )
except (ImportError, ValueError):
    from constants import (
        COLOR_PRIMARY,
        COLOR_SECONDARY,
        COLOR_ACCENT,
        COLOR_MUTED,
        COLOR_GRID,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        COOLWARM_DIVERGING_SCALE,
        QUALITATIVE_PALETTE,
        BLUECHIP_ASSETS,
        ASSET_METADATA,
        get_tufte_layout,
    )

# Bảng màu chuyên biệt cho 5 ngành trụ cột
SECTOR_COLORS: Dict[str, str] = {
    "VCB": "#059669",  # Ngân hàng - Emerald Green
    "FPT": "#2563EB",  # Công nghệ - Royal Blue
    "HPG": "#D97706",  # Thép & Vật liệu - Amber
    "VIC": "#DC2626",  # Bất động sản - Crimson Red
    "MWG": "#7C3AED",  # Bán lẻ - Violet Purple
    "VNINDEX": "#64748B",  # Thị trường chung - Slate Gray
}

SECTOR_NAMES_VI: Dict[str, str] = {
    "VCB": "Ngân hàng",
    "FPT": "Công nghệ",
    "HPG": "Thép & Vật liệu",
    "VIC": "Bất động sản",
    "MWG": "Bán lẻ",
}


# ------------------------------------------------------------------------------
# 2. NẠP VÀ CHUẨN HÓA DỮ LIỆU SỨC MẠNH NGÀNH (REBASED BASE-100)
# ------------------------------------------------------------------------------
def load_sector_data(
    tickers: Optional[List[str]] = None,
    start_date: Optional[Union[str, pd.Timestamp]] = None,
    end_date: Optional[Union[str, pd.Timestamp]] = None,
    loader: Optional[Any] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Nạp chuỗi giá và chỉ số sức mạnh tương đối của 5 ngành trụ cột Việt Nam
    và chỉ số chuẩn VN-Index từ DuckDB Gold Lakehouse.

    Parameters
    ----------
    tickers : List[str], optional
        Danh sách mã cổ phiếu đại diện ngành (Mặc định: ['VCB', 'FPT', 'HPG', 'VIC', 'MWG']).
    start_date : str or pd.Timestamp, optional
        Ngày bắt đầu tính toán.
    end_date : str or pd.Timestamp, optional
        Ngày kết thúc tính toán.
    loader : DataLoader, optional
        Đối tượng DataLoader tái sử dụng; nếu None sẽ tự khởi tạo.

    Returns
    -------
    Tuple[pd.DataFrame, pd.DataFrame]
        - df_sector: DataFrame bảng dài chứa date, ticker, sector_name, close, rebased_100, excess_cum_pct.
        - df_vni: DataFrame chuỗi giá VNINDEX chứa date, close, rebased_100.
    """
    if tickers is None:
        tickers = list(BLUECHIP_ASSETS)

    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        # 1. Lấy dữ liệu cổ phiếu ngành
        df_bc = loader.get_bluechips(tickers=tickers, start=start_date, end=end_date)
        # 2. Lấy dữ liệu VN-Index làm chuẩn
        df_vni_raw = loader.get_indicator("VNINDEX", start=start_date, end=end_date, include_ohlcv=True)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if df_bc.empty or df_vni_raw.empty:
        return pd.DataFrame(), pd.DataFrame()

    if "close" not in df_vni_raw.columns and "raw_value" in df_vni_raw.columns:
        df_vni_raw["close"] = df_vni_raw["raw_value"]

    # Chuẩn hóa thời gian về pd.Timestamp
    df_bc["date"] = pd.to_datetime(df_bc["date"]).dt.tz_localize(None)
    df_vni_raw["date"] = pd.to_datetime(df_vni_raw["date"]).dt.tz_localize(None)

    df_vni = df_vni_raw.sort_values("date").dropna(subset=["close"]).reset_index(drop=True)
    vni_base_close = float(df_vni.iloc[0]["close"]) if not df_vni.empty else 1.0
    df_vni["rebased_100"] = (df_vni["close"] / vni_base_close) * 100.0

    # Chuẩn hóa Base-100 cho từng cổ phiếu ngành
    sector_dfs = []
    vni_rebased_map = dict(zip(df_vni["date"], df_vni["rebased_100"]))

    for ticker, group in df_bc.groupby("ticker"):
        grp = group.sort_values("date").dropna(subset=["close"]).copy()
        if grp.empty:
            continue
        base_close = float(grp.iloc[0]["close"])
        grp["rebased_100"] = (grp["close"] / base_close) * 100.0
        grp["vni_rebased_100"] = grp["date"].map(vni_rebased_map).ffill().fillna(100.0)
        grp["excess_cum_pct"] = grp["rebased_100"] - grp["vni_rebased_100"]
        grp["sector_vi"] = grp["ticker"].map(SECTOR_NAMES_VI).fillna(grp["sector_name"])
        sector_dfs.append(grp)

    df_sector = pd.concat(sector_dfs, ignore_index=True) if sector_dfs else pd.DataFrame()
    return df_sector, df_vni


# ------------------------------------------------------------------------------
# 3. TÍNH TOÁN MA TRẬN ĐỘ NHẠY BETA & HỆ SỐ TƯƠNG QUAN VĨ MÔ
# ------------------------------------------------------------------------------
# [P6-BETA-DUAL] Tính độ nhạy Market Beta (VNI) & FX Beta (USD/VND) 5 ngành
def compute_sector_macro_betas(
    tickers: Optional[List[str]] = None,
    start_date: Optional[Union[str, pd.Timestamp]] = None,
    end_date: Optional[Union[str, pd.Timestamp]] = None,
    loader: Optional[Any] = None,
) -> pd.DataFrame:
    """
    Ước lượng ma trận độ nhạy cảm của 5 ngành đối với:
    - Market Beta (beta_vni) tính trên lợi suất ngày của HOSE.
    - FX Sensitivity (beta_usdvnd) độ nhạy với biến động tỷ giá USD/VND.
    - Tương quan chéo với US10Y, Giá dầu OIL_WTI và Chỉ số USD DXY.
    - Macro Sensitivity đối với Biến động Lãi suất Việt Nam (vn_rate_diff) và Mỹ (fedfunds_diff).

    Returns
    -------
    pd.DataFrame
        Bảng tổng hợp hệ số Beta và tương quan vĩ mô của 5 ngành.
    """
    if tickers is None:
        tickers = list(BLUECHIP_ASSETS)

    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        # Lấy lợi suất ngày trên tập ngày giao dịch thực tế của HOSE
        df_ret = loader.get_aligned_returns(only_vn_trading_days=True, start=start_date, end=end_date)
        df_bc = loader.get_bluechips(tickers=tickers, start=start_date, end=end_date)
        df_macro = loader.get_macro(start=start_date, end=end_date)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if df_ret.empty or df_bc.empty:
        return pd.DataFrame()

    df_ret["date"] = pd.to_datetime(df_ret["date"]).dt.tz_localize(None)
    df_bc["date"] = pd.to_datetime(df_bc["date"]).dt.tz_localize(None)

    # Pivot lợi suất logarit của các mã bluechips
    pivot_bc = df_bc.pivot(index="date", columns="ticker", values="log_return")

    # Merge lợi suất thị trường và tỷ giá
    merged = pd.merge(df_ret, pivot_bc, on="date", how="inner").dropna(subset=["VNINDEX_log_return"])

    records = []
    var_vni = merged["VNINDEX_log_return"].var()
    var_fx = merged["USDVND_log_return"].var() if "USDVND_log_return" in merged.columns else np.nan

    for ticker in tickers:
        if ticker not in merged.columns:
            continue
        sub = merged[[ticker, "VNINDEX_log_return", "SP500_log_return", "OIL_WTI_log_return", "US10Y_log_return", "USDVND_log_return"]].dropna()
        if len(sub) < 30:
            continue

        cov_vni = np.cov(sub[ticker], sub["VNINDEX_log_return"])[0, 1]
        beta_vni = (cov_vni / var_vni) if var_vni > 0 else np.nan
        corr_vni = sub[ticker].corr(sub["VNINDEX_log_return"])

        cov_fx = np.cov(sub[ticker], sub["USDVND_log_return"])[0, 1] if "USDVND_log_return" in sub.columns else np.nan
        beta_fx = (cov_fx / var_fx) if pd.notna(var_fx) and var_fx > 0 else np.nan
        corr_fx = sub[ticker].corr(sub["USDVND_log_return"]) if "USDVND_log_return" in sub.columns else np.nan

        corr_sp500 = sub[ticker].corr(sub["SP500_log_return"]) if "SP500_log_return" in sub.columns else np.nan
        corr_oil = sub[ticker].corr(sub["OIL_WTI_log_return"]) if "OIL_WTI_log_return" in sub.columns else np.nan
        corr_us10y = sub[ticker].corr(sub["US10Y_log_return"]) if "US10Y_log_return" in sub.columns else np.nan

        ann_vol = sub[ticker].std() * np.sqrt(252) * 100.0

        records.append({
            "ticker": ticker,
            "sector": SECTOR_NAMES_VI.get(ticker, ticker),
            "beta_vni": round(float(beta_vni), 3),
            "corr_vni": round(float(corr_vni), 3),
            "beta_usdvnd": round(float(beta_fx), 3),
            "corr_usdvnd": round(float(corr_fx), 3),
            "corr_sp500": round(float(corr_sp500), 3),
            "corr_oil": round(float(corr_oil), 3),
            "corr_us10y": round(float(corr_us10y), 3),
            "ann_volatility_pct": round(float(ann_vol), 2),
        })

    return pd.DataFrame(records)


# ------------------------------------------------------------------------------
# 4. TRỰC QUAN HÓA BIỂU ĐỒ SỨC MẠNH TƯƠNG ĐỐI NGÀNH (DIRECT LABELING)
# ------------------------------------------------------------------------------
# [P6-LABEL-RESOLVE] Thuật toán tự động giãn nhãn cuối đường chống đè chữ
def _resolve_label_positions(items: List[Dict[str, Any]], min_gap: float) -> Dict[str, float]:
    """
    Chống va chạm nhãn dọc (Vertical Collision Avoidance) cho Direct Labeling.
    Nhận danh sách các item kèm 'key' và 'y', trả về dict {key: resolved_y}.
    Đảm bảo mỗi cặp nhãn liền kề cách nhau ít nhất min_gap theo trục Y.
    """
    if not items:
        return {}
    if len(items) == 1:
        return {items[0]["key"]: float(items[0]["y"])}

    # Sắp xếp theo Y tăng dần
    sorted_items = sorted(items, key=lambda x: float(x["y"]))
    resolved_y = [float(x["y"]) for x in sorted_items]

    # Lan truyền đẩy lên để đảm bảo khoảng cách tối thiểu
    for i in range(1, len(resolved_y)):
        if resolved_y[i] - resolved_y[i - 1] < min_gap:
            resolved_y[i] = resolved_y[i - 1] + min_gap

    # Cân bằng lại trọng tâm (Center adjustment) để không bị lệch quá cao
    orig_center = (float(sorted_items[0]["y"]) + float(sorted_items[-1]["y"])) / 2.0
    new_center = (resolved_y[0] + resolved_y[-1]) / 2.0
    shift = orig_center - new_center
    resolved_y = [y + shift for y in resolved_y]

    return {sorted_items[i]["key"]: resolved_y[i] for i in range(len(sorted_items))}


def rebase_sector_and_vni_data(
    df_sector: pd.DataFrame,
    df_vni: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Chuẩn hóa động Base-100 và Excess Return theo mốc đầu tiên của khoảng thời gian được lọc.
    Đảm bảo mỗi mã bắt đầu từ 100.0 điểm và đường Excess xuất phát từ 0.0%.
    """
    if df_sector.empty:
        return df_sector, df_vni

    df_sector = df_sector.copy()
    df_vni = df_vni.copy() if not df_vni.empty else pd.DataFrame()

    if not df_vni.empty and "close" in df_vni.columns:
        df_vni = df_vni.sort_values("date").copy()
        vni_first_close = float(df_vni.iloc[0]["close"])
        if vni_first_close > 0:
            df_vni["rebased_100"] = (df_vni["close"] / vni_first_close) * 100.0

    vni_rebased_map = dict(zip(df_vni["date"], df_vni["rebased_100"])) if not df_vni.empty else {}

    if "close" in df_sector.columns:
        rebased_groups = []
        for ticker in df_sector["ticker"].unique():
            grp = df_sector[df_sector["ticker"] == ticker].sort_values("date").copy()
            first_close = float(grp.iloc[0]["close"]) if not grp.empty else 0.0
            if first_close > 0:
                grp["rebased_100"] = (grp["close"] / first_close) * 100.0
            if vni_rebased_map:
                grp["vni_rebased_100"] = grp["date"].map(vni_rebased_map).ffill().fillna(100.0)
                grp["excess_cum_pct"] = grp["rebased_100"] - grp["vni_rebased_100"]
            rebased_groups.append(grp)
        if rebased_groups:
            df_sector = pd.concat(rebased_groups, ignore_index=True)

    return df_sector, df_vni


def build_sector_relative_strength_chart(
    df_sector: pd.DataFrame,
    df_vni: pd.DataFrame,
    mode: str = "rebased_100",
    focus_asset: Optional[str] = None,
    height: int = 580,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Vẽ biểu đồ So sánh Sức mạnh Tương đối 5 Ngành trụ cột Việt Nam.
    Tuân thủ nguyên lý Edward Tufte & Claus Wilke (Focus + Context):
    - Hỗ trợ chế độ Focus + Context: Làm sáng đậm ngành được chọn và làm mờ các ngành còn lại.
    - Loại bỏ hộp viền và chú thích thừa, ghi nhãn trực tiếp ở cuối đường (Direct Labeling).
    - Tích hợp thuật toán chống đè nhãn dọc _resolve_label_positions.
    - Hỗ trợ 2 chế độ: 'rebased_100' (Chuẩn hóa gốc 100) và 'excess_cum_pct' (Lợi suất vượt trội vs VNI).
    """
    if df_sector.empty:
        fig = go.Figure()
        fig.update_layout(title="Không có dữ liệu ngành để hiển thị.")
        return fig

    # 0. Chuẩn hóa động (Dynamic Rebasing): Mốc đầu tiên của khoảng thời gian luôn xuất phát từ 100.0 điểm
    df_sector, df_vni = rebase_sector_and_vni_data(df_sector, df_vni)

    fig = go.Figure()

    is_excess_mode = (mode.lower() == "excess_cum_pct")
    label_candidates: List[Dict[str, Any]] = []

    # Cấu hình màu sắc cho chế độ Focus + Context:
    # Các đường còn lại giữ nguyên màu nhưng làm mờ xuống 35% để nhìn rõ đường nét làm nền (không bị biến mất)
    focus_key = (
        str(focus_asset).upper().strip()
        if focus_asset and str(focus_asset).strip().lower() not in ("tất cả", "all", "none", "")
        else None
    )
    muted_text_color = "#94A3B8" if dark_mode else "#64748B"

    # 1. Đường cơ sở (Baseline): Trong mode rebased là đường VN-Index, trong excess là đường 0.0%
    if is_excess_mode:
        min_date = df_sector["date"].min()
        max_date = df_sector["date"].max()
        fig.add_trace(
            go.Scatter(
                x=[min_date, max_date],
                y=[0.0, 0.0],
                mode="lines",
                line=dict(color="#94A3B8" if dark_mode else "#64748B", width=1.5, dash="dash"),
                name="Mốc VN-Index (0.0% Excess)",
                hoverinfo="skip",
            )
        )
    elif not df_vni.empty:
        is_vni_focused = (focus_key == "VNINDEX") if focus_key else False
        is_other_focused = (focus_key is not None and focus_key != "VNINDEX")

        if is_vni_focused:
            vni_color = "#38BDF8" if dark_mode else SECTOR_COLORS["VNINDEX"]
            vni_width = 3.8
            vni_opacity = 1.0
            vni_text_color = vni_color
        elif is_other_focused:
            vni_color = "#94A3B8"
            vni_width = 1.5
            vni_opacity = 0.35
            vni_text_color = muted_text_color
        else:
            vni_color = "#94A3B8" if dark_mode else SECTOR_COLORS["VNINDEX"]
            vni_width = 2.5
            vni_opacity = 1.0
            vni_text_color = vni_color

        fig.add_trace(
            go.Scatter(
                x=df_vni["date"],
                y=df_vni["rebased_100"],
                mode="lines",
                line=dict(color=vni_color, width=vni_width, dash="solid"),
                connectgaps=True,
                opacity=vni_opacity,
                name="<b>VN-Index (Thị trường chung)</b>",
                hovertemplate="<b>VN-Index:</b> %{y:.1f} điểm<extra></extra>",
            )
        )
        last_vni = df_vni.iloc[-1]
        label_candidates.append({
            "key": "VNINDEX",
            "date": last_vni["date"],
            "y": float(last_vni["rebased_100"]),
            "text": f"<b>VN-Index</b>: {last_vni['rebased_100']:.1f}",
            "color": vni_text_color,
            "is_focused": is_vni_focused,
        })

    # 2. Vẽ các đường cổ phiếu ngành
    tickers = df_sector["ticker"].unique()
    for ticker in tickers:
        sub = df_sector[df_sector["ticker"] == ticker].sort_values("date")
        if sub.empty:
            continue

        orig_color = SECTOR_COLORS.get(ticker, QUALITATIVE_PALETTE[0])
        sector_name = SECTOR_NAMES_VI.get(ticker, ticker)

        is_ticker_focused = (focus_key == ticker) if focus_key else False
        is_other_focused = (focus_key is not None and focus_key != ticker)

        if is_ticker_focused:
            line_color = orig_color
            line_width = 3.8
            line_opacity = 1.0
            text_color = orig_color
        elif is_other_focused:
            # Giữ nguyên màu sắc gốc của mã đó nhưng giảm opacity xuống 0.35 (làm mờ rõ nét chứ không xóa mất)
            line_color = orig_color
            line_width = 1.5
            line_opacity = 0.35
            text_color = muted_text_color
        else:
            line_color = orig_color
            line_width = 2.0
            line_opacity = 1.0
            text_color = orig_color

        y_vals = sub["excess_cum_pct"] if is_excess_mode else sub["rebased_100"]
        unit_label = "% vượt trội" if is_excess_mode else "điểm (Base 100)"

        fig.add_trace(
            go.Scatter(
                x=sub["date"],
                y=y_vals,
                mode="lines",
                line=dict(color=line_color, width=line_width),
                connectgaps=True,
                opacity=line_opacity,
                name=f"{ticker} ({sector_name})",
                hovertemplate=f"<b>{ticker} ({sector_name}):</b> %{{y:.1f}} {unit_label}<extra></extra>",
            )
        )

        # Gom ứng viên để giải quyết va chạm nhãn
        last_row = sub.iloc[-1]
        last_y = float(last_row["excess_cum_pct"] if is_excess_mode else last_row["rebased_100"])
        sign_str = "+" if last_y > 0 and is_excess_mode else ""
        label_candidates.append({
            "key": ticker,
            "date": last_row["date"],
            "y": last_y,
            "text": f"<b>{ticker}</b> ({sector_name}): {sign_str}{last_y:.1f}",
            "color": text_color,
            "is_focused": is_ticker_focused,
        })

    # 3. Giải quyết va chạm nhãn dọc (Vertical Collision Resolution)
    if label_candidates:
        all_y = [c["y"] for c in label_candidates]
        y_span = max(all_y) - min(all_y) if len(all_y) > 1 else 10.0
        min_gap = max(0.045 * y_span, 1.8 if is_excess_mode else 3.8)
        resolved_dict = _resolve_label_positions(label_candidates, min_gap=min_gap)

        for cand in label_candidates:
            tgt_y = resolved_dict.get(cand["key"], cand["y"])
            need_arrow = abs(tgt_y - cand["y"]) > 0.4
            is_foc = cand.get("is_focused", False)
            font_size = 12 if is_foc else (10 if focus_key else 11)
            fig.add_annotation(
                x=cand["date"],
                y=tgt_y,
                text=f" {cand['text']}",
                showarrow=need_arrow,
                arrowhead=1,
                arrowsize=0.8,
                arrowwidth=0.8,
                arrowcolor=cand["color"],
                ax=12 if need_arrow else 0,
                ay=0,
                xanchor="left",
                yanchor="middle",
                font=dict(color=cand["color"], size=font_size, family="system-ui, sans-serif"),
            )

    # 4. Layout Tufte
    title_text = (
        "<b>Lợi suất Vượt trội Tích lũy 5 Ngành Trụ cột so với VN-Index (Excess Cumulative Return %)</b>"
        if is_excess_mode
        else "<b>Sức mạnh Tương đối 5 Ngành Trụ cột Việt Nam (Chuẩn hóa Base = 100) vs VN-Index</b>"
    )
    y_axis_title = "Lợi suất Vượt trội so với VN-Index (%)" if is_excess_mode else "Chỉ số Sức mạnh Tương đối (Base = 100)"

    base_layout = get_tufte_layout(title=title_text, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    fig.update_layout(
        margin=dict(l=60, r=185, t=65, b=40),  # Đủ rộng để chứa nhãn Direct Labeling không bị cắt
        showlegend=False,  # Direct Labeling đã thay thế hoàn toàn Legend
    )
    fig.update_yaxes(
        title=dict(text=y_axis_title, font=dict(size=12, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=grid_color,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
    )
    return fig


# ------------------------------------------------------------------------------
# 5. TRỰC QUAN HÓA MA TRẬN BETA & ĐỘ NHẠY VĨ MÔ
# ------------------------------------------------------------------------------
def build_sector_beta_chart(
    df_betas: pd.DataFrame,
    height: int = 500,
    dark_mode: bool = False,
    sort_by: str = "beta_vni",
) -> go.Figure:
    """
    Vẽ biểu đồ 2 panel kết hợp:
    - Panel 1 (Trái - 48%): Grouped Bar Chart so sánh trực diện Market Beta (beta_vni)
      và FX Beta (beta_usdvnd) của từng ngành.
    - Panel 2 (Phải - 52%): Heatmap độ nhạy cảm và hệ số tương quan vĩ mô của 5 ngành.
    - Tích hợp shared_yaxes=True để chống tràn chữ trục Y vào Heatmap.
    - sort_by (Ordering of Bars - L10(1)):
        + 'beta_vni' (mặc định): Sắp xếp Market Beta giảm dần từ trên xuống dưới.
        + 'beta_usdvnd': Sắp xếp FX Beta tăng dần từ âm sâu nhất ở trên cùng.
        + 'ticker': Cố định thứ tự theo mã cổ phiếu A-Z từ trên xuống dưới (tối ưu spatial memory khi tua thời gian).
    """
    if df_betas.empty:
        fig = go.Figure()
        fig.update_layout(title="Không có dữ liệu Beta ngành.")
        return fig

    # Trong Plotly horizontal bar (orientation='h'), phần tử cuối list nằm ở TRÊN CÙNG trục Y.
    df_plot = df_betas.copy()
    if sort_by == "beta_vni" and "beta_vni" in df_plot.columns:
        df_plot = df_plot.sort_values("beta_vni", ascending=True, na_position="first")
    elif sort_by == "beta_usdvnd" and "beta_usdvnd" in df_plot.columns:
        df_plot = df_plot.sort_values("beta_usdvnd", ascending=False, na_position="first")
    elif sort_by == "ticker" and "ticker" in df_plot.columns:
        df_plot = df_plot.sort_values("ticker", ascending=False)

    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    fig = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.48, 0.52],
        shared_yaxes=True,
        subplot_titles=[
            "<b>1. Độ nhạy Market Beta (VNI) & FX Beta (USD/VND)</b>",
            "<b>2. Ma trận Tương quan Vĩ mô 5 Ngành</b>",
        ],
        horizontal_spacing=0.06,
    )

    # Label hàng: Ticker + Tên ngành (Chỉ hiển thị 1 lần bên trái nhờ shared_yaxes=True)
    y_labels = [f"{r['ticker']} - {r['sector']}" for _, r in df_plot.iterrows()]

    # 1. Grouped Horizontal Bar Chart (Panel 1 - Trái): Biểu diễn Beta riêng biệt
    beta_vni_vals = df_plot["beta_vni"].tolist()
    beta_fx_vals = df_plot["beta_usdvnd"].tolist()

    bar_vni_color = "#38BDF8" if dark_mode else "#102C57"
    bar_fx_color = "#2DD4BF" if dark_mode else "#0D9488"

    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=beta_vni_vals,
            orientation="h",
            name="Market Beta (β VNI)",
            marker=dict(color=bar_vni_color),
            text=[f"{v:.2f}" for v in beta_vni_vals],
            textposition="auto",
            textfont=dict(color="#FFFFFF", size=10),
            hovertemplate="<b>%{y}</b><br>Market Beta: %{x:.2f}<extra></extra>",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=beta_fx_vals,
            orientation="h",
            name="FX Sensitivity (β USD/VND)",
            marker=dict(color=bar_fx_color),
            text=[f"{v:.2f}" for v in beta_fx_vals],
            textposition="auto",
            textfont=dict(color="#FFFFFF", size=10),
            hovertemplate="<b>%{y}</b><br>FX Beta: %{x:.2f}<extra></extra>",
        ),
        row=1,
        col=1,
    )

    # Đường tham chiếu Beta = 1.0 (Ngang bằng biến động thị trường)
    # Đặt nhãn annotation ở 'bottom right' để tránh đè lên tiêu đề biểu đồ
    fig.add_vline(
        x=1.0,
        line_dash="dot",
        line_color="#EF4444" if dark_mode else "#DC2626",
        line_width=1.5,
        annotation_text="β = 1.0 (Mốc thị trường)",
        annotation_position="bottom right",
        annotation_font=dict(size=10, color="#EF4444" if dark_mode else "#DC2626"),
        row=1,
        col=1,
    )

    # 2. Heatmap ma trận hệ số tương quan vĩ mô [-1, +1] (Panel 2 - Phải)
    heat_cols = ["corr_vni", "corr_usdvnd", "corr_oil", "corr_us10y", "corr_sp500"]
    heat_col_names = ["Corr VNI", "Corr FX", "Corr Dầu", "Corr US10Y", "Corr S&P500"]
    z_matrix = df_plot[heat_cols].values

    # Tạo text ma trận định dạng số
    text_matrix = [[f"{val:+.2f}" for val in row] for row in z_matrix]

    fig.add_trace(
        go.Heatmap(
            z=z_matrix,
            x=heat_col_names,
            y=y_labels,
            text=text_matrix,
            texttemplate="%{text}",
            textfont=dict(size=11, family="system-ui, sans-serif", color=text_color),
            colorscale=COOLWARM_DIVERGING_SCALE,
            zmin=-0.6,
            zmax=0.6,
            zmid=0.0,
            showscale=False,
            hoverongaps=False,
            hovertemplate="<b>%{y}</b><br>Chỉ số: %{x}<br>Hệ số tương quan: %{z:+.3f}<extra></extra>",
        ),
        row=1,
        col=2,
    )

    base_layout = get_tufte_layout(
        title="<b>Phân tích Độ nhạy Ngành (Sector Sensitivity) đối với Biến động Thị trường & Tỷ giá USD/VND</b>",
        height=height,
        dark_mode=dark_mode,
    )
    fig.update_layout(**base_layout)
    fig.update_layout(
        barmode="group",
        legend=dict(
            orientation="h",
            traceorder="reversed",
            yanchor="bottom",
            y=1.01,
            xanchor="center",
            x=0.225,
            font=dict(size=11, color=text_color),
            bgcolor="rgba(0,0,0,0)",
        ),
        margin=dict(l=140, r=40, t=105, b=40),
    )

    # Cập nhật tiêu đề con và tạo khoảng cách thông thoáng cho chú giải nằm gọn trong Panel 1
    for annot in fig["layout"]["annotations"]:
        if "1. Độ nhạy" in annot["text"] or "2. Ma trận" in annot["text"]:
            annot["font"] = dict(size=12, color=text_color, family="system-ui, sans-serif")
            annot["y"] = 1.11

    fig.update_xaxes(
        title=dict(text="Giá trị Hệ số Beta", font=dict(size=11, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        row=1,
        col=1,
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=grid_color,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        row=1,
        col=2,
    )
    fig.update_yaxes(
        showgrid=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        categoryorder="array",
        categoryarray=y_labels,
        automargin=True,
        row=1,
        col=1,
    )
    return fig


# ------------------------------------------------------------------------------
# 6. SINH PHÂN TÍCH TỔNG KẾT ĐỘNG (DYNAMIC DOMAIN TAKEAWAYS)
# ------------------------------------------------------------------------------
def build_sector_performance_takeaway(
    df_sector: pd.DataFrame,
    df_vni: Optional[pd.DataFrame] = None,
    is_excess_mode: bool = False,
) -> str:
    """
    Sinh nhận định động về Hiệu suất / Lợi suất vượt trội (đặt ngay dưới biểu đồ Sức mạnh Tương đối).
    """
    if df_sector.empty:
        return ""

    df_sector, df_vni = rebase_sector_and_vni_data(df_sector, df_vni if df_vni is not None else pd.DataFrame())

    perf_list = []
    for ticker in df_sector["ticker"].unique():
        sub = df_sector[df_sector["ticker"] == ticker].sort_values("date")
        if len(sub) >= 2:
            first_row = sub.iloc[0]
            last_row = sub.iloc[-1]
            first_p = float(first_row["close"])
            last_p = float(last_row["close"])
            ret_pct = ((last_p / first_p) - 1.0) * 100.0 if first_p > 0 else 0.0

            excess_pct = float(last_row["excess_cum_pct"]) if "excess_cum_pct" in last_row else ret_pct
            vni_ret_at_date = float(last_row["vni_rebased_100"]) - 100.0 if "vni_rebased_100" in last_row else 0.0

            sector_name = SECTOR_NAMES_VI.get(ticker, ticker)
            perf_list.append({
                "ticker": ticker,
                "sector": sector_name,
                "ret_pct": ret_pct,
                "excess_pct": excess_pct,
                "vni_ret": vni_ret_at_date,
            })

    if not perf_list:
        return ""

    if is_excess_mode:
        perf_list.sort(key=lambda x: x["excess_pct"], reverse=True)
        best = perf_list[0]
        worst = perf_list[-1]

        outperformers = [p for p in perf_list if p["excess_pct"] > 0]
        underperformers = [p for p in perf_list if p["excess_pct"] < 0]

        vni_verb = "tăng" if best["vni_ret"] >= 0 else "biến động"
        vni_base_note = f"(khi VN-Index làm mốc cơ sở {vni_verb} **{best['vni_ret']:+.1f}%**)"

        summary_parts = [
            f"**Lợi suất vượt trội (Alpha vs Thị trường):** Ngành {best['sector']} ({best['ticker']}) "
            f"dẫn đầu toàn diện với mức vượt trội lũy kế **{best['excess_pct']:+.1f}%** {vni_base_note}; "
            f"trong khi ngành {worst['sector']} ({worst['ticker']}) chịu áp lực tụt hậu sâu nhất (**{worst['excess_pct']:+.1f}%** so với VN-Index)."
        ]

        if len(outperformers) >= 1 and len(underperformers) >= 1:
            out_str = ", ".join(f"{p['ticker']} ({p['excess_pct']:+.1f}%)" for p in outperformers)
            under_str = ", ".join(f"{p['ticker']} ({p['excess_pct']:+.1f}%)" for p in underperformers)
            summary_parts.append(f"Nhóm thắng thế thị trường: {out_str}; nhóm yếu thế hơn thị trường: {under_str}.")

        perf_text = " ".join(summary_parts)
    else:
        perf_list.sort(key=lambda x: x["ret_pct"], reverse=True)
        best = perf_list[0]
        worst = perf_list[-1]
        perf_text = (
            f"**Tăng trưởng mạnh nhất:** Ngành {best['sector']} ({best['ticker']}) bứt phá mạnh nhất giai đoạn này "
            f"với mức tăng **{best['ret_pct']:+.1f}%**; trong khi ngành {worst['sector']} ({worst['ticker']}) "
            f"tăng trưởng thấp nhất (**{worst['ret_pct']:+.1f}%**)."
        )

    return f"**Đánh giá Phân hóa Sức mạnh Ngành (Performance Takeaway):**\n- {perf_text}"


def build_sector_macro_beta_takeaway(df_betas: pd.DataFrame) -> str:
    """
    Sinh nhận định động về Độ nhạy thị trường (Market Beta) và Tỷ giá USD/VND (FX Beta),
    đặt ngay dưới bộ biểu đồ Heatmap và Grouped Bar Chart.
    """
    if df_betas.empty:
        return ""

    lines = []
    # 1. Market Beta
    if "beta_vni" in df_betas.columns:
        valid_vni = df_betas.dropna(subset=["beta_vni"]).sort_values("beta_vni", ascending=False)
        if not valid_vni.empty:
            max_b = valid_vni.iloc[0]
            min_b = valid_vni.iloc[-1]
            max_ticker = max_b["ticker"]
            max_sector = max_b.get("sector", SECTOR_NAMES_VI.get(max_ticker, max_ticker))
            max_val = float(max_b["beta_vni"])

            min_ticker = min_b["ticker"]
            min_sector = min_b.get("sector", SECTOR_NAMES_VI.get(min_ticker, min_ticker))
            min_val = float(min_b["beta_vni"])

            lines.append(
                f"- **Độ nhạy thị trường (Market Beta):** Ngành {max_sector} ({max_ticker}) nhạy cảm nhất "
                f"với biến động thị trường (Beta = **{max_val:.2f}**, tính chu kỳ và biên độ dao động cao). "
                f"Ngược lại, ngành {min_sector} ({min_ticker}) biến động ôn hòa hơn, đóng vai trò phòng thủ / trụ đỡ chỉ số (Beta = **{min_val:.2f}**)."
            )

    # 2. FX Beta
    if "beta_usdvnd" in df_betas.columns:
        valid_fx = df_betas.dropna(subset=["beta_usdvnd"]).sort_values("beta_usdvnd", ascending=False)
        if not valid_fx.empty:
            top_fx = valid_fx.iloc[0]
            bot_fx = valid_fx.iloc[-1]
            top_t = top_fx["ticker"]
            top_s = top_fx.get("sector", SECTOR_NAMES_VI.get(top_t, top_t))
            top_v = float(top_fx["beta_usdvnd"])

            bot_t = bot_fx["ticker"]
            bot_s = bot_fx.get("sector", SECTOR_NAMES_VI.get(bot_t, bot_t))
            bot_v = float(bot_fx["beta_usdvnd"])

            lines.append(
                f"- **Tác động tỷ giá USD/VND:** Ngành {top_s} ({top_t}) đồng pha tích cực nhất với biến động USD/VND "
                f"(FX Beta = **{top_v:+.2f}**); trong khi ngành {bot_s} ({bot_t}) chịu áp lực nghịch chiều lớn nhất "
                f"(FX Beta = **{bot_v:+.2f}**)."
            )

    if not lines:
        return ""

    header = "**Kết luận Độ nhạy Vĩ mô & Rủi ro Hệ thống (Macro Sensitivity Takeaway):**"
    return f"{header}\n" + "\n".join(lines)


def build_sector_domain_takeaway(
    df_sector: pd.DataFrame,
    df_betas: pd.DataFrame,
    df_vni: Optional[pd.DataFrame] = None,
    is_excess_mode: bool = False,
) -> str:
    """
    Tổng hợp cả 2 phần nhận định (phục vụ tương thích ngược).
    """
    t1 = build_sector_performance_takeaway(df_sector, df_vni=df_vni, is_excess_mode=is_excess_mode)
    t2 = build_sector_macro_beta_takeaway(df_betas)
    parts = [p for p in [t1, t2] if p]
    return "\n\n".join(parts)

