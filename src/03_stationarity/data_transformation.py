# ==============================================================================
# TỆP: src/03_stationarity/data_transformation.py
# PHÂN HỆ: Phần 3 — Biến đổi & Chẩn đoán Tính dừng
# PHỤ TRÁCH: Vũ Hoàng Dương (202416175) | Nhóm 8 — IT5425
# VAI TRÒ: Biến đổi Log/Diff, kiểm định chéo ADF–KPSS (2×2), dải Bartlett và ghi bảng p3_* vào Gold.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P3-TRANSFORM-I0] Biến đổi chuỗi giá sang lợi suất/sai phân dừng I(0)
#   - [P3-ADF-KPSS] Kiểm định song song ma trận 2×2 ADF & KPSS
#   - [P3-FEDFUNDS-RULE] Phân tích chuỗi & chính sách trung thực inconclusive (FEDFUNDS)
#   - [P3-BARTLETT] Tính ACF/PACF kèm dải tiệm cận Bartlett ±1.96/sqrt(T)
# ==============================================================================
"""Biến đổi và chẩn đoán tính dừng cho các chuỗi thời gian trong Phần 3.

Mô-đun giữ nguyên quan sát gốc, ghi các giá trị dẫn xuất vào bảng Gold Fact,
và chỉ bàn giao chuỗi dừng I(0) cho mô hình phía sau khi cả ADF và KPSS cùng xác nhận.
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

# Danh mục ứng viên biến đổi cho toàn bộ 11 chỉ số vĩ mô - tài chính
TRANSFORM_CANDIDATES: dict[str, tuple[str, ...]] = {
    "VNINDEX": ("raw_value", "log_value", "log_diff_value"),
    "SP500": ("raw_value", "log_value", "log_diff_value"),
    "OIL_WTI": ("raw_value", "log_value", "log_diff_value"),
    "US10Y": ("raw_value", "diff_value"),
    "DXY": ("raw_value", "log_value", "log_diff_value"),
    "USDVND": ("raw_value", "log_value", "log_diff_value"),
    "CPI": ("raw_value", "log_value", "log_diff_value", "log_diff2_value"),
    "FEDFUNDS": ("raw_value", "diff_value"),
    "INDPRO": ("raw_value", "log_value", "log_diff_value"),
    "VN_CPI": ("raw_value", "log_value", "log_diff_value", "log_diff2_value"),
    "VN_RATE": ("raw_value", "diff_value"),
}

# Quy chuẩn biến đổi kinh tế lượng ưu tiên khi ứng viên đạt chuẩn dừng đồng thời
PREFERRED_P5_TRANSFORMS: dict[str, str] = {
    "INDPRO": "log_diff_value",
    "CPI": "log_diff2_value",
    "VN_CPI": "log_diff_value",
    "VN_RATE": "diff_value",
    "USDVND": "log_diff_value",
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
    """Kết quả trong bộ nhớ do run_pipeline hoặc các hàm phân tích tính dừng trả về."""

    transformed_series: pd.DataFrame
    diagnostics: pd.DataFrame
    acf_pacf: pd.DataFrame


# [P3-TRANSFORM-I0] Biến đổi chuỗi giá sang lợi suất/sai phân dừng I(0)
def calculate_transformations(raw_values: pd.Series) -> pd.DataFrame:
    """Tính các chuỗi ứng viên log và sai phân tiêu chuẩn cho một chuỗi thời gian có thứ tự.

    Chỉ số đầu vào được giữ nguyên; giá trị không dương không lấy log và phép sai phân
    chỉ tính giữa các quan sát liền kề trong chuỗi.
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
    """Chuẩn hóa đầu vào thành chuỗi số thực hợp lệ, loại bỏ vô cực và giá trị thiếu."""
    sample = pd.to_numeric(pd.Series(values), errors="coerce").astype("float64")
    return sample.replace([np.inf, -np.inf], np.nan).dropna()


