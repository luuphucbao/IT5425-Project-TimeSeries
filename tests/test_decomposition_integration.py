import duckdb
import pytest
from pathlib import Path


def test_p4_integration():
    db_path = Path("data/03_gold/financial_macro.duckdb")
    if not db_path.exists():
        pytest.skip("Gold DB not found")

    import sys
    p4_path = str(Path("src/04_decomposition").resolve())
    if p4_path in sys.path:
        sys.path.remove(p4_path)
    sys.path.insert(0, p4_path)
    for mod in ["main", "visualizations", "config_p4", "decomposition", "data_access"]:
        if mod in sys.modules and "04_decomposition" not in getattr(sys.modules[mod], "__file__", ""):
            del sys.modules[mod]
    from main import main
    from visualizations import build_p4_figure_from_duckdb, get_all_p4_figures_for_dashboard

    summary = main()
    assert summary["status"] == "COMPLETE"
    assert len(summary["processed_indicators"]) == 11
    assert summary["decomposition_rows"] == 15762
    assert summary["chow_rows"] == 28

    with duckdb.connect(str(db_path), read_only=True) as con:
        tables = con.execute("SHOW TABLES").df()["name"].tolist()
        assert "fact_decomposition" in tables
        assert "fact_chow_test" in tables
        count_decomposition = con.execute(
            "SELECT count(*) FROM fact_decomposition WHERE method = 'STL'"
        ).fetchone()[0]
        count_chow = con.execute(
            "SELECT count(*) FROM fact_chow_test WHERE model = 'AR(1)'"
        ).fetchone()[0]
        available_indicators = set(
            con.execute("SELECT indicator_key FROM dim_indicator").df()[
                "indicator_key"
            ]
        )

    assert count_decomposition == summary["decomposition_rows"]
    assert count_chow == summary["chow_rows"]
    assert set(summary["processed_indicators"]) == available_indicators

    chapter = Path("deliverables/chapters/04_decomposition.tex").read_text(
        encoding="utf-8"
    )
    forbidden_controls = [
        char for char in chapter if ord(char) < 32 and char not in "\t\n\r"
    ]
    assert not forbidden_controls
    assert r"\begin{table}" in chapter
    assert r"\resizebox{\textwidth}{!}" in chapter
    assert r"\alpha=0.05" in chapter
    assert r"\texttt{deliverables/figures/04\_decomposition}" in chapter
    assert "HTML interactive và PNG tĩnh" not in chapter

    figure_root = Path("deliverables/figures/04_decomposition")
    assert (figure_root / "plotly.min.js").is_file()
    for indicator_key in summary["processed_indicators"]:
        indicator_dir = figure_root / indicator_key
        html_files = sorted(indicator_dir.glob("*.html"))
        assert len(html_files) == 4
        for html_file in html_files:
            html = html_file.read_text(encoding="utf-8")
            assert "../plotly.min.js" in html

    # Verify static 300 DPI publication figures
    expected_pngs = [
        "p4_stl_4panel_vnindex.png",
        "p4_seasonal_subseries_vn_cpi.png",
        "p4_chow_structural_breaks_summary.png",
    ]
    for png_name in expected_pngs:
        png_path = figure_root / png_name
        assert png_path.is_file(), f"Missing static publication figure: {png_name}"
        assert png_path.stat().st_size > 10000, f"Figure {png_name} too small or corrupted"

    # Verify direct Plotly Figure API for Part 8 Streamlit integration
    fig_stl = build_p4_figure_from_duckdb("VNINDEX", "stl_4panel", db_path=db_path)
    assert fig_stl is not None
    assert len(fig_stl.data) == 4

    all_figs = get_all_p4_figures_for_dashboard("USDVND", db_path=db_path, dark_mode=True)
    assert set(all_figs.keys()) == {"stl_4panel", "seasonal_subseries", "cycle_plot", "trend_events"}
    assert all_figs["stl_4panel"].layout.template is not None

    if p4_path in sys.path:
        sys.path.remove(p4_path)
    if "visualizations" in sys.modules:
        del sys.modules["visualizations"]

