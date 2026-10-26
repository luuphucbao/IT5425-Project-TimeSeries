"""Focused checks for the Part 3 interactive figures and DuckDB handoff."""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
P3_DIR = PROJECT_ROOT / "src" / "03_stationarity"
if str(P3_DIR) not in sys.path:
    sys.path.insert(0, str(P3_DIR))

from data_transformation import run_pipeline  # noqa: E402
from stationarity_visualization import (  # noqa: E402
    build_before_after_chart,
    build_correlogram_chart,
    build_pvalue_heatmap,
    load_dashboard_data,
    prepare_comparison_data,
    prepare_correlogram_data,
)


def test_before_after_and_correlogram_retain_dates_and_bartlett_band():
    dates = pd.date_range("2020-01-01", periods=80, freq="D")
    values = 100 + np.cumsum(np.random.default_rng(7).normal(size=len(dates)))
    source = pd.DataFrame(
        {
            "date": dates,
            "indicator_key": "TEST",
            "raw_value": values,
            "stationary_value": np.r_[np.nan, np.diff(values)],
        }
    )

    comparison = prepare_comparison_data(source, "TEST", "diff_value")
    coefficients = prepare_correlogram_data(
        comparison, pd.DataFrame(), "TEST", "diff_value", max_lags=12
    )
    line_fig = build_before_after_chart(comparison, "TEST", "diff_value", unit="điểm")
    acf_fig = build_correlogram_chart(coefficients, "TEST", "diff_value")

    assert len(comparison) == 80
    assert pd.isna(comparison["transformed_value"].iloc[0])
    assert comparison["transformed_value"].iloc[1] == pytest.approx(values[1] - values[0])
    assert len(line_fig.data) == 2
    assert len(acf_fig.data) == 2
    assert int(coefficients["nobs"].iloc[0]) == 79
    assert coefficients["bartlett_upper"].iloc[0] == pytest.approx(1.96 / np.sqrt(79))
    assert sum(shape.type == "rect" for shape in acf_fig.layout.shapes) == 2
    assert any(
        shape.line.dash == "dash" for shape in acf_fig.layout.shapes if shape.type == "line"
    )


def test_heatmap_colors_adf_and_kpss_in_their_opposite_directions():
    diagnostics = pd.DataFrame(
        [
            {
                "indicator_key": "A",
                "transform_name": "diff_value",
                "adf_pvalue": 0.01,
                "kpss_pvalue": 0.10,
                "nobs": 120,
                "stationarity_status": "stationary",
                "selected_for_p5": True,
            },
            {
                "indicator_key": "B",
                "transform_name": "raw_value",
                "adf_pvalue": 0.50,
                "kpss_pvalue": 0.10,
                "nobs": 120,
                "stationarity_status": "inconclusive",
                "selected_for_p5": False,
            },
            {
                "indicator_key": "C",
                "transform_name": "raw_value",
                "adf_pvalue": np.nan,
                "kpss_pvalue": np.nan,
                "nobs": 5,
                "stationarity_status": "insufficient_data",
                "selected_for_p5": False,
            },
        ]
    )

    fig = build_pvalue_heatmap(diagnostics)

    assert fig.data[0].type == "heatmap"
    assert [list(row) for row in fig.data[0].z] == [[2, 2], [1, 2], [0, 0]]
    assert "★" in fig.data[0].y[0]
    assert fig.data[0].text[0][0] == "0.0100"


def test_dashboard_reads_pipeline_results_from_a_temporary_database(tmp_path):
    db_path = tmp_path / "p3_visualization.duckdb"
    values = 100 + np.cumsum(np.random.default_rng(18).normal(size=300))
    dates = pd.date_range("2020-01-01", periods=len(values), freq="D")
    with duckdb.connect(str(db_path)) as connection:
        connection.execute("CREATE TABLE dim_date (date_key INTEGER, full_date DATE);")
        connection.execute(
            "CREATE TABLE dim_indicator "
            "(indicator_key VARCHAR, indicator_name VARCHAR, frequency VARCHAR, unit VARCHAR);"
        )
        connection.execute(
            "CREATE TABLE fact_timeseries "
            "(date_key INTEGER, indicator_key VARCHAR, raw_value DOUBLE, log_value DOUBLE, "
            "PRIMARY KEY (date_key, indicator_key));"
        )
        connection.execute("INSERT INTO dim_indicator VALUES ('TEST', 'Test series', 'Daily', 'point');")
        connection.executemany(
            "INSERT INTO dim_date VALUES (?, ?);",
            [(int(date.strftime("%Y%m%d")), date.date()) for date in dates],
        )
        connection.executemany(
            "INSERT INTO fact_timeseries VALUES (?, 'TEST', ?, ?);",
            [
                (int(date.strftime("%Y%m%d")), float(value), float(np.log(value)))
                for date, value in zip(dates, values)
            ],
        )

    run_pipeline(db_path=db_path, candidate_map={"TEST": ("raw_value", "diff_value")})
    loaded = load_dashboard_data(db_path)
    selected = loaded.diagnostics.loc[loaded.diagnostics["selected_for_p5"]].iloc[0]

    assert selected["transform_name"] == "diff_value"
    assert len(loaded.series) == len(values)
    assert loaded.series["stationary_value"].notna().sum() == len(values) - 1
    assert not loaded.acf_pacf.empty



def test_load_dashboard_data_on_real_database():
    real_db = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
    if not real_db.exists():
        pytest.skip("DuckDB gold database not found, skipping real db test.")

    loaded = load_dashboard_data(real_db)

    assert len(loaded.series["indicator_key"].unique()) == 11
    assert len(loaded.diagnostics["indicator_key"].unique()) == 11
    assert not loaded.acf_pacf.empty
    selected_count = (loaded.diagnostics["selected_for_p5"] == True).sum()  # noqa: E712
    assert selected_count == 10


def test_deliverable_figures_exist_and_meet_requirements():
    fig_dir = PROJECT_ROOT / "deliverables" / "figures" / "03_stationarity"
    if not fig_dir.exists():
        pytest.skip("Figures directory does not exist yet.")

    expected_files = [
        "p3_before_after_comparison.png",
        "p3_adf_kpss_heatmap.png",
        "p3_acf_pacf_vnindex.png",
        "p3_acf_pacf_sp500.png",
        "p3_acf_pacf_oil_wti.png",
        "p3_acf_pacf_us10y.png",
        "p3_acf_pacf_dxy.png",
        "p3_acf_pacf_usdvnd.png",
        "p3_acf_pacf_cpi.png",
        "p3_acf_pacf_indpro.png",
        "p3_acf_pacf_vn_cpi.png",
        "p3_acf_pacf_vn_rate.png",
    ]

    for fname in expected_files:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Thiếu file biểu đồ {fname}"
        assert fpath.stat().st_size > 5000, f"File {fname} rỗng hoặc kích thước quá nhỏ"
