# ==============================================================================
# TỆP: src/06_market_viz/correlation.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Tính tương quan lăn (Rolling Correlation) có Lookback Buffer và dung sai ngày nghỉ 70%.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P6-ROLLING-CORR] Tương quan lăn có Lookback Buffer & dung sai 30% ngày nghỉ
# ==============================================================================
# correlation.py - Ma trận tương quan động Rolling Correlation Heatmap và Time Series
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, Tuple, List
import pandas as pd
import numpy as np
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
        COOLWARM_DIVERGING_SCALE,
        QUALITATIVE_PALETTE,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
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
        COOLWARM_DIVERGING_SCALE,
        QUALITATIVE_PALETTE,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_GRID,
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
# 2. TRÍCH XUẤT VÀ CHUẨN HÓA MA TRẬN LOG_RETURN CĂN CHỈNH LỊCH
# ------------------------------------------------------------------------------
def load_aligned_returns(
    loader: Optional[Any] = None,
    indicator_keys: Optional[List[str]] = None,
    start: Optional[Union[str, pd.Timestamp]] = None,
    end: Optional[Union[str, pd.Timestamp]] = None,
    only_vn_trading_days: bool = True,
    include_bluechips: bool = False,
) -> pd.DataFrame:
    """
    Trích xuất ma trận log_return đã căn chỉnh lịch giao dịch từ DataLoader SDK (freq='D').

    Chuẩn hóa tiêu đề các cột từ dạng '{ASSET}_log_return' thành '{ASSET}',
    giữ nguyên cột 'date' để phục vụ tính toán chuỗi thời gian.

    Parameters
    ----------
    loader : DataLoader, optional
        Đối tượng DataLoader tái sử dụng; nếu None sẽ tự khởi tạo.
    indicator_keys : List[str], optional
        Danh sách mã tài sản cần trích xuất (mặc định: toàn bộ tài sản trong market_daily).
    start : str or pd.Timestamp, optional
        Ngày bắt đầu lấy dữ liệu.
    end : str or pd.Timestamp, optional
        Ngày kết thúc lấy dữ liệu.

    Returns
    -------
    pd.DataFrame
        DataFrame chứa cột 'date' và các cột lợi suất log_return của từng tài sản.
    """
    owns_loader = False
    if loader is None:
        if DataLoader is None:
            raise RuntimeError("DataLoader SDK chua san sang.")
        loader = DataLoader()
        owns_loader = True

    try:
        raw_df = loader.get_aligned_returns(
            indicator_keys=indicator_keys,
            freq="D",
            start=start,
            end=end,
            only_vn_trading_days=only_vn_trading_days,
        )
        if include_bluechips and not raw_df.empty:
            df_bc = loader.get_bluechips(start=start, end=end)
            if not df_bc.empty:
                df_bc["date"] = pd.to_datetime(df_bc["date"]).dt.tz_localize(None)
                piv_bc = df_bc.pivot(index="date", columns="ticker", values="log_return")
                piv_bc = piv_bc.rename(columns={c: f"{c}_log_return" for c in piv_bc.columns})
                raw_df["date"] = pd.to_datetime(raw_df["date"]).dt.tz_localize(None)
                raw_df = pd.merge(raw_df, piv_bc, on="date", how="left")
    finally:
        if owns_loader and hasattr(loader, "close"):
            loader.close()

    if raw_df.empty:
        return raw_df

    # Trích xuất các cột log_return và chuẩn hóa tên cột
    cols_to_keep = ["date"]
    rename_map = {}
    for col in raw_df.columns:
        if col.endswith("_log_return"):
            clean_name = col.replace("_log_return", "").upper().strip()
            cols_to_keep.append(col)
            rename_map[col] = clean_name

    clean_df = raw_df[cols_to_keep].rename(columns=rename_map)
    clean_df["date"] = pd.to_datetime(clean_df["date"]).dt.tz_localize(None)
    clean_df = clean_df.sort_values("date").reset_index(drop=True)

    return clean_df


