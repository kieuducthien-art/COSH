import json
from pathlib import Path
import numpy as np
import pytest

from experiments.renewal import orchestrator as o
from experiments.renewal.analysis import gate
from experiments.renewal.run import PLAN, PARAMS, s, simulate
from experiments.renewal.policy import residual_transfer, screen, one_loss, choose, HEAD_ONLY
from experiments.renewal.verify import PUBLIC, audit


def threshold_fixture():
    item = dict(
        n=30,
        percent=3.1,
        ci95=[0.01, 0.02],
        p_holm=0.049,
        extra_backlog=0,
        worse_customers=0,
        worse_customers_stress=0,
        worst_savings=1.0,
        stress_sla_delta=0.0,
        worst_sla_delta=0.0,
        worse_sla_pairs=0,
    )
    return (
        {k: item.copy() for k in PLAN["required_controls"]},
        dict(
            n=10,
            syncs=80,
            sites=12,
            worst_savings=1.0,
            errors=0,
            worse_customers=0,
            extra_backlog=0,
            ci95=[0.1, 0.3],
            p=0.04,
            savings=4.0,
            control=100.0,
        ),
        dict(
            episodes=51840,
            min_completed=15000,
            rounds=60,
            violations=0,
            timeouts=0,
            harmful_updates=0,
            max_ms=500.0,
        ),
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("percent", 3.0),
        ("extra_backlog", 1),
        ("worse_customers", 1),
        ("ci95", [0.0, 1.0]),
        ("p_holm", 0.05),
        ("worse_customers_stress", 1),
        ("worst_sla_delta", 0.001),
        ("worse_sla_pairs", 1),
        ("worst_savings", -0.01),
        ("n", 29),
    ],
)
def test_gate_is_strict(field, value):
    comparisons, transfer, q = threshold_fixture()
    assert not gate(comparisons, transfer, q)
    comparisons["time_only"][field] = value
    assert gate(comparisons, transfer, q)


def test_missing_transfer_or_measurement():
    for key, bad in (
        ("sites", 11),
        ("n", 9),
        ("extra_backlog", 1),
        ("syncs", 79),
        ("worst_savings", -0.01),
    ):
        comparisons, t, q = threshold_fixture()
        t[key] = bad
        assert gate(comparisons, t, q)
    for key, bad in (
        ("timeouts", 1),
        ("max_ms", 500.01),
        ("violations", 1),
        ("harmful_updates", 1),
        ("rounds", 59),
    ):
        comparisons, t, q = threshold_fixture()
        q[key] = bad
        assert gate(comparisons, t, q)


def test_feedback_chain_and_stop(monkeypatch, tmp_path):
    history = []

    def fake(directory, cycle, workers, prior):
        history.append(prior)
        ok = cycle < 2
        return dict(
            deploy=False, decision="continue" if ok else "hold", blockers=[] if ok else ["risk"]
        ), np.full((12, 4, 4), cycle + 1.0, float)

    monkeypatch.setattr(o, "stage", fake)
    assert o.train(tmp_path, 6, 1) == "hold" and len(history) == 3
    assert history[0] is None and np.all(history[1] == 1) and np.allclose(history[2], 1.1)
    assert not (tmp_path / "accepted-002.npy").exists()
    assert np.allclose(o.bounded(history[1] * 1.22, history[1] * 2, history[1]), 1.25)


def test_cell_veto_and_intercept():
    local = np.tile(s.BASE, (4, 1))
    pooled = local.copy()
    pooled[:, 0] += 0.1
    support = np.full((4, 5), 30.0)
    np.testing.assert_allclose(residual_transfer(local, pooled, support, 0.25), local, atol=1e-12)
    proposal = local.copy()
    proposal[0, 0] += 2
    hold = np.zeros((4, 5))
    hold[:, 0] = 40.0
    assert one_loss(proposal[0], hold[0]) > one_loss(local[0], hold[0])
    np.testing.assert_equal(screen(local, proposal, hold), local)


def test_queue_window_cannot_see_future():
    rows = np.zeros((17, 9))
    rows[:, 1] = 1
    rows[:, 5] = 120.0
    rows[:, 6] = 500.0
    rows[:, 7] = 80.0
    rows[15, 5] = 60.0
    rows[16, 5] = 1.0
    args = (rows, np.ones(17), 0, 15, 100.0, np.zeros(2), 0.0, np.tile(s.BASE, (4, 1)))
    assert choose(*args, s.FULL, 0.15, 10, 4.0, 4.0) == 15
    assert choose(*args, HEAD_ONLY, 0.15, 10, 4.0, 4.0) == 0


def test_independent_holdout_and_causal_acks():
    data = s.scenario(920503, 2, 10, days=1, sites=3)
    result, log, _, model = simulate(*data, s.FULL, *PARAMS, 1)
    assert np.all(result[:, s.COMPLETIONS] + result[:, s.OPEN] == 3600)
    assert result[1, s.BYTES] == 128 * 12
    assert np.all(log[:, :, 8] <= log[:, :, 5] + 1e-10)
    data[1][1, data[0][1, :, 0] > 43200] *= 2
    _, future, _, updated = simulate(*data, s.FULL, *PARAMS, 1)
    np.testing.assert_array_equal(log[:6], future[:6])
    np.testing.assert_array_equal(model[[0, 2]], updated[[0, 2]])


def test_published_study():
    old = json.loads((Path(s.DOCS) / "design.json").read_bytes())
    assert PLAN["first"] >= old["holdout_first"] + old["holdout_seeds"]
    assert PLAN["seeds"] == old["holdout_seeds"]
    report = audit(PUBLIC)
    assert not report["deploy"] and report["episodes"] == 51840
    assert (report["decision"] == "hold") == bool(report["blockers"])
