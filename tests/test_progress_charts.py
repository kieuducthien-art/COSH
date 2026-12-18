"""Check the published 5P–5AA figures against the independent trial reports."""
import json
from math import isclose

from experiments.build_charts_5y import MODES, ROOT, STAGES, build
from experiments.build_tree import read


def test_published_fleet_comparisons():
    chart = (ROOT / "docs/progress-data.js").read_text(encoding="utf-8")
    data = json.loads(chart.split("const progressData = ", 1)[1].strip().rstrip(";"))
    assert data == build()
    reports = {v: read("p" + v.lower() + "_paired") for v in ("5Z", "5AA")}
    for mode in MODES:
        rows = data[mode]
        assert [row["label"] for row in rows] == ["5" + c.upper() for c in STAGES]
        assert [r["previous"] for r in rows] == ["5O"] + [r["label"] for r in rows[:-1]]
        for row in rows:
            a, b, n = row["before"], row["after"], row["n"]
            assert 0 <= row["wins"] + row["ties"] <= n
            parts = (b["delivery"] - a["delivery"]
                     + 20 * (b["fills"] - a["fills"]) / n
                     - (b["energy"] - a["energy"]) / 10
                     - 100 * (b["burned"] - a["burned"]) / n)
            assert isclose(parts, b["score"] - a["score"], abs_tol=1e-9)

        assert rows[-2]["label"] == "5Z" and rows[-2]["seeds"] == [470000, 470099]
        aa = rows[-1]
        assert aa["label"] == "5AA" and aa["seeds"] == [510000, 510099]
        transfers = [r for r in read("p5aa_transfers") if mode == "both" or r["mixed"] == MODES[mode]]
        assert aa["handoff"]["transfers"] == len(transfers)
        assert aa["handoff"]["fulfilled"] == sum(int(r["delivered"]) > 0 for r in transfers)
        assert aa["handoff"]["recovered"] == sum(int(r["delivered"]) for r in transfers)
        for side in ("before", "after"):
            d = aa[side]
            assert d["complete"] + d["partial"] <= d["plans"]
        for latest in rows[-2:]:
            effects = [r for r in reports[latest["label"]] if r["reference"] == latest["previous"]]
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
