# ==============================================================================
# TỆP: src/06_market_viz/distribution.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Phân phối lợi suất 4 chu kỳ kinh tế (Violin, Ridgeline, Kurtosis, CVaR 95%).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P6-VIOLIN-TAIL] Biểu đồ Violin 4 chu kỳ bóc trần phân phối đuôi béo & Kurtosis
# ==============================================================================
# distribution.py - Trực quan hóa phân phối lợi suất đa chiều bằng Violin và Ridge Plots
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
from scipy.stats import gaussian_kde, skew, kurtosis
import plotly.graph_objects as go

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
        ECONOMIC_REGIMES,
        QUALITATIVE_PALETTE,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_PRIMARY,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        DEFAULT_ASSETS,
        get_tufte_layout,
        get_asset_metadata,
        get_available_assets,
    )
except (ImportError, ValueError):
    from constants import (
        ECONOMIC_REGIMES,
        QUALITATIVE_PALETTE,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
        COLOR_PRIMARY,
        COLOR_BG,
        COLOR_DARK_TEXT,
        COLOR_DARK_SUBTEXT,
        COLOR_DARK_GRID,
        COLOR_DARK_BG,
        DEFAULT_ASSETS,
        get_tufte_layout,
        get_asset_metadata,
        get_available_assets,
    )


# ------------------------------------------------------------------------------
# 2. PHÂN ĐOẠN DỮ LIỆU THEO CHU KỲ KINH TẾ (ECONOMIC REGIMES)
# ------------------------------------------------------------------------------
def assign_economic_regime(
    df: pd.DataFrame,
    date_col: str = "date",
    regimes: Optional[List[Dict[str, Any]]] = None,
) -> pd.DataFrame:
    """
    Phân đoạn từng dòng dữ liệu chuỗi thời gian vào các chu kỳ kinh tế tương ứng.

    Danh mục 4 chu kỳ chuẩn (ECONOMIC_REGIMES):
    1. pre_covid: Bình thường mới (2015-01-01 đến 2019-12-31)
    2. covid_shock: Đại dịch Covid-19 & Bơm tiền (2020-01-01 đến 2021-12-31)
    3. tightening: Lạm phát & Thắt chặt Tiền tệ (2022-01-01 đến 2023-12-31)
    4. recovery: Phục hồi & Chu kỳ mới (2024-01-01 đến 2024-12-31)

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa cột datetime date_col.
    date_col : str
        Tên cột ngày tháng (mặc định 'date').
    regimes : List[Dict[str, Any]], optional
        Danh mục các chu kỳ; mặc định lấy ECONOMIC_REGIMES từ constants.

    Returns
    -------
    pd.DataFrame
        DataFrame được bổ sung cột 'regime_id', 'regime_name', 'regime_color'.
    """
    if regimes is None:
        regimes = ECONOMIC_REGIMES

    out = df.copy()
    out[date_col] = pd.to_datetime(out[date_col])

    def find_regime(dt: pd.Timestamp) -> Tuple[str, str, str]:
        """Tra cứu mã, tên và màu chu kỳ kinh tế tương ứng với một mốc thời gian."""
        dt_str = dt.strftime("%Y-%m-%d")
        for r in regimes:
            if r["start"] <= dt_str <= r["end"]:
                return r["id"], r["name"], r.get("color", COLOR_PRIMARY)
        return "other", "Khac", COLOR_SUBTEXT

    regime_tuples = out[date_col].apply(find_regime)
    out["regime_id"] = [t[0] for t in regime_tuples]
    out["regime_name"] = [t[1] for t in regime_tuples]
    out["regime_color"] = [t[2] for t in regime_tuples]

    return out


