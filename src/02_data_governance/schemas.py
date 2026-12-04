# ==============================================================================
# TỆP: src/02_data_governance/schemas.py
# PHÂN HỆ: Phần 2 — Quản trị Chất lượng Dữ liệu
# PHỤ TRÁCH: Nguyễn Thành Long (20235142) | Nhóm 8 — IT5425
# VAI TRÒ: Định nghĩa 7 hợp đồng kiểu dữ liệu Pandera (24+ quy tắc, strict=True).
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P2-PANDERA-SCHEMA] Hợp đồng kiểm toán Pandera (24+ quy tắc, strict=True)
# ==============================================================================
# schemas.py - Bộ quy tắc kiểm định hợp đồng dữ liệu bằng Pandera
# Nhóm 8 - IT5425 | Nguyễn Thành Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

from typing import List
import pandas as pd
import pandera as pa
from pandera import Column, Check, DataFrameSchema


# ------------------------------------------------------------------------------
# Danh mục hằng số quy chuẩn toàn hệ thống (11 chỉ số + 5 cổ phiếu Bluechips)
# ------------------------------------------------------------------------------
VALID_INDICATORS_11: List[str] = [
    "VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND",
    "CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"
]

VALID_BLUECHIPS_5: List[str] = ["VCB", "FPT", "HPG", "VIC", "MWG"]

VALID_SECTORS_5: List[str] = [
    "Banking", "Technology", "Steel & Industrials", "Real Estate", "Retail & Consumer"
]


# ------------------------------------------------------------------------------
# 1. Chuỗi tài chính riêng lẻ (VNINDEX, SP500, OIL_WTI, US10Y, DXY, USDVND)
# ------------------------------------------------------------------------------
MarketSeriesCleanSchema = DataFrameSchema(
    columns={
        "date": Column(
            pa.DateTime,
            nullable=False,
            checks=[
                Check(lambda s: ~s.duplicated(), error="Trung lap ngay (Rule 12)"),
                Check(lambda s: s.is_monotonic_increasing, error="Khong tang don dieu (Rule 13)"),
                Check(lambda s: (s >= pd.Timestamp("2015-01-01")) & (s <= pd.Timestamp("2024-12-31")),
                      error="Ngoai pham vi 2015-2024 (Rule 14)")
            ]
        ),
        "close": Column(
            pa.Float64,
            nullable=False,
            checks=[Check.greater_than(0, error="Gia phai lon hon 0 (Rule 6)")],
            coerce=True
        ),
        "daily_return": Column(pa.Float64, nullable=True, coerce=True),
        "log_return": Column(
            pa.Float64,
            nullable=True,
            checks=[
                # Cho phép biên độ kỹ thuật [-8.0, 8.0] cho phiên cắt sàn WTI +0.01 USD (2020-04-20) và hồi phục (2020-04-21)
                Check.in_range(-8.0, 8.0, include_min=True, include_max=True,
                              error="Loi suat vuot nguong ky thuat [-800%, 800%] (Rule 8)"),
                Check(lambda s: ~s.isin([float("inf"), float("-inf")]),
                      error="Chua gia tri vo cuc (Rule 17)")
            ],
            coerce=True
        ),
        "volume": Column(
            pa.Int64,
            nullable=True,
            required=False,
            checks=[Check.greater_than_or_equal_to(0, error="Volume am (Rule 7)")],
            coerce=True
        ),
        "open": Column(pa.Float64, nullable=True, required=False, coerce=True),
        "high": Column(pa.Float64, nullable=True, required=False, coerce=True),
        "low": Column(pa.Float64, nullable=True, required=False, coerce=True),
        "outlier_flag": Column(pa.Bool, nullable=True, required=False, coerce=True)
    },
    strict=False,
    coerce=True
)


