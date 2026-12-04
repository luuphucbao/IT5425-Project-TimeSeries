# ==============================================================================
# TỆP: src/07_scenario_sim_viz/sankey_diagram.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Dựng biểu đồ Sankey minh họa dòng chảy phương sai rủi ro FEVD.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P7-SANKEY-FEVD] Biểu đồ Sankey dòng chảy phương sai rủi ro FEVD
# ==============================================================================
# sankey_diagram.py - Sơ đồ Dòng chảy Lan truyền Rủi ro FEVD Sankey Diagram
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Edward Tufte (Data-to-Ink), Claus Wilke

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
# 1. TIỀN XỬ LÝ VÀ CHUẨN HÓA DỮ LIỆU FEVD CHO SƠ ĐỒ SANKEY
# ------------------------------------------------------------------------------
def prepare_sankey_data(
    df_fevd: pd.DataFrame,
    horizon: int = 12,
    target_vars: Optional[List[str]] = None,
    min_share: float = 0.02,
    **kwargs,
) -> Dict[str, Any]:
    """
    Chuẩn hóa ma trận tỷ lệ phân rã phương sai sai số dự báo (FEVD) thành cấu trúc
    Nodes và Links cho Plotly go.Sankey.
    """
    if "min_variance_share" in kwargs:
        min_share = kwargs["min_variance_share"]
    if "threshold" in kwargs:
        min_share = kwargs["threshold"]

    if target_vars is None:
        target_vars = ["VNINDEX", "SP500", "USDVND"]

    sub_fevd = df_fevd[df_fevd["horizon"] == int(horizon)].copy()
    if sub_fevd.empty:
        # Lấy horizon gần nhất nếu không có đúng 12
        avail_h = df_fevd["horizon"].unique()
        if len(avail_h) > 0:
            closest_h = min(avail_h, key=lambda x: abs(x - horizon))
            sub_fevd = df_fevd[df_fevd["horizon"] == closest_h].copy()

    # Lọc các biến đích được quan tâm
    sub_fevd = sub_fevd[sub_fevd["target"].isin(target_vars)]

    # Lọc các đóng góp lớn hơn ngưỡng min_share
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

    # Danh sách nút: Nguồn (Bên trái) tiếp theo là Đích (Bên phải)
    # Nút đích tách riêng với nút nguồn: một biến vừa là nguồn vừa là đích (VNINDEX) không tạo vòng lặp
    source_to_idx = {name: i for i, name in enumerate(sources)}
    target_to_idx = {name: len(sources) + i for i, name in enumerate(targets)}

    # Màu sắc và Nhãn hiển thị cho từng nút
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
        val_pct = float(row["variance_share"]) * 100.0  # Quy đổi ra phần trăm

        link_sources.append(source_to_idx[src])
        link_targets.append(target_to_idx[tgt])
        link_values.append(round(val_pct, 2))

        # Màu dải băng: lấy màu nguồn và làm trong suốt (opacity ~ 0.35)
        hex_c = SANKEY_COLORS.get(src, "#64748B")
        # Chuyển mã màu hex sang rgba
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
# 2. XÂY DỰNG PLOTLY SANKEY DIAGRAM
# ------------------------------------------------------------------------------
# [P7-SANKEY-FEVD] Biểu đồ Sankey dòng chảy phương sai rủi ro FEVD
def build_fevd_sankey_chart(
    df_fevd: pd.DataFrame,
    horizon: int = 12,
    target_vars: Optional[List[str]] = None,
    min_share: float = 0.02,
    height: int = 540,
    **kwargs,
) -> go.Figure:
    """Dựng biểu đồ Sankey Plotly tương tác thể hiện luồng lan truyền rủi ro FEVD."""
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
