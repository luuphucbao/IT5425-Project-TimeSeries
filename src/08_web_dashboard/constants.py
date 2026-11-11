# constants.py - Design Tokens do hoa, Cau hinh Dual-Mode UX va Dinh nghia Che do Storytelling
# Phan 8: Kien truc Web Dashboard Tap trung, Toi uu Caching & Ke chuyen Du lieu (Data Storytelling)
# Nhom 7 - Hoc phan IT5425: Quan tri du lieu va Truc quan hoa
# Tuan thu nghiem ngat nguyen ly thi giac: Stephen Few, Edward Tufte, Claus Wilke, Cole Knaflic

from typing import Dict, Any, List

# ==============================================================================
# 1. DESIGN TOKENS DO HOA (THEO CHUAN STEPHEN FEW & EDWARD TUFTE)
# ==============================================================================

# Mau chu dao nhan dien he thong
COLOR_PRIMARY = "#102C57"       # Navy Blue: Mau thuong hieu chu dao, the hien tinh chuyen nghiep, on dinh
COLOR_SECONDARY = "#0284C7"     # Sky Blue: Mau nhom chi so vi mo va tieu de phan muc
COLOR_ACCENT = "#D97706"        # Amber/Gold: Mau nhan manh diem nhan quan trong, muc canh bao

# Mau sac trang thai kinh te & tai chinh
COLOR_BULLISH = "#059669"       # Xanh ngoc luc bao: Thi truong tang diem, loi nhuan duong (+), dat chuan
COLOR_BEARISH = "#DC2626"       # Do crimson: Thi truong giam diem, loi nhuan am (-), rui ro
COLOR_NEUTRAL = "#64748B"       # Xam Slate: Xu huong di ngang, moc co so Baseline

# Tokens nen va luoi theo ty le Data-to-Ink cao nhat cua Edward Tufte
COLOR_BG = "#FFFFFF"            # Nen trang thuan khiet Light mode
COLOR_CARD_BG = "#F8FAFC"       # Nen the KPI xam nhe Slate 50
COLOR_CARD_BORDER = "#E2E8F0"   # Vien the KPI xam Slate 200
COLOR_GRID = "rgba(0, 0, 0, 0.06)"  # Duong luoi mo toi da, giam thieu Chartjunk
COLOR_TEXT = "#0F172A"          # Mau chu chinh Slate 900
COLOR_SUBTEXT = "#64748B"       # Mau chu phu Slate 500

# Tokens tuong ung cho Dark mode
COLOR_DARK_BG = "#0E1117"
COLOR_DARK_CARD = "#1E293B"
COLOR_DARK_BORDER = "#334155"
COLOR_DARK_TEXT = "#F8FAFC"
COLOR_DARK_SUBTEXT = "#94A3B8"
COLOR_DARK_GRID = "rgba(255, 255, 255, 0.08)"

# Bang mau phan ky cho ma tran tuong quan (Coolwarm diverging)
HEATMAP_COLORSCALE = "RdBu_r"

# ==============================================================================
# 2. CAU HINH CHE DO KHUNG NHIN (DUAL-MODE UX CONFIGURATION)
# ==============================================================================

MODES_CONFIG: Dict[str, Dict[str, Any]] = {
    "business": {
        "key": "business",
        "label": "Phân tích Nghiệp vụ",
        "badge": "Business",
        "description": "Luồng phân tích kinh tế hỗ trợ chuyên viên phân tích và ban giám đốc.",
        "tabs": [
            "Tab 1: Thị Trường, Tỷ Giá & 5 Ngành",
            "Tab 2: Phân Rã STL & Cú Sốc Lịch Sử",
            "Tab 3: Mô Hình VAR/VARX & Fan Chart",
            "Tab 4: Giả Lập What-if & PyVis Risk Network",
        ],
    },
    "governance": {
        "key": "governance",
        "label": "Quản trị Kỹ thuật",
        "badge": "Technical Governance",
        "description": "Chẩn đoán chất lượng dữ liệu sạch, hợp đồng Pandera và kiểm định thống kê chuỗi thời gian dành cho kỹ sư dữ liệu và hội đồng kiểm toán.",
        "tabs": [
            "Tab 5: Hồ Dữ Liệu Lakehouse & Pandera Health",
            "Tab 6: Chẩn Đoán Tính Dừng ADF/KPSS & Bartlett",
        ],
    },
}