# ------------------------------------------------------------------------------
# 2. Chuỗi thị trường đã đồng bộ lịch giao dịch (market_daily.parquet)
# ------------------------------------------------------------------------------
AlignedMarketDailySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),

        # Rule 16: Tỷ lệ Null = 0% trên các cột giá sau forward-fill
        "VNINDEX_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "SP500_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "OIL_WTI_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "US10Y_close": Column(pa.Float64, nullable=False, checks=[
            Check.in_range(0.0, 25.0, error="Lai suat US10Y ngoai dai [0, 25%] (Rule 9)")
        ]),
        "DXY_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "USDVND_close": Column(pa.Float64, nullable=False, checks=[
            Check.in_range(15000.0, 35000.0, error="Ty gia USD/VND ngoai dai [15.000, 35.000]")
        ]),

        # Log returns
        "VNINDEX_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "SP500_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "OIL_WTI_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-8.0, 8.0)]),
        "US10Y_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.75, 0.75)]),
        "DXY_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.15, 0.15)]),
        "USDVND_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.15, 0.15)]),

        # Cờ lịch giao dịch thực tế (phục vụ loại bỏ các phiên nghỉ Tết Nguyên Đán/Lễ khi chạy VAR)
        "is_trading_day_vn": Column(pa.Bool, nullable=False),
        "is_trading_day_us": Column(pa.Bool, nullable=False)
    },
    checks=[
        # Rule 15: Khoảng cách giữa 2 ngày giao dịch liên tiếp <= 10 ngày
        Check(lambda df: (df["date"].diff().dt.days.dropna() <= 10).all(),
              error="Lo hong thoi gian > 10 ngay (Rule 15)")
    ],
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 3. Chuỗi dữ liệu vĩ mô hằng tháng (macro_monthly.parquet)
# ------------------------------------------------------------------------------
MacroMonthlySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),
        "cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(100.0, 500.0)]),
        "fedfunds": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),
        "indpro": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 250.0)]),
        "vn_cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 300.0)]),
        "vn_rate": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),

        # Biến phái sinh (12 tháng đầu mang giá trị NaN do tính độ trễ)
        "cpi_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-10.0, 30.0)]),
        "cpi_mom": Column(pa.Float64, nullable=True, checks=[Check.in_range(-10.0, 10.0)]),
        "indpro_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-30.0, 30.0)]),
        "fedfunds_diff": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 5.0)]),
        "vn_cpi_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-10.0, 30.0)]),
        "vn_cpi_mom": Column(pa.Float64, nullable=True, checks=[Check.in_range(-10.0, 10.0)]),
        "vn_rate_diff": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 5.0)])
    },
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 4. Bảng Fact Lakehouse DuckDB (fact_timeseries)
# ------------------------------------------------------------------------------
FactTimeseriesSchema = DataFrameSchema(
    columns={
        "date_key": Column(pa.Int, nullable=False, checks=[Check.in_range(20150101, 20241231)], coerce=True),
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(VALID_INDICATORS_11)]
        ),
        "raw_value": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "log_value": Column(pa.Float64, nullable=True),
        "diff_value": Column(pa.Float64, nullable=True),
        "stationary_value": Column(pa.Float64, nullable=True),
        "daily_return": Column(pa.Float64, nullable=True),
        "log_return": Column(pa.Float64, nullable=True),
        "volume": Column("Int64", nullable=True, required=False, coerce=True),
        "outlier_flag": Column(pa.Bool, nullable=True, required=False, coerce=True)
    },
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 5. Bảng Fact Bluechips (fact_vn_bluechips / vn_bluechips_daily.parquet)
# ------------------------------------------------------------------------------
BluechipsSilverSchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),
        "ticker": Column(pa.String, nullable=False, checks=[Check.isin(VALID_BLUECHIPS_5)]),
        "sector_name": Column(pa.String, nullable=False, checks=[Check.isin(VALID_SECTORS_5)]),
        "open": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "high": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "low": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "volume": Column(pa.Int64, nullable=False, checks=[Check.greater_than_or_equal_to(0)]),
        "daily_return": Column(pa.Float64, nullable=True),
        "log_return": Column(pa.Float64, nullable=True, checks=[Check.in_range(-0.35, 0.35)])
    },
    checks=[
        Check(lambda df: (df["high"] >= df["low"]).all(), error="High < Low"),
        Check(lambda df: (df["volume"] >= 0).all(), error="Volume am")
    ],
    strict=True,
    coerce=True
)

