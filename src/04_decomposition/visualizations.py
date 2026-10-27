from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

try:
    from config_p4 import DEFAULT_DB_PATH, FIGURE_DIR
except (ImportError, AttributeError):
    from .config_p4 import DEFAULT_DB_PATH, FIGURE_DIR

try:
    from data_access import GoldRepository
except (ImportError, AttributeError):
    import importlib.util
    _p4_da = Path(__file__).resolve().parent / "data_access.py"
    _spec = importlib.util.spec_from_file_location("p4_da_local", _p4_da)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    GoldRepository = _mod.GoldRepository


NAVY = "#102C57"
TEAL = "#008F79"
AMBER = "#D97706"
RED = "#C84343"
SLATE = "#64748B"
LIGHT_GRAY = "#CBD5E1"


def plot_stl_4panel(df: pd.DataFrame, indicator_key: str, template: str = "plotly_white") -> go.Figure:
    """4-panel linked-timeline STL decomposition: Observed, Trend, Seasonal, Residual."""
    fig = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        subplot_titles=[
            f"Observed (Giá trị gốc)",
            f"Trend (Xu thế LOESS)",
            f"Seasonal (Mùa vụ chu kỳ)",
            f"Residual (Phần dư ngẫu nhiên)",
        ],
    )

    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=df["raw_value"] if "raw_value" in df else df["observed"],
            mode="lines",
            name="Observed",
            line=dict(color=NAVY, width=1.4),
            hovertemplate="%{x|%d/%m/%Y}<br>Observed: %{y:,.4f}<extra></extra>",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=df["trend_component"],
            mode="lines",
            name="Trend",
            line=dict(color=TEAL, width=1.6),
            hovertemplate="%{x|%d/%m/%Y}<br>Trend: %{y:,.4f}<extra></extra>",
        ),
        row=2,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=df["seasonal_component"],
            mode="lines",
            name="Seasonal",
            line=dict(color=AMBER, width=1.2),
            hovertemplate="%{x|%d/%m/%Y}<br>Seasonal: %{y:,.4f}<extra></extra>",
        ),
        row=3,
        col=1,
    )
    fig.add_hline(y=0, row=3, col=1, line=dict(color=SLATE, dash="dash", width=1))

    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=df["residual_component"],
            mode="lines",
            name="Residual",
            line=dict(color=SLATE, width=1.0),
            hovertemplate="%{x|%d/%m/%Y}<br>Residual: %{y:,.4f}<extra></extra>",
        ),
        row=4,
        col=1,
    )
    fig.add_hline(y=0, row=4, col=1, line=dict(color=SLATE, dash="dash", width=1))

    fig.update_layout(
        title=dict(text=f"<b>Phân rã Robust STL · {indicator_key}</b>", x=0.02, xanchor="left"),
        height=950,
        template=template,
        hovermode="x unified",
        showlegend=False,
        margin=dict(l=60, r=30, t=70, b=50),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    return fig


def plot_seasonal_subseries(
    df: pd.DataFrame,
    indicator_key: str,
    period: int,
    template: str = "plotly_white",
) -> go.Figure:
    """Small Multiples seasonal subseries plot (Claus Wilke) across months/cycles."""
    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"])

    if period in (252, 12, 21):
        work["month"] = work["date_key"].dt.month
        work["year"] = work["date_key"].dt.year
        monthly = (
            work.groupby(["year", "month"], as_index=False)["seasonal_component"]
            .mean()
        )
        month_names = {
            1: "T1 (Jan)", 2: "T2 (Feb)", 3: "T3 (Mar)", 4: "T4 (Apr)",
            5: "T5 (May)", 6: "T6 (Jun)", 7: "T7 (Jul)", 8: "T8 (Aug)",
            9: "T9 (Sep)", 10: "T10 (Oct)", 11: "T11 (Nov)", 12: "T12 (Dec)",
        }
        monthly["month_label"] = monthly["month"].map(month_names)

        fig = px.line(
            monthly,
            x="year",
            y="seasonal_component",
            facet_col="month",
            facet_col_wrap=4,
            markers=True,
            title=f"<b>Seasonal Subseries (Small Multiples 12 Tháng) · {indicator_key}</b>",
            labels={"year": "Năm", "seasonal_component": "Thành phần mùa vụ"},
        )
    else:
        work["season"] = work.index % period
        fig = px.line(
            work,
            x="date_key",
            y="seasonal_component",
            facet_col="season",
            facet_col_wrap=4,
            title=f"<b>Seasonal Subseries (Chu kỳ {period}) · {indicator_key}</b>",
        )

    fig.update_layout(
        height=820,
        template=template,
        margin=dict(l=50, r=30, t=75, b=50),
    )
    fig.for_each_annotation(lambda a: a.update(text=f"<b>{a.text.split('=')[-1]}</b>"))
    fig.update_xaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    return fig


def plot_cycle_plot(
    df: pd.DataFrame,
    indicator_key: str,
    period: int,
    template: str = "plotly_white",
) -> go.Figure:
    """Superimposed seasonal cycle plot comparing annual paths."""
    work = df.copy()
    work["date_key"] = pd.to_datetime(work["date_key"])

    if period in (252, 12, 21):
        work["month"] = work["date_key"].dt.month
        work["year"] = work["date_key"].dt.year
        monthly = (
            work.groupby(["year", "month"], as_index=False)["seasonal_component"]
            .mean()
        )
        monthly["year"] = monthly["year"].astype(str)
        fig = px.line(
            monthly,
            x="month",
            y="seasonal_component",
            color="year",
            markers=True,
            title=f"<b>Chu kỳ mùa vụ chồng lấp (Cycle Plot) · {indicator_key}</b>",
            labels={"month": "Tháng", "seasonal_component": "Mùa vụ", "year": "Năm"},
        )
        fig.update_xaxes(dtick=1)
    else:
        work["season"] = work.index % period
        work["cycle"] = (work.index // period).astype(str)
        fig = px.line(
            work,
            x="season",
            y="seasonal_component",
            color="cycle",
            title=f"<b>Chu kỳ mùa vụ chồng lấp (Chu kỳ {period}) · {indicator_key}</b>",
        )

    fig.update_layout(
        template=template,
        height=520,
        margin=dict(l=60, r=40, t=75, b=50),
        legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center"),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    return fig


def plot_trend_events(
    df: pd.DataFrame,
    indicator_key: str,
    events_df: pd.DataFrame,
    chow_results: list[dict[str, Any]] | pd.DataFrame,
    template: str = "plotly_white",
) -> go.Figure:
    """LOESS trend curve annotated with historical economic shocks and Chow test p-values."""
    fig = go.Figure()

    raw_series = df["raw_value"] if "raw_value" in df else df["observed"]
    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=raw_series,
            name="Giá trị gốc (Observed)",
            line=dict(color=LIGHT_GRAY, width=1.1),
            hovertemplate="%{x|%d/%m/%Y}<br>Gốc: %{y:,.2f}<extra></extra>",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["date_key"],
            y=df["trend_component"],
            name="Xu thế LOESS (Trend)",
            line=dict(color=NAVY, width=2.4),
            hovertemplate="%{x|%d/%m/%Y}<br>Trend: %{y:,.2f}<extra></extra>",
        )
    )

    if isinstance(chow_results, pd.DataFrame):
        chow_list = chow_results.to_dict("records")
    else:
        chow_list = list(chow_results)

    dates = pd.to_datetime(df["date_key"])
    min_date, max_date = dates.min(), dates.max()

    y_max = float(pd.to_numeric(df["trend_component"], errors="coerce").max())
    y_min = float(pd.to_numeric(df["trend_component"], errors="coerce").min())
    y_range = max(1e-4, y_max - y_min)

    event_offsets = [0.88, 0.72, 0.56]

    for idx, (_, event) in enumerate(events_df.iterrows()):
        ev_date = pd.to_datetime(event["event_date"])
        if min_date <= ev_date <= max_date:
            fig.add_vline(x=ev_date, line_dash="dash", line_color=RED, line_width=1.4)

            c_res = next(
                (
                    c for c in chow_list
                    if pd.Timestamp(c.get("event_date", "")) == pd.Timestamp(event["event_date"])
                ),
                None,
            )

            annot_text = f"<b>{event['event_name']}</b>"
            if c_res:
                p_val = float(c_res["p_value"])
                sig_text = " (Gãy có ý nghĩa 5%)" if p_val < 0.05 else " (Không gãy)"
                annot_text += f"<br>Chow F = {float(c_res['f_stat']):.2f}, p = {p_val:.4f}{sig_text}"

            y_pos = y_min + event_offsets[idx % len(event_offsets)] * y_range
            fig.add_annotation(
                x=ev_date,
                y=y_pos,
                text=annot_text,
                showarrow=True,
                arrowhead=2,
                arrowsize=1,
                arrowwidth=1.2,
                arrowcolor=RED,
                bgcolor="rgba(255, 255, 255, 0.92)",
                bordercolor=RED,
                borderwidth=1,
                font=dict(size=10, color=NAVY),
            )

    fig.update_layout(
        title=dict(
            text=f"<b>Xu thế LOESS & Kiểm định Điểm gãy Cấu trúc (Chow Test) · {indicator_key}</b>",
            x=0.02,
            xanchor="left",
        ),
        template=template,
        height=620,
        hovermode="x unified",
        margin=dict(l=60, r=40, t=75, b=50),
        legend=dict(orientation="h", y=1.05, x=1, xanchor="right"),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(15, 23, 42, 0.08)")
    return fig


# ------------------------------------------------------------------------------
# Dashboard Direct Python API (for Part 8 Streamlit Dual-Mode Dashboard)
# ------------------------------------------------------------------------------

def build_p4_figure_from_duckdb(
    indicator_key: str,
    chart_type: str = "stl_4panel",
    db_path: Path | str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    dark_mode: bool = False,
) -> go.Figure:
    """Fetch decomposition data directly from DuckDB Gold and return an interactive Plotly Figure.

    Enables dynamic date filtering, dark/light theme switching, and seamless integration
    into Part 8 Streamlit tabs without static iframe embedding.
    """
    repo = GoldRepository(Path(db_path or DEFAULT_DB_PATH))
    df = repo.fetch_decomposition(indicator_key, start_date=start_date, end_date=end_date)
    if df.empty:
        raise ValueError(f"Không có dữ liệu fact_decomposition cho chỉ số {indicator_key}.")

    events = repo.events()
    chow_df = repo.fetch_chow_tests(indicator_key)

    period = int(df["period"].iloc[0])
    template = "plotly_dark" if dark_mode else "plotly_white"

    if chart_type == "stl_4panel":
        return plot_stl_4panel(df, indicator_key, template=template)
    elif chart_type == "seasonal_subseries":
        return plot_seasonal_subseries(df, indicator_key, period=period, template=template)
    elif chart_type == "cycle_plot":
        return plot_cycle_plot(df, indicator_key, period=period, template=template)
    elif chart_type == "trend_events":
        return plot_trend_events(df, indicator_key, events, chow_df, template=template)
    else:
        raise ValueError(f"Không hỗ trợ chart_type='{chart_type}'. Chọn trong ['stl_4panel', 'seasonal_subseries', 'cycle_plot', 'trend_events'].")


def get_all_p4_figures_for_dashboard(
    indicator_key: str,
    db_path: Path | str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    dark_mode: bool = False,
) -> dict[str, go.Figure]:
    """Return all 4 decomposition figures for an indicator ready for Streamlit rendering."""
    return {
        "stl_4panel": build_p4_figure_from_duckdb(
            indicator_key, "stl_4panel", db_path, start_date, end_date, dark_mode
        ),
        "seasonal_subseries": build_p4_figure_from_duckdb(
            indicator_key, "seasonal_subseries", db_path, start_date, end_date, dark_mode
        ),
        "cycle_plot": build_p4_figure_from_duckdb(
            indicator_key, "cycle_plot", db_path, start_date, end_date, dark_mode
        ),
        "trend_events": build_p4_figure_from_duckdb(
            indicator_key, "trend_events", db_path, start_date, end_date, dark_mode
        ),
    }


def export_static_publication_figures(
    db_path: Path | str | None = None,
    output_dir: Path | str | None = None,
) -> list[Path]:
    """Generate 300 DPI publication figures using Matplotlib for the LaTeX report."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = Path(output_dir or FIGURE_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    repo = GoldRepository(Path(db_path or DEFAULT_DB_PATH))

    saved_paths: list[Path] = []

    # 1. VNINDEX STL 4-panel static 300 DPI
    vn_df = repo.fetch_decomposition("VNINDEX")
    if not vn_df.empty:
        fig, axes = plt.subplots(4, 1, figsize=(12, 10), dpi=300, sharex=True)
        dates = pd.to_datetime(vn_df["date_key"])

        axes[0].plot(dates, vn_df["observed"], color="#102C57", lw=1.2)
        axes[0].set_title("VNINDEX: Giá trị gốc (Observed)", fontsize=11, fontweight="bold")
        axes[0].grid(True, linestyle=":", alpha=0.6)

        axes[1].plot(dates, vn_df["trend_component"], color="#008F79", lw=1.5)
        axes[1].set_title("VNINDEX: Xu thế LOESS (Trend)", fontsize=11, fontweight="bold")
        axes[1].grid(True, linestyle=":", alpha=0.6)

        axes[2].plot(dates, vn_df["seasonal_component"], color="#D97706", lw=1.1)
        axes[2].axhline(0, color="gray", linestyle="--", lw=0.8)
        axes[2].set_title("VNINDEX: Thành phần mùa vụ chu kỳ (Seasonal, s=252)", fontsize=11, fontweight="bold")
        axes[2].grid(True, linestyle=":", alpha=0.6)

        axes[3].plot(dates, vn_df["residual_component"], color="#64748B", lw=0.9)
        axes[3].axhline(0, color="gray", linestyle="--", lw=0.8)
        axes[3].set_title("VNINDEX: Phần dư bất thường (Residual)", fontsize=11, fontweight="bold")
        axes[3].grid(True, linestyle=":", alpha=0.6)

        plt.suptitle("Phân Rã Robust STL 4 Tầng · Chỉ Số VN-Index (2015 – 2024)", fontsize=13, fontweight="bold", y=0.99)
        plt.tight_layout()
        p1 = out_dir / "p4_stl_4panel_vnindex.png"
        plt.savefig(p1, dpi=300, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(p1)

    # 2. VN_CPI Seasonal Subseries Small Multiples static 300 DPI
    cpi_df = repo.fetch_decomposition("VN_CPI")
    if not cpi_df.empty:
        cpi_df["date"] = pd.to_datetime(cpi_df["date_key"])
        cpi_df["month"] = cpi_df["date"].dt.month
        cpi_df["year"] = cpi_df["date"].dt.year
        monthly = cpi_df.groupby(["year", "month"], as_index=False)["seasonal_component"].mean()

        fig, axes = plt.subplots(3, 4, figsize=(14, 9), dpi=300, sharey=True)
        axes = axes.flatten()
        month_names = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12"]

        for m in range(1, 13):
            ax = axes[m - 1]
            sub = monthly[monthly["month"] == m].sort_values("year")
            ax.plot(sub["year"], sub["seasonal_component"], marker="o", color="#008F79", lw=1.3, markersize=4)
            m_mean = float(sub["seasonal_component"].mean())
            ax.axhline(m_mean, color="#D97706", linestyle="--", lw=1.0, label=f"Mean: {m_mean:+.2f}")
            ax.set_title(f"Tháng {m} ({month_names[m-1]})", fontsize=10, fontweight="bold")
            ax.grid(True, linestyle=":", alpha=0.5)
            ax.legend(fontsize=8, loc="upper right")

        plt.suptitle("Seasonal Subseries (Small Multiples 12 Tháng) · Lạm Phát Việt Nam VN_CPI (2015 – 2024)", fontsize=13, fontweight="bold", y=0.99)
        plt.tight_layout()
        p2 = out_dir / "p4_seasonal_subseries_vn_cpi.png"
        plt.savefig(p2, dpi=300, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(p2)

    # 3. Chow test summary across indicators static 300 DPI
    chow_all = repo.fetch_chow_tests()
    if not chow_all.empty:
        fig, ax = plt.subplots(figsize=(10, 6), dpi=300)
        piv = chow_all.pivot_table(index="indicator_key", columns="event_key", values="f_stat")
        piv.plot(kind="bar", ax=ax, colormap="viridis", width=0.75)
        ax.set_title("Thống Kê Chow F-Stat Theo Chỉ Số và Mốc Sự Kiện Vĩ Mô", fontsize=12, fontweight="bold")
        ax.set_ylabel("Giá trị thống kê F (Chow Test)", fontsize=10)
        ax.set_xlabel("Chỉ số", fontsize=10)
        ax.axhline(3.0, color="#C84343", linestyle="--", lw=1.2, label="Ngưỡng tham chiếu F (p ≈ 0.05)")
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.legend(title="Sự kiện", fontsize=9)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        p3 = out_dir / "p4_chow_structural_breaks_summary.png"
        plt.savefig(p3, dpi=300, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(p3)

    return saved_paths
