# ==============================================================================
# TỆP: src/07_scenario_sim_viz/network_graph.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Dựng mạng lưới lan truyền rủi ro PyVis Force-Directed (lọc p-value chống Hairball).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P7-PYVIS-FILTER] Mạng lưới rủi ro PyVis lọc p-value chống Hairball & sinh HTML in-memory
# ==============================================================================
# network_graph.py - Đồ thị Mạng lưới Tương tác PyVis & NetworkX Lan truyền Rủi ro
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Chương 7 IT5425 (Graph/Network Visualization), Edward Tufte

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
# 1. XÂY DỰNG NETWORKX DIGRAPH & TÍNH TOÁN HỆ SỐ TRUNG TÂM (CENTRALITY)
# ------------------------------------------------------------------------------
def build_networkx_graph(
    df_granger: pd.DataFrame,
    p_threshold: float = 0.05,
    df_irf: Optional[pd.DataFrame] = None,
    **kwargs,
) -> nx.DiGraph:
    """
    Chuyển đổi ma trận quan hệ nhân quả Granger sang đồ thị có hướng networkx.DiGraph.
    Lọc cạnh theo ngưỡng p-value, gắn chiều tác động IRF và tính các chỉ số độ trung tâm.
    """
    G = nx.DiGraph()
    if "p_value_threshold" in kwargs:
        p_threshold = kwargs["p_value_threshold"]
    if "p_val_thresh" in kwargs:
        p_threshold = kwargs["p_val_thresh"]

    # 1. Thêm tất cả 11 nút hệ thống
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

    # 2. Dấu tác động của mỗi cặp: tổng IRF các kỳ trễ (h >= 1), để khớp với tác động lũy kế mà app hiển thị
    irf_sign_map = {}
    if df_irf is not None and not df_irf.empty:
        lagged = df_irf[df_irf["horizon"] >= 1]
        irf_sign_map = lagged.groupby(["impulse_var", "response_var"])["irf_value"].sum().to_dict()

    # 3. Thêm các cạnh thỏa mãn ngưỡng p-value (chống Hairball)
    if not df_granger.empty:
        filtered_edges = df_granger[df_granger["p_value"] <= p_threshold].copy()
        for _, row in filtered_edges.iterrows():
            src = str(row["source"])
            tgt = str(row["target"])
            if src not in G or tgt not in G or src == tgt:
                continue

            f_stat = float(row.get("f_stat", 1.0))
            p_val = float(row.get("p_value", 0.05))

            # Xác định màu cạnh theo chiều tác động IRF
            irf_val = irf_sign_map.get((src, tgt), None)
            if irf_val is not None:
                edge_color = COLOR_EDGE_POSITIVE if irf_val >= 0 else COLOR_EDGE_NEGATIVE
                impact_type = "Cùng chiều (+)" if irf_val >= 0 else "Nghịch đảo (-)"
            else:
                edge_color = COLOR_EDGE_NEUTRAL
                impact_type = "Không xác định"

            # Độ dày nét cạnh tỷ lệ thuận với F-stat và tỷ lệ nghịch với p-value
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

    # 4. Tính toán hệ số trung tâm (Centrality)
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

        # Kích thước nút tỷ lệ thuận với mức độ phát tán rủi ro (Out-degree)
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
# 2. XÂY DỰNG ĐỒ THỊ PYVIS INTERACTIVE VÀ SINH HTML TRONG RAM (ZERO DISK I/O)
# ------------------------------------------------------------------------------
# Streamlit dựng đồ thị trong tab con đang ẩn (khung rộng 0): căn lại khi tab được mở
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


# [P7-PYVIS-FILTER] Mạng lưới rủi ro PyVis lọc p-value chống Hairball & sinh HTML in-memory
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
    Sinh mã HTML tương tác của đồ thị mạng lưới PyVis trực tiếp trong RAM qua net.generate_html().
    Tuyệt đối không ghi tệp tạm ra đĩa cứng, tối ưu hóa tốc độ phản hồi trên Streamlit.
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

    # Khởi tạo PyVis Network
    net = pvnet.Network(
        height=height,
        width=width,
        directed=True,
        bgcolor=bgcolor,
        font_color=font_color,
        cdn_resources="in_line",
    )

    # Cấu hình thuật toán Force-Directed Barnes-Hut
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

    # Nạp các nút từ NetworkX vào PyVis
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

    # Nạp các cạnh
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

    # Sinh HTML trực tiếp trong RAM
    html_str = net.generate_html()
    # Bỏ Bootstrap từ CDN (chỉ dùng cho template mặc định) để chạy được offline khi bảo vệ
    html_str = re.sub(r'<link[^>]+bootstrap[^>]*>\s*', "", html_str)
    html_str = re.sub(r'<script[^>]+bootstrap[^>]*>\s*</script>\s*', "", html_str)
    return html_str.replace("</body>", FIT_ON_RESIZE_JS + "</body>", 1)


# ------------------------------------------------------------------------------
# 3. VẼ ĐỒ THỊ MẠNG LƯỚI TĨNH XUẤT BẢN (MATPLOTLIB / 300 DPI)
# ------------------------------------------------------------------------------
def plot_static_network_graph(
    df_granger: pd.DataFrame,
    df_irf: Optional[pd.DataFrame] = None,
    p_threshold: float = 0.05,
    figsize: Tuple[int, int] = (12, 8),
    output_path: Optional[Union[str, Path]] = None,
    **kwargs,
) -> plt.Figure:
    """Vẽ biểu đồ mạng lưới tĩnh độ phân giải cao phục vụ chèn vào báo cáo LaTeX."""
    if "p_value_threshold" in kwargs:
        p_threshold = kwargs["p_value_threshold"]
    if "p_val_thresh" in kwargs:
        p_threshold = kwargs["p_val_thresh"]
    G = build_networkx_graph(df_granger=df_granger, p_threshold=p_threshold, df_irf=df_irf)

    fig, ax = plt.subplots(figsize=figsize, dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Ảnh tĩnh cho báo cáo dùng bố cục vòng tròn để các nút và nhãn không đè lên nhau
    pos = nx.circular_layout(G)

    # Tách nút theo phân cụm
    macro_nodes = [n for n, d in G.nodes(data=True) if d.get("category") == "Macro"]
    market_nodes = [n for n, d in G.nodes(data=True) if d.get("category") == "Market"]

    macro_sizes = [G.nodes[n].get("size", 20) * 45 for n in macro_nodes]
    market_sizes = [G.nodes[n].get("size", 20) * 45 for n in market_nodes]

    # Vẽ các nút
    nx.draw_networkx_nodes(
        G, pos, nodelist=macro_nodes, node_color=COLOR_MACRO_NODE,
        node_size=macro_sizes, alpha=0.92, ax=ax, label="Biến số Vĩ mô & Chính sách"
    )
    nx.draw_networkx_nodes(
        G, pos, nodelist=market_nodes, node_color=COLOR_MARKET_NODE,
        node_size=market_sizes, alpha=0.92, ax=ax, label="Tài sản Thị trường & Tỷ giá"
    )

    # Vẽ các cạnh có hướng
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

    # Vẽ nhãn bên ngoài vòng tròn: tên biến dài hơn đường kính nút nên đặt trong nút sẽ bị cắt chữ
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
