"""Check blast geometry, intermediate movement, metering and the frozen comparisons."""

import json
import numpy as np
import pandas as pd
import pytest
from src.core.heuristics import manhattan
from src.simulation.cascade import CascadeFire
from src.warehouse.racks_3d import RackMemory
from experiments.run_p5ac import (
    ROOT,
    DEV,
    STRESS,
    HOLDOUT,
    AUDIT,
    CHECK,
    REGRESSION,
    RESULTS,
    POLICY,
    POLICIES,
    KEY,
    TRANSFERS,
    REPLAY,
    evaluate,
    review,
    make_case,
    paired_effects,
)
from experiments.train_p5ac import models, initial, HISTORY, VALID, HP, ranking
from experiments.tune_p5ac import TUNING, variants


def test_same_tick_chain_and_no_retrigger():
    c = make_case(620000)
    layout = c.layout.floor
    centers = {(10, 107), (13, 107), (16, 107)}
    fire = CascadeFire(layout, RackMemory(c.layout.slots), 0, 9, centers)
    fire.ignite((10, 106))
    assert [(t, k) for t, k, *_ in fire.blasts] == [(0, 0), (0, 1), (0, 2)]
    for _, _, p, cells in fire.blasts:
        expected = {
            (i, j)
            for i in range(60)
            for j in range(120)
            if manhattan(p, (i, j)) <= 2 and fire._flammable((i, j))
        }
        assert set(cells) == expected
    assert not fire.remaining and not fire.step(1) and len(fire.blasts) == 3
    other = CascadeFire(layout, RackMemory(c.layout.slots), 0, 9, {(10, 107)})
    other.ignite((9, 106))
    assert not other.blasts
    border = CascadeFire(layout, RackMemory(c.layout.slots), 0, 9, {(0, 118)})
    border.ignite((0, 117))
    assert layout.exit not in border.burned
    assert all(layout.grid.is_within_bounds(p) for p in border.burned)


def test_splits_and_training():
    history, valid, tuning = map(pd.read_csv, [HISTORY, VALID, TUNING])
    groups = list(map(set, [history.seed, valid.seed, DEV, STRESS, HOLDOUT]))
    assert len(set.union(*groups)) == sum(map(len, groups))
    assert len(history) == HP["episodes"] and ranking(valid).index[0] in (64, 128)
    assert len(tuning) == len(DEV) * 2 * len(variants(True))
    assert models()["assignment"].online[0].shape == (188, 64)
    assert not initial()["assignment"].online[0][180:].any()
    assert models()["assignment"].online[0][180:].any()
    for name, net in initial().items():
        assert not np.array_equal(net.online[0], models()[name].online[0])


