# ==============================================================================
# TỆP: src/01_data_engineering/build_lakehouse.py
# PHÂN HỆ: Phần 1 — Kỹ nghệ Dữ liệu & Kiến trúc Lambda
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Xây dựng Star Schema tầng Gold (financial_macro.duckdb) và View ASOF JOIN.
# MỤC LỤC TAG PHẢN BIỆN (Ctrl+F):
#   - [P1-ASOF-JOIN] Tạo View ASOF LEFT JOIN theo ngày công bố chống Look-ahead Bias
# ==============================================================================
# build_lakehouse.py - tạo CSDL DuckDB theo mô hình Star Schema và nạp dữ liệu Gold
# Nhóm 8 - IT5425

import sys
from pathlib import Path
import pandas as pd
import duckdb

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

try:
    from .config import (
        START_DATE,
        END_DATE,
        INDICATORS,
        KEY_ECONOMIC_EVENTS,
        SILVER_DIR,
        DUCKDB_DATABASE_PATH,
    )
except (ImportError, ValueError):
    from config import (
        START_DATE,
        END_DATE,
        INDICATORS,
        KEY_ECONOMIC_EVENTS,
        SILVER_DIR,
        DUCKDB_DATABASE_PATH,
    )


def build_star_schema(con):
    """
    Khởi tạo lại toàn bộ các bảng Star Schema trong DuckDB từ tệp DDL schema.sql.
    Xóa các view và bảng cũ trước khi tạo mới để đảm bảo tính lũy nghiệm khi build lại.
    """
    schema_file = CURRENT_DIR / "schema.sql"
    if not schema_file.exists():
        raise FileNotFoundError(f"Khong tim thay file schema.sql tai: {schema_file}")

    with open(schema_file, "r", encoding="utf-8") as f:
        ddl_sql = f.read()

    # Xóa bảng và view cũ nếu có để đảm bảo tính lũy nghiệm khi build lại
    views_to_drop = [
        "v_sector_relative_strength",
        "v_market_macro_asof",
        "v_technical_window_features",
        "v_indicator_summary",
        "v_aligned_monthly",
        "v_market_daily_aligned",
    ]
    for v in views_to_drop:
        con.execute(f"DROP VIEW IF EXISTS {v};")

    tables_to_drop = [
        "fact_vn_bluechips",
        "fact_timeseries",
        "dim_events",
        "dim_indicator",
        "dim_date",
    ]
    for t in tables_to_drop:
        con.execute(f"DROP TABLE IF EXISTS {t};")

    con.execute(ddl_sql)
    print("   [OK] Da khoi tao cac bang Star Schema (dim_date, dim_indicator, dim_events, fact_timeseries, fact_vn_bluechips)")


