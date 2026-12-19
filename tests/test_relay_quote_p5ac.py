"""5AC.28. Dispatch, fire observations, paired metrics and replay consistency."""

import json
from types import SimpleNamespace

import pandas as pd
import pytest
from experiments import publish_relay_p5ac as study
from src.planners.rl_dqn.relay_quote import early_growth, RelayPrice, Share


@pytest.mark.parametrize(
    "north,extra,result", [(False, 4, False), (True, 3, False), (True, 4, True)]
)
def test_only_observed_fire(north, extra, result):
    def frame(t):
        assert 0 <= t <= 8
        return {(6, 10)} | ({(6 - int(north), x) for x in range(extra)} if t == 8 else set())

    case = SimpleNamespace(frame=frame)
    assert not early_growth(case, 7)
    assert early_growth(case, 8) is result


def test_reservations_are_restored_on_error():
    class Failed:
        def actions(self, claimed):
            assert claimed == {42}
            assert not self.saving and not self.claimed_by
            raise RuntimeError

    class Cart(Share, Failed):
        mode = "queue"
        case = SimpleNamespace(incoming={})
        tick = 4
        saving = {18}
        claimed_by = {7: 2}

    r = Cart()
    with pytest.raises(RuntimeError):
        r.actions({42})
    assert r.saving == {18} and r.claimed_by == {7: 2}


def test_prefer_free_bid():
    class Scores:
        def adjust_bids(self, *args):
            return [9.0, 8.0, 0.0]

    class Pricing(RelayPrice, Scores):
        pass

    r = SimpleNamespace(
        mode="queue",
        tick=2,
        case=SimpleNamespace(incoming={}, items={}),
        saving=set(),
        claimed_by={1: 2},
        costs={1: (1, 25), 2: (0, 27), None: (0, 0)},
        margins={1: 4, 2: 4},
        plans={i: SimpleNamespace(tail=(), detour=0) for i in [1, 2]},
    )
    actions = [SimpleNamespace(slot=i, value=35, fire=5) for i in [1, 2, None]]
    result = Pricing().adjust_bids(r, actions, None, {(0, 260): 0.1, (1, 260): 0.2}, None, None)
    assert result[0] < result[2] < result[1]


@pytest.mark.parametrize(
    "seed",
    [
        1073164,
        1093041,
        1113084,
        1123027,
        1133043,
        1133065,
        1143102,
        1153104,
        1153134,
        1153150,
        1153167,
        1163000,
        1163239,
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
    panel = js("relay-data.js")
    assert not set(study.F).intersection(study.candidate.SEEDS)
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
            .eq(40 if k == "independent" else 360)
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
    scenes = js("relay-runs.js")["runs"]
    assert set(map(int, scenes)) == set(study.F)
    raw = pd.read_csv(study.path("independent"))
    raw["name"] = raw.policy.str.split().str[0]
    raw = raw.set_index(["seed", "mixed", "name"])
    for seed, scene in scenes.items():
        assert len(scene["people"][0]) == 5
        for mode in ["mixed", "pick"]:
            arms = scene[mode]
            assert list(arms)[:2] == ["5AB", "5AC.28"] and set(arms) == set(study.ORDER)
            for name, arm in arms.items():
                row = raw.loc[int(seed), mode == "mixed", name]
                assert len(arm["robots"]) == 3
                if name == "5AC.28":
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


def test_replay_links():
    scenes = js("relay-runs.js")["runs"]
    payload = js("relay-data.js")
    assert payload["events"] == [
        [int(seed), mode, *move]
        for seed, scene in scenes.items()
        for mode in ["mixed", "pick"]
        for move in scene[mode]["5AC.28"]["transfers"]
    ]
    frame = pd.read_csv(study.path("independent"))
    rows = frame[frame.policy == study.candidate.LABEL]
    assert len(payload["events"]) == rows.transfers.sum()
    assert sum(move[6] > 0 for move in payload["events"]) == rows.fulfilled.sum()


def test_regression_samples():
    from experiments import chain_crossing_p5ac as revision

    panel = js("relay-revision.js")
    table = pd.read_csv(study.path("revised"))
    assert panel["rows"] == json.loads(table.to_json(orient="records"))
    assert len(table) == 3 * 6 * 3 * 7
    raw = pd.read_csv(study.path("retest"))
    assert set(raw.seed) == set(revision.SEEDS)
    assert len(raw) == 4800 and not raw.duplicated(["seed", "mixed"]).any()
    for tag, seeds in [
        ("review", study.F),
        ("retest", study.candidate.SEEDS),
        ("combined", revision.SEEDS),
    ]:
        actual = raw[raw.seed.isin(seeds)]
        summary = table[
            (table.cohort == tag)
            & (table.name == "5AC.28R")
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
    from experiments import chain_crossing_p5ac as revision

    rows = pd.read_csv(study.path("independent"))
    failed = rows[rows.policy.eq(study.candidate.LABEL) & rows.burned.gt(0)]
    runs = js("relay-incident.js")["runs"]
    assert set(map(int, runs)) == set(failed.seed)
    for seed in set(failed.seed):
        scene = runs[str(seed)]
        for row in revision.run(seed):
            mode = "mixed" if row["mixed"] else "pick"
            arm = scene[mode]["5AC.28R"]
            assert row["delivered"] == arm["results"]["delivered"]
            assert row["mana_used"] == pytest.approx(arm["results"]["mana_used"])
            assert not row["burned"]
            assert row["returns"] == row["departures"]
            check_transit(scene, arm, SimpleNamespace(**row))


def test_revised_totals_include_every_scenario_once():
    from experiments import chain_crossing_p5ac as revision

    groups = study.data()
    prior = pd.concat(list(groups.values()), ignore_index=True)
    new = pd.read_csv(study.path("retest"))
    raw = study.validation.shared.compare(
        pd.concat([prior, new], ignore_index=True),
        revision.SEEDS,
        order=(*study.ORDER, "5AC.28R"),
        label=revision.LABEL,
    )
    raw.loc[raw.policy == revision.LABEL, "conflicts"] -= raw.loc[
        raw.policy == revision.LABEL, "midpoint_conflicts"
    ]
    expected = study.validation.study.reference.summarize(raw)
    table = pd.read_csv(study.path("revised"))
    full = table[table.cohort == "combined"].drop(columns="cohort").reset_index(drop=True)
    pd.testing.assert_frame_equal(full, expected, check_dtype=False)
    assert raw.groupby(["name", "mixed", "distance"]).size().eq(400).all()


def test_chain_crossing_two_modes():
    from experiments import chain_crossing_p5ac as revision

    for r in revision.run(1163131):
        assert r["burned"] == 0 and r["returns"] == r["departures"]
        assert r["delivered"] == 81
        assert r["fills"] == (3 if r["mixed"] else 0)
