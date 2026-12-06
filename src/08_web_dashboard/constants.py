# ==============================================================================
# TỆP: src/08_web_dashboard/constants.py
# PHÂN HỆ: Phần 8 — Kiến trúc Web Dashboard Tập trung
# PHỤ TRÁCH: Nguyễn Hữu Dũng (20235052) | Tích hợp Lambda: Lưu Phúc Bảo (202416131) | Nhóm 8 — IT5425
# VAI TRÒ: Cấu hình chế độ Timeline (Batch 2015–2024 vs. Lambda Live 2025–2026) và nhãn UI.
# ==============================================================================
# constants.py - Design Tokens đồ họa, Cấu hình Dual-Mode UX và Định nghĩa Chế độ Storytelling
# Phần 8: Kiến trúc Web Dashboard Tập trung, Tối ưu Caching & Kể chuyện Dữ liệu (Data Storytelling)
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nghiêm ngặt nguyên lý thị giác: Stephen Few, Edward Tufte, Claus Wilke, Cole Knaflic

from typing import Dict, Any, List

# ==============================================================================
# 1. DESIGN TOKENS ĐỒ HỌA (THEO CHUẨN STEPHEN FEW & EDWARD TUFTE)
# ==============================================================================

# Màu chủ đạo nhận diện hệ thống
COLOR_PRIMARY = "#102C57"       # Navy Blue: Màu thương hiệu chủ đạo, thể hiện tính chuyên nghiệp, ổn định
COLOR_SECONDARY = "#0284C7"     # Sky Blue: Màu nhóm chỉ số vĩ mô và tiêu đề phân mục
COLOR_ACCENT = "#D97706"        # Amber/Gold: Màu nhấn mạnh điểm nhấn quan trọng, mức cảnh báo

# Màu sắc trạng thái kinh tế & tài chính
COLOR_BULLISH = "#059669"       # Xanh ngọc lục bảo: Thị trường tăng điểm, lợi nhuận dương (+), đạt chuẩn
COLOR_BEARISH = "#DC2626"       # Đỏ crimson: Thị trường giảm điểm, lợi nhuận âm (-), rủi ro
COLOR_NEUTRAL = "#64748B"       # Xám Slate: Xu hướng đi ngang, mốc cơ sở Baseline

# Tokens nền và lưới theo tỷ lệ Data-to-Ink cao nhất của Edward Tufte
COLOR_BG = "#FFFFFF"            # Nền trắng thuần khiết Light mode
COLOR_CARD_BG = "#F8FAFC"       # Nền thẻ KPI xám nhẹ Slate 50
COLOR_CARD_BORDER = "#E2E8F0"   # Viền thẻ KPI xám Slate 200
COLOR_GRID = "rgba(0, 0, 0, 0.06)"  # Đường lưới mờ tối đa, giảm thiểu Chartjunk
COLOR_TEXT = "#0F172A"          # Màu chữ chính Slate 900
COLOR_SUBTEXT = "#64748B"       # Màu chữ phụ Slate 500

# Tokens tương ứng cho Dark mode (khớp [theme.dark] trong .streamlit/config.toml)
COLOR_DARK_BG = "#0B1220"
COLOR_DARK_CARD = "#131C2E"
COLOR_DARK_BORDER = "#24324A"
COLOR_DARK_TEXT = "#E2E8F0"
COLOR_DARK_SUBTEXT = "#94A3B8"
COLOR_DARK_GRID = "rgba(255, 255, 255, 0.08)"
COLOR_DARK_PRIMARY = "#38BDF8"


def get_palette(dark_mode: bool = False) -> Dict[str, str]:
    """Bộ token màu dùng chung cho thẻ HTML, CSS toàn cục và tiêu đề (Light/Dark)."""
    if dark_mode:
        return {
            "bg": COLOR_DARK_BG,
            "card": COLOR_DARK_CARD,
            "border": COLOR_DARK_BORDER,
            "text": COLOR_DARK_TEXT,
            "subtext": COLOR_DARK_SUBTEXT,
            "primary": COLOR_DARK_PRIMARY,
            "accent": "#FBBF24",
            "bullish": "#34D399",
            "bearish": "#F87171",
            "hero_from": "#0F2A4A",
            "hero_to": "#0B1220",
            "shadow": "rgba(0, 0, 0, 0.35)",
        }
    return {
        "bg": COLOR_BG,
        "card": COLOR_BG,
        "border": COLOR_CARD_BORDER,
        "text": COLOR_TEXT,
        "subtext": COLOR_SUBTEXT,
        "primary": COLOR_PRIMARY,
        "accent": COLOR_ACCENT,
        "bullish": COLOR_BULLISH,
        "bearish": COLOR_BEARISH,
        "hero_from": "#102C57",
        "hero_to": "#1D4E89",
        "shadow": "rgba(15, 23, 42, 0.06)",
    }

# Bảng màu phân kỳ cho ma trận tương quan (Coolwarm diverging)
HEATMAP_COLORSCALE = "RdBu_r"

# ==============================================================================
# 2. CẤU HÌNH CHẾ ĐỘ KHUNG NHÌN (DUAL-MODE UX CONFIGURATION)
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
# 2B. CẤU HÌNH KIẾN TRÚC LAMBDA (TIMELINE MODES: BATCH VS SPEED LIVE)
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
# 3. KHOẢNG THỜI GIAN LỌC NHANH (QUICK DATE RANGES)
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
# 4. DANH MỤC CHỈ SỐ VĨ MÔ VÀ RỔ CỔ PHIẾU TRỤ (BLUECHIPS)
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
# 5. KỊCH BẢN VISUAL STORYTELLING 3 HỒI (COLE KNAFLIC)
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

# Ánh xạ 4 Tab nghiệp vụ vào 3 hồi kể chuyện (Knaflic: Bối cảnh -> Xung đột -> Giải pháp)
STORY_STEPS: List[Dict[str, str]] = [
    {"key": "tab1", "act": "Hồi 1 · Bối cảnh", "label": "Thị trường & 5 Ngành", "story_key": "act_1"},
    {"key": "tab2", "act": "Hồi 2 · Xung đột", "label": "Phân rã STL & Chow", "story_key": "act_2"},
    {"key": "tab3", "act": "Hồi 2 · Xung đột", "label": "VAR & Fan Chart", "story_key": "act_3"},
    {"key": "tab4", "act": "Hồi 3 · Giải pháp", "label": "What-if & Mạng lưới", "story_key": "act_4"},
]

GOVERNANCE_STEPS: List[Dict[str, str]] = [
    {"key": "tab5", "label": "Hồ dữ liệu & Data Health"},
    {"key": "tab6", "label": "Tính dừng ADF/KPSS"},
]

# ==============================================================================
# 6. HÀM BỐ CỤC GIAO DIỆN TUFTE MINIMALIST
# ==============================================================================

def get_dashboard_tufte_layout(title: str = "", height: int = 480, dark_mode: bool = False) -> Dict[str, Any]:
    """Trả về cấu hình bố cục chuẩn Edward Tufte cho biểu đồ Plotly trên Dashboard."""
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