def populate_dim_indicator(con):
    """Nạp danh mục 11 chỉ số thị trường và vĩ mô vào bảng chiều dim_indicator."""
    rows = []
    for key, item in INDICATORS.items():
        rows.append((
            key,
            item.get("name", key),
            item.get("category", "Uncategorized"),
            item.get("frequency", "Daily"),
            item.get("unit", ""),
            item.get("release_lag_days", 0),
            item.get("source", ""),
            item.get("description", "")
        ))

    con.executemany("""
        INSERT INTO dim_indicator (indicator_key, indicator_name, category, frequency, unit, release_lag_days, source_api, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, rows)
    count = con.execute("SELECT COUNT(*) FROM dim_indicator;").fetchone()[0]
    print(f"   [OK] Da nap {count} chi so vao bang dim_indicator")


def populate_dim_events(con):
    """Nạp danh sách các mốc sự kiện kinh tế trọng yếu vào bảng chiều dim_events."""
    rows = []
    for evt in KEY_ECONOMIC_EVENTS:
        rows.append((
            evt["event_key"],
            evt["event_date"],
            evt["event_name"],
            evt["impact_level"],
            evt["category"]
        ))

    con.executemany("""
        INSERT INTO dim_events (event_key, event_date, event_name, impact_level, category)
        VALUES (?, ?, ?, ?, ?);
    """, rows)
    count = con.execute("SELECT COUNT(*) FROM dim_events;").fetchone()[0]
    print(f"   [OK] Da nap {count} su kien vao bang dim_events")


def populate_dim_date(con):
    """
    Sinh chuỗi lịch đầy đủ theo ngày cho bảng chiều thời gian dim_date.
    Gắn cờ ngày giao dịch thực tế của sàn Việt Nam (HOSE) và Mỹ (NYSE) từ tầng Silver.
    """
    vn_file = (SILVER_DIR / "VNINDEX_clean.parquet").as_posix()
    us_file = (SILVER_DIR / "SP500_clean.parquet").as_posix()

    insert_date_sql = f"""
    INSERT INTO dim_date (
        date_key,
        full_date,
        year,
        quarter,
        month,
        week,
        day_of_week,
        is_trading_day_vn,
        is_trading_day_us
    )
    WITH calendar AS (
        SELECT unnest(generate_series(DATE '{START_DATE}', DATE '{END_DATE}', INTERVAL 1 DAY))::DATE AS dt
    ),
    vn_days AS (
        SELECT DISTINCT date::DATE AS dt FROM read_parquet('{vn_file}')
    ),
    us_days AS (
        SELECT DISTINCT date::DATE AS dt FROM read_parquet('{us_file}')
    )
    SELECT
        CAST(strftime(c.dt, '%Y%m%d') AS INT) AS date_key,
        c.dt AS full_date,
        EXTRACT(year FROM c.dt)::INT AS year,
        EXTRACT(quarter FROM c.dt)::INT AS quarter,
        EXTRACT(month FROM c.dt)::INT AS month,
        EXTRACT(week FROM c.dt)::INT AS week,
        EXTRACT(isodow FROM c.dt)::INT AS day_of_week,
        CASE WHEN v.dt IS NOT NULL THEN TRUE ELSE FALSE END AS is_trading_day_vn,
        CASE WHEN u.dt IS NOT NULL THEN TRUE ELSE FALSE END AS is_trading_day_us
    FROM calendar c
    LEFT JOIN vn_days v ON c.dt = v.dt
    LEFT JOIN us_days u ON c.dt = u.dt
    ORDER BY c.dt;
    """
    con.execute(insert_date_sql)
    count = con.execute("SELECT COUNT(*) FROM dim_date;").fetchone()[0]
    vn_trade_count = con.execute("SELECT COUNT(*) FROM dim_date WHERE is_trading_day_vn = TRUE;").fetchone()[0]
    us_trade_count = con.execute("SELECT COUNT(*) FROM dim_date WHERE is_trading_day_us = TRUE;").fetchone()[0]
    print(f"   [OK] Da tao {count} ngay vao dim_date (HOSE: {vn_trade_count} ngay gd, NYSE: {us_trade_count} ngay gd)")


def populate_fact_timeseries(con):
    """
    Nạp dữ liệu 6 chuỗi thị trường ngày và 5 chuỗi vĩ mô tháng từ Parquet Silver vào bảng fact_timeseries.
    Chuẩn hóa cột raw_value, log_value, daily_return, log_return, volume và outlier_flag.
    """
    # 1. Nạp 6 chuỗi thị trường & tỷ giá từ các tệp Parquet riêng lẻ
    market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
    total_market_rows = 0

    for key in market_keys:
        pq_path = (SILVER_DIR / f"{key}_clean.parquet").as_posix()
        if not (SILVER_DIR / f"{key}_clean.parquet").exists():
            print(f"   [Canh bao] Khong tim thay {key}_clean.parquet, bo qua.")
            continue

        sql = f"""
        INSERT INTO fact_timeseries (
            date_key,
            indicator_key,
            raw_value,
            log_value,
            daily_return,
            log_return,
            volume,
            outlier_flag
        )
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            '{key}' AS indicator_key,
            close AS raw_value,
            CASE WHEN close > 0 THEN ln(close) ELSE NULL END AS log_value,
            daily_return,
            log_return,
            {'volume' if 'volume' in pd.read_parquet(pq_path).columns else 'NULL AS volume'},
            {'outlier_flag' if 'outlier_flag' in pd.read_parquet(pq_path).columns else 'FALSE AS outlier_flag'}
        FROM read_parquet('{pq_path}')
        WHERE close IS NOT NULL;
        """
        con.execute(sql)
        key_count = con.execute(f"SELECT COUNT(*) FROM fact_timeseries WHERE indicator_key = '{key}';").fetchone()[0]
        total_market_rows += key_count
        print(f"      -> Da nap {key:10}: {key_count} ban ghi vao fact_timeseries")

    # 2. Nạp 5 chuỗi vĩ mô từ macro_monthly.parquet
    macro_path = (SILVER_DIR / "macro_monthly.parquet").as_posix()
    if (SILVER_DIR / "macro_monthly.parquet").exists():
        # CPI
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume, outlier_flag)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'CPI' AS indicator_key,
            cpi AS raw_value,
            CASE WHEN cpi > 0 THEN ln(cpi) ELSE NULL END AS log_value,
            cpi_mom / 100.0 AS daily_return,
            NULL AS log_return,
            NULL AS volume,
            FALSE AS outlier_flag
        FROM read_parquet('{macro_path}')
        WHERE cpi IS NOT NULL;
        """)

        # FEDFUNDS
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume, outlier_flag)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'FEDFUNDS' AS indicator_key,
            fedfunds AS raw_value,
            NULL AS log_value,
            fedfunds_diff AS daily_return,
            NULL AS log_return,
            NULL AS volume,
            FALSE AS outlier_flag
        FROM read_parquet('{macro_path}')
        WHERE fedfunds IS NOT NULL;
        """)

        # INDPRO
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume, outlier_flag)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'INDPRO' AS indicator_key,
            indpro AS raw_value,
            CASE WHEN indpro > 0 THEN ln(indpro) ELSE NULL END AS log_value,
            indpro_yoy / 100.0 AS daily_return,
            NULL AS log_return,
            NULL AS volume,
            FALSE AS outlier_flag
        FROM read_parquet('{macro_path}')
        WHERE indpro IS NOT NULL;
        """)

        # VN_CPI
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume, outlier_flag)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'VN_CPI' AS indicator_key,
            vn_cpi AS raw_value,
            CASE WHEN vn_cpi > 0 THEN ln(vn_cpi) ELSE NULL END AS log_value,
            vn_cpi_mom / 100.0 AS daily_return,
            NULL AS log_return,
            NULL AS volume,
            FALSE AS outlier_flag
        FROM read_parquet('{macro_path}')
        WHERE vn_cpi IS NOT NULL;
        """)

        # VN_RATE
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume, outlier_flag)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'VN_RATE' AS indicator_key,
            vn_rate AS raw_value,
            NULL AS log_value,
            vn_rate_diff AS daily_return,
            NULL AS log_return,
            NULL AS volume,
            FALSE AS outlier_flag
        FROM read_parquet('{macro_path}')
        WHERE vn_rate IS NOT NULL;
        """)

        macro_count = con.execute("SELECT COUNT(*) FROM fact_timeseries WHERE indicator_key IN ('CPI', 'FEDFUNDS', 'INDPRO', 'VN_CPI', 'VN_RATE');").fetchone()[0]
        print(f"      -> Da nap 5 bien vi mo (CPI, FEDFUNDS, INDPRO, VN_CPI, VN_RATE): {macro_count} ban ghi")

    total_fact = con.execute("SELECT COUNT(*) FROM fact_timeseries;").fetchone()[0]
    print(f"   [OK] Tong cong fact_timeseries: {total_fact} ban ghi")


