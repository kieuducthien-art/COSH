"""Check the published 5P–5Z figures against the independent trial reports."""
import json
from math import isclose

from experiments.build_charts_5y import MODES, ROOT, STAGES, build
from experiments.build_tree import read


def test_published_fleet_comparisons():
    chart = (ROOT / "docs/progress-data.js").read_text(encoding="utf-8")
    data = json.loads(chart.split("const progressData = ", 1)[1].strip().rstrip(";"))
    assert data == build()
    effects = [r for r in read("p5z_paired") if r["reference"] == "5Y"]
    for mode in MODES:
        rows = data[mode]
        assert [row["label"] for row in rows] == ["5" + c.upper() for c in STAGES]
        for row in rows:
            a, b, n = row["before"], row["after"], row["n"]
            assert 0 <= row["wins"] + row["ties"] <= n
            parts = (b["delivery"] - a["delivery"]
                     + 20 * (b["fills"] - a["fills"]) / n
                     - (b["energy"] - a["energy"]) / 10
                     - 100 * (b["burned"] - a["burned"]) / n)
            assert isclose(parts, b["score"] - a["score"], abs_tol=1e-9)

        latest = rows[-1]
        assert latest["label"] == "5Z" and latest["seeds"] == [470000, 470099]
        assert latest["n"] == (200 if mode == "both" else 100)
        for field, metric in (("total", "score"), ("delivered", "delivery"),
                              ("mana_used", "energy"), ("empty_returns", "empty")):
            report, = [r for r in effects if r["mode"] == mode and r["metric"] == field]
            delta = latest["after"][metric] - latest["before"][metric]
            if metric == "empty":
                delta /= latest["n"]
            assert isclose(delta, float(report["delta"]), abs_tol=1e-9)
            ci = latest["interval"] if metric == "score" else latest["limits"][metric]
            assert ci == [float(report["lo"]), float(report["hi"])]
        for side in ("before", "after"):
            r = latest[side]
            assert r["complete"] <= r["plans"]
            assert r["paired"] <= r["multi"] <= r["returns"] - r["empty"]
