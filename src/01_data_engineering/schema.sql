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
    daily_return DOUBLE,                  -- (Value_t / Value_{t-1}) - 1
    log_return DOUBLE,                    -- ln(Value_t) - ln(Value_{t-1})
    volume BIGINT,                        -- Khoi luong giao dich (neu co)
    PRIMARY KEY (date_key, indicator_key)
);