BluechipsGoldSchema = DataFrameSchema(
    columns={
        "date_key": Column(pa.Int, nullable=False, checks=[Check.in_range(20150101, 20241231)], coerce=True),
        "ticker": Column(pa.String, nullable=False, checks=[Check.isin(VALID_BLUECHIPS_5)]),
        "sector_name": Column(pa.String, nullable=False, checks=[Check.isin(VALID_SECTORS_5)]),
        "open": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "high": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "low": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "volume": Column(pa.Int64, nullable=False, checks=[Check.greater_than_or_equal_to(0)]),
        "daily_return": Column(pa.Float64, nullable=True),
        "log_return": Column(pa.Float64, nullable=True, checks=[Check.in_range(-0.35, 0.35)])
    },
    checks=[
        Check(lambda df: (df["high"] >= df["low"]).all(), error="High < Low"),
        Check(lambda df: (df["volume"] >= 0).all(), error="Volume am")
    ],
    strict=True,
    coerce=True
)


# [P2-PANDERA-SCHEMA] Hợp đồng kiểm toán Pandera (24+ quy tắc, strict=True)
class _BluechipsSchemaDispatcher(DataFrameSchema):
    """Schema đa hình tự động kiểm tra strict=True cho cả Silver (date) và Gold (date_key)."""

    def validate(self, check_obj, *args, **kwargs):
        """Điều phối kiểm định DataFrame Bluechips theo schema tầng Silver hoặc tầng Gold."""
        if hasattr(check_obj, "columns"):
            if "date_key" in check_obj.columns:
                return BluechipsGoldSchema.validate(check_obj, *args, **kwargs)
            elif "date" in check_obj.columns:
                return BluechipsSilverSchema.validate(check_obj, *args, **kwargs)
        return BluechipsGoldSchema.validate(check_obj, *args, **kwargs)


BluechipsSchema = _BluechipsSchemaDispatcher(
    columns=BluechipsGoldSchema.columns,
    checks=BluechipsGoldSchema.checks,
    strict=False,
    coerce=True
)


# ------------------------------------------------------------------------------
# 6. Bảng Fact Decomposition Lakehouse DuckDB (fact_decomposition) - Phần 4
# ------------------------------------------------------------------------------
DecompositionSchema = DataFrameSchema(
    columns={
        "date_key": Column(pa.DateTime, nullable=False, coerce=True),
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(VALID_INDICATORS_11)]
        ),
        "frequency": Column(pa.String, nullable=False, checks=[Check.isin(["daily", "monthly", "D", "M"])]),
        "period": Column(pa.Int, nullable=False, checks=[Check.isin([12, 252])], coerce=True),
        "method": Column(pa.String, nullable=False, checks=[Check.equal_to("STL")]),
        "robust": Column(pa.Bool, nullable=False),
        "observed": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "trend_component": Column(pa.Float64, nullable=False),
        "seasonal_component": Column(pa.Float64, nullable=False),
        "residual_component": Column(pa.Float64, nullable=False),
        "seasonally_adjusted": Column(pa.Float64, nullable=False),
        "reconstruction_error": Column(
            pa.Float64,
            nullable=False,
            checks=[Check.less_than_or_equal_to(1e-10, error="Sai so tai dung vuot 1e-10")]
        )
    },
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 7. Bảng Fact Chow Test Lakehouse DuckDB (fact_chow_test) - Phần 4
# ------------------------------------------------------------------------------
ChowTestSchema = DataFrameSchema(
    columns={
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(VALID_INDICATORS_11)]
        ),
        "event_key": Column(pa.String, nullable=True),
        "event_date": Column(pa.DateTime, nullable=False, coerce=True),
        "target": Column(pa.String, nullable=False),
        "model": Column(pa.String, nullable=False),
        "f_stat": Column(pa.Float64, nullable=True, checks=[Check.greater_than_or_equal_to(0)]),
        "p_value": Column(pa.Float64, nullable=True, checks=[Check.in_range(0.0, 1.0)]),
        "df1": Column(pa.Int, nullable=True, coerce=True),
        "df2": Column(pa.Int, nullable=True, coerce=True),
        "n_before": Column(pa.Int, nullable=True, coerce=True),
        "n_after": Column(pa.Int, nullable=True, coerce=True),
        "significant_05": Column(pa.Bool, nullable=True),
        "significant_01": Column(pa.Bool, nullable=True)
    },
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 8. Cổng Kiểm Toán Đường Nhanh Pandera cho Speed Layer (2025–2026)
# ------------------------------------------------------------------------------
SpeedIndicatorDeltaSchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False, coerce=True),
        "close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)], coerce=True),
        "volume": Column(
            pa.Float64,
            nullable=True,
            required=False,
            checks=[Check.greater_than_or_equal_to(0)],
            coerce=True,
        ),
    },
    strict=False,
    coerce=True,
)

SpeedBluechipDeltaSchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False, coerce=True),
        "close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)], coerce=True),
        "open": Column(pa.Float64, nullable=True, required=False, checks=[Check.greater_than(0)], coerce=True),
        "high": Column(pa.Float64, nullable=True, required=False, checks=[Check.greater_than(0)], coerce=True),
        "low": Column(pa.Float64, nullable=True, required=False, checks=[Check.greater_than(0)], coerce=True),
        "volume": Column(
            pa.Float64,
            nullable=True,
            required=False,
            checks=[Check.greater_than_or_equal_to(0)],
            coerce=True,
        ),
    },
    checks=[
        Check(
            lambda df: True if not {"high", "low"}.issubset(df.columns) else bool((df["high"].fillna(df["low"]) >= df["low"].fillna(df["high"])).all()),
            error="Vi phạm quy tắc OHLC: high < low trên lô delta Speed Layer",
        )
    ],
    strict=False,
    coerce=True,
)


# [P2-SPEED-GATE] Cổng kiểm toán Pandera đường nhanh cho lô delta Speed Layer (2025–2026)
def validate_speed_delta(df_delta, kind: str = "indicator"):
    """
    Kiểm toán lô dữ liệu vi sai Speed Layer bằng Pandera trước khi ghi vào financial_macro_live.duckdb.
    - Đầu vào: DataFrame delta (kind='indicator' hoặc 'bluechip').
    - Xử lý: Kiểm tra không Null, giá > 0, volume >= 0, high >= low; tự động tách cách ly (Quarantine) bản ghi lỗi.
    - Đầu ra: Tuple (df_clean, quarantined_count).
    """
    if df_delta is None or len(df_delta) == 0:
        return df_delta, 0

    schema = SpeedBluechipDeltaSchema if kind == "bluechip" else SpeedIndicatorDeltaSchema
    df_work = df_delta.reset_index(drop=True).copy()
    try:
        validated = schema.validate(df_work, lazy=True)
        return validated, 0
    except pa.errors.SchemaErrors as err:
        bad_idx = set()
        if hasattr(err, "failure_cases") and err.failure_cases is not None and "index" in err.failure_cases.columns:
            for idx_val in err.failure_cases["index"].dropna().tolist():
                if isinstance(idx_val, (int, float)) and int(idx_val) in df_work.index:
                    bad_idx.add(int(idx_val))
        if not bad_idx:
            return df_work.iloc[0:0].copy(), len(df_work)
        df_clean = df_work.drop(index=list(bad_idx)).reset_index(drop=True)
        return df_clean, len(bad_idx)
