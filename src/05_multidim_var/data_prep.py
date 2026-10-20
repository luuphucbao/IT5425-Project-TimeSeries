"""Chuẩn bị ma trận đầu vào VAR từ DataLoader (Phần 1) và chuỗi I(0) của Phần 3.

Nguyên tắc:
- Chỉ dùng chuỗi đã được Phần 3 xác nhận dừng (`get_stationary_series`).
- Không trộn tần suất ngày và tháng trong cùng một ma trận.
- Không backward-fill; chỉ loại bỏ các ngày thiếu quan sát.
"""

from __future__ import annotations
import sys
from contextlib import nullcontext
import numpy as np
import pandas as pd
from config_p5 import DATA_ENGINEERING_DIR, MODEL_CONFIGS

if str(DATA_ENGINEERING_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_ENGINEERING_DIR))

from data_loader import DataLoader #noqa: E402

def _use_loader(loader: DataLoader | None):
    '''Dùng loader được truyền vào, hoặc tự mở DataLoader mới và đóng khi xong'''
    return nullcontext(loader) if loader is not None else DataLoader()

def to_month_start(dates: pd.Series) -> pd.Series:
    '''Quy mọi ngày trong tháng về ngày đầu tháng, khớp mốc thời gian của chuỗi vĩ mô FRED'''
    return pd.to_datetime(dates).dt.to_period("M").dt.to_timestamp()

'''Nạp ma trận vào chuỗi dừng'''
def load_stationary_matrix(
        indicator_keys: list[str],
        frequency: str,
        loader: DataLoader | None = None,
) -> pd.DataFrame:
    '''Ma trận wide (index=date, columns = indicator_key) của stationary_value ở tần suất frequency
    Chuỗi ngày được gộp về tháng bằng tổng log-return trong tháng khi frequency="Monthly".
    Thứ tự cột giữ đúng thứ tự indicator_keys (thứ tự Cholesky)'''

    with _use_loader(loader) as active:
        long_df = active.get_stationary_series(indicator_keys)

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
        raise ValueError(f"frequency phải là 'Daily' hoặc 'Monthy', nhận được: {frequency}")

    wide = long_df.pivot(index="date", columns="indicator_key", values="stationary_value")
    wide = wide[indicator_keys].sort_index().dropna()
    wide.columns.name = None
    return wide

'''Biến ngoại sinh, kiểm tra đầu vào và hàm tổng'''
def load_exog_matrix(
        indicator_keys: list[str],
        transform: str,
        index: pd.DatetimeIndex,
        loader: DataLoader | None = None,
) -> pd.DataFrame:
    '''Biến ngoại sinh sau biến đổi, căn đúng theo index của ma trận nội sinh'''
    columns = {}
    with _use_loader(loader) as active:
        for key in indicator_keys:
            series = active.get_indicator(key, include_ohlcv=False).set_index("date")["raw_value"]
            if transform == "diff":
                series = series.diff()
            elif transform != "level":
                raise ValueError(f"exog_transform không hỗ trợ: {transform}")
            columns[key] = series

    exog = pd.DataFrame(columns).reindex(index)
    if exog.isna().any().any():
        raise ValueError("Biến ngoại sinh thiếu giá trị tại một số mốc của ma trận nội sinh")
    return exog
def load_event_dummies(
        endog_keys: list[str],
        index: pd.DatetimeIndex,
        frequency: str,
        loader: DataLoader | None = None,
) -> pd.DataFrame:
    '''Biến giả xung (Dummy Impulse) cho sự kiện trong dim_events có điểm gãy Chow ở ít nhất một biến nội sinh'''
    with _use_loader(loader) as active:
        events = active.get_events()
        chow = active.get_chow_test_results()
    breaks = chow[chow["indicator_key"].isin(endog_keys) & chow["significant_05"]]
    selected = events[events["event_key"].isin(breaks["event_key"])]
    dummies = pd.DataFrame(0.0, index = index, columns=list(selected["event_key"]))
    for event in selected.itertuples(index = False):
        date = pd.Timestamp(event.event_date)
        if frequency == "Monthly":
            date = date.to_period("M").to_timestamp()
        position = index.searchsorted(date)
        if position < len(index):
            dummies.iloc[position, dummies.columns.get_loc(event.event_key)] = 1.0
    return dummies.loc[:, dummies.sum() > 0]     

def validate_model_input(endog: pd.DataFrame, maxlags:int) -> None:
    '''Kiểm tra dữ liệu sạch và đủ quan sát để ước lượng VAR(maxlags)'''
    if endog.empty:
        raise ValueError("Ma trận nội sinh rỗng")
    if not np.isfinite(endog.to_numpy()).all():
        raise ValueError("Ma trận nội sinh chứa NaN hoặc inf")
    if not (endog.index.is_monotonic_increasing and endog.index.is_unique):
        raise ValueError("Index thời gian phải tăng dần và không trùng lặp")

    n_params_per_equation = endog.shape[1] * maxlags + 1
    if len(endog) - maxlags <= n_params_per_equation:
        raise ValueError(f"Không đủ quan sát: {len(endog)} dòng cho VAR({maxlags}) với {endog.shape[1]} biến")

def build_model_input(model_key:str, loader:DataLoader | None = None) -> dict:
    '''Dựng đầu vào cho một cấu hình trong MODEL_CONFIGS: {'endog', 'exog', 'config'}'''
    config = MODEL_CONFIGS[model_key]
    with _use_loader(loader) as active:
        endog = load_stationary_matrix(config["endog"], config["frequency"], active)
        exog = None
        if config["exog"]:
            exog = load_exog_matrix(config["exog"], config["exog_transform"], endog.index, active)
        if config.get("event_dummies"):
            dummies = load_event_dummies(config["endog"], endog.index, config["frequency"], active)
            exog = dummies if exog is None else pd.concat([exog, dummies], axis=1)

    validate_model_input(endog, config["maxlags"])
    return {"endog": endog, "exog":exog, "config": config}
