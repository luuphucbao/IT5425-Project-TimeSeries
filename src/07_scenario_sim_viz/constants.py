# ==============================================================================
# TỆP: src/07_scenario_sim_viz/constants.py
# PHÂN HỆ: Phần 7 — Giả lập Kịch bản What-if & Mạng lưới Rủi ro
# PHỤ TRÁCH: Trần Quang Huy (20235112) | Nhóm 8 — IT5425
# VAI TRÒ: Danh mục kịch bản mẫu What-if, giới hạn cảnh báo 3x độ lệch chuẩn và bảng màu.
# ==============================================================================
# constants.py - Tham số, cấu hình kịch bản Stress-Testing và Design Tokens đồ họa
# Phần 7: Trực quan hóa Mô phỏng Kịch bản Chính sách (What-if Engine) & Mạng lưới Rủi ro Lan truyền
# Nhóm 8 - Học phần IT5425: Quản trị dữ liệu và Trực quan hóa
# Tuân thủ nguyên lý thị giác: Edward Tufte (Data-to-Ink), Claus Wilke, Stephen Few

from typing import Dict, Any, List

# ==============================================================================
# 1. DESIGN TOKENS: QUY CHUẨN MÀU SẮC (THEO CHUẨN WILKE & TUFTE)
# ==============================================================================

# Màu chủ đạo cho các nhóm biến trên đồ thị mạng lưới PyVis
COLOR_MARKET_NODE = "#102C57"    # Navy Blue: Nhóm biến Tài sản Thị trường (VNINDEX, SP500, OIL, US10Y, DXY, USDVND)
COLOR_MACRO_NODE = "#0284C7"     # Sky Blue: Nhóm biến Vĩ mô & Chính sách (CPI, FEDFUNDS, INDPRO, VN_CPI, VN_RATE)

# Màu sắc cạnh mạng lưới theo chiều tác động IRF (Xung lực)
COLOR_EDGE_POSITIVE = "#059669"  # Xanh ngọc lục bảo: Tác động đồng thuận / kích thích (IRF > 0)
COLOR_EDGE_NEGATIVE = "#DC2626"  # Đỏ crimson: Tác động nghịch đảo / giảm hãm (IRF < 0)
COLOR_EDGE_NEUTRAL = "#64748B"   # Xám trung tính: Tác động không đáng kể

# Màu Fan Chart dự báo kịch bản
COLOR_BASELINE_LINE = "#64748B"  # Đường cơ sở không cú sốc (nét đứt xám)
COLOR_SHOCK_HAWKISH = "#DC2626"  # Đường kịch bản Fed diều hâu / thắt chặt
COLOR_SHOCK_BULLISH = "#059669"  # Đường kịch bản phục hồi / bơm thanh khoản
COLOR_SHOCK_OIL = "#D97706"      # Đường kịch bản khủng hoảng giá dầu
COLOR_FAN_80 = "rgba(220, 38, 38, 0.18)"  # Vùng tin cậy 80%
COLOR_FAN_95 = "rgba(220, 38, 38, 0.08)"  # Vùng tin cậy 95%

# Tufte Minimalist Canvas Tokens
COLOR_PRIMARY = "#102C57"
COLOR_SECONDARY = "#0284C7"
COLOR_ACCENT = "#D97706"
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

# Bảng màu Sankey cho các luồng rủi ro FEVD
SANKEY_COLORS = {
    "FEDFUNDS": "#DC2626",
    "OIL_WTI": "#D97706",
    "DXY": "#7C3AED",
    "US10Y": "#059669",
    "VN_RATE": "#E11D48",
    "USDVND": "#0D9488",
    "CPI": "#EA580C",
    "VNINDEX": "#102C57",
    "SP500": "#2563EB",
    "INDPRO": "#0284C7",
    "VN_CPI": "#BE185D",
}

# ==============================================================================
# 2. THAM SỐ CÚ SỐC VÀ BIÊN ĐỘ THANH TRƯỢT (SLIDERS CONFIG)
# ==============================================================================

