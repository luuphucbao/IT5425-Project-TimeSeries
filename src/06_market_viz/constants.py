# constants.py - Quy chuan thiet ke do hoa, tokens thi giac va tham so nghiep vu
# Phan 6: Truc quan hoa Kham pha (EDA) & Giam sat Thi truong Tai chinh - Vi mo
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa

from typing import Dict, Any, List

# ==============================================================================
# 1. DESIGN TOKENS: QUY CHUAN MAU SAC (THEO CHUAN WILKE, TUFTE & KNAFLIC)
# ==============================================================================

# Mau nen ky thuat tai chinh (Candlestick / OHLCV)
COLOR_BULLISH = "#00A86B"      # Xanh ngoc luc bao (Phien tang gia - Claus Wilke recommendation)
COLOR_BEARISH = "#D32F2F"      # Do ro rang (Phien giam gia)

# Mau khoi luong giao dich (Volume Subplot)
COLOR_VOL_BULLISH = "rgba(0, 168, 107, 0.65)"
COLOR_VOL_BEARISH = "rgba(211, 47, 47, 0.65)"

# Mau chi bao xu huong va bien dong (Indicators)
COLOR_SMA20 = "#F59E0B"         # Cam ho phach - Duong trung binh ngan han SMA 20
COLOR_SMA50 = "#2563EB"         # Xanh royal - Duong trung binh trung han SMA 50
COLOR_BB_LINE = "rgba(37, 99, 235, 0.45)"  # Vien bien ngoai dai Bollinger
COLOR_BB_FILL = "rgba(37, 99, 235, 0.07)"  # Vung bong mo giua 2 dai bien dong

# Mau chu dao (Brand & Theme tokens theo Muc 5 PDF)
COLOR_PRIMARY = "#102C57"       # Navy Blue - Duyen dang, chuyen nghiep
COLOR_SECONDARY = "#0284C7"     # Xanh duong nhe
COLOR_ACCENT = "#D97706"        # Vang cam nhan manh (Accent color duy nhat)
COLOR_MUTED = "#64748B"         # Xam trung tinh danh cho thong tin bo sung

# Toi uu hoa ty le Data-to-Ink (Edward Tufte): Duong luoi cuc nhe, tang do ro net
COLOR_GRID = "rgba(0, 0, 0, 0.08)"
COLOR_BG = "#FFFFFF"
COLOR_TEXT = "#1E293B"
COLOR_SUBTEXT = "#64748B"

# Bang mau phan ky (Diverging Color Scale) cho Ma tran Tuong quan Heatmap
# Tuan thu nghiem ngat Wilke (2019): Coolwarm tu Xanh duong (-1.0) -> Trang (0.0) -> Do cam (+1.0)
COOLWARM_DIVERGING_SCALE = [
    [0.0, "#1A365D"],   # Tuong quan nghich sau (-1.0)
    [0.25, "#63B3ED"],  # Tuong quan nghich vua (-0.5)
    [0.5, "#F8FAFC"],   # Khong tuong quan (0.0)
    [0.75, "#FC8181"],  # Tuong quan thuan vua (+0.5)
    [1.0, "#991B1B"],   # Tuong quan thuan chat (+1.0)
]

# Bang mau dinh tinh (Qualitative Palette) cho so sanh da chuoi (toi da 5 mau)
QUALITATIVE_PALETTE = [
    "#102C57",  # Navy Blue
    "#0284C7",  # Sky Blue
    "#059669",  # Emerald Green
    "#D97706",  # Amber
    "#7C3AED",  # Violet
]

# ==============================================================================
# 2. DANH MUC CHI SO TAI CHINH - VI MO THEO DOI
# ==============================================================================

DEFAULT_ASSETS: List[str] = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY"]

ASSET_METADATA: Dict[str, Dict[str, Any]] = {
    "VNINDEX": {
        "name": "VN-Index",
        "full_name": "Chi so Chung khoan Viet Nam (HOSE)",
        "category": "Equities",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "color": "#102C57",
    },
    "SP500": {
        "name": "S&P 500",
        "full_name": "Chi so Chung khoan My Standard & Poor's 500",
        "category": "Equities",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "color": "#0284C7",
    },
    "OIL_WTI": {
        "name": "Crude Oil WTI",
        "full_name": "Gia Dau tho WTI My",
        "category": "Commodity",
        "unit": "USD/thung",
        "freq": "Daily",
        "has_ohlcv": True,
        "color": "#D97706",
    },
    "US10Y": {
        "name": "US 10-Year Yield",
        "full_name": "Loi suat Trai phieu Chinh phu My ky han 10 nam",
        "category": "Rates",
        "unit": "%",
        "freq": "Daily",
        "has_ohlcv": True,
        "color": "#059669",
    },
    "DXY": {
        "name": "US Dollar Index",
        "full_name": "Chi so Suc manh Dong Do la My",
        "category": "FX",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "color": "#7C3AED",
    },
}