# ------------------------------------------------------------------------------
# 3. THUẬT TOÁN TÍNH MA TRẬN TƯƠNG QUAN LĂN (ROLLING CORRELATION)
# ------------------------------------------------------------------------------
def calculate_rolling_correlations(
    returns_df: pd.DataFrame,
    window: int = 60,
    min_periods: Optional[int] = None,
) -> pd.DataFrame:
    """
    Tính toán ma trận tương quan lăn (Rolling Correlation Matrix) với cửa sổ trượt W phiên.

    Parameters
    ----------
    returns_df : pd.DataFrame
        DataFrame chứa cột 'date' và các cột lợi suất của các tài sản.
    window : int
        Độ rộng cửa sổ trượt (W = 30, 60, 90, 180 phiên giao dịch, mặc định: 60).
    min_periods : int, optional
        Số phiên tối thiểu để tính toán tương quan; mặc định bằng window.

    Returns
    -------
    pd.DataFrame
        DataFrame có MultiIndex (date, asset), mỗi mốc (date) là 1 ma trận tương quan chéo.
    """
    if "date" not in returns_df.columns:
        raise ValueError("returns_df phai chua cot 'date'.")

    work_df = returns_df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"])
    work_df = work_df.sort_values("date").set_index("date")

    # Chỉ lấy các cột dữ liệu số
    numeric_df = work_df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] < 2:
        raise ValueError("Can it nhat 2 chuoi tai san so de tinh ma tran tuong quan.")

    if min_periods is None:
        # Tuân thủ thực tiễn định lượng: Dung sai 30% cho các ngày nghỉ lễ chéo (US vs VN holidays)
        # Nhằm tránh tình trạng 1 phiên lễ làm hỏng toàn bộ cửa sổ 60 phiên
        min_periods = max(int(window * 0.7), 10)

    rolling_corr = numeric_df.rolling(window=window, min_periods=min_periods).corr()
    return rolling_corr


# [P6-ROLLING-CORR] Tương quan lăn có Lookback Buffer & dung sai 30% ngày nghỉ
def calculate_pairwise_rolling_correlation(
    returns_df: pd.DataFrame,
    asset1: str,
    asset2: str,
    window: int = 60,
    min_periods: Optional[int] = None,
) -> pd.Series:
    """
    Tính chuỗi thời gian tương quan lăn giữa 2 tài sản cụ thể.

    Parameters
    ----------
    returns_df : pd.DataFrame
        DataFrame chứa cột 'date' và các cột lợi suất.
    asset1 : str
        Mã tài sản thứ nhất (ví dụ: 'VNINDEX').
    asset2 : str
        Mã tài sản thứ hai (ví dụ: 'SP500').
    window : int
        Độ rộng cửa sổ trượt (mặc định 60 phiên).
    min_periods : int, optional
        Số phiên tối thiểu.

    Returns
    -------
    pd.Series
        Chuỗi thời gian tương quan với index là datetime 'date'.
    """
    work_df = returns_df.copy()
    work_df["date"] = pd.to_datetime(work_df["date"])
    work_df = work_df.set_index("date")

    k1, k2 = asset1.upper().strip(), asset2.upper().strip()
    if k1 not in work_df.columns or k2 not in work_df.columns:
        raise KeyError(f"Khong tim thay mot trong 2 tai san ({k1}, {k2}) trong du lieu loi suat.")

    if min_periods is None:
        min_periods = max(int(window * 0.7), 10)

    s1 = work_df[k1]
    s2 = work_df[k2]
    return s1.rolling(window=window, min_periods=min_periods).corr(s2)