def populate_fact_vn_bluechips(con):
    """Nạp dữ liệu giao dịch OHLCV và lợi suất của 5 cổ phiếu Bluechips vào bảng fact_vn_bluechips."""
    bc_path = (SILVER_DIR / "vn_bluechips_daily.parquet").as_posix()
    if not (SILVER_DIR / "vn_bluechips_daily.parquet").exists():
        print("   [Canh bao] Khong tim thay vn_bluechips_daily.parquet, bo qua fact_vn_bluechips.")
        return

    con.execute(f"""
    INSERT INTO fact_vn_bluechips (
        date_key, ticker, sector_name, open, high, low, close, volume, daily_return, log_return
    )
    SELECT
        CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
        ticker,
        sector_name,
        open, high, low, close, volume, daily_return, log_return
    FROM read_parquet('{bc_path}')
    WHERE close IS NOT NULL;
    """)
    count = con.execute("SELECT COUNT(*) FROM fact_vn_bluechips;").fetchone()[0]
    tickers = [r[0] for r in con.execute("SELECT DISTINCT ticker FROM fact_vn_bluechips ORDER BY ticker;").fetchall()]
    print(f"   [OK] Da nap {count} ban ghi vao fact_vn_bluechips ({len(tickers)} ma: {', '.join(tickers)})")


