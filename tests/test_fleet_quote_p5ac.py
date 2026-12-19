"""Frozen paired samples and incident regressions for 5AC.26."""

import json
from types import SimpleNamespace

import pandas as pd
import pytest

from experiments import publish_quote_p5ac as study
from src.planners.rl_dqn.fleet_quote import launch_credit, partner


def test_never_assign_to_self_or_full_robot():
    vehicle = SimpleNamespace(
        goal=SimpleNamespace(slot=(2, 3, 1)),
        run=SimpleNamespace(pick=SimpleNamespace(basket=SimpleNamespace(free=0))),
    )
    assert partner(None, vehicle, None) is None
    vehicle.run.pick.basket.free = 1
    assert partner(vehicle, vehicle, None) is None


def test_early_credit_is_only_for_pick_only():
    slot = (4, 20, 2)
    r = SimpleNamespace(
        tick=2,
        case=SimpleNamespace(incoming={}, items={}),
        plans={slot: SimpleNamespace(tail=(), detour=0)},
        costs={slot: (0, 30)},
        margins={slot: 7},
    )
    action = SimpleNamespace(slot=slot, value=40, fire=7)
    assert launch_credit(r, action, 0.05, 14) > 0
    r.tick = 9
    assert launch_credit(r, action, 0.05, 14) is None
    r.tick = 2
    r.case.incoming = {slot: 20}
    assert launch_credit(r, action, 0.05, 14) is None


@pytest.mark.parametrize(
    "seed",
    [
        1073164,
        1083096,
        1103125,
        1113170,
        1123068,
        1123145,
        1133064,
        1133151,
        1133166,
        1143000,
        1143239,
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


def test_paired_panel():
    groups = study.data()
    panel = js("quote-data.js")
    assert not set(study.D).intersection(study.candidate.SEEDS)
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
            .eq(40 if k == "independent" else 280)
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
    scenes = js("quote-runs.js")["runs"]
    assert set(map(int, scenes)) == set(study.D)
    raw = pd.read_csv(study.path("independent"))
    raw["name"] = raw.policy.str.split().str[0]
    raw = raw.set_index(["seed", "mixed", "name"])
    for seed, scene in scenes.items():
        assert len(scene["people"][0]) == 5
        for mode in ["mixed", "pick"]:
            arms = scene[mode]
            assert list(arms)[:2] == ["5AB", "5AC.26"] and set(arms) == set(study.ORDER)
            for name, arm in arms.items():
                row = raw.loc[int(seed), mode == "mixed", name]
                assert len(arm["robots"]) == 3
                if name == "5AC.26":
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


def test_deadline_regression():
    from experiments import deadline_quote_p5ac as revision

    saved = pd.read_csv(study.path("retest"))
    assert len(saved) == 3840 and set(saved.seed) == set(revision.SEEDS)
    assert not saved.duplicated(["mixed", "seed"]).any()
    assert saved.policy.eq(revision.LABEL).all()
    for seed in (1103125, 1123145, 1143102):
        for row in revision.run(seed):
            record = saved[(saved.seed == seed) & (saved.mixed == row["mixed"])].iloc[0]
            for key in study.validation.study.reference.FIELDS:
                assert record[key] == pytest.approx(row[key])
            assert row["burned"] == row["zero"] == 0
            assert row["returns"] == row["departures"]
    episode = js("quote-incident.js")["runs"]["1143102"]["pick"]
    assert episode["5AC.26"]["robots"][0]["burns"] == [47]
    assert not any(r["burns"] for r in episode["5AC.26R"]["robots"])
    assert episode["5AC.26R"]["results"]["delivered"] >= 73
    panel = js("quote-revision.js")
    assert panel["rows"] == json.loads(pd.read_csv(study.path("revised")).to_json(orient="records"))
    assert len(panel["rows"]) == 2 * 6 * 3 * 7
    for part, frame in [("retest", saved), ("review", saved[saved.seed.isin(study.D)])]:
        for item in panel["rows"]:
            if item["cohort"] != part or item["name"] != "5AC.26R":
                continue
            subset = (
                frame
                if item["distance"] == "all"
                else frame[frame.distance == int(item["distance"])]
            )
            if item["mode"] != "both":
                subset = subset[subset.mixed == (item["mode"] == "mixed")]
            assert item["runs"] == len(subset)
            for key in study.validation.study.reference.FIELDS:
                assert item[key] == pytest.approx(subset[key].sum())
