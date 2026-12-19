"""5AC.15 timed escape, matched evaluation and replay checks."""

import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from experiments import publish_return_window_p5ac as pub
from experiments import return_window_p5ac as exp
from experiments.short_p5ac import FAULTS, KEY, MEASURES
from src.planners.rl_dqn.return_window import ReturnWindow


def test_checkpoint_and_selected_episode():
    warm = exp.initial()["assignment"]
    old = exp.training.prior.models()["assignment"]
    x = np.random.default_rng(914).normal(size=(18, 252))
    np.testing.assert_allclose(warm.scores(x), old.scores(x[:, :244]))
    assert not warm.online[0][244:].any()
    assert exp.training.models()["assignment"].online[0][244:].any()
    for key, model in exp.training.models().items():
        assert not np.array_equal(model.online[0], exp.initial()[key].online[0])
    history = pub.load("training")
    assert len(history) == history.seed.nunique() == 384
    valid = pub.load("validation")
    assert len(valid) == 288 and exp.training.rank(valid).index[0] == 384


def test_latest_return_uses_best_surviving_route(monkeypatch):
    bot = object.__new__(ReturnWindow)
    start, short, other, exit_cell = (2, 1), (1, 1), (2, 2), (1, 2)
    bot.run = SimpleNamespace(position=start)
    bot.spine = {}
    bot.grid = None
    bot.exit = exit_cell
    bot.home = {start: 2, short: 1, other: 1, exit_cell: 0}
    bot.neighbors = {other}
    monkeypatch.setattr(
        "src.planners.rl_dqn.return_window.graph",
        lambda grid: {start: [short, other], short: [exit_cell], other: [exit_cell]},
    )
    bot.passage_deadline = {short: -1000, other: 7, start: 11}.__getitem__
    assert bot.latest_return(start) == pytest.approx(7 - 0.82)
    bot.spine.clear()
    bot.passage_deadline = {short: -1000, other: -1000, start: 11}.__getitem__
    assert bot.latest_return(start) < 0


def test_pending_cascade_limits_both_neighboring_racks():
    bot = object.__new__(ReturnWindow)
    bot.exit = (0, 119)
    bot.run = SimpleNamespace(tick=0)
    bot.case = SimpleNamespace(frame=lambda t: frozenset(), goods=[(2, 115), (4, 115)])
    bot.cutoffs = {}
    bot.danger = set()
    bot.rack_gap = 6
    bot.plan_config = {"pace15": 4.5}
    bot.front = SimpleNamespace(field={(0, 115): 14, (0, 114): 13, (0, 112): 2})
    assert bot.passage_deadline((0, 115)) == pytest.approx(5 * 3.9)
    assert bot.passage_deadline((0, 114)) == pytest.approx(5 * 3.9 + 4.5)
    assert bot.passage_deadline((0, 112)) < 0


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (912009, False),
        (894086, False),
        (894086, True),
        (893064, True),
        (892095, True),
        (895036, True),
        (895116, True),
        (913022, True),
        (913035, False),
    ],
)
def test_release(seed, mixed):
    c = exp.training.make_case(seed, mixed)
    row, events = exp.audit(c, exp.evaluate(c))
    assert all(row[k] == 0 for k in FAULTS)
    assert row["departures"] == row["returns"] and row["minimum"] > 0
    assert all(e["receiver"] != e["donor"] and e["net"] > 0 for e in events)
    tag = "validation_retest" if seed == 912009 else "fresh" if seed in exp.FRESH else "release"
    d = pub.load(tag)
    ref = d[d.policy == exp.LABEL].set_index(KEY).loc[seed, mixed]
    for k in MEASURES:
        assert row[k] == pytest.approx(ref[k])
    if seed == 912009:
        assert exp.evaluate(c, pilot=True)["metrics"]["burned"] == 1


def test_audit_and_data():
    tables = pub.cohorts()
    for name in ("release", "fresh"):
        frame = tables[name]
        a = frame[frame.policy == exp.LABEL]
        assert not a[FAULTS].any().any()
        assert a.minimum.gt(0).all()
        with pytest.raises(ValueError):
            pub.compare(frame.iloc[1:], a.seed.unique())
        with pytest.raises(ValueError):
            pub.compare(frame.assign(distance=17), a.seed.unique())
    data, summary = pub.build(tables, pub.ORDER, exp.LABEL)
    pd.testing.assert_frame_equal(summary, pub.load("comparison"), check_dtype=False)
    assert data["fresh"]["all"]["seeds"] == list(exp.FRESH)
    pd.testing.assert_frame_equal(
        pub.paired(tables["fresh"], "5AC.15", "5AC.14"), pub.load("paired"), check_dtype=False
    )


def test_replay_agrees_with_every_record():
    rows = pub.load("fresh").set_index(KEY + ["policy"])
    source = (pub.DOC / "return-window-runs.js").read_text(encoding="utf8")
    runs = json.loads(source.removeprefix("const cadenceRuns = ").strip().removesuffix(";"))["runs"]
    assert set(map(int, runs)) == set(exp.FRESH)
    for seed, scene in runs.items():
        for mode in ("pick", "mixed"):
            assert set(scene[mode]) == {"5AB", "5AC.15"}
            for arm, item in scene[mode].items():
                ref = rows.loc[int(seed), mode == "mixed", arm + " Double-DQN"]
                assert item["results"]
                for k, value in item["results"].items():
                    assert value == pytest.approx(ref[k])
