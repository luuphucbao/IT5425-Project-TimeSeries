# build_lakehouse.py - tao csdl duckdb theo mo hinh star schema va nap du lieu gold
# Nhom 8 - IT5425

import sys
from pathlib import Path
import pandas as pd
import duckdb

# Them thu muc hien tai vao sys.path de import config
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


DEFAULT_SCHEMA_DDL = """
-- 1. Bang chieu thoi gian (dim_date)
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    week INT NOT NULL,
    day_of_week INT NOT NULL,
    is_trading_day_vn BOOLEAN,
    is_trading_day_us BOOLEAN
);

-- 2. Bang chieu chi so (dim_indicator)
CREATE TABLE IF NOT EXISTS dim_indicator (
    indicator_key VARCHAR(50) PRIMARY KEY,
    indicator_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    frequency VARCHAR(20) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    source_api VARCHAR(50) NOT NULL,
    description VARCHAR(255)
);

-- 3. Bang chieu su kien kinh te / diem gay cau truc (dim_events)
CREATE TABLE IF NOT EXISTS dim_events (
    event_key VARCHAR(50) PRIMARY KEY,
    event_date DATE NOT NULL,
    event_name VARCHAR(100) NOT NULL,
    impact_level VARCHAR(20) NOT NULL,
    category VARCHAR(50) NOT NULL
);

-- 4. Bang Fact trung tam (fact_timeseries)
CREATE TABLE IF NOT EXISTS fact_timeseries (
    date_key INT NOT NULL REFERENCES dim_date(date_key),
    indicator_key VARCHAR(50) NOT NULL REFERENCES dim_indicator(indicator_key),
    raw_value DOUBLE,
    log_value DOUBLE,
    daily_return DOUBLE,
    log_return DOUBLE,
    volume BIGINT,
    PRIMARY KEY (date_key, indicator_key)
);
"""


def build_star_schema(con):
    # Doc file DDL schema.sql neu co, neu khong thi dung DDL mac dinh
    schema_file = CURRENT_DIR / "schema.sql"
    if schema_file.exists():
        with open(schema_file, "r", encoding="utf-8") as f:
            ddl_sql = f.read()
    else:
        ddl_sql = DEFAULT_SCHEMA_DDL

    # Xoa bang cu neu can de dam bao moi lan build deu sach se
    con.execute("DROP TABLE IF EXISTS fact_timeseries;")
    con.execute("DROP TABLE IF EXISTS dim_events;")
    con.execute("DROP TABLE IF EXISTS dim_indicator;")
    con.execute("DROP TABLE IF EXISTS dim_date;")

    con.execute(ddl_sql)
    print("   [OK] Da khoi tao 4 bang Star Schema (dim_date, dim_indicator, dim_events, fact_timeseries)")


def populate_dim_indicator(con):
    # Nap danh muc chi so tu config vao dim_indicator
    rows = []
    for key, item in INDICATORS.items():
        rows.append((
            key,
            item.get("name", key),
            item.get("category", "Uncategorized"),
            item.get("frequency", "Daily"),
            item.get("unit", ""),
            item.get("source", ""),
            item.get("description", "")
        ))

    con.executemany("""
        INSERT INTO dim_indicator (indicator_key, indicator_name, category, frequency, unit, source_api, description)
        VALUES (?, ?, ?, ?, ?, ?, ?);
    """, rows)
    count = con.execute("SELECT COUNT(*) FROM dim_indicator;").fetchone()[0]
    print(f"   [OK] Da nap {count} chi so vao bang dim_indicator")


