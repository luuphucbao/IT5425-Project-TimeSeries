from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from plotly.offline import get_plotlyjs

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from chow_test import chow_test
from config_p4 import (
    CHAPTER_PATH,
    DEFAULT_DB_PATH,
    EXPECTED_INDICATOR_KEYS,
    FIGURE_DIR,
    PROJECT_ROOT,
    REPORT_PATH,
)
from data_access import GoldRepository
from decomposition import decomposition_metrics, robust_stl
from parametric import polynomial_seasonal_dummy
from report_renderer import render_chapter
from visualizations import (
    plot_cycle_plot,
    plot_seasonal_subseries,
    plot_stl_4panel,
    plot_trend_events,
)


DECOMPOSITION_COLUMNS = [
    "date_key",
    "indicator_key",
    "frequency",
    "period",
    "method",
    "robust",
    "observed",
    "trend_component",
    "seasonal_component",
    "residual_component",
    "seasonally_adjusted",
    "reconstruction_error",
]

CHOW_COLUMNS = [
    "indicator_key",
    "event_key",
    "event_date",
    "target",
    "model",
    "f_stat",
    "p_value",
    "df1",
    "df2",
    "n_before",
    "n_after",
    "significant_05",
    "significant_01",
]


def infer_frequency(df: pd.DataFrame) -> str:
    """Infer the two frequencies supported by the Phase 4 contract."""
    dates = pd.to_datetime(df["date_key"], errors="raise").sort_values()
    diffs = dates.drop_duplicates().diff().dropna().dt.days
    if diffs.empty:
        return "unknown"

    mode_days = int(diffs.mode().iloc[0])
    if 28 <= mode_days <= 31:
        return "monthly"
    if 1 <= mode_days <= 3:
        return "daily"
    return "unknown"


def choose_period(indicator_key: str, frequency: str) -> int:
    """Return the established seasonal period while preserving the public API."""
    del indicator_key
    if frequency == "monthly":
        return 12
    if frequency == "daily":
        return 252
    raise ValueError(f"Unsupported frequency: {frequency}")


def select_chow_target(df: pd.DataFrame, frequency: str) -> tuple[str, str]:
    """Prefer stationary return series and retain the existing DB target labels."""
    if "daily_return" in df and df["daily_return"].notna().sum() > 50:
        display_target = "monthly_return" if frequency == "monthly" else "daily_return"
        return "daily_return", display_target
    if "log_return" in df and df["log_return"].notna().sum() > 50:
        return "log_return", "log_return"
    return "raw_value", "raw_value"


def ensure_output_tables(repo: GoldRepository) -> None:
    repo.execute_ddl(
        """
        CREATE TABLE IF NOT EXISTS fact_decomposition (
            date_key DATE NOT NULL,
            indicator_key VARCHAR NOT NULL,
            frequency VARCHAR NOT NULL,
            period INTEGER NOT NULL,
            method VARCHAR NOT NULL,
            robust BOOLEAN NOT NULL,
            observed DOUBLE,
            trend_component DOUBLE,
            seasonal_component DOUBLE,
            residual_component DOUBLE,
            seasonally_adjusted DOUBLE,
            reconstruction_error DOUBLE,
            PRIMARY KEY (
                date_key, indicator_key, frequency, period, method, robust
            )
        );
        """
    )
    repo.execute_ddl(
        """
        CREATE TABLE IF NOT EXISTS fact_chow_test (
            indicator_key VARCHAR NOT NULL,
            event_key VARCHAR,
            event_date DATE NOT NULL,
            target VARCHAR NOT NULL,
            model VARCHAR NOT NULL,
            f_stat DOUBLE,
            p_value DOUBLE,
            df1 INTEGER,
            df2 INTEGER,
            n_before INTEGER,
            n_after INTEGER,
            significant_05 BOOLEAN,
            significant_01 BOOLEAN,
            PRIMARY KEY (indicator_key, event_date, target, model)
        );
        """
    )


def _prepare_decomposition_rows(
    result: pd.DataFrame,
    frequency: str,
    period: int,
) -> pd.DataFrame:
    rows = result[
        [
            "date_key",
            "indicator_key",
            "raw_value",
            "trend_component",
            "seasonal_component",
            "residual_component",
            "seasonally_adjusted",
            "reconstruction_error",
        ]
    ].copy()
    rows["frequency"] = frequency
    rows["period"] = period
    rows["method"] = "STL"
    rows["robust"] = True
    rows = rows.rename(columns={"raw_value": "observed"})
    return rows[DECOMPOSITION_COLUMNS]


