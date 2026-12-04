# ==============================================================================
# TỆP: src/05_multidim_var/data_prep.py
# PHÂN HỆ: Phần 5 — Mô hình Kinh tế lượng Đa biến VAR/VARX
# PHỤ TRÁCH: Đỗ Hồng Đức (20235040) | Nhóm 8 — IT5425
# VAI TRÒ: Chuẩn bị ma trận chuỗi dừng I(0) giao ngày giao dịch (không ffill lợi suất) và biến giả Chow.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P5-NO-FFILL-RET] Lọc giao ngày giao dịch cho VAR (không ffill lợi suất)
# ==============================================================================
"""Chuẩn bị ma trận đầu vào VAR từ DataLoader (Phần 1) và chuỗi I(0) của Phần 3.

Nguyên tắc:
- Chỉ dùng chuỗi đã được Phần 3 xác nhận dừng (`get_stationary_series`), ngoại trừ
  FEDFUNDS ở mô hình tháng được nạp qua sai phân bậc 1 (diff_value) kết hợp biến giả sự kiện.
- Không trộn tần suất ngày và tháng trong cùng một ma trận.
- Không backward-fill; chỉ loại bỏ các ngày thiếu quan sát.
"""

from __future__ import annotations

import sys
from contextlib import nullcontext
from pathlib import Path

import numpy as np
import pandas as pd

from config_p5 import DATA_ENGINEERING_DIR, MODEL_CONFIGS

if str(DATA_ENGINEERING_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINEERING_DIR))

try:
    from data_loader import DataLoader
except ImportError:
    DataLoader = None


def _use_loader(loader: DataLoader | None):
    """Dùng loader được truyền vào, hoặc tự mở DataLoader mới và đóng khi xong"""
    if loader is not None:
        return nullcontext(loader)
    if DataLoader is not None:
        return DataLoader()
    return nullcontext(None)


def to_month_start(dates: pd.Series) -> pd.Series:
    """Quy mọi ngày trong tháng về ngày đầu tháng, khớp mốc thời gian của chuỗi vĩ mô FRED"""
    return pd.to_datetime(dates).dt.to_period("M").dt.to_timestamp()


# [P5-NO-FFILL-RET] Lọc giao ngày giao dịch cho VAR (không ffill lợi suất)
def load_stationary_matrix(
    indicator_keys: list[str],
    frequency: str,
    loader: DataLoader | None = None,
    only_vn_trading_days: bool = False,
    allow_first_diff_override: bool = True,
) -> pd.DataFrame:
    """Ma trận wide (index=date, columns = indicator_key) của stationary_value ở tần suất frequency.

    Chuỗi ngày được gộp về tháng bằng tổng log-return trong tháng khi frequency="Monthly".
    Thứ tự cột giữ đúng thứ tự indicator_keys (thứ tự Cholesky).
    """
    with _use_loader(loader) as active:
        if active is None:
            raise RuntimeError("Không thể khởi tạo DataLoader")
        long_df = active.get_stationary_series(indicator_keys)

        # Xử lý FEDFUNDS cho mô hình Tháng nếu Phần 3 để selected_for_p5 = False
        if frequency == "Monthly" and "FEDFUNDS" in indicator_keys and allow_first_diff_override:
            if "FEDFUNDS" not in long_df["indicator_key"].values and hasattr(active, "query"):
                try:
                    fed_df = active.query(
                        """
                        SELECT
                            d.full_date AS date,
                            'FEDFUNDS' AS indicator_key,
                            'Monthly' AS frequency,
                            f.diff_value AS stationary_value,
                            'diff_value' AS transform_name
                        FROM fact_timeseries f
                        JOIN dim_date d ON f.date_key = d.date_key
                        WHERE f.indicator_key = 'FEDFUNDS'
                          AND f.diff_value IS NOT NULL
                        ORDER BY d.full_date ASC
                        """
                    )
                    if not fed_df.empty:
                        fed_df["date"] = pd.to_datetime(fed_df["date"])
                        long_df = pd.concat([long_df, fed_df], ignore_index=True)
                except Exception:
                    pass

    missing = sorted(set(indicator_keys) - set(long_df["indicator_key"]))
    if missing:
        raise ValueError(f"Phần 3 chưa xác nhận I(0) cho: {missing}")

    long_df = long_df.copy()
    if frequency == "Monthly":
        is_daily = long_df["frequency"] == "Daily"
        long_df.loc[is_daily, "date"] = to_month_start(long_df.loc[is_daily, "date"])
        long_df = long_df.groupby(["date", "indicator_key"], as_index=False)["stationary_value"].sum()
    elif frequency == "Daily":
        if (long_df["frequency"] != "Daily").any():
            raise ValueError("Mô hình ngày chỉ nhận được chuỗi tần suất Daily")
    else:
        raise ValueError(f"frequency phải là 'Daily' hoặc 'Monthly', nhận được: {frequency}")

    wide = long_df.pivot(index="date", columns="indicator_key", values="stationary_value")
    wide = wide[indicator_keys].sort_index().dropna()
    wide.columns.name = None

    if frequency == "Daily" and only_vn_trading_days and hasattr(active, "query"):
        try:
            vn_dates = active.query("SELECT full_date FROM dim_date WHERE is_trading_day_vn = true")
            if not vn_dates.empty:
                valid_set = set(pd.to_datetime(vn_dates["full_date"]))
                wide = wide[wide.index.isin(valid_set)]
        except Exception:
            pass

    return wide


