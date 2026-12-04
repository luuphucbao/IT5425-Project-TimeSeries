# ==============================================================================
# TỆP: src/05_multidim_var/visualizations.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Dựng Fan Chart, Heatmap Granger (Viridis) và biểu đồ FEVD 5 nhóm cho Tab 3.
# ==============================================================================
"""Biểu đồ Phần 5 (matplotlib, PNG 300 DPI và Plotly tương tác) theo chuẩn Tufte/Wilke: luôn hiển thị bất định."""

from __future__ import annotations

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402

NAVY = "#102C57"
ACCENT = "#D97706"
MUTED = "#94A3B8"
FAN_ALPHAS = {95: 0.15, 80: 0.30, 50: 0.50}

# Bảng màu 12 lớp mở rộng chuẩn học thuật Okabe-Ito / Claus Wilke cho hệ tới 11 biến
QUALITATIVE = [
    "#102C57",  # Navy
    "#D97706",  # Amber
    "#0284C7",  # Sky
    "#00A86B",  # Jade
    "#D32F2F",  # Red
    "#7C3AED",  # Purple
    "#DB2777",  # Pink
    "#059669",  # Emerald
    "#EA580C",  # Orange
    "#475569",  # Slate
    "#2563EB",  # Royal Blue
    "#CA8A04",  # Yellow-Green
]

DPI = 300
LABEL_GAP = 4


def _tufte(ax) -> None:
    """Áp dụng phong cách tối giản Tufte: ẩn khung trên/phải, bật lưới mờ và ẩn vạch chia."""
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=0.2, linewidth=0.6)
    ax.tick_params(length=0)


def plot_fan_chart(
    history: pd.Series,
    forecast: pd.DataFrame,
    indicator_key: str,
    unit: str,
    mode: str = "stationary",
) -> plt.Figure:
    """Fan chart: lịch sử gần nhất + dự báo điểm và 3 dải 95/80/50% đậm dần vào tâm.

    Hỗ trợ mode='stationary' (chuỗi dừng) hoặc mode='level' (mức điểm quy đổi).
    """
    fig, ax = plt.subplots(figsize=(9, 4.5))
    steps = forecast["horizon"].to_numpy()
    hist_x = np.arange(-len(history) + 1, 1)

    pt_col = "forecast_level" if mode == "level" and "forecast_level" in forecast.columns else "point_forecast"
    prefix = "lower_level_" if mode == "level" and "lower_level_95" in forecast.columns else "lower_"
    uprefix = "upper_level_" if mode == "level" and "upper_level_95" in forecast.columns else "upper_"

    ax.plot(hist_x, history.to_numpy(), color=MUTED, linewidth=1)
    for level, alpha in FAN_ALPHAS.items():
        lower = np.r_[history.iloc[-1], forecast[f"{prefix}{level}"]]
        upper = np.r_[history.iloc[-1], forecast[f"{uprefix}{level}"]]
        ax.fill_between(np.r_[0, steps], lower, upper, color=NAVY, alpha=alpha, linewidth=0)
        ax.text(steps[-1] + 0.3, upper[-1], f"{level}%", va="center", fontsize=8, color=NAVY)

    ax.plot(np.r_[0, steps], np.r_[history.iloc[-1], forecast[pt_col]], color=NAVY, linewidth=1.8)
    ax.axvline(0, color=ACCENT, linewidth=1, linestyle="--")

    origin = pd.Timestamp(forecast["origin_date"].iloc[0]).date() if "origin_date" in forecast.columns else "T"
    ax.text(0.2, ax.get_ylim()[1], f"Gốc dự báo {origin}", color=ACCENT, fontsize=8, va="top")

    title_suffix = "Mức điểm chỉ số (Level)" if mode == "level" else "Tỷ suất sinh lời dừng I(0)"
    ax.set_title(f"Fan Chart dự báo {indicator_key} — {title_suffix}: dải tin cậy 50/80/95%", loc="left", fontsize=11)
    ax.set_xlabel("Số kỳ so với gốc dự báo")
    ax.set_ylabel(unit)
    _tufte(ax)
    fig.tight_layout()
    return fig


