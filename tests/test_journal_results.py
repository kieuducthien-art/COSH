"""Checks for the published COSH comparison series."""
from pathlib import Path

from experiments.journal_results import aggregate, results

ROOT = Path(__file__).resolve().parents[1]


def test_series_keeps_first_runs_and_replays_separate():
    journal = (ROOT / "NHAT_KY.md").read_text(encoding="utf-8")
    series = results(ROOT / "results", journal)
    by_key = {(p["version"], p["split"]): p for p in series}
    assert len(by_key) == len(series)
    assert ("5AC.28R", "fresh") not in by_key
    fresh = by_key["5AC.28", "fresh"]["values"]["all"]
    replay = by_key["5AC.28R", "replay"]["values"]["all"]
    assert fresh["5AC.28"] == [480, 22507, 643, 62, 33228, 2, 0, 0]
    assert replay["5AC.28R"] == [4800, 225651, 6415, 733, 334011, 0, 0, 0]
    assert "5AB" in fresh
    for point in series:
        assert point["focus"] in point["values"]["all"]
        for group in point["values"].values():
            assert len({row[0] for row in group.values()}) == 1
        if "pick" in point["values"] and "mixed" in point["values"]:
            total, pick, mixed = (point["values"][k][point["focus"]] for k in ("all", "pick", "mixed"))
            for value, a, b in zip(total, pick, mixed):
                if value is not None:
                    assert abs(value - (a + b)) < 1e-6


def test_matching_requires_same_scenarios_and_preserves_missing_fields(tmp_path):
    (tmp_path / "example.csv").write_text(
        "seed,policy,delivered,status\n"
        "1,Double-DQN,10,burned\n2,Double-DQN,0,timeout\n"
        "1,A*,8,delivered\n2,A*,5,delivered\n"
        "1,Utility,20,delivered\n1,Utility,40,delivered\n",
        encoding="utf-8",
    )
    point = aggregate(tmp_path, ["example"], "4", "known")
    assert point["values"]["all"] == {
        "Double-DQN": [2, 10, None, None, None, 1, None, None],
        "A*": [2, 13, None, None, None, 0, None, None],
    }
