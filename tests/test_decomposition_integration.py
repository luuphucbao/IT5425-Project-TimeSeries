import duckdb
import pytest
from pathlib import Path


def test_p4_integration():
    db_path = Path("data/03_gold/financial_macro.duckdb")
    if not db_path.exists():
        pytest.skip("Gold DB not found")

    import sys
    sys.path.append(str(Path("src/04_decomposition").resolve()))
    from main import main

    summary = main()
    assert summary["decomposition_rows"] > 0
    assert summary["chow_rows"] > 0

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