def plot_fan_chart_dual_mode(
    history_return: pd.Series,
    history_level: pd.Series,
    forecast: pd.DataFrame,
    indicator_key: str,
) -> plt.Figure:
    """Biểu đồ 2 tầng so sánh song song Fan Chart: Lợi suất dừng (trái) và Mức điểm chỉ số quy đổi (phải)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 4.8))

    steps = forecast["horizon"].to_numpy()
    hist_x1 = np.arange(-len(history_return) + 1, 1)
    hist_x2 = np.arange(-len(history_level) + 1, 1)

    # Panel 1: Lợi suất dừng
    ax1.plot(hist_x1, history_return.to_numpy(), color=MUTED, linewidth=1)
    for level, alpha in FAN_ALPHAS.items():
        low = np.r_[history_return.iloc[-1], forecast[f"lower_{level}"]]
        up = np.r_[history_return.iloc[-1], forecast[f"upper_{level}"]]
        ax1.fill_between(np.r_[0, steps], low, up, color=NAVY, alpha=alpha, linewidth=0)
    ax1.plot(np.r_[0, steps], np.r_[history_return.iloc[-1], forecast["point_forecast"]], color=NAVY, linewidth=1.8)
    ax1.axvline(0, color=ACCENT, linewidth=1, linestyle="--")
    ax1.set_title(f"[A] Fan Chart {indicator_key} (Tỷ suất sinh lời dừng)", loc="left", fontsize=10)
    ax1.set_xlabel("Số kỳ dự báo")
    ax1.set_ylabel("Lợi suất / Sai phân")
    _tufte(ax1)

    # Panel 2: Mức điểm chỉ số
    ax2.plot(hist_x2, history_level.to_numpy(), color=MUTED, linewidth=1)
    for level, alpha in FAN_ALPHAS.items():
        low = np.r_[history_level.iloc[-1], forecast[f"lower_level_{level}"]]
        up = np.r_[history_level.iloc[-1], forecast[f"upper_level_{level}"]]
        ax2.fill_between(np.r_[0, steps], low, up, color=NAVY, alpha=alpha, linewidth=0)
        ax2.text(steps[-1] + 0.3, up[-1], f"{level}%", va="center", fontsize=8, color=NAVY)
    ax2.plot(np.r_[0, steps], np.r_[history_level.iloc[-1], forecast["forecast_level"]], color=NAVY, linewidth=1.8)
    ax2.axvline(0, color=ACCENT, linewidth=1, linestyle="--")
    ax2.set_title(f"[B] Fan Chart {indicator_key} (Mức điểm chỉ số quy đổi)", loc="left", fontsize=10)
    ax2.set_xlabel("Số kỳ dự báo")
    ax2.set_ylabel("Mức điểm / Giá trị tuyệt đối")
    _tufte(ax2)

    fig.suptitle(f"So sánh Đa chế độ Dự báo Bất định của {indicator_key} (VAR Analytics)", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    return fig


def plot_fevd_stacked_area(fevd: pd.DataFrame, response_key: str) -> plt.Figure:
    """Diện tích xếp chồng 100% theo h, gán nhãn trực tiếp tỷ lệ ở bước cuối"""
    target_col = "response_key" if "response_key" in fevd.columns else "target_key"
    sub = fevd[fevd[target_col] == response_key]
    table = sub.pivot(index="horizon", columns="shock_key", values="variance_share")
    shocks = list(dict.fromkeys(sub["shock_key"]))
    table = table[shocks] * 100

    fig, ax = plt.subplots(figsize=(9, 4.5))
    colors = [QUALITATIVE[i % len(QUALITATIVE)] for i in range(len(shocks))]
    ax.stackplot(table.index, table.T.to_numpy(), colors=colors, alpha=0.85, linewidth=0)

    last = table.iloc[-1]
    positions = list(last.cumsum() - last / 2)
    for k in range(1, len(positions)):
        positions[k] = max(positions[k], positions[k - 1] + LABEL_GAP)
    for shock, y in zip(shocks, positions):
        ax.text(table.index[-1] + 0.2, y, f"{shock} {last[shock]:.1f}%", va="center", fontsize=8)

    ax.set_xlim(table.index[0], table.index[-1])
    ax.set_ylim(0, 100)
    ax.set_title(f"FEVD: nguồn gốc biến động dự báo của {response_key}", loc="left", fontsize=11)
    ax.set_xlabel("Chân trời dự báo h")
    ax.set_ylabel("% phương sai sai số dự báo")
    _tufte(ax)
    fig.tight_layout()
    return fig


def plot_granger_heatmap(granger_matrix: pd.DataFrame, alpha: float = 0.05) -> plt.Figure:
    """Heatmap p-value (hàng = cause, cột = effect), Coolwarm phân kỳ quanh alpha, sao * / **"""
    values = granger_matrix.to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    norm = TwoSlopeNorm(vmin=0.0, vcenter=alpha, vmax=1.0)
    image = ax.imshow(np.ma.masked_invalid(values), cmap="coolwarm_r", norm=norm)

    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            if np.isnan(values[i, j]):
                continue
            stars = "**" if values[i, j] < 0.01 else "*" if values[i, j] < alpha else ""
            ax.text(j, i, f"{values[i, j]:.3f}{stars}", ha="center", va="center", fontsize=7)

    ax.set_xticks(range(len(granger_matrix.columns)), granger_matrix.columns, rotation=35, ha="right", fontsize=8)
    ax.set_yticks(range(len(granger_matrix.index)), granger_matrix.index, fontsize=8)
    ax.set_xlabel("Biến bị tác động (effect)")
    ax.set_ylabel("Biến nguyên nhân (cause)")
    ax.set_title("Ma trận p-value nhân quả Granger (* p<0.05, ** p<0.01)", loc="left", fontsize=11)
    ax.spines[:].set_visible(False)
    fig.colorbar(image, ax=ax, shrink=0.8, label="p-value")
    fig.tight_layout()
    return fig


def plot_irf_grid(irf: pd.DataFrame, response_key: str) -> plt.Figure:
    """Phản ứng của response_key trước cú sốc 1 độ lệch chuẩn từ từng biến: chung trục hoành, đường 0, dải ±1.96SE."""
    target_col = "response_key" if "response_key" in irf.columns else "target_key"
    sub = irf[irf[target_col] == response_key]
    impulses = list(dict.fromkeys(sub["impulse_key"]))

    n_cols = min(len(impulses), 6)
    n_rows = (len(impulses) + n_cols - 1) // n_cols

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(3 * n_cols, 3.0 * n_rows), sharex=True, squeeze=False)
    for idx, impulse in enumerate(impulses):
        r, c = divmod(idx, n_cols)
        ax = axes[r, c]
        data = sub[sub["impulse_key"] == impulse].sort_values("horizon")
        ax.fill_between(data["horizon"], data["lower_ci"], data["upper_ci"], color=NAVY, alpha=0.2, linewidth=0)
        ax.plot(data["horizon"], data["irf_value"], color=NAVY, linewidth=1.6)
        ax.axhline(0, color=ACCENT, linewidth=0.8)
        ax.set_title(f"Sốc {impulse}", fontsize=9)
        _tufte(ax)

    # Ẩn các ô thừa
    for idx in range(len(impulses), n_rows * n_cols):
        r, c = divmod(idx, n_cols)
        axes[r, c].set_visible(False)

    axes[0, 0].set_ylabel(f"Phản ứng của {response_key}")
    fig.supxlabel("Số kỳ sau cú sốc h", fontsize=9)
    fig.suptitle(f"Hàm phản ứng xung lực trực giao (Cholesky) của {response_key}", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    return fig


def plot_unit_circle(eigenvalues: np.ndarray) -> plt.Figure:
    """Trị riêng ma trận đồng hành trên mặt phẳng phức; ổn định khi tất cả nằm trong vòng tròn đơn vị."""
    fig, ax = plt.subplots(figsize=(5, 5))
    theta = np.linspace(0, 2 * np.pi, 400)
    ax.plot(np.cos(theta), np.sin(theta), color=MUTED, linewidth=1)
    ax.scatter(eigenvalues.real, eigenvalues.imag, color=NAVY, s=25, zorder=3)
    ax.axhline(0, color=MUTED, linewidth=0.5)
    ax.axvline(0, color=MUTED, linewidth=0.5)
    ax.set_aspect("equal")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.set_xlabel("Phần thực")
    ax.set_ylabel("Phần ảo")
    ax.set_title(f"Unit Circle: max |λ| = {np.abs(eigenvalues).max():.3f}", loc="left", fontsize=11)
    _tufte(ax)
    fig.tight_layout()
    return fig


def save_png(fig: plt.Figure, out_dir: Path, filename: str) -> Path:
    """Lưu PNG 300 DPI vào thư mục figures của Phần 5 rồi giải phóng bộ nhớ."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