# [P1-ASOF-JOIN] Tạo View ASOF LEFT JOIN theo ngày công bố chống Look-ahead Bias
def create_useful_views(con):
    """
    Tạo hệ thống OLAP View trên tầng Gold phục vụ phân tích và trực quan hóa.
    Bao gồm View ASOF LEFT JOIN chống Look-ahead Bias, Window Functions kỹ thuật và sức mạnh tương đối Bluechips.
    """
    daily_file = (SILVER_DIR / "market_daily.parquet").as_posix()
    monthly_file = (SILVER_DIR / "aligned_monthly.parquet").as_posix()

    if (SILVER_DIR / "market_daily.parquet").exists():
        con.execute(f"""
        CREATE OR REPLACE VIEW v_market_daily_aligned AS
        SELECT * FROM read_parquet('{daily_file}');
        """)

    if (SILVER_DIR / "aligned_monthly.parquet").exists():
        con.execute(f"""
        CREATE OR REPLACE VIEW v_aligned_monthly AS
        SELECT * FROM read_parquet('{monthly_file}');
        """)

    # View thống kê tổng hợp
    con.execute("""
    CREATE OR REPLACE VIEW v_indicator_summary AS
    SELECT
        i.indicator_key,
        i.indicator_name,
        i.category,
        i.frequency,
        i.release_lag_days,
        COUNT(f.raw_value) AS total_observations,
        MIN(d.full_date) AS start_date,
        MAX(d.full_date) AS end_date,
        ROUND(AVG(f.raw_value), 2) AS mean_value,
        ROUND(MIN(f.raw_value), 2) AS min_value,
        ROUND(MAX(f.raw_value), 2) AS max_value
    FROM fact_timeseries f
    JOIN dim_indicator i ON f.indicator_key = i.indicator_key
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY i.indicator_key, i.indicator_name, i.category, i.frequency, i.release_lag_days
    ORDER BY i.category, i.indicator_key;
    """)

    # View ASOF JOIN có cộng bù độ trễ công bố thực tế
    con.execute("""
    CREATE OR REPLACE VIEW v_market_macro_asof AS
    WITH market_daily_base AS (
        SELECT 
            d.full_date,
            d.date_key,
            MAX(CASE WHEN f.indicator_key = 'VNINDEX' THEN f.raw_value END) AS vnindex_close,
            MAX(CASE WHEN f.indicator_key = 'VNINDEX' THEN f.log_return END) AS vnindex_return,
            MAX(CASE WHEN f.indicator_key = 'SP500' THEN f.log_return END) AS sp500_return,
            MAX(CASE WHEN f.indicator_key = 'OIL_WTI' THEN f.log_return END) AS oil_return,
            MAX(CASE WHEN f.indicator_key = 'DXY' THEN f.log_return END) AS dxy_return,
            MAX(CASE WHEN f.indicator_key = 'US10Y' THEN f.raw_value END) AS us10y_yield,
            MAX(CASE WHEN f.indicator_key = 'USDVND' THEN f.raw_value END) AS usdvnd_close,
            MAX(CASE WHEN f.indicator_key = 'USDVND' THEN f.log_return END) AS usdvnd_return
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key IN ('VNINDEX', 'SP500', 'OIL_WTI', 'DXY', 'US10Y', 'USDVND')
        GROUP BY d.full_date, d.date_key
    ),
    macro_cpi AS (
        SELECT (d.full_date + INTERVAL 15 DAY)::DATE AS release_date, f.raw_value AS cpi_index, f.daily_return AS cpi_mom
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'CPI'
    ),
    macro_fed AS (
        SELECT (d.full_date + INTERVAL 1 DAY)::DATE AS release_date, f.raw_value AS fedfunds_rate, f.daily_return AS fedfunds_diff
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'FEDFUNDS'
    ),
    macro_indpro AS (
        SELECT (d.full_date + INTERVAL 16 DAY)::DATE AS release_date, f.raw_value AS indpro_index, f.daily_return AS indpro_mom
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'INDPRO'
    ),
    macro_vncpi AS (
        SELECT (d.full_date + INTERVAL 5 DAY)::DATE AS release_date, f.raw_value AS vn_cpi_index, f.daily_return AS vn_cpi_mom
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'VN_CPI'
    ),
    macro_vnrate AS (
        SELECT (d.full_date + INTERVAL 1 DAY)::DATE AS release_date, f.raw_value AS vn_rate, f.daily_return AS vn_rate_diff
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'VN_RATE'
    )
    SELECT 
        m.full_date,
        m.date_key,
        m.vnindex_close,
        m.vnindex_return,
        m.sp500_return,
        m.oil_return,
        m.dxy_return,
        m.us10y_yield,
        m.usdvnd_close,
        m.usdvnd_return,
        c.cpi_index,
        c.cpi_mom,
        f.fedfunds_rate,
        f.fedfunds_diff,
        p.indpro_index,
        vc.vn_cpi_index,
        vc.vn_cpi_mom,
        vr.vn_rate
    FROM market_daily_base m
    ASOF LEFT JOIN macro_cpi c 
        ON m.full_date >= c.release_date
    ASOF LEFT JOIN macro_fed f 
        ON m.full_date >= f.release_date
    ASOF LEFT JOIN macro_indpro p
        ON m.full_date >= p.release_date
    ASOF LEFT JOIN macro_vncpi vc
        ON m.full_date >= vc.release_date
    ASOF LEFT JOIN macro_vnrate vr
        ON m.full_date >= vr.release_date
    ORDER BY m.full_date;
    """)

    # View đẩy tính toán SQL Window Functions xuống CSDL
    con.execute("""
    CREATE OR REPLACE VIEW v_technical_window_features AS
    SELECT 
        d.full_date,
        f.date_key,
        f.indicator_key,
        f.raw_value,
        f.log_return,
        ROUND(AVG(f.raw_value) OVER (
            PARTITION BY f.indicator_key 
            ORDER BY f.date_key 
            ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
        ), 4) AS sma_20,
        ROUND(AVG(f.raw_value) OVER (
            PARTITION BY f.indicator_key 
            ORDER BY f.date_key 
            ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
        ), 4) AS sma_50,
        ROUND(STDDEV(f.log_return) OVER (
            PARTITION BY f.indicator_key 
            ORDER BY f.date_key 
            ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
        ) * SQRT(252), 4) AS rolling_volatility_20d,
        LAG(f.log_return, 1) OVER (
            PARTITION BY f.indicator_key 
            ORDER BY f.date_key
        ) AS lag_1_return,
        LAG(f.log_return, 5) OVER (
            PARTITION BY f.indicator_key 
            ORDER BY f.date_key
        ) AS lag_5_return
    FROM fact_timeseries f
    JOIN dim_date d ON f.date_key = d.date_key;
    """)

    # View sức mạnh tương đối (Relative Strength) nhóm cổ phiếu Bluechips
    con.execute("""
    CREATE OR REPLACE VIEW v_sector_relative_strength AS
WITH first_dates AS (
    SELECT ticker, MIN(date_key) AS min_date_key
    FROM fact_vn_bluechips
    GROUP BY ticker
),
base_prices AS (
    SELECT b.ticker, b.close AS base_close
    FROM fact_vn_bluechips b
    JOIN first_dates f ON b.ticker = f.ticker AND b.date_key = f.min_date_key
),
vn_first_date AS (
    SELECT MIN(date_key) AS min_date_key
    FROM fact_timeseries
    WHERE indicator_key = 'VNINDEX'
),
vnindex_base AS (
    SELECT f.raw_value AS base_vnindex
    FROM fact_timeseries f
    JOIN vn_first_date v ON f.date_key = v.min_date_key
    WHERE f.indicator_key = 'VNINDEX'
)
SELECT 
    d.full_date,
    b.date_key,
    b.ticker,
    b.sector_name,
    b.close,
    ROUND((b.close / bp.base_close) * 100.0, 2) AS normalized_score_100,
    ROUND(((b.close / bp.base_close) - (COALESCE(f_vn.raw_value, bp.base_close) / vb.base_vnindex)) * 100.0, 2) AS excess_return_vs_vnindex,
    b.daily_return,
    b.log_return,
    b.volume
FROM fact_vn_bluechips b
JOIN dim_date d ON b.date_key = d.date_key
JOIN base_prices bp ON b.ticker = bp.ticker
CROSS JOIN vnindex_base vb
LEFT JOIN fact_timeseries f_vn ON b.date_key = f_vn.date_key AND f_vn.indicator_key = 'VNINDEX'
ORDER BY b.ticker, b.date_key;
    """)

    print("   [OK] Da tao cac VIEW tien ich: v_market_daily_aligned, v_aligned_monthly, v_indicator_summary, v_market_macro_asof, v_technical_window_features, v_sector_relative_strength")