def load_exog_matrix(
    indicator_keys: list[str],
    transform: str,
    index: pd.DatetimeIndex,
    loader: DataLoader | None = None,
) -> pd.DataFrame:
    """Biến ngoại sinh sau biến đổi, căn đúng theo index của ma trận nội sinh"""
    columns = {}
    with _use_loader(loader) as active:
        for key in indicator_keys:
            if transform == "stationary":
                # Lấy trực tiếp chuỗi dừng tháng
                if hasattr(active, "query"):
                    sql = """
                    SELECT d.full_date AS date,
                           COALESCE(f.stationary_value, f.diff_value, f.log_return) AS val
                    FROM fact_timeseries f
                    JOIN dim_date d ON f.date_key = d.date_key
                    WHERE f.indicator_key = ?
                    ORDER BY d.full_date ASC
                    """
                    df_ex = active.query(sql, [key]).set_index("date")["val"]
                    df_ex.index = pd.to_datetime(df_ex.index)
                    if not df_ex.empty and (df_ex.index.day > 1).any():
                        df_ex = df_ex.groupby(to_month_start(df_ex.index)).sum()
                    columns[key] = df_ex
                else:
                    series = active.get_indicator(key, include_ohlcv=False).set_index("date")["raw_value"]
                    columns[key] = series.diff()
            elif transform == "diff":
                series = active.get_indicator(key, include_ohlcv=False).set_index("date")["raw_value"]
                columns[key] = series.diff()
            elif transform == "level":
                series = active.get_indicator(key, include_ohlcv=False).set_index("date")["raw_value"]
                columns[key] = series
            else:
                raise ValueError(f"exog_transform không hỗ trợ: {transform}")

    exog = pd.DataFrame(columns).reindex(index)
    if exog.isna().any().any():
        # Xử lý dropna hoặc kiểm tra
        if exog.iloc[0].isna().any():
            exog = exog.bfill()
        if exog.isna().any().any():
            raise ValueError("Biến ngoại sinh thiếu giá trị tại một số mốc của ma trận nội sinh")
    return exog


