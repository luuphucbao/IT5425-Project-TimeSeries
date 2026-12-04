# ==============================================================================
# TỆP: src/04_decomposition/visualizations.py
# PHÂN HỆ: Phần 4 — Phân rã Xu thế, Mùa vụ & Điểm gãy
# PHỤ TRÁCH: Nguyễn Minh Tuấn (20232356) | Nhóm 8 — IT5425
# VAI TRÒ: Dựng biểu đồ Robust STL 4 tầng và biểu đồ cột ngang xếp hạng Chow Test cho Tab 2.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P4-CHOW-CHART] Biểu đồ cột ngang xếp hạng Chow Test (Gray + Accent Color)
# ==============================================================================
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
    """Dựng biểu đồ Plotly 4 tầng liên kết trục thời gian gồm Observed, Trend, Seasonal và Residual."""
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

    # Tô nền cam nhạt cho vùng cuối năm (Tháng 11-12) trên tầng Seasonal để nhìn rõ sóng chu kỳ cuối năm
    is_dark = "dark" in str(template).lower()
    dt_series = pd.to_datetime(df["date_key"], errors="coerce").dropna()
    if not dt_series.empty:
        min_year, max_year = int(dt_series.dt.year.min()), int(dt_series.dt.year.max())
        nov_dec_fill = "rgba(249, 115, 22, 0.18)" if is_dark else "rgba(234, 88, 12, 0.13)"
        for yr in range(min_year, max_year + 1):
            x0 = pd.Timestamp(year=yr, month=11, day=1)
            x1 = pd.Timestamp(year=yr, month=12, day=31)
            if x1 < dt_series.min() or x0 > dt_series.max():
                continue
            fig.add_vrect(
                x0=max(x0, dt_series.min()),
                x1=min(x1, dt_series.max()),
                fillcolor=nov_dec_fill,
                line_width=0,
                layer="below",
                row=3,
                col=1,
            )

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
    x_grid_color = "rgba(148, 163, 184, 0.30)" if is_dark else "rgba(15, 23, 42, 0.24)"
    y_grid_color = "rgba(148, 163, 184, 0.14)" if is_dark else "rgba(15, 23, 42, 0.08)"
    fig.update_xaxes(
        showgrid=True,
        gridcolor=x_grid_color,
        gridwidth=1.1,
        dtick="M12",
        tickformat="%Y",
    )
    fig.update_yaxes(showgrid=True, gridcolor=y_grid_color)
    return fig


def plot_seasonal_subseries(
    df: pd.DataFrame,
    indicator_key: str,
    period: int,
    template: str = "plotly_white",
) -> go.Figure:
    """Dựng biểu đồ Seasonal Subseries dạng lưới nhỏ (Small Multiples) theo từng tháng hoặc chu kỳ."""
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
    """Dựng biểu đồ chu kỳ mùa vụ chồng lấp (Cycle Plot) nhằm so sánh đường mùa vụ giữa các năm."""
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
    """Dựng đường xu thế LOESS kèm chú thích các cú sốc kinh tế lịch sử và p-value của Chow Test."""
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
# API Python trực tiếp cho Dashboard (phục vụ Streamlit Dual-Mode Phần 8)
# ------------------------------------------------------------------------------

def build_p4_figure_from_duckdb(
    indicator_key: str,
    chart_type: str = "stl_4panel",
    db_path: Path | str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    dark_mode: bool = False,
) -> go.Figure:
    """Truy vấn dữ liệu phân rã trực tiếp từ DuckDB Gold và trả về biểu đồ Plotly tương tác.

    Hỗ trợ lọc khoảng ngày động, chuyển chế độ sáng/tối và nhúng trực tiếp vào các tab Streamlit Phần 8.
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
    """Trả về trọn bộ 4 biểu đồ phân rã của một chỉ số sẵn sàng hiển thị trên Streamlit."""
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
    """Xuất các biểu đồ tĩnh độ phân giải 300 DPI bằng Matplotlib để chèn vào báo cáo LaTeX."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir = Path(output_dir or FIGURE_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    repo = GoldRepository(Path(db_path or DEFAULT_DB_PATH))

    saved_paths: list[Path] = []

    # 1. Biểu đồ tĩnh 300 DPI phân rã STL 4 tầng cho VNINDEX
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

    # 2. Biểu đồ tĩnh 300 DPI Seasonal Subseries (Small Multiples) cho VN_CPI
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

    # 3. Biểu đồ tĩnh 300 DPI tổng hợp thống kê Chow Test giữa các chỉ số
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


_CHOW_EVENT_LABELS = {
    "EVT_FED_RATE_HIKE_2022": "Fed tăng lãi suất (03/2022)",
    "EVT_VN_BOND_CRUNCH_2022": "Khủng hoảng trái phiếu (10/2022)",
    "EVT_COVID19_CRASH": "Covid-19 bùng phát (03/2020)",
}

_CHOW_INDICATOR_LABELS = {
    "USDVND": "USD/VND",
    "SP500": "S&P 500",
    "VN_RATE": "Lãi suất VN",
    "US10Y": "Lợi suất US10Y",
    "CPI": "CPI Mỹ",
    "FEDFUNDS": "Lãi suất Fed",
    "VNINDEX": "VN-Index",
    "OIL_WTI": "Dầu WTI",
    "DXY": "Chỉ số DXY",
    "VN_CPI": "CPI VN",
    "INDPRO": "SX Công nghiệp Mỹ",
}


