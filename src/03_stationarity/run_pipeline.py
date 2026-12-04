# ==============================================================================
# TỆP: src/03_stationarity/run_pipeline.py
# PHÂN HỆ: Phần 3 — Biến đổi & Chẩn đoán Tính dừng
# PHỤ TRÁCH: Vũ Hoàng Dương (202416175) | Nhóm 8 — IT5425
# VAI TRÒ: Điểm chạy chính pipeline Phần 3 (Tính dừng & Chẩn đoán).
# ==============================================================================
"""Điểm chạy dòng lệnh cho pipeline kiểm định tính dừng Phần 3."""

from pathlib import Path
import sys

MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parents[1]
if str(MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(MODULE_DIR))

from data_transformation import (  # noqa: E402
    plot_acf_pacf,
    plot_before_after_grid,
    plot_pvalue_heatmap_static,
    run_pipeline,
)


def main() -> None:
    """Chạy toàn bộ pipeline Phần 3, xuất biểu đồ chẩn đoán và in tóm tắt kết quả."""
    result = run_pipeline()
    figure_dir = PROJECT_ROOT / "deliverables" / "figures" / "03_stationarity"
    figures = plot_acf_pacf(result.acf_pacf, figure_dir)
    before_after_fig = plot_before_after_grid(result.transformed_series, result.diagnostics, figure_dir)
    heatmap_fig = plot_pvalue_heatmap_static(result.diagnostics, figure_dir)

    selected = result.diagnostics[result.diagnostics["selected_for_p5"]]
    print("Part 3 stationarity pipeline complete.")
    print(f"Confirmed I(0) series: {len(selected)}")
    if not selected.empty:
        print(selected[["indicator_key", "transform_name", "nobs", "adf_pvalue", "kpss_pvalue"]].to_string(index=False))

    unresolved = result.diagnostics[
        result.diagnostics["stationarity_status"].isin(["inconclusive", "nonstationary", "insufficient_data", "test_error"])
    ]
    if not unresolved.empty:
        print("\nCandidates not confirmed as I(0):")
        print(unresolved[["indicator_key", "transform_name", "stationarity_status"]].to_string(index=False))

    total_figs = len(figures) + 2
    print(f"Figures saved: {total_figs} images in {figure_dir}")
    print(f"  - ACF/PACF plots: {len(figures)} files")
    print(f"  - Before vs After grid: {before_after_fig.name}")
    print(f"  - ADF/KPSS Diagnostic heatmap: {heatmap_fig.name}")
    print("DuckDB outputs: fact_timeseries(diff_value, stationary_value), ")
    print("p3_stationarity_diagnostics, p3_acf_pacf")


if __name__ == "__main__":
    main()
