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

    # Traces cho Chế độ Level (Traces 0..6)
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
        fig.add_trace(go.Scatter(x=x_pts, y=up_95, line=dict(width=0), showlegend=False, name="Level Upper 95%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_95, fill="tonexty", fillcolor="rgba(16, 44, 87, 0.15)", line=dict(width=0), name="Level CI 95%"))
        # 80%
        fig.add_trace(go.Scatter(x=x_pts, y=up_80, line=dict(width=0), showlegend=False, name="Level Upper 80%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_80, fill="tonexty", fillcolor="rgba(16, 44, 87, 0.25)", line=dict(width=0), name="Level CI 80%"))
        # 50%
        fig.add_trace(go.Scatter(x=x_pts, y=up_50, line=dict(width=0), showlegend=False, name="Level Upper 50%"))
        fig.add_trace(go.Scatter(x=x_pts, y=low_50, fill="tonexty", fillcolor="rgba(16, 44, 87, 0.40)", line=dict(width=0), name="Level CI 50%"))
        # Point
        fig.add_trace(go.Scatter(x=x_pts, y=y_pts, line=dict(color="#102C57", width=2.5), name=f"{indicator_key} Level Forecast"))
    else:
        for _ in range(7):
            fig.add_trace(go.Scatter(visible=False))

    # Traces cho Chế độ Return (Traces 7..13)
    last_ret = history_return.iloc[-1] if history_return is not None else 0.0
    x_r = np.r_[0, steps]
    y_r = np.r_[last_ret, forecast_df["point_forecast"].to_numpy()]
    up_r_95 = np.r_[last_ret, forecast_df["upper_95"].to_numpy()]
    low_r_95 = np.r_[last_ret, forecast_df["lower_95"].to_numpy()]
    up_r_80 = np.r_[last_ret, forecast_df["upper_80"].to_numpy()]
    low_r_80 = np.r_[last_ret, forecast_df["lower_80"].to_numpy()]
    up_r_50 = np.r_[last_ret, forecast_df["upper_50"].to_numpy()]
    low_r_50 = np.r_[last_ret, forecast_df["lower_50"].to_numpy()]

    fig.add_trace(go.Scatter(x=x_r, y=up_r_95, line=dict(width=0), showlegend=False, visible=not has_level, name="Return Upper 95%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_95, fill="tonexty", fillcolor="rgba(217, 119, 6, 0.15)", line=dict(width=0), visible=not has_level, name="Return CI 95%"))
    fig.add_trace(go.Scatter(x=x_r, y=up_r_80, line=dict(width=0), showlegend=False, visible=not has_level, name="Return Upper 80%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_80, fill="tonexty", fillcolor="rgba(217, 119, 6, 0.25)", line=dict(width=0), visible=not has_level, name="Return CI 80%"))
    fig.add_trace(go.Scatter(x=x_r, y=up_r_50, line=dict(width=0), showlegend=False, visible=not has_level, name="Return Upper 50%"))
    fig.add_trace(go.Scatter(x=x_r, y=low_r_50, fill="tonexty", fillcolor="rgba(217, 119, 6, 0.40)", line=dict(width=0), visible=not has_level, name="Return CI 50%"))
    fig.add_trace(go.Scatter(x=x_r, y=y_r, line=dict(color="#D97706", width=2.5), visible=not has_level, name=f"{indicator_key} Return Forecast"))

    # Nút chuyển đổi Dual-Mode
    updatemenus = [
        dict(
            type="buttons",
            direction="left",
            x=0.0,
            y=1.15,
            xanchor="left",
            yanchor="top",
            buttons=[
                dict(
                    label="Mức điểm chỉ số (Level)",
                    method="update",
                    args=[
                        {"visible": [True] * 7 + [False] * 7},
                        {"title": f"Fan Chart Dự báo {indicator_key}: Mức điểm Chỉ số (Index Level)", "yaxis": {"title": "Mức điểm tuyệt đối"}},
                    ],
                ),
                dict(
                    label="Lợi suất dừng (Return %)",
                    method="update",
                    args=[
                        {"visible": [False] * 7 + [True] * 7},
                        {"title": f"Fan Chart Dự báo {indicator_key}: Tỷ suất sinh lời dừng I(0)", "yaxis": {"title": "Lợi suất / Sai phân"}},
                    ],
                ),
            ],
        )
    ]

    fig.update_layout(
        title=f"Fan Chart Dự báo {indicator_key}: " + ("Mức điểm Chỉ số" if has_level else "Lợi suất dừng"),
        xaxis=dict(title="Chân trời dự báo h (kỳ)"),
        yaxis=dict(title="Mức điểm tuyệt đối" if has_level else "Lợi suất"),
        template=template,
        updatemenus=updatemenus if has_level else None,
        hovermode="x unified",
        margin=dict(l=40, r=40, t=80, b=40),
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

    # 2. FEVD 100% Stacked Area Plotly
    table = fevd.pivot(index="horizon", columns="shock_key", values="variance_share") * 100
    fevd_fig = go.Figure()
    for idx, shock in enumerate(table.columns):
        color = QUALITATIVE[idx % len(QUALITATIVE)]
        fevd_fig.add_trace(go.Scatter(
            x=table.index,
            y=table[shock],
            mode="lines",
            stackgroup="one",
            name=shock,
            line=dict(width=0.5, color=color),
        ))
    fevd_fig.update_layout(
        title=f"Phân rã Phương sai Sai số Dự báo (FEVD) của {target_key} (100% Stacked Area)",
        xaxis=dict(title="Chân trời h"),
        yaxis=dict(title="% Phương sai", range=[0, 100]),
        template=template,
        hovermode="x unified",
    )

    # 3. Granger Heatmap Plotly
    granger_fig = go.Figure(data=go.Heatmap(
        z=granger.to_numpy(),
        x=granger.columns,
        y=granger.index,
        colorscale="Viridis",
        reversescale=True,
        zmin=0.0,
        zmax=0.10,
        text=np.round(granger.to_numpy(), 3),
        texttemplate="%{text}",
    ))
    granger_fig.update_layout(
        title="Ma trận p-value Nhân quả Granger",
        xaxis=dict(title="Biến bị tác động (Effect)"),
        yaxis=dict(title="Biến nguyên nhân (Cause)"),
        template=template,
    )

    return {
        "fan_chart": fan_fig,
        "fevd_stacked_area": fevd_fig,
        "granger_heatmap": granger_fig,
    }
