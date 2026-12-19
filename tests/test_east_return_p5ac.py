"""5AC.16 east-aisle selection, incident regression and release audit."""

import json

import pandas as pd
import pytest

from experiments import east_return_p5ac as exp
from experiments import publish_east_return_p5ac as pub
from experiments.short_p5ac import FAULTS, KEY, MEASURES


@pytest.mark.parametrize(
    "y,east,gap,compact,expected",
    [
        (6, 9, 5, False, True),
        (6, 8, 8, False, False),
        (5, 11, 7, False, True),
        (5, 11, 6, False, False),
        (5, 10, 7, False, False),
        (6, 11, 7, True, False),
    ],
)
def test_gate(y, east, gap, compact, expected):
    assert exp.use_east((y, 119 - east), (0, 119), gap, compact) == expected


@pytest.mark.parametrize(
    "seed,mixed", [(892071, True), (894031, False), (894108, True), (894108, False)]
)
def test_failed_pilot_and_gate(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    assert exp.evaluate(c, pilot=True)["metrics"]["burned"] == 1
    row = exp.audit(c, exp.evaluate(c))[0]
    assert all(row[k] == 0 for k in FAULTS)
    ref = exp.audit(c, exp.previous.evaluate(c))[0]
    original = exp.audit(c, exp.evaluate(c, original=True))[0]
    assert all(original[k] == ref[k] for k in MEASURES)


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (820122, False),
        (820212, False),
        (820152, True),
        (820193, False),
        (923000, True),
        (923040, False),
        (923119, True),
        (923022, True),
        (894013, True),
        (963004, True),
        (963105, False),
    ],
)
def test_release(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    row, events = exp.audit(c, exp.evaluate(c))
    assert all(row[k] == 0 for k in FAULTS)
    assert row["returns"] == row["departures"] and row["minimum"] > 0
    assert all(e["receiver"] != e["donor"] and e["net"] > 0 for e in events)
    d = pub.load("fresh" if seed in exp.FRESH else "release")
    ref = d[d.policy == exp.LABEL].set_index(KEY).loc[seed, mixed]
    for k in MEASURES:
        assert row[k] == pytest.approx(ref[k])


def test_narrow_aisle_reassignment():
    case = exp.training.make_case(923022, True)
    assert exp.evaluate(case, original=True)["metrics"]["burned"] == 1
    assert exp.evaluate(case)["metrics"]["burned"] == 0
    for seed in (820152, 894013):
        case = exp.training.make_case(seed, True)
        assert exp.evaluate(case, broad=True)["metrics"]["burned"] == 1
        assert exp.evaluate(case)["metrics"]["burned"] == 0


@pytest.mark.parametrize("seed,mixed", [(943009, True), (943033, False), (943083, True)])
def test_crossing_before_accepting(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    assert exp.evaluate(c, limited=True)["metrics"]["burned"] == 1
    fixed = exp.audit(c, exp.evaluate(c))[0]
    assert not any(fixed[k] for k in FAULTS)
    assert fixed["departures"] == fixed["returns"]


@pytest.mark.parametrize("seed,mixed", [(933094, False), (953069, True)])
def test_replacement_order(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    for screen in ("strict", "flex"):
        assert exp.evaluate(c, screen=screen)["metrics"]["burned"] == 1
    safe = exp.audit(c, exp.evaluate(c))[0]
    assert not any(safe[k] for k in FAULTS)
    assert safe["returns"] == safe["departures"]


def test_audit_and_data():
    tables = pub.cohorts()
    for name in ("release", "fresh"):
        frame = tables[name]
        a = frame[frame.policy == exp.LABEL]
        assert not a[FAULTS].any().any()
        assert a.minimum.gt(0).all()
        for field in ("robots", "width", "boosts", "turn_cost", "returns", "recovered"):
            corrupt = frame.copy()
            corrupt.loc[corrupt.policy == exp.LABEL, field] += 1000
            with pytest.raises(ValueError):
                pub.compare(corrupt, a.seed.unique())
        with pytest.raises(ValueError):
            pub.compare(frame.iloc[1:], a.seed.unique())
        with pytest.raises(ValueError):
            pub.compare(frame.assign(distance=17), a.seed.unique())
    data, summary = pub.build(tables, pub.ORDER, exp.LABEL)
    pd.testing.assert_frame_equal(summary, pub.load("comparison"), check_dtype=False)
    assert data["fresh"]["all"]["seeds"] == list(exp.FRESH)
    artifact = (pub.DOC / "east-return-data.js").read_text(encoding="utf8")
    assert (
        json.loads(artifact.removeprefix("const eastReturnData = ").strip().removesuffix(";"))
        == data
    )
    assert len(exp.GROUPS["release"]) == 1440
    assert len(tables["matched"]) == 960 * 2 * len(pub.ORDER)
    pd.testing.assert_frame_equal(
        pub.paired(tables["fresh"], "5AC.16", "5AC.15"), pub.load("paired"), check_dtype=False
    )


def test_replay_agrees_with_every_record():
    rows = pub.load("fresh").set_index(KEY + ["policy"])
    source = (pub.DOC / "east-return-runs.js").read_text(encoding="utf8")
    runs = json.loads(source.removeprefix("const cadenceRuns = ").strip().removesuffix(";"))["runs"]
    assert set(map(int, runs)) == set(exp.FRESH)
    for seed, scene in runs.items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == {"5AB", "5AC.16"}
            for arm, item in scene[mode].items():
                ref = rows.loc[int(seed), mode == "mixed", arm + " Double-DQN"]
                assert item["results"]
                for k, value in item["results"].items():
                    assert value == pytest.approx(ref[k])