# ==============================================================================
# 2B. CAU HINH KIEN TRUC LAMBDA (TIMELINE MODES: BATCH VS SPEED LIVE)
# ==============================================================================

TIMELINE_LIVE = "lambda_live"
TIMELINE_SNAPSHOT = "snapshot_2024"

TIMELINE_MODES: Dict[str, Dict[str, Any]] = {
    TIMELINE_LIVE: {
        "key": TIMELINE_LIVE,
        "label": "Luồng Thời Gian Thực (Lambda Live 2025–2026)",
        "badge": "Speed Layer Live",
        "description": "Dữ liệu cập nhật mới nhất kèm luồng giao dịch thời gian thực (Speed Layer).",
    },
    TIMELINE_SNAPSHOT: {
        "key": TIMELINE_SNAPSHOT,
        "label": "Chốt kỳ Báo cáo Nghiệm thu (Batch 2015–2024)",
        "badge": "Batch Baseline",
        "description": "Dữ liệu chuẩn 10 năm đóng băng phục vụ đối chiếu 100% với Báo cáo nghiên cứu LaTeX.",
    },
}

# ==============================================================================
# 3. KHOANG THOI GIAN LOC NHANH (QUICK DATE RANGES)
# ==============================================================================

QUICK_DATE_RANGES = {
    "1M": {"label": "1 Tháng (1M)", "days": 30},
    "6M": {"label": "6 Tháng (6M)", "days": 180},
    "1Y": {"label": "1 Năm (1Y)", "days": 365},
    "5Y": {"label": "5 Năm (5Y)", "days": 1825},
    "ALL": {"label": "Toàn Bộ Dữ Liệu (2015–Hiện tại)", "days": 36525},
    "CUSTOM": {"label": "Tùy biến khoảng ngày", "days": 365},
}

# ==============================================================================
# 4. DANH MUC CHI SO VI MO VA RO CO PHIEU TRU (BLUECHIPS)
# ==============================================================================

DEFAULT_ASSETS: List[str] = ["VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND"]
BLUECHIP_ASSETS: List[str] = ["VCB", "FPT", "HPG", "VIC", "MWG"]
ALL_DAILY_ASSETS: List[str] = DEFAULT_ASSETS + BLUECHIP_ASSETS

SYSTEM_INDICATORS = {
    "VNINDEX": {"name": "VN-Index (Việt Nam)", "category": "Market", "unit": "Điểm"},
    "SP500": {"name": "S&P 500 (Hoa Kỳ)", "category": "Market", "unit": "Điểm"},
    "OIL_WTI": {"name": "Dầu thô WTI thế giới", "category": "Market", "unit": "USD/thùng"},
    "US10Y": {"name": "Lợi suất Trái phiếu Mỹ 10Y", "category": "Market", "unit": "%/năm"},
    "DXY": {"name": "Chỉ số US Dollar Index", "category": "Market", "unit": "Điểm"},
    "USDVND": {"name": "Tỷ giá hối đoái USD/VND", "category": "Market", "unit": "VND"},
    "CPI": {"name": "Chỉ số giá tiêu dùng Mỹ", "category": "Macro", "unit": "Điểm"},
    "FEDFUNDS": {"name": "Lãi suất quỹ liên bang Mỹ", "category": "Macro", "unit": "%/năm"},
    "INDPRO": {"name": "Chỉ số sản xuất công nghiệp Mỹ", "category": "Macro", "unit": "Điểm"},
    "VN_CPI": {"name": "Chỉ số giá tiêu dùng Việt Nam", "category": "Macro", "unit": "Điểm"},
    "VN_RATE": {"name": "Lãi suất điều hành NHNN", "category": "Macro", "unit": "%/năm"},
}

