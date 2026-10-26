"""CLI pipeline Phần 7: xuất mạng lưới, Sankey, biểu đồ kịch bản và bảng số tóm tắt.

    python src/07_scenario_sim_viz/run_scenario_pipeline.py [--out-dir DIR] [--summary PATH] [--fed-total 1.0] [--no-html]

Đầu vào: 4 bảng kết quả của Phần 5 trong Gold (fact_irf, fact_var_forecast, fact_granger_causality,
fact_fevd) và dữ liệu mô hình tháng cho kịch bản Fed. Không ghi gì vào CSDL.
Đầu ra (mặc định deliverables/figures/07_scenario_sim_viz/):
    granger_network_{model}.html  mạng lưới PyVis tương tác, tự chứa (không cần Internet)
    granger_network_{model}.png   bản tĩnh 300 DPI cho LaTeX
    fevd_sankey_{model}.png       Sankey FEVD 300 DPI
    whatif_stress_test.png        so sánh 4 kịch bản trên VN-Index (mô hình ngày)
    whatif_fan_{scenario}.png     Fan Chart động của từng kịch bản khác đường cơ sở
    whatif_fed_path.png           tác động lũy kế của chu kỳ Fed tăng lãi suất (mô hình tháng)
và deliverables/docs/07_p07/scenario_summary.json chứa các con số dùng trong README và báo cáo.
"""

from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from config_p7 import FED_PATH_SLIDER, FIGURE_DIR, HORIZON_UNITS, MODEL_LABELS, PROJECT_ROOT, SANKEY_HORIZON, SCENARIOS, TARGET_INDICATOR
import risk_network
import risk_sankey
import scenario_charts
from scenario_engine import FedPathSimulator, ScenarioEngine, absorption_horizon

SUMMARY_PATH = PROJECT_ROOT / "deliverables" / "docs" / "07_p07" / "scenario_summary.json"
DPI = 300


def _save(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _target_summary(result) -> dict:
    data = result[result["indicator_key"] == TARGET_INDICATOR].sort_values("horizon")
    responses = data["response"].to_numpy()
    peak = int(abs(responses).argmax())
    return {
        "cumulative_pct": round(float(data["cumulative_pct"].iloc[-1]), 3),
        "peak_pct": round(float(responses[peak] * 100), 3),
        "peak_horizon": int(data["horizon"].iloc[peak]),
        "absorption_horizon": absorption_horizon(responses, data["horizon"].to_numpy()),
    }


def run(out_dir: Path = FIGURE_DIR, summary_path: Path | None = SUMMARY_PATH, fed_total: float = 1.0,
        html: bool = True, db_path=None) -> dict:
    out_dir = Path(out_dir)
    files: list[Path] = []
    summary: dict = {"target": TARGET_INDICATOR, "models": {}, "scenarios": {}, "fed_path": {}}

    for model_key in MODEL_LABELS:
        engine = ScenarioEngine(model_key, db_path=db_path)
        service, unit = engine.service, HORIZON_UNITS[model_key]
        edges = risk_network.build_edges(service.granger, service.irf)
        nodes = risk_network.node_metrics(engine.variables, edges)
        source, share = risk_sankey.dominant_external_source(service.fevd, TARGET_INDICATOR, SANKEY_HORIZON)
        summary["models"][model_key] = {
            "variables": engine.variables,
            "edges": [
                {"cause": r.cause_key, "effect": r.effect_key, "f_stat": round(float(r.f_stat), 2),
                 "p_value": float(r.p_value), "sign": int(r.sign)}
                for r in edges.itertuples(index=False)
            ],
            "top_spreader": str(nodes.sort_values(["out_degree", "betweenness"], ascending=False)["indicator_key"].iloc[0]),
            "fevd_top_external": {"source": source, "share_pct": share, "horizon": SANKEY_HORIZON},
        }
        title = f"Mạng lưới nhân quả Granger — {MODEL_LABELS[model_key].lower()}"
        if html:
            files.append(risk_network.save_network_html(
                risk_network.render_network_html(engine.variables, service.granger, service.irf),
                out_dir / f"granger_network_{model_key}.html"))
        files.append(_save(risk_network.plot_network_png(engine.variables, service.granger, service.irf, title),
                           out_dir / f"granger_network_{model_key}.png"))
        files.append(_save(risk_sankey.plot_sankey_png(service.fevd, model_key, unit=unit),
                           out_dir / f"fevd_sankey_{model_key}.png"))

        if model_key == "daily_market":
            table = engine.compare_scenarios(SCENARIOS, TARGET_INDICATOR)
            files.append(_save(scenario_charts.comparator_png(table, TARGET_INDICATOR, unit), out_dir / "whatif_stress_test.png"))
            for key, spec in SCENARIOS.items():
                if not spec["shocks"]:
                    continue
                summary["scenarios"][key] = {"label": spec["label"], "shocks": spec["shocks"],
                                             **_target_summary(engine.simulate(spec["shocks"]))}
                fan = engine.scenario_forecast(spec["shocks"], TARGET_INDICATOR)
                files.append(_save(scenario_charts.fan_chart_png(
                    fan, TARGET_INDICATOR, unit, title=f"Fan Chart kịch bản {spec['label'].lower()} — {TARGET_INDICATOR}"),
                    out_dir / f"whatif_fan_{key}.png"))

    fed = FedPathSimulator(db_path=db_path)
    months = FED_PATH_SLIDER["months"]
    fed_result = fed.simulate(fed_total, months=months)
    summary["fed_path"] = {"total_pp": fed_total, "months": months, **_target_summary(fed_result)}
    files.append(_save(scenario_charts.cumulative_impact_png(
        fed_result, TARGET_INDICATOR, "tháng",
        title=f"Fed tăng {fed_total:g} điểm % trong {months} tháng: tác động lũy kế lên {TARGET_INDICATOR}"),
        out_dir / "whatif_fed_path.png"))

    if summary_path is not None:
        summary_path = Path(summary_path)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        files.append(summary_path)
    return {"files": files, "summary": summary}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Xuất hình và bảng tóm tắt Phần 7")
    parser.add_argument("--out-dir", type=Path, default=FIGURE_DIR)
    parser.add_argument("--summary", type=Path, default=SUMMARY_PATH)
    parser.add_argument("--fed-total", type=float, default=1.0, help="Tổng mức Fed tăng lãi suất (điểm %%)")
    parser.add_argument("--no-html", action="store_true", help="Không xuất HTML mạng lưới")
    args = parser.parse_args(argv)
    import matplotlib
    matplotlib.use("Agg")  # CLI không có giao diện; chỉ đặt backend ở đây, không đổi trong các hàm thư viện
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    output = run(args.out_dir, args.summary, args.fed_total, html=not args.no_html)
    for path in output["files"]:
        print(f"  [OK] {path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path}")
    for key, item in output["summary"]["scenarios"].items():
        print(f"  {item['label']}: VN-Index lũy kế {item['cumulative_pct']:+.2f}%, hấp thụ sau {item['absorption_horizon']} phiên")
    fed = output["summary"]["fed_path"]
    print(f"  Fed +{fed['total_pp']:g} điểm % / {fed['months']} tháng: VN-Index lũy kế {fed['cumulative_pct']:+.2f}% sau 12 tháng")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
