# ==============================================================================
# TỆP: src/06_market_viz/constants.py
# PHÂN HỆ: Phần 6 — Giám sát Thị trường & Phân hóa 5 Ngành
# PHỤ TRÁCH: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Bảng màu an toàn CVD, danh mục 5 ngành Bluechips và thông số thị giác Tufte/Wilke.
# ==============================================================================
# constants.py - Quy chuẩn thiết kế đồ họa, tokens thị giác và tham số nghiệp vụ
# Phần 6: Trực quan hóa Khám phá (EDA) & Giám sát Thị trường Tài chính - Vĩ mô
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa

from pathlib import Path
from typing import Dict, Any, List, Optional

# ==============================================================================
# 1. DESIGN TOKENS: QUY CHUẨN MÀU SẮC (THEO CHUẨN WILKE, TUFTE & KNAFLIC)
# ==============================================================================

# Màu nến kỹ thuật tài chính (Candlestick / OHLCV)
COLOR_BULLISH = "#00A86B"      # Xanh ngọc lục bảo (Phiên tăng giá - Claus Wilke recommendation)
COLOR_BEARISH = "#D32F2F"      # Đỏ rõ ràng (Phiên giảm giá)

# Màu khối lượng giao dịch (Volume Subplot)
COLOR_VOL_BULLISH = "rgba(0, 168, 107, 0.65)"
COLOR_VOL_BEARISH = "rgba(211, 47, 47, 0.65)"

# Màu chỉ báo xu hướng và biến động (Indicators)
COLOR_SMA20 = "#F59E0B"         # Cam hổ phách - Đường trung bình ngắn hạn SMA 20
COLOR_SMA50 = "#2563EB"         # Xanh royal - Đường trung bình trung hạn SMA 50
COLOR_BB_LINE = "rgba(37, 99, 235, 0.45)"  # Viền biên ngoài dải Bollinger
COLOR_BB_FILL = "rgba(37, 99, 235, 0.07)"  # Vùng bóng mờ giữa 2 dải biến động

# Màu chủ đạo (Brand & Theme tokens theo Mục 5 PDF)
COLOR_PRIMARY = "#102C57"       # Navy Blue - Duyên dáng, chuyên nghiệp
COLOR_SECONDARY = "#0284C7"     # Xanh dương nhẹ
COLOR_ACCENT = "#D97706"        # Vàng cam nhấn mạnh (Accent color duy nhất)
COLOR_MUTED = "#64748B"         # Xám trung tính dành cho thông tin bổ sung

# Tối ưu hóa tỷ lệ Data-to-Ink (Edward Tufte): Đường lưới cực nhẹ, tăng độ rõ nét
COLOR_GRID = "rgba(0, 0, 0, 0.08)"
COLOR_BG = "#FFFFFF"
COLOR_TEXT = "#1E293B"
COLOR_SUBTEXT = "#64748B"

# Tokens tương ứng cho Dark mode
COLOR_DARK_BG = "#0E1117"
COLOR_DARK_CARD = "#1E293B"
COLOR_DARK_BORDER = "#334155"
COLOR_DARK_TEXT = "#F8FAFC"
COLOR_DARK_SUBTEXT = "#94A3B8"
COLOR_DARK_GRID = "rgba(255, 255, 255, 0.08)"

# Bảng màu phân kỳ (Diverging Color Scale) cho Ma trận Tương quan Heatmap
# Tuân thủ nghiêm ngặt Wilke (2019): Coolwarm từ Xanh dương (-1.0) -> Trắng (0.0) -> Đỏ cam (+1.0)
COOLWARM_DIVERGING_SCALE = [
    [0.0, "#1A365D"],   # Tương quan nghịch sâu (-1.0)
    [0.25, "#63B3ED"],  # Tương quan nghịch vừa (-0.5)
    [0.5, "#F8FAFC"],   # Không tương quan (0.0)
    [0.75, "#FC8181"],  # Tương quan thuận vừa (+0.5)
    [1.0, "#991B1B"],   # Tương quan thuận chặt (+1.0)
]

# Bảng màu định tính (Qualitative Palette) cho so sánh đa chuỗi (12 màu chuẩn Okabe-Ito / Tableau)
QUALITATIVE_PALETTE = [
    "#102C57",  # Navy Blue
    "#0284C7",  # Sky Blue
    "#059669",  # Emerald Green
    "#D97706",  # Amber
    "#7C3AED",  # Violet
    "#DC2626",  # Red
    "#0D9488",  # Teal
    "#E11D48",  # Rose
    "#4F46E5",  # Indigo
    "#CA8A04",  # Yellow Gold
    "#16A34A",  # Forest Green
    "#64748B",  # Slate Gray
]

