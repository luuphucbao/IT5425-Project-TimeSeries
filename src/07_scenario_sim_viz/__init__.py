# __init__.py - Module 07: Truc quan hoa Mo phong Kich ban Chinh sach (What-if Engine) & Mang luoi Rui ro
"""
Module 07: Interactive Policy What-if Simulation Engine, Prescriptive Visualization & Dynamic PyVis Risk Network.
Dap ung tron ven Chuyen de 7 cua de tai IT5425 theo chuan Wilke, Tufte, Stephen Few va Graph Visualization (Chuong 7).
"""

from .constants import (
    COLOR_PRIMARY,
    COLOR_SECONDARY,
    COLOR_ACCENT,
    COLOR_MARKET_NODE,
    COLOR_MACRO_NODE,
    COLOR_EDGE_POSITIVE,
    COLOR_EDGE_NEGATIVE,
    COLOR_EDGE_NEUTRAL,
    COLOR_BASELINE_LINE,
    COLOR_SHOCK_HAWKISH,
    COLOR_SHOCK_BULLISH,
    HISTORICAL_SCENARIOS,
    SHOCK_PARAMS_CONFIG,
    SYSTEM_VARIABLES_11,
    VARIABLE_LABELS,
    VARIABLE_CATEGORIES,
    SANKEY_COLORS,
    get_tufte_layout,
)
from .data_access import ScenarioDataAccessor
from .network_graph import (
    build_networkx_graph,
    build_pyvis_network_html,
    plot_static_network_graph,
)
from .sankey_diagram import (
    prepare_sankey_data,
    build_fevd_sankey_chart,
)
from .whatif_engine import (
    run_whatif_simulation,
    build_scenario_fan_chart,
    build_scenario_comparator,
)
from .scenario_simulator import (
    render_scenario_simulator,
    ScenarioSimulatorComponent,
)

__all__ = [
    "COLOR_PRIMARY",
    "COLOR_SECONDARY",
    "COLOR_ACCENT",
    "COLOR_MARKET_NODE",
    "COLOR_MACRO_NODE",
    "COLOR_EDGE_POSITIVE",
    "COLOR_EDGE_NEGATIVE",
    "COLOR_EDGE_NEUTRAL",
    "COLOR_BASELINE_LINE",
    "COLOR_SHOCK_HAWKISH",
    "COLOR_SHOCK_BULLISH",
    "HISTORICAL_SCENARIOS",
    "SHOCK_PARAMS_CONFIG",
    "SYSTEM_VARIABLES_11",
    "VARIABLE_LABELS",
    "VARIABLE_CATEGORIES",
    "SANKEY_COLORS",
    "get_tufte_layout",
    "ScenarioDataAccessor",
    "build_networkx_graph",
    "build_pyvis_network_html",
    "plot_static_network_graph",
    "prepare_sankey_data",
    "build_fevd_sankey_chart",
    "run_whatif_simulation",
    "build_scenario_fan_chart",
    "build_scenario_comparator",
    "render_scenario_simulator",
    "ScenarioSimulatorComponent",
]
