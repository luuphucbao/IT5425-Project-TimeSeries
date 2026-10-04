-- schema.sql - Dinh nghia Star Schema cho DuckDB Time-Series Lakehouse (Tang Gold)
-- Cu phap: DuckDB SQL (tuong thich PostgreSQL / SQLite)
-- Nhom 8 - IT5425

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
    indicator_key VARCHAR(50) PRIMARY KEY, -- 'VNINDEX', 'SP500', 'OIL_WTI', 'US10Y', 'DXY', 'CPI', 'FEDFUNDS', 'INDPRO'
    indicator_name VARCHAR(100) NOT NULL,  -- 'Chi so VN-Index', 'Gia Dau tho WTI'...
    category VARCHAR(50) NOT NULL,         -- 'Financial Market', 'Commodity', 'Interest Rate', 'Currency', 'Macroeconomic'
    frequency VARCHAR(20) NOT NULL,        -- 'Daily' hoac 'Monthly'
    unit VARCHAR(20) NOT NULL,             -- 'Diem', 'USD/thung', '%', 'Index'
    source_api VARCHAR(50) NOT NULL,       -- 'vnstock', 'yfinance', 'fred_csv'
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
    PRIMARY KEY (date_key, indicator_key)
);

-- 5. Khung nhin ASOF JOIN: Can chinh chuoi ngay giao dich voi so lieu vi mo cong bo tre (Khong ro ri tuong lai)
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

-- 6. Khung nhin Tinh toan day xuong CSDL (Pushdown Window Functions): SMA-20, Volatility truo.t 20d, Lagged returns
CREATE OR REPLACE VIEW v_technical_window_features AS
SELECT 
    d.full_date,
    f.date_key,
    f.indicator_key,
    f.raw_value,
    f.log_return,
    -- 1. Simple Moving Average 20 phien (SMA-20)
    ROUND(AVG(f.raw_value) OVER (
        PARTITION BY f.indicator_key 
        ORDER BY f.date_key 
        ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
    ), 4) AS sma_20,
    -- 2. Simple Moving Average 50 phien (SMA-50)
    ROUND(AVG(f.raw_value) OVER (
        PARTITION BY f.indicator_key 
        ORDER BY f.date_key 
        ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
    ), 4) AS sma_50,
    -- 3. Bien dong lich su truo.t 20 phien (Annualized Rolling Volatility 20d)
    ROUND(STDDEV(f.log_return) OVER (
        PARTITION BY f.indicator_key 
        ORDER BY f.date_key 
        ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
    ) * SQRT(252), 4) AS rolling_volatility_20d,
    -- 4. Loi suat tre 1 phien (Lag 1 return)
    LAG(f.log_return, 1) OVER (
        PARTITION BY f.indicator_key 
        ORDER BY f.date_key
    ) AS lag_1_return,
    -- 5. Loi suat tre 5 phien (Lag 5 return)
    LAG(f.log_return, 5) OVER (
        PARTITION BY f.indicator_key 
        ORDER BY f.date_key
    ) AS lag_5_return
FROM fact_timeseries f
JOIN dim_date d ON f.date_key = d.date_key;