def get_correlation_matrix_at_date(
    rolling_corr: pd.DataFrame,
    target_date: Optional[Union[str, pd.Timestamp]] = None,
) -> Tuple[pd.DataFrame, pd.Timestamp]:
    """
    Trích xuất ma trận tương quan chéo tại một ngày được chỉ định hoặc ngày gần nhất.
    Kiểm tra tính hợp lệ toán học: Đối xứng, đường chéo chính = 1.0, giá trị thuộc [-1, 1].

    Parameters
    ----------
    rolling_corr : pd.DataFrame
        DataFrame kết quả từ hàm calculate_rolling_correlations (MultiIndex date, asset).
    target_date : str or pd.Timestamp, optional
        Ngày muốn trích xuất ma trận tương quan. Nếu None, sẽ lấy ngày cuối cùng hợp lệ.

    Returns
    -------
    Tuple[pd.DataFrame, pd.Timestamp]
        Ma trận tương quan (N x N) và thời điểm thực tế được trích xuất.
    """
    if rolling_corr.empty:
        raise ValueError("rolling_corr rong, khong the trich xuat ma tran.")

    # Lấy danh sách các ngày có dữ liệu hợp lệ
    valid_dates = rolling_corr.dropna().index.get_level_values(0).unique()
    if len(valid_dates) == 0:
        raise ValueError("Khong tim thay ngay nao co ma tran tuong quan hop le (toan bo la NaN).")

    if target_date is None:
        actual_date = valid_dates[-1]
    else:
        req_dt = pd.to_datetime(target_date)
        # Tìm ngày gần nhất nhỏ hơn hoặc bằng req_dt (asof matching)
        candidates = [d for d in valid_dates if d <= req_dt]
        if candidates:
            actual_date = candidates[-1]
        else:
            actual_date = valid_dates[0]

    matrix = rolling_corr.xs(actual_date, level=0).copy()

    # Kiểm tra tính đúng đắn toán học
    validate_correlation_matrix(matrix)

    return matrix, actual_date


def validate_correlation_matrix(matrix: pd.DataFrame, atol: float = 1e-6) -> bool:
    """
    Kiểm tra tính đúng đắn toán học của ma trận tương quan:
    1. Tính đối xứng: M == M.T
    2. Đường chéo chính bằng 1.0: diag(M) == 1.0
    3. Phạm vi giá trị: mọi phần tử thuộc đoạn [-1.0, 1.0]

    Parameters
    ----------
    matrix : pd.DataFrame
        Ma trận vuông tương quan.
    atol : float
        Ngưỡng sai số số thực cho phép.

    Returns
    -------
    bool
        True nếu ma trận hoàn toàn hợp lệ; ném ValueError nếu vi phạm.
    """
    vals = matrix.values
    if vals.shape[0] != vals.shape[1]:
        raise ValueError(f"Ma tran tuong quan phai la ma tran vuong, nhan duoc: {vals.shape}")

    # 1. Kiểm tra tính đối xứng
    if not np.allclose(vals, vals.T, atol=atol, equal_nan=True):
        raise ValueError("Ma tran tuong quan vi pham tinh chat doi xung (M != M.T).")

    # 2. Kiểm tra đường chéo chính
    diag = np.diag(vals)
    if not np.allclose(diag, 1.0, atol=atol):
        raise ValueError(f"Duong cheo chinh cua ma tran tuong quan khong bang 1.0: {diag}")

    # 3. Kiểm tra miền giá trị [-1.0, 1.0]
    valid_mask = ~np.isnan(vals)
    if np.any(vals[valid_mask] < -1.0 - atol) or np.any(vals[valid_mask] > 1.0 + atol):
        raise ValueError("Ma tran tuong quan chua gia tri nam ngoai khoang [-1.0, 1.0].")

    return True


