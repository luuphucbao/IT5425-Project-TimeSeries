"""CLI pipeline Phần 5.

    python src/05_multidim_var/run_pipeline.py [--models daily_market monthly_macro] [--no-write] [--no-figures]

Các bước: nạp dữ liệu -> chọn bậc trễ -> fit -> kiểm tra ổn định/phần dư
-> Granger, IRF, FEVD, dự báo -> ghi Gold -> xuất biểu đồ.
"""

from __future__ import annotations
import argparse
import sys
from config_p5 import FIGURE_DIR, FORECAST_CI_LEVELS, IRF_CI_LEVEL, MODEL_CONFIGS, SIGNIFICANCE_LEVEL
from data_prep import build_model_input
from gold_writer import write_outputs
from var_model import build_model_summary, fit_best_var
from visualizations import (
    plot_fan_chart,
    plot_fevd_stacked_area,
    plot_granger_heatmap,
    plot_irf_grid,
    plot_unit_circle,
    save_png,
)
from analytics import fevd_table, forecast_table, granger_matrix, irf_table, ordering_sensitivity

TARGET_INDICATOR = "VNINDEX"
FAN_HISTORY_POINTS = 36

def run_model(model_key: str, write: bool = True, figures:bool = True, db_path=None) -> dict:
    #Chạy toàn bộ pipeline cho 1 cấu hình mô hình
    model_input = build_model_input(model_key)
    config = model_input["config"]
    horizon = config["horizon"]
    results, lag_info = fit_best_var(model_input["endog"], config["maxlags"], model_input["exog"])
    summary = build_model_summary(model_key, results, lag_info)

    outputs = {
        "fact_var_forecast": forecast_table(results, model_key, horizon, FORECAST_CI_LEVELS),
        "fact_granger_causality": granger_matrix(results, model_key, SIGNIFICANCE_LEVEL),
        "fact_fevd": fevd_table(results, model_key, horizon),
        "fact_irf": irf_table(results, model_key, horizon, IRF_CI_LEVEL),
    }
    sensitivity = ordering_sensitivity(
        model_input["endog"], model_input["exog"], results.k_ar, TARGET_INDICATOR, horizon
    )
    exog_keys = [] if model_input["exog"] is None else list(model_input["exog"].columns)
    written = write_outputs(outputs, model_key, db_path) if write else {}
    figure_paths = export_figures(model_key, model_input["endog"], results, outputs) if figures else []
    return {"summary": summary, "outputs": outputs, "written": written, "results": results, "figures": figure_paths,
            "sensitivity": sensitivity, "exog_keys": exog_keys}


def export_figures(model_key: str, endog, results, outputs: dict, out_dir=FIGURE_DIR) -> list:
    """Xuất toàn bộ biểu đồ PNG 300 DPI của một mô hình vào deliverables/figures/05_multidim_var/."""
    names = list(results.names)
    forecast = outputs["fact_var_forecast"]
    granger = outputs["fact_granger_causality"].pivot(index="cause_key", columns="effect_key", values="p_value")

    paths = []
    for key in names:
        fig = plot_fan_chart(
            endog[key].iloc[-FAN_HISTORY_POINTS:],
            forecast[forecast["indicator_key"] == key],
            key,
            "Giá trị chuỗi dừng I(0)",
        )
        paths.append(save_png(fig, out_dir, f"var_fan_chart_{key}_{model_key}.png"))

    fevd_fig = plot_fevd_stacked_area(outputs["fact_fevd"], TARGET_INDICATOR)
    paths.append(save_png(fevd_fig, out_dir, f"fevd_stacked_area_{model_key}.png"))

    granger_fig = plot_granger_heatmap(granger.reindex(index=names, columns=names))
    paths.append(save_png(granger_fig, out_dir, f"granger_heatmap_{model_key}.png"))

    irf_fig = plot_irf_grid(outputs["fact_irf"], TARGET_INDICATOR)
    paths.append(save_png(irf_fig, out_dir, f"irf_impulse_response_{model_key}.png"))

    circle_fig = plot_unit_circle(1 / results.roots)
    paths.append(save_png(circle_fig, out_dir, f"unit_circle_{model_key}.png"))
    return paths

'''In kết quả và giao diện dòng lệnh'''
def print_summary(run: dict) -> None:
    s = run["summary"]
    lag = s["lag_info"]
    print(f"\n=== {s['model_key']}: VAR({s['lag_order']}) trên {s['variables']}")
    print(f"    Mẫu: {s['sample_start']} -> {s['sample_end']} ({s['nobs']} quan sát)")
    print(f"    Bậc trễ: AIC={lag['aic']} BIC={lag['bic']} HQIC={lag['hqic']} -> chọn {lag['final']} ({lag['reason']})")
    print(f"    Ổn định: {s['is_stable']} (max |lambda| = {s['max_eigen_modulus']:.3f})")
    print(f"    Portmanteau p = {s['whiteness_pvalue']:.4f} -> nhiễu trắng: {s['is_white_noise']}")
    print(f"    Ngoại sinh: {run['exog_keys']}")
    print(f"    Độ nhạy thứ tự Cholesky - FEVD của {TARGET_INDICATOR} tại h cuối (%):")
    table = (run["sensitivity"] * 100).round(1).to_string()
    print("\n".join("        " + line for line in table.splitlines()))

    for table, rows in run["written"].items():
        print(f"    Ghi {table}: {rows} dòng")
    if run["figures"]:
        print(f"    Xuất {len(run['figures'])} biểu đồ PNG vào {run['figures'][0].parent}")

def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phần 5: VAR, Granger, IRF, FEVD, dự báo")
    parser.add_argument("--models", nargs="+", choices=list(MODEL_CONFIGS), default=list(MODEL_CONFIGS))
    parser.add_argument("--no-write", action="store_true", help="Chạy mô hình nhưng không ghi vào DuckDB Gold")
    parser.add_argument("--no-figures", action="store_true", help="Không xuất biểu đồ PNG")
    return parser.parse_args(argv)

def main(argv=None) -> dict:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    runs = {}
    for model_key in args.models:
        runs[model_key] = run_model(model_key, write=not args.no_write, figures=not args.no_figures)
        print_summary(runs[model_key])
    return runs

if __name__ == "__main__":
    main()