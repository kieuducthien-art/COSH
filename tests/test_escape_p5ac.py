"""The escape controller must remain causal and reconcile both trip and energy ledgers."""

import numpy as np
import pandas as pd
import pytest
from experiments import escape_p5ac as study, publish_escape_p5ac as publication


def test_warm_start_preserves_all_prior_scores():
    old = study.prior.lane.training.models()["assignment"]
    new = study.training.initial()["assignment"]
    x = np.random.default_rng(378).normal(size=(7, 220))
    np.testing.assert_allclose(old.scores(x[:, :208]), new.scores(x))
    trained = study.training.models()["assignment"]
    assert trained.online[0].shape == (220, 64)
    assert np.any(trained.online[0][208:] != 0)
    trace = pd.read_csv(study.training.HISTORY)
    valid = pd.read_csv(study.training.VALID)
    assert len(trace) == 384 and set(valid.episode) == {128, 256, 384}
    assert set(trace.seed).isdisjoint(valid.seed)


def test_deadline_includes_service_and_return(monkeypatch):
    from types import SimpleNamespace
    from src.planners.rl_dqn.escape import GuardedEscape, EscapeVehicle
    import src.planners.rl_dqn.escape as module

    monkeypatch.setattr(module, "straight", lambda *args: (0, None, [(0, 1)] * 6))
    monkeypatch.setattr(EscapeVehicle, "margin", lambda *args: 12)
    face = (8, 111)
    r = object.__new__(GuardedEscape)
    r.__dict__.update(
        run=SimpleNamespace(position=(8, 117), tick=36),
        heading=None,
        grid=None,
        origin=(9, 110),
        home={face: 16},
        refresh=lambda: None,
    )
    # The approach needs 4 ticks and the return needs 11.
    assert r.margin(face, 2) == 12
    assert r.margin(face, 3) < 2


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (851025, True),
        (840116, True),
        (840150, True),
        (740199, False),
        (830191, True),
        (630039, True),
        (710059, True),
        (770075, False),
        (770138, True),
        (770175, True),
        (780125, True),
        (760141, False),
        (760169, False),
        (830096, True),
    ],
)
def test_replay_hazard_and_charging(seed, mixed):
    c = study.training.make_case(seed, mixed)
    data = study.evaluate(c)
    row, moves = study.prior.base.audit(c, data)
    assert not any(row[k] for k in study.FAULTS)
    assert row["departures"] == row["returns"]
    assert row["mana_used"] == row["active_ticks"] + row["turn_cost"] + row["boosts"]
    assert row["minimum"] > 0 and all(m["net"] > 0 for m in moves)
    if seed in study.MATCHED or seed in study.GUARDS:
        old = pd.read_csv(study.CHECK).set_index(["seed", "mixed"]).loc[seed, mixed]
        for key in study.MEASURES:
            assert row[key] == pytest.approx(old[key])


def test_published_matches_and_safety():
    data = publication.cohorts()
    report, table = publication.build(data)
    pd.testing.assert_frame_equal(table, pd.read_csv(publication.SUMMARY), check_dtype=False)
    current = report["combined"]["all"]["both"]
    assert current["n"] == 5120
    assert report["all"]["all"]["both"]["n"] == 5520
    assert report["fresh"]["all"]["both"]["rows"]["5AC.10"]["burned"] == 2
    pd.testing.assert_frame_equal(
        publication.checks.paired(data["fresh"], "5AC.10", "5AC.9"),
        pd.read_csv(publication.INTERVALS),
        check_dtype=False,
    )
    assert report["retest"]["all"]["both"]["rows"]["5AC.10"]["burned"] == 0
    assert not current["conflicts"]
    assert current["rows"]["5AC.10"]["zero"] == current["rows"]["5AC.10"]["burned"] == 0
    assert current["fulfilled"] <= current["transfers"]
    assert current["recovered"] <= current["rows"]["5AC.10"]["delivered"]
    assert report["pilot"]["all"]["both"]["rows"]["5AC.10"]["burned"] == 8