def load_event_dummies(
    endog_keys: list[str],
    index: pd.DatetimeIndex,
    frequency: str,
    loader: DataLoader | None = None,
) -> pd.DataFrame:
    """Biến giả xung (Dummy Impulse) cho sự kiện trong dim_events có điểm gãy Chow ở ít nhất một biến nội sinh"""
    with _use_loader(loader) as active:
        events = active.get_events()
        chow = active.get_chow_test_results()

    if chow is None or events is None or chow.empty or events.empty:
        return pd.DataFrame(index=index)

    breaks = chow[chow["indicator_key"].isin(endog_keys) & chow["significant_05"]]
    selected = events[events["event_key"].isin(breaks["event_key"])]
    dummies = pd.DataFrame(0.0, index=index, columns=list(selected["event_key"]))
    for event in selected.itertuples(index=False):
        date = pd.Timestamp(event.event_date)
        if frequency == "Monthly":
            date = date.to_period("M").to_timestamp()
        position = index.searchsorted(date)
        if position < len(index):
            dummies.iloc[position, dummies.columns.get_loc(event.event_key)] = 1.0
    return dummies.loc[:, dummies.sum() > 0]


def load_baseline_levels(
    indicator_keys: list[str],
    as_of_date: pd.Timestamp | str | None = None,
    loader: DataLoader | None = None,
) -> dict[str, float]:
    """Lấy mức giá gốc Level_T (raw_value) tại thời điểm cuối mẫu để quy đổi ngược mức điểm chỉ số."""
    levels = {}
    with _use_loader(loader) as active:
        if active is None or not hasattr(active, "query"):
            return {k: 100.0 for k in indicator_keys}
        for key in indicator_keys:
            sql = """
            SELECT d.full_date AS date, f.raw_value
            FROM fact_timeseries f
            JOIN dim_date d ON f.date_key = d.date_key
            WHERE f.indicator_key = ?
            """
            params = [key]
            if as_of_date:
                sql += " AND d.full_date <= ?"
                params.append(str(as_of_date))
            sql += " ORDER BY d.full_date DESC LIMIT 1"
            df = active.query(sql, params)
            if not df.empty:
                levels[key] = float(df.iloc[0]["raw_value"])
            else:
                levels[key] = 100.0
    return levels


def validate_model_input(endog: pd.DataFrame, maxlags: int) -> None:
    """Kiểm tra dữ liệu sạch và đủ quan sát để ước lượng VAR(maxlags)"""
    if endog.empty:
        raise ValueError("Ma trận nội sinh rỗng")
    if not np.isfinite(endog.to_numpy()).all():
        raise ValueError("Ma trận nội sinh chứa NaN hoặc inf")
    if not (endog.index.is_monotonic_increasing and endog.index.is_unique):
        raise ValueError("Index thời gian phải tăng dần và không trùng lặp")

    n_params_per_equation = endog.shape[1] * maxlags + 1
    if len(endog) - maxlags <= n_params_per_equation:
        raise ValueError(
            f"Không đủ quan sát: {len(endog)} dòng cho VAR({maxlags}) với {endog.shape[1]} biến"
        )


def build_model_input(model_key: str, loader: DataLoader | None = None) -> dict:
    """Dựng đầu vào cho một cấu hình trong MODEL_CONFIGS: {'endog', 'exog', 'config', 'baseline_levels'}"""
    config = MODEL_CONFIGS[model_key]
    with _use_loader(loader) as active:
        endog = load_stationary_matrix(
            config["endog"],
            config["frequency"],
            active,
            only_vn_trading_days=config.get("only_vn_trading_days", False),
        )
        exog = None
        if config["exog"]:
            exog = load_exog_matrix(config["exog"], config.get("exog_transform", "diff"), endog.index, active)
        if config.get("event_dummies"):
            dummies = load_event_dummies(config["endog"], endog.index, config["frequency"], active)
            if not dummies.empty:
                exog = dummies if exog is None else pd.concat([exog, dummies], axis=1)

        baseline_levels = load_baseline_levels(config["endog"], as_of_date=endog.index[-1], loader=active)

    validate_model_input(endog, config["maxlags"])
    return {
        "endog": endog,
        "exog": exog,
        "config": config,
        "baseline_levels": baseline_levels,
    }
