# network_graph.py - Do thi Mang luoi Tuong tac PyVis & NetworkX Lan truyen Rui ro
# Phan 7: Truc quan hoa Mo phong Kich ban Chinh sach (What-if Engine) & Mang luoi Rui ro Lan truyen
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nguyen ly thi giac: Chuong 7 IT5425 (Graph/Network Visualization), Edward Tufte

import re
import sys
from pathlib import Path
from typing import Optional, Union, Dict, Any, List, Tuple
import pandas as pd
import numpy as np
import networkx as nx
import pyvis.network as pvnet
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P07_DIR = PROJECT_ROOT / "src" / "07_scenario_sim_viz"
if str(P07_DIR) not in sys.path:
    sys.path.insert(0, str(P07_DIR))

try:
    from constants import (
        COLOR_MARKET_NODE,
        COLOR_MACRO_NODE,
        COLOR_EDGE_POSITIVE,
        COLOR_EDGE_NEGATIVE,
        COLOR_EDGE_NEUTRAL,
        VARIABLE_LABELS,
        VARIABLE_CATEGORIES,
        SYSTEM_VARIABLES_11,
    )
except ImportError:
    from .constants import (
        COLOR_MARKET_NODE,
        COLOR_MACRO_NODE,
        COLOR_EDGE_POSITIVE,
        COLOR_EDGE_NEGATIVE,
        COLOR_EDGE_NEUTRAL,
        VARIABLE_LABELS,
        VARIABLE_CATEGORIES,
        SYSTEM_VARIABLES_11,
    )