# [P3-ADF-KPSS] Kiểm định song song ma trận 2×2 ADF & KPSS
def test_stationarity(values: pd.Series, alpha: float = ALPHA) -> dict[str, object]:
    """Chạy song song kiểm định ADF và KPSS từ statsmodels rồi trả về kết luận kết hợp.

    Chuỗi chỉ được xác nhận dừng khi ADF bác bỏ nghiệm đơn vị và KPSS không bác bỏ tính dừng;
    các trường hợp mâu thuẫn hoặc bằng chứng yếu được gắn nhãn inconclusive.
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


# [P3-BARTLETT] Tính ACF/PACF kèm dải tiệm cận Bartlett ±1.96/sqrt(T)
def calculate_acf_pacf(
    values: pd.Series,
    *,
    max_lags: int = DEFAULT_MAX_LAGS,
) -> pd.DataFrame:
    """Tính hệ số ACF/PACF bằng statsmodels kèm dải tin cậy tiệm cận Bartlett."""

    sample = _clean_test_sample(values)
    if sample.size < MIN_TEST_OBSERVATIONS:
        return pd.DataFrame(columns=["lag", "acf_value", "pacf_value", "bartlett_lower", "bartlett_upper", "nobs"])

    # Hàm PACF của statsmodels yêu cầu số độ trễ nhỏ hơn một nửa kích thước mẫu.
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
    """Trả về danh sách tên phép biến đổi ứng viên áp dụng cho một chỉ số."""
    if candidate_map and indicator_key in candidate_map:
        return tuple(candidate_map[indicator_key])
    return TRANSFORM_CANDIDATES.get(
        indicator_key,
        ("raw_value", "log_value", "diff_value", "log_diff_value"),
    )


# [P3-FEDFUNDS-RULE] Phân tích chuỗi & chính sách trung thực inconclusive (FEDFUNDS)
def analyze_series(
    source: pd.DataFrame,
    *,
    alpha: float = ALPHA,
    max_lags: int = DEFAULT_MAX_LAGS,
    candidate_map: Mapping[str, Sequence[str]] | None = None,
) -> StationarityPipelineResult:
    """Phân tích quan sát bảng Fact và chọn tối đa một chuỗi dừng I(0) đã xác nhận cho mỗi chỉ số."""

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

        # Giữ nguyên quyết định từ tầng trước là để trống log_value cho FEDFUNDS và VN_RATE.
        if indicator_key in {"FEDFUNDS", "VN_RATE"}:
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

        # Chọn phép biến đổi tối ưu: ưu tiên biến đổi chuẩn kinh tế lượng nếu đã đạt I(0)
        preferred_name = PREFERRED_P5_TRANSFORMS.get(str(indicator_key))
        selected = None
        if preferred_name:
            selected = next(
                (item for item in candidate_results if item[0] == preferred_name and item[2]["stationarity_status"] == "stationary"),
                None
            )
        if selected is None:
            selected = next(
                (item for item in candidate_results if item[2]["stationarity_status"] == "stationary"),
                None,
            )

        if selected is None:
            continue

        selected_name, selected_values, _ = selected
        working.loc[group_indices, "stationary_value"] = selected_values.to_numpy()
        # Đánh dấu chính xác dòng chẩn đoán tương ứng với ứng viên được chọn.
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
    """Bổ sung cột và bảng đầu ra Phần 3 theo kiểu lặp lại an toàn trên cơ sở dữ liệu Gold."""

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
    """Xóa dữ liệu cũ và nạp lại toàn bộ dòng mới vào bảng đích trong DuckDB."""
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
    """Ghi các giá trị biến đổi vào bảng Fact và lưu kết quả chẩn đoán vào các bảng p3_*."""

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
    """Tải bảng Fact qua DataLoader, phân tích toàn bộ chỉ số và lưu kết quả Phần 3 vào DuckDB."""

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
    """Xuất biểu đồ chẩn đoán ACF/PACF kèm dải Bartlett (300 DPI, độ trễ lag >= 1)."""

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []

    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["axes.edgecolor"] = "#333333"

    for indicator_key, group in acf_pacf_frame.groupby("indicator_key", sort=True):
        # Chỉ vẽ độ trễ lag >= 1 theo nguyên lý Edward Tufte (Data-to-Ink), loại bỏ lag 0
        displayed = group[group["lag"] >= 1].sort_values("lag")
        if displayed.empty:
            continue

        transform_name = str(displayed["transform_name"].iloc[0])
        lags = displayed["lag"].to_numpy()
        band_low = float(displayed["bartlett_lower"].iloc[0])
        band_high = float(displayed["bartlett_upper"].iloc[0])
        nobs = int(displayed["nobs"].iloc[0])

        fig, axes = plt.subplots(2, 1, figsize=(9.5, 6.2), sharex=True, dpi=300)

        for axis, column, title in zip(
            axes,
            ("acf_value", "pacf_value"),
            ("Hàm Tự Tương Quan (ACF)", "Hàm Tự Tương Quan Riêng Phần (PACF)"),
        ):
            vals = displayed[column].to_numpy()
            # Tô dải bóng mờ Bartlett và hai đường nét đứt
            axis.axhspan(band_low, band_high, color="#0284C7", alpha=0.15, label=f"Dải Bartlett ±1.96/√T (±{band_high:.4f})")
            axis.axhline(band_low, color="#0284C7", linestyle="--", linewidth=1.0)
            axis.axhline(band_high, color="#0284C7", linestyle="--", linewidth=1.0)
            axis.axhline(0, color="#333333", linewidth=0.8)

            # Tô nổi bật màu cam nếu hệ số vượt ngưỡng Bartlett
            colors = ["#D97706" if np.abs(v) > band_high else "#102C57" for v in vals]
            axis.vlines(lags, 0, vals, color=colors, linewidth=1.6)
            axis.scatter(lags, vals, color=colors, s=24, zorder=5)

            axis.set_title(title, fontsize=11, fontweight="bold", pad=6)
            axis.set_ylabel("Hệ số tự tương quan", fontsize=10)
            axis.set_ylim(-1.05, 1.05)
            axis.grid(True, linestyle=":", alpha=0.5)

        axes[-1].set_xlabel("Độ trễ (Lags k ≥ 1)", fontsize=10, fontweight="bold")
        axes[-1].set_xticks(lags[::2] if len(lags) > 15 else lags)
        axes[0].legend(loc="upper right", frameon=True, fontsize=9)

        fig.suptitle(
            f"Correlogram ACF / PACF: {indicator_key} — {transform_name}\n"
            f"Mẫu T = {nobs:,} quan sát · Ngưỡng tiệm cận Bartlett ±1.96/√T (Ẩn độ trễ k=0)",
            fontsize=12, fontweight="bold", y=0.98
        )
        plt.tight_layout()

        file_path = output_path / f"p3_acf_pacf_{str(indicator_key).lower()}.png"
        fig.savefig(file_path, dpi=300, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(file_path)

    return saved_paths


def plot_before_after_grid(
    transformed_series: pd.DataFrame,
    diagnostics: pd.DataFrame,
    output_dir: str | Path,
) -> Path:
    """Xuất biểu đồ lưới so sánh chuỗi trước và sau biến đổi dừng I(0) ở độ phân giải 300 DPI."""

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Chọn 6 chỉ số tiêu biểu đại diện cho thị trường và kinh tế vĩ mô
    key_indicators = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "USDVND", "CPI"]
    fig, axes = plt.subplots(3, 2, figsize=(14, 10.5), dpi=300)
    axes = axes.flatten()

    for idx, ind in enumerate(key_indicators):
        ax = axes[idx]
        sub = transformed_series[transformed_series["indicator_key"] == ind].sort_values("full_date")
        if sub.empty:
            continue

        diag = diagnostics[(diagnostics["indicator_key"] == ind) & (diagnostics["selected_for_p5"])]
        t_name = str(diag["transform_name"].iloc[0]) if not diag.empty else "diff_value"

        # Vẽ 2 trục tung độc lập trên cùng một ô biểu đồ
        ax2 = ax.twinx()
        l1 = ax.plot(sub["full_date"], sub["raw_value"], color="#102C57", lw=1.2, label=f"Gốc (raw_value)")
        l2 = ax2.plot(sub["full_date"], sub["stationary_value"], color="#008F79", lw=1.0, alpha=0.85, label=f"Dừng ({t_name})")
        ax2.axhline(0, color="#D97706", linestyle="--", lw=0.9, alpha=0.7)

        ax.set_title(f"{ind}: Trước vs. Sau biến đổi ({t_name})", fontsize=11, fontweight="bold")
        ax.set_ylabel("Giá trị gốc", color="#102C57", fontsize=9)
        ax2.set_ylabel("Giá trị dừng I(0)", color="#008F79", fontsize=9)
        ax.grid(True, linestyle=":", alpha=0.5)

    plt.suptitle("So Sánh Chuỗi Thời Gian Trước và Sau Biến Đổi Dừng I(0) (2015 - 2024)", fontsize=13, fontweight="bold", y=0.99)
    plt.tight_layout()

    out_file = output_path / "p3_before_after_comparison.png"
    plt.savefig(out_file, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_file


def plot_pvalue_heatmap_static(
    diagnostics: pd.DataFrame,
    output_dir: str | Path,
    alpha: float = ALPHA,
) -> Path:
    """Xuất biểu đồ ma trận nhiệt chẩn đoán p-value ADF và KPSS ở độ phân giải 300 DPI."""

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    ordered = diagnostics.copy()
    labels = [
        f"{row.indicator_key} · {row.transform_name}" + (" *" if row.selected_for_p5 else "")
        for row in ordered.itertuples()
    ]

    mat_values = []
    text_labels = []
    for row in ordered.itertuples():
        adf_p = row.adf_pvalue
        kpss_p = row.kpss_pvalue
        adf_pass = pd.notna(adf_p) and float(adf_p) < alpha
        kpss_pass = pd.notna(kpss_p) and float(kpss_p) >= alpha

        mat_values.append([1 if adf_pass else 0, 1 if kpss_pass else 0])
        t_adf = f"<0.0001" if pd.notna(adf_p) and float(adf_p) < 1e-4 else f"{float(adf_p):.4f}"
        t_kpss = f"{float(kpss_p):.4f}" if pd.notna(kpss_p) else "—"
        text_labels.append([t_adf, t_kpss])

    mat = np.array(mat_values)

    fig, ax = plt.subplots(figsize=(8, max(6.0, len(labels) * 0.32)), dpi=300)
    cmap = sns.color_palette(["#F7C4C0", "#A8DDD4"])

    sns.heatmap(
        mat,
        annot=np.array(text_labels),
        fmt="",
        cmap=cmap,
        cbar=False,
        yticklabels=labels,
        xticklabels=[f"ADF (p < {alpha:g})", f"KPSS (p ≥ {alpha:g})"],
        linewidths=0.8,
        linecolor="white",
        ax=ax
    )

    ax.set_title("Ma trận Chẩn đoán Đối ngẫu p-value ADF vs KPSS (11 Chỉ số)", fontsize=12, fontweight="bold", pad=12)
    plt.tight_layout()

    out_file = output_path / "p3_adf_kpss_heatmap.png"
    plt.savefig(out_file, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_file


__all__ = [
    "ACF_PACF_COLUMNS",
    "ALPHA",
    "DIAGNOSTIC_COLUMNS",
    "PREFERRED_P5_TRANSFORMS",
    "StationarityPipelineResult",
    "TRANSFORM_CANDIDATES",
    "analyze_series",
    "calculate_acf_pacf",
    "calculate_transformations",
    "persist_results",
    "plot_acf_pacf",
    "plot_before_after_grid",
    "plot_pvalue_heatmap_static",
    "run_pipeline",
    "test_stationarity",
]
