# sankey_diagram.py - So do Dong chay Lan truyen Rui ro FEVD Sankey Diagram
# Phan 7: Truc quan hoa Mo phong Kich ban Chinh sach (What-if Engine) & Mang luoi Rui ro Lan truyen
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nguyen ly thi giac: Edward Tufte (Data-to-Ink), Claus Wilke

import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List, Tuple
import pandas as pd
import numpy as np
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
if str(P07_DIR) not in sys.path:
    sys.path.insert(0, str(P07_DIR))

try:
    from constants import (
        SANKEY_COLORS,
        VARIABLE_LABELS,
        VARIABLE_CATEGORIES,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        get_tufte_layout,
    )
except ImportError:
    from .constants import (
        SANKEY_COLORS,
        VARIABLE_LABELS,
        VARIABLE_CATEGORIES,
        COLOR_TEXT,
        COLOR_SUBTEXT,
        COLOR_BG,
        get_tufte_layout,
    )


# ------------------------------------------------------------------------------
# 1. TIEN XU LY VA CHUAN HOA DU LIEU FEVD CHO SO DO SANKEY
# ------------------------------------------------------------------------------
def prepare_sankey_data(
    df_fevd: pd.DataFrame,
    horizon: int = 12,
    target_vars: Optional[List[str]] = None,
    min_share: float = 0.02,
    **kwargs,
) -> Dict[str, Any]:
    """
    Chuan hoa ma tran ty le phan ra phuong sai sai so du bao (FEVD) thanh cau truc
    Nodes va Links cho Plotly go.Sankey.
    """
    if "min_variance_share" in kwargs:
        min_share = kwargs["min_variance_share"]
    if "threshold" in kwargs:
        min_share = kwargs["threshold"]

    if target_vars is None:
        target_vars = ["VNINDEX", "SP500", "USDVND"]

    sub_fevd = df_fevd[df_fevd["horizon"] == int(horizon)].copy()
    if sub_fevd.empty:
        # Lay horizon gan nhat neu khong co dung 12
        avail_h = df_fevd["horizon"].unique()
        if len(avail_h) > 0:
            closest_h = min(avail_h, key=lambda x: abs(x - horizon))
            sub_fevd = df_fevd[df_fevd["horizon"] == closest_h].copy()

    # Loc cac bien dich duoc quan tam
    sub_fevd = sub_fevd[sub_fevd["target"].isin(target_vars)]

    # Loc cac dong gop lon hon nguong min_share
    sub_fevd = sub_fevd[sub_fevd["variance_share"] >= float(min_share)].copy()

    if sub_fevd.empty:
        return {
            "node_labels": [],
            "node_colors": [],
            "link_sources": [],
            "link_targets": [],
            "link_values": [],
            "link_colors": [],
        }

    sources = sorted(list(sub_fevd["source"].unique()))
    targets = sorted(list(sub_fevd["target"].unique()))

    # Danh sach nut: Nguon (Ben trai) tiep theo la Dich (Ben phai)
    # Nut dich tach rieng voi nut nguon: mot bien vua la nguon vua la dich (VNINDEX) khong tao vong lap
    source_to_idx = {name: i for i, name in enumerate(sources)}
    target_to_idx = {name: len(sources) + i for i, name in enumerate(targets)}

    # Mau sac va Nhan hien thi cho tung nut
    node_labels = [f"<b>{VARIABLE_LABELS.get(n, n)}</b> ({n})" for n in sources]
    node_labels += [f"<b>Biến động {VARIABLE_LABELS.get(n, n)}</b>" for n in targets]
    node_colors = [SANKEY_COLORS.get(n, "#64748B") for n in sources + targets]

    link_sources = []
    link_targets = []
    link_values = []
    link_colors = []
    link_hover_texts = []

    for _, row in sub_fevd.iterrows():
        src = str(row["source"])
        tgt = str(row["target"])
        val_pct = float(row["variance_share"]) * 100.0  # Quy doi ra phan tram

        link_sources.append(source_to_idx[src])
        link_targets.append(target_to_idx[tgt])
        link_values.append(round(val_pct, 2))

        # Mau dải bang: lay mau nguon va lam trong suot (opacity ~ 0.35)
        hex_c = SANKEY_COLORS.get(src, "#64748B")
        # Chuyen hex sang rgba
        try:
            h = hex_c.lstrip("#")
            r, g, b = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
            rgba_c = f"rgba({r}, {g}, {b}, 0.38)"
        except Exception:
            rgba_c = "rgba(100, 116, 139, 0.35)"

        link_colors.append(rgba_c)
        link_hover_texts.append(
            f"<b>{src} ➔ {tgt}</b><br>"
            f"Đóng góp: <b>{val_pct:.1f}%</b> phương sai sai số<br>"
            f"Kỳ hạn: h = {horizon} tháng"
        )

    return {
        "node_labels": node_labels,
        "node_colors": node_colors,
        "link_sources": link_sources,
        "link_targets": link_targets,
        "link_values": link_values,
        "link_colors": link_colors,
        "link_hover_texts": link_hover_texts,
        "raw_df": sub_fevd,
    }


# ------------------------------------------------------------------------------
# 2. XAY DUNG PLOTLY SANKEY DIAGRAM
# ------------------------------------------------------------------------------
def build_fevd_sankey_chart(
    df_fevd: pd.DataFrame,
    horizon: int = 12,
    target_vars: Optional[List[str]] = None,
    min_share: float = 0.02,
    height: int = 540,
    **kwargs,
) -> go.Figure:
    """
    Dung bieu do Sankey Plotly tuong tac the hien luong lan truyen rui ro FEVD.
    """
    if "min_variance_share" in kwargs:
        min_share = kwargs["min_variance_share"]
    if "threshold" in kwargs:
        min_share = kwargs["threshold"]

    sankey_data = prepare_sankey_data(
        df_fevd=df_fevd,
        horizon=horizon,
        target_vars=target_vars,
        min_share=min_share,
    )

    if not sankey_data["node_labels"]:
        fig = go.Figure()
        fig.update_layout(title="Không có dữ liệu phân rã phương sai phù hợp.")
        return fig

    fig = go.Figure(
        data=[
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=18,
                    thickness=24,
                    line=dict(color="rgba(0,0,0,0.25)", width=1),
                    label=sankey_data["node_labels"],
                    color=sankey_data["node_colors"],
                    hovertemplate="<b>%{label}</b><br>Tổng luồng: %{value:.1f}%<extra></extra>",
                ),
                link=dict(
                    source=sankey_data["link_sources"],
                    target=sankey_data["link_targets"],
                    value=sankey_data["link_values"],
                    color=sankey_data["link_colors"],
                    customdata=sankey_data["link_hover_texts"],
                    hovertemplate="%{customdata}<extra></extra>",
                ),
            )
        ]
    )

    base_layout = get_tufte_layout(
        title=f"<b>Dòng lan truyền rủi ro: phân rã phương sai sai số dự báo (FEVD) ở kỳ hạn {horizon} tháng</b>",
        height=height,
    )
    fig.update_layout(**base_layout)
    fig.update_layout(
        margin=dict(l=40, r=40, t=70, b=40),
        font=dict(family="system-ui, sans-serif", size=12, color=COLOR_TEXT),
    )
    return fig
