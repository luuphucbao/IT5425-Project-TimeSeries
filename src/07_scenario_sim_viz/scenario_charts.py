"""Biểu đồ kịch bản What-if: Fan Chart động, tác động lũy kế và so sánh nhiều kịch bản.

Mỗi biểu đồ có hai bản: Plotly (tương tác, cho Streamlit) và matplotlib (PNG 300 DPI cho LaTeX).
Nguyên lý: Tufte (lưới mờ, gán nhãn trực tiếp giá trị cuối thay cho chú giải), Wilke (màu định
danh cho kịch bản, dải tin cậy đậm dần vào tâm), Few (một thông điệp chính mỗi hình).
"""

from __future__ import annotations
import pandas as pd
from config_p7 import COLORS, FAN_CI_LEVELS

GRID = "rgba(27,43,64,0.12)"
INK = "#1b2b40"
MUTED = "#5a6779"
ACCENT = "#B2182B"


def _layout(fig, title: str, x_title: str, y_title: str, height: int = 380):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=15)),
        font=dict(family="system-ui, sans-serif", size=12, color=INK),
        paper_bgcolor="white", plot_bgcolor="white", height=height, showlegend=False,
        margin=dict(l=10, r=90, t=50, b=40), hovermode="x unified",
    )
    fig.update_xaxes(title=x_title, gridcolor=GRID, zeroline=False, dtick=1)
    fig.update_yaxes(title=y_title, gridcolor=GRID, zerolinecolor=MUTED, zerolinewidth=1)
    return fig


def fan_chart_figure(fan: pd.DataFrame, indicator_key: str, unit: str = "kỳ", scale: float = 100.0):
    '''Fan Chart động: dải 95%/80% của kịch bản, đường cơ sở nét đứt, đường kịch bản đậm (đơn vị % log return)'''
    import plotly.graph_objects as go

    x = fan["horizon"].tolist()
    fig = go.Figure()
    for level, opacity in zip(sorted(FAN_CI_LEVELS, reverse=True), (0.15, 0.30)):
        pct = round(level * 100)
        upper, lower = (fan[f"upper_{pct}"] * scale).tolist(), (fan[f"lower_{pct}"] * scale).tolist()
        fig.add_trace(go.Scatter(x=x + x[::-1], y=upper + lower[::-1], fill="toself", line=dict(width=0),
                                 fillcolor=f"rgba(178,24,43,{opacity})", hoverinfo="skip", name=f"Dải {pct}%"))
    fig.add_trace(go.Scatter(x=x, y=(fan["baseline"] * scale).tolist(), mode="lines", name="Cơ sở",
                             line=dict(color=MUTED, dash="dash", width=1.5)))
    fig.add_trace(go.Scatter(x=x, y=(fan["scenario"] * scale).tolist(), mode="lines+markers", name="Kịch bản",
                             line=dict(color=ACCENT, width=2.5), marker=dict(size=5)))
    last = fan.iloc[-1]
    fig.add_annotation(x=x[-1], y=last["scenario"] * scale, text=f"Kịch bản {last['scenario'] * scale:+.2f}%",
                       xanchor="left", showarrow=False, font=dict(color=ACCENT))
    fig.add_annotation(x=x[-1], y=last["baseline"] * scale, text="Cơ sở", xanchor="left", yshift=-12,
                       showarrow=False, font=dict(color=MUTED))
    return _layout(fig, f"Dự báo lợi suất {indicator_key} theo kịch bản (dải 80% và 95%)",
                   f"Bước dự báo ({unit})", "Lợi suất mỗi kỳ (%)")


def cumulative_impact_figure(result: pd.DataFrame, indicator_key: str, unit: str = "kỳ"):
    '''Tác động lũy kế của cú sốc lên mức giá indicator_key (%): cột phản ứng từng kỳ, đường lũy kế'''
    import plotly.graph_objects as go

    data = result[result["indicator_key"] == indicator_key].sort_values("horizon")
    x = data["horizon"].tolist()
    per_period = (data["response"] * 100).tolist()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=per_period, name="Từng kỳ",
                         marker_color=[COLORS["positive"] if v >= 0 else COLORS["negative"] for v in per_period],
                         opacity=0.45))
    fig.add_trace(go.Scatter(x=x, y=data["cumulative_pct"].tolist(), mode="lines+markers", name="Lũy kế",
                             line=dict(color=INK, width=2.5), marker=dict(size=5)))
    final = data["cumulative_pct"].iloc[-1]
    fig.add_annotation(x=x[-1], y=final, text=f"Lũy kế {final:+.2f}%", xanchor="left", showarrow=False,
                       font=dict(color=INK))
    return _layout(fig, f"Tác động của cú sốc lên {indicator_key}", f"Kỳ sau cú sốc ({unit})", "%")


