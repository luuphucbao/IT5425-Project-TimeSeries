# schemas.py - Bo 18 quy tac kiem dinh hop dong du lieu bang Pandera
# Nhom 8 - IT5425 | Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import pandas as pd
import pandera as pa
from pandera import Column, Check, DataFrameSchema


# ------------------------------------------------------------------------------
# 1. Chuoi tai chinh rieng le (VNINDEX, SP500, OIL_WTI, US10Y, DXY)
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
                Check.in_range(-0.75, 0.75, include_min=True, include_max=True,
                               error="Loi suat vuot nguong [-75%, 75%] (Rule 8)"),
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
        )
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

        # Log returns
        "VNINDEX_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "SP500_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "OIL_WTI_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.75, 0.75)]),
        "US10Y_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.75, 0.75)]),
        "DXY_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.15, 0.15)])
    },
    checks=[
        # Rule 15: Gap giua 2 ngay giao dich lien tiep <= 10 ngay
        Check(lambda df: (df["date"].diff().dt.days.dropna() <= 10).all(),
              error="Lo hong thoi gian > 10 ngay (Rule 15)")
    ],
    strict=True
)


# ------------------------------------------------------------------------------
# 3. Chuoi du lieu vi mo hang thang (macro_monthly.parquet)
# ------------------------------------------------------------------------------
MacroMonthlySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),
        "cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(100.0, 500.0)]),
        "indpro": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 250.0)]),
        "fedfunds": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),
        # Bien phai sinh: 12 thang dau mang gia tri NaN do tinh do tre
        "cpi_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 30.0)]),
        "cpi_mom": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 10.0)]),
        "indpro_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-30.0, 30.0)]),
        "fedfunds_diff": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 5.0)])
    },
    strict=True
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
            checks=[Check.isin(["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"])]
        ),
        "raw_value": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "log_value": Column(pa.Float64, nullable=True),
        "diff_value": Column(pa.Float64, nullable=True),
        "stationary_value": Column(pa.Float64, nullable=True),
        "daily_return": Column(pa.Float64, nullable=True),
        "log_return": Column(pa.Float64, nullable=True),
        "volume": Column(pa.Int64, nullable=True, required=False, coerce=False)
    },
    strict=True
)


# ------------------------------------------------------------------------------
# 5. Bang Fact Decomposition Lakehouse DuckDB (fact_decomposition) - Phan 4
# ------------------------------------------------------------------------------
DecompositionSchema = DataFrameSchema(
    columns={
        "date_key": Column(pa.DateTime, nullable=False, coerce=True),
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"])]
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
# 6. Bang Fact Chow Test Lakehouse DuckDB (fact_chow_test) - Phan 4
# ------------------------------------------------------------------------------
ChowTestSchema = DataFrameSchema(
    columns={
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"])]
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

