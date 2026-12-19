"""Causal departure features, audit of empty trips and matched 5AC.19 candidates."""

import numpy as np
import pandas as pd
import pytest

from experiments import departures_p5ac as exp
from experiments import label_departures_p5ac as labels
from src.planners.rl_dqn.departure import departure_bid, load_model, predict_empty


def test_true_departure_after_wait():
    dock = (0, 119)
    slot = (3, 115, 1)

    def frame(p, mode):
        return [p, mode, 0, 0, 0, slot]

    sample = {
        "frames": [
            frame(dock, "go"),
            frame(dock, "yield"),
            frame((0, 118), "go"),
            frame((0, 118), "fill"),
            frame(None, "queue"),
        ],
        "events": [[3, "fill", slot, 20]],
    }

    def read():
        return list(labels.departures(sample, 1, dock, {(0, 1, slot): {"t": 0}}))

    assert read() == [dict(t=0, empty=0)]
    sample["events"] = []
    assert read() == [dict(t=0, empty=1)]
    sample["frames"] = sample["frames"][:2] + [frame(None, "queue")]
    assert read() == []


def test_replayed_dock_yield():
    observed = labels.collect(892002)
    mixed = [row for row in observed if row["mixed"]]
    assert len(mixed) == 3 and not any(row["empty"] for row in mixed)


def test_audit_features_and_brier():
    model = load_model()
    d = pd.read_csv(labels.OUT)
    labels.audit_labels(d)
    with pytest.raises(ValueError):
        labels.audit_labels(d.iloc[1:])
    assert set(model["columns"]) == set(d) - {"seed", "mixed", "empty"}
    assert set(labels.TRAIN).isdisjoint(labels.VALID)
    assert set(d.seed).isdisjoint(exp.previous.DEV)
    assert set(d.seed).isdisjoint(exp.previous.FRESH)
    v = d[d.seed.isin(labels.VALID)]
    scores = [predict_empty(model, row) for row in v.to_dict("records")]
    assert all(0 <= p <= 1 for p in scores)
    result = (
        pd.read_csv(labels.OUT.with_name("p5ac_departure_fit.csv"))
        .set_index("split")
        .loc["validation"]
    )
    assert len(v) == result.trips
    assert np.mean((scores - v["empty"]) ** 2) == pytest.approx(result.brier)
    assert result.brier < result.constant_brier


def test_risk_and_extra_job_thresholds():
    args = dict(
        fill=False,
        mixed=False,
        energy=32,
        tick=2,
        margin=6,
        value=34,
        tail_value=32,
        detour=3,
        distance=17,
        widened=True,
        economical=False,
    )
    assert departure_bid(-1, 0.05, **args) > 0
    assert departure_bid(41, 0.7, **args) < 0
    for key, value in [
        ("margin", 1),
        ("distance", 12),
        ("detour", 48),
        ("tick", 15),
        ("tail_value", 0),
    ]:
        assert departure_bid(-1, 0.05, **{**args, key: value}) == -1
    assert departure_bid(41, 0.5, **dict(args, fill=True, mixed=True)) < 0
    assert departure_bid(41, 0.5, **dict(args, fill=False, mixed=True)) == 41


def test_dev_replays():
    d = pd.read_csv(exp.previous.OUT / "p5ac_departure_dev.csv")
    assert not d.duplicated(["seed", "mixed", "policy"]).any()
    assert set(d.seed) == set(exp.previous.DEV)
    assert set(d.policy) == set(exp.OPTIONS)
    assert len(d) == 2 * len(exp.OPTIONS) * len(exp.previous.DEV)
    for seed in (820004, 820152):
        for row in exp.simulate(seed, list(exp.OPTIONS)):
            current = d[
                (d.seed == seed) & (d.mixed == row["mixed"]) & (d.policy == row["policy"])
            ].iloc[0]
            for metric in exp.previous.MEASURES + exp.previous.FAULTS + ["depleted"]:
                assert row[metric] == current[metric]


def test_gate_replays_northern_fire():
    from experiments import check_departures_p5ac as gate

    assert gate.tight_corner((6, 111), (0, 119))
    assert not gate.tight_corner((6, 110), (0, 119))
    assert not gate.tight_corner((7, 111), (0, 119))
    c = exp.previous.training.make_case(933067)
    unsafe = exp.evaluate(c, "screen")
    assert unsafe["robots"][2]["frames"][25][1] == "burn"
    screened = gate.evaluate(c)
    assert not screened["metrics"]["burned"]
    assert screened["metrics"]["returns"] == 3
    assert screened["metrics"]["fills"] == 2


def test_regression_and_all_fresh_replays():
    import json
    from experiments import publish_departures_p5ac as pub
    from experiments.publish_peer_p5ac import validate

    known = pd.read_csv(pub.path("selected"))
    assert len(known) == 2 * len(pub.trial.KNOWN)
    assert set(known.seed) == set(pub.trial.KNOWN)
    assert not known.duplicated(["seed", "mixed"]).any()
    validate(known)
    assert set(known.seed).isdisjoint(pub.FRESH)
    df = pd.read_csv(pub.path("fresh"))
    assert df.groupby("policy").size().to_dict() == dict.fromkeys(df.policy.unique(), 240)
    assert df.groupby("distance").size().to_dict() == dict.fromkeys(range(13, 19), 200)
    validate(df[df.policy == pub.trial.LABEL])
    df["name"] = df.policy.str.split().str[0]
    expected = df.set_index(["seed", "mixed", "name"])
    doc = (pub.DOC / "departure-runs.js").read_text(encoding="utf8")
    runs = json.loads(doc.split(" = ", 1)[1].strip().removesuffix(";"))["runs"]
    assert set(map(int, runs)) == set(pub.FRESH)
    for seed, scene in runs.items():
        assert all(len(group) == 5 for group in scene["people"])
        for mode in ("mixed", "pick"):
            assert set(scene[mode]) == set(pub.ORDER)
            for name, item in scene[mode].items():
                row = expected.loc[int(seed), mode == "mixed", name]
                assert all(v == pytest.approx(row[k]) for k, v in item["results"].items())
            if mode == "pick":
                assert scene[mode]["5AC.18"] == scene[mode]["5AC.19"]
