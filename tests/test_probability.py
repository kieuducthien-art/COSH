"""Invariant checks for prospective inference and 5Y matched trials."""

from types import SimpleNamespace
import json
import numpy as np
import pandas as pd
import pytest
from experiments.fit_p5y import TRAIN, VALID as FIT_VALID, OBS, BOARD, fit, samples
from experiments.run_p5y import (
    ROOT,
    KEY,
    DEV,
    HOLDOUT,
    STRESS,
    REPLAY,
    RESULTS,
    REGRESSION,
    ORDERS,
    CHECK,
    CONTROL,
    AUDIT,
    POLICY,
    POLICIES,
    HP,
    VALID,
    initial,
    make_case,
    evaluate,
    audit_orders,
    calibration,
    ranking,
    verify,
    paired_effects,
)
from experiments.train_p5y import models, HISTORY
from experiments.tune_p5y import TUNING, variants
from src.planners.rl_dqn.completion import FIELDS, predict, weights
from src.planners.rl_dqn.probability import ProbabilityVehicle, support
from src.planners.rl_dqn.bundles import Bundle


def test_team_lookahead():
    jobs = [SimpleNamespace(slot=i, face=(0, 10 * i)) for i in range(1, 4)]
    plans = {1: Bundle((2,)), 2: Bundle(), 3: Bundle()}
    values = [3, 4, 5]
    assert support(jobs, values, plans, 1, 3).tolist() == [0, 0, 0]
    assert support(jobs, values, plans, 2, 3).tolist() == [5, 5, 4]
    assert support(jobs, values, plans, 3, 3).tolist() == [6, 5, 4]
    plans[1] = Bundle()
    assert support(jobs, values, plans, 3, 3).tolist() == [9, 8, 7]


def test_model_reproducible_and_held_back():
    df = pd.read_csv(OBS)
    assert len(df) == 1609 and set(df.seed) <= set(TRAIN) | set(FIT_VALID)
    assert set(df.done) == {0, 1} and len(FIELDS) == 18
    assert not df.duplicated(["seed", "mixed", "robot", "at"]).any()
    fitted, board = fit(df)
    for name, array in weights().items():
        np.testing.assert_allclose(fitted[name], array, atol=1e-8)
    pd.testing.assert_frame_equal(board, pd.read_csv(BOARD), check_dtype=False)
    assert board.brier.min() < board.constant.min()
    assert np.isfinite(predict(df[list(FIELDS)])).all()
    records = pd.DataFrame(samples(TRAIN[0]))
    pd.testing.assert_frame_equal(
        records, df[df.seed == TRAIN[0]].reset_index(drop=True), check_dtype=False
    )


def test_input_separation_and_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    split = list(map(set, [TRAIN, FIT_VALID, history.seed, valid.seed, DEV, HOLDOUT, STRESS]))
    assert sum(map(len, split)) == len(set.union(*split))
    assert ranking(valid).index[0] == 64 and len(history) == HP["episodes"]
    assert set(tune.seed) == set(DEV) and not tune.duplicated(KEY).any()
    assert len(tune) == len(DEV) * 2 * len(variants(True))
    for name, net in initial().items():
        assert not np.array_equal(net.online[0], models()[name].online[0])
    assert models()["assignment"].online[0].shape == (156, 64)
    assert np.any(models()["assignment"].online[0][148:])
    assert not np.any(initial()["assignment"].online[0][148:])


def test_no_future_fire(monkeypatch):
    c = make_case(390007, True)
    orig = ProbabilityVehicle.actions
    frame = c.frame
    calls = []

    def legal(self, *args, **kwargs):
        def checked(t):
            assert t <= self.tick
            calls.append(t)
            return frame(t)

        with monkeypatch.context() as patch:
            patch.setattr(c, "frame", checked)
            return orig(self, *args, **kwargs)

    monkeypatch.setattr(ProbabilityVehicle, "actions", legal)
    evaluate(c)
    assert calls