# ==============================================================================
# 3. CHU KY KINH TE & MOC BIEN CO LICH SU (ECONOMIC REGIMES & BREAKS)
# ==============================================================================

ECONOMIC_REGIMES: List[Dict[str, Any]] = [
    {
        "id": "pre_covid",
        "name": "Binh thuong moi (Pre-Covid)",
        "start": "2015-01-01",
        "end": "2019-12-31",
        "color": "#64748B",
        "desc": "Tang truong kinh te on dinh, chinh sach tien te trung tinh.",
    },
    {
        "id": "covid_shock",
        "name": "Dai dich Covid-19 & Bom tien",
        "start": "2020-01-01",
        "end": "2021-12-31",
        "color": "#EF4444",
        "desc": "Dut gay chuoi cung ung, ha lai suat ve 0%, thi truong tai chinh bieu dien chu V.",
    },
    {
        "id": "tightening",
        "name": "Lam phat & That chat Tien te",
        "start": "2022-01-01",
        "end": "2023-12-31",
        "color": "#F59E0B",
        "desc": "Fed va NHNN tang lai suat quyet liet, khung hoang trai phieu & dieu chinh manh.",
    },
    {
        "id": "recovery",
        "name": "Phuc hoi & Chu ky moi",
        "start": "2024-01-01",
        "end": "2024-12-31",
        "color": "#10B981",
        "desc": "Kinh te dan phuc hoi, lai suat tao dinh va chu ky on dinh tro lai.",
    },
]

# Cac moc su kien then chot de chu thich tren bieu do (Direct Event Annotations)
KEY_HISTORICAL_EVENTS: List[Dict[str, Any]] = [
    {
        "date": "2020-01-23",
        "title": "Covid-19 tai VN",
        "desc": "Ca nhiem Covid-19 dau tien ghi nhan tai Viet Nam",
        "level": "High",
    },
    {
        "date": "2020-03-23",
        "title": "Day hoang loan Covid",
        "desc": "Day thi truong toan cau, Fed bom thanh khoan khong gioi han",
        "level": "Critical",
    },
    {
        "date": "2021-11-25",
        "title": "Dinh VN-Index 1500",
        "desc": "VN-Index thiet lap dinh lich su 1,500 diem",
        "level": "High",
    },
    {
        "date": "2022-03-16",
        "title": "Fed bat dau tang LS",
        "desc": "Fed nang lai suat lan dau tien sau dai dich (+25 bps)",
        "level": "Critical",
    },
    {
        "date": "2022-09-23",
        "title": "NHNN tang LS dieu hanh",
        "desc": "Ngan hang Nha nuoc tang lai suat dieu hanh them 100 bps",
        "level": "Critical",
    },
]

# ==============================================================================
# 4. HAM TRUONG DU TRUC QUAN HOA (TUAN THU TUFTE & WILKE)
# ==============================================================================

def get_tufte_layout(title: str = "", height: int = 500) -> Dict[str, Any]:
    """
    Tra ve template layout cho Plotly tuan thu nghiem ngat nguyen ly Edward Tufte:
    - Bo vien hop va khung thua (maximize data-to-ink ratio).
    - Duong luoi net nhat chong gay nhieu thi giac.
    - Typography hien dai, de doc tren ca man hinh lon va bao cao in an.
    """
    return {
        "title": {
            "text": f"<b>{title}</b>",
            "font": {"size": 16, "color": COLOR_TEXT, "family": "system-ui, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
            "y": 0.96,
        },
        "template": "plotly_white",
        "paper_bgcolor": COLOR_BG,
        "plot_bgcolor": COLOR_BG,
        "font": {"family": "system-ui, sans-serif", "color": COLOR_TEXT, "size": 12},
        "margin": dict(l=50, r=30, t=50, b=40),
        "height": height,
        "hovermode": "x unified",
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 0.98,
            "font": {"size": 11},
        },
        "xaxis": {
            "showgrid": True,
            "gridcolor": COLOR_GRID,
            "gridwidth": 1,
            "zeroline": False,
            "linecolor": "rgba(0,0,0,0.15)",
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": COLOR_GRID,
            "gridwidth": 1,
            "zeroline": False,
            "linecolor": "rgba(0,0,0,0.15)",
        },
    }
