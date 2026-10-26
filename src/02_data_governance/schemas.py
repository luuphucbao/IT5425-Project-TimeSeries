# schemas.py - Bo quy tac kiem dinh hop dong du lieu bang Pandera
# Nhom 7 (Nhom 8 cu) - IT5425 | Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

from typing import List
import pandas as pd
import pandera as pa
from pandera import Column, Check, DataFrameSchema


# ------------------------------------------------------------------------------
# Danh muc hang so quy chuan toan he thong (11 chi so + 5 co phieu Bluechips)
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
# 1. Chuoi tai chinh rieng le (VNINDEX, SP500, OIL_WTI, US10Y, DXY, USDVND)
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
                # Cho phep bien do ky thuat [-8.0, 8.0] cho phien cat san WTI +0.01 USD (2020-04-20) va hoi phuc (2020-04-21)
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
# 2. Chuoi thi truong da dong bo lich giao dich (market_daily.parquet)
# ------------------------------------------------------------------------------
AlignedMarketDailySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),

        # Rule 16: Null Rate = 0% tren cac cot gia sau forward-fill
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

        # Co lich giao dich thuc te (phuc vu loai bo cac phien nghi Tet Nguyen Dan/Le khi chay VAR)
        "is_trading_day_vn": Column(pa.Bool, nullable=False),
        "is_trading_day_us": Column(pa.Bool, nullable=False)
    },
    checks=[
        # Rule 15: Gap giua 2 ngay giao dich lien tiep <= 10 ngay
        Check(lambda df: (df["date"].diff().dt.days.dropna() <= 10).all(),
              error="Lo hong thoi gian > 10 ngay (Rule 15)")
    ],
    strict=True,
    coerce=True
)


# ------------------------------------------------------------------------------
# 3. Chuoi du lieu vi mo hang thang (macro_monthly.parquet)
# ------------------------------------------------------------------------------
MacroMonthlySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),
        "cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(100.0, 500.0)]),
        "fedfunds": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),
        "indpro": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 250.0)]),
        "vn_cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 300.0)]),
        "vn_rate": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),

        # Bien phai sinh (12 thang dau mang gia tri NaN do tinh do tre)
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
# 4. Bang Fact Lakehouse DuckDB (fact_timeseries)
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
# 5. Bang Fact Bluechips (fact_vn_bluechips / vn_bluechips_daily.parquet)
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


class _BluechipsSchemaDispatcher(DataFrameSchema):
    """Schema da hinh tu dong kiem tra strict=True cho ca Silver (date) va Gold (date_key)."""

    def validate(self, check_obj, *args, **kwargs):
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
# 6. Bang Fact Decomposition Lakehouse DuckDB (fact_decomposition) - Phan 4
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
# 7. Bang Fact Chow Test Lakehouse DuckDB (fact_chow_test) - Phan 4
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