def run_build():
    """
    Điều phối toàn bộ quy trình khởi tạo DuckDB Lakehouse tầng Gold (Star Schema).
    Thực thi lần lượt tạo DDL, nạp các bảng Dim/Fact, tạo OLAP View và in bảng kiểm tra tổng hợp.
    """
    print("=" * 65)
    print("BAT DAU KHOI TAO DUCKDB LAKEHOUSE - TANG GOLD (STAR SCHEMA)")
    print("=" * 65)

    DUCKDB_DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db_file = str(DUCKDB_DATABASE_PATH)
    print(f"-> Database path: {db_file}\n")

    con = duckdb.connect(db_file)

    try:
        print("[1/6] Khoi tao Star Schema DDL...")
        build_star_schema(con)

        print("\n[2/6] Nap bang chieu chi so (dim_indicator)...")
        populate_dim_indicator(con)

        print("\n[3/6] Nap bang chieu su kien (dim_events)...")
        populate_dim_events(con)

        print("\n[4/6] Tao bang chieu thoi gian (dim_date)...")
        populate_dim_date(con)

        print("\n[5/6] Nap du lieu vao bang Fact trung tam (fact_timeseries)...")
        populate_fact_timeseries(con)

        print("\n[6/6] Nap du lieu vao bang Fact Bluechips (fact_vn_bluechips)...")
        populate_fact_vn_bluechips(con)

        print("\n-> Tao cac OLAP View ho tro...")
        create_useful_views(con)

        # In thống kê kiểm tra
        print("\n" + "=" * 65)
        print("KIEM TRA DU LIEU TANG GOLD (v_indicator_summary):")
        print("=" * 65)
        df_summary = con.execute("SELECT * FROM v_indicator_summary;").df()
        print(df_summary.to_string(index=False))

        file_size_kb = DUCKDB_DATABASE_PATH.stat().st_size / 1024
        print("\n" + "=" * 65)
        print(f"HOAN THANH KHOI TAO CSDL DUCKDB GOLD!")
        print(f"Tep CSDL: {DUCKDB_DATABASE_PATH.name} ({file_size_kb:.1f} KB)")
        print("=" * 65)

    finally:
        con.close()


if __name__ == "__main__":
    run_build()