# ------------------------------------------------------------------------------
# 4. TRỰC QUAN HÓA: INTERACTIVE CORRELATION HEATMAP (CHUẨN CLAUS WILKE)
# ------------------------------------------------------------------------------
def plot_correlation_heatmap(
    corr_matrix: pd.DataFrame,
    target_date: Optional[Union[str, pd.Timestamp]] = None,
    window: int = 60,
    title: Optional[str] = None,
    use_display_names: bool = True,
    height: int = 550,
    dark_mode: bool = False,
) -> go.Figure:
    """
    Xây dựng ma trận tương quan chéo tương tác bằng Plotly Heatmap.

    Đặc điểm thiết kế theo Claus Wilke & Edward Tufte:
    - Bảng màu phân kỳ (Diverging Scale) Coolwarm:
      * Xanh navy (-1.0): Tương quan nghịch chặt.
      * Trắng ngà (0.0): Không tương quan / độc lập tuyến tính.
      * Đỏ thẫm (+1.0): Tương quan thuận chặt.
    - Hiển thị trực tiếp số liệu tương quan 2 chữ số thập phân trên từng ô (Direct Number Labeling).
    - Tối ưu độ rộng nhãn trục và colorbar gọn gàng cho màn hình 2 cột.
    """
    if corr_matrix.empty:
        raise ValueError("corr_matrix khong chua du lieu.")

    cols = list(corr_matrix.columns)
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT

    # Chuyển đổi nhãn trục sang tên ngắn gọn để ma trận vuông vức trong cột hẹp
    SHORT_NAMES = {
        "VNINDEX": "VN-Index",
        "SP500": "S&P 500",
        "OIL_WTI": "Dầu WTI",
        "US10Y": "US 10Y",
        "DXY": "DXY",
        "USDVND": "USD/VND",
        "VCB": "VCB",
        "FPT": "FPT",
        "HPG": "HPG",
        "VIC": "VIC",
        "MWG": "MWG",
    }
    if use_display_names:
        display_labels = [SHORT_NAMES.get(k.upper().strip(), get_asset_metadata(k).get("name", k)) for k in cols]
    else:
        display_labels = cols

    z_vals = corr_matrix.values

    # Định dạng số liệu 2 chữ số thập phân cho từng ô
    text_matrix = [[f"{val:+.2f}" if not np.isnan(val) else "" for val in row] for row in z_vals]

    # Tạo trace Heatmap
    heatmap_trace = go.Heatmap(
        z=z_vals,
        x=display_labels,
        y=display_labels,
        colorscale=COOLWARM_DIVERGING_SCALE,
        zmin=-1.0,
        zmax=1.0,
        text=text_matrix,
        texttemplate="%{text}",
        textfont=dict(size=12, family="system-ui, sans-serif"),
        hovertemplate=(
            "<b>Tài sản 1:</b> %{x}<br>"
            "<b>Tài sản 2:</b> %{y}<br>"
            "<b>Hệ số tương quan (r):</b> %{z:+.3f}<extra></extra>"
        ),
        colorbar=dict(
            title=dict(
                text="<b>r</b>",
                side="right",
                font=dict(size=11, color=text_color, family="system-ui, sans-serif"),
            ),
            tickvals=[-1.0, -0.5, 0.0, 0.5, 1.0],
            ticktext=["-1.0", "-0.5", "0.0", "+0.5", "+1.0"],
            tickfont=dict(size=10, color=text_color),
            len=0.88,
            thickness=14,
            outlinewidth=0,
        ),
    )

    fig = go.Figure(data=heatmap_trace)

    # Định dạng ngày hiển thị
    date_str = ""
    if target_date is not None:
        dt = pd.to_datetime(target_date)
        date_str = dt.strftime("%d/%m/%Y")

    if title is None:
        title = (
            f"<b>Ma trận Tương quan Động ({window} phiên)</b>"
            + (f" <span style='font-size:12px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>| Ngày: {date_str}</span>" if date_str else "")
            + f"<br><span style='font-size:11px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>Bảng màu phân kỳ Coolwarm (Wilke) | Tương quan log-return hàng ngày</span>"
        )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)

    fig.update_layout(
        xaxis=dict(
            tickfont=dict(size=11, color=text_color, family="system-ui, sans-serif"),
            showgrid=False,
            side="bottom",
        ),
        yaxis=dict(
            tickfont=dict(size=11, color=text_color, family="system-ui, sans-serif"),
            showgrid=False,
            autorange="reversed",  # Để đường chéo chính đi từ góc trên-trái xuống dưới-phải
        ),
        margin=dict(l=60, r=40, t=75, b=50),
    )

    return fig