# ------------------------------------------------------------------------------
# PLOTLY INTERACTIVE API FOR STREAMLIT DASHBOARD (PHẦN 8)
# ------------------------------------------------------------------------------


def build_interactive_fan_chart_plotly(
    history_return: pd.Series | None,
    history_level: pd.Series | None,
    forecast_df: pd.DataFrame,
    indicator_key: str = "VNINDEX",
    dark_mode: bool = False,
) -> go.Figure:
    """Tạo biểu đồ Plotly Fan Chart có nút gạt chuyển đổi trực tiếp giữa 2 chế độ:

    - Mức điểm chỉ số quy đổi (Index Level)
    - Tỷ suất sinh lời dừng (Stationary Return %)
    """
    fig = go.Figure()
    template = "plotly_dark" if dark_mode else "plotly_white"
    steps = forecast_df["horizon"].to_numpy()
    max_h = float(steps[-1]) if len(steps) > 0 else 12.0

    line_color = "#38BDF8" if dark_mode else "#102C57"
    text_color = "#F1F5F9" if dark_mode else "#0F172A"
    sub_color = "#94A3B8" if dark_mode else "#475569"
    risk_color = "#F97316" if dark_mode else "#DC2626"
    band_rgb = "56, 189, 248" if dark_mode else "16, 44, 87"

    level_annotations: list[dict[str, object]] = []

    # Traces cho Chế độ Level (Traces 0..6) — mode="lines" để xóa sạch 6 hàng chấm tròn Chart Junk
    has_level = "forecast_level" in forecast_df.columns and not forecast_df["forecast_level"].isna().all()
    if has_level:
        if history_level is not None and len(history_level) > 0:
            last_lvl = float(history_level.iloc[-1])
        elif "baseline_level" in forecast_df.columns and not pd.isna(forecast_df["baseline_level"].iloc[0]):
            last_lvl = float(forecast_df["baseline_level"].iloc[0])
        else:
            last_lvl = float(forecast_df["forecast_level"].iloc[0])
        x_pts = np.r_[0, steps]
        y_pts = np.r_[last_lvl, forecast_df["forecast_level"].to_numpy()]
        up_95 = np.r_[last_lvl, forecast_df["upper_level_95"].to_numpy()]
        low_95 = np.r_[last_lvl, forecast_df["lower_level_95"].to_numpy()]
        up_80 = np.r_[last_lvl, forecast_df["upper_level_80"].to_numpy()]
        low_80 = np.r_[last_lvl, forecast_df["lower_level_80"].to_numpy()]
        up_50 = np.r_[last_lvl, forecast_df["upper_level_50"].to_numpy()]
        low_50 = np.r_[last_lvl, forecast_df["lower_level_50"].to_numpy()]

        # 95%
        fig.add_trace(go.Scatter(x=x_pts, y=up_95, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", name="Upper 95%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_95, mode="lines", fill="tonexty", fillcolor=f"rgba({band_rgb}, 0.14)", line=dict(width=0), name="CI 95%"))
        # 80%
        fig.add_trace(go.Scatter(x=x_pts, y=up_80, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", name="Upper 80%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_80, mode="lines", fill="tonexty", fillcolor=f"rgba({band_rgb}, 0.24)", line=dict(width=0), name="CI 80%"))
        # 50%
        fig.add_trace(go.Scatter(x=x_pts, y=up_50, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", name="Upper 50%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_50, mode="lines", fill="tonexty", fillcolor=f"rgba({band_rgb}, 0.38)", line=dict(width=0), name="CI 50%"))
        # Point
        fig.add_trace(go.Scatter(x=x_pts, y=y_pts, mode="lines", line=dict(color=line_color, width=2.8), name="Dự báo trung tâm"))

        # Direct Labeling tại chân trời cuối (h = max_h) cho 3 mốc trọng tâm: Upper 95%, Trung tâm, Lower 95% (% vs hiện tại)
        end_up95 = float(up_95[-1])
        end_mid = float(y_pts[-1])
        end_low95 = float(low_95[-1])
        low_pct = ((end_low95 / last_lvl) - 1.0) * 100.0 if last_lvl and last_lvl != 0 else 0.0
        fmt_val = (lambda v: f"{v:,.0f}") if abs(end_mid) >= 100 else (lambda v: f"{v:,.2f}")

        level_annotations = [
            dict(
                x=max_h,
                y=end_up95,
                xshift=6,
                text=f"<b>{fmt_val(end_up95)}</b> (95% trên)",
                showarrow=False,
                xanchor="left",
                yanchor="middle",
                font=dict(size=11, color=sub_color, family="system-ui, sans-serif"),
            ),
            dict(
                x=max_h,
                y=end_mid,
                xshift=6,
                text=f"<b>{fmt_val(end_mid)}</b> (Trung tâm)",
                showarrow=False,
                xanchor="left",
                yanchor="middle",
                font=dict(size=11, color=line_color, family="system-ui, sans-serif"),
            ),
            dict(
                x=max_h,
                y=end_low95,
                xshift=6,
                text=f"<b>{fmt_val(end_low95)} ({low_pct:+.1f}%)</b>",
                showarrow=False,
                xanchor="left",
                yanchor="middle",
                font=dict(size=11, color=risk_color, family="system-ui, sans-serif"),
            ),
        ]
    else:
        for _ in range(7):
            fig.add_trace(go.Scatter(visible=False))

    # Traces cho Chế độ Return (Traces 7..13) — mode="lines"
    last_ret = history_return.iloc[-1] if history_return is not None else 0.0
    x_r = np.r_[0, steps]
    y_r = np.r_[last_ret, forecast_df["point_forecast"].to_numpy()]
    up_r_95 = np.r_[last_ret, forecast_df["upper_95"].to_numpy()]
    low_r_95 = np.r_[last_ret, forecast_df["lower_95"].to_numpy()]
    up_r_80 = np.r_[last_ret, forecast_df["upper_80"].to_numpy()]
    low_r_80 = np.r_[last_ret, forecast_df["lower_80"].to_numpy()]
    up_r_50 = np.r_[last_ret, forecast_df["upper_50"].to_numpy()]
    low_r_50 = np.r_[last_ret, forecast_df["lower_50"].to_numpy()]

    fig.add_trace(go.Scatter(x=x_r, y=up_r_95, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", visible=not has_level, name="Return Upper 95%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_95, mode="lines", fill="tonexty", fillcolor="rgba(217, 119, 6, 0.14)", line=dict(width=0), visible=not has_level, name="CI 95%"))
    fig.add_trace(go.Scatter(x=x_r, y=up_r_80, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", visible=not has_level, name="Return Upper 80%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_80, mode="lines", fill="tonexty", fillcolor="rgba(217, 119, 6, 0.24)", line=dict(width=0), visible=not has_level, name="CI 80%"))
    fig.add_trace(go.Scatter(x=x_r, y=up_r_50, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip", visible=not has_level, name="Return Upper 50%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_50, mode="lines", fill="tonexty", fillcolor="rgba(217, 119, 6, 0.38)", line=dict(width=0), visible=not has_level, name="CI 50%"))
    fig.add_trace(go.Scatter(x=x_r, y=y_r, mode="lines", line=dict(color="#D97706", width=2.8), visible=not has_level, name="Dự báo trung tâm"))

    # Nút chuyển đổi Dual-Mode
    updatemenus = [
        dict(
            type="buttons",
            direction="left",
            x=0.0,
            y=1.18,
            xanchor="left",
            yanchor="top",
            buttons=[
                dict(
                    label="Mức điểm chỉ số (Level)",
                    method="update",
                    args=[
                        {"visible": [True] * 7 + [False] * 7},
                        {
                            "title": f"<b>Fan Chart Dự báo {indicator_key}: Mức điểm Chỉ số (Index Level)</b>",
                            "yaxis": {"title": "Mức điểm tuyệt đối"},
                            "annotations": level_annotations,
                        },
                    ],
                ),
                dict(
                    label="Lợi suất dừng (Return %)",
                    method="update",
                    args=[
                        {"visible": [False] * 7 + [True] * 7},
                        {
                            "title": f"<b>Fan Chart Dự báo {indicator_key}: Tỷ suất sinh lời dừng I(0)</b>",
                            "yaxis": {"title": "Lợi suất / Sai phân"},
                            "annotations": [],
                        },
                    ],
                ),
            ],
        )
    ]

    fig.update_layout(
        title=dict(
            text=f"<b>Fan Chart Dự báo {indicator_key}: " + ("Mức điểm Chỉ số</b>" if has_level else "Lợi suất dừng</b>"),
            font=dict(size=13, color=text_color, family="system-ui, sans-serif"),
            x=0.0,
            xanchor="left",
        ),
        xaxis=dict(
            title="Chân trời dự báo h (kỳ)",
            range=[-0.2, max_h * 1.18],
            dtick=2 if max_h <= 16 else None,
        ),
        yaxis=dict(title="Mức điểm tuyệt đối" if has_level else "Lợi suất"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11, color=text_color),
            bgcolor="rgba(0,0,0,0)",
        ),
        annotations=level_annotations if has_level else [],
        template=template,
        updatemenus=updatemenus if has_level else None,
        hovermode="x unified",
        margin=dict(l=48, r=125, t=96, b=44),
    )
    return fig