# ------------------------------------------------------------------------------
# 1. XAY DUNG NETWORKX DIGRAPH & TINH TOAN HE SO TRUNG TAM (CENTRALITY)
# ------------------------------------------------------------------------------
def build_networkx_graph(
    df_granger: pd.DataFrame,
    p_threshold: float = 0.05,
    df_irf: Optional[pd.DataFrame] = None,
    **kwargs,
) -> nx.DiGraph:
    """
    Chuyen doi ma tran quan he nhan qua Granger sang do thi co huong networkx.DiGraph.
    
    Parameters
    ----------
    df_granger : pd.DataFrame
        DataFrame chua cac cot: source, target, f_stat, p_value.
    p_threshold : float
        Nguong loc y nghia thong ke p-value (mac dinh 0.05).
    df_irf : pd.DataFrame, optional
        DataFrame xung luc IRF de xac dinh chieu tac dong (+/-).

    Returns
    -------
    nx.DiGraph
        Do thi co huong voi day du thuoc tinh nut va canh.
    """
    G = nx.DiGraph()
    if "p_value_threshold" in kwargs:
        p_threshold = kwargs["p_value_threshold"]
    if "p_val_thresh" in kwargs:
        p_threshold = kwargs["p_val_thresh"]

    # 1. Them tat ca 11 nut he thong
    for var in SYSTEM_VARIABLES_11:
        cat = VARIABLE_CATEGORIES.get(var, "Market")
        color = COLOR_MACRO_NODE if cat == "Macro" else COLOR_MARKET_NODE
        label = VARIABLE_LABELS.get(var, var)
        G.add_node(
            var,
            label=label,
            short_name=var,
            category=cat,
            color=color,
        )

    # 2. Xay dung tu dien dau xung luc IRF (neu co)
    irf_sign_map = {}
    if df_irf is not None and not df_irf.empty:
        # Lay xung luc o buoc h=1 hoac h=2
        sub_irf = df_irf[df_irf["horizon"].isin([1, 2])]
        for _, row in sub_irf.iterrows():
            src = str(row.get("impulse_var", ""))
            tgt = str(row.get("response_var", ""))
            val = float(row.get("irf_value", 0.0))
            if (src, tgt) not in irf_sign_map:
                irf_sign_map[(src, tgt)] = val

    # 3. Them cac canh thoa man nguong p-value (chong Hairball)
    if not df_granger.empty:
        filtered_edges = df_granger[df_granger["p_value"] <= p_threshold].copy()
        for _, row in filtered_edges.iterrows():
            src = str(row["source"])
            tgt = str(row["target"])
            if src not in G or tgt not in G or src == tgt:
                continue

            f_stat = float(row.get("f_stat", 1.0))
            p_val = float(row.get("p_value", 0.05))

            # Xac dinh mau canh theo chieu tac dong IRF
            irf_val = irf_sign_map.get((src, tgt), None)
            if irf_val is not None:
                edge_color = COLOR_EDGE_POSITIVE if irf_val >= 0 else COLOR_EDGE_NEGATIVE
                impact_type = "Cùng chiều (+)" if irf_val >= 0 else "Nghịch đảo (-)"
            else:
                edge_color = COLOR_EDGE_NEUTRAL
                impact_type = "Không xác định"

            # Do day net canh ti le thuan voi F-stat va ti le nghich voi p-value
            weight = float(np.clip(1.0 + np.log1p(f_stat) * 0.8, 1.0, 6.0))

            G.add_edge(
                src,
                tgt,
                f_stat=f_stat,
                p_value=p_val,
                weight=weight,
                color=edge_color,
                impact_type=impact_type,
                title=f"{src} ➔ {tgt} (F={f_stat:.2f}, p={p_val:.4f})",
            )

    # 4. Tinh toan he so trung tam (Centrality)
    out_degrees = dict(G.out_degree())
    in_degrees = dict(G.in_degree())
    try:
        betweenness = nx.betweenness_centrality(G, weight="weight")
    except Exception:
        betweenness = {n: 0.0 for n in G.nodes()}

    max_out = max(out_degrees.values()) if out_degrees and max(out_degrees.values()) > 0 else 1

    for node in G.nodes():
        out_d = out_degrees.get(node, 0)
        in_d = in_degrees.get(node, 0)
        bw = betweenness.get(node, 0.0)

        # Kich thuoc nut ti le thuan voi muc do phat tan rui ro (Out-degree)
        size = 18 + int(22 * (out_d / max_out))

        G.nodes[node]["out_degree"] = out_d
        G.nodes[node]["in_degree"] = in_d
        G.nodes[node]["betweenness"] = round(bw, 4)
        G.nodes[node]["size"] = size
        G.nodes[node]["title"] = (
            f"<b>{VARIABLE_LABELS.get(node, node)} ({node})</b><br>"
            f"Phân loại: {G.nodes[node]['category']}<br>"
            f"Phát tán rủi ro (Out-degree): {out_d}<br>"
            f"Hấp thụ rủi ro (In-degree): {in_d}<br>"
            f"Độ trung gian (Betweenness): {bw:.3f}"
        )

    return G


# ------------------------------------------------------------------------------
# 2. XAY DUNG DO THI PYVIS INTERACTIVE VA SINH HTML TRONG RAM (ZERO DISK I/O)
# ------------------------------------------------------------------------------
# Streamlit dung do thi trong tab con dang an (khung rong 0): can lai khi tab duoc mo
FIT_ON_RESIZE_JS = """
<script>
(function () {
  network.once("stabilizationIterationsDone", function () { network.fit({ animation: false }); });
  if (window.ResizeObserver) {
    new ResizeObserver(function () { network.redraw(); network.fit({ animation: false }); })
      .observe(document.getElementById("mynetwork"));
  }
})();
</script>
"""


