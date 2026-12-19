"""Audit checkpoints, paired benchmark rows, trace controls and failure repairs."""

import json
import numpy as np
import pandas as pd
import pytest

from experiments import side_aisle_p5ac as exp
from experiments import publish_passage_p5ac as publish
from experiments.short_p5ac import KEY, MEASURES, FAULTS
from experiments.crossing_p5ac import audit


def test_checkpoint_validation_and_features():
    net = exp.training
    start = net.initial()
    old = net.prior.models()["assignment"]
    x = np.random.default_rng(7).normal(size=(10, 244))
    np.testing.assert_allclose(old.scores(x[:, :232]), start["assignment"].scores(x))
    for name, learnt in net.models().items():
        assert not np.array_equal(learnt.online[0], start[name].online[0])
    assert np.any(net.models()["assignment"].online[0][232:] != 0)
    valid = publish.load("validation")
    history = publish.load("training")
    assert len(history) == 384 and history.seed.nunique() == 384
    assert not set(history.seed).intersection(valid.seed)
    assert len(valid) == 288 and set(valid.episode) == {128, 256, 384}
    assert net.rank(valid).index[0] == 256
    assert set(history[history.burned > 0].seed) == {901175, 901327}


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (892009, True),
        (893029, True),
        (893064, True),
        (894031, False),
        (894108, True),
        (820029, False),
        (820193, False),
        (820200, True),
        (903034, False),
        (903034, True),
    ],
)
def test_repaired_routes(seed, mixed):
    case = exp.training.make_case(seed, mixed)
    result = exp.evaluate(case)
    row, events = audit(case, result)
    assert all(not row[k] for k in FAULTS)
    assert row["departures"] == row["returns"] and row["minimum"] > 0
    assert row["mana_used"] == row["active_ticks"] + row["turn_cost"] + row["boosts"]
    assert all(e["net"] > 0 and e["receiver"] != e["donor"] for e in events)
    target = publish.load("fresh" if seed in exp.FRESH else "repair")
    prior = target[target.policy == exp.LABEL].set_index(KEY).loc[seed, mixed]
    for k in MEASURES:
        assert row[k] == pytest.approx(prior[k])
    if seed in exp.trial.REVIEW:
        old = exp.evaluate(case, repair=False)["metrics"]
        assert old["burned"] == (2 if seed == 892009 else 1)
    if seed == 820200:
        assert exp.evaluate(case, bay=False)["metrics"]["burned"] == 1


def test_full_cohorts_and_intervals():
    data = publish.cohorts()
    for key in ("repair", "fresh"):
        part = data[key].query("policy==@exp.LABEL")
        assert not part[FAULTS].any().any()
        assert part.minimum.gt(0).all()
        assert part.departures.eq(part.returns).all()
    assert set(data["fresh"].seed).isdisjoint(data["repair"].seed)
    assert data["known"].query("policy==@exp.LABEL").burned.sum() == 6
    assert len(data["fresh"]) == 1200 and len(data["repair"]) == 7200
    for broken in (data["fresh"].iloc[1:], data["fresh"].assign(distance=15)):
        with pytest.raises(ValueError):
            publish.compare(broken, exp.FRESH)
    report, table = publish.build(data, publish.ORDER, exp.LABEL)
    assert report["fresh"]["all"]["seeds"] == list(exp.FRESH)
    pd.testing.assert_frame_equal(table, publish.load("summary"), check_dtype=False)
    pd.testing.assert_frame_equal(
        publish.paired(data["fresh"], "5AC.14", "5AC.13"),
        publish.load("intervals"),
        check_dtype=False,
    )


def test_all_player_results():
    fresh = publish.load("fresh").set_index(["seed", "mixed", "policy"])
    for tag, seeds in (("runs", exp.FRESH), ("incident", (892009, 893029, 893064, 894031, 894108))):
        s = (publish.DOC / f"passage-{tag}.js").read_text(encoding="utf8")
        runs = json.loads(s.removeprefix("const cadenceRuns = ").strip().removesuffix(";"))["runs"]
        assert set(map(int, runs)) == set(seeds)
        before, after = [publish.load(k).set_index(KEY) for k in ("known", "repair")]
        for seed, item in runs.items():
            for mode in ("pick", "mixed"):
                assert len(item[mode]) == 2
                for arm, trace in item[mode].items():
                    key = (int(seed), mode == "mixed")
                    if tag == "runs":
                        ref = fresh.loc[(*key, arm + " Double-DQN")]
                    else:
                        ref = (before if arm.endswith("-pilot") else after).loc[key]
                    assert trace["results"]
                    for metric, value in trace["results"].items():
                        assert ref[metric] == pytest.approx(value)


def test_independent_gap_and_idle_dock_analysis():
    frame = publish.load("fresh")
    grouped = frame[frame.distance.ge(16)].groupby("policy").delivered.sum()
    assert grouped["5O Double-DQN"] - grouped[exp.LABEL] == 1609
    mixed = frame[frame.mixed]
    selected = mixed[mixed.policy == exp.LABEL]
    idle = selected[selected.departures.eq(0)].seed
    assert len(idle) == 6
    paired = mixed.pivot(index="seed", columns="policy", values="fills")
    delta = paired[exp.LABEL] - paired["5S Double-DQN"]
    assert delta.loc[idle].sum() == -13 and delta.drop(idle).sum() == 8
