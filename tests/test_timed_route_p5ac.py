"""Regression tests for timed pickups and paired comparisons in 5AC.27."""

import json
from types import SimpleNamespace

import pandas as pd
import pytest

from experiments import publish_timed_p5ac as study
from src.planners.rl_dqn.timed_route import TimedPrice, can_pause


def test_flammable_stock_distance():
    from src.planners.rl_dqn.fleet_quote import near_dock_stock

    assert near_dock_stock((0, 119), [(5, 115)])
    assert not near_dock_stock((0, 119), [(6, 115)])


def test_emergency_and_lift_block_pause():
    r = SimpleNamespace(goal=SimpleNamespace(face=(0, 1)), position=(0, 0), cut=True)
    assert not can_pause(r, (1, 0), "home", set())
    assert not can_pause(r, (1, 0), "lift", set())


class Score:
    def adjust_bids(self, *args):
        return [9.0, 8.0, 7.0, 0.0]


class Auction(TimedPrice, Score):
    pass


def test_reject_expensive_fill_with_little_time():
    a = [SimpleNamespace(slot=i) for i in [1, 2, 3, None]]
    r = SimpleNamespace(
        mode="queue",
        case=SimpleNamespace(incoming={1, 2, 3}),
        costs={1: (0, 29), 2: (0, 28), 3: (0, 30), None: (0, 0)},
        margins={1: 6, 2: 4, 3: 8},
    )
    scores = Auction().adjust_bids(r, a, None, {(i, 260): 0.3 for i in range(3)}, None, None)
    assert scores == [-1.0, 8.0, 7.0, 0.0]


@pytest.mark.parametrize(
    "seed",
    [
        1073164,
        1083096,
        1093041,
        1093216,
        1103125,
        1113170,
        1113238,
        1123068,
        1123145,
        1133064,
        1133151,
        1133166,
        1143102,
        1153000,
        1153239,
    ],
)
def test_replay(seed):
    known = seed in study.candidate.SEEDS
    raw = pd.read_csv(study.path("dev" if known else "independent"))
    saved = raw[(raw.policy == study.candidate.LABEL) & (raw.seed == seed)].set_index("mixed")
    for row in study.candidate.run(seed):
        for key in study.validation.study.reference.FIELDS:
            assert row[key] == pytest.approx(saved.loc[row["mixed"], key])
        if known:
            assert row["departures"] == row["returns"]
            assert not any(
                row[k]
                for k in ["burned", "zero", "depleted", "conflicts", "midpoint_conflicts", "swaps"]
            )


def js(name):
    s = (study.validation.bench.DOC / name).read_text(encoding="utf8")
    return json.loads(s.split("=", 1)[1].strip().rstrip(";"))


def test_ignition_guards_keep_existing_cargo():
    for seed, value in [
        (1093216, 126),
        (1113238, 43),
        (1073164, 100),
        (1133064, 34),
        (1143102, 73),
    ]:
        pick = next(r for r in study.candidate.run(seed) if not r["mixed"])
        assert pick["delivered"] >= value
        assert pick["departures"] == pick["returns"]


def test_paired_panel():
    groups = study.data()
    panel = js("timed-data.js")
    assert not set(study.E).intersection(study.candidate.SEEDS)
    table = pd.read_csv(study.path("panel"))
    assert len(table) == 2 * 5 * 3 * 7
    assert panel["rows"] == json.loads(table.to_json(orient="records"))
    for k, raw in groups.items():
        rows = table[table.cohort == k].drop(columns="cohort").reset_index(drop=True)
        pd.testing.assert_frame_equal(
            rows, study.validation.study.reference.summarize(raw), check_dtype=False
        )
        assert (
            raw.groupby(["name", "mixed", "distance"])
            .size()
            .eq(40 if k == "independent" else 320)
            .all()
        )
        for name in study.ORDER[-2:]:
            events = [
                e["burned"] for e in panel["incidents"] if e["sample"] == k and e["name"] == name
            ]
            assert sum(events) == raw[raw.name == name].burned.sum()
    assert len(panel["intervals"]) == 8
    for ci in panel["intervals"]:
        assert ci["cohort"] == "independent" and ci["more"] + ci["less"] + ci["tie"] == 240
        v = groups["independent"].groupby("name")[ci["metric"]].sum()
        assert ci["delta"] == v[ci["name"]] - v[ci["control"]]


