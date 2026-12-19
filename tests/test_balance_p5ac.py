"""Check weight transfer, the risk gate, route regression and published data."""

from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from experiments import release_balance_p5ac as study, publish_balance_p5ac as publish
from experiments.short_p5ac import FAULTS, MEASURES
from experiments.crossing_p5ac import audit


def test_warm_start_and_training():
    trainer = study.review.training
    previous = trainer.prior.prior.training.models()["assignment"]
    init = trainer.initial()["assignment"]
    x = np.random.default_rng(19).normal(size=(6, 232))
    np.testing.assert_allclose(previous.scores(x[:, :220]), init.scores(x))
    for name, net in trainer.models().items():
        assert not np.array_equal(net.online[0], trainer.initial()[name].online[0])
    assert np.any(trainer.models()["assignment"].online[0][220:] != 0)
    history, valid = map(pd.read_csv, (trainer.HISTORY, trainer.VALID))
    assert len(history) == 384 and set(history.seed).isdisjoint(valid.seed)
    assert len(valid) == 288 and trainer.rank(valid).index[0] == 384
    assert set(valid[valid.burned > 0].seed) == {881009}


@pytest.mark.parametrize("slot,expected", [((3, 111), True), ((4, 111), False), ((5, 111), True)])
def test_initial_alarm_only(slot, expected):
    def alarm(tick):
        assert tick == 0
        return {(10, 110)}

    case = SimpleNamespace(goods=[slot], frame=alarm)
    assert study.protected(case) == expected


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (890096, False),
        (750182, False),
        (881009, True),
        (881009, False),
        (840008, True),
        (830172, True),
        (820113, True),
        (820358, False),
        (820193, False),
        (760171, False),
        (810010, False),
        (870115, False),
        (700021, True),
        (820029, False),
    ],
)
def test_return_around_volatile_shelves(seed, mixed):
    c = study.review.training.make_case(seed, mixed)
    row, moves = audit(c, study.evaluate(c))
    assert row["policy"] == study.LABEL
    assert not any(row[k] for k in FAULTS)
    assert row["departures"] == row["returns"]
    assert row["mana_used"] == row["active_ticks"] + row["turn_cost"] + row["boosts"]
    assert row["minimum"] > 0
    assert all(m["net"] > 0 for m in moves)
    if seed in study.pilot.ALL:
        expected = pd.read_csv(study.CHECK).set_index(["seed", "mixed"]).loc[seed, mixed]
        for k in MEASURES:
            assert row[k] == pytest.approx(expected[k])
        assert study.use_prior(c) == expected.fallback


def test_reproduce_rejected_pilot():
    c = study.review.training.make_case(840008, True)
    assert study.pilot.evaluate(c)["metrics"]["burned"] == 1
    assert study.review.evaluate(c)["metrics"]["burned"] == 0


def test_complete_pairing_and_counts():
    data = publish.cohorts()
    report, table = publish.reports(data)
    pd.testing.assert_frame_equal(table, pd.read_csv(publish.SUMMARY), check_dtype=False)
    assert report["all"]["all"]["both"]["n"] == 5920
    assert report["retest"]["all"]["both"]["n"] == 400
    for key in ("fresh", "recheck", "confirm"):
        assert report[key]["all"]["both"]["n"] == 240
        assert all(report[key][str(i)]["both"]["n"] == 40 for i in range(13, 19))
    assert report["fresh"]["all"]["both"]["rows"]["5AC.12"]["burned"] == 1
    assert "untrained" in report["retest"]["all"]["both"]
    assert report["all"]["all"]["both"]["rows"]["5AC.12"]["burned"] == 0
    assert pd.read_csv(study.pilot.CHECK).burned.sum() == 30
    pd.testing.assert_frame_equal(
        publish.paired(data["all"], "5AC.12", "5AC.11"),
        pd.read_csv(publish.INTERVALS),
        check_dtype=False,
    )


def test_edge_replay_preserves_both_versions():
    from experiments.external_balance_p5ac import trial

    before = trial(890096, original=True)[0][-1]
    after = trial(890096)[0][-1]
    assert (before["burned"], before["delivered"], before["mana_used"]) == (1, 22, 57.5)
    assert (after["burned"], after["delivered"], after["mana_used"]) == (0, 37, 40)
