# __init__.py - Module 08: Kien truc Web Dashboard Tap trung, Toi uu Caching & Storytelling
"""
Module 08: Central Dashboard Architecture, UX/UI Performance, Data Storytelling & Master Presentation.
Dap ung tron ven Chuyen de 8 cua de tai IT5425 theo chuan Stephen Few, Edward Tufte va Cole Knaflic (Chuong 6 - Muc 6.3).
"""

from .constants import (
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_ACCENT,
    COLOR_BULLISH,
    COLOR_BEARISH,
    COLOR_NEUTRAL,
    COLOR_BG,
    COLOR_CARD_BG,
    COLOR_CARD_BORDER,
    COLOR_GRID,
    COLOR_TEXT,
    COLOR_SUBTEXT,
    MODES_CONFIG,
    QUICK_DATE_RANGES,
    SYSTEM_INDICATORS,
    BLUECHIP_SYMBOLS,
    STORYTELLING_ACTS,
    get_dashboard_tufte_layout,
)
from .data_backend import DashboardBackend
from .ui_components import render_executive_kpi_header, render_sidebar_controls
from .tabs_business import render_business_storytelling_tabs
from .tabs_governance import render_technical_governance_tabs
from .app import render_main_dashboard, main

__all__ = [
    "COLOR_PRIMARY",
    "COLOR_SECONDARY",
    "COLOR_ACCENT",
    "COLOR_BULLISH",
    "COLOR_BEARISH",
    "COLOR_NEUTRAL",
    "COLOR_BG",
    "COLOR_CARD_BG",
    "COLOR_CARD_BORDER",
    "COLOR_GRID",
    "COLOR_TEXT",
    "COLOR_SUBTEXT",
    "MODES_CONFIG",
    "QUICK_DATE_RANGES",
    "SYSTEM_INDICATORS",
    "BLUECHIP_SYMBOLS",
    "STORYTELLING_ACTS",
    "get_dashboard_tufte_layout",
    "DashboardBackend",
    "render_executive_kpi_header",
    "render_sidebar_controls",
    "render_business_storytelling_tabs",
    "render_technical_governance_tabs",
    "render_main_dashboard",
    "main",
]