# ==============================================================================
# 2. DANH MỤC CHỈ SỐ TÀI CHÍNH - VĨ MÔ THEO DÕI
# ==============================================================================

DEFAULT_ASSETS: List[str] = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
BLUECHIP_ASSETS: List[str] = ["VCB", "FPT", "HPG", "VIC", "MWG"]
ALL_DAILY_ASSETS: List[str] = DEFAULT_ASSETS + BLUECHIP_ASSETS

ASSET_METADATA: Dict[str, Dict[str, Any]] = {
    "VNINDEX": {
        "name": "VN-Index",
        "full_name": "Chi so Chung khoan Viet Nam (HOSE)",
        "category": "Equities",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#102C57",
    },
    "SP500": {
        "name": "S&P 500",
        "full_name": "Chi so Chung khoan My Standard & Poor's 500",
        "category": "Equities",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#0284C7",
    },
    "OIL_WTI": {
        "name": "Crude Oil WTI",
        "full_name": "Gia Dau tho WTI My",
        "category": "Commodity",
        "unit": "USD/thung",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#D97706",
    },
    "US10Y": {
        "name": "US 10-Year Yield",
        "full_name": "Loi suat Trai phieu Chinh phu My ky han 10 nam",
        "category": "Rates",
        "unit": "%",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#059669",
    },
    "DXY": {
        "name": "US Dollar Index",
        "full_name": "Chi so Suc manh Dong Do la My",
        "category": "FX",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#7C3AED",
    },
    "USDVND": {
        "name": "USD/VND Exchange Rate",
        "full_name": "Ty gia Hoi doai USD/VND (Ngan hang Nha nuoc)",
        "category": "FX",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": "#0D9488",
    },
    "VCB": {
        "name": "Vietcombank (VCB)",
        "full_name": "Ngan hang TMCP Ngoai thuong Viet Nam",
        "category": "Banking",
        "sector_vi": "Ngan hang",
        "sector_en": "Banking",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_vn_bluechips",
        "color": "#059669",
    },
    "FPT": {
        "name": "FPT Corporation (FPT)",
        "full_name": "Cong ty Co phan FPT",
        "category": "Technology",
        "sector_vi": "Cong nghe",
        "sector_en": "Technology",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_vn_bluechips",
        "color": "#2563EB",
    },
    "HPG": {
        "name": "Hoa Phat Group (HPG)",
        "full_name": "Cong ty Co phan Tap doan Hoa Phat",
        "category": "Materials",
        "sector_vi": "Thep & Vat lieu",
        "sector_en": "Materials",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_vn_bluechips",
        "color": "#D97706",
    },
    "VIC": {
        "name": "Vingroup (VIC)",
        "full_name": "Tap doan Vingroup - CTCP",
        "category": "Real Estate",
        "sector_vi": "Bat dong san",
        "sector_en": "Real Estate",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_vn_bluechips",
        "color": "#DC2626",
    },
    "MWG": {
        "name": "Mobile World (MWG)",
        "full_name": "Cong ty Co phan Dau tu The Gioi Di Dong",
        "category": "Consumer",
        "sector_vi": "Ban le",
        "sector_en": "Consumer Discretionary",
        "unit": "VND",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_vn_bluechips",
        "color": "#7C3AED",
    },
}

PSYCHOLOGICAL_LEVELS: Dict[str, List[float]] = {
    "VNINDEX": [1000.0, 1200.0, 1500.0],
    "SP500": [3000.0, 4000.0, 5000.0],
    "OIL_WTI": [50.0, 80.0, 100.0],
    "US10Y": [2.0, 3.0, 4.0, 5.0],
    "DXY": [95.0, 100.0, 105.0],
    "USDVND": [23000.0, 24000.0, 25000.0, 25500.0],
    "VCB": [80000.0, 90000.0, 100000.0],
    "FPT": [80000.0, 100000.0, 120000.0],
    "HPG": [20000.0, 25000.0, 30000.0],
    "VIC": [40000.0, 50000.0, 60000.0],
    "MWG": [40000.0, 50000.0, 60000.0],
}