# ------------------------------------------------------------------------------
# 3. TÍNH TOÁN CÁC THỐNG KÊ PHÂN PHỐI BẬC CAO (MOMENTS & FAT TAIL RISK)
# ------------------------------------------------------------------------------
def compute_distribution_statistics(series: pd.Series, name: str = "") -> Dict[str, Any]:
    """
    Tính toán các tham số thống kê mô tả và các moment bậc cao của phân phối lợi suất:
    - Trung bình (Mean), Độ lệch chuẩn (Std / Volatility)
    - Độ xiên (Skewness): Độ bất đối xứng (giá trị âm thể hiện rủi ro sụt giảm sốc)
    - Độ nhọn (Excess Kurtosis): Độ dày của đuôi phân phối (so với phân phối chuẩn = 0)
    - Giá trị chịu rủi ro VaR 95% và CVaR 95% (Expected Shortfall)

    Parameters
    ----------
    series : pd.Series
        Chuỗi lợi suất log_return hoặc daily_return.
    name : str
        Tên chuỗi dữ liệu.

    Returns
    -------
    Dict[str, Any]
        Từ điển chứa các tham số thống kê.
    """
    clean = series.dropna().astype(float)
    if len(clean) == 0:
        return {}

    n = len(clean)
    mean_val = float(clean.mean())
    std_val = float(clean.std())
    skew_val = float(skew(clean))
    kurt_val = float(kurtosis(clean))  # Fisher's excess kurtosis (Normal = 0)

    q25 = float(np.percentile(clean, 25))
    median_val = float(clean.median())
    q75 = float(np.percentile(clean, 75))
    iqr = q75 - q25

    # Giá trị chịu rủi ro Value-at-Risk (5%)
    var_95 = float(np.percentile(clean, 5))
    # Conditional VaR (Expected Shortfall dưới ngưỡng 5%)
    tail_returns = clean[clean <= var_95]
    cvar_95 = float(tail_returns.mean()) if len(tail_returns) > 0 else var_95

    return {
        "name": name,
        "count": n,
        "mean": mean_val,
        "std": std_val,
        "skewness": skew_val,
        "kurtosis": kurt_val,
        "median": median_val,
        "q25": q25,
        "q75": q75,
        "iqr": iqr,
        "min": float(clean.min()),
        "max": float(clean.max()),
        "var_95": var_95,
        "cvar_95": cvar_95,
    }


# ------------------------------------------------------------------------------
# 4. NẠP DỮ LIỆU LỢI SUẤT VÀ GHÉP CHU KỲ KINH TẾ
# ------------------------------------------------------------------------------
def load_distribution_data(
    asset: str = "VNINDEX",
    loader: Optional[Any] = None,
    start: Optional[Union[str, pd.Timestamp]] = None,
    end: Optional[Union[str, pd.Timestamp]] = None,
) -> pd.DataFrame:
    """
    Nạp chuỗi thời gian của 1 tài sản qua DataLoader SDK và gán chu kỳ kinh tế.

    Parameters
    ----------
    asset : str
        Mã tài sản (ví dụ: 'VNINDEX', 'SP500', 'OIL_WTI', 'US10Y', 'DXY').
    loader : DataLoader, optional
        Đối tượng DataLoader.
    start : str or pd.Timestamp, optional
        Ngày bắt đầu.
    end : str or pd.Timestamp, optional
        Ngày kết thúc.

    Returns
    -------
    pd.DataFrame
        DataFrame chứa 'date', 'log_return', 'close', 'regime_id', 'regime_name', 'regime_color'.
    """
    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    key = asset.upper().strip()
    try:
        raw_df = loader.get_indicator(key, start=start, end=end, include_ohlcv=True)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if raw_df.empty:
        return raw_df

    raw_df["date"] = pd.to_datetime(raw_df["date"])
    out = assign_economic_regime(raw_df, date_col="date")
    out = out.sort_values("date").reset_index(drop=True)
    return out


def load_multi_asset_returns(
    loader: Optional[Any] = None,
    indicator_keys: Optional[List[str]] = None,
    start: Optional[Union[str, pd.Timestamp]] = None,
    end: Optional[Union[str, pd.Timestamp]] = None,
) -> pd.DataFrame:
    """
    Nạp ma trận lợi suất của các tài sản từ DataLoader SDK để so sánh phân phối đa tài sản.
    """
    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        raw_df = loader.get_aligned_returns(indicator_keys=indicator_keys, freq="D", start=start, end=end)
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if raw_df.empty:
        return raw_df

    cols_to_keep = ["date"]
    rename_map = {}
    for col in raw_df.columns:
        if col.endswith("_log_return"):
            clean_name = col.replace("_log_return", "").upper().strip()
            cols_to_keep.append(col)
            rename_map[col] = clean_name

    clean_df = raw_df[cols_to_keep].rename(columns=rename_map)
    clean_df["date"] = pd.to_datetime(clean_df["date"])
    return clean_df.sort_values("date").reset_index(drop=True)


