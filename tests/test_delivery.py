"""End-to-end coverage of value delivered, two-way fire screening and battery accounting."""

from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from experiments.priority_p5h import CANDIDATES, OUTPUT
from experiments.run_p5d import read_web
from experiments.run_p5h import (
    HISTORY,
    VALID,
    RESULTS,
    STRESS,
    POLICY,
    KEY,
    ROOT,
    WEB,
    deployed,
    evaluate,
    make_case,
    models,
    previous,
    ranking,
)
from experiments.train_p5h import initial
from experiments.tune_p5h import CALIBRATION, OPTIONS, calibrated, rank
from src.planners.rl_dqn.delivery import DeliveryVehicle, FireField, path_to
from src.warehouse.racks_3d import RackMemory


def test_independent_seeds_and_selection():
    train, val, tune, priority, main, extra = map(
        pd.read_csv, (HISTORY, VALID, CALIBRATION, OUTPUT, RESULTS, STRESS)
    )
    for a, b in combinations((train, val, tune, priority, main, extra), 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert train.groupby(["robots", "mixed"]).size().eq(60).all()
    assert ranking(val).index[0] == 160
    for key, original in initial().items():
        assert train[key].sum() > 3000
        assert not np.array_equal(models()[key].online[0], original.online[0])
    assert np.any(models()["assignment"].online[0][33:] != 0)
    assert calibrated()["overhead"] == OPTIONS[rank(tune).index[0]]["overhead"]
    for count, sample in priority.groupby("robots"):
        cfg = deployed(count)
        assert (cfg["early"], cfg["combine"]) == CANDIDATES[rank(sample).index[0]]
    assert set(extra.seed) == set(range(94000, 94010))


def test_regression_on_all_archived_cases():
    before = pd.read_csv(ROOT / "results/p5h_first.csv")
    main = pd.read_csv(RESULTS)
    g = previous.POLICY
    pd.testing.assert_frame_equal(
        main[main.policy == g].set_index(KEY).sort_index(),
        before[before.policy == g].set_index(KEY).sort_index(),
    )
    assert before[before.policy == POLICY].burned.sum() == 32
    for df, n in [(main, 1600), (pd.read_csv(STRESS), 320)]:
        assert (
            len(df) == n
            and not df.duplicated(KEY).any()
            and df.groupby(KEY[:-1]).size().eq(2).all()
        )
        new = df[df.policy == POLICY]
        assert new.minimum.min() > 0
        assert new.burned.sum() == new.zero.sum() == new.depleted.sum() == 0
        assert (
            df.total - df.delivered - 20 * df.fills + 100 * df.burned + 0.1 * df.mana_used
        ).abs().max() < 1e-6
        assert new.idle.mean() < 0.15
    for _, sample in main.groupby("mixed"):
        values = sample.groupby("policy").delivered.mean()
        assert values[POLICY] > values[g]


def test_route_checks_outbound_and_return_without_future_frames(monkeypatch):
    case = make_case(0, "near", 91001, True)
    grid = case.layout.floor.grid
    r = DeliveryVehicle(case, RackMemory(case.layout.slots, case.cfg["slot_capacity"]), 0)
    r.plan_config = deployed(1)
    r.front = FireField(grid, r.exit)

    def no_lookahead(t):
        assert t == 0
        return frozenset()

    monkeypatch.setattr(case, "frame", no_lookahead)
    face = next(p for p, d in r.home.items() if d == 12)
    path = path_to(grid, r.exit, face)
    assert len(path) == 12
    assert r.margin(face, 2) > 100
    r.front.observe(0, frozenset([path[4]]))
    assert r.margin(face, 2) < 0 and path[4] in r.front.halo
    r.front.observe(1, frozenset([path[4], path[9]]))
    assert r.front.field[path[9]] == 0 and r.front.field[path[4]] == 0
    assert r.exit not in r.front.halo


@pytest.mark.parametrize("mixed", [False, True])
def test_replays_and_dashboard_data(mixed):
    data = read_web(WEB[mixed])
    main = pd.read_csv(RESULTS)
    assert len(data["runs"]) == 160 and data["selected"] == 160
    assert data["scene"]["policies"] == [previous.POLICY, POLICY]
    for group, src in [("unseen", pd.read_csv(STRESS)), ("archive", main[main.seed >= 82000])]:
        web = pd.DataFrame(data[group]).set_index(KEY).sort_index()
        expected = src[src.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    rows = main.set_index(KEY)
    for key, run in data["runs"].items():
        width, z, seed, n = key.split("/")
        row = rows.loc[(mixed, int(width), z, int(seed), int(n), POLICY)]
        for k, v in row.items():
            assert run["metrics"][k] == pytest.approx(v)
        assert run["fireRecalls"] == [s[:2] for s in run["safety"]]
        assert len(run["bundles"]) == sum(bool(s[2]) for s in run["assignments"])
        assert len(run["control"]) == len(run["capacityQ"]) == 36
        assert all(cap == np.argmax(q) for _, cap, q in run["control"])
        assert all(a == np.argmax(q) for _, _, a, q, *_ in run["reviews"])
        assert min(min(r["energy"]) for r in run["robots"]) == row.minimum
        assert sum(200 - r["energy"][-1] for r in run["robots"]) + row.charged == row.mana_used
        cargo = 0
        filled = set()
        for r in run["robots"]:
            assert len(r["energy"]) == 361 and r["energy"][0] == 200
            for a, b, f in zip(r["energy"], r["energy"][1:], r["frames"]):
                active = f[0] is not None and f[1] not in ("drop", "burn")
                assert b == (min(200, a + 10) if f[1] == "charge" else a - int(active))
                assert f[1] not in ("empty", "burn")
            for t, kind, slot, v in r["events"]:
                if kind == "drop":
                    cargo += v
                elif kind == "fill":
                    assert tuple(slot) not in filled and v == 20
                    filled.add(tuple(slot))
        assert cargo == row.delivered and len(filled) == row.fills
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1] == "charge" for f in frames) <= 1
            claims = [tuple(f[5]) for f in frames if f[5]]
            assert len(claims) == len(set(claims))


@pytest.mark.parametrize(
    "i,z,s,m,n",
    [
        (0, "far", 9, False, 3),
        (1, "near", 62002, True, 1),
        (1, "near", 62002, True, 3),
        (0, "far", 83004, False, 1),
        (0, "near", 4, False, 3),
        (1, "near", 93000, True, 3),
    ],
)
def test_previous_losses(i, z, s, m, n):
    run = evaluate(make_case(i, z, s, m), z, n)
    row = run["metrics"]
    assert row["burned"] == row["zero"] == 0
    if s < 82000:
        replay = read_web(WEB[m])["runs"][f"{row['width']}/{z}/{s}/{n}"]
        assert replay["metrics"] == row
        assert [r["energy"] for r in run["robots"]] == [r["energy"] for r in replay["robots"]]