SHOCK_PARAMS_CONFIG: Dict[str, Dict[str, Any]] = {
    "FEDFUNDS": {
        "name": "Lãi suất điều hành Fed (FEDFUNDS)",
        "unit": " điểm %",
        "min": -1.50,
        "max": 2.50,
        "step": 0.25,
        "default": 0.50,
        "is_rate": True,
        "desc": "Cú sốc tăng/giảm lãi suất chính sách của Cục Dự trữ Liên bang Mỹ (sai phân trực tiếp)",
    },
    "VN_RATE": {
        "name": "Lãi suất tái cấp vốn NHNN (VN_RATE)",
        "unit": " điểm %",
        "min": -1.00,
        "max": 2.50,
        "step": 0.25,
        "default": 1.00,
        "is_rate": True,
        "desc": "Cú sốc tăng/giảm lãi suất điều hành Ngân hàng Nhà nước Việt Nam",
    },
    "OIL_WTI": {
        "name": "Giá Dầu Thô Thế giới (OIL_WTI)",
        "unit": "%",
        "min": -40.0,
        "max": 60.0,
        "step": 5.0,
        "default": 20.0,
        "is_rate": False,
        "desc": "Biến động tỷ lệ phần trăm giá dầu WTI (quy đổi sang log-return ln(1+δ))",
    },
    "USDVND": {
        "name": "Tỷ giá Hối đoái USD/VND",
        "unit": "%",
        "min": -5.0,
        "max": 10.0,
        "step": 0.5,
        "default": 2.0,
        "is_rate": False,
        "desc": "Mức độ mất giá / tăng giá của Đồng Việt Nam so với Đô la Mỹ",
    },
    "DXY": {
        "name": "Chỉ số Sức mạnh Đồng USD (DXY)",
        "unit": "%",
        "min": -15.0,
        "max": 15.0,
        "step": 1.0,
        "default": 5.0,
        "is_rate": False,
        "desc": "Biến động chỉ số sức mạnh đồng bạc xanh trên thị trường quốc tế",
    },
}

# ==============================================================================
# 3. KỊCH BẢN STRESS-TESTING LỊCH SỬ (HISTORICAL SCENARIO PRESETS)
# ==============================================================================

HISTORICAL_SCENARIOS: Dict[str, Dict[str, Any]] = {
    "baseline": {
        "id": "baseline",
        "name": "Đường Cơ Sở (Baseline / Policy Neutral)",
        "tag": "Trung tính",
        "color": "#64748B",
        "desc": "Quỹ đạo dự báo tự nhiên của hệ VAR/VARX khi không có thêm cú sốc chính sách bất thường.",
        "shocks": {},
    },
    "hawkish_fed": {
        "id": "hawkish_fed",
        "name": "Kịch bản Fed Diều Hâu Quyết Liệt (Hawkish Fed 2022)",
        "tag": "Thắt chặt",
        "color": "#DC2626",
        "desc": "Fed tăng lãi suất dồn dập (+100 bps), chỉ số DXY tăng mạnh (+5%), tỷ giá USD/VND tăng (+3%), NHNN tăng lãi suất điều hành (+100 bps).",
        "shocks": {
            "FEDFUNDS": 1.0,
            "DXY": 5.0,
            "USDVND": 3.0,
            "VN_RATE": 1.0,
        },
        "event_ref": "EVT_FED_RATE_HIKE_2022",
        "event_date": "2022-03-16",
    },
    "covid_lockdown": {
        "id": "covid_lockdown",
        "name": "Kịch bản Cú Sốc Phong Tỏa Covid-19 (03/2020)",
        "tag": "Khủng hoảng",
        "color": "#7C3AED",
        "desc": "Dứt gãy chuỗi cung ứng, giá dầu WTI sụt giảm sâu (-30%), thị trường hoảng loạn nhưng các NHTW nới lỏng khẩn cấp (-150 bps).",
        "shocks": {
            "OIL_WTI": -30.0,
            "FEDFUNDS": -1.5,
            "VN_RATE": -1.0,
            "SP500": -20.0,
        },
        "event_ref": "EVT_COVID19_CRASH",
        "event_date": "2020-03-11",
    },
    "bond_liquidity_shock": {
        "id": "bond_liquidity_shock",
        "name": "Cú Sốc Trái Phiếu & Tỷ Giá Nội Địa (10/2022)",
        "tag": "Thanh khoản",
        "color": "#D97706",
        "desc": "Thanh khoản hệ thống căng thẳng sau sự cố SCB/Vạn Thịnh Phát, tỷ giá USD/VND căng thẳng (+4%), NHNN nâng lãi suất (+100 bps), VN-Index giảm mạnh (-15%).",
        "shocks": {
            "VN_RATE": 1.0,
            "USDVND": 4.0,
            "VNINDEX": -15.0,
        },
        "event_ref": "EVT_VN_BOND_SHOCK_2022",
        "event_date": "2022-10-06",
    },
    "energy_crisis": {
        "id": "energy_crisis",
        "name": "Cú Sốc Khủng Hoảng Năng Lượng & Giá Dầu",
        "tag": "Chi phí đẩy",
        "color": "#EA580C",
        "desc": "Căng thẳng địa chính trị đẩy giá dầu thế giới tăng vọt (+35%), tạo áp lực lạm phát buộc Fed tăng lãi suất thêm (+50 bps).",
        "shocks": {
            "OIL_WTI": 35.0,
            "FEDFUNDS": 0.50,
            "CPI": 1.0,
        },
        "event_ref": "EVT_OIL_RUSSIA_2022",
        "event_date": "2022-02-24",
    },
}