def get_available_assets(loader: Optional[Any] = None) -> List[str]:
    """
    Tự động quét danh sách mã tài sản có sẵn từ Lakehouse và Silver Parquet.
    Đảm bảo kiến trúc Data-driven: Khi Phần 1 nạp thêm mã mới (ví dụ FPT, VIC...),
    Phần 6 tự động nhận diện mà không cần sửa code.
    """
    assets = set(ALL_DAILY_ASSETS)
    project_root = Path(__file__).resolve().parents[2]
    silver_dir = project_root / "data" / "02_silver"

    if silver_dir.exists():
        for p in silver_dir.glob("*_clean.parquet"):
            key = p.name.replace("_clean.parquet", "").upper().strip()
            if key not in ("MARKET_DAILY", "ALIGNED_MONTHLY", "MACRO_MONTHLY"):
                assets.add(key)

    # Thử truy vấn dim_indicator và fact_vn_bluechips nếu kết nối được DuckDB
    try:
        if loader is not None and hasattr(loader, "query"):
            df_ind = loader.query("SELECT indicator_key FROM dim_indicator WHERE frequency = 'Daily'")
            if not df_ind.empty and "indicator_key" in df_ind.columns:
                for k in df_ind["indicator_key"].dropna():
                    assets.add(str(k).upper().strip())
            df_bc = loader.query("SELECT DISTINCT ticker FROM fact_vn_bluechips")
            if not df_bc.empty and "ticker" in df_bc.columns:
                for t in df_bc["ticker"].dropna():
                    assets.add(str(t).upper().strip())
        else:
            db_path = project_root / "data" / "03_gold" / "financial_macro.duckdb"
            if db_path.exists():
                import duckdb
                con = duckdb.connect(str(db_path), read_only=True)
                try:
                    df_ind = con.execute("SELECT indicator_key FROM dim_indicator WHERE frequency = 'Daily'").df()
                    if not df_ind.empty and "indicator_key" in df_ind.columns:
                        for k in df_ind["indicator_key"].dropna():
                            assets.add(str(k).upper().strip())
                except Exception:
                    pass
                try:
                    df_bc = con.execute("SELECT DISTINCT ticker FROM fact_vn_bluechips").df()
                    if not df_bc.empty and "ticker" in df_bc.columns:
                        for t in df_bc["ticker"].dropna():
                            assets.add(str(t).upper().strip())
                except Exception:
                    pass
                con.close()
    except Exception:
        pass

    return sorted(list(assets))


def get_asset_metadata(indicator_key: str, loader: Optional[Any] = None) -> Dict[str, Any]:
    """
    Lấy thông tin metadata của tài sản từ DuckDB dim_indicator hoặc fallback từ điển mẫu.
    Đảm bảo tự động đồng bộ khi Phần 1 nạp thêm bất kỳ mã tài sản nào vào Lakehouse.
    """
    key = indicator_key.upper().strip()
    if key in ASSET_METADATA:
        return ASSET_METADATA[key]

    # Thử truy vấn từ DuckDB dim_indicator hoặc fact_vn_bluechips
    project_root = Path(__file__).resolve().parents[2]
    db_path = project_root / "data" / "03_gold" / "financial_macro.duckdb"
    try:
        row = None
        if loader is not None and hasattr(loader, "query"):
            df = loader.query("SELECT * FROM dim_indicator WHERE indicator_key = ?", [key])
            if not df.empty:
                row = df.iloc[0]
            else:
                df_bc = loader.query("SELECT DISTINCT ticker, sector_name FROM fact_vn_bluechips WHERE ticker = ?", [key])
                if not df_bc.empty:
                    bc_row = df_bc.iloc[0]
                    return {
                        "name": key,
                        "full_name": f"{key} ({bc_row.get('sector_name', 'Stock')})",
                        "category": str(bc_row.get("sector_name", "Stock")),
                        "unit": "VND",
                        "freq": "Daily",
                        "has_ohlcv": True,
                        "source_table": "fact_vn_bluechips",
                        "color": COLOR_PRIMARY,
                    }
        elif db_path.exists():
            import duckdb
            con = duckdb.connect(str(db_path), read_only=True)
            try:
                df = con.execute("SELECT * FROM dim_indicator WHERE indicator_key = ?", [key]).df()
                if not df.empty:
                    row = df.iloc[0]
                else:
                    df_bc = con.execute("SELECT DISTINCT ticker, sector_name FROM fact_vn_bluechips WHERE ticker = ?", [key]).df()
                    if not df_bc.empty:
                        bc_row = df_bc.iloc[0]
                        con.close()
                        return {
                            "name": key,
                            "full_name": f"{key} ({bc_row.get('sector_name', 'Stock')})",
                            "category": str(bc_row.get("sector_name", "Stock")),
                            "unit": "VND",
                            "freq": "Daily",
                            "has_ohlcv": True,
                            "source_table": "fact_vn_bluechips",
                            "color": COLOR_PRIMARY,
                        }
            finally:
                con.close()

        if row is not None:
            return {
                "name": str(row.get("indicator_name", key)),
                "full_name": str(row.get("indicator_name", key)),
                "category": str(row.get("category", "Market")),
                "unit": str(row.get("unit", "Diem")),
                "freq": str(row.get("frequency", "Daily")),
                "has_ohlcv": True,
                "source_table": "fact_timeseries",
                "color": COLOR_PRIMARY,
            }
    except Exception:
        pass

    return {
        "name": key,
        "full_name": key,
        "category": "Market",
        "unit": "Diem",
        "freq": "Daily",
        "has_ohlcv": True,
        "source_table": "fact_timeseries",
        "color": COLOR_PRIMARY,
    }