def _calculate_chow_rows(
    df: pd.DataFrame,
    indicator_key: str,
    frequency: str,
    events: pd.DataFrame,
) -> list[dict[str, Any]]:
    target_col, display_target = select_chow_target(df, frequency)
    records: list[dict[str, Any]] = []

    for _, event in events.iterrows():
        result = chow_test(df, event["event_date"], target_col=target_col)
        if result is None:
            continue
        records.append(
            {
                "indicator_key": indicator_key,
                "event_key": event.get("event_key", ""),
                "event_date": event["event_date"],
                "target": display_target,
                "model": "AR(1)",
                **result,
            }
        )

    return records


def persist_results(
    repo: GoldRepository,
    decomposition_df: pd.DataFrame,
    chow_df: pd.DataFrame,
) -> None:
    """Replace Phase 4-owned rows in one transaction to prevent stale output."""
    if decomposition_df.empty:
        raise ValueError("Refusing to replace Phase 4 tables with no decomposition rows.")

    with repo.get_connection() as con:
        con.execute("BEGIN TRANSACTION")
        try:
            con.execute("DELETE FROM fact_decomposition WHERE method = ?", ["STL"])
            con.register("p4_decomposition_input", decomposition_df)
            con.execute(
                """
                INSERT INTO fact_decomposition
                SELECT
                    date_key, indicator_key, frequency, period, method, robust,
                    observed, trend_component, seasonal_component,
                    residual_component, seasonally_adjusted, reconstruction_error
                FROM p4_decomposition_input
                """
            )
            con.unregister("p4_decomposition_input")

            con.execute("DELETE FROM fact_chow_test WHERE model = ?", ["AR(1)"])
            if not chow_df.empty:
                con.register("p4_chow_input", chow_df[CHOW_COLUMNS])
                con.execute(
                    """
                    INSERT INTO fact_chow_test
                    SELECT
                        indicator_key, event_key, event_date, target, model,
                        f_stat, p_value, df1, df2, n_before, n_after,
                        significant_05, significant_01
                    FROM p4_chow_input
                    """
                )
                con.unregister("p4_chow_input")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(f"{path.suffix}.tmp")
    try:
        temporary_path.write_text(content, encoding="utf-8")
        _replace_file(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _replace_file(source: Path, destination: Path, attempts: int = 4) -> None:
    """Handle short-lived Windows file locks without hiding persistent errors."""
    for attempt in range(attempts):
        try:
            source.replace(destination)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.1 * (attempt + 1))


def _write_plotly_runtime() -> None:
    _atomic_write_text(FIGURE_DIR / "plotly.min.js", get_plotlyjs())


