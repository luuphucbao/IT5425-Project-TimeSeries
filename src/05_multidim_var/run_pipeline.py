"""CLI pipeline Phần 5.

    python src/05_multidim_var/run_pipeline.py [--models daily_market monthly_macro] [--no-write] [--no-figures]

Các bước: nạp dữ liệu -> chọn bậc trễ -> fit -> kiểm tra ổn định/phần dư
-> Granger, IRF, FEVD, dự báo -> ghi Gold -> xuất biểu đồ.
"""

from __future__ import annotations
import argparse
import sys
from analytics import fevd_table, forecast_table, granger_matrix, irf_table
from config_p5 import FORECAST_CI_LEVELS, IRF_CI_LEVEL, MODEL_CONFIGS, SIGNIFICANCE_LEVEL
from data_prep import build_model_input
from gold_writer import write_outputs
from var_model import build_model_summary, fit_best_var

def run_model(model_key: str, write: bool = True, db_path=None) -> dict:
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
    written = write_outputs(outputs, model_key, db_path) if write else{}
    return {"summary": summary, "outputs": outputs, "written": written, "results": results}

'''In kết quả và giao diện dòng lệnh'''
def print_summary(run: dict) -> None:
    s = run["summary"]
    lag = s["lag_info"]
    print(f"\n=== {s['model_key']}: VAR({s['lag_order']}) trên {s['variables']}")
    print(f"    Mẫu: {s['sample_start']} -> {s['sample_end']} ({s['nobs']} quan sát)")
    print(f"    Bậc trễ: AIC={lag['aic']} BIC={lag['bic']} HQIC={lag['hqic']} -> chọn {lag['final']} ({lag['reason']})")
    print(f"    Ổn định: {s['is_stable']} (max |lambda| = {s['max_eigen_modulus']:.3f})")
    print(f"    Portmanteau p = {s['whiteness_pvalue']:.4f} -> nhiễu trắng: {s['is_white_noise']}")
    for table, rows in run["written"].items():
        print(f"    Ghi {table}: {rows} dòng")

def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phần 5: VAR, Granger, IRF, FEVD, dự báo")
    parser.add_argument("--models", nargs="+", choices=list(MODEL_CONFIGS), default=list(MODEL_CONFIGS))
    parser.add_argument("--no-write", action="store_true", help="Chạy mô hình nhưng không ghi vào DuckDB Gold")
    return parser.parse_args(argv)

def main(argv=None) -> dict:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args(argv)
    runs = {}
    for model_key in args.models:
        runs[model_key] = run_model(model_key, write= not args.no_write)
        print_summary(runs[model_key])
    return runs

if __name__ == "__main__":
    main()