# ==============================================================================
# 4. DANH MỤC BIẾN HỆ THỐNG VÀ PHÂN CỤM MẠNG LƯỚI
# ==============================================================================

SYSTEM_VARIABLES_11: List[str] = [
    "VNINDEX", "SP500", "OIL_WTI", "US10Y", "DXY", "USDVND",
    "CPI", "FEDFUNDS", "INDPRO", "VN_CPI", "VN_RATE"
]

VARIABLE_LABELS: Dict[str, str] = {
    "VNINDEX": "VN-Index (HOSE)",
    "SP500": "S&P 500 (Mỹ)",
    "OIL_WTI": "Dầu WTI",
    "US10Y": "Lợi suất TP Mỹ 10Y",
    "DXY": "Chỉ số DXY",
    "USDVND": "Tỷ giá USD/VND",
    "CPI": "Lạm phát Mỹ (CPI)",
    "FEDFUNDS": "Lãi suất Fed",
    "INDPRO": "Sản xuất CN Mỹ",
    "VN_CPI": "Lạm phát VN (CPI)",
    "VN_RATE": "Lãi suất VN (NHNN)",
}

VARIABLE_CATEGORIES: Dict[str, str] = {
    "VNINDEX": "Market",
    "SP500": "Market",
    "OIL_WTI": "Market",
    "US10Y": "Market",
    "DXY": "Market",
    "USDVND": "Market",
    "CPI": "Macro",
    "FEDFUNDS": "Macro",
    "INDPRO": "Macro",
    "VN_CPI": "Macro",
    "VN_RATE": "Macro",
}

# Layout chuẩn Edward Tufte cho Plotly
def get_tufte_layout(title: str = "", height: int = 500) -> Dict[str, Any]:
    """Trả về cấu hình bố cục Plotly tối giản chuẩn Edward Tufte."""
    return {
        "title": {
            "text": f"<b>{title}</b>",
            "font": {"size": 15, "color": COLOR_TEXT, "family": "system-ui, sans-serif"},
            "x": 0.02,
            "xanchor": "left",
            "y": 0.96,
        },
        "template": "plotly_white",
        "paper_bgcolor": COLOR_BG,
        "plot_bgcolor": COLOR_BG,
        "font": {"family": "system-ui, sans-serif", "color": COLOR_TEXT, "size": 12},
        "margin": dict(l=55, r=35, t=60, b=100),
        "height": height,
        "hovermode": "x unified",
        "legend": {
            "orientation": "h",
            "yanchor": "top",
            "y": -0.14,
            "xanchor": "left",
            "x": 0.0,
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
