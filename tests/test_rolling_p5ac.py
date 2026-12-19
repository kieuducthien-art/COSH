"""Check the deployment boundary and replay a regression from each mode."""

import json
import pandas as pd
import pytest

from experiments import publish_rolling_p5ac as pub
from experiments import reserve_rolling_p5ac as stage
from experiments import guard_rolling_p5ac as guard
from src.planners.rl_dqn.rolling_return import cutoff, delayed_extension, RollingReturn

check = stage.previous
trial = stage.trial


def test_cutoff():
    assert cutoff(1, 7, 14, 8) < 0
    assert cutoff(5, 7, 12, 2) == 28
    assert cutoff(5, 7, 2, 3) == pytest.approx(6.4)
    assert cutoff(5, 7, 2, 4) == pytest.approx(13.4)


def test_extension():
    assert delayed_extension((1, 12), (0, 24), [(3, 15)], 3, 28)
    assert not delayed_extension((1, 18), (0, 24), [(3, 15)], 3, 28)
    assert delayed_extension((16, 21), (0, 24), [(6, 21)], 3, 28)


def test_alternate_exit_corridor(monkeypatch):
    dock = (0, 0)
    cells = {(1, 1): [(0, 1), (1, 0)], (0, 1): [dock], (1, 0): [dock]}
    monkeypatch.setattr("src.planners.rl_dqn.rolling_return.graph", lambda _: cells)
    r = RollingReturn()
    r.exit = dock
    r.grid = None
    r.end_times = {}
    r.home = {p: sum(p) for p in [*cells, dock]}
    r.limit_cell = {(1, 1): 15, (1, 0): 10, (0, 1): -1000}.__getitem__
    assert r.safe_time((1, 1)) == pytest.approx(9.2)


def test_north_crossing():
    args = ((5, 109), (0, 119), (2, 102), 30, 5, 9, 8)
    assert not check.crossing(*args, False)
    assert check.crossing(*args[:3], 10, *args[4:], False)


def test_extension_boundary():
    assert stage.late_detour(16, 6, 15, 18, True)
    for params in [
        (15, 6, 15, 18, True),
        (16, 7, 15, 18, True),
        (16, 6, 16, 18, True),
        (16, 6, 15, 18, False),
    ]:
        assert not stage.late_detour(*params)


@pytest.mark.parametrize("mixed", [True, False])
def test_last_crossing(mixed):
    c = stage.base.training.make_case(1093216, mixed)
    assert check.evaluate(c)["metrics"]["burned"] == 1
    row, _ = stage.base.audit(c, stage.evaluate(c))
    assert row["returns"] == row["departures"] > 0
    for field in ("burned", "depleted", "zero", "conflicts", "swaps", "midpoint_conflicts"):
        assert not row[field]


@pytest.mark.parametrize(
    "module,tag", [(trial, "admission"), (guard, "guard"), (check, "recheck"), (stage, "reserve")]
)
def test_reproduce(module, tag):
    table = pd.read_csv(trial.path(tag))
    expected = table[table.seed == 1103000].set_index("mixed")
    for row in module.run(1103000):
        for field in pub.FIELDS:
            assert row[field] == pytest.approx(expected.loc[row["mixed"], field])


def test_matched():
    rows = pub.paired()
    assert rows.shape[0] == 960 * 2 * 8
    summary = pub.summarize(rows)
    data = json.loads(
        (trial.prior.DOC / "rolling-data.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )
    assert data["rows"] == json.loads(summary.to_json(orient="records"))
    assert len(data["rows"]) == 8 * 7 * 3
    assert (
        sum(v["burned"] for v in data["incidents"]) == rows[rows.name.isin(pub.TRIALS)].burned.sum()
    )
