"""Sơ đồ Sankey dòng lan truyền rủi ro từ bảng phân rã phương sai fact_fevd của Phần 5.

Mỗi dải băng: tỷ lệ % phương sai sai số dự báo của biến đích (VN-Index, S&P 500) tại bước h
được giải thích bởi cú sốc của một biến nguồn. Phần do chính biến đích gây ra được giữ lại
thành nút "nội tại" để mỗi biến đích luôn cộng đủ 100%.

Lưu ý diễn giải: FEVD dùng phân rã Cholesky nên phụ thuộc thứ tự biến. Ở mô hình tháng,
Phần 5 cho thấy tỷ trọng S&P 500 trong FEVD của VN-Index giảm mạnh khi đảo thứ tự, vì vậy
con số đó là cận trên dưới giả định thị trường Mỹ đi trước.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from config_p7 import COLORS, NODE_GROUPS, SANKEY_HORIZON

DEFAULT_TARGETS = ("VNINDEX", "SP500")
ORDERING_NOTE = {
    "monthly_macro": "Mô hình tháng nhạy với thứ tự Cholesky: tỷ trọng S&P 500 là cận trên khi giả định thị trường Mỹ đi trước.",
    "daily_market": "Mô hình ngày vững với thứ tự Cholesky (Phần 5, mục kiểm tra độ nhạy).",
}


def own_label(key: str) -> str:
    return f"{key} (nội tại)"


def target_label(key: str) -> str:
    '''Tên nút đích tách khỏi nút nguồn cùng biến (SP500 vừa là nguồn của VN-Index vừa là đích)'''
    return f"Biến động {key}"


def sankey_links(fevd: pd.DataFrame, targets=DEFAULT_TARGETS, horizon: int = SANKEY_HORIZON) -> pd.DataFrame:
    '''Bảng liên kết source -> target với value = % phương sai tại bước horizon'''
    frame = fevd[(fevd["horizon"] == horizon) & (fevd["response_key"].isin(targets))]
    if frame.empty:
        raise ValueError(f"fact_fevd không có dữ liệu cho {list(targets)} tại h = {horizon}")
    links = pd.DataFrame({
        "source": [own_label(r) if s == r else s for s, r in zip(frame["shock_key"], frame["response_key"])],
        "source_key": frame["shock_key"].to_numpy(),
        "target": frame["response_key"].to_numpy(),
        "value": frame["variance_share"].to_numpy() * 100,
        "is_own": (frame["shock_key"] == frame["response_key"]).to_numpy(),
    })
    links["order"] = links["target"].map({t: i for i, t in enumerate(targets)})
    links = links.sort_values(["order", "is_own", "value"], ascending=[True, True, False])
    return links.drop(columns="order").reset_index(drop=True)


def _hex_to_rgba(color: str, alpha: float) -> str:
    color = color.lstrip("#")
    r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def _node_color(key: str) -> str:
    return COLORS["groups"].get(NODE_GROUPS.get(key, ""), COLORS["neutral"])


def build_sankey_figure(fevd: pd.DataFrame, model_key: str, targets=DEFAULT_TARGETS,
                        horizon: int = SANKEY_HORIZON, unit: str = "kỳ"):
    '''Plotly Sankey tương tác (dùng st.plotly_chart ở Phần 8 hoặc xuất HTML)'''
    import plotly.graph_objects as go

    links = sankey_links(fevd, targets, horizon)
    sources = list(dict.fromkeys(links.loc[~links["is_own"], "source"]))
    owns = list(dict.fromkeys(links.loc[links["is_own"], "source"]))
    target_labels = [target_label(t) for t in targets]
    labels = sources + owns + target_labels
    index = {label: i for i, label in enumerate(labels)}
    node_colors = ([_node_color(s) for s in sources] + [COLORS["neutral"]] * len(owns)
                   + [_node_color(t) for t in targets])

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        valueformat=".1f",
        valuesuffix="%",
        node=dict(label=labels, color=node_colors, pad=18, thickness=16, line=dict(width=0)),
        link=dict(
            source=[index[s] for s in links["source"]],
            target=[index[target_label(t)] for t in links["target"]],
            value=links["value"].tolist(),
            color=[_hex_to_rgba(COLORS["neutral"] if own else _node_color(key), 0.35)
                   for own, key in zip(links["is_own"], links["source_key"])],
            hovertemplate="%{source.label} → %{target.label}: %{value}<extra></extra>",
        ),
    ))
    fig.update_layout(
        title=dict(text=f"Nguồn gốc biến động dự báo sau {horizon} {unit} (FEVD)", x=0, font=dict(size=15)),
        font=dict(family="system-ui, sans-serif", size=12, color="#1b2b40"),
        margin=dict(l=10, r=10, t=50, b=40), height=420, paper_bgcolor="white",
        annotations=[dict(text=ORDERING_NOTE.get(model_key, ""), x=0, y=-0.1, xref="paper", yref="paper",
                          showarrow=False, xanchor="left", font=dict(size=11, color="#5a6779"))],
    )
    return fig


LABEL_GAP = 0.034  # khoảng cách tối thiểu giữa hai nhãn (đơn vị trục, ~1 dòng chữ cỡ 9 ở hình cao 5,4 inch)


def spread_labels(anchors: list[float], gap: float) -> list[float]:
    '''Giãn vị trí nhãn (xếp từ trên xuống) để hai nhãn liền nhau cách nhau ít nhất gap, lệch khỏi điểm neo ít nhất có thể'''
    order = sorted(range(len(anchors)), key=lambda i: -anchors[i])
    placed = [anchors[i] for i in order]
    for k in range(1, len(placed)):
        placed[k] = min(placed[k], placed[k - 1] - gap)
    # Kéo cả cụm lên nếu bị đẩy quá xa xuống dưới so với điểm neo cuối
    shift = (anchors[order[-1]] - placed[-1]) / 2 if placed else 0.0
    if shift > 0:
        placed = [y + shift for y in placed]
        for k in range(len(placed) - 2, -1, -1):
            placed[k] = max(placed[k], placed[k + 1] + gap)
    result = [0.0] * len(anchors)
    for i, y in zip(order, placed):
        result[i] = y
    return result


def plot_sankey_png(fevd: pd.DataFrame, model_key: str, targets=DEFAULT_TARGETS,
                    horizon: int = SANKEY_HORIZON, unit: str = "kỳ"):
    '''Bản tĩnh matplotlib (hai cột khối chồng và dải băng cong) để chèn LaTeX ở 300 DPI'''
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch, Rectangle
    from matplotlib.path import Path as MplPath

    links = sankey_links(fevd, targets, horizon)
    gap, width = 4.0, 0.06
    total = 100.0 * len(targets)
    scale = 1.0 / (total + gap * (len(targets) - 1))

    # Cột phải: mỗi biến đích một khối cao 100%
    right, cursor = {}, 1.0
    for target in targets:
        right[target] = cursor
        cursor -= (100 + gap) * scale
    # Cột trái: mỗi liên kết một khối, xếp theo thứ tự biến đích để dải băng không cắt nhau
    fig, ax = plt.subplots(figsize=(8, 5.4))
    left_cursor = 1.0
    used = {t: 0.0 for t in targets}
    labels = []
    for row in links.itertuples(index=False):
        h = row.value * scale
        color = COLORS["neutral"] if row.is_own else _node_color(row.source_key)
        y0_left, y1_left = left_cursor - h, left_cursor
        y1_right = right[row.target] - used[row.target]
        y0_right = y1_right - h
        used[row.target] += h
        ax.add_patch(Rectangle((0, y0_left), width, h, color=color, lw=0))
        verts = [(width, y1_left), (0.5, y1_left), (0.5, y1_right), (1 - width, y1_right),
                 (1 - width, y0_right), (0.5, y0_right), (0.5, y0_left), (width, y0_left), (width, y1_left)]
        codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                 MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=color, alpha=0.35, lw=0))
        labels.append(((y0_left + y1_left) / 2, f"{row.source}  {row.value:.1f}%"))
        left_cursor -= h + (gap * scale * 0.25)
    for (anchor, text), y in zip(labels, spread_labels([a for a, _ in labels], LABEL_GAP)):
        ax.text(-0.03, y, text, ha="right", va="center", fontsize=9)
        if abs(y - anchor) > 1e-6:
            ax.plot([-0.028, -0.004], [y, anchor], color="#8C8C8C", linewidth=0.6)
    for target in targets:
        top = right[target]
        ax.add_patch(Rectangle((1 - width, top - 100 * scale), width, 100 * scale, color=_node_color(target), lw=0))
        ax.text(1.01, top - 50 * scale, target_label(target), ha="left", va="center", fontsize=11, fontweight="bold")
    ax.set_xlim(-0.46, 1.32)
    ax.set_ylim(min(left_cursor, cursor) - 0.02, 1.02)
    ax.axis("off")
    ax.set_title(f"Nguồn gốc biến động dự báo sau {horizon} {unit} (FEVD, %)", loc="left", fontsize=12)
    note = ORDERING_NOTE.get(model_key, "")
    if note:
        fig.text(0.02, 0.01, note, fontsize=8.5, color="#5a6779")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    return fig


def dominant_external_source(fevd: pd.DataFrame, target: str = "VNINDEX", horizon: int = SANKEY_HORIZON) -> tuple[str, float]:
    '''Nguồn cú sốc bên ngoài lớn nhất của target tại bước horizon (tên, %) — dùng cho câu kể chuyện'''
    links = sankey_links(fevd, (target,), horizon)
    external = links[~links["is_own"]]
    top = external.loc[external["value"].idxmax()]
    return str(top["source_key"]), float(np.round(top["value"], 1))
