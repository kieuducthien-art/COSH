"""Check paired objectives, energy, replay integrity, and validation isolation."""

from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from experiments.ablation_p5k import FROZEN, OUTPUT, probe
from experiments.run_p5d import read_web
from experiments.run_p5k import (
    KEY,
    POLICY,
    RESULTS,
    STRESS,
    WEB,
    evaluate,
    make_case,
    previous,
)
from experiments.solo_p5k import OPTIONS, tuned
from experiments.solo_p5k import TABLE as SOLO
from experiments.solo_p5k import rank as solo_rank
from experiments.train_p5k import CONTROL, HISTORY, VALID, initial, models, ranking, settings
from experiments.tune_p5k import TABLE, calibrated, options, rank
from src.planners.rl_dqn.corridor import CorridorVehicle, reverse_path
from src.planners.rl_dqn.delivery import FireField, path_to
from src.warehouse.racks_3d import RackMemory


def test_second_shortest_path_and_its_margin(monkeypatch):
    case = make_case(0, "near", 2, True)
    grid = case.layout.floor.grid
    r = CorridorVehicle(case, RackMemory(case.layout.slots, case.cfg["slot_capacity"]), 0)
    r.plan_config = settings(3, "near", True)
    r.front = FireField(grid, r.exit)
    r.front.observe(0, case.frame(0))

    def observe(t):
        assert t == 0
        return r.front.seen

    monkeypatch.setattr(case, "frame", observe)
    assert reverse_path(grid, r.exit, r.exit) == ()
    different = 0
    for face, d in r.home.items():
        if not 3 <= d <= 24:
            continue
        path = reverse_path(grid, r.exit, face)
        assert len(path) == d and path[-1] == face
        assert all(b in grid.get_neighbors(a) for a, b in zip((r.exit,) + path, path))
        different += int(path != path_to(grid, r.exit, face))
        score, out, back = r.alternative(face, 2)
        assert len(out) == len(back) == d
        visits = out + (face, face) + back[:-1]
        assert score == min(5 * int(r.front.field[p]) - t for t, p in enumerate(visits, 1))
    assert different > 0


def test_disjoint_samples_and_selection():
    train, valid, control, tune, solo, archive, new = map(
        pd.read_csv, [HISTORY, VALID, CONTROL, TABLE, SOLO, RESULTS, STRESS]
    )
    for a, b in combinations([train, valid, tune, solo, archive, new], 2):
        assert set(a.seed).isdisjoint(b.seed)
    assert set(new.seed) == set(range(124000, 124030))
    assert train.groupby(["robots", "mixed"]).size().eq(60).all()
    for _, sample in valid[valid.mixed | (valid.robots == 3)].groupby("episode"):
        assert set(sample.set_index(KEY[:-1]).index) == set(control.set_index(KEY[:-1]).index)
    assert ranking(valid).index[0] == 80
    corrupt = valid.copy()
    corrupt.loc[corrupt.episode == 80, "burned"] = 1
    assert ranking(corrupt).index[0] != 80
    for (n, m), group in tune.groupby(["robots", "mixed"]):
        best = rank(group).iloc[0]
        for z in ("near", "far"):
            assert calibrated(n, z, m) == {**settings(n, z, m), **options(n, z, m)[int(best[z])]}
    for width, key in [(60, "small"), (120, "large")]:
        assert tuned(width) == {
            **calibrated(1, "far", True),
            **OPTIONS[int(solo_rank(solo).iloc[0][key])],
        }
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])
    assert np.all(np.any(models()["assignment"].online[0][46:] != 0, axis=1))


