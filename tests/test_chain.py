"""Invariant checks for prospective inference and 5Z matched trials."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.fit_p5z import TRAIN, VALID as FIT_VALID, OBS, BOARD, fit, samples
from experiments.run_p5z import (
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
from experiments.train_p5z import models, HISTORY
from experiments.tune_p5z import TUNING, variants
from src.planners.rl_dqn.sequence import FIELDS, conditional, weights
from src.planners.rl_dqn.probability import ProbabilityVehicle
from experiments.run_p5x import annotate


def test_ordered_delivery_in_same_trip():
    a, b = (1, 2, 3), (3, 4, 5)
    dock = (0, 0)
    frames = [
        (dock, "queue"),
        ((1, 2), "fill"),
        ((3, 4), "lift"),
        (dock, "drop"),
        ((3, 4), "lift"),
        (dock, "drop"),
    ]
    events = [(1, "fill", a, 20), (2, "pick", b, 10), (4, "pick", a, 5)]
    data = dict(
        robots=[dict(frames=frames, events=events)],
        dock=dock,
        admissions=[[0, 0, a, [b], 1, 1, 0, 0, 0, True]],
    )
    annotate(data)
    assert data["outcomes"] == [[3, True, True]]
    frames[3] = (dock, "queue")
    annotate(data)
    assert data["outcomes"] == [[3, True, False]]
    frames[3] = (dock, "drop")
    events[0], events[1] = (1, "pick", b, 10), (2, "fill", a, 20)
    annotate(data)
    assert data["outcomes"] == [[3, False, False]]
    events[0], events[1] = (1, "fill", a, 20), (4, "pick", b, 10)
    annotate(data)
    assert data["outcomes"] == [[3, True, False]]


def test_model_reproducible_and_held_back():
    df = pd.read_csv(OBS)
    assert len(df) == 886 and set(df.seed) <= set(TRAIN) | set(FIT_VALID)
    assert set(df.done) == {0, 1} and len(FIELDS) == 20
    assert not df.duplicated(["seed", "mixed", "robot", "at"]).any()
    fitted, board = fit(df)
    for name, array in weights().items():
        np.testing.assert_allclose(fitted[name], array, atol=1e-8)
    pd.testing.assert_frame_equal(board, pd.read_csv(BOARD), check_dtype=False)
    assert board.brier.min() < board.constant.min()
    assert np.isfinite(conditional(df[list(FIELDS)])).all()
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
    assert models()["assignment"].online[0].shape == (164, 64)
    assert np.any(models()["assignment"].online[0][156:])
    assert not np.any(initial()["assignment"].online[0][156:])


def test_no_future_fire(monkeypatch):
    c = make_case(430007, True)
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
    assert orders.paired.equals(orders.length > 1)
    assert (orders.done <= orders.first_done).all()
    assert np.allclose(orders.probability, orders.first_p * orders.conditional, atol=1.6e-6)
    assert orders.loc[~orders.paired, "conditional"].eq(1).all()
    assert orders.probability.between(0, 1).all()
    assert (orders.end > orders.tick).all() and set(orders.seed) <= set(HOLDOUT)
    assert orders.launch.sum() == audit.accepted.sum()
    assert orders.loc[orders.launch, "first_done"].sum() == audit.fulfilled.sum()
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
        report, pd.read_csv(ROOT / "results/p5z_calibration.csv"), check_dtype=False
    )
    orders = pd.read_csv(ORDERS)
    multi = orders[orders.paired]
    all_chains = report[(report["mode"] == "all") & (report.band == -1)].iloc[0]
    assert all_chains["count"] == len(multi) < len(orders)
    assert abs(all_chains.brier - ((multi.probability - multi.done) ** 2).mean()) < 1e-6
    for _, group in report.groupby("mode"):
        total = group[group.band == -1].iloc[0]
        bins = group[group.band >= 0]
        assert total["count"] == bins["count"].sum() and total.done == bins.done.sum()
        assert abs(total.observed - total.done / total["count"]) < 1e-6
    df = pd.read_csv(CHECK)
    effects = paired_effects(df, HOLDOUT, POLICIES, POLICY)
    pd.testing.assert_frame_equal(
        effects, pd.read_csv(ROOT / "results/p5z_paired.csv"), check_dtype=False
    )
    assert (effects.better + effects.equal + effects.worse).eq(len(HOLDOUT)).all()


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_dashboard(mode):
    text = (ROOT / f"docs/chain-{mode}.js").read_text(encoding="utf8")
    doc = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    assert doc["policy"] == POLICY and doc["baseline"]["policy"] == "5Y Double-DQN"
    assert set(r["seed"] for r in doc["unseen"]) == set(HOLDOUT)
    assert len(doc["runs"]) == len(REPLAY)
    for r in doc["runs"].values():
        assert len(r["outcomes"]) == len(r["probabilities"]) == len(r["admissions"])
        for a, p in zip(r["admissions"], r["probabilities"]):
            assert abs(p[6] - p[3] * p[7]) <= 1.6e-6
            assert 0 <= p[6] <= p[3] and 0 <= p[7] <= 1
            assert a[:3] == p[:3] and 0 <= p[3] <= 1 and 1 <= p[5] <= 3
        assert r["metrics"]["seed"] in REPLAY


def test_close_fire_and_frozen_profile():
    from experiments.run_p5z import profile, run

    c = make_case(260085, True)
    assert run(c, variants(True)[0])[0]["metrics"]["zero"] == 1
    assert profile(c) == 5 and evaluate(c)["metrics"]["minimum"] >= 22
    d = pd.read_csv(RESULTS)
    dev = d[d.policy == POLICY]
    tuning = pd.read_csv(TUNING).set_index(KEY)
    for row in dev.itertuples():
        name = "open_z" if row.distance > HP["open_distance"] else "selected_z"
        original = tuning.loc[(row.seed, row.mixed, HP[name][int(row.mixed)])]
        for key in ("delivered", "fills", "empty_returns", "mana_used", "minimum"):
            assert original[key] == getattr(row, key)


def test_chain_comparison():
    from experiments.audit_p5z import OUT, summary, replay, BASE

    comparison = summary()
    pd.testing.assert_frame_equal(comparison, pd.read_csv(OUT), check_dtype=False)
    seed = HOLDOUT[0]
    rows, _ = replay(seed)
    original = pd.read_csv(BASE)
    pd.testing.assert_frame_equal(
        pd.DataFrame(rows),
        original[original.seed == seed].reset_index(drop=True),
        check_dtype=False,
    )
    for _, g in comparison.groupby(["policy", "mode"]):
        indexed = g.set_index("length")[["plans", "first", "complete"]]
        assert (indexed.loc[0] == indexed.loc[2] + indexed.loc[3]).all()
    data = json.loads(
        (ROOT / "docs/chain-comparison.js")
        .read_text(encoding="utf8")
        .split("=", 1)[1]
        .strip()
        .rstrip(";")
    )
    assert data == comparison.to_dict("records")
