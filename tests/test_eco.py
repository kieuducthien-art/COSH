"""Real turn debits, replay consistency and paired large-map outcomes."""

from itertools import combinations
import json

import numpy as np
import pandas as pd
import pytest

from experiments.baseline_p5n import BASE, CONTROL, FRESH, ROOT, baseline
from experiments.run_p5n import ABLATION, KEY, RESULTS, evaluate, overview
from experiments.train_p5n import HISTORY, VALID, initial, models, ranking, train
from experiments.tune_p5n import TUNING
from src.core.graph import DIRECTIONS, route_cost
from src.planners.rl_dqn.eco import itinerary
from src.simulation.steering import change, direction


def test_heading_matches_graph():
    c = train.make_case(1, "far", 0, True)
    g, dock = c.layout.floor.grid, c.layout.floor.exit
    assert change(None, 3) == 0
    assert change(0, 3) == change(1, 0) == 1
    assert change(0, 2) == 2
    for slot in c.incoming:
        dest = c.layout.faces(slot)[0]
        for old in (None, 0, 1, 2, 3):
            turns, last, path = itinerary(g, dock, dest, old)
            d = None if old is None else DIRECTIONS[old]
            assert len(path) + turns == route_cost(g, [dock, *path], initial_direction=d)
            assert last == direction(path[-2], path[-1])


def test_double_dqn_specialist():
    history, valid, control, tune, test = map(pd.read_csv, [HISTORY, VALID, CONTROL, TUNING, BASE])
    for a, b in combinations([history, valid, tune, test], 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert len(history) == 128 and history.robots.eq(3).all() and history.width.eq(120).all()
    for _, group in valid.groupby("episode"):
        assert set(group.set_index(KEY).index) == set(control.set_index(KEY).index)
    assert ranking(valid).index[0] == 128
    for head, net in initial().items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert (initial()["assignment"].online[0][64:] == 0).all()
    assert np.all(np.any(models()["assignment"].online[0][64:] != 0, axis=1))


def test_safety_and_comparison():
    base, eco, ab = map(pd.read_csv, [BASE, RESULTS, ABLATION])
    assert len(eco) == len(base) == 1000
    assert set(eco.set_index(KEY).index) == set(base.set_index(KEY).index)
    assert set(ab.seed) == set(FRESH) and ab.groupby(KEY).size().eq(2).all()
    for df in [base, eco]:
        assert not df.duplicated(KEY).any()
        assert df.robots.eq(3).all() and df.width.eq(120).all()
        assert df.mana_used.eq(df.active_ticks + df.turn_cost).all()
        np.testing.assert_allclose(
            df.total, df.delivered + 20 * df.fills - 100 * df.burned - 0.1 * df.mana_used
        )
        assert df.fills.between(0, 6).all() and not df[~df.mixed].fills.any()
    assert eco.minimum.min() >= 18
    assert eco.burned.sum() == eco.zero.sum() == eco.depleted.sum() == 0
    assert eco.mana_used.sum() < base.mana_used.sum()
    assert eco.delivered.sum() > base.delivered.sum()
    assert eco.fills.sum() > base.fills.sum()


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_replay_debits(mode):
    text = (ROOT / f"docs/eco-{mode}.js").read_text(encoding="utf8")
    data = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    df = pd.concat([pd.read_csv(p) for p in [BASE, RESULTS]])
    assert data["overview"] == overview(df)
    assert len(data["scene"]["maps"]) == 1
    dock = tuple(data["scene"]["maps"][0]["exit"])
    rows = df.set_index(KEY + ["policy"])
    for policy in [data["baseline"], data]:
        assert len(policy["runs"]) == 40
        for run in policy["runs"].values():
            row = run["metrics"]
            ref = rows.loc[tuple(row[k] for k in KEY + ["policy"])]
            assert all(
                ref[k] == row[k] for k in ["minimum", "mana_used", "turn_cost", "total", "fills"]
            )
            total = 0
            for r in run["robots"]:
                old, heading = dock, None
                energy = r["energy"]
                assert energy[0] == 200 and len(energy) == 361
                turns = []
                for t, (pos, *_) in enumerate(r["frames"]):
                    now = tuple(pos) if pos else dock
                    if old != now:
                        d = direction(old, now)
                        q = change(heading, d)
                        if q:
                            turns.append([t, q, 0.5 * q])
                            total += 0.5 * q
                        assert energy[t - 1] - energy[t] == 1 + 0.5 * q
                        heading = d
                    elif t:
                        assert energy[t - 1] - energy[t] <= 1
                    old = now
                assert turns == r["turns"]
            assert total == row["turn_cost"]


@pytest.mark.parametrize("zone,mixed", [("far", True), ("near", False)])
def test_reproduce(zone, mixed):
    c = train.make_case(1, zone, 2, mixed)
    for policy, file in [(baseline, BASE), (evaluate, RESULTS)]:
        row = policy(c, zone)["metrics"]
        ref = pd.read_csv(file).set_index(KEY).loc[(zone, 2, mixed)]
        for key in ["delivered", "mana_used", "turn_cost", "minimum", "total", "fills", "burned"]:
            assert ref[key] == row[key]


def test_holdout_and_yield_recovery():
    df = pd.read_csv(ROOT / "results/p5n_holdout.csv")
    assert len(df) == 240 and df.groupby(KEY).size().eq(2).all()
    assert set(df.seed) == set(range(154000, 154030))
    d = df[df.policy.str.startswith("5N")]
    assert d.minimum.min() >= 18 and d.zero.sum() == d.burned.sum() == d.depleted.sum() == 0
    case = train.make_case(1, "far", 124008, True)
    run = evaluate(case, "far")
    assert run["metrics"]["minimum"] >= 18
    assert any(run["robots"][i]["frames"][t][1] == "yield" for t, i, *_ in run["guards"])
