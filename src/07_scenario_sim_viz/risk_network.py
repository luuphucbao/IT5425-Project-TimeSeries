"""Mạng lưới lan truyền rủi ro: đồ thị có hướng từ kiểm định nhân quả Granger của Phần 5.

Mã hóa thị giác:
- Nút: một biến nội sinh; màu theo nhóm thực thể; kích thước theo Out-degree Centrality
  (biến phát tán tới càng nhiều biến khác càng to).
- Cạnh X -> Y: Granger có ý nghĩa (X giúp dự báo Y); nét đậm khi p < 0.01, mảnh khi p < 0.05;
  màu theo dấu tổng phản ứng xung lực của Y trước cú sốc X ở các kỳ trễ h = 1..H
  (xanh: cùng chiều, đỏ: ngược chiều). Granger chỉ cho biết có/không, dấu lấy từ fact_irf.
- Chống "mớ bòng bong": lọc ngưỡng p-value, làm nổi mạng lân cận (ego network) khi nhấp
  vào một nút, và nút bật/tắt mô phỏng vật lý — đều chạy ngay trong file HTML, không cần máy chủ.
"""

from __future__ import annotations
import json
import re
from pathlib import Path
import networkx as nx
import numpy as np
import pandas as pd
from config_p7 import COLORS, NODE_GROUPS, SIGNIFICANCE_LEVELS

STRONG_WIDTH = 5.0
WEAK_WIDTH = 1.8
NODE_SIZE_MIN = 18
NODE_SIZE_MAX = 46


def lagged_irf_sign(irf: pd.DataFrame) -> pd.DataFrame:
    '''Tổng IRF trực giao của response trước impulse ở h >= 1 và dấu của nó (+1 / -1 / 0)'''
    lagged = irf[irf["horizon"] >= 1]
    total = lagged.groupby(["impulse_key", "response_key"], as_index=False)["irf_value"].sum()
    total = total.rename(columns={"impulse_key": "cause_key", "response_key": "effect_key", "irf_value": "irf_total"})
    total["sign"] = total["irf_total"].apply(lambda v: 1 if v > 0 else (-1 if v < 0 else 0))
    return total


def build_edges(granger: pd.DataFrame, irf: pd.DataFrame, alpha: float = max(SIGNIFICANCE_LEVELS)) -> pd.DataFrame:
    '''Các cạnh Granger có p < alpha kèm dấu tác động, độ dày và màu'''
    strong = min(SIGNIFICANCE_LEVELS)
    edges = granger[granger["p_value"] < alpha].merge(lagged_irf_sign(irf), on=["cause_key", "effect_key"], how="left")
    edges["sign"] = edges["sign"].fillna(0).astype(int)
    edges["tier"] = edges["p_value"].apply(lambda p: "strong" if p < strong else "weak")
    edges["width"] = edges["tier"].map({"strong": STRONG_WIDTH, "weak": WEAK_WIDTH})
    edges["color"] = edges["sign"].map({1: COLORS["positive"], -1: COLORS["negative"], 0: COLORS["neutral"]})
    return edges.sort_values("f_stat", ascending=False).reset_index(drop=True)


def build_graph(variables: list[str], edges: pd.DataFrame) -> nx.DiGraph:
    graph = nx.DiGraph()
    graph.add_nodes_from(variables)
    for row in edges.itertuples(index=False):
        graph.add_edge(row.cause_key, row.effect_key, p_value=row.p_value, f_stat=row.f_stat, sign=row.sign)
    return graph


def node_metrics(variables: list[str], edges: pd.DataFrame) -> pd.DataFrame:
    '''Out-degree, in-degree, Out-degree Centrality và Betweenness của từng nút'''
    graph = build_graph(variables, edges)
    out_c = nx.out_degree_centrality(graph) if len(variables) > 1 else {v: 0.0 for v in variables}
    between = nx.betweenness_centrality(graph)
    frame = pd.DataFrame({
        "indicator_key": variables,
        "out_degree": [graph.out_degree(v) for v in variables],
        "in_degree": [graph.in_degree(v) for v in variables],
        "out_centrality": [out_c[v] for v in variables],
        "betweenness": [between[v] for v in variables],
    })
    frame["group"] = frame["indicator_key"].map(NODE_GROUPS).fillna("Khác")
    frame["size"] = NODE_SIZE_MIN + frame["out_centrality"] * (NODE_SIZE_MAX - NODE_SIZE_MIN)
    return frame


def node_metrics_by_alpha(variables: list[str], granger: pd.DataFrame, irf: pd.DataFrame) -> dict:
    '''Chỉ số nút tính lại cho từng ngưỡng ý nghĩa: {alpha: DataFrame} — để kích thước nút và
    tooltip khớp với các cạnh còn hiện sau khi người dùng đổi ngưỡng lọc'''
    return {alpha: node_metrics(variables, build_edges(granger, irf, alpha=alpha))
            for alpha in SIGNIFICANCE_LEVELS}