@pytest.mark.parametrize("file,seeds", [(REGRESSION, STRESS), (RESULTS, DEV), (CHECK, HOLDOUT)])
def test_safety_and_consistency(file, seeds):
    frame = pd.read_csv(file)
    assert len(frame) == 8 * len(seeds) and set(frame.seed) == set(seeds)
    assert set(frame.policy) == POLICIES and not frame.duplicated(KEY).any()
    assert frame.groupby(KEY[:2]).distance.nunique().eq(1).all()
    x = frame[frame.policy == POLICY]
    assert not x[["burned", "depleted", "zero", "unfinished"]].to_numpy().any()
    assert x.minimum.min() >= 22 and x.reroutes.sum() > 0
    assert np.allclose(x.mana_used, x.active_ticks + x.turn_cost)
    assert np.allclose(x.total, x.delivered + 20 * x.fills - 0.1 * x.mana_used)
    if file == CHECK:
        controls = pd.read_csv(CONTROL)
        pd.testing.assert_frame_equal(
            frame[frame.policy != POLICY].reset_index(drop=True),
            controls[frame.columns],
            check_dtype=False,
        )


def test_full_audit():
    audit = pd.read_csv(AUDIT)
    assert len(audit) == 2 * len(HOLDOUT) and not audit.duplicated(KEY).any()
    assert set(audit.seed) == set(HOLDOUT)
    assert not audit[["conflicts", "swaps"]].to_numpy().any()
    assert (audit.completed <= audit.followed).all() and (audit.followed <= audit.planned).all()
    orders = pd.read_csv(ORDERS)
    assert orders.probability.between(0, 1).all()
    assert (orders.end > orders.tick).all() and set(orders.seed) <= set(HOLDOUT)
    assert orders.launch.sum() == audit.accepted.sum()
    assert orders.loc[orders.launch, "done"].sum() == audit.fulfilled.sum()
    for mixed in (True, False):
        s = int(orders[orders.mixed == mixed].seed.iloc[0])
        c = make_case(s, mixed)
        data = evaluate(c)
        _, logs = audit_orders(data)
        assert not verify(c, data)["conflicts"]
        pd.testing.assert_frame_equal(
            pd.DataFrame(logs),
            orders[(orders.seed == s) & (orders.mixed == mixed)].reset_index(drop=True),
            check_dtype=False,
        )


def test_calibration_and_bootstrap():
    report = calibration()
    pd.testing.assert_frame_equal(
        report, pd.read_csv(ROOT / "results/p5y_calibration.csv"), check_dtype=False
    )
    for _, group in report.groupby("mode"):
        total = group[group.band == -1].iloc[0]
        bins = group[group.band >= 0]
        assert total["count"] == bins["count"].sum() and total.done == bins.done.sum()
        assert abs(total.observed - total.done / total["count"]) < 1e-6
    df = pd.read_csv(CHECK)
    effects = paired_effects(df, HOLDOUT, POLICIES, POLICY)
    pd.testing.assert_frame_equal(
        effects, pd.read_csv(ROOT / "results/p5y_paired.csv"), check_dtype=False
    )
    assert (effects.better + effects.equal + effects.worse).eq(len(HOLDOUT)).all()


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_dashboard(mode):
    text = (ROOT / f"docs/probability-{mode}.js").read_text(encoding="utf8")
    doc = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    assert doc["policy"] == POLICY and doc["baseline"]["policy"] == "5X Double-DQN"
    assert set(r["seed"] for r in doc["unseen"]) == set(HOLDOUT)
    assert len(doc["runs"]) == len(REPLAY)
    for r in doc["runs"].values():
        assert r["metrics"]["seed"] in REPLAY
        assert len(r["outcomes"]) == len(r["probabilities"]) == len(r["admissions"])
        for a, p in zip(r["admissions"], r["probabilities"]):
            assert a[:3] == p[:3] and 0 <= p[3] <= 1 and 1 <= p[5] <= 3
        assert r["metrics"]["seed"] in REPLAY


def test_close_launch_guard():
    from experiments.run_p5y import profile, run

    case = make_case(260085, True)
    assert profile(case) == 2
    assert run(case, variants(True)[7])[0]["metrics"]["zero"] == 1
    final = evaluate(case)["metrics"]
    assert final["zero"] == final["burned"] == 0
    assert final["minimum"] >= 22