def test_ablation_uses_identical_cases_and_planner():
    data = pd.read_csv(OUTPUT)
    test = pd.read_csv(STRESS)
    assert set(data.policy) == {FROZEN, POLICY}
    assert not data.duplicated(KEY).any() and data.groupby(KEY[:-1]).size().eq(2).all()
    observed = data[data.policy == POLICY].set_index(KEY).sort_index()
    actual = test[test.policy == POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(observed, actual[observed.columns])
    sample = probe((0, "far", 124000, True, 1))
    row = data.set_index(KEY).loc[tuple(sample[name] for name in KEY)]
    for name, value in row.items():
        assert sample[name] == pytest.approx(value)


def test_5j_unchanged_and_joint_gains():
    old = pd.concat([pd.read_csv(previous.RESULTS), pd.read_csv(previous.STRESS)])
    main, extra = map(pd.read_csv, [RESULTS, STRESS])

    def controls(data):
        return data[data.policy == previous.POLICY].set_index(KEY).sort_index()

    pd.testing.assert_frame_equal(controls(old), controls(main))
    assert len(main) == 3200 and len(extra) == 960
    df = pd.concat([main, extra])
    assert not df.duplicated(KEY).any() and df.groupby(KEY[:-1]).size().eq(2).all()
    active = df[df.policy == POLICY]
    assert active.minimum.min() > 0
    assert active.burned.sum() == active.zero.sum() == active.depleted.sum() == 0
    assert active.fills.between(0, 6).all() and not active[~active.mixed].fills.any()
    np.testing.assert_allclose(
        active.total, active.delivered + 20 * active.fills - 0.1 * active.mana_used
    )
    pick = df[(~df.mixed) & (df.robots == 3)].groupby("policy").delivered.mean()
    assert pick.loc[POLICY] > pick.loc[previous.POLICY]
    for n in (1, 3):
        group = df[df.mixed & (df.robots == n)]
        assert len(group) == 1040
        means = group.groupby("policy")[["fills", "delivered"]].mean()
        assert (means.loc[POLICY] > means.loc[previous.POLICY]).all()


@pytest.mark.parametrize("mixed", [True, False])
def test_web_and_real_shifts(mixed):
    data = read_web(WEB[mixed])
    assert data["selected"] == 80 and len(data["runs"]) == 160
    table = pd.concat([pd.read_csv(RESULTS), pd.read_csv(STRESS)])
    assert len(data["objectives"]) == 6
    for item in data["objectives"]:
        group = table[
            (table.robots == item["robots"])
            & (table.mixed == item["mixed"])
            & (table.policy == item["policy"])
        ]
        assert len(group) == item["count"] == 520
        for key in ("delivered", "fills"):
            assert group[key].mean() == pytest.approx(item[key])
    main = pd.read_csv(RESULTS)
    for name, source in [("archive", main[main.seed >= 82000]), ("unseen", pd.read_csv(STRESS))]:
        web = pd.DataFrame(data[name]).set_index(KEY).sort_index()
        expected = source[source.mixed == mixed].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(web, expected[web.columns])
    frame = main.set_index(KEY)
    for key, run in data["runs"].items():
        w, z, s, n = key.split("/")
        row = frame.loc[(mixed, int(w), z, int(s), int(n), POLICY)]
        for k, v in row.items():
            assert run["metrics"][k] == pytest.approx(v)
        assert run["reserve"] == data["reserves"][n][z]
        for t, number, mode, score in run["corridors"]:
            assert z == "near" and score >= 5 and run["robots"][number]["frames"][t][1] == mode
        assert min(min(r["energy"]) for r in run["robots"]) == row.minimum
        assert sum(200 - r["energy"][-1] for r in run["robots"]) + row.charged == row.mana_used
        events = [e for r in run["robots"] for e in r["events"]]
        assert sum(e[3] for e in events if e[1] == "drop") == row.delivered
        filled = [tuple(e[2]) for e in events if e[1] == "fill"]
        assert len(filled) == len(set(filled)) == row.fills
        assert run["fireRecalls"] == [s[:2] for s in run["safety"]]
        for frames in zip(*(r["frames"] for r in run["robots"])):
            assert sum(f[1] == "charge" for f in frames) <= 1
            claims = [tuple(f[5]) for f in frames if f[5]]
            assert len(claims) == len(set(claims))
    for i, z, s, n in [(0, "far", 2, 1), (0, "near", 2, 3), (1, "far", 62007, 3)]:
        run = evaluate(make_case(i, z, s, mixed), z, n)
        saved = data["runs"][f"{run['metrics']['width']}/{z}/{s}/{n}"]
        assert run["metrics"] == saved["metrics"] and run["bundles"] == saved["bundles"]