_FEVD_VAR_LABELS = {
    "VNINDEX": "VN-Index",
    "SP500": "S&P 500",
    "DXY": "Đồng USD (DXY)",
    "OIL_WTI": "Giá dầu WTI",
    "US10Y": "Lợi suất US10Y",
    "FEDFUNDS": "Lãi suất Fed",
    "USDVND": "Tỷ giá USD/VND",
    "CPI": "CPI Mỹ",
    "VN_CPI": "CPI Việt Nam",
    "VN_RATE": "Lãi suất VN",
    "INDPRO": "SX Công nghiệp Mỹ",
}


def build_fevd_bar_chart_plotly(
    fevd: pd.DataFrame,
    target_key: str,
    model_key: str = "monthly_macro",
    dark_mode: bool = False,
    top_external: int = 3,
) -> go.Figure:
    """Thiết kế lại biểu đồ FEVD theo chuẩn L10(1)/L10(2)/L11/L12/L17:
    - Chuyển từ Stacked Area 11 màu sang Horizontal Bar Chart tại chân trời cuối (h = max)
      với đường cơ sở phẳng 0% (Zero-baseline).
    - Gom thành tối đa 5 nhóm (chuẩn 3–5 màu của L11, an toàn CVD):
      1. Nội tại target_key (Xám nhạt — Gray background L17)
      2. Top 3 cú sốc bên ngoài lớn nhất (Xanh dương đậm, Cam, Xanh ngọc Teal)
      3. Vĩ mô khác (Xám đậm hơn một bậc — gom các biến nhỏ còn lại, có chi tiết trong hover)
    - Bỏ Legend rời, gắn Direct Labeling (%) ngay đầu mỗi thanh + đường ngoặc gom nhóm Ngoài nội tại (L17 Slide 56).
    """
    text_color = "#F1F5F9" if dark_mode else "#0F172A"
    sub_color = "#94A3B8" if dark_mode else "#475569"
    grid_color = "rgba(148, 163, 184, 0.16)" if dark_mode else "rgba(15, 23, 42, 0.08)"
    own_gray = "#475569" if dark_mode else "#CBD5E1"
    other_gray = "#64748B" if dark_mode else "#94A3B8"
    accent_palette = (
        ["#3B82F6", "#F97316", "#14B8A6"]
        if dark_mode
        else ["#1D4ED8", "#EA580C", "#0D9488"]
    )
    bracket_color = "#60A5FA" if dark_mode else "#1D4ED8"

    if fevd is None or fevd.empty:
        fig = go.Figure()
        fig.update_layout(title=f"Không có dữ liệu FEVD cho {target_key}.")
        return fig

    max_h = int(fevd["horizon"].max())
    sub_h = fevd[fevd["horizon"] == max_h].copy()
    sub_h["pct"] = sub_h["variance_share"].astype(float) * 100.0

    # Tách thành phần Nội tại và Các biến bên ngoài
    own_rows = sub_h[sub_h["shock_key"] == target_key]
    own_pct = float(own_rows["pct"].sum()) if not own_rows.empty else 0.0
    ext_df = sub_h[sub_h["shock_key"] != target_key].sort_values("pct", ascending=False).reset_index(drop=True)

    # Xây dựng danh sách hàng theo thứ tự từ TRÊN XUỐNG DƯỚI: Nội tại -> Top 3 ngoài -> Vĩ mô khác
    rows_top_down: list[dict[str, object]] = []
    target_label = _FEVD_VAR_LABELS.get(target_key, target_key)
    rows_top_down.append({
        "label": f"Nội tại {target_label}",
        "pct": own_pct,
        "color": own_gray,
        "text_color": sub_color,
        "is_accent": False,
        "hover": f"<b>Nội tại {target_label}</b><br>Tỷ trọng phương sai tại h = {max_h}: <b>{own_pct:.2f}%</b>",
    })

    top_ext = ext_df.head(top_external)
    rem_ext = ext_df.iloc[top_external:]

    for idx, (_, r) in enumerate(top_ext.iterrows()):
        sk = str(r["shock_key"])
        sk_lbl = _FEVD_VAR_LABELS.get(sk, sk)
        pct_v = float(r["pct"])
        col = accent_palette[idx % len(accent_palette)]
        rows_top_down.append({
            "label": f"<b>{sk_lbl}</b>",
            "pct": pct_v,
            "color": col,
            "text_color": col,
            "is_accent": True,
            "hover": f"<b>{sk_lbl} ({sk})</b><br>Đóng góp vào rủi ro {target_label} tại h = {max_h}: <b>{pct_v:.2f}%</b>",
        })

    if not rem_ext.empty:
        rem_pct = float(rem_ext["pct"].sum())
        detail_lines = "<br>".join(
            f"• {_FEVD_VAR_LABELS.get(str(rr['shock_key']), str(rr['shock_key']))}: {float(rr['pct']):.2f}%"
            for _, rr in rem_ext.iterrows()
        )
        rows_top_down.append({
            "label": f"Vĩ mô khác ({len(rem_ext)} biến)",
            "pct": rem_pct,
            "color": other_gray,
            "text_color": sub_color,
            "is_accent": False,
            "hover": f"<b>Nhóm Vĩ mô khác ({len(rem_ext)} biến): {rem_pct:.2f}%</b><br>{detail_lines}",
        })

    # Đảo ngược để phần tử đầu tiên (Nội tại) nằm ở TRÊN CÙNG trong Plotly horizontal bar
    rows_bottom_up = list(reversed(rows_top_down))
    y_labels = [str(r["label"]) for r in rows_bottom_up]
    x_vals = [float(r["pct"]) for r in rows_bottom_up]
    colors = [str(r["color"]) for r in rows_bottom_up]
    txt_colors = [str(r["text_color"]) for r in rows_bottom_up]
    texts = [
        f"<b>{r['pct']:.1f}%</b>" if r["is_accent"] else f"{r['pct']:.1f}%"
        for r in rows_bottom_up
    ]
    hovers = [str(r["hover"]) for r in rows_bottom_up]

    max_x = max(x_vals) if x_vals else 100.0
    unit_label = "tháng" if "month" in str(model_key).lower() else "phiên"

    fig = go.Figure(
        go.Bar(
            x=x_vals,
            y=y_labels,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=texts,
            textposition="outside",
            textfont=dict(size=11, color=txt_colors, family="system-ui, sans-serif"),
            cliponaxis=False,
            hovertext=hovers,
            hoverinfo="text",
            showlegend=False,
        )
    )

    # Vẽ đường ngoặc gom nhóm "Ngoài nội tại" (L17 Slide 56) ôm trọn các thanh bên dưới Nội tại
    n_ext_bars = len(rows_bottom_up) - 1
    ext_total = float(ext_df["pct"].sum()) if not ext_df.empty else 0.0
    if n_ext_bars >= 2 and ext_total >= 1.0:
        max_ext_val = max(x_vals[:-1])
        x_br = max(max_ext_val + max_x * 0.24, max_x * 0.52)
        x_tick = max(max_x * 0.022, 1.2)
        y_low = -0.32
        y_high = (n_ext_bars - 1) + 0.32
        y_mid = (y_low + y_high) / 2.0

        fig.add_shape(
            type="path",
            path=f"M {x_br - x_tick},{y_high} L {x_br},{y_high} L {x_br},{y_low} L {x_br - x_tick},{y_low}",
            line=dict(color=bracket_color, width=1.8),
        )
        fig.add_annotation(
            x=x_br + max_x * 0.03,
            y=y_mid,
            text=f"<b>Ngoài nội tại<br>{ext_total:.1f}%</b>",
            showarrow=False,
            xanchor="left",
            yanchor="middle",
            align="left",
            font=dict(size=11, color=bracket_color, family="system-ui, sans-serif"),
        )
        x_upper = max(max_x * 1.18, x_br + max_x * 0.30)
    else:
        x_upper = max_x * 1.22

    fig.update_layout(
        title=dict(
            text=f"<b>Phân rã Rủi ro (FEVD) của {target_label} tại chân trời h = {max_h} {unit_label}</b>",
            font=dict(size=13, color=text_color, family="system-ui, sans-serif"),
            x=0.0,
            xanchor="left",
        ),
        height=360,
        margin=dict(l=20, r=40, t=52, b=44),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=text_color, family="system-ui, sans-serif"),
        xaxis=dict(
            title=dict(text="Tỷ trọng phương sai sai số dự báo (%)", font=dict(size=11, color=sub_color)),
            rangemode="tozero",
            range=[0, min(115.0, max(x_upper, 20.0))],
            showgrid=True,
            gridcolor=grid_color,
            zeroline=True,
            zerolinecolor=sub_color,
            zerolinewidth=1,
            ticksuffix="%",
            tickfont=dict(size=11, color=sub_color),
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=y_labels,
            automargin=True,
            showgrid=False,
            tickfont=dict(size=11, color=text_color),
        ),
    )
    return fig


