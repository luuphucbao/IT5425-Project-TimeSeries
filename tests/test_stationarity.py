from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DE_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
P3_DIR = PROJECT_ROOT / "src" / "03_stationarity"
for directory in (str(PROJECT_ROOT), str(DE_DIR), str(P3_DIR)):
    if directory not in sys.path:
        sys.path.insert(0, directory)

from data_transformation import (  # noqa: E402
    analyze_series,
    calculate_acf_pacf,
    calculate_transformations,
    run_pipeline,
    test_stationarity as run_stationarity_tests,
)
from data_loader import DataLoader  # noqa: E402


def test_calculate_transformations_distinguishes_raw_and_log_difference():
    values = pd.Series([100.0, 110.0, 121.0])

    transformed = calculate_transformations(values)

    assert np.isnan(transformed.loc[0, "diff_value"])
    assert transformed.loc[1, "diff_value"] == pytest.approx(10.0)
    assert transformed.loc[2, "diff_value"] == pytest.approx(11.0)
    assert transformed.loc[1, "log_diff_value"] == pytest.approx(np.log(1.1))
    assert transformed.loc[1, "log_diff_value"] != pytest.approx(transformed.loc[1, "diff_value"])


def test_adf_kpss_identify_stationary_noise_and_nonstationary_random_walk():
    rng = np.random.default_rng(5425)
    white_noise = pd.Series(rng.normal(size=600))
    random_walk = pd.Series(50 + np.cumsum(rng.normal(size=600)))

    stationary = run_stationarity_tests(white_noise)
    nonstationary = run_stationarity_tests(random_walk)

    assert stationary["stationarity_status"] == "stationary"
    assert nonstationary["stationarity_status"] == "nonstationary"


def test_acf_pacf_include_requested_bartlett_threshold():
    values = pd.Series(np.random.default_rng(5).normal(size=100))

    output = calculate_acf_pacf(values, max_lags=10)

    assert len(output) == 11
    assert output.loc[0, "acf_value"] == pytest.approx(1.0)
    assert output["bartlett_lower"].iloc[0] == pytest.approx(-1.96 / 10)
    assert output["bartlett_upper"].iloc[0] == pytest.approx(1.96 / 10)


def _create_test_database(db_path: Path, values: np.ndarray) -> None:
    connection = duckdb.connect(str(db_path))
    try:
        connection.execute("CREATE TABLE dim_date (date_key INTEGER, full_date DATE);")
        connection.execute("CREATE TABLE dim_indicator (indicator_key VARCHAR, frequency VARCHAR);")
        connection.execute(
            """
            CREATE TABLE fact_timeseries (
                date_key INTEGER,
                indicator_key VARCHAR,
                raw_value DOUBLE,
                log_value DOUBLE,
                daily_return DOUBLE,
                log_return DOUBLE,
                volume BIGINT,
                PRIMARY KEY (date_key, indicator_key)
            );
            """
        )
        dates = pd.date_range("2000-01-01", periods=len(values), freq="D")
        date_rows = [
            (int(date.strftime("%Y%m%d")), date.date())
            for date in dates
        ]
        fact_rows = [
            (int(date.strftime("%Y%m%d")), "SYNTH", float(value), np.log(value), None, None, None)
            for date, value in zip(dates, values)
        ]
        connection.executemany("INSERT INTO dim_date VALUES (?, ?);", date_rows)
        connection.execute("INSERT INTO dim_indicator VALUES ('SYNTH', 'Daily');")
        connection.executemany("INSERT INTO fact_timeseries VALUES (?, ?, ?, ?, ?, ?, ?);", fact_rows)
    finally:
        connection.close()


def test_pipeline_persists_selected_i0_series_and_diagnostics(tmp_path):
    rng = np.random.default_rng(42)
    innovations = rng.normal(size=500)
    levels = 100.0 + np.cumsum(innovations)
    db_path = tmp_path / "stationarity_test.duckdb"
    _create_test_database(db_path, levels)

    result = run_pipeline(
        db_path=db_path,
        candidate_map={"SYNTH": ("raw_value", "diff_value")},
    )

    selected = result.diagnostics[result.diagnostics["selected_for_p5"]]
    assert selected["transform_name"].tolist() == ["diff_value"]
    assert set(result.acf_pacf["transform_name"]) == {"diff_value"}

    with DataLoader(db_path=db_path) as loader:
        fact = loader.query(
            "SELECT diff_value, stationary_value FROM fact_timeseries ORDER BY date_key;"
        )
        handoff = loader.get_stationary_series(["SYNTH"])
        diagnostic_count = loader.query(
            "SELECT COUNT(*) AS n FROM p3_stationarity_diagnostics;"
        ).iloc[0]["n"]
        acf_count = loader.query("SELECT COUNT(*) AS n FROM p3_acf_pacf;").iloc[0]["n"]

    assert pd.isna(fact.loc[0, "diff_value"])
    assert fact["stationary_value"].notna().sum() == len(levels) - 1
    assert len(handoff) == len(levels) - 1
    assert set(handoff["transform_name"]) == {"diff_value"}
    assert diagnostic_count == 2
    assert acf_count > 0


def test_unconfirmed_series_is_not_exposed_to_part5():
    dates = pd.date_range("2000-01-01", periods=120, freq="D")
    values = 20.0 + np.cumsum(np.random.default_rng(9).normal(size=len(dates)))
    source = pd.DataFrame(
        {
            "date_key": [int(date.strftime("%Y%m%d")) for date in dates],
            "full_date": dates,
            "indicator_key": "WALK",
            "raw_value": values,
            "log_value": np.log(values),
        }
    )

    result = analyze_series(source, candidate_map={"WALK": ("raw_value",)})

    assert result.diagnostics["selected_for_p5"].sum() == 0
    assert result.transformed_series["stationary_value"].isna().all()
