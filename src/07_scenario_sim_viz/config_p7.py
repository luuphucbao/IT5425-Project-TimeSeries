"""Cấu hình Phần 7: đường dẫn, thanh trượt cú sốc, kịch bản mẫu và tham số trực quan hóa.

Chỉ chứa tham số thiết kế (biên độ thanh trượt, định nghĩa kịch bản, ngưỡng lọc),
không chứa số liệu thống kê lấy từ dữ liệu: mọi hệ số đều đọc từ Gold qua Phần 5.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ENGINEERING_DIR = PROJECT_ROOT / "src" / "01_data_engineering"
VAR_DIR = PROJECT_ROOT / "src" / "05_multidim_var"
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "03_gold" / "financial_macro.duckdb"
FIGURE_DIR = PROJECT_ROOT / "deliverables" / "figures" / "07_scenario_sim_viz"
PLOTLY_JS_PATH = PROJECT_ROOT / "deliverables" / "figures" / "04_decomposition" / "plotly.min.js"

TARGET_INDICATOR = "VNINDEX"
SIGNIFICANCE_LEVELS = (0.05, 0.01)
SANKEY_HORIZON = 12
FAN_CI_LEVELS = (0.80, 0.95)

# Đơn vị nhập trên thanh trượt -> đơn vị chuỗi dừng của Phần 3 (xem scenario_engine.to_model_units):
#   "pct"   : % thay đổi giá                 -> log return ln(1 + x/100)   (VNINDEX, SP500, OIL_WTI, DXY)
#   "pp"    : điểm phần trăm                 -> sai phân bậc 1, giữ nguyên  (US10Y, FEDFUNDS tính theo %/năm)
#   "log_pp": điểm % của tốc độ lạm phát tháng -> x / 100                  (CPI: sai phân log bậc 2)
#   "points": điểm chỉ số                    -> giữ nguyên                 (INDPRO: Phần 3 giữ mức gốc)
SHOCK_SLIDERS = {
    "daily_market": {
        "US10Y": {"label": "Lợi suất TPCP Mỹ 10 năm", "unit": "pp", "min": -1.5, "max": 1.5, "step": 0.05, "default": 0.25},
        "OIL_WTI": {"label": "Giá dầu WTI", "unit": "pct", "min": -30.0, "max": 50.0, "step": 1.0, "default": 0.0},
        "DXY": {"label": "Chỉ số đồng USD (DXY)", "unit": "pct", "min": -10.0, "max": 10.0, "step": 0.5, "default": 0.0},
        "SP500": {"label": "Chỉ số S&P 500", "unit": "pct", "min": -20.0, "max": 20.0, "step": 0.5, "default": 0.0},
    },
    "monthly_macro": {
        "CPI": {"label": "Gia tốc lạm phát Mỹ (điểm %/tháng)", "unit": "log_pp", "min": -0.5, "max": 0.5, "step": 0.05, "default": 0.0},
        "INDPRO": {"label": "Sản xuất công nghiệp Mỹ (điểm chỉ số)", "unit": "points", "min": -5.0, "max": 5.0, "step": 0.25, "default": 0.0},
        "SP500": {"label": "Chỉ số S&P 500 (tháng)", "unit": "pct", "min": -20.0, "max": 20.0, "step": 0.5, "default": 0.0},
    },
}
UNIT_LABELS = {"pct": "%", "pp": "điểm %", "log_pp": "điểm %", "points": "điểm"}

# Kịch bản Fed: đường đi ΔFEDFUNDS (điểm %/tháng) cho biến ngoại sinh của mô hình tháng
FED_PATH_SLIDER = {"label": "Fed tăng lãi suất (tổng, điểm %)", "min": 0.0, "max": 2.0, "step": 0.25, "default": 0.0,
                   "months": 4}

# Bốn kịch bản so sánh (Scenario Comparator) trên mô hình ngày.
# Biên độ đặt trong vùng biến động một phiên từng quan sát 2015-2024 (ScenarioEngine.out_of_history),
# vì mô hình tuyến tính kém tin cậy khi ngoại suy quá xa dữ liệu.
SCENARIOS = {
    "baseline": {"label": "Đường cơ sở", "shocks": {}},
    "hawkish_fed": {"label": "Fed diều hâu", "shocks": {"US10Y": 0.25, "DXY": 1.5}},
    "energy_crisis": {"label": "Khủng hoảng năng lượng", "shocks": {"OIL_WTI": 35.0}},
    "double_dip": {"label": "Suy thoái kép", "shocks": {"US10Y": -0.30, "OIL_WTI": -25.0, "SP500": -10.0}},
}

# Nhóm thực thể cho màu nút mạng lưới
NODE_GROUPS = {
    "US10Y": "Vĩ mô & chính sách", "DXY": "Vĩ mô & chính sách", "CPI": "Vĩ mô & chính sách",
    "INDPRO": "Vĩ mô & chính sách", "FEDFUNDS": "Vĩ mô & chính sách",
    "OIL_WTI": "Hàng hóa", "SP500": "Thị trường tài chính", "VNINDEX": "Thị trường tài chính",
}

# Bảng màu (Wilke: phân kỳ cho dấu tác động, định danh cho nhóm thực thể)
COLORS = {
    "positive": "#2166AC",
    "negative": "#B2182B",
    "neutral": "#8C8C8C",
    "groups": {"Vĩ mô & chính sách": "#1B365D", "Hàng hóa": "#B8860B", "Thị trường tài chính": "#2E7D5B"},
    "scenarios": {"baseline": "#5F6B7A", "hawkish_fed": "#B2182B", "energy_crisis": "#B8860B", "double_dip": "#2166AC"},
}

MODEL_LABELS = {"daily_market": "Ngắn hạn (theo phiên)", "monthly_macro": "Trung hạn (theo tháng)"}
HORIZON_UNITS = {"daily_market": "phiên", "monthly_macro": "tháng"}
