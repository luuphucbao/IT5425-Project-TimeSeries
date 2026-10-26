# config.py - file cau hinh cac tham so chung cho phan 1 (data engineering)
# Nhom 8 - IT5425

from pathlib import Path

# 1. Duong dan cac thu muc du lieu trong project
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "01_bronze"
SILVER_DIR = DATA_DIR / "02_silver"
SILVER_PARTITIONED_DIR = SILVER_DIR / "partitioned"
GOLD_DIR = DATA_DIR / "03_gold"

# File database duckdb chua du lieu sach sau khi xu ly
DUCKDB_DATABASE_PATH = GOLD_DIR / "financial_macro.duckdb"

# Tu dong tao thu muc neu chua co
for d in [BRONZE_DIR, SILVER_DIR, SILVER_PARTITIONED_DIR, GOLD_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# 2. Thoi gian lay du lieu (10 nam: 2015 - 2024)
START_DATE = "2015-01-01"
END_DATE = "2024-12-31"

# De danh nam 2024 lam tap test de danh gia mo hinh VAR
TRAIN_END_DATE = "2023-12-31"
TEST_START_DATE = "2024-01-01"

# 3. Danh sach cac chi so can cao ve va thong tin di kem
INDICATORS = {
    # Du lieu thi truong chung khoan va hang hoa
    "VNINDEX": {
        "release_lag_days": 0,
        "symbol": "VNINDEX",
        "name": "Chi so VN-Index",
        "source": "vnstock",
        "category": "Financial Market",
        "frequency": "Daily",
        "unit": "Diem",
        "source_detail": "Vietcap Securities / HOSE",
        "url": "https://trading.vietcap.com.vn/",
        "description": "Chi so chung khoan Viet Nam"
    },
    "SP500": {
        "release_lag_days": 0,
        "symbol": "^GSPC",
        "name": "Chi so S&P 500",
        "source": "yfinance",
        "category": "Financial Market",
        "frequency": "Daily",
        "unit": "Diem",
        "source_detail": "Yahoo Finance (S&P Dow Jones Indices)",
        "url": "https://finance.yahoo.com/quote/%5EGSPC/",
        "description": "Chi so chung khoan My"
    },
    "OIL_WTI": {
        "release_lag_days": 0,
        "symbol": "CL=F",
        "name": "Gia dau tho WTI",
        "source": "yfinance",
        "category": "Commodity",
        "frequency": "Daily",
        "unit": "USD/thung",
        "source_detail": "Yahoo Finance (NYMEX / CME Group)",
        "url": "https://finance.yahoo.com/quote/CL=F/",
        "description": "Gia hop dong tuong lai dau tho"
    },
    "US10Y": {
        "release_lag_days": 0,
        "symbol": "^TNX",
        "name": "Loi suat trai phieu My 10 nam",
        "source": "yfinance",
        "category": "Interest Rate",
        "frequency": "Daily",
        "unit": "%",
        "source_detail": "Yahoo Finance (CBOE / U.S. Treasury)",
        "url": "https://finance.yahoo.com/quote/%5ETNX/",
        "description": "Loi suat trai phieu chinh phu My ky han 10 nam"
    },
    "DXY": {
        "release_lag_days": 0,
        "symbol": "DX-Y.NYB",
        "name": "Chi so USD (DXY)",
        "source": "yfinance",
        "category": "Currency",
        "frequency": "Daily",
        "unit": "Index",
        "source_detail": "Yahoo Finance (ICE - Intercontinental Exchange)",
        "url": "https://finance.yahoo.com/quote/DX-Y.NYB/",
        "description": "Do suc manh cua dong USD"
    },
    "USDVND": {
        "release_lag_days": 0,
        "symbol": "VND=X",
        "name": "Ty gia USD/VND",
        "source": "yfinance",
        "category": "Currency",
        "frequency": "Daily",
        "unit": "VND/USD",
        "source_detail": "Yahoo Finance",
        "url": "https://finance.yahoo.com/quote/VND=X/",
        "description": "Ty gia giao ngay USD/VND"
    },

    # Du lieu kinh te vi mo (lay truc tiep tu FRED)
    "CPI": {
        "release_lag_days": 15,
        "symbol": "CPIAUCSL",
        "name": "Chi so gia tieu dung My (CPI)",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "Index",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL",
        "url": "https://fred.stlouisfed.org/series/CPIAUCSL",
        "description": "Do muc do lam phat (U.S. Bureau of Labor Statistics)"
    },
    "FEDFUNDS": {
        "release_lag_days": 1,
        "symbol": "FEDFUNDS",
        "name": "Lai suat Fed",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "%",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS",
        "url": "https://fred.stlouisfed.org/series/FEDFUNDS",
        "description": "Lai suat dieu hanh cua Fed (Federal Reserve Board)"
    },
    "INDPRO": {
        "release_lag_days": 16,
        "symbol": "INDPRO",
        "name": "Chi so san xuat cong nghiep",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "Index",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO",
        "url": "https://fred.stlouisfed.org/series/INDPRO",
        "description": "San luong san xuat cong nghiep (Federal Reserve Board)"
    },
    "VN_CPI": {
        "release_lag_days": 5,
        "symbol": "VN_CPI",
        "name": "Chi so gia tieu dung Viet Nam",
        "source": "gso_imf",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "Index",
        "source_detail": "Tong cuc Thong ke (GSO) & IMF IFS",
        "url": "https://www.gso.gov.vn/",
        "description": "Chi so CPI hang thang Viet Nam (2015 - 2024)"
    },
    "VN_RATE": {
        "release_lag_days": 1,
        "symbol": "VN_RATE",
        "name": "Lai suat dieu hanh NHNN",
        "source": "sbv_imf",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "%",
        "source_detail": "Ngan hang Nha nuoc Viet Nam (SBV) & IMF",
        "url": "https://www.sbv.gov.vn/",
        "description": "Lai suat tai cap von / chiet khau NHNN Viet Nam (2015 - 2024)"
    }
}

# May ma co phieu lon cua VN de phong khi can ve bieu do o phan 6
VN_BLUECHIPS = ["VCB", "FPT", "HPG", "VIC", "MWG"]

# Nguong cat san duong ky thuat cho gia dau WTI de khong bi loi logarithm khi close <= 0 (20/04/2020)
WTI_PRICE_FLOOR = 0.01

VN_BLUECHIPS_META = {
    "VCB": {"name": "Vietcombank", "sector": "Banking"},
    "FPT": {"name": "FPT Corp", "sector": "Technology"},
    "HPG": {"name": "Hoa Phat Group", "sector": "Steel & Industrials"},
    "VIC": {"name": "Vingroup", "sector": "Real Estate"},
    "MWG": {"name": "Mobile World", "sector": "Retail & Consumer"},
}


# May moc su kien lon de ve sau cho ban lam phan 3 va 4 chay kiem dinh Chow test
KEY_ECONOMIC_EVENTS = [
    {
        "event_key": "EVT_COVID19_CRASH",
        "event_date": "2020-03-11",
        "event_name": "Covid-19 bung phat toan cau",
        "category": "Crisis",
        "impact_level": "Severe"
    },
    {
        "event_key": "EVT_FED_RATE_HIKE_2022",
        "event_date": "2022-03-16",
        "event_name": "Fed bat dau tang lai suat",
        "category": "Policy Shock",
        "impact_level": "High"
    },
    {
        "event_key": "EVT_VN_BOND_CRUNCH_2022",
        "event_date": "2022-10-06",
        "event_name": "Bien dong trai phieu doanh nghiep VN",
        "category": "Financial Shock",
        "impact_level": "High"
    }
]

__all__ = [
    "PROJECT_ROOT",
    "DATA_DIR",
    "BRONZE_DIR",
    "SILVER_DIR",
    "SILVER_PARTITIONED_DIR",
    "GOLD_DIR",
    "DUCKDB_DATABASE_PATH",
    "START_DATE",
    "END_DATE",
    "TRAIN_END_DATE",
    "TEST_START_DATE",
    "INDICATORS",
    "VN_BLUECHIPS",
    "VN_BLUECHIPS_META",
    "WTI_PRICE_FLOOR",
    "KEY_ECONOMIC_EVENTS",
]