def _write_figure_html(figure, path: Path, div_id: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(".html.tmp")
    try:
        figure.write_html(
            temporary_path,
            include_plotlyjs="../plotly.min.js",
            full_html=True,
            auto_open=False,
            div_id=div_id,
        )
        _replace_file(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def export_indicator_figures(
    result: pd.DataFrame,
    indicator_key: str,
    period: int,
    events: pd.DataFrame,
    chow_rows: list[dict[str, Any]],
) -> None:
    output_dir = FIGURE_DIR / indicator_key
    figures = {
        "stl_4panel": plot_stl_4panel(result, indicator_key),
        "seasonal_subseries": plot_seasonal_subseries(result, indicator_key, period),
        "cycle_plot": plot_cycle_plot(result, indicator_key, period),
        "trend_events": plot_trend_events(result, indicator_key, events, chow_rows),
    }
    id_prefix = indicator_key.lower().replace("_", "-")
    for name, figure in figures.items():
        _write_figure_html(
            figure,
            output_dir / f"{name}.html",
            f"p4-{id_prefix}-{name.replace('_', '-')}",
        )


def build_coverage_table(
    available_keys: set[str],
    metrics_df: pd.DataFrame,
    skipped: dict[str, str],
) -> pd.DataFrame:
    processed = set(metrics_df["Indicator"]) if not metrics_df.empty else set()
    ordered_keys = list(EXPECTED_INDICATOR_KEYS)
    ordered_keys.extend(sorted(available_keys - set(ordered_keys)))

    rows = []
    metric_lookup = (
        metrics_df.set_index("Indicator").to_dict("index") if not metrics_df.empty else {}
    )
    for key in ordered_keys:
        if key in processed:
            metric = metric_lookup[key]
            rows.append(
                {
                    "Indicator": key,
                    "Status": "PROCESSED",
                    "Observations": int(metric["N"]),
                    "Note": f"{metric['Frequency']}, period={int(metric['Period'])}",
                }
            )
        elif key in skipped:
            rows.append(
                {
                    "Indicator": key,
                    "Status": "SKIPPED",
                    "Observations": 0,
                    "Note": skipped[key],
                }
            )
        else:
            rows.append(
                {
                    "Indicator": key,
                    "Status": "MISSING_UPSTREAM",
                    "Observations": 0,
                    "Note": "Không có trong Gold dim_indicator/fact_timeseries.",
                }
            )
    return pd.DataFrame(rows)


def build_markdown_report(
    metrics_df: pd.DataFrame,
    chow_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
) -> str:
    missing = coverage_df.loc[
        coverage_df["Status"] != "PROCESSED", "Indicator"
    ].tolist()
    status = "COMPLETE" if not missing else "INCOMPLETE_UPSTREAM"
    metrics_view = metrics_df.copy()
    for column in [
        "STL RMSE",
        "STL MAE",
        "Residual SD",
        "Baseline RMSE",
        "Baseline MAE",
    ]:
        metrics_view[column] = metrics_view[column].round(6)
    metrics_view["STL Max Error"] = metrics_view["STL Max Error"].map(
        lambda value: f"{value:.3e}"
    )
    chow_view = chow_df[
        [
            "indicator_key",
            "event_key",
            "event_date",
            "target",
            "f_stat",
            "p_value",
            "significant_05",
            "significant_01",
        ]
    ].copy()
    if not chow_view.empty:
        chow_view["event_date"] = pd.to_datetime(chow_view["event_date"]).dt.date
        chow_view[["f_stat", "p_value"]] = chow_view[
            ["f_stat", "p_value"]
        ].round(6)

    missing_text = ", ".join(missing) if missing else "Không có"
    return f"""# Báo cáo triển khai Phần 4

## 1. Trạng thái bàn giao

- Trạng thái dữ liệu: **{status}**
- Độ phủ: **{len(metrics_df)}/{len(EXPECTED_INDICATOR_KEYS)}** chỉ số kỳ vọng
- Chỉ số chưa xử lý: **{missing_text}**
- Nguồn dữ liệu: Gold DuckDB (`data/03_gold/financial_macro.duckdb`)
- Biểu đồ pipeline: HTML tương tác, dùng chung runtime `plotly.min.js`.
- Ảnh PNG 300 DPI cho bản in được xuất riêng bằng `export_report.py` từ kết quả đã lưu.

## 2. Độ phủ dữ liệu

{coverage_df.to_markdown(index=False)}

## 3. Kết quả phân rã

{metrics_view.to_markdown(index=False)}

Các cột lỗi STL chỉ kiểm tra đẳng thức tái dựng
`observed = trend + seasonal + residual`; chúng không phải thước đo dự báo.
Baseline RMSE/MAE đo sai lệch khớp trong mẫu của mô hình xu hướng đa thức bậc hai
và biến giả mùa vụ. Không so trực tiếp với lỗi tái dựng STL để khẳng định chất lượng
dự báo; các chỉ số có đơn vị khác nhau cũng không được xếp hạng bằng RMSE tuyệt đối.

## 4. Kết quả Chow Test

Kiểm định dùng AR(1) trên chuỗi lợi suất khi đủ dữ liệu; chỉ dùng `raw_value`
khi không có chuỗi lợi suất phù hợp.

{chow_view.to_markdown(index=False) if not chow_view.empty else "Không có kết quả Chow hợp lệ."}

## 5. Giới hạn sử dụng

- STL toàn mẫu chỉ dùng cho mô tả; không đưa trực tiếp các thành phần vào dự báo ngoài mẫu vì có look-ahead bias.
- Chow Test AR(1) là kiểm định điểm gãy tại các mốc đã biết, không phải thuật toán tự phát hiện mọi điểm gãy.
- Trạng thái chỉ đạt `COMPLETE` khi cả {len(EXPECTED_INDICATOR_KEYS)} chỉ số kỳ vọng có dữ liệu Gold và sinh đủ artifact.

## 6. Phạm vi và nguồn gốc phương pháp

- STL chạy trên `raw_value` của từng chỉ số; Phần 3 và Phần 4 đọc Gold song song.
  Không yêu cầu lấy `stationary_value` làm đầu vào STL.
- Ngày: `period=252`, robust=True; tháng: `period=12`, robust=True.
  Các cửa sổ làm trơn khác dùng mặc định statsmodels; 252 phiên chỉ xấp xỉ một năm.
- Baseline chuẩn hóa thời gian về [-1, 1], đa thức bậc hai; dùng 11 biến giả tháng
  cho ngày và 11 biến giả vị trí chu kỳ cho dữ liệu tháng.
- Chow dùng mô hình AR(1), tối thiểu 30 cặp quan sát mỗi phía sau khi tạo lag.
  Chuỗi tháng tại mốc 06/10/2022 có đoạn sau ngắn nên không mặc định có 24 phép thử.
- P-value chưa hiệu chỉnh đa kiểm định hoặc phương sai thay đổi. P lớn không
  chứng minh không có tác động; chưa đủ bằng chứng để kết luận VNINDEX phản ứng trễ.
- Seasonal adjustment không bảo đảm tính dừng hoặc loại bỏ look-ahead của STL toàn mẫu.

## 7. Tái tạo và bàn giao báo cáo

```bash
# Read persisted results via DataLoader, without changing Gold or running STL.
python src/04_decomposition/export_report.py

# Recompute Phase 4 only when the team needs refreshed analytical results.
python src/04_decomposition/main.py
```

Không chạy lại crawler hoặc làm sạch dữ liệu để viết báo cáo. Nhận bộ Gold chuẩn
của nhóm; snapshot cục bộ cần được đối chiếu với snapshot nghiệm thu của nhóm.

- Hướng dẫn tiêu thụ và schema: [README.md](README.md).
- Chương học thuật (sinh từ `src/04_decomposition/report_chapter.tex`):
  `deliverables/chapters/04_decomposition.tex`.
- Ảnh bản in: `deliverables/figures/04_decomposition/report/`.
- Bằng chứng snapshot và chỉ số tái tính: `report_evidence.json` khi chạy công cụ
  xuất báo cáo; hash phản ánh CSDL đầu vào, không phải chứng chỉ chính thức của nhóm.
- Bốn góc nhìn HTML: STL 4 hàng, mùa vụ theo tháng, chu kỳ từng năm và xu thế/sự kiện.
  Cycle plot hiện không có dải tin cậy; bốn HTML chưa phải Linked Views liên thông.

## 8. Kiểm chứng phương pháp

Đối chiếu API [STL của statsmodels](https://www.statsmodels.org/stable/generated/statsmodels.tsa.seasonal.STL.html),
[công thức Chow của Stata](https://www.stata.com/support/faqs/statistics/computing-chow-statistic/)
và [bố cục nhiều ô của Wilke](https://clauswilke.com/dataviz/multi-panel-figures.html).
Log test riêng phải ghi rõ pass/skip; trạng thái COMPLETE ở đây là độ phủ xử lý,
không thay thế kiểm tra biên dịch PDF hoặc nghiệm thu dự báo.
"""


def build_latex_chapter(
    metrics_df: pd.DataFrame,
    chow_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
) -> str:
    metrics_view = metrics_df[
        [
            "Indicator",
            "Frequency",
            "Period",
            "N",
            "STL Max Error",
            "Residual SD",
            "Baseline RMSE",
            "Baseline MAE",
        ]
    ].rename(
        columns={
            "Indicator": "Chỉ số",
            "Frequency": "Tần suất",
            "Period": "s",
            "N": "N",
            "STL Max Error": "Max lỗi tái dựng",
            "Residual SD": "SD phần dư",
            "Baseline RMSE": "RMSE baseline",
            "Baseline MAE": "MAE baseline",
        }
    )
    metrics_view["Tần suất"] = metrics_view["Tần suất"].replace({"daily": "Ngày", "monthly": "Tháng"})
    metrics_view["Max lỗi tái dựng"] = metrics_view[
        "Max lỗi tái dựng"
    ].map(lambda value: f"{value:.2e}")
    latex_metrics = metrics_view.to_latex(
        index=False,
        float_format="%.4f",
        escape=True,
    )

    chow_view = chow_df[
        [
            "indicator_key",
            "event_key",
            "target",
            "f_stat",
            "p_value",
            "significant_05",
        ]
    ].rename(
        columns={
            "indicator_key": "Chỉ số",
            "event_key": "Sự kiện",
            "target": "Biến kiểm định",
            "f_stat": "F",
            "p_value": "p-value",
            "significant_05": "Ý nghĩa 5%",
        }
    )
    chow_view["Sự kiện"] = chow_view["Sự kiện"].replace({
        "EVT_COVID19_CRASH": "COV20",
        "EVT_FED_RATE_HIKE_2022": "FED22",
        "EVT_VN_BOND_CRUNCH_2022": "VN22",
    })
    chow_view["Biến kiểm định"] = chow_view["Biến kiểm định"].replace({
        "daily_return": "r ngày", "monthly_return": "r tháng",
        "log_return": "log return", "raw_value": "Mức",
    })
    chow_view["Ý nghĩa 5%"] = chow_view["Ý nghĩa 5%"].map({True: "Có", False: "Không"})
    chow_view["p-value"] = chow_view["p-value"].map(lambda value: f"{value:.6f}")
    latex_chow = chow_view.to_latex(
        index=False,
        float_format="%.4f",
        escape=True,
    )

    return render_chapter(
        metrics_df, chow_df, coverage_df, latex_metrics, latex_chow
    )


def main() -> dict[str, Any]:
    if not DEFAULT_DB_PATH.is_file():
        raise FileNotFoundError(
            f"Gold database not found: {DEFAULT_DB_PATH}. Build the upstream lakehouse first."
        )

    repo = GoldRepository(DEFAULT_DB_PATH)
    indicators = repo.indicators()
    events = repo.events()
    ensure_output_tables(repo)

    metrics: list[dict[str, Any]] = []
    chow_records: list[dict[str, Any]] = []
    decomposition_frames: list[pd.DataFrame] = []
    skipped: dict[str, str] = {}

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    _write_plotly_runtime()

    for indicator_key in indicators["indicator_key"].astype(str):
        df = repo.series(indicator_key)
        if len(df) < 50:
            skipped[indicator_key] = f"Không đủ dữ liệu: n={len(df)}, yêu cầu tối thiểu 50."
            continue

        try:
            frequency = infer_frequency(df)
            period = choose_period(indicator_key, frequency)
            result = robust_stl(df, period=period)
            baseline = polynomial_seasonal_dummy(df, period=period)
            baseline_error = baseline["raw_value"] - baseline["parametric_fitted"]
            chow_rows = _calculate_chow_rows(df, indicator_key, frequency, events)
            export_indicator_figures(
                result,
                indicator_key,
                period,
                events,
                chow_rows,
            )
        except Exception as exc:
            raise RuntimeError(
                f"Phase 4 failed while processing {indicator_key}: {exc}"
            ) from exc

        quality = decomposition_metrics(result)
        metrics.append(
            {
                "Indicator": indicator_key,
                "Frequency": frequency,
                "Period": period,
                "N": len(df),
                "STL RMSE": quality["rmse"],
                "STL MAE": quality["mae"],
                "STL Max Error": quality["max_abs_error"],
                "Residual SD": quality["std_residual"],
                "Baseline RMSE": float(np.sqrt(np.mean(baseline_error**2))),
                "Baseline MAE": float(np.mean(np.abs(baseline_error))),
            }
        )
        chow_records.extend(chow_rows)
        decomposition_frames.append(
            _prepare_decomposition_rows(result, frequency, period)
        )

    if not decomposition_frames:
        raise RuntimeError(f"Phase 4 produced no valid output. Skipped: {skipped}")

    metrics_df = pd.DataFrame(metrics).sort_values("Indicator").reset_index(drop=True)
    decomposition_df = pd.concat(decomposition_frames, ignore_index=True)
    chow_df = pd.DataFrame(chow_records, columns=CHOW_COLUMNS)
    if not chow_df.empty:
        chow_df = chow_df.sort_values(
            ["indicator_key", "event_date"]
        ).reset_index(drop=True)

    available_keys = set(indicators["indicator_key"].astype(str))
    coverage_df = build_coverage_table(available_keys, metrics_df, skipped)
    persist_results(repo, decomposition_df, chow_df)
    _atomic_write_text(
        REPORT_PATH,
        build_markdown_report(metrics_df, chow_df, coverage_df),
    )
    _atomic_write_text(
        CHAPTER_PATH,
        build_latex_chapter(metrics_df, chow_df, coverage_df),
    )

    missing_indicators = coverage_df.loc[
        coverage_df["Status"] != "PROCESSED", "Indicator"
    ].tolist()
    summary = {
        "status": "COMPLETE" if not missing_indicators else "INCOMPLETE_UPSTREAM",
        "processed_indicators": metrics_df["Indicator"].tolist(),
        "missing_indicators": missing_indicators,
        "decomposition_rows": len(decomposition_df),
        "chow_rows": len(chow_df),
    }
    print(
        "Phase 4 pipeline finished: "
        f"status={summary['status']}, indicators={len(metrics_df)}/"
        f"{len(EXPECTED_INDICATOR_KEYS)}, decomposition_rows={len(decomposition_df)}, "
        f"chow_rows={len(chow_df)}"
    )
    return summary


if __name__ == "__main__":
    main()
