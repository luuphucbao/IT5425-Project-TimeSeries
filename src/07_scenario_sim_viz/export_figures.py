# ==============================================================================
# TỆP: src/07_scenario_sim_viz/export_figures.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Xuất biểu đồ tĩnh What-if, PyVis và Sankey cho Báo cáo LaTeX Phần 7.
# ==============================================================================
# export_figures.py - Xuất bản bộ ảnh đồ họa 300 DPI phục vụ báo cáo LaTeX
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Claus Wilke, Edward Tufte, Stephen Few

import sys
from pathlib import Path
from typing import List
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parents[1]
DELIVERABLES_DIR = PROJECT_ROOT / "deliverables"
OUTPUT_DIR = DELIVERABLES_DIR / "figures" / "07_scenario_sim_viz"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for p in [str(CURRENT_DIR), str(PROJECT_ROOT)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from data_access import ScenarioDataAccessor
from network_graph import plot_static_network_graph
from sankey_diagram import build_fevd_sankey_chart
from whatif_engine import (
    run_whatif_simulation,
    build_scenario_fan_chart,
    build_scenario_comparator,
)


def export_granger_network_figure(accessor: ScenarioDataAccessor, output_dir: Path = OUTPUT_DIR) -> Path:
    """Xuất biểu đồ 1: Đồ thị mạng lưới quan hệ nhân quả Granger 300 DPI."""
    out_path = output_dir / "p07_granger_risk_network.png"
    print(f"-> Dang sinh do thi mang luoi Granger Network: {out_path.name}...")

    df_granger = accessor.load_granger_causality(model_frequency="MONTHLY", max_p_value=0.05)
    df_irf = accessor.load_irf_curves(model_frequency="MONTHLY")

    fig = plot_static_network_graph(
        df_granger=df_granger,
        df_irf=df_irf,
        p_threshold=0.05,
        output_path=out_path,
    )
    plt.close(fig)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_fevd_sankey_figure(accessor: ScenarioDataAccessor, output_dir: Path = OUTPUT_DIR) -> Path:
    """Xuất biểu đồ 2: Sơ đồ dòng chảy lan truyền rủi ro FEVD Sankey Diagram."""
    out_path = output_dir / "p07_fevd_impact_sankey.png"
    print(f"-> Dang sinh so do Sankey FEVD: {out_path.name}...")

    df_fevd = accessor.load_fevd_matrix(model_frequency="MONTHLY", horizon=12)
    fig = build_fevd_sankey_chart(
        df_fevd=df_fevd,
        horizon=12,
        target_vars=["VNINDEX", "SP500", "USDVND"],
        min_share=0.02,
        height=620,
    )
    fig.write_image(str(out_path), width=1280, height=640, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_fan_chart_hawkish_figure(accessor: ScenarioDataAccessor, output_dir: Path = OUTPUT_DIR) -> Path:
    """Xuất biểu đồ 3: Fan Chart kịch bản Fed thắt chặt tiền tệ quyết liệt (Hawkish Fed)."""
    out_path = output_dir / "p07_whatif_fan_chart_hawkish.png"
    print(f"-> Dang sinh Fan Chart kịch ban Hawkish Fed: {out_path.name}...")

    service = accessor.get_var_service(model_key="MONTHLY")
    shocks = {"FEDFUNDS": 1.0, "DXY": 5.0, "USDVND": 3.0, "VN_RATE": 1.0}

    df_sim = run_whatif_simulation(service=service, shocks=shocks, target_var="VNINDEX", horizon=12)
    fig = build_scenario_fan_chart(
        df_sim=df_sim,
        target_var="VNINDEX",
        mode="level",
        scenario_name="Kịch bản Fed Diều hâu (+100 bps)",
        height=600,
    )
    fig.write_image(str(out_path), width=1280, height=620, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_fan_chart_oil_shock_figure(accessor: ScenarioDataAccessor, output_dir: Path = OUTPUT_DIR) -> Path:
    """Xuất biểu đồ 4: Fan Chart kịch bản cú sốc giá dầu thế giới tăng mạnh (+35%)."""
    out_path = output_dir / "p07_whatif_fan_chart_oil_shock.png"
    print(f"-> Dang sinh Fan Chart kịch ban Cu soc Gia dau: {out_path.name}...")

    service = accessor.get_var_service(model_key="MONTHLY")
    shocks = {"OIL_WTI": 35.0, "FEDFUNDS": 0.50, "CPI": 1.0}

    df_sim = run_whatif_simulation(service=service, shocks=shocks, target_var="VNINDEX", horizon=12)
    fig = build_scenario_fan_chart(
        df_sim=df_sim,
        target_var="VNINDEX",
        mode="level",
        scenario_name="Kịch bản Cú sốc Năng lượng (+35% Dầu WTI)",
        height=600,
    )
    fig.write_image(str(out_path), width=1280, height=620, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_scenario_comparison_figure(accessor: ScenarioDataAccessor, output_dir: Path = OUTPUT_DIR) -> Path:
    """Xuất biểu đồ 5: Đối chiếu đa kịch bản chính sách trên VN-Index."""
    out_path = output_dir / "p07_scenario_comparison_grid.png"
    print(f"-> Dang sinh Khung nhin Doi chieu Da kịch ban: {out_path.name}...")

    service = accessor.get_var_service(model_key="MONTHLY")
    fig = build_scenario_comparator(service=service, target_var="VNINDEX", horizon=12, height=540)
    fig.write_image(str(out_path), width=1280, height=580, scale=2)
    print(f"   [OK] Da luu: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")
    return out_path


def export_all_figures(output_dir: Path = OUTPUT_DIR) -> List[Path]:
    """Xuất toàn bộ 5 biểu đồ mẫu xuất bản của Phần 7."""
    print("=" * 80)
    print("XUAT TOAN BO 5 BIEU DO MAU XUAT BAN PHAN 7 (WHAT-IF ENGINE & RISK NETWORK)")
    print(f"Thu muc dich: {output_dir}")
    print("=" * 80)

    accessor = ScenarioDataAccessor()

    f1 = export_granger_network_figure(accessor, output_dir)
    f2 = export_fevd_sankey_figure(accessor, output_dir)
    f3 = export_fan_chart_hawkish_figure(accessor, output_dir)
    f4 = export_fan_chart_oil_shock_figure(accessor, output_dir)
    f5 = export_scenario_comparison_figure(accessor, output_dir)

    results = [f1, f2, f3, f4, f5]
    print("=" * 80)
    print("HOAN THANH XUAT TOAN BO 5 BIEU DO CHUAN CHO PHAN 7!")
    for i, f in enumerate(results, 1):
        print(f"{i}. {f.name}")
    print("=" * 80)
    return results


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    export_all_figures()