def test_visual_data():
    scenes = js("timed-runs.js")["runs"]
    assert set(map(int, scenes)) == set(study.E)
    raw = pd.read_csv(study.path("independent"))
    raw["name"] = raw.policy.str.split().str[0]
    raw = raw.set_index(["seed", "mixed", "name"])
    for seed, scene in scenes.items():
        assert len(scene["people"][0]) == 5
        for mode in ["mixed", "pick"]:
            arms = scene[mode]
            assert list(arms)[:2] == ["5AB", "5AC.27"] and set(arms) == set(study.ORDER)
            for name, arm in arms.items():
                row = raw.loc[int(seed), mode == "mixed", name]
                assert len(arm["robots"]) == 3
                if name == "5AC.27":
                    check_transit(scene, arm, row)
                for key in ["delivered", "fills", "mana_used"]:
                    assert arm["results"][key] == pytest.approx(row[key])


def check_transit(scene, arm, row):
    """Read the published frames, including the interior of each double step."""
    assert len(arm["boost"]) == row.boosts
    assert len(arm["transfers"]) == row.transfers
    assert sum(event[4] > 0 for event in arm["transfers"]) == row.fulfilled
    fire = set()
    prior = 0
    for tick, robot, mid in sorted(arm["boost"]):
        for wave in scene["fire"][prior : tick + 1]:
            fire.update(map(tuple, wave))
        prior = tick + 1
        assert tuple(mid) not in fire
        assert mid not in scene["people"][tick - 1] and mid not in scene["people"][tick]
        power = arm["robots"][robot]["energy"]
        assert power[tick - 1] - power[tick] >= 2
        assert not any(
            j != robot and tick < len(other["pos"]) and other["pos"][tick] == mid
            for j, other in enumerate(arm["robots"])
        )


def test_regression_samples():
    from experiments import rapid_front_p5ac as revision

    panel = js("timed-revision.js")
    table = pd.read_csv(study.path("revised"))
    assert panel["rows"] == json.loads(table.to_json(orient="records"))
    assert len(table) == 2 * 6 * 3 * 7
    raw = pd.read_csv(study.path("retest"))
    assert set(raw.seed) == set(revision.SEEDS)
    assert len(raw) == 4320 and not raw.duplicated(["seed", "mixed"]).any()
    for tag, seeds in [("review", study.E), ("retest", study.candidate.SEEDS)]:
        actual = raw[raw.seed.isin(seeds)]
        summary = table[
            (table.cohort == tag)
            & (table.name == "5AC.27R")
            & (table["mode"] == "both")
            & (table.distance == "all")
        ].iloc[0]
        for key in [
            "delivered",
            "fills",
            "mana_used",
            "departures",
            "empty_returns",
            "transfers",
            "fulfilled",
            "zero",
            "burned",
            "depleted",
            "reroutes",
            "turn_cost",
            "boosts",
            "midpoint_conflicts",
            "conflicts",
            "swaps",
        ]:
            assert summary[key] == pytest.approx(actual[key].sum())
        assert (
            not actual[
                [
                    "zero",
                    "burned",
                    "depleted",
                    "conflicts",
                    "midpoint_conflicts",
                    "swaps",
                    "unfinished",
                ]
            ]
            .to_numpy()
            .any()
        )


def test_incident_replay():
    from experiments import rapid_front_p5ac as revision

    rows = pd.read_csv(study.path("independent"))
    failed = rows[rows.policy.eq(study.candidate.LABEL) & rows.burned.gt(0)]
    runs = js("timed-incident.js")["runs"]
    assert set(map(int, runs)) == set(failed.seed)
    for seed in set(failed.seed):
        scene = runs[str(seed)]
        for row in revision.run(seed):
            mode = "mixed" if row["mixed"] else "pick"
            arm = scene[mode]["5AC.27R"]
            assert row["delivered"] == arm["results"]["delivered"]
            assert row["mana_used"] == pytest.approx(arm["results"]["mana_used"])
            assert not row["burned"]
            assert row["returns"] == row["departures"]
            check_transit(scene, arm, SimpleNamespace(**row))