@pytest.mark.parametrize("path,seeds", [(CHECK, HOLDOUT), (REGRESSION, STRESS), (RESULTS, DEV)])
def test_run(path, seeds):
    d = pd.read_csv(path)
    assert set(d.seed) == set(seeds) and set(d.policy) == POLICIES
    assert len(d) == len(seeds) * 8 and not d.duplicated(KEY).any()
    assert d.distance.between(13, 18).all()
    assert d.groupby("seed")[["distance", "blasts", "chain"]].nunique().eq(1).all().all()
    x = d[d.policy == POLICY]
    assert not x[["zero", "burned", "depleted", "unfinished"]].to_numpy().any()
    assert x.minimum.min() >= 22 and x.boosts.sum() > 0 and x.chain.sum() > 0
    assert np.allclose(x.mana_used, x.active_ticks + x.turn_cost + x.boosts)
    assert np.allclose(x.total, x.delivered + 20 * x.fills - 0.1 * x.mana_used)


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (630009, True),
        (630016, True),
        (630078, False),
        (630087, False),
        (640010, True),
        (640050, False),
        (660075, False),
    ],
)
def test_known_blocked_corridors(seed, mixed):
    c = make_case(seed, mixed)
    data = evaluate(c)
    m = data["metrics"]
    assert not (m["burned"] or m["zero"] or m["unfinished"])
    assert len(c.people[0]) == 5
    assert all(manhattan(c.layout.floor.exit, p) in range(13, 19) for p in c.frame(0))
    _, moves = review(data)
    assert all(v["net"] > 0 for v in moves)


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_replays(mode):
    raw = (ROOT / f"docs/sprint-{mode}.js").read_text(encoding="utf8")
    d = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))
    assert d["policy"] == POLICY and d["baseline"]["policy"].startswith("5AB")
    assert {v["seed"] for v in d["unseen"]} == set(HOLDOUT)
    assert len(d["runs"]) == len(REPLAY)
    for c in d["scene"]["maps"][0]["cases"]:
        r = d["runs"][f"120/near/{c['seed']}/3"]
        assert len(c["blasts"]) == r["metrics"]["blasts"]
        assert len(r["sprints"]) == r["metrics"]["boosts"]
        assert all(q[-2] > 0 for q in r["prices"])
        seen = set()
        for t, i, mid, end in r["sprints"]:
            assert (t - 1, i) not in seen
            seen.add((t, i))
            bot = r["robots"][i]
            prev = bot["frames"][t - 1][0]
            assert manhattan(prev, mid) == manhattan(mid, end) == 1
            assert mid not in c["people"][t] and end not in c["people"][t]
            turns = sum(q[2] for q in bot["turns"] if q[0] == t)
            assert bot["energy"][t - 1] - bot["energy"][t] == pytest.approx(2 + turns)


def test_audits():
    records = pd.read_csv(AUDIT)
    logs = pd.read_csv(TRANSFERS)
    assert len(records) == 2 * len(HOLDOUT) and not records[["conflicts", "swaps"]].to_numpy().any()
    assert logs.net.gt(0).all() and logs.donor.ne(logs.receiver).all()
    assert records.recovered.sum() == logs.delivered.sum()
    assert not logs[logs.delivered > 0].duplicated(["seed", "mixed", "slot"]).any()
    pd.testing.assert_frame_equal(
        paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY),
        pd.read_csv(ROOT / "results/p5ac_paired.csv"),
        check_dtype=False,
    )


def test_reproduce_tuned_and_deployed_runs():
    from experiments.train_p5ac import run
    from experiments.controls_p5ac import CONTROL
    from experiments.run_p5ac import profile

    refs = pd.read_csv(CONTROL)
    all_runs = pd.read_csv(CHECK)
    expected = refs[refs.seed.isin(HOLDOUT)][all_runs.columns].sort_values(KEY)
    actual = all_runs[all_runs.policy != POLICY].sort_values(KEY)
    pd.testing.assert_frame_equal(
        expected.reset_index(drop=True), actual.reset_index(drop=True), check_dtype=False
    )
    tune = pd.read_csv(TUNING).set_index(KEY)
    for mixed in (True, False):
        for seed in (620000, 620011, 620040):
            c = make_case(seed, mixed)
            k = profile(c)
            start = run(c, variants(mixed)[k])[0]["metrics"]
            assert start["total"] == pytest.approx(tune.loc[(seed, mixed, k), "total"])
        event = (
            all_runs[(all_runs.policy == POLICY) & (all_runs.mixed == mixed)]
            .sort_values("boosts")
            .iloc[-1]
        )
        data = evaluate(make_case(int(event.seed), mixed))
        for col in ("total", "boosts", "mana_used", "delivered", "fills", "burned", "zero"):
            assert data["metrics"][col] == pytest.approx(event[col])


def test_probability_one_cascade_respects_boundaries():
    c = make_case(620000)
    fire = CascadeFire(c.layout.floor, RackMemory(c.layout.slots), 1, 42, [(10, 107), (12, 107)])
    fire.ignite((10, 105))
    before = fire.burned
    assert not fire.blasts
    added = fire.step(1)
    assert added == fire.burned - before and (14, 107) in added
    assert [(e[0], e[1]) for e in fire.blasts] == [(1, 0), (1, 1)]