def build_pyvis_network_html(
    df_granger: pd.DataFrame,
    df_irf: Optional[pd.DataFrame] = None,
    p_threshold: float = 0.05,
    height: str = "560px",
    width: str = "100%",
    bgcolor: str = "#FFFFFF",
    font_color: str = "#1E293B",
    physics: bool = True,
    **kwargs,
) -> str:
    """
    Sinh ma HTML tuong tac cua do thi mang luoi PyVis truc tiep trong RAM qua net.generate_html().
    Tuyet doi khong ghi file tam ra dia cung, toi uu hoa toc do phan hoi tren Streamlit.
    """
    if "p_value_threshold" in kwargs:
        p_threshold = kwargs["p_value_threshold"]
    if "p_val_thresh" in kwargs:
        p_threshold = kwargs["p_val_thresh"]
    if "physics_enabled" in kwargs:
        physics = kwargs["physics_enabled"]
    if "theme" in kwargs:
        theme = kwargs["theme"]
        if theme == "dark":
            bgcolor = "#0e1117"
            font_color = "#f8fafc"
        else:
            bgcolor = "#ffffff"
            font_color = "#1e293b"

    G = build_networkx_graph(df_granger=df_granger, p_threshold=p_threshold, df_irf=df_irf)

    # Khoi tao PyVis Network
    net = pvnet.Network(
        height=height,
        width=width,
        directed=True,
        bgcolor=bgcolor,
        font_color=font_color,
        cdn_resources="in_line",
    )

    # Cau hinh thuat toan Force-Directed Barnes-Hut
    physics_options = {
        "physics": {
            "enabled": physics,
            "barnesHut": {
                "gravitationalConstant": -4500,
                "centralGravity": 0.35,
                "springLength": 160,
                "springConstant": 0.04,
                "damping": 0.88,
                "avoidOverlap": 0.3,
            },
            "solver": "barnesHut",
            "stabilization": {"enabled": True, "iterations": 150},
        },
        "interaction": {
            "hover": True,
            "tooltipDelay": 100,
            "hideEdgesOnDrag": False,
            "navigationButtons": True,
            "keyboard": True,
            "zoomView": True,
        },
        "nodes": {
            "font": {"size": 13, "face": "system-ui, sans-serif", "color": font_color},
            "shadow": {"enabled": True, "color": "rgba(0,0,0,0.15)", "size": 6},
        },
        "edges": {
            "smooth": {"type": "curvedCW", "roundness": 0.15},
            "arrows": {"to": {"enabled": True, "scaleFactor": 0.75}},
            "hoverWidth": 2.0,
            "scaling": {"min": 1, "max": 5},
        },
    }

    import json
    net.set_options(json.dumps(physics_options))

    # Nap cac nut tu NetworkX vao PyVis
    for node, attrs in G.nodes(data=True):
        net.add_node(
            node,
            label=attrs.get("short_name", node),
            title=attrs.get("title", node),
            color=attrs.get("color", COLOR_MARKET_NODE),
            size=attrs.get("size", 22),
            borderWidth=1.5,
            borderWidthSelected=3.0,
        )

    # Nap cac canh
    for u, v, attrs in G.edges(data=True):
        f_val = attrs.get("f_stat", 0.0)
        p_val = attrs.get("p_value", 0.05)
        imp_type = attrs.get("impact_type", "")
        edge_title = f"<b>{u} ➔ {v}</b><br>Thống kê F: {f_val:.2f}<br>p-value: {p_val:.4f}<br>Tác động: {imp_type}"

        net.add_edge(
            u,
            v,
            value=attrs.get("weight", 1.5),
            color=attrs.get("color", COLOR_EDGE_NEUTRAL),
            title=edge_title,
            arrowStrikethrough=False,
        )

    # Sinh HTML truc tiep trong RAM
    html_str = net.generate_html()
    # Bo Bootstrap tu CDN (chi dung cho template mac dinh) de chay duoc offline khi bao ve
    html_str = re.sub(r'<link[^>]+bootstrap[^>]*>\s*', "", html_str)
    html_str = re.sub(r'<script[^>]+bootstrap[^>]*>\s*</script>\s*', "", html_str)
    return html_str.replace("</body>", FIT_ON_RESIZE_JS + "</body>", 1)