# ==============================================================================
# 3. CHU KỲ KINH TẾ & MỐC BIẾN CỐ LỊCH SỬ (ECONOMIC REGIMES & BREAKS)
# ==============================================================================

ECONOMIC_REGIMES: List[Dict[str, Any]] = [
    {
        "id": "pre_covid",
        "name": "Binh thuong moi (Pre-Covid)",
        "short_name": "2015–2019<br>Bình thường mới",
        "start": "2015-01-01",
        "end": "2019-12-31",
        "color": "#64748B",
        "desc": "Tang truong kinh te on dinh, chinh sach tien te trung tinh.",
    },
    {
        "id": "covid_shock",
        "name": "Dai dich Covid-19 & Bom tien",
        "short_name": "2020–2021<br>Covid-19 & Bơm tiền",
        "start": "2020-01-01",
        "end": "2021-12-31",
        "color": "#EF4444",
        "desc": "Dut gay chuoi cung ung, ha lai suat ve 0%, thi truong tai chinh bieu dien chu V.",
    },
    {
        "id": "tightening",
        "name": "Lam phat & That chat Tien te",
        "short_name": "2022–2023<br>Thắt chặt lãi suất",
        "start": "2022-01-01",
        "end": "2023-12-31",
        "color": "#F59E0B",
        "desc": "Fed va NHNN tang lai suat quyet liet, khung hoang trai phieu & dieu chinh manh.",
    },
    {
        "id": "recovery",
        "name": "Phuc hoi & Chu ky moi",
        "short_name": "2024–2026<br>Phục hồi & Phân hóa",
        "start": "2024-01-01",
        "end": "2026-12-31",
        "color": "#10B981",
        "desc": "Kinh te dan phuc hoi, lai suat tao dinh va chu ky on dinh tro lai (mo rong Lambda Live 2025–2026).",
    },
]

# Các mốc sự kiện then chốt để chú thích trên biểu đồ (Direct Event Annotations)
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
# 4. HÀM TIỆN ÍCH TRỰC QUAN HÓA (TUÂN THỦ TUFTE & WILKE)
# ==============================================================================

def get_tufte_layout(title: str = "", height: int = 500, dark_mode: bool = False) -> Dict[str, Any]:
    """
    Trả về template layout cho Plotly tuân thủ nghiêm ngặt nguyên lý Edward Tufte:
    - Bỏ viền hộp và khung thừa (maximize data-to-ink ratio).
    - Đường lưới nét nhạt chống gây nhiễu thị giác.
    - Typography hiện đại, dễ đọc trên cả màn hình lớn và báo cáo in ấn.
    - Hỗ trợ dark_mode đồng nhất với toàn bộ giao diện Dashboard.
    """
    bg_color = COLOR_DARK_BG if dark_mode else COLOR_BG
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID
    line_color = "rgba(255,255,255,0.15)" if dark_mode else "rgba(0,0,0,0.15)"

    return {
        "title": {
            "text": f"<b>{title}</b>",
            "font": {"size": 16, "color": text_color, "family": "system-ui, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
            "y": 0.96,
        },
        "template": "plotly_dark" if dark_mode else "plotly_white",
        "paper_bgcolor": bg_color,
        "plot_bgcolor": bg_color,
        "font": {"family": "system-ui, sans-serif", "color": text_color, "size": 12},
        "margin": dict(l=50, r=30, t=50, b=40),
        "height": height,
        "hovermode": "x unified",
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 0.98,
            "font": {"size": 11, "color": text_color},
        },
        "xaxis": {
            "showgrid": True,
            "gridcolor": grid_color,
            "gridwidth": 1,
            "zeroline": False,
            "linecolor": line_color,
            "tickfont": {"color": text_color},
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": grid_color,
            "gridwidth": 1,
            "zeroline": False,
            "linecolor": line_color,
            "tickfont": {"color": text_color},
        },
    }
