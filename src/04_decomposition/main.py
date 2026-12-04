# ==============================================================================
# TỆP: src/04_decomposition/main.py
# PHÂN HỆ: Phần 4 — Phân rã Xu thế, Mùa vụ & Điểm gãy
# PHỤ TRÁCH: Nguyễn Minh Tuấn (20232356) | Nhóm 8 — IT5425
# VAI TRÒ: Điều phối chạy toàn bộ pipeline Phần 4 và ghi bảng fact_decomposition, fact_chow_test.
# ==============================================================================
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from plotly.offline import get_plotlyjs

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) in sys.path:
    sys.path.remove(str(CURRENT_DIR))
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

if str(CURRENT_DIR) in sys.path:
    sys.path.remove(str(CURRENT_DIR))
sys.path.insert(0, str(CURRENT_DIR))

from visualizations import (
    export_static_publication_figures,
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
    """Suy luận hai tần suất thời gian (ngày hoặc tháng) được hỗ trợ trong hợp đồng Phần 4."""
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


def choose_period(indicator_key: str, frequency: str, mode: str = "annual") -> int:
    """Trả về chu kỳ mùa vụ tiêu chuẩn theo tần suất chuỗi trong khi vẫn giữ nguyên giao diện API."""
    del indicator_key
    if frequency == "monthly":
        return 12
    if frequency == "daily":
        if mode == "monthly_trading":
            return 21
        return 252
    raise ValueError(f"Unsupported frequency: {frequency}")


def select_chow_target(df: pd.DataFrame, frequency: str) -> tuple[str, str]:
    """Ưu tiên chọn chuỗi lợi suất dừng cho Chow Test và giữ nguyên nhãn mục tiêu lưu vào DuckDB."""
    if "daily_return" in df and df["daily_return"].notna().sum() > 50:
        display_target = "monthly_return" if frequency == "monthly" else "daily_return"
        return "daily_return", display_target
    if "log_return" in df and df["log_return"].notna().sum() > 50:
        return "log_return", "log_return"
    return "raw_value", "raw_value"


def ensure_output_tables(repo: GoldRepository) -> None:
    """Khởi tạo hai bảng đầu ra fact_decomposition và fact_chow_test trong DuckDB nếu chưa tồn tại."""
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
    """Chuẩn hóa bảng kết quả Robust STL về đúng lược đồ cột của bảng fact_decomposition."""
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
    """Chạy kiểm định Chow Test AR(1) trên toàn bộ sự kiện lịch sử cho một chỉ số."""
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
    """Thay thế toàn bộ dòng đầu ra Phần 4 trong cùng một giao dịch để tránh tồn dư dữ liệu cũ."""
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
    """Ghi nội dung văn bản UTF-8 qua tệp tạm rồi thay thế nguyên tử để tránh tệp bị cắt dở."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(f"{path.suffix}.tmp")
    try:
        temporary_path.write_text(content, encoding="utf-8")
        _replace_file(temporary_path, path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _replace_file(source: Path, destination: Path, attempts: int = 4) -> None:
    """Thay thế tệp có thử lại để vượt qua khóa ngắn hạn trên Windows mà không che giấu lỗi kéo dài."""
    for attempt in range(attempts):
        try:
            source.replace(destination)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(0.1 * (attempt + 1))


def _write_plotly_runtime() -> None:
    """Xuất tệp thư viện plotly.min.js dùng chung cho các biểu đồ HTML ngoại tuyến Phần 4."""
    _atomic_write_text(FIGURE_DIR / "plotly.min.js", get_plotlyjs())


def _write_figure_html(figure, path: Path, div_id: str) -> None:
    """Xuất một biểu đồ Plotly ra tệp HTML dùng chung runtime cục bộ theo cơ chế ghi nguyên tử."""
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
    """Tạo và lưu bốn biểu đồ HTML phân rã, mùa vụ và xu thế sự kiện cho một chỉ số."""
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
    """Tổng hợp bảng độ phủ xử lý của toàn bộ chỉ số kỳ vọng so với dữ liệu hiện có tầng Gold."""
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
    """Sinh nội dung báo cáo triển khai Markdown tổng hợp độ phủ, sai số phân rã và Chow Test."""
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
- Biểu đồ bàn giao: HTML tương tác, dùng chung runtime `plotly.min.js`; pipeline không cam kết PNG tĩnh.

## 2. Độ phủ dữ liệu

{coverage_df.to_markdown(index=False)}

## 3. Kết quả phân rã

{metrics_view.to_markdown(index=False)}

Các cột lỗi STL chỉ kiểm tra đẳng thức tái dựng
`observed = trend + seasonal + residual`; chúng không phải thước đo dự báo.
Baseline RMSE/MAE dùng để so sánh với mô hình xu hướng đa thức bậc hai và biến giả tháng.

## 4. Kết quả Chow Test

Kiểm định dùng AR(1) trên chuỗi lợi suất khi đủ dữ liệu; chỉ dùng `raw_value`
khi không có chuỗi lợi suất phù hợp.

{chow_view.to_markdown(index=False) if not chow_view.empty else "Không có kết quả Chow hợp lệ."}

## 5. Giới hạn sử dụng

- STL toàn mẫu chỉ dùng cho mô tả; không đưa trực tiếp các thành phần vào dự báo ngoài mẫu vì có look-ahead bias.
- Chow Test AR(1) là kiểm định điểm gãy tại các mốc đã biết, không phải thuật toán tự phát hiện mọi điểm gãy.
- Trạng thái chỉ đạt `COMPLETE` khi cả {len(EXPECTED_INDICATOR_KEYS)} chỉ số kỳ vọng có dữ liệu Gold và sinh đủ artifact.
"""


def _latex_code(value: str) -> str:
    """Định dạng chuỗi mã định danh sang lệnh \\texttt của LaTeX kèm thoát dấu gạch dưới."""
    return r"\texttt{" + value.replace("_", r"\_") + "}"


def build_latex_chapter(
    metrics_df: pd.DataFrame,
    chow_df: pd.DataFrame,
    coverage_df: pd.DataFrame,
) -> str:
    """Sinh nội dung chương LaTeX Phần 4 kèm bảng kết quả Robust STL và kiểm định Chow Test."""
    missing = coverage_df.loc[
        coverage_df["Status"] != "PROCESSED", "Indicator"
    ].tolist()
    status = "COMPLETE" if not missing else r"INCOMPLETE\_UPSTREAM"
    missing_text = ", ".join(_latex_code(key) for key in missing) or "Không có"

    max_reconstruction_error = metrics_df["STL Max Error"].max()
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
            "Period": "Chu kỳ",
            "N": "Số quan sát",
            "STL Max Error": "Lỗi tái dựng lớn nhất",
        }
    )
    metrics_view["Lỗi tái dựng lớn nhất"] = metrics_view[
        "Lỗi tái dựng lớn nhất"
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
    latex_chow = chow_view.to_latex(
        index=False,
        float_format="%.4f",
        escape=True,
    )

    return rf"""\chapter{{Phân rã Dữ liệu thành các Chiều Phân tích và Trực quan hóa Mùa vụ}}
\section{{Mục tiêu}}
Phần 4 phân rã chuỗi thời gian thành xu hướng (Trend), mùa vụ (Seasonal) và phần dư (Residual) bằng Robust STL. Kiểm định Chow trên mô hình AR(1) được dùng để đánh giá gãy cấu trúc tại các sự kiện kinh tế đã xác định trước.

\section{{Dữ liệu và trạng thái}}
Dữ liệu được đọc từ tầng Gold của Lakehouse. Lần chạy hiện tại xử lý {len(metrics_df)}/{len(EXPECTED_INDICATOR_KEYS)} chỉ số kỳ vọng. Trạng thái: \textbf{{{status}}}. Chỉ số chưa xử lý: {missing_text}.

\section{{Phương pháp}}
\subsection{{Robust STL}}
Chu kỳ mùa vụ được đặt bằng 12 cho dữ liệu tháng và 252 cho dữ liệu giao dịch ngày. Chế độ robust làm giảm ảnh hưởng của ngoại lai lên ước lượng xu hướng và mùa vụ.

\subsection{{Parametric baseline}}
Baseline sử dụng xu hướng đa thức bậc hai và biến giả mùa vụ. Với dữ liệu ngày, mô hình dùng 11 biến giả tháng thay cho 251 biến giả phiên giao dịch để tránh ma trận thiết kế quá lớn.

\subsection{{Chow Test}}
Kiểm định dùng mô hình AR(1), ưu tiên chuỗi \texttt{{daily\_return}} hoặc \texttt{{log\_return}}. Giả thuyết $H_0$ là cấu trúc mô hình không đổi trước và sau sự kiện.

\section{{Kết quả phân rã}}
Sai số tái dựng lớn nhất trên toàn bộ kết quả là {max_reconstruction_error:.2e}, xấp xỉ độ chính xác máy. Đây là kiểm tra toàn vẹn của phép phân rã, không phải thước đo dự báo. RMSE/MAE của baseline được dùng làm đối chứng mô hình tham số.

\begin{{table}}[htbp]
\centering
\caption{{Kiểm tra toàn vẹn Robust STL và đối chứng tham số}}
\resizebox{{\textwidth}}{{!}}{{%
{latex_metrics}
}}
\end{{table}}

\section{{Kết quả Chow Test}}
\begin{{table}}[htbp]
\centering
\caption{{Kiểm định gãy cấu trúc ở mức ý nghĩa $\alpha=0.05$}}
\resizebox{{\textwidth}}{{!}}{{%
{latex_chow}
}}
\end{{table}}

\section{{Trực quan hóa}}
Mỗi chỉ số có bốn biểu đồ HTML tương tác tại \texttt{{deliverables/figures/04\_decomposition}}. Các tệp dùng chung một Plotly runtime cục bộ nên có thể mở ngoại tuyến và không lặp lại thư viện trong từng HTML. PNG tĩnh không thuộc hợp đồng bàn giao của pipeline này.

\section{{Hạn chế}}
\begin{{itemize}}
    \item STL toàn mẫu mang tính mô tả; Trend và Seasonal tại thời điểm $t$ có look-ahead bias nên không được dùng trực tiếp làm đặc trưng dự báo ngoài mẫu.
    \item Chow Test AR(1) chỉ kiểm định các mốc sự kiện đã biết và không thay thế phương pháp tự phát hiện điểm gãy.
    \item Trạng thái chỉ đạt COMPLETE khi đủ {len(EXPECTED_INDICATOR_KEYS)} chỉ số kỳ vọng trong Gold và toàn bộ artifact được sinh thành công.
\end{{itemize}}
"""


def main() -> dict[str, Any]:
    """Điều phối chạy toàn bộ pipeline Phần 4: phân rã Robust STL, Chow Test, lưu DuckDB và xuất báo cáo.

    Trả về từ điển tóm tắt trạng thái độ phủ, danh sách chỉ số đã xử lý và số dòng ghi vào tầng Gold.
    """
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

    # Xuất các biểu đồ tĩnh 300 DPI phục vụ chèn vào báo cáo
    try:
        export_static_publication_figures(DEFAULT_DB_PATH, FIGURE_DIR)
    except Exception as exc:
        print(f"Warning: static publication figures generation encountered: {exc}")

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
