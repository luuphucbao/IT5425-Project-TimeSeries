import duckdb
import hashlib
import sys
from pathlib import Path
import pytest
import pandas as pd


def hash_dataframe(df: pd.DataFrame) -> str:
    df = df[sorted(df.columns)]
    row_hashes = pd.util.hash_pandas_object(df, index=False).values.tobytes()
    return hashlib.sha256(row_hashes).hexdigest()


def hash_phase4_artifacts() -> str:
    root = Path("deliverables/figures/04_decomposition")
    paths = [
        Path("deliverables/docs/04_p04/04_decomposition_implementation_report.md"),
        Path("deliverables/chapters/04_decomposition.tex"),
        root / "plotly.min.js",
        *sorted(root.glob("*/*.html")),
    ]
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()

def test_p4_strict_idempotency():
    db_path = Path("data/03_gold/financial_macro.duckdb")
    if not db_path.exists():
        pytest.skip("Gold DB not found")

    sys.path.append(str(Path("src/04_decomposition").resolve()))
    from main import main

    summary_1 = main()
    with duckdb.connect(str(db_path), read_only=True) as con:
        df_decomp_1 = con.execute("SELECT * FROM fact_decomposition ORDER BY date_key, indicator_key, method").df()
        df_chow_1 = con.execute("SELECT * FROM fact_chow_test ORDER BY indicator_key, event_date").df()

    hash_decomp_1 = hash_dataframe(df_decomp_1)
    hash_chow_1 = hash_dataframe(df_chow_1)
    hash_artifacts_1 = hash_phase4_artifacts()

    summary_2 = main()
    with duckdb.connect(str(db_path), read_only=True) as con:
        df_decomp_2 = con.execute("SELECT * FROM fact_decomposition ORDER BY date_key, indicator_key, method").df()
        df_chow_2 = con.execute("SELECT * FROM fact_chow_test ORDER BY indicator_key, event_date").df()

    hash_decomp_2 = hash_dataframe(df_decomp_2)
    hash_chow_2 = hash_dataframe(df_chow_2)
    hash_artifacts_2 = hash_phase4_artifacts()

    assert hash_decomp_1 == hash_decomp_2, "fact_decomposition hashes do not match between runs!"
    assert hash_chow_1 == hash_chow_2, "fact_chow_test hashes do not match between runs!"
    assert hash_artifacts_1 == hash_artifacts_2, "Phase 4 artifacts are not deterministic!"
    assert summary_1["processed_indicators"] == summary_2["processed_indicators"]
    assert len(df_decomp_1) > 0, "fact_decomposition is empty!"
    assert len(df_chow_1) > 0, "fact_chow_test is empty!"