def _edge_title(row) -> str:
    direction = {1: "cùng chiều", -1: "ngược chiều", 0: "không rõ chiều"}[row.sign]
    return (f"{row.cause_key} → {row.effect_key}\nF = {row.f_stat:.2f}, p = {row.p_value:.4f}"
            f"\nTác động {direction} (tổng IRF trễ = {row.irf_total:+.4f})")


def _node_title(row) -> str:
    return (f"{row.indicator_key} — {row.group}\nPhát tán tới {row.out_degree} biến, nhận từ {row.in_degree} biến"
            f"\nOut-degree Centrality = {row.out_centrality:.2f}")


TOOLBAR_HTML = """
<div id="p07-toolbar" style="font:13px system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 4px;color:#1b2b40">
  <span><b>Ngưỡng ý nghĩa:</b></span>
  <label><input type="radio" name="p07-alpha" value="0.05" checked> p &lt; 0.05</label>
  <label><input type="radio" name="p07-alpha" value="0.01"> p &lt; 0.01</label>
  <button id="p07-physics" type="button" style="margin-left:12px">Tắt vật lý</button>
  <span style="margin-left:12px;color:#5a6779">Nhấp vào một nút để làm nổi các đường lan truyền của nó</span>
</div>
<div style="font:12px system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:14px;padding:0 4px 6px;color:#5a6779">
  <span><span style="display:inline-block;width:22px;border-top:4px solid __POS__;vertical-align:middle"></span> cùng chiều</span>
  <span><span style="display:inline-block;width:22px;border-top:4px solid __NEG__;vertical-align:middle"></span> ngược chiều</span>
  <span>nét đậm: p &lt; 0.01 · nét mảnh: p &lt; 0.05 · nút to: phát tán tới nhiều biến</span>
</div>
"""

INTERACTION_JS = """
<script>
(function () {
  var meta = __EDGE_META__;
  var nodeMeta = __NODE_META__;
  var dim = "rgba(180,186,196,0.18)";
  var alpha = 0.05, focus = null, physics = true;
  function neighbours(id) {
    var set = {}; set[id] = true;
    edges.get().forEach(function (e) { if (meta[e.id].p < alpha && (e.from === id || e.to === id)) { set[e.from] = true; set[e.to] = true; } });
    return set;
  }
  function paint() {
    var keep = focus === null ? null : neighbours(focus);
    edges.update(edges.get().map(function (e) {
      var m = meta[e.id]; var hidden = m.p >= alpha;
      var faded = keep !== null && !(e.from === focus || e.to === focus);
      return { id: e.id, hidden: hidden, color: { color: faded ? dim : m.color, highlight: m.color } };
    }));
    nodes.update(nodes.get().map(function (n) {
      var faded = keep !== null && !keep[n.id];
      var m = nodeMeta[String(alpha)][n.id];
      return { id: n.id, opacity: faded ? 0.25 : 1, size: m.size, title: m.title };
    }));
  }
  document.querySelectorAll('input[name="p07-alpha"]').forEach(function (r) {
    r.addEventListener("change", function () { alpha = parseFloat(r.value); paint(); });
  });
  document.getElementById("p07-physics").addEventListener("click", function () {
    physics = !physics; network.setOptions({ physics: { enabled: physics } });
    this.textContent = physics ? "Tắt vật lý" : "Bật vật lý";
  });
  network.on("click", function (params) { focus = params.nodes.length ? params.nodes[0] : null; paint(); });
  network.once("stabilizationIterationsDone", function () { network.fit({ animation: false }); });
  setTimeout(function () { network.fit({ animation: false }); }, 1500);
  // Khi nhúng trong tab đang ẩn (Streamlit), khung có kích thước 0 lúc khởi tạo: căn lại khi khung hiện ra
  if (window.ResizeObserver) {
    new ResizeObserver(function () { network.redraw(); network.fit({ animation: false }); })
      .observe(document.getElementById("mynetwork"));
  }
  paint();
})();
</script>
"""


