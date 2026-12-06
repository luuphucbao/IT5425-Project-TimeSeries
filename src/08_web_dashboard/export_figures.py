# ==============================================================================
# TỆP: src/08_web_dashboard/export_figures.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Xuất hình minh họa kiến trúc và giao diện Web Dashboard cho Báo cáo.
# ==============================================================================
# export_figures.py - Xuất trọn bộ 5 biểu đồ mẫu 300 DPI đại diện cho Kiến trúc Web Dashboard
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Edward Tufte, Stephen Few và Cole Knaflic

import json
import sys
import os
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
P08_DIR = PROJECT_ROOT / "src" / "08_web_dashboard"
OUTPUT_DIR = PROJECT_ROOT / "deliverables" / "figures" / "08_web_dashboard"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for p in [str(PROJECT_ROOT), str(P08_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from constants import (
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_ACCENT,
    COLOR_BULLISH,
    COLOR_BEARISH,
    COLOR_NEUTRAL,
    COLOR_BG,
    COLOR_CARD_BG,
    COLOR_GRID,
    COLOR_TEXT,
    COLOR_SUBTEXT,
)
from data_backend import DashboardBackend


def export_figure_1_executive_overview(backend: DashboardBackend, output_path: Path) -> Path:
    """Xuất Hình 1: Khung nhìn toàn cảnh Executive Dashboard với 4 thẻ KPI Stephen Few & bố cục lưới."""
    kpis = backend.get_executive_kpis()
    vn = kpis["vnindex"]
    fx = kpis["usdvnd"]
    bc = kpis["top_bluechip"]
    health = backend.get_data_health_summary()
    vn_sign = "+" if vn["delta_points"] > 0 else ""
    health_val = f"{health['pass_pct']:.0f}% PANDERA" if health.get("available") else "CHƯA KIỂM ĐỊNH"
    health_sub = f"{health['passed_targets']}/{health['total_targets']} mục tiêu · Null {health['null_rate']}"

    fig, ax = plt.subplots(figsize=(13, 7.5), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FAFAFC")

    # Tiêu đề tổng quan Header
    ax.text(0.03, 0.95, "HỆ THỐNG WEB DASHBOARD TẬP TRUNG (IT5425 - NHÓM 8)", fontsize=15, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.03, 0.90, "Kiến trúc Giao diện Phân cấp Thị giác Stephen Few · Dual-Mode UX (4 Tabs Nghiệp vụ + 2 Tabs Quản trị)", fontsize=10, color=COLOR_SUBTEXT)

    # Vẽ 4 thẻ KPI Cards
    cards_meta = [
        {"title": "THỊ TRƯỜNG VIỆT NAM", "val": f"VN-INDEX {vn['current']:,.2f}", "sub": f"{vn_sign}{vn['delta_points']:.2f} pts ({vn_sign}{vn['delta_pct']:.2f}%)", "color": COLOR_BULLISH if vn["delta_points"] >= 0 else COLOR_BEARISH, "box": (0.03, 0.68, 0.21, 0.18)},
        {"title": "TỶ GIÁ HỐI ĐOÁI", "val": f"USD/VND {fx['current']:,.0f}", "sub": f"{fx['ytd_pct']:+.2f}% (tích lũy từ đầu chuỗi)", "color": COLOR_ACCENT, "box": (0.27, 0.68, 0.21, 0.18)},
        {"title": "BLUECHIP DẪN DẮT", "val": f"{bc['symbol']} ({bc.get('sector', 'Tech')})", "sub": f"{bc['return_30d_pct']:+.2f}% (30 phiên)", "color": COLOR_BULLISH if bc["return_30d_pct"] >= 0 else COLOR_BEARISH, "box": (0.51, 0.68, 0.21, 0.18)},
        {"title": "HỒ DỮ LIỆU LAKEHOUSE", "val": health_val, "sub": health_sub, "color": COLOR_BULLISH if health.get("pass_pct", 0) >= 100 else COLOR_ACCENT, "box": (0.75, 0.68, 0.22, 0.18)},
    ]

    for c in cards_meta:
        bx, by, bw, bh = c["box"]
        rect = patches.FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0.015", edgecolor="#E2E8F0", facecolor="#FFFFFF", linewidth=1.2)
        ax.add_patch(rect)
        ax.text(bx + 0.015, by + bh - 0.04, c["title"], fontsize=8.5, fontweight="bold", color=COLOR_SUBTEXT)
        ax.text(bx + 0.015, by + bh - 0.09, c["val"], fontsize=12, fontweight="bold", color=COLOR_PRIMARY)
        ax.text(bx + 0.015, by + 0.035, c["sub"], fontsize=9.5, fontweight="bold", color=c["color"])

    # Khung mô phỏng giao diện Dashboard chính bên dưới
    main_rect = patches.FancyBboxPatch((0.03, 0.06), 0.94, 0.56, boxstyle="round,pad=0.015", edgecolor="#CBD5E1", facecolor="#FFFFFF", linewidth=1.5)
    ax.add_patch(main_rect)

    # Thanh bên (Sidebar) mô phỏng
    sb_rect = patches.Rectangle((0.03, 0.06), 0.20, 0.56, facecolor="#F8FAFC", edgecolor="#E2E8F0", linewidth=1)
    ax.add_patch(sb_rect)
    ax.text(0.045, 0.58, "TÀI KHOẢN (RBAC)", fontsize=8, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.045, 0.54, "analyst → Nghiệp vụ (Tab 1–4)", fontsize=7.2, color=COLOR_SUBTEXT)
    ax.text(0.045, 0.51, "admin → + Quản trị (Tab 5–6)", fontsize=7.2, color=COLOR_SUBTEXT)
    ax.text(0.045, 0.45, "CHẾ ĐỘ KHUNG NHÌN", fontsize=8, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.045, 0.41, "(*) Nghiệp vụ  ( ) Quản trị", fontsize=7.2, color=COLOR_PRIMARY, fontweight="bold")
    ax.text(0.045, 0.35, "BỘ LỌC THỜI GIAN", fontsize=8, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.045, 0.31, "1M · 6M · 1Y · 5Y · ALL · Tùy biến", fontsize=7, color=COLOR_SECONDARY, fontweight="bold")
    ax.text(0.045, 0.25, "GIAO DIỆN", fontsize=8, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.045, 0.21, "Sáng / Tối (Settings → Theme)", fontsize=7.2, color=COLOR_SUBTEXT)
    ax.text(0.045, 0.15, "DAMA DATA HEALTH", fontsize=8, fontweight="bold", color=COLOR_BULLISH)
    ax.text(0.045, 0.11, health["status"][:34], fontsize=7, color=COLOR_BULLISH)

    # 4 Tabs mô phỏng trong khu vực chính
    tabs_x = 0.25
    tab_labels = ["Tab 1: Thị Trường", "Tab 2: Phân Rã STL", "Tab 3: Mô Hình VAR", "Tab 4: What-if Simulation"]
    for i, t_lbl in enumerate(tab_labels):
        is_active = (i == 0)
        t_w = 0.165
        t_color = COLOR_PRIMARY if is_active else "#E2E8F0"
        t_text_color = "#FFFFFF" if is_active else COLOR_SUBTEXT
        t_rect = patches.FancyBboxPatch((tabs_x + i * 0.175, 0.56), t_w, 0.05, boxstyle="round,pad=0.005", facecolor=t_color, edgecolor=t_color)
        ax.add_patch(t_rect)
        ax.text(tabs_x + i * 0.175 + 0.015, 0.575, t_lbl, fontsize=7.5, fontweight="bold", color=t_text_color)

    # Mô phỏng biểu đồ nến & tương quan bên trong Tab 1
    ax.text(0.26, 0.50, "Biểu đồ Nến OHLCV & Khối lượng Giao dịch (VN-Index 2015-2024)", fontsize=10, fontweight="bold", color=COLOR_PRIMARY)
    
    # Vẽ bước đi ngẫu nhiên mô phỏng chuỗi giá
    np.random.seed(42)
    x_synth = np.linspace(0.26, 0.94, 150)
    y_synth = 0.20 + np.cumsum(np.random.normal(0.001, 0.015, 150)) * 0.15
    y_synth = np.clip(y_synth, 0.12, 0.45)
    ax.plot(x_synth, y_synth, color=COLOR_PRIMARY, lw=1.6, label="VN-Index")
    ax.fill_between(x_synth, 0.10, y_synth, color=COLOR_PRIMARY, alpha=0.08)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def export_figure_2_storytelling_architecture(output_path: Path) -> Path:
    """Xuất Hình 2: Sơ đồ kiến trúc luồng kể chuyện dữ liệu 3 hồi (Cole Knaflic) và Dual-Mode UX."""
    fig, ax = plt.subplots(figsize=(13, 7.5), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    ax.text(0.05, 0.94, "KIẾN TRÚC KỂ CHUYỆN DỮ LIỆU 3 HỒI & DUAL-MODE UX (COLE KNAFLIC)", fontsize=14, fontweight="bold", color=COLOR_PRIMARY)
    ax.text(0.05, 0.89, "Mô hình luồng thông tin phân tách rõ ràng giữa Phân tích Nghiệp vụ và Quản trị Kỹ thuật", fontsize=10, color=COLOR_SUBTEXT)

    # 3 khung thể hiện 3 Hồi kể chuyện dữ liệu
    acts = [
        {
            "act": "HỒI 1: BỐI CẢNH BÌNH THƯỜNG MỚI",
            "tab": "Tab 1: Thị Trường & 5 Ngành",
            "comp": "MarketExplorerComponent (Phần 6)",
            "desc": "• Nến OHLCV VN-Index & S&P 500\n• Tỷ giá USD/VND & DXY Index\n• Phân hóa 5 ngành Bluechips\n• Ma trận tương quan lăn 6 tài sản",
            "color": COLOR_PRIMARY,
            "x": 0.05,
        },
        {
            "act": "HỒI 2: CÚ SỐC & ĐỨT GÃY CẤU TRÚC",
            "tab": "Tab 2: Phân Rã STL & Cú Sốc",
            "comp": "DecompositionPlotly (Phần 4)",
            "desc": "• Phân rã Robust STL 4 panels\n• Mùa vụ từng tháng (Subseries)\n• Chu kỳ kinh doanh & Suy thoái\n• Điểm gãy Chow test (COVID, Fed, SCB)",
            "color": COLOR_ACCENT,
            "x": 0.37,
        },
        {
            "act": "HỒI 3: MÔ HÌNH HÓA & QUYẾT SÁCH",
            "tab": "Tab 3: VAR + Tab 4: What-if",
            "comp": "VARService & WhatifEngine (P05 & P07)",
            "desc": "• Fan Chart dự báo 80%/95% C.I.\n• Phân rã rủi ro FEVD 100% Stacked\n• Động cơ What-if tái tính toán <50ms\n• Mạng lưới PyVis Force-Directed",
            "color": COLOR_BULLISH,
            "x": 0.69,
        },
    ]

    for a in acts:
        # Khung nội dung
        rect = patches.FancyBboxPatch((a["x"], 0.44), 0.26, 0.38, boxstyle="round,pad=0.02", edgecolor=a["color"], facecolor="#F8FAFC", linewidth=2.0)
        ax.add_patch(rect)
        # Tiêu đề thẻ
        hdr = patches.Rectangle((a["x"] - 0.015, 0.74), 0.29, 0.08, facecolor=a["color"], edgecolor=a["color"])
        ax.add_patch(hdr)
        ax.text(a["x"] + 0.01, 0.78, a["act"], fontsize=9.5, fontweight="bold", color="#FFFFFF")
        ax.text(a["x"] + 0.01, 0.75, a["tab"], fontsize=8.5, color="#E2E8F0")

        ax.text(a["x"] + 0.01, 0.70, f"Component: {a['comp']}", fontsize=8.5, fontweight="bold", color=COLOR_PRIMARY)
        ax.text(a["x"] + 0.01, 0.48, a["desc"], fontsize=8.5, color=COLOR_TEXT, linespacing=1.6)

    # Mũi tên nối giữa các Hồi
    ax.annotate("", xy=(0.35, 0.63), xytext=(0.32, 0.63), arrowprops=dict(arrowstyle="->", lw=2.5, color=COLOR_SECONDARY))
    ax.annotate("", xy=(0.67, 0.63), xytext=(0.64, 0.63), arrowprops=dict(arrowstyle="->", lw=2.5, color=COLOR_SECONDARY))

    # Khung bên dưới: Chế độ Quản trị Kỹ thuật (Governance Mode)
    gov_rect = patches.FancyBboxPatch((0.05, 0.08), 0.90, 0.28, boxstyle="round,pad=0.02", edgecolor="#64748B", facecolor="#F1F5F9", linewidth=1.5, linestyle="--")
    ax.add_patch(gov_rect)
    ax.text(0.08, 0.31, "CHẾ ĐỘ QUẢN TRỊ KỸ THUẬT & KIỂM ĐỊNH THỐNG KÊ (TECHNICAL GOVERNANCE MODE - TÁCH BIỆT TRÊN SIDEBAR)", fontsize=11, fontweight="bold", color=COLOR_PRIMARY)
    
    col_g1 = patches.FancyBboxPatch((0.08, 0.12), 0.41, 0.16, boxstyle="round,pad=0.01", edgecolor="#CBD5E1", facecolor="#FFFFFF")
    ax.add_patch(col_g1)
    ax.text(0.10, 0.24, "Tab 5: Hồ Dữ Liệu Lakehouse & Pandera Health", fontsize=9.5, fontweight="bold", color=COLOR_BULLISH)
    ax.text(0.10, 0.14, "• Kiểm toán tự động 11 chuỗi theo Pandera\n• Ma trận khuyết thiếu 0.00% & Hampel 3-sigma\n• Thống kê 10 bảng Star Schema trong DuckDB Gold", fontsize=8, color=COLOR_TEXT, linespacing=1.4)

    col_g2 = patches.FancyBboxPatch((0.53, 0.12), 0.40, 0.16, boxstyle="round,pad=0.01", edgecolor="#CBD5E1", facecolor="#FFFFFF")
    ax.add_patch(col_g2)
    ax.text(0.55, 0.24, "Tab 6: Chẩn Đoán Tính Dừng ADF/KPSS & Bartlett", fontsize=9.5, fontweight="bold", color=COLOR_SECONDARY)
    ax.text(0.55, 0.14, "• Heatmap đối chiếu song song ADF vs KPSS\n• So sánh chuỗi gốc I(1) vs Sai phân I(0)\n• Đồ thị hàm tự tương quan ACF/PACF & Bartlett band", fontsize=8, color=COLOR_TEXT, linespacing=1.4)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


LATENCY_JSON = PROJECT_ROOT / "deliverables" / "docs" / "08_p08" / "latency_benchmark.json"


def export_figure_3_caching_latency(output_path: Path) -> Path:
    """
    Xuất Hình 3 từ KẾT QUẢ ĐO THẬT (benchmark_latency.py -> latency_benchmark.json).
    Không có tệp kết quả đo thì dừng, tuyệt đối không vẽ số giả định.
    """
    if not LATENCY_JSON.exists():
        raise FileNotFoundError(
            f"Chua co ket qua do do tre tai {LATENCY_JSON}. "
            "Chay truoc: python src/08_web_dashboard/benchmark_latency.py"
        )
    bench = json.loads(LATENCY_JSON.read_text(encoding="utf-8"))
    rows = [r for r in bench["tabs"] if r.get("valid", True)]
    excluded = [r["label"] for r in bench["tabs"] if not r.get("valid", True)]
    if not rows:
        raise RuntimeError("Khong co Tab nao do hop le trong latency_benchmark.json")

    fig, ax = plt.subplots(figsize=(12, 6.5), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    tabs = [r["label"].replace(": ", ":\n", 1) for r in rows]
    cold_start_latencies = [r["cold_ms_median"] for r in rows]
    cached_latencies = [r["warm_ms_median"] for r in rows]

    x = np.arange(len(tabs))
    width = 0.35

    rects1 = ax.bar(x - width/2, cold_start_latencies, width, label="Lần chạy đầu — bộ đệm trống (cold)", color="#CBD5E1", edgecolor="#94A3B8")
    rects2 = ax.bar(x + width/2, cached_latencies, width, label="Lần chạy lặp lại — bộ đệm đã nạp (warm)", color=COLOR_BULLISH, edgecolor="#047857")

    # Đường ngưỡng Stephen Few 500ms
    ax.axhline(500, color=COLOR_BEARISH, linestyle="--", linewidth=1.5, label="Ngưỡng phản hồi tức thì (< 0.5s)")

    # Nhãn dữ liệu trực tiếp trên đỉnh cột
    for rect in rects2:
        h = rect.get_height()
        ax.annotate(f"{int(h)} ms",
                    xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 4), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8.5, fontweight="bold", color=COLOR_BULLISH)

    ax.set_title("THỰC NGHIỆM ĐỘ TRỄ CHUYỂN TAB TRÊN STREAMLIT DASHBOARD (PERFORMANCE BENCHMARK)", fontsize=13, fontweight="bold", pad=18, color=COLOR_PRIMARY)
    ax.set_ylabel("Thời gian phản hồi (Mili-giây / ms)", fontsize=11, fontweight="bold", color=COLOR_TEXT)
    ax.set_xticks(x)
    ax.set_xticklabels(tabs, fontsize=9.5)
    ax.set_ylim(0, max(max(cold_start_latencies), 500) * 1.18)

    # Định dạng tối giản theo nguyên lý Tufte
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(axis="y", linestyle=":", color="#E2E8F0", alpha=0.9)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", loc="upper right", fontsize=9, bbox_to_anchor=(1.0, 0.86))

    # Chú thích tính từ số đo (không viết sẵn kết luận)
    reductions = [(c - w) / c * 100.0 for c, w in zip(cold_start_latencies, cached_latencies) if c > 0]
    n_under = sum(1 for w in cached_latencies if w < 500)
    note = (
        f"Giảm độ trễ trung bình {np.mean(reductions):.1f}% khi bộ đệm đã nạp · "
        f"{n_under}/{len(cached_latencies)} Tab < 0.5 s (warm)\n"
        f"Trung vị {bench['meta']['repeats_warm']} lần đo · đo thời gian thực thi script phía máy chủ "
        f"(AppTest, không gồm thời gian vẽ trên trình duyệt) · {bench['meta']['measured_at']}"
    )
    if excluded:
        note += "\nKhông đưa vào hình (Tab báo lỗi dữ liệu khi đo): " + ", ".join(excluded)
    ax.text(0.02, 0.97, note, transform=ax.transAxes, fontsize=8.5, va="top",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def export_figure_4_market_tab_view(backend: DashboardBackend, output_path: Path) -> Path:
    """Xuất Hình 4: Khung nhìn Tab 1 Giám sát Thị trường & Phân hóa 5 Ngành Bluechips."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.5), dpi=300, gridspec_kw={"width_ratios": [1.4, 1.0]})
    fig.patch.set_facecolor("#FFFFFF")
    ax1.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#FFFFFF")

    # Subplot 1: VNINDEX & Tỷ giá USD/VND (Dual Axis)
    df_vn = backend.get_series_data("VNINDEX", "2020-01-01", "2024-12-31")
    df_fx = backend.get_series_data("USDVND", "2020-01-01", "2024-12-31")

    dates_vn = pd.to_datetime(df_vn["date_key"].astype(str), format="%Y%m%d")
    ax1.plot(dates_vn, df_vn["close_value"], color=COLOR_PRIMARY, lw=1.8, label="VN-Index (Trục trái - Điểm)")
    ax1.set_ylabel("Chỉ số VN-Index (Điểm)", color=COLOR_PRIMARY, fontweight="bold", fontsize=10)
    ax1.tick_params(axis="y", labelcolor=COLOR_PRIMARY)

    ax1_twin = ax1.twinx()
    dates_fx = pd.to_datetime(df_fx["date_key"].astype(str), format="%Y%m%d")
    ax1_twin.plot(dates_fx, df_fx["close_value"], color=COLOR_ACCENT, lw=1.5, linestyle="--", label="Tỷ giá USD/VND (Trục phải)")
    ax1_twin.set_ylabel("Tỷ giá USD/VND (VND)", color=COLOR_ACCENT, fontweight="bold", fontsize=10)
    ax1_twin.tick_params(axis="y", labelcolor=COLOR_ACCENT)

    ax1.set_title("A. Giám Sát Thị Trường Tài Chính: VN-Index & Tỷ Giá USD/VND", fontsize=11, fontweight="bold", pad=12, color=COLOR_PRIMARY)
    ax1.grid(True, linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1_twin.spines["top"].set_visible(False)

    # Subplot 2: Sức mạnh tương đối 5 ngành Bluechips
    con = backend.get_connection()
    try:
        df_ret = con.execute("""
            WITH y AS (
                SELECT f.ticker, f.sector_name, d.full_date, f.close,
                       ROW_NUMBER() OVER (PARTITION BY f.ticker ORDER BY d.full_date ASC)  AS rn_first,
                       ROW_NUMBER() OVER (PARTITION BY f.ticker ORDER BY d.full_date DESC) AS rn_last
                FROM fact_vn_bluechips f JOIN dim_date d ON f.date_key = d.date_key
                WHERE d.full_date BETWEEN DATE '2024-01-01' AND DATE '2024-12-31'
            )
            SELECT a.ticker, a.sector_name,
                   (b.close / NULLIF(a.close, 0) - 1) * 100.0 AS ret_pct
            FROM (SELECT * FROM y WHERE rn_first = 1) a
            JOIN (SELECT * FROM y WHERE rn_last = 1) b ON a.ticker = b.ticker
            ORDER BY ret_pct DESC
        """).df()
    finally:
        con.close()
    sectors = [f"{sec} ({tk})" for tk, sec in zip(df_ret["ticker"], df_ret["sector_name"])]
    returns_2024 = df_ret["ret_pct"].round(1).tolist()
    colors = [COLOR_BULLISH if r >= 0 else COLOR_BEARISH for r in returns_2024]

    y_pos = np.arange(len(sectors))
    bars = ax2.barh(y_pos, returns_2024, color=colors, height=0.55, edgecolor="none")
    ax2.axvline(0, color="#64748B", linestyle="--", lw=1)
    span = max(abs(min(returns_2024 + [0])), abs(max(returns_2024 + [0])))
    ax2.set_xlim(min(min(returns_2024), 0) - 0.18 * span, max(max(returns_2024), 0) + 0.15 * span)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(sectors, fontsize=9.5, fontweight="500")
    ax2.invert_yaxis()

    for bar, val in zip(bars, returns_2024):
        x_pos = val + (0.015 * span if val >= 0 else -0.015 * span)
        ax2.text(x_pos, bar.get_y() + bar.get_height()/2, f"{val:+.1f}%", va="center", ha="left" if val >= 0 else "right",
                 fontsize=9, fontweight="bold", color=COLOR_TEXT)

    ax2.set_title("B. Phân Hóa Sức Mạnh Tương Đối 5 Ngành Trụ (YTD 2024)", fontsize=11, fontweight="bold", pad=12, color=COLOR_PRIMARY)
    ax2.set_xlabel("Tỷ suất sinh lời lũy kế (%)", fontsize=10, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.grid(axis="x", linestyle=":", alpha=0.5)

    plt.suptitle("TAB 1 DASHBOARD: KHÁM PHÁ THỊ TRƯỜNG & PHÂN HÓA 5 NHÓM NGÀNH BLUECHIPS", fontsize=13, fontweight="bold", y=0.98, color=COLOR_PRIMARY)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def export_figure_5_governance_tab_view(backend: DashboardBackend, output_path: Path) -> Path:
    """Xuất Hình 5: Khung nhìn Chế độ Quản trị Kỹ thuật (Tab 5 Lakehouse & Tab 6 Tính dừng)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.5), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")
    ax1.set_facecolor("#FFFFFF")
    ax2.set_facecolor("#FFFFFF")

    # Biểu đồ con 1: Bảng tổng hợp 10 bảng Star Schema DuckDB Gold
    df_all = backend.get_gold_table_statistics()
    df_tables = df_all[df_all["Loại"] == "Bảng"].sort_values("Số lượng bản ghi", ascending=False)
    n_tables, n_views = len(df_tables), int((df_all["Loại"] == "View").sum())
    df_stats = df_tables.head(10)
    table_data = []
    for _, row in df_stats.iterrows():
        table_data.append([row["Tên bảng"], f"{int(row['Số lượng bản ghi']):,}", f"{row['Số thuộc tính (Cột)']} cột"])

    ax1.axis("tight")
    ax1.axis("off")
    table = ax1.table(
        cellText=table_data,
        colLabels=["Bảng Dữ Liệu (DuckDB Gold)", "Số Bản Ghi", "Cấu Trúc"],
        loc="center",
        cellLoc="center",
        colColours=[COLOR_PRIMARY, COLOR_PRIMARY, COLOR_PRIMARY],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1.0, 1.8)

    # Định dạng chữ cho dòng tiêu đề bảng
    for (row_idx, col_idx), cell in table.get_celld().items():
        if row_idx == 0:
            cell.get_text().set_color("#FFFFFF")
            cell.get_text().set_fontweight("bold")
        else:
            cell.set_edgecolor("#E2E8F0")

    ax1.set_title(f"A. Hồ Dữ Liệu Gold: {len(df_stats)}/{n_tables} bảng lớn nhất (+{n_views} view)", fontsize=11, fontweight="bold", pad=14, color=COLOR_PRIMARY)

    # Biểu đồ con 2: p-value ADF vs KPSS của phép biến đổi được chọn cho P5 (bảng p3_stationarity_diagnostics)
    con = backend.get_connection()
    try:
        diag = con.execute("""
            SELECT indicator_key, transform_name, adf_pvalue, kpss_pvalue, stationarity_status
            FROM p3_stationarity_diagnostics
            WHERE selected_for_p5
            ORDER BY indicator_key
        """).df()
    finally:
        con.close()
    indicators = diag["indicator_key"].tolist()
    alpha = 0.05
    adf_ok = (diag["adf_pvalue"] < alpha).astype(int).to_numpy()      # Bác bỏ H0 nghiệm đơn vị
    kpss_ok = (diag["kpss_pvalue"] >= alpha).astype(int).to_numpy()   # Không bác bỏ H0 dừng
    matrix = np.array([adf_ok, kpss_ok])
    ax2.imshow(matrix, cmap="RdYlGn", aspect="auto", vmin=-0.4, vmax=1.4)

    ax2.set_xticks(np.arange(len(indicators)))
    ax2.set_xticklabels(indicators, rotation=45, ha="right", fontsize=9, fontweight="bold")
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels(["ADF p (H0: nghiệm đơn vị)", "KPSS p (H0: dừng)"], fontsize=9.5, fontweight="bold")

    pvals = [diag["adf_pvalue"].tolist(), diag["kpss_pvalue"].tolist()]
    for i_row in range(2):
        for j_col in range(len(indicators)):
            pv = pvals[i_row][j_col]
            ok = matrix[i_row, j_col] == 1
            ax2.text(j_col, i_row, f"p={pv:.3f}\n{'Đạt' if ok else 'Không đạt'}", ha="center", va="center",
                     color="#064E3B" if ok else "#7F1D1D", fontsize=7.5, fontweight="bold")

    n_both = int((adf_ok & kpss_ok).sum())
    ax2.set_title(f"B. Chẩn Đoán Tính Dừng (α = {alpha}): {n_both}/{len(indicators)} chuỗi đạt cả ADF và KPSS",
                  fontsize=11, fontweight="bold", pad=14, color=COLOR_PRIMARY)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)

    plt.suptitle("CHẾ ĐỘ QUẢN TRỊ KỸ THUẬT: SỨC KHỎE LAKEHOUSE & KIỂM ĐỊNH THỐNG KÊ", fontsize=13, fontweight="bold", y=0.98, color=COLOR_PRIMARY)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output_path


def main():
    """Chạy tuần tự quá trình xuất toàn bộ 5 biểu đồ minh chứng 300 DPI cho Phần 8."""
    print("=" * 80)
    print("XUAT TOAN BO 5 BIEU DO MAU 300 DPI CHO PHAN 8 (WEB DASHBOARD & STORYTELLING)")
    print(f"Thu muc xuat ban: {OUTPUT_DIR}")
    print("=" * 80)

    backend = DashboardBackend()

    p1 = OUTPUT_DIR / "p08_dashboard_executive_overview.png"
    print(f"-> Dang sinh: {p1.name}...")
    export_figure_1_executive_overview(backend, p1)
    print(f"   [OK] Da luu: {p1} ({p1.stat().st_size / 1024:.1f} KB)")

    p2 = OUTPUT_DIR / "p08_storytelling_flow_architecture.png"
    print(f"-> Dang sinh: {p2.name}...")
    export_figure_2_storytelling_architecture(p2)
    print(f"   [OK] Da luu: {p2} ({p2.stat().st_size / 1024:.1f} KB)")

    p3 = OUTPUT_DIR / "p08_multi_tier_caching_latency.png"
    print(f"-> Dang sinh: {p3.name}...")
    export_figure_3_caching_latency(p3)
    print(f"   [OK] Da luu: {p3} ({p3.stat().st_size / 1024:.1f} KB)")

    p4 = OUTPUT_DIR / "p08_tab_market_and_macro_view.png"
    print(f"-> Dang sinh: {p4.name}...")
    export_figure_4_market_tab_view(backend, p4)
    print(f"   [OK] Da luu: {p4} ({p4.stat().st_size / 1024:.1f} KB)")

    p5 = OUTPUT_DIR / "p08_governance_and_diagnostics_view.png"
    print(f"-> Dang sinh: {p5.name}...")
    export_figure_5_governance_tab_view(backend, p5)
    print(f"   [OK] Da luu: {p5} ({p5.stat().st_size / 1024:.1f} KB)")

    print("=" * 80)
    print("HOAN THANH XUAT TOAN BO 5 BIEU DO MINH CHUNG CHO PHAN 8!")
    print("=" * 80)


if __name__ == "__main__":
    main()
