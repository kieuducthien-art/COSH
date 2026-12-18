"""Regression checks for the local-route challenger, separate from live 5AC.4."""

from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest

from experiments import short_p5ac as trial
from src.planners.rl_dqn import short_route


def test_witness_needs_one_complete_path(monkeypatch):
    robot = SimpleNamespace(
        plan_config={"pace5": 4.85},
        grid=None,
        front=SimpleNamespace(field=np.full((4, 4), 5)),
        danger=set(),
    )
    start, end = (0, 0), (1, 1)
    a, b = (0, 1), (1, 0)
    monkeypatch.setattr(short_route, "straight", lambda *_: (0, 0, (a, end)))
    monkeypatch.setattr(short_route, "reverse_path", lambda *_: (b, end))
    assert short_route.witness(robot, start, end, 0)
    robot.danger.add(a)
    assert short_route.witness(robot, start, end, 0)
    robot.front.field[b] = 2
    assert not short_route.witness(robot, start, end, 0)
    robot.front.field[b] = 5
    assert not short_route.witness(robot, start, end, 18)


@pytest.mark.parametrize("when", [0, 1])
def test_substep_checks_people_at_both_times(when):
    mid = (1, 2)
    people = [[], []]
    case = SimpleNamespace(people=people, frame=lambda t: set())
    data = {"robots": [{"frames": [[(1, 1)], [(1, 3)]]}], "sprints": [(1, 0, mid, (1, 3))]}
    assert trial.intermediate_conflicts(case, data) == 0
    people[when].append(mid)
    assert trial.intermediate_conflicts(case, data) == 1


def test_short_summary_reproducible_and_matched():
    data = pd.read_csv(trial.CHECK)
    assert set(trial.STAGES["development"]).isdisjoint(trial.STAGES["regression"])
    assert len(data) == 920 and data.policy.eq(trial.LABEL).all()
    assert data.distance.between(13, 18).all()
    assert data[trial.FAULTS].eq(0).all().all()
    assert data.minimum.min() > 0 and data.reroutes.sum() > 0 and data.fulfilled.sum() > 0
    np.testing.assert_allclose(data.mana_used, data.active_ticks + data.turn_cost + data.boosts)
    np.testing.assert_allclose(data.total, data.delivered + 20 * data.fills - 0.1 * data.mana_used)
    expected = pd.read_csv(trial.SUMMARY, dtype={"gap": str})
    pd.testing.assert_frame_equal(trial.summarize(data), expected, check_dtype=False)
    with pytest.raises(ValueError):
        trial.matched(data.iloc[1:])
    with pytest.raises(ValueError):
        trial.matched(pd.concat([data, data.iloc[:1]]))
    corrupted = data.copy()
    corrupted.loc[0, "distance"] += 1
    with pytest.raises(ValueError):
        trial.matched(corrupted)


def test_short_resimulate():
    df = pd.read_csv(trial.CHECK)
    for seed in (620002, 630068):
        rows = pd.DataFrame(trial.trial(seed))
        keep = [
            *trial.KEY,
            *trial.MEASURES,
            "transfers",
            "fulfilled",
            "reroutes",
            "boosts",
            "minimum",
        ]
        pd.testing.assert_frame_equal(
            rows[keep], df[df.seed == seed][keep].reset_index(drop=True), check_dtype=False
        )


def test_all_old_runs_and_dashboard():
    from experiments import publish_short_p5ac as export
    import json

    data = export.combined()
    assert len(data) == 11600
    new = data[data.policy == trial.LABEL]
    assert len(new) == 2320 and new.minimum.min() > 0
    assert new[trial.FAULTS].eq(0).all().all()
    assert new.transfers.sum() >= new.fulfilled.sum() > 0
    assert (new.recovered > 0).equals(new.fulfilled > 0)
    assert new.recovered.sum() == pd.read_csv(export.EVENTS).delivered.sum()
    assert new.groupby("seed").size().eq(2).all()
    np.testing.assert_allclose(new.mana_used, new.turn_cost + new.active_ticks + new.boosts)
    np.testing.assert_allclose(new.total, new.delivered + 20 * new.fills - new.mana_used * 0.1)
    web, table = export.build(data)
    assert (
        json.loads(export.WEB.read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))
        == web
    )
    pd.testing.assert_frame_equal(
        table, pd.read_csv(export.TOTALS, dtype={"distance": str}), check_dtype=False
    )
    for mode in ("both", "pick", "mixed"):
        assert web["all"]["all"][mode]["n"] == sum(
            web[key]["all"][mode]["n"] for key in ("development", "rest")
        )
        for label in export.ORDER:
            for metric in (
                "delivered",
                "fills",
                "empty_returns",
                "mana_used",
                "burned",
                "zero",
                "total",
            ):
                whole = web["all"]["all"][mode]["rows"][label][metric]
                by_distance = sum(
                    web["all"][str(d)][mode]["rows"][label][metric] for d in range(13, 19)
                )
                assert whole == pytest.approx(by_distance)
