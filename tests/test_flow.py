"""Paired near-door trials with the same time, energy and demand in both arms."""

from itertools import combinations
import json
import numpy as np
import pandas as pd
import pytest

from experiments.run_p5p import (
    ABLATION,
    CHECK,
    HOLDOUT,
    KEY,
    POLICY,
    RESULTS,
    REGRESSION,
    STRESS,
    ROOT,
    DEV,
    FRESH,
    evaluate,
    overview,
    old,
)
from experiments.train_p5p import HP, HISTORY, VALID, initial, models, ranking
from experiments.baseline_p5p import CONTROL, make_case
from src.simulation.pedestrians import nearby, pedestrians
from src.planners.rl_dqn.flow import forecast, local_path
from experiments.tune_p5p import TUNING


def test_flow_training():
    history, valid, tune, main, check = map(pd.read_csv, [HISTORY, VALID, TUNING, RESULTS, CHECK])
    for x, y in combinations([history, valid, tune, check], 2):
        assert set(x.seed).isdisjoint(y.seed)
    assert len(history) == 160 and history.fire.eq("near").all()
    assert ranking(valid).index[0] == 80
    assert set(main.seed) == set(DEV) == set(tune.seed)
    assert set(STRESS).isdisjoint(set(history.seed) | set(valid.seed) | set(check.seed))
    original = initial()
    for head, net in original.items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert (original["assignment"].online[0][78:] == 0).all()
    # Fill requests start at the dock. The closest pedestrian lane is
    # four steps away, so the fill × proximity input never activates here.
    active = np.any(models()["assignment"].online[0][78:] != 0, axis=1)
    assert active.tolist() == [True, True, False, True, True, True]