# ------------------------------------------------------------------------------
# 5. TRỰC QUAN HÓA: ROLLING CORRELATION TIME SERIES (10 NĂM & NGƯỠNG +-0.5)
# ------------------------------------------------------------------------------
def plot_rolling_correlation_series(
    returns_df: pd.DataFrame,
    pairs: Union[Tuple[str, str], List[Tuple[str, str]]] = (
        ("VNINDEX", "SP500"),
        ("VNINDEX", "US10Y"),
    ),
    window: int = 60,
    title: Optional[str] = None,
    show_slider: bool = False,
    show_rangeselector: bool = False,
    show_thresholds: bool = True,
    show_direct_label: bool = True,
    show_event_annotations: bool = True,
    height: int = 550,
    dark_mode: bool = False,
    start_date: Optional[Union[str, pd.Timestamp]] = None,
    end_date: Optional[Union[str, pd.Timestamp]] = None,
) -> go.Figure:
    """
    Xây dựng đồ thị đường theo dõi biến động tương quan cặp qua 10 năm (2015 - 2024+).

    Đặc điểm thiết kế theo Stephen Few & Edward Tufte:
    - Dải ngưỡng chẩn đoán +-0.5 (Shaded Threshold Bands).
    - Direct Labeling: Gắn thẻ nhãn giá trị tương quan mới nhất ở cuối mỗi đường, chống đè chữ.
    - Hỗ trợ dark_mode đồng bộ với Streamlit Dashboard.
    """
    if isinstance(pairs, tuple) and len(pairs) == 2 and isinstance(pairs[0], str):
        pairs_list = [pairs]
    else:
        pairs_list = list(pairs)

    fig = go.Figure()
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_border = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    # Bảng màu cho các đường tương quan cặp
    palette = QUALITATIVE_PALETTE

    # 1. Thêm dải ngưỡng chẩn đoán +-0.5 (vẽ trước để nằm ở lớp dưới cùng)
    if show_thresholds:
        # Vùng tương quan thuận mạnh (+0.5 đến +1.0)
        fig.add_hrect(
            y0=0.5,
            y1=1.0,
            fillcolor="rgba(239, 68, 68, 0.08)" if dark_mode else "rgba(211, 47, 47, 0.05)",
            line_width=0,
            annotation_text="Vùng tương quan thuận mạnh (r > 0.5)",
            annotation_position="top left",
            annotation_font=dict(size=10, color="rgba(248, 113, 113, 0.85)" if dark_mode else "rgba(211, 47, 47, 0.75)", family="system-ui, sans-serif"),
        )
        # Vùng tương quan nghịch mạnh (-1.0 đến -0.5)
        fig.add_hrect(
            y0=-1.0,
            y1=-0.5,
            fillcolor="rgba(56, 189, 248, 0.08)" if dark_mode else "rgba(26, 54, 93, 0.05)",
            line_width=0,
            annotation_text="Vùng tương quan nghịch mạnh (r < -0.5)",
            annotation_position="bottom left",
            annotation_font=dict(size=10, color="rgba(56, 189, 248, 0.85)" if dark_mode else "rgba(26, 54, 93, 0.75)", family="system-ui, sans-serif"),
        )
        # Đường trung tính r = 0.0
        fig.add_hline(
            y=0.0,
            line_dash="dash",
            line_color="rgba(255, 255, 255, 0.3)" if dark_mode else "rgba(0, 0, 0, 0.25)",
            line_width=1,
        )
        # Đường ngưỡng +0.5 và -0.5
        fig.add_hline(
            y=0.5,
            line_dash="dot",
            line_color="rgba(239, 68, 68, 0.45)",
            line_width=1,
        )
        fig.add_hline(
            y=-0.5,
            line_dash="dot",
            line_color="rgba(56, 189, 248, 0.45)",
            line_width=1,
        )

    # 2. Tính toán trên toàn bộ lịch sử (Lookback Buffer) TRƯỚC, sau đó mới cắt khung nhìn (Viewport)
    for idx, (a1, a2) in enumerate(pairs_list):
        s_corr = calculate_pairwise_rolling_correlation(returns_df, a1, a2, window=window)
        if start_date is not None:
            s_corr = s_corr[s_corr.index >= pd.to_datetime(start_date)]
        if end_date is not None:
            s_corr = s_corr[s_corr.index <= pd.to_datetime(end_date)]
        s_clean = s_corr.dropna()

        if s_clean.empty:
            continue

        name1 = get_asset_metadata(a1).get("name", a1)
        name2 = get_asset_metadata(a2).get("name", a2)
        pair_name = f"{name1} vs {name2}"
        color = palette[idx % len(palette)]

        # Trace đường tương quan
        fig.add_trace(
            go.Scatter(
                x=s_clean.index,
                y=s_clean.values,
                mode="lines",
                name=pair_name,
                line=dict(color=color, width=2),
                hovertemplate=(
                    f"<b>{pair_name}</b><br>"
                    "Ngày: %{x|%Y-%m-%d}<br>"
                    "Hệ số r: <b>%{y:+.3f}</b><extra></extra>"
                ),
            )
        )

        # Direct Labeling: Gắn nhãn tại phiên giao dịch cuối cùng
        if show_direct_label and len(s_clean) > 0:
            last_date = s_clean.index[-1]
            last_val = float(s_clean.iloc[-1])
            sign = "+" if last_val >= 0 else ""
            offset_y = -14 + ((idx % 3) * 16)

            fig.add_annotation(
                x=last_date,
                y=last_val,
                text=f"<b>{sign}{last_val:.2f}</b>",
                showarrow=True,
                arrowhead=2,
                arrowsize=0.8,
                arrowwidth=1.0,
                arrowcolor=color,
                ax=14,
                ay=offset_y,
                xanchor="left",
                yanchor="middle",
                font=dict(size=10, color="#FFFFFF", family="system-ui, sans-serif"),
                bgcolor=color,
                bordercolor="rgba(0, 0, 0, 0.2)",
                borderwidth=1,
                borderpad=3,
                opacity=0.95,
            )

        # Message Redundancy (L17 Slide 58): Gắn 3 nhãn sự kiện ngay tại các đỉnh/đáy VNINDEX vs SP500
        if show_event_annotations and {a1.upper(), a2.upper()} == {"VNINDEX", "SP500"}:
            evt_specs = [
                ("2022-09-01", "2023-02-28", "min", "Cuối 2022: Trái phiếu", 0, 34),
                ("2025-03-01", "2025-05-31", "max", "04 & 07/2025: Thuế quan Mỹ", -12, -30),
                ("2025-10-01", "2026-01-31", "min", "Cuối 2025: Nâng hạng FTSE", 0, 34),
            ]
            ann_bg = "rgba(30, 41, 59, 0.92)" if dark_mode else "rgba(255, 255, 255, 0.94)"
            ann_border = "#F97316" if dark_mode else "#EA580C"
            ann_text_col = "#F8FAFC" if dark_mode else "#9A3412"

            for d_start, d_end, ext_kind, label_txt, ax_off, ay_off in evt_specs:
                sub_evt = s_clean.loc[d_start:d_end]
                if sub_evt.empty:
                    continue
                evt_dt = sub_evt.idxmin() if ext_kind == "min" else sub_evt.idxmax()
                evt_val = float(sub_evt.loc[evt_dt])
                fig.add_annotation(
                    x=evt_dt,
                    y=evt_val,
                    text=f"<b>{label_txt}</b>",
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=0.85,
                    arrowwidth=1.2,
                    arrowcolor=ann_border,
                    ax=ax_off,
                    ay=ay_off,
                    font=dict(size=10, color=ann_text_col, family="system-ui, sans-serif"),
                    bgcolor=ann_bg,
                    bordercolor=ann_border,
                    borderwidth=1,
                    borderpad=3,
                )

    # 3. Tiêu đề và bố cục Layout
    if title is None:
        title = (
            f"<b>Tương quan Lăn Động ({window} phiên)</b><br>"
            f"<span style='font-size:12px; color:{COLOR_DARK_SUBTEXT if dark_mode else COLOR_SUBTEXT};'>"
            f"Dải ngưỡng chẩn đoán: ±0.5 (Tương quan mạnh) | Quan sát xu hướng hội tụ / phân kỳ"
            f"</span>"
        )

    base_layout = get_tufte_layout(title=title, height=height, dark_mode=dark_mode)
    fig.update_layout(**base_layout)

    xaxis_kwargs = dict(
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        linecolor=line_border,
        tickfont=dict(color=text_color),
        rangeslider=dict(visible=show_slider, thickness=0.06),
    )

    if show_rangeselector:
        rangeselector_buttons = [
            dict(count=1, label="1Y", step="year", stepmode="backward"),
            dict(count=3, label="3Y", step="year", stepmode="backward"),
            dict(count=5, label="5Y", step="year", stepmode="backward"),
            dict(step="all", label="ALL"),
        ]
        bg_rs = "rgba(30, 41, 59, 0.85)" if dark_mode else "rgba(241, 245, 249, 0.85)"
        active_rs = "#475569" if dark_mode else "#CBD5E1"
        xaxis_kwargs["rangeselector"] = dict(
            buttons=rangeselector_buttons,
            bgcolor=bg_rs,
            activecolor=active_rs,
            font=dict(size=10, color=text_color, family="system-ui, sans-serif"),
            x=0.0,
            y=1.02,
            xanchor="left",
            yanchor="bottom",
        )

    fig.update_xaxes(**xaxis_kwargs)

    fig.update_yaxes(
        title=dict(text="<b>Hệ số tương quan (r)</b>", font=dict(size=11, color=text_color)),
        showgrid=True,
        gridcolor=grid_color,
        gridwidth=1,
        zeroline=False,
        range=[-1.08, 1.08],
        tickvals=[-1.0, -0.5, 0.0, 0.5, 1.0],
        ticktext=["-1.0", "-0.5", "0.0", "+0.5", "+1.0"],
        linecolor=line_border,
        tickfont=dict(color=text_color),
    )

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
        margin=dict(l=60, r=85, t=85, b=45),
    )

    return fig

    return fig