def populate_dim_events(con):
    # Nap cac moc su kien kinh te / diem gay cau truc tu config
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
    # Tao toan bo cac ngay tu START_DATE den END_DATE
    vn_file = (SILVER_DIR / "VNINDEX_clean.parquet").as_posix()
    us_file = (SILVER_DIR / "SP500_clean.parquet").as_posix()

    vn_file_path = SILVER_DIR / "VNINDEX_clean.parquet"
    if vn_file_path.exists():
        vn_cte = f"vn_days AS (SELECT DISTINCT date::DATE AS dt FROM read_parquet('{vn_file_path.as_posix()}'))"
        vn_join = "LEFT JOIN vn_days v ON c.dt = v.dt"
        vn_select = "CASE WHEN v.dt IS NOT NULL THEN TRUE ELSE FALSE END AS is_trading_day_vn"
    else:
        vn_cte = "vn_days AS (SELECT '1900-01-01'::DATE AS dt WHERE 1=0)"
        vn_join = "LEFT JOIN vn_days v ON c.dt = v.dt"
        vn_select = "FALSE AS is_trading_day_vn"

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
    {vn_cte},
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
        {vn_select},
        CASE WHEN u.dt IS NOT NULL THEN TRUE ELSE FALSE END AS is_trading_day_us
    FROM calendar c
    {vn_join}
    LEFT JOIN us_days u ON c.dt = u.dt
    ORDER BY c.dt;
    """
    con.execute(insert_date_sql)
    count = con.execute("SELECT COUNT(*) FROM dim_date;").fetchone()[0]
    vn_trade_count = con.execute("SELECT COUNT(*) FROM dim_date WHERE is_trading_day_vn = TRUE;").fetchone()[0]
    us_trade_count = con.execute("SELECT COUNT(*) FROM dim_date WHERE is_trading_day_us = TRUE;").fetchone()[0]
    print(f"   [OK] Da tao {count} ngay vao dim_date (HOSE: {vn_trade_count} ngay gd, NYSE: {us_trade_count} ngay gd)")


def populate_fact_timeseries(con):
    # 1. Nap 5 chuoi thi truong tu cac file parquet rieng le
    market_keys = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]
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
            volume
        )
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            '{key}' AS indicator_key,
            close AS raw_value,
            CASE WHEN close > 0 THEN ln(close) ELSE NULL END AS log_value,
            daily_return,
            log_return,
            volume
        FROM read_parquet('{pq_path}')
        WHERE close IS NOT NULL;
        """
        con.execute(sql)
        key_count = con.execute(f"SELECT COUNT(*) FROM fact_timeseries WHERE indicator_key = '{key}';").fetchone()[0]
        total_market_rows += key_count
        print(f"      -> Da nap {key:10}: {key_count} ban ghi vao fact_timeseries")

    # 2. Nap cac chuoi vi mo tu macro_monthly.parquet
    macro_path = (SILVER_DIR / "macro_monthly.parquet").as_posix()
    if (SILVER_DIR / "macro_monthly.parquet").exists():
        # CPI
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'CPI' AS indicator_key,
            cpi AS raw_value,
            CASE WHEN cpi > 0 THEN ln(cpi) ELSE NULL END AS log_value,
            cpi_mom / 100.0 AS daily_return,
            NULL AS log_return,
            NULL AS volume
        FROM read_parquet('{macro_path}')
        WHERE cpi IS NOT NULL;
        """)

        # FEDFUNDS
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'FEDFUNDS' AS indicator_key,
            fedfunds AS raw_value,
            NULL AS log_value,
            fedfunds_diff AS daily_return,
            NULL AS log_return,
            NULL AS volume
        FROM read_parquet('{macro_path}')
        WHERE fedfunds IS NOT NULL;
        """)

        # INDPRO
        con.execute(f"""
        INSERT INTO fact_timeseries (date_key, indicator_key, raw_value, log_value, daily_return, log_return, volume)
        SELECT
            CAST(strftime(date, '%Y%m%d') AS INT) AS date_key,
            'INDPRO' AS indicator_key,
            indpro AS raw_value,
            CASE WHEN indpro > 0 THEN ln(indpro) ELSE NULL END AS log_value,
            indpro_yoy / 100.0 AS daily_return,
            NULL AS log_return,
            NULL AS volume
        FROM read_parquet('{macro_path}')
        WHERE indpro IS NOT NULL;
        """)
        macro_count = con.execute("SELECT COUNT(*) FROM fact_timeseries WHERE indicator_key IN ('CPI', 'FEDFUNDS', 'INDPRO');").fetchone()[0]
        print(f"      -> Da nap cac bien vi mo (CPI, FEDFUNDS, INDPRO): {macro_count} ban ghi")

    total_fact = con.execute("SELECT COUNT(*) FROM fact_timeseries;").fetchone()[0]
    print(f"   [OK] Tong cong fact_timeseries: {total_fact} ban ghi")