def test_flow_pairs():
    d, check, ab = map(pd.read_csv, [RESULTS, CHECK, ABLATION])
    ref = pd.read_csv(CONTROL).set_index(KEY).sort_index()
    exported = d[d.policy == old.POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(ref, exported[ref.columns], check_dtype=False)
    assert set(check.seed) == set(HOLDOUT)
    assert set(d.seed).isdisjoint(check.seed)
    assert set(check.policy) == {old.POLICY, POLICY}
    assert set(d.policy) == set(check.policy)
    assert set(ab.seed) == set(FRESH)
    tuning = pd.read_csv(TUNING)
    chosen = pd.concat(
        [
            tuning[(tuning.mixed == mixed) & (tuning.policy == HP["selected_p"][int(mixed)])]
            for mixed in (False, True)
        ]
    )
    chosen = chosen.assign(policy=POLICY).set_index(KEY).sort_index()
    actual = d[d.policy == POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(chosen, actual[chosen.columns], check_dtype=False)
    stress = pd.read_csv(REGRESSION)
    assert set(stress.seed) == set(STRESS)
    assert not set(stress.seed).intersection(set(d.seed) | set(check.seed))
    for group, n in [(stress, len(STRESS)), (d, len(DEV)), (check, len(HOLDOUT)), (ab, 30)]:
        assert len(group) == n * 4 and not group.duplicated(KEY).any()
        paired = group.groupby(KEY[:-1])
        assert paired.size().eq(2).all()
        assert paired.distance.nunique().eq(1).all()
        assert paired.policy.nunique().eq(2).all()
        assert (
            group.robots.eq(3).all() and group.fire.eq("near").all() and group.width.eq(120).all()
        )
        assert group.mana_used.eq(group.active_ticks + group.turn_cost).all()
        assert group.fills.between(0, 6).all() and not group[~group.mixed].fills.any()
        np.testing.assert_allclose(
            group.total,
            group.delivered + 20 * group.fills - 100 * group.burned - 0.1 * group.mana_used,
        )
        candidate = group[group.policy == POLICY]
        assert len(candidate) == 2 * n
        assert candidate.minimum.min() >= 19
        assert not candidate[["burned", "zero", "depleted"]].to_numpy().any()

        assert candidate.detections.ge(candidate.close).all()
        assert candidate.reroutes.sum() > 0


def test_sensor_and_forecast():
    assert nearby((5, 5), [(3, 4), (6, 7), (7, 7), (1, 5), (5, 8)]) == (0, 1, 4)
    case = make_case(172001)
    people = case.people
    for t, frame in enumerate(people):
        assert len(set(frame)) == 5 and set(frame).isdisjoint(case.frame(t))
        assert pedestrians(case, t) == frame
        if t:
            for (y, x), (a, b) in zip(people[t - 1], frame):
                assert abs(y - a) + abs(x - b) <= 1
    assert all(len(set(track)) > 1 for track in zip(*people))
    case.people = people[:3]
    predicted = forecast(case, 1, [0, 2])
    assert len(predicted) == 6 and predicted[:2] == [(frame[0], frame[2]) for frame in people[1:3]]


def test_local_search_detour_and_wait():
    grid = make_case(172001).layout.floor.grid
    # Walk along the top row. A stationary person blocks the next step.
    path, _ = local_path(grid, (0, 110), (0, 112), None, [((0, 111),)] * 6, set(), set(), 0.3)
    assert path[0] == (1, 110) and (0, 111) not in path
    # The only exit will be clear on the following tick.
    path, _ = local_path(
        grid,
        (0, 110),
        (0, 112),
        None,
        [((0, 111),)] + [((0, 113),)] * 5,
        {(1, 110), (0, 109)},
        set(),
        0.3,
    )
    assert path[:2] == ((0, 110), (0, 111))


@pytest.mark.parametrize(
    "seed",
    [
        187005,
        187175,
        186096,
        186199,
        185053,
        185188,
        184180,
        181277,
        180049,
        183024,
        183052,
        183169,
        181146,
        172013,
        172060,
        173063,
        173073,
        173086,
        144006,
        180087,
        181130,
        181267,
    ],
)
@pytest.mark.parametrize("mixed", [True, False])
def test_avoid_fire(seed, mixed):
    d = evaluate(make_case(seed, mixed))["metrics"]
    assert d["burned"] == d["zero"] == 0
    assert d["minimum"] >= 22


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_flow_replay(mode):
    text = (ROOT / f"docs/flow-{mode}.js").read_text(encoding="utf8")
    data = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    main, check = map(pd.read_csv, [RESULTS, CHECK])
    assert data["overview"] == overview(main, check, pd.read_csv(REGRESSION))
    assert len(data["archive"]) == 160 and len(data["unseen"]) == 2 * len(HOLDOUT)
    assert data["independentNote"].startswith(f"Seed {HOLDOUT[0]}–{HOLDOUT[-1]}")
    actual = pd.DataFrame(data["unseen"]).set_index(KEY).sort_index()
    expected = check[check.mixed == (mode == "mixed")].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(actual, expected[actual.columns], check_dtype=False)
    assert data["holdout"] == len(HOLDOUT) and data["stress"] == len(STRESS)
    assert all(len(frame) == 5 for s in data["scene"]["maps"][0]["cases"] for frame in s["people"])
    rows = main.set_index(KEY)
    for version in [data, data["baseline"]]:
        assert len(version["runs"]) == 20
        for replay in version["runs"].values():
            row = replay["metrics"]
            assert row["mixed"] == (mode == "mixed")
            ref = rows.loc[tuple(row[k] for k in KEY)]
            assert all(
                ref[k] == row[k]
                for k in ["delivered", "fills", "minimum", "total", "turn_cost", "mana_used"]
            )
            assert len(replay["robots"]) == 3
            for robot in replay["robots"]:
                assert len(robot["energy"]) == 361 and robot["energy"][0] == 200
                assert min(robot["energy"]) >= 19

            people = next(
                s["people"] for s in data["scene"]["maps"][0]["cases"] if s["seed"] == row["seed"]
            )
            # Independently verify each replayed cell and every head-on edge.
            for t, group in enumerate(people):
                cells = [
                    bot["frames"][t][0]
                    for bot in replay["robots"]
                    if bot["frames"][t][0] is not None
                ]
                assert len({tuple(cell) for cell in cells}) == len(cells)
                for bot in replay["robots"]:
                    here = bot["frames"][t][0]
                    assert here not in group
                    if here is not None and t:
                        before = bot["frames"][t - 1][0]
                        assert not any(
                            here == p and before == q for p, q in zip(people[t - 1], group)
                        )
            for t, i, seen, old_step, step, path in replay.get("avoidance", []):
                bot = replay["robots"][i]
                assert step == path[0] == bot["frames"][t + 1][0] and old_step != step
                assert tuple(seen) == nearby(bot["frames"][t][0], people[t])
                assert step not in people[t] + people[t + 1]