# ------------------------------------------------------------------------------
# 6. CHẠY THỬ NGHIỆM STANDALONE (CLI)
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Chay thu nghiem ma tran tuong quan dong & rolling correlation time series (Commit 3)"
    )
    parser.add_argument(
        "--window",
        type=int,
        default=60,
        choices=[30, 60, 90, 180],
        help="Do rong cua so truot (W = 30, 60, 90, 180 phien; Mac dinh: 60)",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Ngay trich xuat ma tran tuong quan (dinh dang: YYYY-MM-DD; Mac dinh: phien cuoi cung)",
    )
    parser.add_argument(
        "--show-heatmap",
        action="store_true",
        help="Mo bieu do Heatmap tuong tac tren trinh duyet",
    )
    parser.add_argument(
        "--show-series",
        action="store_true",
        help="Mo bieu do Rolling Correlation Time Series tren trinh duyet",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Mo ca 2 bieu do tren trinh duyet",
    )
    args = parser.parse_args()

    print("=" * 75)
    print("KIEM TRA MODULE CORRELATION & ROLLING TIME SERIES (COMMIT 3 - PHAN 6)")
    print("=" * 75)

    # 1. Trích xuất ma trận log_return đã căn chỉnh
    print("\n[1] Trich xuat ma tran log_return da can chinh lich giao dich (freq='D'):")
    returns_df = load_aligned_returns()
    assets = [c for c in returns_df.columns if c != "date"]
    print(f"   -> Lay duoc {len(returns_df)} phien giao dich dong bo.")
    print(f"   -> Danh muc tai san ({len(assets)}): {assets}")
    print(returns_df.head(2))

    # 2. Tính toán ma trận tương quan lăn (Rolling Correlation)
    w = args.window
    print(f"\n[2] Tinh toan ma tran tuong quan lan voi cua so truot W = {w} phien:")
    rolling_corr = calculate_rolling_correlations(returns_df, window=w)
    total_dates = rolling_corr.dropna().index.get_level_values(0).nunique()
    print(f"   -> Tinh thanh cong ma tran tuong quan cho {total_dates} phien.")

    # 3. Trích xuất và kiểm tra tính đúng đắn toán học của ma trận tại ngày chỉ định
    print(f"\n[3] Trich xuat ma tran tuong quan tai ngay chi dinh (target_date={args.date}):")
    corr_mat, actual_dt = get_correlation_matrix_at_date(rolling_corr, target_date=args.date)
    print(f"   -> Ngay thuc te trich xuat: {actual_dt.strftime('%Y-%m-%d')}")
    print(f"   -> Kich thuoc ma tran: {corr_mat.shape}")
    print(corr_mat.round(3))

    # Kiểm tra 3 tính chất toán học
    is_symmetric = np.allclose(corr_mat.values, corr_mat.values.T, atol=1e-6)
    is_diag_one = np.allclose(np.diag(corr_mat.values), 1.0, atol=1e-6)
    is_bounded = (corr_mat.values >= -1.0 - 1e-6).all() and (corr_mat.values <= 1.0 + 1e-6).all()
    print(f"   -> Kiem tra tinh doi xung (Symmetric): {'DAT' if is_symmetric else 'LOI'}")
    print(f"   -> Kiem tra duong cheo chinh = 1.0 (Diagonal 1.0): {'DAT' if is_diag_one else 'LOI'}")
    print(f"   -> Kiem tra gia tri thuoc [-1, 1] (Bounded [-1, 1]): {'DAT' if is_bounded else 'LOI'}")

    # 4. Khởi tạo biểu đồ Heatmap tương tác
    print(f"\n[4] Khoi tao bieu do Interactive Correlation Heatmap:")
    fig_heatmap = plot_correlation_heatmap(corr_mat, target_date=actual_dt, window=w)
    print(f"   -> So luong traces: {len(fig_heatmap.data)} (type: {fig_heatmap.data[0].type})")
    print(f"   -> Colorscale: Coolwarm Diverging chuẩn Claus Wilke")

    # 5. Khởi tạo biểu đồ Rolling Correlation Time Series
    tracked_pairs = [("VNINDEX", "SP500"), ("VNINDEX", "US10Y"), ("VNINDEX", "OIL_WTI")]
    print(f"\n[5] Khoi tao bieu do Rolling Correlation Time Series cho 3 cap:")
    for p in tracked_pairs:
        print(f"      * {p[0]} vs {p[1]}")
    fig_series = plot_rolling_correlation_series(returns_df, pairs=tracked_pairs, window=w)
    print(f"   -> So luong traces: {len(fig_series.data)}")
    print(f"   -> Annotations count (Direct Labeling): {len(fig_series.layout.annotations)}")

    # 6. Mở biểu đồ trên trình duyệt nếu có cờ yêu cầu
    if args.show or args.show_heatmap:
        print("\n[6] Dang mo bieu do Heatmap tren trinh duyet...")
        fig_heatmap.show()

    if args.show or args.show_series:
        print("\n[7] Dang mo bieu do Rolling Correlation Time Series tren trinh duyet...")
        fig_series.show()

    print("\n" + "=" * 75)
    print("HOAN THANH THANH CONG TOAN BO TINH NANG COMMIT 3!")
    print("=" * 75)
