# ==============================================================================
# TỆP: src/03_stationarity/stationarity_visualization.py
# PHÂN HỆ: Phần 3 — Biến đổi & Chẩn đoán Tính dừng
# PHỤ TRÁCH: Vũ Hoàng Dương (202416175) | Nhóm 8 — IT5425
# VAI TRÒ: Dựng biểu đồ so sánh trước/sau biến đổi và Correlogram kèm dải Bartlett.
# ==============================================================================
"""Các biểu đồ Plotly tương tác phục vụ chẩn đoán tính dừng Phần 3."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parents[1]
DATA_ENGINEERING_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
for _path in (str(MODULE_DIR), str(DATA_ENGINEERING_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from data_loader import DataLoader  # noqa: E402
from data_transformation import calculate_acf_pacf, calculate_transformations  # noqa: E402


NAVY = "#102C57"
BLUE = "#0284C7"
TEAL = "#008F79"
AMBER = "#D97706"
RED = "#C84343"
MUTED = "#64748B"
GRID = "rgba(15, 23, 42, 0.09)"
BAND = "rgba(2, 132, 199, 0.12)"

TRANSFORM_LABELS = {
    "raw_value": "Giá trị gốc",
    "log_value": "Log của giá trị gốc",
    "diff_value": "Sai phân bậc 1",
    "log_diff_value": "Sai phân log (log return)",
    "diff2_value": "Sai phân bậc 2",
    "log_diff2_value": "Sai phân log bậc 2",
}
TRANSFORM_ORDER = {name: index for index, name in enumerate(TRANSFORM_LABELS)}


@dataclass
class StationarityDashboardData:
    """Gói dữ liệu đầu vào gồm chuỗi thời gian, bảng chẩn đoán và hệ số ACF/PACF."""

    series: pd.DataFrame
    diagnostics: pd.DataFrame
    acf_pacf: pd.DataFrame


def load_dashboard_data(db_path: str | Path | None = None) -> StationarityDashboardData:
    """Đọc dữ liệu bàn giao Phần 3 và quan sát bảng Fact thông qua DataLoader.

    Hàm kiểm tra tính đầy đủ của bảng, cột và độ mới của kết quả kiểm định trước khi trả về.
    """

    with DataLoader(db_path=db_path) as loader:
        if not loader.db_path.exists():
            raise FileNotFoundError(f"Không tìm thấy DuckDB: {loader.db_path}")

        tables = set(
            loader.query(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main';"
            )["table_name"]
        )
        required = {"dim_date", "dim_indicator", "fact_timeseries", "p3_stationarity_diagnostics"}
        if not required.issubset(tables):
            raise RuntimeError(
                "Thiếu dữ liệu Phần 3 trong DuckDB. "
                "Hãy chạy python src/03_stationarity/run_pipeline.py."
            )

        columns = set(
            loader.query(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'main' AND table_name = 'fact_timeseries';"
            )["column_name"]
        )
        if not {"raw_value", "stationary_value"}.issubset(columns):
            raise RuntimeError(
                "Bảng Fact chưa có cột stationary_value. "
                "Hãy chạy python src/03_stationarity/run_pipeline.py."
            )

        series = loader.query(
            """
            SELECT d.full_date AS date, f.indicator_key, i.indicator_name,
                   i.frequency, i.unit, f.raw_value, f.stationary_value
            FROM fact_timeseries AS f
            JOIN dim_date AS d ON d.date_key = f.date_key
            JOIN dim_indicator AS i ON i.indicator_key = f.indicator_key
            ORDER BY f.indicator_key, d.full_date;
            """
        )
        diagnostics = loader.query(
            """
            SELECT indicator_key, transform_name, sample_start, sample_end,
                   nobs, alpha, adf_statistic, adf_pvalue, adf_lags,
                   kpss_statistic, kpss_pvalue, kpss_lags,
                   stationarity_status, selected_for_p5, error_message
            FROM p3_stationarity_diagnostics
            ORDER BY indicator_key, transform_name;
            """
        )
        if "p3_acf_pacf" in tables:
            acf_pacf = loader.query(
                "SELECT * FROM p3_acf_pacf ORDER BY indicator_key, transform_name, lag;"
            )
        else:
            acf_pacf = pd.DataFrame()

    if series.empty or diagnostics.empty:
        raise RuntimeError(
            "Chưa có quan sát hoặc kết quả kiểm định Phần 3. "
            "Hãy chạy python src/03_stationarity/run_pipeline.py."
        )

    series["date"] = pd.to_datetime(series["date"])
    diagnostics["sample_end"] = pd.to_datetime(diagnostics["sample_end"])
    for indicator_key, group in series.groupby("indicator_key"):
        tested = diagnostics.loc[diagnostics["indicator_key"] == indicator_key]
        if tested.empty or group["date"].max() > tested["sample_end"].max():
            raise RuntimeError(
                f"Kết quả kiểm định của {indicator_key} đã cũ. "
                "Hãy chạy lại python src/03_stationarity/run_pipeline.py."
            )
        selected = tested.loc[tested["selected_for_p5"]]
        if not selected.empty:
            expected = int(selected.iloc[0]["nobs"])
            present = int(group["stationary_value"].notna().sum())
            if expected != present:
                raise RuntimeError(
                    f"Chuỗi I(0) của {indicator_key} chưa được ghi đầy đủ vào Fact. "
                    "Hãy chạy lại python src/03_stationarity/run_pipeline.py."
                )

    return StationarityDashboardData(series, diagnostics, acf_pacf)


def prepare_comparison_data(
    source: pd.DataFrame,
    indicator_key: str,
    transform_name: str,
    *,
    use_persisted_stationary: bool = False,
) -> pd.DataFrame:
    """Căn chỉnh chuỗi giá trị gốc và chuỗi sau biến đổi theo đúng ngày quan sát.

    Hỗ trợ dùng trực tiếp cột stationary_value đã lưu trong bảng Fact khi được yêu cầu.
    """

    group = source.loc[source["indicator_key"] == indicator_key].sort_values("date")
    if group.empty:
        raise ValueError(f"Không có dữ liệu cho {indicator_key}.")
    if group["date"].duplicated().any():
        raise ValueError(f"{indicator_key} có ngày quan sát trùng.")

    dates = pd.DatetimeIndex(pd.to_datetime(group["date"]))
    raw = pd.Series(pd.to_numeric(group["raw_value"], errors="coerce").to_numpy(), index=dates)
    candidates = calculate_transformations(raw)
    if transform_name not in candidates:
        raise ValueError(f"Phép biến đổi không hỗ trợ: {transform_name}")

    values = candidates[transform_name].to_numpy()
    if use_persisted_stationary:
        if "stationary_value" not in group:
            raise ValueError("Bảng Fact chưa có stationary_value.")
        values = pd.to_numeric(group["stationary_value"], errors="coerce").to_numpy()

    return pd.DataFrame(
        {"date": dates, "raw_value": raw.to_numpy(), "transformed_value": values}
    )


def prepare_correlogram_data(
    comparison: pd.DataFrame,
    saved: pd.DataFrame,
    indicator_key: str,
    transform_name: str,
    max_lags: int,
) -> pd.DataFrame:
    """Lấy hệ số ACF/PACF đã lưu nếu đầy đủ, ngược lại tính mới cho phép biến đổi hiện tại."""

    if max_lags < 1:
        raise ValueError("Số độ trễ phải lớn hơn hoặc bằng 1.")
    sample_size = int(pd.to_numeric(comparison["transformed_value"], errors="coerce").notna().sum())
    if not saved.empty:
        cached = saved.loc[
            (saved["indicator_key"] == indicator_key)
            & (saved["transform_name"] == transform_name)
        ]
        if (
            not cached.empty
            and int(cached["nobs"].iloc[0]) == sample_size
            and int(cached["lag"].max()) >= max_lags
        ):
            return cached.loc[cached["lag"] <= max_lags].sort_values("lag").reset_index(drop=True)

    return calculate_acf_pacf(comparison["transformed_value"], max_lags=max_lags)


def _base_layout(fig: go.Figure, title: str, height: int) -> None:
    """Áp dụng bố cục, phông chữ và lưới tọa độ chuẩn cho biểu đồ Plotly."""
    fig.update_layout(
        title={"text": f"<b>{title}</b>", "x": 0.02, "xanchor": "left"},
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "Arial, sans-serif", "color": NAVY, "size": 12},
        height=height,
        margin={"l": 64, "r": 28, "t": 78, "b": 55},
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.05, "x": 1, "xanchor": "right"},
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, showline=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False)


def build_before_after_chart(
    comparison: pd.DataFrame,
    indicator_key: str,
    transform_name: str,
    *,
    unit: str = "",
) -> go.Figure:
    """Dựng biểu đồ hai khung liên kết trục thời gian so sánh trước và sau biến đổi.

    Mỗi khung giữ nguyên đơn vị trục tung riêng và bổ sung đường tham chiếu 0 hoặc trung bình.
    """

    if comparison.empty:
        raise ValueError("Không có chuỗi để vẽ biểu đồ trước/sau.")
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.11,
        subplot_titles=("Trước biến đổi · raw_value", f"Sau biến đổi · {TRANSFORM_LABELS.get(transform_name, transform_name)}"),
    )
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=comparison["raw_value"],
            mode="lines",
            name="Giá trị gốc",
            line={"color": NAVY, "width": 1.6},
            hovertemplate="%{x|%d/%m/%Y}<br>Gốc: %{y:,.5f}<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=comparison["transformed_value"],
            mode="lines",
            name=TRANSFORM_LABELS.get(transform_name, transform_name),
            line={"color": TEAL if transform_name != "raw_value" else BLUE, "width": 1.45},
            hovertemplate="%{x|%d/%m/%Y}<br>Sau: %{y:,.6f}<extra></extra>",
        ),
        row=2,
        col=1,
    )
    if transform_name not in {"raw_value", "log_value"}:
        fig.add_hline(y=0, row=2, col=1, line={"color": AMBER, "dash": "dash", "width": 1.5})
    else:
        center = float(pd.to_numeric(comparison["transformed_value"], errors="coerce").mean())
        if np.isfinite(center):
            fig.add_hline(y=center, row=2, col=1, line={"color": AMBER, "dash": "dash", "width": 1.5})

    clean_unit = "Điểm" if str(unit or "").strip().lower() == "diem" else (unit or "Giá trị gốc")
    fig.update_yaxes(title_text=clean_unit, row=1, col=1)
    fig.update_yaxes(title_text=transform_name, row=2, col=1)
    fig.update_xaxes(title_text="Ngày quan sát", row=2, col=1)
    _base_layout(fig, f"{indicator_key} · Trước và sau biến đổi", height=680)
    return fig


def build_correlogram_chart(
    coefficients: pd.DataFrame,
    indicator_key: str,
    transform_name: str,
) -> go.Figure:
    """Dựng biểu đồ ACF/PACF kèm vùng mờ tham chiếu và hai đường giới hạn Bartlett."""

    required = {"lag", "nobs", "acf_value", "pacf_value", "bartlett_lower", "bartlett_upper"}
    if coefficients.empty or not required.issubset(coefficients.columns):
        raise ValueError("Không đủ dữ liệu ACF/PACF để vẽ.")
    displayed = coefficients.loc[coefficients["lag"] >= 1].sort_values("lag")
    if displayed.empty:
        raise ValueError("Cần ít nhất một độ trễ lớn hơn 0.")
    nobs = int(displayed["nobs"].iloc[0])
    lower = float(displayed["bartlett_lower"].iloc[0])
    upper = float(displayed["bartlett_upper"].iloc[0])

    fig = make_subplots(rows=1, cols=2, subplot_titles=("ACF", "PACF"), horizontal_spacing=0.10)
    for col, value_column in enumerate(("acf_value", "pacf_value"), start=1):
        values = pd.to_numeric(displayed[value_column], errors="coerce").to_numpy()
        colors = [AMBER if np.isfinite(value) and abs(value) > upper else NAVY for value in values]
        fig.add_trace(
            go.Bar(
                x=displayed["lag"],
                y=values,
                marker={"color": colors},
                width=0.58,
                name=value_column.upper(),
                showlegend=False,
                hovertemplate="Độ trễ %{x}<br>Hệ số %{y:.4f}<extra></extra>",
            ),
            row=1,
            col=col,
        )
        fig.add_hrect(y0=lower, y1=upper, fillcolor=BAND, line_width=0, row=1, col=col)
        fig.add_hline(y=lower, line={"color": BLUE, "dash": "dash", "width": 1}, row=1, col=col)
        fig.add_hline(y=upper, line={"color": BLUE, "dash": "dash", "width": 1}, row=1, col=col)
        fig.add_hline(y=0, line={"color": MUTED, "width": 1}, row=1, col=col)
        fig.update_xaxes(title_text="Độ trễ", dtick=1 if displayed["lag"].max() <= 20 else 5, row=1, col=col)
        fig.update_yaxes(title_text="Hệ số", range=[-1.05, 1.05], row=1, col=col)
    _base_layout(fig, f"{indicator_key} · ACF/PACF của {transform_name}", height=460)
    fig.add_annotation(
        text=f"T = {nobs:,} · Dải tham chiếu ±1.96/√T = ±{upper:.3f} · ẩn độ trễ 0",
        x=0.5, y=1.13, xref="paper", yref="paper", showarrow=False,
        font={"color": MUTED, "size": 12},
    )
    return fig


def _format_pvalue(value: object) -> str:
    """Định dạng p-value thành chuỗi hiển thị gọn trên ô heatmap."""
    if pd.isna(value):
        return "—"
    number = float(value)
    return "<0.0001" if number < 1e-4 else f"{number:.4f}"


def build_pvalue_heatmap(diagnostics: pd.DataFrame, *, alpha: float = 0.05) -> go.Figure:
    """Dựng ma trận nhiệt p-value cho cặp kiểm định ADF và KPSS.

    Mỗi ô hiển thị p-value thực tế và tô màu theo tiêu chí ngược chiều của hai giả thuyết H0.
    """

    if diagnostics.empty:
        raise ValueError("Không có kết quả ADF/KPSS để vẽ.")
    ordered = diagnostics.copy()
    ordered["_order"] = ordered["transform_name"].map(TRANSFORM_ORDER).fillna(99)
    ordered = ordered.sort_values(["indicator_key", "_order", "transform_name"])
    labels = [
        f"{row.indicator_key} · {row.transform_name}" + (" ★" if row.selected_for_p5 else "")
        for row in ordered.itertuples()
    ]
    z: list[list[int]] = []
    text: list[list[str]] = []
    hover: list[list[str]] = []
    for row in ordered.itertuples():
        values = (row.adf_pvalue, row.kpss_pvalue)
        passes = (
            pd.notna(values[0]) and float(values[0]) < alpha,
            pd.notna(values[1]) and float(values[1]) >= alpha,
        )
        z.append([0 if pd.isna(value) else (2 if passed else 1) for value, passed in zip(values, passes)])
        text.append([_format_pvalue(value) for value in values])
        hover.append([
            (
                f"{row.indicator_key} · {row.transform_name}<br>{test}: p = {_format_pvalue(value)}"
                f"<br>T = {row.nobs} · {('Đạt' if passed else 'Chưa đạt') if pd.notna(value) else 'Thiếu dữ liệu'}"
                f"<br>Kết luận chung: {row.stationarity_status}"
            )
            for test, value, passed in zip(("ADF", "KPSS"), values, passes)
        ])

    fig = go.Figure(
        go.Heatmap(
            x=[f"ADF · p < {alpha:g}", f"KPSS · p ≥ {alpha:g}"],
            y=labels,
            z=z,
            text=text,
            customdata=hover,
            texttemplate="%{text}",
            textfont={"size": 12, "color": NAVY},
            hovertemplate="%{customdata}<extra></extra>",
            zmin=0,
            zmax=2,
            colorscale=[
                [0.0, "#E2E8F0"], [0.2499, "#E2E8F0"],
                [0.25, "#FDBA74"], [0.7499, "#FDBA74"],
                [0.75, "#7DD3FC"], [1.0, "#7DD3FC"],
            ],
            xgap=4,
            ygap=3,
            colorbar={
                "title": "Tiêu chí",
                "tickvals": [0, 1, 2],
                "ticktext": ["Thiếu", "Chưa đạt", "Đạt"],
                "len": 0.65,
            },
        )
    )
    _base_layout(fig, "Ma trận p-value ADF / KPSS theo chỉ số và phép biến đổi", max(390, 35 * len(labels) + 145))
    fig.update_layout(hovermode="closest", margin={"l": 210, "r": 85, "t": 75, "b": 52})
    fig.update_xaxes(side="top", showgrid=False, tickfont={"size": 12})
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"size": 11})
    return fig


__all__ = [
    "StationarityDashboardData",
    "TRANSFORM_LABELS",
    "build_before_after_chart",
    "build_correlogram_chart",
    "build_pvalue_heatmap",
    "load_dashboard_data",
    "prepare_comparison_data",
    "prepare_correlogram_data",
]
