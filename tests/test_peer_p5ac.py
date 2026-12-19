"""Matched simulations, controller decisions and real replay checks for 5AC.18."""

from types import SimpleNamespace
import json

import numpy as np
import pandas as pd
import pytest

from experiments import peer_p5ac as exp
from experiments import publish_peer_p5ac as pub
from experiments.short_p5ac import FAULTS, KEY
from src.planners.rl_dqn.peer_cost import launch_credit, incremental, peer_option
from src.planners.rl_dqn.flow import straight


def test_held_out_model_and_history():
    old = exp.training.previous.training.models()
    warm = exp.initial()
    x = np.random.default_rng(668).normal(size=(12, 260))
    np.testing.assert_allclose(old["assignment"].scores(x[:, :252]), warm["assignment"].scores(x))
    assert not warm["assignment"].online[0][252:].any()
    for k, v in exp.training.models().items():
        assert not np.array_equal(v.online[0], warm[k].online[0])
    assert exp.training.models()["assignment"].online[0][252:].any()
    train = pub.load("training")
    assert train.seed.nunique() == len(train) == 512
    valid = pub.load("validation")
    assert valid.groupby("episode").size().to_dict() == dict.fromkeys([128, 256, 384, 512], 128)
    assert exp.training.rank(valid).index[0] == 128
    assert set(train.seed).isdisjoint(valid.seed)
    assert not (set(train.seed) | set(valid.seed)) & set((*exp.KNOWN, *exp.FRESH))


def test_credit_requires_clearance():
    assert launch_credit(30, 30, 12, 0, 8, 13)[1] > 0
    assert launch_credit(30, 30, 12, 9, 8, 13)[1] == -np.inf
    assert launch_credit(30, 30, 12, 0, 1, 13)[1] == -np.inf
    assert launch_credit(30, 30, 12, 0, 9, 7)[1] == -np.inf


def test_incremental_includes_rotations_and_service():
    floor = exp.training.make_case(820000).layout.floor
    p = SimpleNamespace(grid=floor.grid, exit=floor.exit)
    start, face = (0, 116), (1, 116)
    extra, total, path = incremental(p, start, None, face, 3)
    t, h, leg = straight(p.grid, start, face, None)
    u, _, back = straight(p.grid, face, p.exit, h)
    assert total == len(leg) + len(back) + 3 + t + u
    assert extra == total - 3
    assert tuple(path) == (face,)
    assert incremental(p, start, None, face, 4)[0] == extra + 1
    assert peer_option(p, p, None) is None


@pytest.mark.parametrize(
    "seed,mixed,tick", [(903034, False, 45), (973045, True, 51), (992063, True, 45)]
)
def test_route_incidents(seed, mixed, tick):
    case = exp.training.make_case(seed, mixed)
    raw = exp.evaluate(case)
    assert any(r["frames"][tick][1] == "burn" for r in raw["robots"])
    fixed = exp.evaluate(case, group="release")
    row, _ = exp.audit(case, fixed)
    assert not any(row[k] for k in FAULTS + ["depleted"])
    assert row["departures"] == row["returns"]
    scene = json.loads(
        (pub.DOC / "peer-cost-incident.js")
        .read_text(encoding="utf8")
        .split(" = ", 1)[1]
        .strip()
        .removesuffix(";")
    )["runs"][str(seed)]["mixed" if mixed else "pick"]
    for key, expected in (("5AC.18-pilot", raw), ("5AC.18", fixed)):
        assert scene[key] == json.loads(json.dumps(pub.pack(expected)))


@pytest.mark.parametrize(
    "tag", ["release", "reserve", "local_validation", "validation_guard", "fresh"]
)
def test_returns_and_energy(tag):
    rows = pub.load(tag)
    rows = rows[rows.policy == exp.LABEL]
    pub.validate(rows)
    assert rows.seed.nunique() == len(exp.GROUPS[tag]) == len(rows) / 2
    assert not rows.duplicated(KEY).any()
    assert (rows.mana_used == rows.active_ticks + rows.turn_cost + rows.boosts).all()
    pub.checked(rows, exp.path(tag + "_events"))
    with pytest.raises(ValueError):
        pub.validate(rows.assign(depleted=1))


def test_effects_and_dashboard():
    tables = pub.cohorts()
    summary, flat = pub.build(tables, pub.ORDER, exp.LABEL)
    pd.testing.assert_frame_equal(flat, pub.load("comparison"), check_dtype=False)
    report = json.loads(
        pub.DATA.read_text(encoding="utf8")
        .removeprefix("const peerCostData = ")
        .strip()
        .removesuffix(";")
    )
    assert summary == report
    effects = pub.effects(tables)
    pd.testing.assert_frame_equal(effects, pub.load("effects"), check_dtype=False)
    effect = effects[(effects.before == "solo") & (effects["mode"] == "both")].iloc[0]
    assert (effect.delivered, effect.fills, effect.mana_used, effect.empty_returns) == (
        13,
        3,
        -249,
        2,
    )
    pd.testing.assert_frame_equal(
        pub.paired(tables["fresh"], "5AC.18", "5AC.17"), pub.load("paired"), check_dtype=False
    )


def test_each_replay_has_same_warehouse_and_scores():
    rows = pub.load("fresh").set_index(KEY + ["policy"])
    data = json.loads(
        pub.WATCH.read_text(encoding="utf8")
        .removeprefix("const cadenceRuns = ")
        .strip()
        .removesuffix(";")
    )["runs"]
    assert set(map(int, data)) == set(exp.FRESH)
    for seed, scene in data.items():
        assert len(scene["people"]) == len(scene["fire"])
        assert all(len(people) == 5 for people in scene["people"])
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == set(pub.ORDER)
            for name, arm in scene[mode].items():
                expected = rows.loc[(int(seed), mode == "mixed", name + " Double-DQN")]
                assert len(arm["robots"]) == 3
                for k, v in arm["results"].items():
                    assert v == pytest.approx(expected[k])
                assert (
                    sum(e[2] for r in arm["robots"] for e in r["events"] if e[1] == "drop")
                    == expected.delivered
                )
                assert (
                    sum(e[1] == "fill" for r in arm["robots"] for e in r["events"])
                    == expected.fills
                )
