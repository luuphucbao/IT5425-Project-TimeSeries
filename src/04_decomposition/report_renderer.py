"""Render the authored chapter while keeping measured results reproducible."""

from pathlib import Path
import re

def render_chapter(metrics, chow, coverage, latex_metrics, latex_chow):
    missing = coverage.loc[coverage["Status"] != "PROCESSED", "Indicator"].tolist()
    candidates = {
        "EVT_COVID19_CRASH": "Covid-19",
        "EVT_FED_RATE_HIKE_2022": "Fed 2022",
        "EVT_VN_BOND_CRUNCH_2022": "Trái phiếu VN 2022",
    }
    interpretations = []
    for indicator in ("VNINDEX", "SP500", "US10Y", "CPI", "FEDFUNDS"):
        rows = chow.loc[chow["indicator_key"] == indicator]
        if rows.empty:
            continue
        outcomes = []
        for row in rows.itertuples(index=False):
            event = candidates.get(row.event_key, str(row.event_key).replace("_", r"\_"))
            conclusion = "bác bỏ" if row.p_value < 0.05 else "chưa bác bỏ"
            outcomes.append(f"{event}: $p={row.p_value:.6f}$ ({conclusion} $H_0$)")
        interpretations.append(r"\item \textbf{" + indicator + "}: " + "; ".join(outcomes) + ".")

    replacements = {
        "STATUS": "COMPLETE" if not missing else r"INCOMPLETE\_UPSTREAM",
        "PROCESSED": str(len(metrics)),
        "EXPECTED": str(len(coverage)),
        "MISSING": ", ".join(key.replace("_", r"\_") for key in missing) or "Không có",
        "OBSERVATIONS": f"{int(metrics['N'].sum()):,}".replace(",", "."),
        "MAX_ERROR": f"{metrics['STL Max Error'].max():.3e}",
        "CHOW_COUNT": str(len(chow)),
        "SIGNIFICANT_05": str(int((chow["p_value"] < 0.05).sum())),
        "SIGNIFICANT_01": str(int((chow["p_value"] < 0.01).sum())),
        "METRICS_TABLE": latex_metrics,
        "CHOW_TABLE": latex_chow,
        "INTERPRETATION": "\n".join(interpretations) or r"\item Chưa có kiểm định hợp lệ.",
    }
    template = Path(__file__).with_name("report_chapter.tex").read_text(encoding="utf-8")
    return re.sub(r"@@([A-Z0-9_]+)@@", lambda match: replacements[match[1]], template)
