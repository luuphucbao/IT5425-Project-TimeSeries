# __init__.py - Module 06: Truc quan hoa Kham pha (EDA) & Giam sat Thi truong
"""
Module 06: Exploratory Data Visualization & Financial Market Monitor.
Dap ung tron ven Chuyen de 6 cua de tai IT5425 theo chuan Wilke, Tufte & Stephen Few.
"""

from .constants import (
    COLOR_BULLISH,
    COLOR_BEARISH,
    COLOR_SMA20,
    COLOR_SMA50,
    COLOR_PRIMARY,
    COOLWARM_DIVERGING_SCALE,
    QUALITATIVE_PALETTE,
    DEFAULT_ASSETS,
    BLUECHIP_ASSETS,
    ALL_DAILY_ASSETS,
    PSYCHOLOGICAL_LEVELS,
    ASSET_METADATA,
    ECONOMIC_REGIMES,
    KEY_HISTORICAL_EVENTS,
    get_tufte_layout,
    get_available_assets,
    get_asset_metadata,
)
from .sector_performance import (
    load_sector_data,
    compute_sector_macro_betas,
    build_sector_relative_strength_chart,
    build_sector_beta_chart,
)
from .candlestick import (
    load_candlestick_data,
    resample_ohlcv,
    calculate_technical_indicators,
    plot_candlestick,
    create_candlestick_chart,
)
from .correlation import (
    load_aligned_returns,
    calculate_rolling_correlations,
    calculate_pairwise_rolling_correlation,
    get_correlation_matrix_at_date,
    validate_correlation_matrix,
    plot_correlation_heatmap,
    plot_rolling_correlation_series,
)
from .distribution import (
    assign_economic_regime,
    compute_distribution_statistics,
    load_distribution_data,
    load_multi_asset_returns,
    plot_distribution_violin,
    plot_ridgeline_distribution,
)
from .events_linked import (
    load_macro_events,
    load_multi_asset_prices,
    calculate_event_window_metrics,
    calculate_all_events_impact,
    add_event_annotations_to_figure,
    plot_linked_event_view,
    filter_event_window,
)
from .market_explorer import (
    compute_summary_kpis,
    render_market_explorer,
    MarketExplorerComponent,
)

__all__ = [
    "COLOR_BULLISH",
    "COLOR_BEARISH",
    "COLOR_SMA20",
    "COLOR_SMA50",
    "COLOR_PRIMARY",
    "COOLWARM_DIVERGING_SCALE",
    "DEFAULT_ASSETS",
    "BLUECHIP_ASSETS",
    "ALL_DAILY_ASSETS",
    "PSYCHOLOGICAL_LEVELS",
    "load_sector_data",
    "compute_sector_macro_betas",
    "build_sector_relative_strength_chart",
    "build_sector_beta_chart",
    "load_multi_asset_prices",
    "ASSET_METADATA",
    "ECONOMIC_REGIMES",
    "KEY_HISTORICAL_EVENTS",
    "get_tufte_layout",
    "get_available_assets",
    "get_asset_metadata",
    "load_candlestick_data",
    "resample_ohlcv",
    "calculate_technical_indicators",
    "plot_candlestick",
    "create_candlestick_chart",
    "load_aligned_returns",
    "calculate_rolling_correlations",
    "calculate_pairwise_rolling_correlation",
    "get_correlation_matrix_at_date",
    "validate_correlation_matrix",
    "plot_correlation_heatmap",
    "plot_rolling_correlation_series",
    "assign_economic_regime",
    "compute_distribution_statistics",
    "load_distribution_data",
    "load_multi_asset_returns",
    "plot_distribution_violin",
    "plot_ridgeline_distribution",
    "load_macro_events",
    "calculate_event_window_metrics",
    "calculate_all_events_impact",
    "add_event_annotations_to_figure",
    "plot_linked_event_view",
    "filter_event_window",
    "compute_summary_kpis",
    "render_market_explorer",
    "MarketExplorerComponent",
]