# ------------------------------------------------------------------------------
# 3. VE DO THI MANG LUOI TINH XUAT BAN (MATPLOTLIB / 300 DPI)
# ------------------------------------------------------------------------------
def plot_static_network_graph(
    df_granger: pd.DataFrame,
    df_irf: Optional[pd.DataFrame] = None,
    p_threshold: float = 0.05,
    figsize: Tuple[int, int] = (12, 8),
    output_path: Optional[Union[str, Path]] = None,
    **kwargs,
) -> plt.Figure:
    """
    Ve bieu do mang luoi tinh do phan giai cao phuc vu chen vao bao cao LaTeX.
    """
    if "p_value_threshold" in kwargs:
        p_threshold = kwargs["p_value_threshold"]
    if "p_val_thresh" in kwargs:
        p_threshold = kwargs["p_val_thresh"]
    G = build_networkx_graph(df_granger=df_granger, p_threshold=p_threshold, df_irf=df_irf)

    fig, ax = plt.subplots(figsize=figsize, dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Anh tinh cho bao cao dung bo cuc vong tron de cac nut va nhan khong de len nhau
    pos = nx.circular_layout(G)

    # Tach nut theo phan cum
    macro_nodes = [n for n, d in G.nodes(data=True) if d.get("category") == "Macro"]
    market_nodes = [n for n, d in G.nodes(data=True) if d.get("category") == "Market"]

    macro_sizes = [G.nodes[n].get("size", 20) * 45 for n in macro_nodes]
    market_sizes = [G.nodes[n].get("size", 20) * 45 for n in market_nodes]

    # Ve cac nut
    nx.draw_networkx_nodes(
        G, pos, nodelist=macro_nodes, node_color=COLOR_MACRO_NODE,
        node_size=macro_sizes, alpha=0.92, ax=ax, label="Biến số Vĩ mô & Chính sách"
    )
    nx.draw_networkx_nodes(
        G, pos, nodelist=market_nodes, node_color=COLOR_MARKET_NODE,
        node_size=market_sizes, alpha=0.92, ax=ax, label="Tài sản Thị trường & Tỷ giá"
    )

    # Ve cac canh co huong
    edges = list(G.edges(data=True))
    edge_colors = [d.get("color", COLOR_EDGE_NEUTRAL) for _, _, d in edges]
    edge_widths = [d.get("weight", 1.5) for _, _, d in edges]

    node_order = list(G.nodes())
    nx.draw_networkx_edges(
        G, pos, edgelist=[(u, v) for u, v, _ in edges],
        nodelist=node_order, node_size=[G.nodes[n].get("size", 20) * 45 for n in node_order],
        edge_color=edge_colors, width=edge_widths,
        arrows=True, arrowsize=16, arrowstyle="-|>",
        connectionstyle="arc3,rad=0.12", alpha=0.75, ax=ax
    )

    # Ve nhan ben ngoai vong tron: ten bien dai hon duong kinh nut nen dat trong nut se bi cat chu
    labels = {n: f"{n}\n({G.nodes[n].get('out_degree', 0)} out)" for n in G.nodes()}
    label_pos = {n: (x * 1.2, y * 1.2) for n, (x, y) in pos.items()}
    nx.draw_networkx_labels(
        G, label_pos, labels=labels, font_size=9, font_family="sans-serif",
        font_weight="bold", font_color="#1E293B", ax=ax
    )

    ax.set_title(
        f"Mạng Lưới Quan Hệ Nhân Quả Granger & Lan Truyền Rủi Ro (Ngưỡng p <= {p_threshold})\n"
        f"Độ lớn nút: Bậc phát tán (Out-degree) | Mũi tên: Chiều tác động | Xanh: Cùng chiều, Đỏ: Nghịch đảo",
        fontsize=12, fontweight="bold", pad=15, color="#1E293B"
    )
    ax.legend(loc="upper right", frameon=True, fontsize=9, markerscale=0.25)
    ax.margins(0.18)
    ax.axis("off")
    plt.tight_layout()

    if output_path:
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(str(out_p), dpi=300, bbox_inches="tight", facecolor="#FFFFFF")

    return fig
