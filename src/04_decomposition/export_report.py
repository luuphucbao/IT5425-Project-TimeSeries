"""Export the Phase 4 print report from persisted Gold results, read-only."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config_p4 import CHAPTER_PATH, DEFAULT_DB_PATH, FIGURE_DIR, PROJECT_ROOT, REPORT_PATH
from main import _atomic_write_text, build_coverage_table, build_latex_chapter, build_markdown_report
from parametric import polynomial_seasonal_dummy

SDK_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
if str(SDK_DIR) not in sys.path:
    sys.path.insert(0, str(SDK_DIR))
from data_loader import DataLoader


def collect_report_data(loader):
    persisted = loader.get_decomposition_series(indicator_key=None)
    persisted = persisted.loc[
        (persisted["method"] == "STL") & persisted["robust"]
    ].sort_values(["indicator_key", "date"]).reset_index(drop=True)
    if persisted.empty:
        raise ValueError("No persisted robust STL results; obtain the team's Gold snapshot.")
    if persisted.duplicated(["indicator_key", "date"]).any():
        raise ValueError("Multiple STL specifications per date; select a unique result snapshot.")

    chow = loader.get_chow_test_results()
    chow = chow.loc[chow["model"] == "AR(1)"].sort_values(
        ["indicator_key", "event_date"]
    ).reset_index(drop=True)
    events = loader.query("SELECT * FROM dim_events ORDER BY event_date")
    available = set(loader.query("SELECT indicator_key FROM dim_indicator")["indicator_key"])
    metrics, frames, baselines = [], {}, {}

    for key, frame in persisted.groupby("indicator_key", sort=True):
        if frame["period"].nunique() != 1 or frame["frequency"].nunique() != 1:
            raise ValueError(f"Inconsistent decomposition metadata for {key}")
        raw = loader.get_indicator(key, include_ohlcv=False)[["date", "raw_value"]].sort_values("date")
        raw = raw.reset_index(drop=True)
        frame = frame.reset_index(drop=True)
        if not raw["date"].equals(frame["date"]) or not np.array_equal(
            raw["raw_value"].to_numpy(), frame["observed"].to_numpy()
        ):
            raise ValueError(f"Persisted STL and source observations differ for {key}")
        error = frame["observed"] - (
            frame["trend_component"] + frame["seasonal_component"] + frame["residual_component"]
        )
        if not np.allclose(error, frame["reconstruction_error"], atol=1e-10, rtol=0):
            raise ValueError(f"Invalid reconstruction error for {key}")
        if not np.allclose(
            frame["seasonally_adjusted"], frame["observed"] - frame["seasonal_component"],
            atol=1e-10, rtol=0,
        ):
            raise ValueError(f"Invalid seasonally adjusted values for {key}")
        baseline_input = raw.rename(columns={"date": "date_key"}).assign(indicator_key=key)
        baseline = polynomial_seasonal_dummy(baseline_input, period=int(frame["period"].iloc[0]))
        baseline_error = raw["raw_value"] - baseline["parametric_fitted"]
        metrics.append({
            "Indicator": key,
            "Frequency": frame["frequency"].iloc[0],
            "Period": int(frame["period"].iloc[0]),
            "N": len(frame),
            "STL RMSE": float(np.sqrt(np.mean(error**2))),
            "STL MAE": float(np.mean(np.abs(error))),
            "STL Max Error": float(np.max(np.abs(error))),
            "Residual SD": float(frame["residual_component"].std()),
            "Baseline RMSE": float(np.sqrt(np.mean(baseline_error**2))),
            "Baseline MAE": float(np.mean(np.abs(baseline_error))),
        })
        frames[key] = frame
        baselines[key] = baseline

    metrics = pd.DataFrame(metrics)
    coverage = build_coverage_table(available, metrics, {})
    return metrics, chow, coverage, frames, baselines, events


def _save(figure, path):
    figure.savefig(path, dpi=300, facecolor="white", metadata={"Software": "IT5425 Phase 4"})
    plt.close(figure)


def export_print_figures(frames, baselines, chow, events, output_dir):
    for key in ("VNINDEX", "CPI"):
        if key not in frames:
            raise ValueError(f"The authored case studies require persisted {key} data.")
    output_dir.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.18,
    }):
        vn = frames["VNINDEX"]
        figure, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True, layout="constrained")
        for axis, (column, label, color) in zip(axes, [
            ("observed", "Observed", "#4B5563"),
            ("trend_component", "Trend", "#146C94"),
            ("seasonal_component", "Seasonal", "#19735A"),
            ("residual_component", "Residual", "#9D4271"),
        ]):
            axis.plot(vn["date"], vn[column], color=color, linewidth=0.85)
            axis.set_ylabel(f"{label}\n(index points)")
            if column in {"seasonal_component", "residual_component"}:
                axis.axhline(0, color="#555555", linewidth=0.65)
            for row in events.itertuples(index=False):
                axis.axvline(pd.Timestamp(row.event_date), color="#666666", linestyle="--", linewidth=0.65)
        figure.suptitle("VNINDEX | Robust STL, period = 252 observations", fontsize=13)
        axes[-1].set_xlabel("Observation date | dashed lines: candidate event dates")
        _save(figure, output_dir / "vnindex_stl.png")

        base = baselines["VNINDEX"]
        figure, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True, layout="constrained")
        fitted = vn["trend_component"] + vn["seasonal_component"]
        axes[0].plot(vn["date"], vn["observed"], color="#999999", linewidth=0.8, label="Observed")
        axes[0].plot(vn["date"], fitted, color="#146C94", linewidth=1, label="STL: trend + seasonal")
        axes[0].plot(vn["date"], base["parametric_fitted"], color="#AD4978", linewidth=1, label="Polynomial + month dummies")
        axes[0].legend(frameon=False, fontsize=9, loc="upper left")
        axes[0].set_ylabel("Index points")
        axes[1].plot(vn["date"], vn["residual_component"], color="#146C94", linewidth=0.8, label="STL residual")
        axes[1].plot(vn["date"], base["parametric_residual"], color="#AD4978", linewidth=0.8, alpha=0.7, label="Baseline residual")
        axes[1].axhline(0, color="#555555", linewidth=0.65)
        axes[1].set_ylabel("Residual (index points)")
        axes[1].set_xlabel("Observation date")
        axes[1].legend(frameon=False, fontsize=9, loc="lower left")
        figure.suptitle("VNINDEX | In-sample fits and comparable residuals (not a forecast)", fontsize=13)
        _save(figure, output_dir / "vnindex_baseline.png")

        cpi = frames["CPI"].copy()
        cpi["month"] = cpi["date"].dt.month
        cpi["year"] = cpi["date"].dt.year
        figure, axes = plt.subplots(3, 4, figsize=(10, 7), sharex=True, sharey=True, layout="constrained")
        for month, axis in enumerate(axes.flat, 1):
            group = cpi.loc[cpi["month"] == month]
            axis.plot(group["year"], group["seasonal_component"], color="#19735A", marker="o", markersize=3, linewidth=1)
            axis.axhline(0, color="#777777", linewidth=0.65, linestyle="--")
            axis.set_title(f"Month {month:02d}", fontsize=10)
            axis.set_xticks(np.linspace(cpi["year"].min(), cpi["year"].max(), 3, dtype=int))
        figure.supylabel("CPI seasonal component (source index units)")
        figure.supxlabel("Year | common y-scale across all months")
        figure.suptitle("CPI | Seasonal subseries, Robust STL period = 12", fontsize=13)
        _save(figure, output_dir / "cpi_seasonal_subseries.png")

        event_keys = events["event_key"].tolist()
        keys = sorted(frames)
        pivot = chow.pivot(index="indicator_key", columns="event_key", values="p_value").reindex(index=keys, columns=event_keys)
        values = pivot.to_numpy(dtype=float)
        strength = -np.log10(np.maximum(values, np.finfo(float).tiny))
        finite = strength[np.isfinite(strength)]
        upper = max(1.0, float(finite.max())) if len(finite) else 1.0
        figure, axis = plt.subplots(figsize=(10, 6), layout="constrained")
        cmap = plt.get_cmap("YlGnBu").copy()
        cmap.set_bad("#E5E7EB")
        raster = axis.imshow(np.ma.masked_invalid(strength), cmap=cmap, vmin=0, vmax=upper, aspect="auto")
        short_names = {
            "EVT_COVID19_CRASH": "Covid-19",
            "EVT_FED_RATE_HIKE_2022": "Fed hike",
            "EVT_VN_BOND_CRUNCH_2022": "VN bond event",
        }
        labels = [f"{short_names.get(row.event_key, row.event_key)}\n{pd.Timestamp(row.event_date):%Y-%m-%d}" for row in events.itertuples(index=False)]
        axis.set_xticks(range(len(labels)), labels)
        axis.set_yticks(range(len(keys)), keys)
        axis.grid(False)
        for i, j in np.ndindex(values.shape):
            p = values[i, j]
            if np.isnan(p):
                label, color = "NA\ninsufficient sample", "#444444"
            else:
                stars = "**" if p < 0.01 else "*" if p < 0.05 else ""
                label = f"{p:.5f}{stars}"
                color = "white" if strength[i, j] / upper > 0.55 else "#111111"
            axis.text(j, i, label, ha="center", va="center", fontsize=10, color=color)
        figure.colorbar(raster, ax=axis, label="-log10(p-value), unadjusted")
        axis.set_title("Chow AR(1) | * p < 0.05, ** p < 0.01\nNA is not a non-significant test", pad=14)
        _save(figure, output_dir / "chow_pvalues.png")


def export_report(db_path=DEFAULT_DB_PATH):
    db_path = Path(db_path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError("Gold snapshot missing; obtain the team's dataset, do not recrawl.")
    if Path(str(db_path) + ".wal").exists():
        raise RuntimeError("Gold has an active WAL; close writers before exporting a snapshot report.")
    with db_path.open("rb") as source:
        digest_before = hashlib.file_digest(source, "sha256").hexdigest()
    with DataLoader(db_path=db_path, read_only=True) as loader:
        metrics, chow, coverage, frames, baselines, events = collect_report_data(loader)
    export_print_figures(frames, baselines, chow, events, FIGURE_DIR / "report")
    chapter = build_latex_chapter(metrics, chow, coverage)
    report = build_markdown_report(metrics, chow, coverage)
    with db_path.open("rb") as source:
        digest_after = hashlib.file_digest(source, "sha256").hexdigest()
    if digest_before != digest_after:
        raise RuntimeError("Gold changed during report export; retry with a stable snapshot.")
    _atomic_write_text(CHAPTER_PATH, chapter)
    _atomic_write_text(REPORT_PATH, report)
    evidence = {
        "source_file": db_path.name,
        "source_sha256": digest_before,
        "database_unchanged": True,
        "source_note": "Local persisted snapshot; hash does not certify the team's distributed snapshot.",
        "stl_refitted": False,
        "metrics": metrics.to_dict(orient="records"),
        "coverage": coverage.to_dict(orient="records"),
        "chow_rows": len(chow),
        "significant_05_unadjusted": int((chow["p_value"] < 0.05).sum()),
        "significant_01_unadjusted": int((chow["p_value"] < 0.01).sum()),
        "date_ranges": {key: {"start": str(frame["date"].min().date()), "end": str(frame["date"].max().date())} for key, frame in frames.items()},
        "print_figures": sorted(path.name for path in (FIGURE_DIR / "report").glob("*.png")),
    }
    _atomic_write_text(REPORT_PATH.with_name("report_evidence.json"), json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
    print(f"Report exported: {len(metrics)} indicators, {int(metrics['N'].sum())} rows, {len(chow)} Chow tests; Gold unchanged.")
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DB_PATH)
    export_report(parser.parse_args().database)
