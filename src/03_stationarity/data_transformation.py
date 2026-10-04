"""Transform and diagnose the project's time series for Part 3.

This module keeps source observations intact, writes derived values to the Gold
Fact table, and only exposes a selected series to downstream models when both
ADF and KPSS support stationarity at the configured significance level.
"""

from __future__ import annotations

import sys
import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, acf, kpss, pacf


MODULE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parents[1]
DATA_ENGINEERING_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
for _path in (str(PROJECT_ROOT), str(DATA_ENGINEERING_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from data_loader import DataLoader  # noqa: E402


ALPHA = 0.05
MIN_TEST_OBSERVATIONS = 20
DEFAULT_MAX_LAGS = 20

# Candidate order is least destructive first. Tests are run for every listed
# candidate; the first candidate passing both tests becomes the P5 handoff.
TRANSFORM_CANDIDATES: dict[str, tuple[str, ...]] = {
    "VNINDEX": ("raw_value", "log_value", "log_diff_value"),
    "SP500": ("raw_value", "log_value", "log_diff_value"),
    "OIL_WTI": ("raw_value", "log_value", "log_diff_value"),
    "US10Y": ("raw_value", "diff_value"),
    "DXY": ("raw_value", "log_value", "log_diff_value"),
    "CPI": ("raw_value", "log_value", "log_diff_value", "log_diff2_value"),
    "FEDFUNDS": ("raw_value", "diff_value"),
    "INDPRO": ("raw_value", "log_value", "log_diff_value"),
}

DIAGNOSTIC_COLUMNS = [
    "indicator_key",
    "transform_name",
    "sample_start",
    "sample_end",
    "nobs",
    "alpha",
    "adf_statistic",
    "adf_pvalue",
    "adf_lags",
    "kpss_statistic",
    "kpss_pvalue",
    "kpss_lags",
    "stationarity_status",
    "selected_for_p5",
    "error_message",
]

ACF_PACF_COLUMNS = [
    "indicator_key",
    "transform_name",
    "lag",
    "nobs",
    "acf_value",
    "pacf_value",
    "bartlett_lower",
    "bartlett_upper",
]


@dataclass
class StationarityPipelineResult:
    """In-memory outputs produced by :func:`run_pipeline` or analysis helpers."""

    transformed_series: pd.DataFrame
    diagnostics: pd.DataFrame
    acf_pacf: pd.DataFrame


def calculate_transformations(raw_values: pd.Series) -> pd.DataFrame:
    """Return standard log/difference candidates for one ordered series.

    The input index is preserved. Non-positive values have no log; differencing
    is calculated only between adjacent observations in this input series.
    """

    raw = pd.to_numeric(raw_values, errors="coerce").astype("float64")
    raw = raw.replace([np.inf, -np.inf], np.nan)
    log_level = np.log(raw.where(raw > 0))
    diff_value = raw.diff()
    log_diff_value = log_level.diff()

    return pd.DataFrame(
        {
            "raw_value": raw,
            "log_value": log_level,
            "diff_value": diff_value,
            "log_diff_value": log_diff_value,
            "diff2_value": diff_value.diff(),
            "log_diff2_value": log_diff_value.diff(),
        },
        index=raw_values.index,
    )


def _clean_test_sample(values: pd.Series | Sequence[float]) -> pd.Series:
    sample = pd.to_numeric(pd.Series(values), errors="coerce").astype("float64")
    return sample.replace([np.inf, -np.inf], np.nan).dropna()


def test_stationarity(values: pd.Series, alpha: float = ALPHA) -> dict[str, object]:
    """Run statsmodels ADF and KPSS and return the combined decision.

    A series is marked stationary only when ADF rejects a unit root and KPSS
    does not reject stationarity. Conflicting or weak evidence is inconclusive.
    """

    sample = _clean_test_sample(values)
    result: dict[str, object] = {
        "nobs": int(sample.size),
        "sample_start": None,
        "sample_end": None,
        "adf_statistic": np.nan,
        "adf_pvalue": np.nan,
        "adf_lags": None,
        "kpss_statistic": np.nan,
        "kpss_pvalue": np.nan,
        "kpss_lags": None,
        "stationarity_status": "insufficient_data",
        "error_message": None,
    }

    if sample.size < MIN_TEST_OBSERVATIONS:
        result["error_message"] = (
            f"Need at least {MIN_TEST_OBSERVATIONS} non-null observations; "
            f"found {sample.size}."
        )
        return result

    if sample.nunique() < 2:
        result["stationarity_status"] = "inconclusive"
        result["error_message"] = "The candidate series is constant."
        return result

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            adf_stat, adf_pvalue, adf_lags, _, _, _ = adfuller(
                sample.to_numpy(), regression="c", autolag="AIC"
            )
            kpss_stat, kpss_pvalue, kpss_lags, _ = kpss(
                sample.to_numpy(), regression="c", nlags="auto"
            )
    except (ValueError, np.linalg.LinAlgError) as exc:
        result["stationarity_status"] = "test_error"
        result["error_message"] = str(exc)
        return result

    adf_rejects_unit_root = adf_pvalue < alpha
    kpss_does_not_reject_stationarity = kpss_pvalue >= alpha
    if adf_rejects_unit_root and kpss_does_not_reject_stationarity:
        status = "stationary"
    elif not adf_rejects_unit_root and not kpss_does_not_reject_stationarity:
        status = "nonstationary"
    else:
        status = "inconclusive"

    result.update(
        {
            "adf_statistic": float(adf_stat),
            "adf_pvalue": float(adf_pvalue),
            "adf_lags": int(adf_lags),
            "kpss_statistic": float(kpss_stat),
            "kpss_pvalue": float(kpss_pvalue),
            "kpss_lags": int(kpss_lags),
            "stationarity_status": status,
            "error_message": None,
        }
    )
    return result


def calculate_acf_pacf(
    values: pd.Series,
    *,
    max_lags: int = DEFAULT_MAX_LAGS,
) -> pd.DataFrame:
    """Calculate ACF/PACF with statsmodels and approximate Bartlett bands."""

    sample = _clean_test_sample(values)
    if sample.size < MIN_TEST_OBSERVATIONS:
        return pd.DataFrame(columns=["lag", "acf_value", "pacf_value", "bartlett_lower", "bartlett_upper", "nobs"])

    # statsmodels PACF requires a lag count below half the sample size.
    n_lags = min(int(max_lags), max(1, (sample.size - 1) // 2))
    acf_values = acf(sample.to_numpy(), nlags=n_lags, fft=True, missing="raise")
    pacf_values = pacf(sample.to_numpy(), nlags=n_lags, method="ywm")
    band = 1.96 / np.sqrt(sample.size)

    return pd.DataFrame(
        {
            "lag": np.arange(n_lags + 1, dtype="int64"),
            "nobs": int(sample.size),
            "acf_value": acf_values,
            "pacf_value": pacf_values,
            "bartlett_lower": -band,
            "bartlett_upper": band,
        }
    )


def _candidate_names(
    indicator_key: str,
    candidate_map: Mapping[str, Sequence[str]] | None,
) -> tuple[str, ...]:
    if candidate_map and indicator_key in candidate_map:
        return tuple(candidate_map[indicator_key])
    return TRANSFORM_CANDIDATES.get(
        indicator_key,
        ("raw_value", "log_value", "diff_value", "log_diff_value"),
    )


def analyze_series(
    source: pd.DataFrame,
    *,
    alpha: float = ALPHA,
    max_lags: int = DEFAULT_MAX_LAGS,
    candidate_map: Mapping[str, Sequence[str]] | None = None,
) -> StationarityPipelineResult:
    """Analyze Fact observations and select at most one confirmed I(0) series per indicator."""

    required = {"date_key", "full_date", "indicator_key", "raw_value"}
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(f"Missing required Fact input columns: {sorted(missing)}")

    working = source.copy()
    working["full_date"] = pd.to_datetime(working["full_date"])
    working["raw_value"] = pd.to_numeric(working["raw_value"], errors="coerce")
    working = working.sort_values(["indicator_key", "full_date"]).reset_index(drop=True)
    working["log_value_calculated"] = np.nan
    working["diff_value"] = np.nan
    working["stationary_value"] = np.nan

    diagnostic_rows: list[dict[str, object]] = []
    acf_pacf_frames: list[pd.DataFrame] = []

    for indicator_key, group in working.groupby("indicator_key", sort=False):
        group_indices = group.index
        dated_raw_values = pd.Series(
            group["raw_value"].to_numpy(),
            index=pd.DatetimeIndex(group["full_date"]),
            name="raw_value",
        )
        candidates = calculate_transformations(dated_raw_values)

        # Preserve the upstream decision to leave FEDFUNDS log_value null.
        # All other positive source values use the existing Part 1 log definition.
        if indicator_key == "FEDFUNDS":
            calculated_log = group["log_value"] if "log_value" in group else candidates["log_value"]
        else:
            calculated_log = candidates["log_value"]
        working.loc[group_indices, "log_value_calculated"] = calculated_log.to_numpy()
        working.loc[group_indices, "diff_value"] = candidates["diff_value"].to_numpy()

        names = _candidate_names(str(indicator_key), candidate_map)
        unknown = set(names).difference(candidates.columns)
        if unknown:
            raise ValueError(f"Unknown transformation(s) for {indicator_key}: {sorted(unknown)}")

        candidate_results: list[tuple[str, pd.Series, dict[str, object]]] = []
        for transform_name in names:
            values = candidates[transform_name]
            test_result = test_stationarity(values, alpha=alpha)
            valid = values.replace([np.inf, -np.inf], np.nan).dropna()
            diagnostic_rows.append(
                {
                    "indicator_key": str(indicator_key),
                    "transform_name": transform_name,
                    "sample_start": valid.index.min() if not valid.empty else None,
                    "sample_end": valid.index.max() if not valid.empty else None,
                    "nobs": test_result["nobs"],
                    "alpha": float(alpha),
                    "adf_statistic": test_result["adf_statistic"],
                    "adf_pvalue": test_result["adf_pvalue"],
                    "adf_lags": test_result["adf_lags"],
                    "kpss_statistic": test_result["kpss_statistic"],
                    "kpss_pvalue": test_result["kpss_pvalue"],
                    "kpss_lags": test_result["kpss_lags"],
                    "stationarity_status": test_result["stationarity_status"],
                    "selected_for_p5": False,
                    "error_message": test_result["error_message"],
                }
            )
            candidate_results.append((transform_name, values, test_result))

        selected = next(
            (item for item in candidate_results if item[2]["stationarity_status"] == "stationary"),
            None,
        )
        if selected is None:
            continue

        selected_name, selected_values, _ = selected
        working.loc[group_indices, "stationary_value"] = selected_values.to_numpy()
        # Mark exactly the diagnostic row corresponding to the selected candidate.
        row_index = next(
            idx
            for idx in range(len(diagnostic_rows) - len(candidate_results), len(diagnostic_rows))
            if diagnostic_rows[idx]["transform_name"] == selected_name
        )
        diagnostic_rows[row_index]["selected_for_p5"] = True

        correlogram = calculate_acf_pacf(selected_values, max_lags=max_lags)
        if not correlogram.empty:
            correlogram.insert(0, "transform_name", selected_name)
            correlogram.insert(0, "indicator_key", str(indicator_key))
            acf_pacf_frames.append(correlogram)

    diagnostics = pd.DataFrame(diagnostic_rows, columns=DIAGNOSTIC_COLUMNS)
    if acf_pacf_frames:
        acf_pacf_frame = pd.concat(acf_pacf_frames, ignore_index=True)
        acf_pacf_frame = acf_pacf_frame[ACF_PACF_COLUMNS]
    else:
        acf_pacf_frame = pd.DataFrame(columns=ACF_PACF_COLUMNS)

    transformed = working.rename(columns={"log_value_calculated": "log_value"})
    return StationarityPipelineResult(transformed, diagnostics, acf_pacf_frame)


def _ensure_output_schema(connection) -> None:
    """Additive, repeatable migration for a current/older Gold database."""

    connection.execute("ALTER TABLE fact_timeseries ADD COLUMN IF NOT EXISTS diff_value DOUBLE;")
    connection.execute("ALTER TABLE fact_timeseries ADD COLUMN IF NOT EXISTS stationary_value DOUBLE;")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS p3_stationarity_diagnostics (
            indicator_key VARCHAR NOT NULL,
            transform_name VARCHAR NOT NULL,
            sample_start DATE,
            sample_end DATE,
            nobs BIGINT,
            alpha DOUBLE NOT NULL,
            adf_statistic DOUBLE,
            adf_pvalue DOUBLE,
            adf_lags INTEGER,
            kpss_statistic DOUBLE,
            kpss_pvalue DOUBLE,
            kpss_lags INTEGER,
            stationarity_status VARCHAR NOT NULL,
            selected_for_p5 BOOLEAN NOT NULL,
            error_message VARCHAR,
            PRIMARY KEY (indicator_key, transform_name)
        );
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS p3_acf_pacf (
            indicator_key VARCHAR NOT NULL,
            transform_name VARCHAR NOT NULL,
            lag INTEGER NOT NULL,
            nobs BIGINT NOT NULL,
            acf_value DOUBLE,
            pacf_value DOUBLE,
            bartlett_lower DOUBLE NOT NULL,
            bartlett_upper DOUBLE NOT NULL,
            PRIMARY KEY (indicator_key, transform_name, lag)
        );
        """
    )


def _replace_table_rows(connection, table_name: str, frame: pd.DataFrame, columns: Sequence[str]) -> None:
    connection.execute(f"DELETE FROM {table_name};")
    if frame.empty:
        return

    registration_name = f"_p3_{table_name}_stage"
    connection.register(registration_name, frame[list(columns)])
    try:
        column_list = ", ".join(columns)
        connection.execute(
            f"INSERT INTO {table_name} ({column_list}) SELECT {column_list} FROM {registration_name};"
        )
    finally:
        connection.unregister(registration_name)


def persist_results(connection, result: StationarityPipelineResult) -> None:
    """Persist transformed values in Fact and series-level outputs in P3 tables."""

    _ensure_output_schema(connection)
    updates = result.transformed_series[
        ["date_key", "indicator_key", "log_value", "diff_value", "stationary_value"]
    ].copy()
    updates["date_key"] = updates["date_key"].astype("int64")
    updates["indicator_key"] = updates["indicator_key"].astype(str)
    updates = updates.replace({np.nan: None})

    connection.register("_p3_fact_updates", updates)
    try:
        connection.execute(
            """
            UPDATE fact_timeseries AS fact
            SET log_value = updates.log_value,
                diff_value = updates.diff_value,
                stationary_value = updates.stationary_value
            FROM _p3_fact_updates AS updates
            WHERE fact.date_key = updates.date_key
              AND fact.indicator_key = updates.indicator_key;
            """
        )
    finally:
        connection.unregister("_p3_fact_updates")

    _replace_table_rows(
        connection,
        "p3_stationarity_diagnostics",
        result.diagnostics,
        DIAGNOSTIC_COLUMNS,
    )
    _replace_table_rows(connection, "p3_acf_pacf", result.acf_pacf, ACF_PACF_COLUMNS)


def run_pipeline(
    *,
    db_path: str | Path | None = None,
    alpha: float = ALPHA,
    max_lags: int = DEFAULT_MAX_LAGS,
    candidate_map: Mapping[str, Sequence[str]] | None = None,
) -> StationarityPipelineResult:
    """Load Fact via DataLoader, analyze all indicators, and persist Part 3 outputs."""

    with DataLoader(db_path=db_path, read_only=False) as loader:
        connection = loader.connection
        _ensure_output_schema(connection)
        source = loader.query(
            """
            SELECT
                fact.date_key,
                calendar.full_date,
                fact.indicator_key,
                fact.raw_value,
                fact.log_value
            FROM fact_timeseries AS fact
            JOIN dim_date AS calendar ON calendar.date_key = fact.date_key
            ORDER BY fact.indicator_key, calendar.full_date;
            """
        )
        if source.empty:
            raise ValueError("fact_timeseries has no observations to analyze.")

        result = analyze_series(
            source,
            alpha=alpha,
            max_lags=max_lags,
            candidate_map=candidate_map,
        )
        persist_results(connection, result)
        return result


def plot_acf_pacf(
    acf_pacf_frame: pd.DataFrame,
    output_dir: str | Path,
) -> list[Path]:
    """Save ACF/PACF diagnostic figures with the requested Bartlett bands."""

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []

    for indicator_key, group in acf_pacf_frame.groupby("indicator_key", sort=True):
        transform_name = str(group["transform_name"].iloc[0])
        lags = group["lag"].to_numpy()
        band_low = float(group["bartlett_lower"].iloc[0])
        band_high = float(group["bartlett_upper"].iloc[0])
        fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, constrained_layout=True)

        for axis, column, title in zip(
            axes,
            ("acf_value", "pacf_value"),
            ("ACF", "PACF"),
        ):
            axis.axhline(0, color="black", linewidth=0.8)
            axis.axhline(band_low, color="tab:red", linestyle="--", linewidth=1)
            axis.axhline(band_high, color="tab:red", linestyle="--", linewidth=1)
            axis.vlines(lags, 0, group[column].to_numpy(), color="tab:blue", linewidth=1.2)
            axis.set_title(title)
            axis.set_ylabel("Tự tương quan")
            axis.grid(alpha=0.2)
        axes[-1].set_xlabel("Độ trễ")
        fig.suptitle(f"{indicator_key} — {transform_name} (Bartlett ±1.96/√T)")

        file_path = output_path / f"p3_acf_pacf_{str(indicator_key).lower()}.png"
        fig.savefig(file_path, dpi=160)
        plt.close(fig)
        saved_paths.append(file_path)

    return saved_paths


__all__ = [
    "ACF_PACF_COLUMNS",
    "ALPHA",
    "DIAGNOSTIC_COLUMNS",
    "StationarityPipelineResult",
    "TRANSFORM_CANDIDATES",
    "analyze_series",
    "calculate_acf_pacf",
    "calculate_transformations",
    "persist_results",
    "plot_acf_pacf",
    "run_pipeline",
    "test_stationarity",
]
