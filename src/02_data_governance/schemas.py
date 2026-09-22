# schemas.py - Bo 18 quy tac hop dong du lieu (Data Validation Schema Contracts) bang Pandera
# Nhom 8 - IT5425 | Thanh vien 2: Nguyen Thanh Long (20235142)

import os
os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

import pandas as pd
import pandera as pa
from pandera import Column, Check, DataFrameSchema


# ==============================================================================
# 1. SCHEMA CHO TUNG CHUOI TAI CHINH RIENG LE (VNINDEX, SP500, OIL_WTI, US10Y, DXY)
# Doi chieu: data/02_silver/{key}_clean.parquet & Phan 2 Bao cao
# ==============================================================================

MarketSeriesCleanSchema = DataFrameSchema(
    columns={
        # Rule 1: Cot date phai la datetime va khong duoc null
        "date": Column(
            pa.DateTime,
            nullable=False,
            checks=[
                # Rule 12: Khong duoc trung lap ngay
                Check(lambda s: ~s.duplicated(), error="Trung lap moc thoi gian (Duplicate timestamps)"),
                # Rule 13: Thoi gian phai sap xep tang dan don dieu
                Check(lambda s: s.is_monotonic_increasing, error="Du lieu khong sap xep tang dan theo thoi gian"),
                # Rule 14: Nam trong gioi han nghien cuu 10 nam (2015-01-01 den 2024-12-31)
                Check(lambda s: (s >= pd.Timestamp("2015-01-01")) & (s <= pd.Timestamp("2024-12-31")),
                      error="Moc thoi gian vuot ngoai pham vi de tai 2015 - 2024")
            ]
        ),
        # Rule 2: Gia dong cua close phai la so thuc, khong null
        "close": Column(
            pa.Float64,
            nullable=False,
            checks=[
                # Rule 6: Chặn giá âm (Non-negative / strictly positive)
                Check.greater_than(0, error="Gia dong cua phai lon hon 0 (Strictly positive)")
            ],
            coerce=True
        ),
        # Rule 3: daily_return va log_return la so thuc
        "daily_return": Column(
            pa.Float64,
            nullable=True,  # Dong dau tien co the null truoc khi drop
            coerce=True
        ),
        "log_return": Column(
            pa.Float64,
            nullable=True,
            checks=[
                # Rule 8: Bien do loi suat ngay phai hop ly kinh te ([-75%, +75%] de bao quat ca cu soc Dau WTI -60.2% va US10Y +40.5% thang 4/2020)
                Check.in_range(-0.75, 0.75, include_min=True, include_max=True,
                               error="Loi suat ngay vuot bien do bien dong thuc te cua thi truong"),
                # Rule 17: Kiem tra khong co gia tri vo cuc (inf hoac -inf do chia 0)
                Check(lambda s: ~s.isin([float("inf"), float("-inf")]),
                      error="Phat hien gia tri vo cuc (Infinite value) trong log return")
            ],
            coerce=True
        ),
        # Rule 4: Volume (neu co, dac biet o VNINDEX) phai >= 0 va la kieu so nguyen
        "volume": Column(
            pa.Int64,
            nullable=True,
            required=False,
            checks=[
                # Rule 7: Khoi luong giao dich phai khong am
                Check.greater_than_or_equal_to(0, error="Khoi luong giao dich khong the am")
            ],
            coerce=True
        )
    },
    strict=False,  # Cho phep cac cot phu neu co (open, high, low)
    coerce=True
)


# ==============================================================================
# 2. SCHEMA CHO BANG THI TRUONG DONG BO LICH GIAO DICH (market_daily.parquet)
# Doi chieu: Quy trinh Forward-fill dong bo HOSE va NYSE trong Bao cao Muc 3.1
# ==============================================================================

AlignedMarketDailySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),

        # Rule 16: Sau khi forward-fill (ffill), cac cot gia dong cua KHONG duoc phep con null (Null Rate = 0%)
        "VNINDEX_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "SP500_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "OIL_WTI_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        "US10Y_close": Column(pa.Float64, nullable=False, checks=[
            # Rule 9: Lai suat trai phieu US10Y phai hop ly [0%, 25%]
            Check.in_range(0.0, 25.0, error="Lai suat trai phieu My US10Y bat thuong")
        ]),
        "DXY_close": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),

        # Cac cot log return da duoc tinh toan lai
        "VNINDEX_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "SP500_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.35, 0.35)]),
        "OIL_WTI_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.75, 0.75)]),
        "US10Y_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.75, 0.75)]),
        "DXY_log_return": Column(pa.Float64, nullable=False, checks=[Check.in_range(-0.15, 0.15)])
    },
    checks=[
        # Rule 15: Gap Detection - Khoang cach giua 2 ngay giao dich lien tiep khong qua 10 ngay (tranh dut gay du lieu)
        Check(lambda df: (df["date"].diff().dt.days.dropna() <= 10).all(),
              error="Phat hien lo hong thoi gian (Gap > 10 ngay) giua cac ngay giao dich")
    ],
    strict=True
)


# ==============================================================================
# 3. SCHEMA CHO DU LIEU VI MO HANG THANG (macro_monthly.parquet)
# Doi chieu: Muc 4.2 Bao cao (Bien doi so lieu vi mo)
# ==============================================================================

MacroMonthlySchema = DataFrameSchema(
    columns={
        "date": Column(pa.DateTime, nullable=False),
        # Rule 10: Chi so gia tieu dung CPI va San xuat cong nghiep INDPRO phai > 0 va < 500
        "cpi": Column(pa.Float64, nullable=False, checks=[Check.in_range(100.0, 500.0)]),
        "indpro": Column(pa.Float64, nullable=False, checks=[Check.in_range(50.0, 250.0)]),
        # Rule 9 (bo sung): Lai suat Fed Funds nam trong dai [0%, 25%]
        "fedfunds": Column(pa.Float64, nullable=False, checks=[Check.in_range(0.0, 25.0)]),
        # Rule 11: Lam phat nam (CPI YoY) khong the am sau hoac sieu lam phat tai My ([-5%, +30%])
        # Luu y: 12 thang dau tien mang gia tri NaN do tinh do tre 1 nam (pct_change(12)) nen nullable=True
        "cpi_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 30.0)]),
        "cpi_mom": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 10.0)]),
        "indpro_yoy": Column(pa.Float64, nullable=True, checks=[Check.in_range(-30.0, 30.0)]),
        "fedfunds_diff": Column(pa.Float64, nullable=True, checks=[Check.in_range(-5.0, 5.0)])
    },
    strict=True
)


# ==============================================================================
# 4. SCHEMA CHO BANG FACT TANG GOLD (fact_timeseries)
# Doi chieu: schema.sql & Star Schema DDL trong DuckDB
# ==============================================================================

FactTimeseriesSchema = DataFrameSchema(
    columns={
        # Rule 5: Khoa ngoai date_key dinh dang YYYYMMDD (vi du: 20150101 den 20241231)
        "date_key": Column(pa.Int, nullable=False, checks=[Check.in_range(20150101, 20241231)], coerce=True),
        # Rule 18: indicator_key phai thuoc dung danh muc 8 chi so da dinh nghia
        "indicator_key": Column(
            pa.String,
            nullable=False,
            checks=[Check.isin(["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "CPI", "FEDFUNDS", "INDPRO"])]
        ),
        "raw_value": Column(pa.Float64, nullable=False, checks=[Check.greater_than(0)]),
        # log_value co the null voi FEDFUNDS vi lai suat co thoi diem tiệm cận 0% khong lay ln()
        "log_value": Column(pa.Float64, nullable=True),
        "daily_return": Column(pa.Float64, nullable=True),
        "log_return": Column(pa.Float64, nullable=True),
        "volume": Column(pa.Int64, nullable=True, required=False, coerce=False)
    },
    strict=True
)