def comparator_figure(table: pd.DataFrame, indicator_key: str, unit: str = "kỳ"):
    '''So sánh tác động lũy kế của nhiều kịch bản, gán nhãn trực tiếp ở cuối mỗi đường'''
    import plotly.graph_objects as go

    fig = go.Figure()
    for key, group in table.groupby("scenario", sort=False):
        group = group.sort_values("horizon")
        color = COLORS["scenarios"].get(key, MUTED)
        fig.add_trace(go.Scatter(x=group["horizon"], y=group["cumulative_pct"], mode="lines", name=group["label"].iloc[0],
                                 line=dict(color=color, width=1.5 if key == "baseline" else 2.5,
                                           dash="dash" if key == "baseline" else "solid")))
        final = group["cumulative_pct"].iloc[-1]
        fig.add_annotation(x=group["horizon"].iloc[-1], y=final, text=f"{group['label'].iloc[0]} {final:+.1f}%",
                           xanchor="left", showarrow=False, font=dict(color=color))
    return _layout(fig, f"So sánh kịch bản: tác động lũy kế lên {indicator_key}", f"Kỳ sau cú sốc ({unit})", "%",
                   height=420)


# Bản PNG cho báo cáo

def _mpl_axes(title: str, x_title: str, y_title: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.grid(True, color=INK, alpha=0.15, linewidth=0.6)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_title(title, loc="left", fontsize=12)
    ax.set_xlabel(x_title)
    ax.set_ylabel(y_title)
    return fig, ax


def _horizon_ticks(ax, horizons) -> None:
    '''Chỉ đánh vạch trục hoành trong khoảng có dữ liệu (phần lề phải dành cho nhãn trực tiếp)'''
    low, high = int(horizons.min()), int(horizons.max())
    step = 2 if high - low > 8 else 1
    ax.set_xticks(range(low, high + 1, step))


def comparator_png(table: pd.DataFrame, indicator_key: str, unit: str = "kỳ"):
    fig, ax = _mpl_axes(f"So sánh kịch bản: tác động lũy kế lên {indicator_key}", f"Kỳ sau cú sốc ({unit})", "%")
    for key, group in table.groupby("scenario", sort=False):
        group = group.sort_values("horizon")
        color = COLORS["scenarios"].get(key, MUTED)
        ax.plot(group["horizon"], group["cumulative_pct"], color=color, linewidth=1.4 if key == "baseline" else 2.4,
                linestyle="--" if key == "baseline" else "-")
        final = group["cumulative_pct"].iloc[-1]
        ax.annotate(f"{group['label'].iloc[0]} {final:+.1f}%", (group["horizon"].iloc[-1], final),
                    xytext=(6, 7 if key == "baseline" else 0), textcoords="offset points", va="center",
                    color=color, fontsize=9)
    ax.set_xlim(right=table["horizon"].max() * 1.35)
    _horizon_ticks(ax, table["horizon"])
    fig.tight_layout()
    return fig


def cumulative_impact_png(result: pd.DataFrame, indicator_key: str, unit: str = "kỳ", title: str | None = None):
    data = result[result["indicator_key"] == indicator_key].sort_values("horizon")
    fig, ax = _mpl_axes(title or f"Tác động của cú sốc lên {indicator_key}", f"Kỳ sau cú sốc ({unit})", "%")
    per_period = data["response"] * 100
    ax.bar(data["horizon"], per_period, color=[COLORS["positive"] if v >= 0 else COLORS["negative"] for v in per_period],
           alpha=0.45, width=0.7)
    ax.plot(data["horizon"], data["cumulative_pct"], color=INK, linewidth=2.4, marker="o", markersize=3)
    final = data["cumulative_pct"].iloc[-1]
    ax.annotate(f"Lũy kế {final:+.2f}%", (data["horizon"].iloc[-1], final), xytext=(6, 0), textcoords="offset points",
                va="center", color=INK, fontsize=9)
    ax.set_xlim(right=data["horizon"].max() * 1.25)
    _horizon_ticks(ax, data["horizon"])
    fig.tight_layout()
    return fig


def fan_chart_png(fan: pd.DataFrame, indicator_key: str, unit: str = "kỳ", scale: float = 100.0, title: str | None = None):
    fig, ax = _mpl_axes(title or f"Dự báo lợi suất {indicator_key} theo kịch bản (dải 80% và 95%)",
                        f"Bước dự báo ({unit})", "Lợi suất mỗi kỳ (%)")
    x = fan["horizon"]
    for level, alpha in zip(sorted(FAN_CI_LEVELS, reverse=True), (0.15, 0.30)):
        pct = round(level * 100)
        ax.fill_between(x, fan[f"lower_{pct}"] * scale, fan[f"upper_{pct}"] * scale, color=ACCENT, alpha=alpha, lw=0)
    ax.plot(x, fan["baseline"] * scale, color=MUTED, linestyle="--", linewidth=1.4)
    ax.plot(x, fan["scenario"] * scale, color=ACCENT, linewidth=2.4, marker="o", markersize=3)
    last = fan.iloc[-1]
    ax.annotate(f"Kịch bản {last['scenario'] * scale:+.2f}%", (x.iloc[-1], last["scenario"] * scale), xytext=(6, 0),
                textcoords="offset points", va="center", color=ACCENT, fontsize=9)
    ax.annotate("Cơ sở", (x.iloc[-1], last["baseline"] * scale), xytext=(6, -10), textcoords="offset points",
                va="center", color=MUTED, fontsize=9)
    ax.set_xlim(right=x.max() * 1.25)
    _horizon_ticks(ax, x)
    fig.tight_layout()
    return fig