BLUECHIP_SYMBOLS = {
    "VCB": {"name": "Vietcombank", "sector": "Ngân hàng", "sensitivity": "Nhạy cảm tỷ giá & biên lãi ròng"},
    "FPT": {"name": "FPT Corp", "sector": "Công nghệ & Xuất khẩu", "sensitivity": "Hưởng lợi khi USD tăng giá"},
    "HPG": {"name": "Hòa Phát Group", "sector": "Thép & Công nghiệp", "sensitivity": "Nhạy cảm chu kỳ sản xuất & giá than/quặng"},
    "VIC": {"name": "Vingroup", "sector": "Bất động sản", "sensitivity": "Nhạy cảm chi phí vốn & thị trường trái phiếu"},
    "MWG": {"name": "Thế Giới Di Động", "sector": "Bán lẻ tiêu dùng", "sensitivity": "Nhạy cảm lạm phát VN_CPI & sức mua nội địa"},
}

# ==============================================================================
# 5. KICH BAN VISUAL STORYTELLING 3 HOI (COLE KNAFLIC)
# ==============================================================================

STORYTELLING_ACTS = {
    "act_1": {
        "title": "Tổng Quan Thị Trường, Diễn Biến Giá & Phân Hóa Ngành",
        "summary": "Giám sát xu hướng giá, thanh khoản OHLCV, tương quan đa tài sản (VN-Index, S&P 500, USD/VND, Dầu thô WTI) và sức mạnh tương đối của 5 nhóm ngành trụ cột.",
        "tab_index": 0,
    },
    "act_2": {
        "title": "Phân Rã Chu Kỳ Robust STL & Kiểm Định Gãy Cấu Trúc Chow Test",
        "summary": "Bóc tách thành phần mùa vụ và xu thế qua Robust STL; kiểm định điểm gãy cấu trúc Chow test qua các cú sốc biến động mạnh.",
        "tab_index": 1,
    },
    "act_3": {
        "title": "Mô Hình Hóa Hệ Thống VAR/VARX & Phân Tích Lan Truyền Cú Sốc",
        "summary": "Dự báo kinh tế lượng đa biến VAR/VARX với dải tin cậy 80%/95% và phân rã phương sai sai số FEVD 100% Stacked Area.",
        "tab_index": 2,
    },
    "act_4": {
        "title": "Giả Lập Kịch Bản Chính Sách What-if & Mạng Lưới Rủi Ro PyVis",
        "summary": "Động cơ What-if can thiệp đồng thời các cú sốc chính sách và đồ thị PyVis Force-Directed khám phá mạng lưới lan truyền rủi ro.",
        "tab_index": 3,
    },
}

# ==============================================================================
# 6. HAM TRONG GIAO DIEN TUFTE MINIMALIST
# ==============================================================================

def get_dashboard_tufte_layout(title: str = "", height: int = 480, dark_mode: bool = False) -> Dict[str, Any]:
    """Tra ve layout chuan Edward Tufte cho Plotly figures tren Dashboard."""
    bg_color = COLOR_DARK_BG if dark_mode else COLOR_BG
    text_color = COLOR_DARK_TEXT if dark_mode else COLOR_TEXT
    grid_color = COLOR_DARK_GRID if dark_mode else COLOR_GRID

    return {
        "title": {
            "text": f"<b>{title}</b>" if title else "",
            "font": {"size": 14, "color": text_color, "family": "Inter, Segoe UI, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
        },
        "plot_bgcolor": bg_color,
        "paper_bgcolor": bg_color,
        "font": {"color": text_color, "family": "Inter, Segoe UI, sans-serif", "size": 11},
        "xaxis": {
            "showgrid": True,
            "gridcolor": grid_color,
            "gridwidth": 0.8,
            "zeroline": False,
            "linecolor": grid_color,
        },
        "yaxis": {
            "showgrid": True,
            "gridcolor": grid_color,
            "gridwidth": 0.8,
            "zeroline": False,
            "linecolor": grid_color,
        },
        "margin": {"l": 50, "r": 30, "t": 55, "b": 45},
        "height": height,
        "hovermode": "x unified",
    }
