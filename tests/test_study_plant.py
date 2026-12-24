import numpy as np
from experiments.study.plant import (
    scenario,
    run_panel,
    FULL,
    LOCAL,
    NO_INTERRUPT,
    INVALID,
    DEADLINE,
    INTERRUPTS,
    BYTES,
    OPEN,
    FEE,
    NOT_DUE,
    ONTIME,
    ORDERS,
    settle,
    KEYS,
    ADAPT,
)
from experiments.study.runner import check_panel, digest


def test_unexpired_and_cancelled_inventory():
    x = np.zeros(len(KEYS))
    orders = np.array(
        [
            [1.0, 3.0, 0.0, 1.0, 1.0, 10.0, 101.0, 80.0, 1.0],
            [2.0, 2.0, 0.0, 1.0, 0.0, 10.0, 99.0, 120.0, 1.0],
        ]
    )
    settle(orders, np.zeros((2, 3)), x, 0, 100.0)
    assert x[OPEN] == 5 and x[FEE] == 120 and x[NOT_DUE] == 1
    assert x[ORDERS] == 1 and x[ONTIME] == 0


def test_held_out_client_clock_and_delayed_ack():
    x = scenario(299997, 3, 10, days=1, sites=3)
    # Force events during active service including one that spills across the shift.
    x[4][0, 0, :] = 28799.0
    x[4][0, 1, :] = 28801.0
    original = digest(x)
    results, curve, h, weights = run_panel(*x, FULL, 0)
    check_panel(results, h, 3600)
    assert np.all(results[:, ADAPT] == 12) and results[0, BYTES] == 128 * 12
    assert results[1, BYTES] == 288 * 12
    assert np.array_equal(results[:, INTERRUPTS], np.count_nonzero(x[4], axis=(1, 2)))
    assert np.all(np.diff(curve[:, :, 1], axis=0) >= 0)
    assert np.all(curve[0, :, 1] <= np.array([z[z[:, 0] < 7200, 1].sum() for z in x[0]]))
    assert np.all((curve[:, :, 6] <= curve[:, :, 5]) | (curve[:, :, 7] == 1))
    assert np.isfinite(weights).all() and digest(x) == original
    for method in (LOCAL, NO_INTERRUPT):
        y, _, times, _ = run_panel(*x, method)
        assert np.all(y[:, [DEADLINE, INVALID]] == 0)
        assert np.array_equal(y[:, INTERRUPTS], results[:, INTERRUPTS])
        check_panel(y, times, 3600)
    # Changing future service cannot affect any forecast at an earlier boundary.
    x[1][:, :, :][x[0][:, :, 0] > 43200.0] *= 1.5
    _, other, _, _ = run_panel(*x, FULL, 0)
    np.testing.assert_allclose(other[:6], curve[:6])


def test_out_of_group_training_isolation():
    x = scenario(299998, 1, 10, days=1, sites=3)
    _, _, _, w = run_panel(*x, FULL, 1)
    x[1][1] *= 1.15
    _, _, _, other = run_panel(*x, FULL, 1)
    np.testing.assert_allclose(other[[0, 2]], w[[0, 2]])
    assert not np.allclose(other[1], w[1])