def render_network_html(variables: list[str], granger: pd.DataFrame, irf: pd.DataFrame,
                        title: str = "", height: str = "560px") -> str:
    '''HTML PyVis tự chứa (vis-network nhúng sẵn, không gọi CDN) với bộ lọc p-value, ego focus, nút vật lý'''
    from pyvis.network import Network

    edges = build_edges(granger, irf, alpha=max(SIGNIFICANCE_LEVELS))
    nodes = node_metrics(variables, edges)
    net = Network(directed=True, height=height, width="100%", cdn_resources="in_line", bgcolor="#ffffff",
                  font_color="#1b2b40", heading=title)
    for row in nodes.itertuples(index=False):
        net.add_node(row.indicator_key, label=row.indicator_key, title=_node_title(row), size=float(row.size),
                     color=COLORS["groups"].get(row.group, COLORS["neutral"]), shape="dot",
                     font={"size": 16, "face": "system-ui", "strokeWidth": 3, "strokeColor": "#ffffff"})
    meta = {}
    for i, row in enumerate(edges.itertuples(index=False)):
        edge_id = f"e{i}"
        net.add_edge(row.cause_key, row.effect_key, id=edge_id, width=float(row.width), color=row.color,
                     title=_edge_title(row), arrows="to")
        meta[edge_id] = {"p": float(row.p_value), "color": row.color}
    net.set_options(json.dumps({
        "physics": {"solver": "forceAtlas2Based",
                    "forceAtlas2Based": {"gravitationalConstant": -60, "springLength": 160, "springConstant": 0.05},
                    "stabilization": {"iterations": 200}},
        "edges": {"smooth": {"type": "curvedCW", "roundness": 0.15}, "arrows": {"to": {"scaleFactor": 0.8}}},
        "interaction": {"hover": True, "navigationButtons": False, "tooltipDelay": 120},
    }))
    html = net.generate_html()
    # Bỏ Bootstrap từ CDN (chỉ dùng cho template mặc định) để file chạy hoàn toàn offline
    html = re.sub(r'<link[^>]+bootstrap[^>]*>\s*', "", html)
    html = re.sub(r'<script[^>]+bootstrap[^>]*>\s*</script>\s*', "", html)
    toolbar = TOOLBAR_HTML.replace("__POS__", COLORS["positive"]).replace("__NEG__", COLORS["negative"])
    html = html.replace("<body>", "<body>" + toolbar, 1)
    node_meta = {
        str(alpha): {row.indicator_key: {"size": float(row.size), "title": _node_title(row)}
                     for row in frame.itertuples(index=False)}
        for alpha, frame in node_metrics_by_alpha(variables, granger, irf).items()
    }
    script = (INTERACTION_JS.replace("__EDGE_META__", json.dumps(meta))
              .replace("__NODE_META__", json.dumps(node_meta, ensure_ascii=False)))
    return html.replace("</body>", script + "</body>", 1)


def save_network_html(html: str, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path


def plot_network_png(variables: list[str], granger: pd.DataFrame, irf: pd.DataFrame, title: str = ""):
    '''Bản tĩnh matplotlib của cùng mạng lưới để chèn vào báo cáo LaTeX (bố trí vòng tròn, cố định)'''
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    edges = build_edges(granger, irf)
    nodes = node_metrics(variables, edges).set_index("indicator_key")
    graph = build_graph(variables, edges)
    pos = nx.circular_layout(graph)
    fig, ax = plt.subplots(figsize=(7.5, 6.2))
    for row in edges.itertuples(index=False):
        nx.draw_networkx_edges(graph, pos, edgelist=[(row.cause_key, row.effect_key)], ax=ax, width=row.width,
                               edge_color=row.color, arrows=True, arrowsize=18, node_size=2600,
                               connectionstyle="arc3,rad=0.12")
    nx.draw_networkx_nodes(graph, pos, ax=ax, node_size=[nodes.loc[v, "size"] ** 2 * 1.6 for v in variables],
                           node_color=[COLORS["groups"].get(nodes.loc[v, "group"], COLORS["neutral"]) for v in variables])
    for v, (x, y) in pos.items():
        radius_pt = (nodes.loc[v, "size"] ** 2 * 1.6 / np.pi) ** 0.5  # node_size là diện tích (point^2)
        ax.annotate(v, (x, y), xytext=(0, -(radius_pt + 9)), textcoords="offset points", ha="center", va="top",
                    fontsize=10, fontweight="bold", color="#1b2b40")
    handles = [
        Line2D([0], [0], color=COLORS["positive"], lw=4, label="Cùng chiều"),
        Line2D([0], [0], color=COLORS["negative"], lw=4, label="Ngược chiều"),
        Line2D([0], [0], color="#555555", lw=STRONG_WIDTH, label="p < 0.01"),
        Line2D([0], [0], color="#555555", lw=WEAK_WIDTH, label="p < 0.05"),
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.08), ncol=4, frameon=False, fontsize=9)
    ax.set_title(title, fontsize=12, loc="left")
    ax.axis("off")
    xs, ys = zip(*pos.values())
    ax.set_xlim(min(xs) - 0.4, max(xs) + 0.4)
    ax.set_ylim(min(ys) - 0.5, max(ys) + 0.3)
    fig.tight_layout()
    return fig
