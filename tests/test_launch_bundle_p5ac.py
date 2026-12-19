"""5AC.20 training, decision boundaries and published evidence."""

import json
import numpy as np
import pandas as pd
import pytest

from experiments import publish_launch_p5ac as pub
from experiments import train_launch_p5ac as train
from experiments.publish_peer_p5ac import validate
from src.planners.rl_dqn.launch_bundle import second_bid, exposed_crossing, late_crossing


def test_bundle_boundaries():
    args = dict(margin=3, fire=5, risk=0.26, first=20, tail=12, energy=52)
    assert second_bid(17, **args) == pytest.approx(18 + 0.074 * (20 + 0.83 * 12))
    for key, v in [("margin", 2), ("risk", 0.27), ("fire", 4), ("energy", 55), ("tail", 0)]:
        assert second_bid(17, **dict(args, **{key: v})) is None


def test_crossing_deadline():
    assert exposed_crossing((7, 111), (3, 110), 19)
    assert not exposed_crossing((8, 111), (3, 110), 19)
    assert not exposed_crossing((7, 111), (3, 111), 19)
    assert not exposed_crossing((7, 111), (3, 110), 18)
    # 6 + 8 + 1 + 13 - 4 + 3 = 27 ticks vs 27.3 allowed
    assert not late_crossing((7, 111), (0, 119), 6, 12, 1, 19)
    assert late_crossing((7, 111), (0, 119), 7, 12, 1, 19)


def test_learning_and_separation():
    old = train.initial()
    new = train.models()
    assert old["assignment"].online[0].shape == (268, 64)
    assert not old["assignment"].online[0][260:].any()
    assert new["assignment"].online[0][260:].any()
    for name in train.WEIGHTS:
        assert any(not np.array_equal(a, b) for a, b in zip(old[name].online, new[name].online))
    groups = [
        set(pd.read_csv(pub.path(tag)).seed) for tag in ["training", "validation", "focus", "fresh"]
    ]
    assert list(map(len, groups)) == [512, 64, 2160, 120]
    assert len(set.union(*groups)) == sum(map(len, groups))


def test_fractional_tours():
    pytest.importorskip("scipy")
    from experiments.launch_frontier_p5ac import bound

    offers = [(0, True, {("a",): (2, 0, 10), ("b", "a"): (3, 1, 15), ("b",): (1, 1, 0)})]
    assert bound(offers, 10, 1, 1)["relaxed_value"] == pytest.approx(15)
    assert bound(offers, 2, 1, 1)["relaxed_value"] == pytest.approx(7.5)
    with pytest.raises(ValueError):
        bound(offers, 2, 2, 1)


def scenes(tag):
    doc = (pub.DOC / f"launch-{tag}.js").read_text(encoding="utf8")
    return json.loads(doc.split(" = ", 1)[1].strip().removesuffix(";"))["runs"]


def test_incident_pairs():
    traces = scenes("incident")
    assert set(map(int, traces)) == set(pub.INCIDENTS)
    for seed, before in pub.INCIDENTS.items():
        c = pub.trial.base.training.make_case(seed)
        mode = "mixed"
        if seed == 1013067:
            c.incoming = {}
            mode = "pick"
        for name, simulate, count in [
            ("5AC.20-pilot", before, 1),
            ("5AC.20", pub.trial.evaluate, 0),
        ]:
            recorded = traces[str(seed)][mode][name]["results"]
            current = simulate(c)["metrics"]
            for k in ["delivered", "burned", "fills", "mana_used"]:
                assert recorded[k] == current[k]
            assert current["burned"] == count


def test_regression_and_all_fresh_replays():
    known = pd.read_csv(pub.path("focus"))
    assert len(known) == 2 * len(pub.trial.KNOWN)
    assert set(known.seed) == set(pub.trial.KNOWN)
    assert not known.duplicated(["seed", "mixed"]).any()
    validate(known)
    df = pd.read_csv(pub.path("fresh"))
    assert df.groupby("policy").size().to_dict() == dict.fromkeys(df.policy.unique(), 240)
    assert df.groupby("distance").size().to_dict() == dict.fromkeys(range(13, 19), 200)
    validate(df[df.policy == pub.trial.LABEL])
    df["name"] = df.policy.str.split().str[0]
    expected = df.set_index(["seed", "mixed", "name"])
    assert expected.index.is_unique
    runs = scenes("runs")
    assert set(map(int, runs)) == set(pub.FRESH)
    for seed, scene in runs.items():
        assert all(len(group) == 5 for group in scene["people"])
        for mode in ("mixed", "pick"):
            assert set(scene[mode]) == set(pub.ORDER)
            for name, item in scene[mode].items():
                row = expected.loc[int(seed), mode == "mixed", name]
                assert all(v == pytest.approx(row[k]) for k, v in item["results"].items())
