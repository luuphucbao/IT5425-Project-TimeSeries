# config.py - file cau hinh cac tham so chung cho phan 1 (data engineering)
# Nhom 8 - IT5425

from pathlib import Path

# 1. Duong dan cac thu muc du lieu trong project
PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "01_bronze"
SILVER_DIR = DATA_DIR / "02_silver"
GOLD_DIR = DATA_DIR / "03_gold"

# File database duckdb chua du lieu sach sau khi xu ly
DUCKDB_DATABASE_PATH = GOLD_DIR / "financial_macro.duckdb"

# Tu dong tao thu muc neu chua co
for d in [BRONZE_DIR, SILVER_DIR, GOLD_DIR]:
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
        "symbol": "VNINDEX",
        "name": "Chi so VN-Index",
        "source": "vnstock",
        "category": "Financial Market",
        "frequency": "Daily",
        "unit": "Diem",
        "source_detail": "VCI / SSI",
        "description": "Chi so chung khoan Viet Nam"
    },
    "SP500": {
        "symbol": "^GSPC",
        "name": "Chi so S&P 500",
        "source": "yfinance",
        "category": "Financial Market",
        "frequency": "Daily",
        "unit": "Diem",
        "source_detail": "Yahoo Finance",
        "description": "Chi so chung khoan My"
    },
    "OIL_WTI": {
        "symbol": "CL=F",
        "name": "Gia dau tho WTI",
        "source": "yfinance",
        "category": "Commodity",
        "frequency": "Daily",
        "unit": "USD/thung",
        "source_detail": "Yahoo Finance",
        "description": "Gia hop dong tuong lai dau tho"
    },
    "US10Y": {
        "symbol": "^TNX",
        "name": "Loi suat trai phieu My 10 nam",
        "source": "yfinance",
        "category": "Interest Rate",
        "frequency": "Daily",
        "unit": "%",
        "source_detail": "Yahoo Finance",
        "description": "Loi suat trai phieu chinh phu My ky han 10 nam"
    },
    "DXY": {
        "symbol": "DX-Y.NYB",
        "name": "Chi so USD (DXY)",
        "source": "yfinance",
        "category": "Currency",
        "frequency": "Daily",
        "unit": "Index",
        "source_detail": "Yahoo Finance",
        "description": "Do suc manh cua dong USD"
    },

    # Du lieu kinh te vi mo (lay truc tiep tu FRED)
    "CPI": {
        "symbol": "CPIAUCSL",
        "name": "Chi so gia tieu dung My (CPI)",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "Index",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL",
        "description": "Do muc do lam phat"
    },
    "FEDFUNDS": {
        "symbol": "FEDFUNDS",
        "name": "Lai suat Fed",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "%",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS",
        "description": "Lai suat dieu hanh cua Fed"
    },
    "INDPRO": {
        "symbol": "INDPRO",
        "name": "Chi so san xuat cong nghiep",
        "source": "fred_csv",
        "category": "Macroeconomic",
        "frequency": "Monthly",
        "unit": "Index",
        "source_detail": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO",
        "description": "San luong san xuat cong nghiep"
    }
}

# May ma co phieu lon cua VN de phong khi can ve bieu do o phan 6
VN_BLUECHIPS = ["VCB", "FPT", "HPG", "VIC", "MWG"]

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
    "GOLD_DIR",
    "DUCKDB_DATABASE_PATH",
    "START_DATE",
    "END_DATE",
    "TRAIN_END_DATE",
    "TEST_START_DATE",
    "INDICATORS",
    "VN_BLUECHIPS",
    "KEY_ECONOMIC_EVENTS",
]