def build_p5_dashboard_figures(
    model_key: str = "daily_market",
    target_key: str = "VNINDEX",
    db_path=None,
    dark_mode: bool = False,
) -> dict[str, go.Figure]:
    """Cung cấp trọn bộ đối tượng Plotly Figure từ CSDL DuckDB Gold cho Tab 3 Dashboard (Phần 8)."""
    from var_service import VARAnalyticsService

    service = VARAnalyticsService(model_key=model_key, db_path=db_path)
    fc = service.get_forecast_table(target_key)
    fevd = service.get_fevd_table(target_key)
    granger = service.get_granger_matrix(as_matrix=True)

    template = "plotly_dark" if dark_mode else "plotly_white"

    # 1. Fan chart
    fan_fig = build_interactive_fan_chart_plotly(None, None, fc, indicator_key=target_key, dark_mode=dark_mode)

    # 2. FEVD Horizontal Bar Chart (Top 5 nhóm, Zero-baseline, Direct Labeling + Bracket Ngoài nội tại)
    fevd_fig = build_fevd_bar_chart_plotly(
        fevd=fevd,
        target_key=target_key,
        model_key=model_key,
        dark_mode=dark_mode,
    )

    # 3. Granger Heatmap Plotly (Thống nhất 3 chữ số thập phân, đổi NaN -> '—', nhãn đỉnh thanh màu '≥ 0.10')
    z_granger = granger.to_numpy(dtype=float)
    text_granger = [
        ["—" if np.isnan(v) else f"{v:.3f}" for v in row]
        for row in z_granger
    ]
    granger_fig = go.Figure(data=go.Heatmap(
        z=z_granger,
        x=granger.columns,
        y=granger.index,
        colorscale="Viridis",
        reversescale=True,
        zmin=0.0,
        zmax=0.10,
        text=text_granger,
        texttemplate="%{text}",
        textfont=dict(size=11, family="system-ui, sans-serif"),
        colorbar=dict(
            title=dict(text="p-value"),
            tickvals=[0.0, 0.02, 0.04, 0.06, 0.08, 0.10],
            ticktext=["0.00", "0.02", "0.04", "0.06", "0.08", "≥ 0.10"],
        ),
        hovertemplate="Nguyên nhân: <b>%{y}</b><br>Tác động lên: <b>%{x}</b><br>p-value: %{text}<extra></extra>",
    ))
    granger_fig.update_layout(
        title="<b>Ma trận p-value Nhân quả Granger</b>",
        xaxis=dict(title="Biến bị tác động (Effect)"),
        yaxis=dict(title="Biến nguyên nhân (Cause)"),
        template=template,
        margin=dict(l=60, r=40, t=52, b=48),
    )

    return {
        "fan_chart": fan_fig,
        "fevd_stacked_area": fevd_fig,
        "granger_heatmap": granger_fig,
    }
