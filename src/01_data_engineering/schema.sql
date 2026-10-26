-- schema.sql - Dinh nghia Star Schema cho DuckDB Time-Series Lakehouse (Tang Gold)
-- Cu phap: DuckDB SQL (tuong thich PostgreSQL / SQLite)
-- Nhom 7 - IT5425

-- 1. Bang chieu thoi gian (dim_date)
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INT PRIMARY KEY,            -- Dinh dang YYYYMMDD (vi du: 20240115)
    full_date DATE NOT NULL,             -- 2024-01-15
    year INT NOT NULL,                   -- 2024
    quarter INT NOT NULL,                -- 1, 2, 3, 4
    month INT NOT NULL,                  -- 1 den 12
    week INT NOT NULL,                   -- Tuan trong nam (1 den 53)
    day_of_week INT NOT NULL,            -- 1 (Thu 2) den 7 (Chu nhat)
    is_trading_day_vn BOOLEAN,           -- Co phai ngay giao dich san HOSE khong
    is_trading_day_us BOOLEAN            -- Co phai ngay giao dich san NYSE khong
);

-- 2. Bang chieu chi so (dim_indicator)
CREATE TABLE IF NOT EXISTS dim_indicator (
    indicator_key VARCHAR(50) PRIMARY KEY, -- 'VNINDEX', 'SP500', 'OIL_WTI', 'US10Y', 'DXY', 'USDVND', 'CPI', 'FEDFUNDS', 'INDPRO', 'VN_CPI', 'VN_RATE'
    indicator_name VARCHAR(100) NOT NULL,  -- 'Chi so VN-Index', 'Gia Dau tho WTI'...
    category VARCHAR(50) NOT NULL,         -- 'Financial Market', 'Commodity', 'Interest Rate', 'Currency', 'Macroeconomic'
    frequency VARCHAR(20) NOT NULL,        -- 'Daily' hoac 'Monthly'
    unit VARCHAR(20) NOT NULL,             -- 'Diem', 'USD/thung', '%', 'Index', 'VND/USD'
    release_lag_days INT NOT NULL DEFAULT 0, -- Do tre cong bo thuc te (ngay) de chong Look-ahead bias trong ASOF JOIN
    source_api VARCHAR(50) NOT NULL,       -- 'vnstock', 'yfinance', 'fred_csv', 'gso_imf', 'sbv_imf'
    description VARCHAR(255)
);

-- 3. Bang chieu su kien kinh te / diem gay cau truc (dim_events)
CREATE TABLE IF NOT EXISTS dim_events (
    event_key VARCHAR(50) PRIMARY KEY,
    event_date DATE NOT NULL,
    event_name VARCHAR(100) NOT NULL,      -- 'Covid-19 bung phat toan cau', 'Fed bat dau tang lai suat'...
    impact_level VARCHAR(20) NOT NULL,     -- 'High', 'Severe'
    category VARCHAR(50) NOT NULL          -- 'Crisis', 'Policy Shock', 'Financial Shock'
);

-- 4. Bang Fact trung tam (fact_timeseries)
CREATE TABLE IF NOT EXISTS fact_timeseries (
    date_key INT NOT NULL REFERENCES dim_date(date_key),
    indicator_key VARCHAR(50) NOT NULL REFERENCES dim_indicator(indicator_key),
    raw_value DOUBLE,                     -- Gia tri dong cua hoac chi so goc
    log_value DOUBLE,                     -- ln(raw_value) phuc vu mo hinh kinh te
    diff_value DOUBLE,                    -- raw_value_t - raw_value_(t-1), within each indicator
    stationary_value DOUBLE,              -- selected Part 3 series confirmed I(0); NULL otherwise
    daily_return DOUBLE,                  -- (Value_t / Value_{t-1}) - 1
    log_return DOUBLE,                    -- ln(Value_t) - ln(Value_{t-1})
    volume BIGINT,                        -- Khoi luong giao dich (neu co)
    outlier_flag BOOLEAN DEFAULT FALSE,   -- Co danh dau ngoai lai / di biet ky thuat (vi du WTI am)
    PRIMARY KEY (date_key, indicator_key)
);

-- 5. Bang Fact Co phieu Nganh Tru cot (fact_vn_bluechips)
CREATE TABLE IF NOT EXISTS fact_vn_bluechips (
    date_key INT NOT NULL REFERENCES dim_date(date_key),
    ticker VARCHAR(20) NOT NULL,          -- VCB, FPT, HPG, VIC, MWG
    sector_name VARCHAR(50) NOT NULL,     -- Banking, Technology, Steel & Industrials, Real Estate, Retail & Consumer
    open DOUBLE,
    high DOUBLE,
    low DOUBLE,
    close DOUBLE,
    volume BIGINT,
    daily_return DOUBLE,
    log_return DOUBLE,
    PRIMARY KEY (date_key, ticker)
);

-- 6. Khung nhin ASOF JOIN: Can chinh da tan so co cong bu do tre cong bo thuc te (Chong Look-ahead bias tuyet doi)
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

-- 7. Khung nhin Tinh toan day xuong CSDL (Pushdown Window Functions): SMA-20, Volatility truo.t 20d, Lagged returns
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

-- 8. Khung nhin Suc manh Tuong doi 5 Nganh Bluechips (Rebased Base 100 & Relative Performance vs VN-Index)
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
