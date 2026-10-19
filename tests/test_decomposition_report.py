"""Report provenance, read-only export and rejection of inconsistent results."""

import hashlib
from pathlib import Path
import sys

import duckdb
import numpy as np
import pandas as pd
from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "04_decomposition"))
import export_report as report


@pytest.fixture
def snapshot(tmp_path):
    frames = []
    for key, dates, period in (
        ("VNINDEX", pd.bdate_range("2019-01-01", periods=600), 252),
        ("CPI", pd.date_range("2015-01-01", periods=120, freq="MS"), 12),
    ):
        t = np.arange(len(dates), dtype=float)
        trend = 100 + 0.2 * t
        seasonal = np.sin(2 * np.pi * t / period)
        residual = 0.05 * np.cos(t)
        observed = trend + seasonal + residual
        frames.append(pd.DataFrame({
            "date_key": dates, "indicator_key": key,
            "frequency": "daily" if period == 252 else "monthly",
            "period": period, "method": "STL", "robust": True,
            "observed": observed, "trend_component": trend,
            "seasonal_component": seasonal, "residual_component": residual,
            "seasonally_adjusted": observed - seasonal,
            "reconstruction_error": observed - (trend + seasonal + residual),
        }))
    decomposed = pd.concat(frames, ignore_index=True)
    dates = pd.DataFrame({"full_date": sorted(decomposed["date_key"].unique())})
    dates["date_key"] = np.arange(len(dates)) + 1
    source = decomposed.rename(columns={"date_key": "full_date", "observed": "raw_value"})
    source = source.merge(dates, on="full_date")[["date_key", "indicator_key", "raw_value"]]
    source = source.assign(log_value=np.nan, daily_return=np.nan, log_return=np.nan, volume=np.nan)
    indicators = pd.DataFrame({"indicator_key": ["VNINDEX", "CPI"]})
    events = pd.DataFrame({
        "event_key": ["EVT_COVID19_CRASH", "EVT_FED_RATE_HIKE_2022", "EVT_VN_BOND_CRUNCH_2022"],
        "event_date": pd.to_datetime(["2020-03-11", "2022-03-16", "2022-10-06"]),
    })
    chow = pd.DataFrame([{
        "indicator_key": "VNINDEX", "event_key": "EVT_COVID19_CRASH",
        "event_date": pd.Timestamp("2020-03-11"), "target": "daily_return",
        "model": "AR(1)", "f_stat": 0.4, "p_value": 0.67,
        "df1": 2, "df2": 594, "n_before": 300, "n_after": 298,
        "significant_05": False, "significant_01": False,
    }])
    path = tmp_path / "source.duckdb"
    with duckdb.connect(str(path)) as con:
        for name, frame in {
            "dim_date": dates, "dim_indicator": indicators, "dim_events": events,
            "fact_timeseries": source, "fact_decomposition": decomposed, "fact_chow_test": chow,
        }.items():
            con.register("fixture_input", frame)
            con.execute(f'CREATE TABLE "{name}" AS SELECT * FROM fixture_input')
            con.unregister("fixture_input")
    return path


def test_report_export_preserves_gold_and_renders_real_counts(snapshot, tmp_path, monkeypatch):
    output = tmp_path / "output"
    monkeypatch.setattr(report, "FIGURE_DIR", output / "figures")
    monkeypatch.setattr(report, "CHAPTER_PATH", output / "chapter.tex")
    monkeypatch.setattr(report, "REPORT_PATH", output / "report.md")
    before = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    evidence = report.export_report(snapshot)
    assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == before
    assert evidence["source_sha256"] == before
    assert evidence["chow_rows"] == 1
    assert evidence["stl_refitted"] is False
    assert len(evidence["metrics"]) == 2
    chapter = (output / "chapter.tex").read_text(encoding="utf-8")
    assert "2/8" in chapter and "INCOMPLETE\\_UPSTREAM" in chapter
    assert "720" in chapter
    assert "@@" not in chapter
    assert chapter.count(r"\subsection{Câu hỏi ") == 5
    assert chapter.count(r"\includegraphics") == 4
    assert "0.670000" in chapter
    figures = list((output / "figures" / "report").glob("*.png"))
    assert len(figures) == 4
    for path in figures:
        with Image.open(path) as image:
            assert min(image.size) >= 1800
            assert image.info["dpi"][0] == pytest.approx(300, abs=0.1)


def test_report_rejects_drift_from_source_observations(snapshot):
    with duckdb.connect(str(snapshot)) as con:
        con.execute("UPDATE fact_timeseries SET raw_value = raw_value + 1 WHERE indicator_key='VNINDEX'")
    with report.DataLoader(db_path=snapshot, read_only=True) as loader:
        with pytest.raises(ValueError, match="source observations differ"):
            report.collect_report_data(loader)


def test_report_rejects_invalid_adjustment(snapshot):
    with duckdb.connect(str(snapshot)) as con:
        con.execute("UPDATE fact_decomposition SET seasonally_adjusted=0 WHERE indicator_key='CPI'")
    with report.DataLoader(db_path=snapshot, read_only=True) as loader:
        with pytest.raises(ValueError, match="Invalid seasonally adjusted"):
            report.collect_report_data(loader)