def create_useful_views(con):
    # Tao cac VIEW tien ich de cac ban lam P2, P5, P6, P8 truy van truc tiep
    daily_file = (SILVER_DIR / "market_daily.parquet").as_posix()
    monthly_file = (SILVER_DIR / "aligned_monthly.parquet").as_posix()

    # View dong bo hang ngay (da ffill, san sang de tinh tuong quan)
    if (SILVER_DIR / "market_daily.parquet").exists():
        con.execute(f"""
        CREATE OR REPLACE VIEW v_market_daily_aligned AS
        SELECT * FROM read_parquet('{daily_file}');
        """)

    # View dong bo hang thang (kem vi mo, san sang cho mo hinh VAR o Phan 5)
    if (SILVER_DIR / "aligned_monthly.parquet").exists():
        con.execute(f"""
        CREATE OR REPLACE VIEW v_aligned_monthly AS
        SELECT * FROM read_parquet('{monthly_file}');
        """)

    # View tong hop thong ke mo ta cho tung chi so
    con.execute("""
    CREATE OR REPLACE VIEW v_indicator_summary AS
    SELECT
        i.indicator_key,
        i.indicator_name,
        i.category,
        i.frequency,
        COUNT(f.raw_value) AS total_observations,
        MIN(d.full_date) AS start_date,
        MAX(d.full_date) AS end_date,
        ROUND(AVG(f.raw_value), 2) AS mean_value,
        ROUND(MIN(f.raw_value), 2) AS min_value,
        ROUND(MAX(f.raw_value), 2) AS max_value
    FROM fact_timeseries f
    JOIN dim_indicator i ON f.indicator_key = i.indicator_key
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY i.indicator_key, i.indicator_name, i.category, i.frequency
    ORDER BY i.category, i.indicator_key;
    """)

    # View ASOF JOIN: Can chinh chuoi ngay giao dich voi vi mo khong ro ri tuong lai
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
            MAX(CASE WHEN f.indicator_key = 'US10Y' THEN f.raw_value END) AS us10y_yield
        FROM fact_timeseries f
        JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key IN ('VNINDEX', 'SP500', 'OIL_WTI', 'DXY', 'US10Y')
        GROUP BY d.full_date, d.date_key
    ),
    macro_cpi AS (
        SELECT d.full_date AS release_date, f.raw_value AS cpi_index, f.daily_return AS cpi_mom
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'CPI'
    ),
    macro_fed AS (
        SELECT d.full_date AS release_date, f.raw_value AS fedfunds_rate, f.daily_return AS fedfunds_diff
        FROM fact_timeseries f JOIN dim_date d ON f.date_key = d.date_key
        WHERE f.indicator_key = 'FEDFUNDS'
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
        c.cpi_index,
        c.cpi_mom,
        f.fedfunds_rate,
        f.fedfunds_diff
    FROM market_daily_base m
    ASOF LEFT JOIN macro_cpi c 
        ON m.full_date >= c.release_date
    ASOF LEFT JOIN macro_fed f 
        ON m.full_date >= f.release_date
    ORDER BY m.full_date;
    """)

    # View SQL Window Functions: Tinh toan day xuong CSDL (Pushdown Computation)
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

    print("   [OK] Da tao cac VIEW tien ich: v_market_daily_aligned, v_aligned_monthly, v_indicator_summary, v_market_macro_asof, v_technical_window_features")


def run_build():
    print("=" * 65)
    print("BAT DAU KHOI TAO DUCKDB LAKEHOUSE - TANG GOLD (STAR SCHEMA)")
    print("=" * 65)

    # Dam bao thu muc gold ton tai
    DUCKDB_DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db_file = str(DUCKDB_DATABASE_PATH)
    print(f"-> Database path: {db_file}\n")

    con = duckdb.connect(db_file)

    try:
        print("[1/5] Khoi tao Star Schema DDL...")
        build_star_schema(con)

        print("\n[2/5] Nap bang chieu chi so (dim_indicator)...")
        populate_dim_indicator(con)

        print("\n[3/5] Nap bang chieu su kien (dim_events)...")
        populate_dim_events(con)

        print("\n[4/5] Tao bang chieu thoi gian (dim_date)...")
        populate_dim_date(con)

        print("\n[5/5] Nap du lieu vao bang Fact (fact_timeseries)...")
        populate_fact_timeseries(con)

        print("\n-> Tao cac OLAP View ho tro...")
        create_useful_views(con)

        # In thong ke kiem tra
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