# ------------------------------------------------------------------------------
# 5. TRỰC QUAN HÓA: VIOLIN PLOT TÍCH HỢP BOXPLOT NHÚNG (WILKE & TUFTE)
# ------------------------------------------------------------------------------
# [P6-VIOLIN-TAIL] Biểu đồ Violin 4 chu kỳ bóc trần phân phối đuôi béo & Kurtosis
def plot_distribution_violin(
    df: pd.DataFrame,
    asset: str = "VNINDEX",
    group_by: str = "regime",
    title: Optional[str] = None,
    show_box: bool = True,
    show_points: Union[str, bool] = "outliers",
    height: int = 550,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Xây dựng biểu đồ Violin Plot tích hợp Boxplot nhúng bên trong (Embedded Boxplot).

    Giải thích nguyên lý thị giác (Trả lời câu hỏi vấn đáp của Giảng viên):
    - Tại sao không dùng biểu đồ cột (Bar Chart) truyền thống để biểu diễn trung bình?
      * Biểu đồ cột trung bình "giấu tiệt" rủi ro đuôi (Fat-tails / Kurtosis) và độ lệch (Skewness).
        Lợi suất trung bình của cổ phiếu xấp xỉ 0, nhưng nhà đầu tư có thể phá sản bởi các phiên
        giảm -6% đến -7% nằm ở phần đuôi phân phối.
      * Biểu đồ cột vi phạm nguyên lý tỷ lệ Data-to-Ink (Edward Tufte) vì toàn bộ chiều cao cột
        từ 0 đến giá trị trung bình là "mực chết" không chứa thông tin phân bố.
    - Ưu thế của Violin Plot tích hợp Boxplot:
      * Phản ánh trọn vẹn hàm mật độ xác suất (KDE), thể hiện rõ tính chất đuôi dày và đỉnh nhọn.
      * Boxplot nhúng bên trong thể hiện các thống kê tráng kiện (Median, IQR, Whiskers).
      * Các chấm ngoại lai (Outliers) hiển thị trực tiếp các phiên khủng hoảng cực đoan.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame chứa dữ liệu lợi suất (có cột 'log_return' hoặc nhiều cột lợi suất).
    asset : str
        Mã tài sản đang phân tích (dùng khi group_by='regime').
    group_by : str
        Tiêu chí gom nhóm:
        - 'regime': So sánh 4 chu kỳ kinh tế của cùng 1 tài sản.
        - 'asset': So sánh phân phối giữa các tài sản khác nhau (VNINDEX, SP500, OIL, US10Y, DXY).
    title : str, optional
        Tiêu đề biểu đồ.
    show_box : bool
        Hiển thị hộp Boxplot bên trong mỗi violin (mặc định: True).
    show_points : str or bool
        Hiển thị các điểm dữ liệu: 'outliers' (chỉ điểm ngoại lai), False (không hiện), 'all'.
    height : int
        Chiều cao biểu đồ.

    Returns
    -------
    plotly.graph_objects.Figure
        Figure Plotly tương tác.
    """
    fig = go.Figure()
    key_upper = asset.upper().strip()
    meta = get_asset_metadata(key_upper)
    asset_name = meta.get("name", key_upper)

    # --------------------------------------------------------------------------
    # TRƯỜNG HỢP 1: GOM NHÓM THEO CHU KỲ KINH TẾ (REGIMES)
    # --------------------------------------------------------------------------
    if group_by == "regime":
        # Đảm bảo DataFrame có cột regime
        if "regime_id" not in df.columns:
            work_df = assign_economic_regime(df, date_col="date")
        else:
            work_df = df.copy()

        ret_col = "log_return" if "log_return" in work_df.columns else f"{key_upper}_log_return"
        if ret_col not in work_df.columns:
            cand_cols = [c for c in work_df.columns if "return" in c]
            if cand_cols:
                ret_col = cand_cols[0]
            else:
                raise KeyError(f"Khong tim thay cot log_return trong DataFrame: {list(work_df.columns)}")

        for r in ECONOMIC_REGIMES:
            sub = work_df[work_df["regime_id"] == r["id"]]
            s_ret = sub[ret_col].dropna()
            if s_ret.empty:
                continue

            color = r.get("color", COLOR_PRIMARY)
            regime_label = r.get("short_name", r["name"])

            # Tính toán thống kê để nhúng vào hover
            stats = compute_distribution_statistics(s_ret, name=r["name"])

            hover_text = (
                f"<b>{r['name']}</b><br>"
                f"Số phiên: {stats['count']}<br>"
                f"Trung bình: {stats['mean']:.4f} ({stats['mean']:.2%})<br>"
                f"Trung vị: {stats['median']:.4f}<br>"
                f"Độ lệch chuẩn: {stats['std']:.4f}<br>"
                f"Độ xiên (Skew): <b>{stats['skewness']:.2f}</b><br>"
                f"Độ nhọn (Kurt): <b>{stats['kurtosis']:.2f}</b><br>"
                f"VaR 95%: {stats['var_95']:.2%}<br>"
                "<extra></extra>"
            )

            fig.add_trace(
                go.Violin(
                    y=s_ret,
                    name=regime_label,
                    box_visible=show_box,
                    meanline_visible=True,
                    points=show_points,
                    line_color=color,
                    fillcolor=f"rgba({hex_to_rgb(color)}, 0.22)",
                    marker=dict(size=4, opacity=0.75, color=color),
                    box_fillcolor=color,
                    box_line_color=COLOR_DARK_TEXT if dark_mode else COLOR_TEXT,
                    box_line_width=1.2,
                    meanline_color="#FFFFFF",
                    meanline_width=2.0,
                    hovertemplate=hover_text,
                )
            )

        if title is None:
            title = (
                f"<b>Phân phối Lợi suất {asset_name} theo Chu kỳ Kinh tế (Violin)</b><br>"
                f"<span style='font-size:12px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>"
                f"Phản ánh độ biến động, độ xiên và hiện tượng đuôi dày"
                f"</span>"
            )

    # --------------------------------------------------------------------------
    # TRƯỜNG HỢP 2: GOM NHÓM THEO DANH MỤC TÀI SẢN (ASSETS)
    # --------------------------------------------------------------------------
    else:
        # Nếu df truyền vào là DataFrame riêng lẻ 1 tài sản, tự động lấy bảng multi-asset returns
        if "close" in df.columns and "volume" in df.columns:
            work_df = load_multi_asset_returns()
        else:
            work_df = df.copy()

        target_assets = [
            c for c in work_df.columns
            if c not in ("date", "regime_id", "regime_name", "regime_color")
            and np.issubdtype(work_df[c].dtype, np.number)
        ]
        if not target_assets:
            target_assets = DEFAULT_ASSETS

        for idx, col in enumerate(target_assets):
            s_ret = work_df[col].dropna()
            if s_ret.empty:
                continue

            clean_key = col.replace("_log_return", "").upper().strip()
            name = get_asset_metadata(clean_key).get("name", clean_key)
            color = QUALITATIVE_PALETTE[idx % len(QUALITATIVE_PALETTE)]

            stats = compute_distribution_statistics(s_ret, name=name)
            hover_text = (
                f"<b>{name}</b><br>"
                f"Số phiên: {stats['count']}<br>"
                f"Trung bình: {stats['mean']:.4f} ({stats['mean']:.2%})<br>"
                f"Độ lệch chuẩn: {stats['std']:.4f}<br>"
                f"Độ xiên (Skew): <b>{stats['skewness']:.2f}</b><br>"
                f"Độ nhọn (Kurt): <b>{stats['kurtosis']:.2f}</b><br>"
                "<extra></extra>"
            )

            fig.add_trace(
                go.Violin(
                    y=s_ret,
                    name=name,
                    box_visible=show_box,
                    meanline_visible=True,
                    points=show_points,
                    line_color=color,
                    fillcolor=f"rgba({hex_to_rgb(color)}, 0.22)",
                    marker=dict(size=4, opacity=0.75, color=color),
                    box_fillcolor=color,
                    box_line_color=COLOR_TEXT,
                    box_line_width=1.2,
                    meanline_color="#FFFFFF",
                    meanline_width=2.0,
                    hovertemplate=hover_text,
                )
            )

        if title is None:
            title = (
                f"<b>So sánh Phân phối Lợi suất Đa Tài sản (Violin)</b><br>"
                f"<span style='font-size:12px; color:{COLOR_SUBTEXT};'>"
                f"Đánh giá rủi ro đuôi và tính bất đối xứng giữa các thị trường"
                f"</span>"
            )

    # Thiết lập layout Tufte
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)

    # Đường tham chiếu r = 0.0
    fig.add_hline(
        y=0.0,
        line_dash="dash",
        line_color="rgba(255,255,255,0.3)" if dark_mode else "rgba(0,0,0,0.3)",
        line_width=1,
    )

    fig.update_yaxes(
        title=dict(text="<b>Lợi suất log hàng ngày (Daily Log Return)</b>", font=dict(size=12, color=text_color)),
        tickformat=".1%",
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
    )

    fig.update_xaxes(
        showgrid=False,
        tickfont=dict(size=10, color=text_color),
        tickangle=0,
    )

    fig.update_layout(
        showlegend=False,
        margin=dict(l=60, r=40, t=70, b=55),
    )

    return fig


# ------------------------------------------------------------------------------
# 6. TRỰC QUAN HÓA: RIDGE PLOT (PHÂN BỐ MẬT ĐỘ KDE NHIỀU TẦNG QUA CÁC NĂM)
# ------------------------------------------------------------------------------
def plot_ridgeline_distribution(
    df: pd.DataFrame,
    asset: str = "VNINDEX",
    start_year: int = 2015,
    end_year: Optional[int] = None,
    title: Optional[str] = None,
    overlap: float = 0.85,
    height: int = 650,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Xây dựng biểu đồ Ridge Plot (Ridgeline / Joyplot) biểu diễn phân bố mật độ KDE
    của lợi suất tài sản xếp tầng qua từng năm (hỗ trợ tự động mở rộng sang 2025-2026).
    """
    work_df = df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"])
    work_df["year"] = work_df["date"].dt.year

    if end_year is None:
        end_year = int(work_df["year"].max()) if not work_df.empty else 2024

    key_upper = asset.upper().strip()
    meta = get_asset_metadata(key_upper)
    asset_name = meta.get("name", key_upper)

    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    ret_col = "log_return" if "log_return" in work_df.columns else f"{key_upper}_log_return"
    if ret_col not in work_df.columns:
        cand_cols = [c for c in work_df.columns if "return" in c]
        if cand_cols:
            ret_col = cand_cols[0]
        else:
            raise KeyError(f"Khong tim thay cot log_return trong DataFrame: {list(work_df.columns)}")

    years = [y for y in range(start_year, end_year + 1) if y in work_df["year"].values]
    if not years:
        raise ValueError(f"Khong tim thay du lieu cho cac nam tu {start_year} den {end_year}.")

    all_returns = work_df[work_df["year"].isin(years)][ret_col].dropna().values
    if len(all_returns) == 0:
        raise ValueError("Khong co du lieu loi suat hop le de tinh KDE.")

    # Xác định phạm vi đánh giá KDE dựa trên phân vị dữ liệu (tránh ngoại lai quá xa làm mất cân đối)
    q_low = float(np.percentile(all_returns, 0.5)) - 0.01
    q_high = float(np.percentile(all_returns, 99.5)) + 0.01
    x_eval = np.linspace(max(q_low, -0.10), min(q_high, 0.10), 300)

    fig = go.Figure()

    step = 1.0  # Khoảng cách giữa các trục cơ sở Y

    # Vẽ từ năm cũ đến năm mới (dưới lên trên)
    for idx, yr in enumerate(years):
        sub_ret = work_df[work_df["year"] == yr][ret_col].dropna().values
        if len(sub_ret) < 15:
            continue

        # Tính toán KDE
        kde = gaussian_kde(sub_ret)
        dens = kde(x_eval)

        # Chuẩn hóa chiều cao của curve KDE theo tham số overlap
        dens_norm = (dens / dens.max()) * step * overlap
        baseline = idx * step

        # Tìm chu kỳ kinh tế của năm để lấy màu
        sample_date = f"{yr}-06-01"
        curve_color = COLOR_PRIMARY
        regime_desc = ""
        for r in ECONOMIC_REGIMES:
            if r["start"] <= sample_date <= r["end"]:
                curve_color = r.get("color", COLOR_PRIMARY)
                regime_desc = r["name"]
                break

        # Tính stats của năm
        yr_skew = float(skew(sub_ret))
        yr_kurt = float(kurtosis(sub_ret))
        yr_std = float(np.std(sub_ret))

        # Tạo polygon khép kín giữa đường cong KDE và baseline
        x_poly = np.concatenate([x_eval, x_eval[::-1]])
        y_poly = np.concatenate([baseline + dens_norm, np.full_like(x_eval, baseline)])

        fig.add_trace(
            go.Scatter(
                x=x_poly,
                y=y_poly,
                fill="toself",
                fillcolor=f"rgba({hex_to_rgb(curve_color)}, 0.40)",
                line=dict(color=curve_color, width=1.5),
                name=f"Năm {yr}",
                hovertemplate=(
                    f"<b>Năm {yr}</b> ({regime_desc})<br>"
                    "Lợi suất log: %{x:.2%}<br>"
                    f"Độ lệch chuẩn: {yr_std:.2%}<br>"
                    f"Độ xiên (Skew): <b>{yr_skew:.2f}</b><br>"
                    f"Độ nhọn (Kurt): <b>{yr_kurt:.2f}</b><br>"
                    "<extra></extra>"
                ),
            )
        )

        # Đường kẻ chân đế baseline cho từng năm
        fig.add_trace(
            go.Scatter(
                x=[x_eval[0], x_eval[-1]],
                y=[baseline, baseline],
                mode="lines",
                line=dict(color=line_border, width=1),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    # Đường thẳng đứng tham chiếu r = 0.0 (không lợi nhuận)
    fig.add_vline(
        x=0.0,
        line_dash="dash",
        line_color="rgba(255, 255, 255, 0.4)" if dark_mode else "rgba(0, 0, 0, 0.35)",
        line_width=1.2,
    )

    if title is None:
        title = (
            f"<b>Phân bố Mật độ Lợi suất Hàng năm (Ridge Plot) - {asset_name} ({start_year} – {end_year})</b><br>"
            f"<span style='font-size:12px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>"
            f"Màu sắc theo Chu kỳ: Xám (Bình thường) | Đỏ (Covid-19) | Vàng (Thắt chặt) | Xanh (Phục hồi 2024–2026)"
            f"</span>"
        )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)

    # Thiết lập trục Y hiển thị danh sách các năm
    fig.update_yaxes(
        tickvals=[i * step for i in range(len(years))],
        ticktext=[f"<b>{y}</b>" for y in years],
        showgrid=False,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        range=[-0.2, (len(years) - 1) * step + (step * overlap * 1.15)],
    )

    # Thiết lập trục X hiển thị tỷ lệ phần trăm lợi suất
    fig.update_xaxes(
        title=dict(text="<b>Lợi suất log hàng ngày (Daily Log Return)</b>", font=dict(size=12, color=text_color)),
        tickformat=".1%",
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
    )

    fig.update_layout(
        showlegend=False,
        margin=dict(l=60, r=40, t=75, b=50),
    )

    return fig

    return fig


# ------------------------------------------------------------------------------
# 7. HÀM TIỆN ÍCH HỖ TRỢ HEX SANG RGB
# ------------------------------------------------------------------------------
def hex_to_rgb(hex_code: str) -> str:
    """Chuyển đổi mã màu HEX sang chuỗi 'R, G, B' để dùng trong rgba()."""
    hex_clean = hex_code.lstrip("#")
    if len(hex_clean) == 3:
        hex_clean = "".join([c * 2 for c in hex_clean])
    if len(hex_clean) != 6:
        return "16, 44, 87"  # Fallback Navy
    r = int(hex_clean[0:2], 16)
    g = int(hex_clean[2:4], 16)
    b = int(hex_clean[4:6], 16)
    return f"{r}, {g}, {b}"


# ------------------------------------------------------------------------------
# 8. CHẠY THỬ NGHIỆM STANDALONE (CLI)
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    available_assets = get_available_assets()
    assets_str = ", ".join(available_assets)

    parser = argparse.ArgumentParser(
        description="Chay thu nghiem phan phoi bien thien da chieu bang Violin va Ridge Plots (Commit 4)"
    )
    parser.add_argument(
        "--asset",
        default="VNINDEX",
        help=f"Ma tai san can truc quan hoa (Co san: {assets_str}; Mac dinh: VNINDEX)",
    )
    parser.add_argument(
        "--group-by",
        default="regime",
        choices=["regime", "asset"],
        help="Tieu chi gom nhom cua Violin Plot: 'regime' (theo 4 chu ky) hoac 'asset' (so sanh da tai san)",
    )
    parser.add_argument(
        "--show-violin",
        action="store_true",
        help="Mo bieu do Violin Plot tren trinh duyet",
    )
    parser.add_argument(
        "--show-ridge",
        action="store_true",
        help="Mo bieu do Ridge Plot tren trinh duyet",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Mo ca 2 bieu do tren trinh duyet",
    )
    args = parser.parse_args()

    print("=" * 75)
    print("KIEM TRA MODULE DISTRIBUTION: VIOLIN & RIDGE PLOTS (COMMIT 4 - PHAN 6)")
    print("=" * 75)

    # 1. Nạp dữ liệu và kiểm tra phân đoạn chu kỳ
    selected_asset = args.asset.upper().strip()
    print(f"\n[1] Nap du lieu cho {selected_asset} va phan doan chu ky kinh te:")
    df_asset = load_distribution_data(selected_asset)
    print(f"   -> Lay duoc {len(df_asset)} phien giao dich.")
    print("   -> Phan bo so phien theo chu ky kinh te:")
    regime_counts = df_asset["regime_name"].value_counts()
    for r_name, count in regime_counts.items():
        print(f"      * {r_name:<38s}: {count:4d} phien")

    # 2. Tính toán thống kê bậc cao (Moments)
    print(f"\n[2] Tinh toan cac tham so thong ke va rui ro duoi (Fat-tail) cua {selected_asset}:")
    stats_all = compute_distribution_statistics(df_asset["log_return"], name=selected_asset)
    print(f"   -> Trung binh (Mean)    : {stats_all['mean']:+.4f} ({stats_all['mean']:.2%})")
    print(f"   -> Do bien dong (Std)   : {stats_all['std']:.4f} ({stats_all['std']:.2%})")
    print(f"   -> Do xien (Skewness)   : {stats_all['skewness']:+.2f} (Am -> rui ro sut giam bat doi xung)")
    print(f"   -> Do nhon (Kurtosis)   : {stats_all['kurtosis']:+.2f} (Cao hon phan phoi chuan -> duoi day)")
    print(f"   -> VaR 95% (1 phien)    : {stats_all['var_95']:.2%}")
    print(f"   -> CVaR 95% (Thiet hai ky vong): {stats_all['cvar_95']:.2%}")

    # 3. Khởi tạo Violin Plot
    print(f"\n[3] Khoi tao bieu do Violin Plot (group_by='{args.group_by}'):")
    fig_violin = plot_distribution_violin(df_asset, asset=selected_asset, group_by=args.group_by)
    print(f"   -> So luong traces trong figure: {len(fig_violin.data)}")
    for i, t in enumerate(fig_violin.data):
        print(f"      Trace {i+1}: {t.name} (type: {t.type}, box_visible: {t.box.visible})")

    # 4. Khởi tạo Ridge Plot (2015 - 2024)
    print(f"\n[4] Khoi tao bieu do Ridge Plot (KDE xep tang 10 nam 2015 – 2024):")
    fig_ridge = plot_ridgeline_distribution(df_asset, asset=selected_asset, start_year=2015, end_year=2024)
    print(f"   -> So luong traces trong figure: {len(fig_ridge.data)}")
    print("   -> Tich hop duong tham chieu r = 0.0 va ma hoa mau theo chu ky.")

    # 5. Mở trình duyệt nếu có yêu cầu
    if args.show or args.show_violin:
        print("\n[5] Dang mo bieu do Violin Plot tren trinh duyet...")
        fig_violin.show()

    if args.show or args.show_ridge:
        print("\n[6] Dang mo bieu do Ridge Plot tren trinh duyet...")
        fig_ridge.show()

    print("\n" + "=" * 75)
    print("HOAN THANH THANH CONG TOAN BO TINH NANG COMMIT 4!")
    print("=" * 75)