def format_chow_event_label(event_key: str, event_date: object = None) -> str:
    """Chuyển mã sự kiện kỹ thuật sang tên tiếng Việt gọn gàng cho biểu đồ và bảng."""
    key = str(event_key or "").strip()
    if key in _CHOW_EVENT_LABELS:
        return _CHOW_EVENT_LABELS[key]
    dt_str = str(event_date)[:7] if event_date is not None else ""
    return f"{key} ({dt_str})" if dt_str else key


# [P4-CHOW-CHART] Biểu đồ cột ngang xếp hạng Chow Test (Gray + Accent Color)
def build_chow_test_bar_chart(
    df_chow: pd.DataFrame,
    dark_mode: bool = False,
    only_significant: bool = True,
    highlight_indicator: str = "USDVND",
    height: int = 380,
) -> go.Figure:
    """Vẽ biểu đồ cột ngang xếp hạng giảm dần theo thống kê F của Chow Test.

    Áp dụng chuẩn trục gốc 0, bảng màu xám kèm một màu cam nhấn an toàn mù màu CVD cho USD/VND
    và gắn nhãn trực tiếp giá trị F-Stat cùng p-value ở đầu mỗi thanh.
    """
    text_color = "#F1F5F9" if dark_mode else "#0F172A"
    sub_color = "#94A3B8" if dark_mode else "#475569"
    grid_color = "rgba(148, 163, 184, 0.16)" if dark_mode else "rgba(15, 23, 42, 0.08)"
    accent_orange = "#F97316" if dark_mode else "#EA580C"
    muted_gray = "#64748B" if dark_mode else "#94A3B8"

    if df_chow is None or df_chow.empty:
        fig = go.Figure()
        fig.update_layout(title="Không có dữ liệu kiểm định Chow Test.")
        return fig

    df_plot = df_chow.copy()
    if only_significant and "significant_05" in df_plot.columns:
        sig_df = df_plot[df_plot["significant_05"].astype(bool)]
        if not sig_df.empty:
            df_plot = sig_df

    # Sắp xếp tăng dần để thanh F-Stat lớn nhất nằm ở TRÊN CÙNG trong biểu đồ cột ngang Plotly
    df_plot = df_plot.sort_values("f_stat", ascending=True).reset_index(drop=True)

    y_labels = []
    bar_colors = []
    bar_texts = []
    text_colors = []
    hover_texts = []

    hi_key = highlight_indicator.upper().strip()
    for _, row in df_plot.iterrows():
        ind_key = str(row["indicator_key"]).upper().strip()
        ind_label = _CHOW_INDICATOR_LABELS.get(ind_key, ind_key)
        evt_label = format_chow_event_label(row.get("event_key", ""), row.get("event_date"))
        f_val = float(row["f_stat"])
        p_val = float(row["p_value"])
        p_txt = "p < 0.001" if p_val < 0.001 else f"p = {p_val:.4f}"
        is_hi = ind_key == hi_key

        lbl = f"<b>{ind_label}</b> · {evt_label}" if is_hi else f"{ind_label} · {evt_label}"
        y_labels.append(lbl)
        bar_colors.append(accent_orange if is_hi else muted_gray)
        bar_texts.append(f"<b>{f_val:.2f}</b> ({p_txt})" if is_hi else f"{f_val:.2f} ({p_txt})")
        text_colors.append(accent_orange if is_hi else sub_color)
        dt_clean = str(row.get("event_date", ""))[:10]
        hover_texts.append(
            f"<b>{ind_label}</b><br>Sự kiện: {evt_label}<br>Ngày gãy: {dt_clean}<br>"
            f"F-Statistic: <b>{f_val:.2f}</b><br>p-value: {p_txt}"
        )

    max_f = float(df_plot["f_stat"].max()) if not df_plot.empty else 10.0

    fig = go.Figure(
        go.Bar(
            x=df_plot["f_stat"].tolist(),
            y=y_labels,
            orientation="h",
            marker=dict(color=bar_colors, line=dict(width=0)),
            text=bar_texts,
            textposition="outside",
            textfont=dict(size=11, color=text_colors, family="system-ui, sans-serif"),
            cliponaxis=False,
            hovertext=hover_texts,
            hoverinfo="text",
            showlegend=False,
        )
    )

    fig.update_layout(
        title=dict(
            text="<b>Xếp Hạng Điểm Gãy Cấu Trúc Chow Test (F-Statistic, p < 0.05)</b>",
            font=dict(size=13, color=text_color, family="system-ui, sans-serif"),
            x=0.0,
            xanchor="left",
        ),
        height=max(height, 34 * len(df_plot) + 90),
        margin=dict(l=20, r=120, t=48, b=42),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=text_color, family="system-ui, sans-serif"),
        xaxis=dict(
            title=dict(text="Thống kê F (Chow Test — càng cao, điểm gãy càng dữ dội)", font=dict(size=11, color=sub_color)),
            rangemode="tozero",
            range=[0, max_f * 1.32],
            showgrid=True,
            gridcolor=grid_color,
            zeroline=True,
            zerolinecolor=sub_color,
            zerolinewidth=1,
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
