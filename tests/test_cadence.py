"""Check the follow-up replay, risk gates and reported cohort without tuning thresholds."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.cadence_p5ac import (
    candidate,
    FRESH,
    LABEL,
    TEST,
    SAFETY,
    EVENTS,
    make_case,
    trial,
    DEV,
    STRESS,
    HOLDOUT,
)
from experiments.publish_cadence_p5ac import PAIRS, SCRIPT, summary, compare, ORDER
from src.planners.rl_dqn.cadence import travel_ticks


def test_uninterrupted_movement_and_service():
    assert [travel_ticks(i) for i in range(10)] == [0, 1, 2, 2, 3, 4, 4, 5, 6, 6]
    assert travel_ticks(3) + 2 + travel_ticks(3) == 6


def test_coverage():
    check = pd.read_csv(SAFETY)
    assert set(check.seed) == set(DEV) | set(STRESS) | set(HOLDOUT)
    assert not set(FRESH) & set(check.seed)
    test = pd.read_csv(TEST)
    assert set(test.seed) == set(FRESH)
    assert set(test.policy.str.split().str[0]) == set(ORDER)
    assert len(test) == 1000 and len(check) == 920
    for df in (test, check):
        assert df.distance.between(13, 18).all()
        assert set(df.mixed) == {True, False}
        assert not df.duplicated(["seed", "mixed", "policy"]).any()
        assert df.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
        x = df[df.policy == LABEL]
        assert len(x) == 2 * df.seed.nunique()
        assert x.boosts.sum() > 0 and x.reroutes.sum() > 0
        assert np.allclose(x.mana_used, x.turn_cost + x.active_ticks + x.boosts)
        assert np.allclose(x.total, x.delivered + 20 * x.fills - 100 * x.burned - 0.1 * x.mana_used)
        assert x[["swaps", "conflicts", "zero", "burned", "unfinished"]].eq(0).all().all()
        assert x.minimum.min() >= 22


def test_transfer_accounting_and_comparison():
    test = pd.read_csv(TEST)
    x = test[test.policy == LABEL]
    logs = pd.read_csv(EVENTS)
    assert logs.net.gt(0).all() and logs.donor.ne(logs.receiver).all()
    assert not logs[logs.delivered > 0].duplicated(["seed", "mixed", "slot"]).any()
    assert x.recovered.sum() == logs.delivered.sum()
    assert x.transfers.sum() == len(logs) and x.fulfilled.sum() == logs.delivered.gt(0).sum()
    pd.testing.assert_frame_equal(compare(test), pd.read_csv(PAIRS), check_dtype=False)
    web = json.loads(SCRIPT.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
    assert summary(test) == web


@pytest.mark.parametrize(
    "seed,mixed", [(640010, False), (660075, False), (660069, True), (620041, True), (660018, True)]
)
def test_return_when_fire_advances(seed, mixed):
    data = candidate(make_case(seed, mixed))
    m = data["metrics"]
    assert not (m["burned"] or m["zero"] or m["unfinished"])
    if seed == 660018:
        assert any(t <= 11 and bot == 2 for t, bot, *_ in data["safety"])


def test_reproduce_followup():
    d = pd.read_csv(TEST)
    seed = int(d.loc[d[d.policy == LABEL].boosts.idxmax(), "seed"])
    actual = pd.DataFrame(trial(seed)[0])
    keys = ["mixed", "policy"]
    for col in (
        "delivered",
        "fills",
        "empty_returns",
        "mana_used",
        "total",
        "burned",
        "zero",
        "boosts",
        "reroutes",
    ):
        pd.testing.assert_series_equal(
            actual.set_index(keys)[col].sort_index(),
            d[d.seed == seed].set_index(keys)[col].sort_index(),
            check_dtype=False,
        )


def test_matched_browser_replays():
    data = json.loads(
        (SCRIPT.parent / "cadence-runs.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )["runs"]
    rows = pd.read_csv(TEST).set_index(["seed", "mixed", "policy"])
    assert set(map(int, data)) == set(FRESH)
    for seed, scene in data.items():
        for mixed in (False, True):
            for label, run in scene["mixed" if mixed else "pick"].items():
                row = rows.loc[(int(seed), mixed, label + " Double-DQN")]
                assert all(row[k] == pytest.approx(v) for k, v in run["results"].items())
                assert len(run["robots"]) == 3 and len(run["boost"]) == row.boosts
                assert (
                    sum(e[2] for bot in run["robots"] for e in bot["events"] if e[1] == "drop")
                    == row.delivered
                )
                assert (
                    sum(e[1] == "fill" for bot in run["robots"] for e in bot["events"]) == row.fills
                )
                assert sum(len(bot["burns"]) for bot in run["robots"]) == row.burned
                for t, i, mid in run["boost"]:
                    assert mid not in scene["people"][t]
                    r = run["robots"][i]
                    assert r["energy"][t - 1] - r["energy"][t] >= 2
                assert all(
                    0 <= t <= end < len(scene["fire"]) for t, _, _, end, *_ in run["transfers"]
                )
