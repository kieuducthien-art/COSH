"""Counterfactual limits, residual features and replay integrity for 5AC.17."""

import json
from itertools import product

import numpy as np
import pandas as pd
import pytest

from experiments import dispatch_ceiling_p5ac as bound
from experiments import publish_tour_p5ac as pub
from experiments import select_tour_p5ac as gate
from experiments import tour_p5ac as exp
from experiments.short_p5ac import FAULTS, KEY, MEASURES


def test_cost_inputs_and_training():
    old = exp.previous.training.models()["assignment"]
    warm = exp.initial()["assignment"]
    x = np.random.default_rng(51).normal(size=(10, 260))
    np.testing.assert_allclose(old.scores(x[:, :252]), warm.scores(x))
    assert not warm.online[0][252:].any()
    assert exp.training.models()["assignment"].online[0][252:].any()
    for head, net in exp.training.models().items():
        assert not np.array_equal(net.online[0], exp.initial()[head].online[0])
    train = pub.load("training")
    assert train.seed.nunique() == len(train) == 384
    valid = pub.load("validation")
    assert valid.groupby("episode").size().to_dict() == {128: 96, 256: 96, 384: 96}
    best = exp.training.rank(valid).index[0]
    assert best == 384
    assert set(train.seed).isdisjoint(valid.seed)
    assert not (set(train.seed) | set(valid.seed)) & (set(exp.KNOWN) | set(exp.FRESH))


def test_bound_is_optimistic_even_with_competing_constraints():
    def row(value, mana, fill=0, empty=0, burn=0):
        return {
            **dict.fromkeys(bound.CONDITIONS + FAULTS, 0),
            "delivered": value,
            "mana_used": mana,
            "fills": fill,
            "empty_returns": empty,
            "burned": burn,
        }

    def table(a, b):
        return pd.DataFrame([a, b]).assign(seed=10, mixed=[False, True])

    controls = {
        "5O": table(row(30, 8), row(30, 7)),
        "5S": table(row(0, 4), row(0, 5, 1)),
        "5AB": table(row(5, 6.5, 0, 1), row(6, 6)),
    }
    choices = {
        "a": table(row(26, 8), row(24, 6, 2)),
        "b": table(row(16, 5), row(12, 4, 2)),
        "c": table(row(500, 2, burn=1), row(600, 2, 1, 1)),
    }
    result = bound.ceiling(controls, choices)
    valid = []
    for a, b in product(choices.values(), repeat=2):
        plan = a.iloc[0] + b.iloc[1]
        if not plan.burned and plan.mana_used <= 12 and plan.fills >= 2 and not plan.empty_returns:
            valid.append(plan.delivered)
    assert max(valid) <= result["delivery_cap"] < 61
    assert result["price_mana_used"] > 0
    assert result["shortfall"] == 61 - result["delivery_cap"]
    for wrong in [
        choices["b"].assign(distance=17),
        choices["b"].iloc[:1],
        choices["b"].assign(mana_used=1.2),
    ]:
        with pytest.raises(ValueError):
            bound.ceiling(controls, {"a": choices["a"], "b": wrong})


def test_ceiling_uses_all_480_shifts():
    report = bound.summary()
    pd.testing.assert_frame_equal(report, pub.load("ceiling"), check_dtype=False)
    assert report.shifts.eq(480).all()
    assert report.delivery_cap.is_monotonic_increasing
    assert report.shortfall.iloc[-1] == 701


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (973045, False),
        (973094, False),
        (973089, False),
        (963062, True),
        (893066, True),
        (893067, True),
        (894028, False),
        (894031, True),
        (894031, False),
        (943106, True),
        (943113, True),
    ],
)
def test_known_hazard(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    assert not gate.select(c)
    assert exp.evaluate(c)["metrics"]["burned"] > 0
    row, _ = exp.audit(c, gate.evaluate(c))
    assert not any(row[k] for k in FAULTS)


def test_selector_only_needs_geometry():
    assert gate.allow_tour((7, 109), (0, 119), [(14, 107)])
    for point, goods in [
        ((5, 108), [(14, 107)]),
        ((8, 111), [(14, 107)]),
        ((7, 109), [(14, 115)]),
        ((7, 109), [(2, 105)]),
        ((7, 109), [(10, 107)]),
    ]:
        assert not gate.allow_tour(point, (0, 119), goods)


@pytest.mark.parametrize("tag", ["release", "fresh"])
def test_policy_choices(tag):
    frame = pub.load(tag + "_selected")
    d = frame[frame.policy == exp.LABEL]
    assert not d.duplicated(KEY).any()
    assert (d.departures == d.returns).all()
    assert d.minimum.gt(0).all() and not d[FAULTS].any().any()
    assert len(d) == 2 * len(gate.TEST if tag == "fresh" else gate.RECHECK)
    pub.checked(d, pub.file(tag + "_selected_events"))
    for route in (True, False):
        sample = d[d.tour == route].iloc[0]
        case = exp.training.make_case(int(sample.seed), bool(sample.mixed))
        assert gate.select(case) == route
        row, _ = exp.audit(case, gate.evaluate(case))
        for field in MEASURES:
            assert row[field] == pytest.approx(sample[field])


def test_selector_matches_replay_and_dashboard():
    rows = pub.load("fresh_selected").set_index(KEY + ["policy"])
    source = (pub.DOC / "tour-cost-runs.js").read_text(encoding="utf8")
    runs = json.loads(source.removeprefix("const cadenceRuns = ").strip().removesuffix(";"))["runs"]
    assert set(map(int, runs)) == set(gate.TEST)
    for seed, scene in runs.items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == set(pub.ORDER)
            for version, item in scene[mode].items():
                row = rows.loc[int(seed), mode == "mixed", version + " Double-DQN"]
                for k, value in item["results"].items():
                    assert value == pytest.approx(row[k])
    frames = pub.cohorts()
    decisions = pub.load("selection").set_index("seed").tour.to_dict()
    assert len(decisions) == len(gate.TEST) + len(gate.RECHECK)

    for tag in ("release", "fresh"):
        frame = pub.load(tag + "_selected")
        actual = frame[frame.policy == exp.LABEL]
        assert actual.seed.map(decisions).eq(actual.tour).all()
        if tag == "release":
            expected = pub.select_rows(pd.concat([frames["known"], frames["raw"]]), decisions)
            guard = pub.load("guard")
            assert set(guard.seed) == set(gate.candidates())
            expected = pd.concat(
                [expected[expected.mixed | ~expected.seed.isin(guard.seed)], guard]
            )
        else:
            fresh = pub.load("test")
            expected = fresh[fresh.policy == exp.LABEL]
        pd.testing.assert_frame_equal(
            actual.set_index(KEY)[MEASURES].sort_index(),
            expected.set_index(KEY)[MEASURES].sort_index(),
            check_dtype=False,
        )
        frames[tag] = frame
    stats, summary = pub.build(frames, pub.ORDER, exp.LABEL)
    data = (pub.DOC / "tour-cost-data.js").read_text(encoding="utf8")
    assert json.loads(data.removeprefix("const tourCostData = ").strip().removesuffix(";")) == stats
    pd.testing.assert_frame_equal(summary, pub.load("comparison"), check_dtype=False)


def test_stranded_fractional_charge_is_terminal():
    from experiments.controls_p5ac import old

    case = exp.training.make_case(983011, True)
    result = old.evaluate(case)["metrics"]
    assert result["minimum"] == 0.5
    assert result["depleted"] == 1
    assert result["zero"] == 0
