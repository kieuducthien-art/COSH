"""Post-rollout credit, transfer integrity, disjoint samples and dashboard checks."""

import json
from ast import literal_eval
import pandas as pd
import pytest
import numpy as np
from experiments.run_p5aa import (
    evaluate,
    review,
    profile,
    HP,
    KEY,
    POLICY,
    POLICIES,
    ROOT,
    ORDERS,
    TRANSFERS,
    AUDIT,
    STRESS,
    DEV,
    HOLDOUT,
    REPLAY,
    CHECK,
    REGRESSION,
    RESULTS,
    CONTROL,
    make_case,
    verify,
    paired_effects,
)
from experiments.audit_p5aa import prefix_events, transfers, compare, REFERENCE
from experiments.train_p5aa import models, initial, HISTORY, VALID, ranking
from experiments.tune_p5aa import TUNING, variants
from src.planners.rl_dqn.handoff import prefix_value, HandoffVehicle


def test_credit_partial():
    assert prefix_value(0.8, 0.2, [10, 20, 30]) == pytest.approx((0.4, 22))
    assert prefix_value(0.8, 0.2, [10, 20]) == pytest.approx((0.2, 12))
    assert prefix_value(0.8, 0.8, [10]) == pytest.approx((0.8, 8))
    assert prefix_value(0, 0, [3, 4, 5]) == (0, 0)
    assert prefix_value(0.9, 0.9, [10, 20, 30]) == pytest.approx((0.9, 54))


def test_unloaded_pick_and_wrong_order():
    a, b, c = (1, 2, 1), (1, 3, 1), (1, 4, 1)
    dock = (0, 0)
    frames = [(dock, "go"), ((1, 2), "fill"), ((1, 3), "lift"), (dock, "drop")]
    events = [(1, "fill", a, 20), (2, "pick", b, 12)]
    data = dict(
        dock=dock,
        robots=[dict(frames=frames, events=events)],
        admissions=[[0, 0, a, [b, c], 1, 1, 0, 0, 0, True]],
    )
    assert prefix_events(data) == [[2, 32]]
    frames[-1] = (dock, "queue")
    assert prefix_events(data) == [[1, 20]]
    frames[-1] = (dock, "drop")
    events[-1] = (2, "pick", c, 12)
    assert prefix_events(data) == [[1, 20]]


def test_transfer_does_not_credit_retry():
    s = (2, 3, 1)
    frames = [[None] * 5 + [s] for _ in range(4)]
    frames[-1][1] = "drop"
    r = dict(frames=frames, events=[[2, "pick", s, 31], [3, "drop", 1, 31]])
    data = dict(
        robots=[{}, r],
        transfers=[[0, 0, 1, s, 0, "tail"]],
        admissions=[[0, 1, s]],
        outcomes=[[3, True, True]],
    )
    assert transfers(data)[0][-1] == 31
    frames[1][5] = None
    assert transfers(data)[0][-1] == 0
    data["transfers"][0][1] = 1
    with pytest.raises(AssertionError):
        transfers(data)


def test_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    split = list(map(set, [history.seed, valid.seed, DEV, HOLDOUT, STRESS]))
    assert sum(map(len, split)) == len(set.union(*split))
    assert len(history) == HP["episodes"] and ranking(valid).index[0] == 64
    assert len(tune) == len(DEV) * 2 * len(variants(True)) and set(tune.seed) == set(DEV)
    assert not tune.duplicated(KEY).any()
    assert models()["assignment"].online[0].shape == (172, 64)
    for name, net in initial().items():
        assert not np.array_equal(net.online[0], models()[name].online[0])
    assert np.any(models()["assignment"].online[0][164:])
    assert not np.any(initial()["assignment"].online[0][164:])


def test_observations(monkeypatch):
    case = make_case(470000)
    frame = case.frame
    original = HandoffVehicle.actions
    calls = []

    def legal(self, *args, **kwargs):
        def checked(t):
            calls.append(t)
            assert t <= self.tick
            return frame(t)

        with monkeypatch.context() as patch:
            patch.setattr(case, "frame", checked)
            return original(self, *args, **kwargs)

    monkeypatch.setattr(HandoffVehicle, "actions", legal)
    evaluate(case)
    assert calls


@pytest.mark.parametrize("path,seeds", [(RESULTS, DEV), (REGRESSION, STRESS), (CHECK, HOLDOUT)])
def test_trials(path, seeds):
    df = pd.read_csv(path)
    assert len(df) == 8 * len(seeds) and set(df.seed) == set(seeds)
    assert set(df.policy) == POLICIES and not df.duplicated(KEY).any()
    assert df.groupby(KEY[:2]).distance.nunique().eq(1).all()
    x = df[df.policy == POLICY]
    assert not x[["burned", "zero", "depleted", "unfinished"]].to_numpy().any()
    assert x.minimum.min() >= 22 and x.reroutes.sum() > 0
    assert np.allclose(x.mana_used, x.active_ticks + x.turn_cost)
    assert np.allclose(x.total, x.delivered + 20 * x.fills - 0.1 * x.mana_used)
    if path == CHECK:
        pd.testing.assert_frame_equal(
            df[df.policy != POLICY].reset_index(drop=True),
            pd.read_csv(CONTROL)[df.columns],
            check_dtype=False,
        )
    elif path == RESULTS:
        tune = pd.read_csv(TUNING).set_index(KEY)
        for row in x.itertuples():
            k = profile(make_case(row.seed, row.mixed))
            before = tune.loc[row.seed, row.mixed, k]
            assert row.total == pytest.approx(before.total)


def test_receiver_audit():
    logs = pd.read_csv(TRANSFERS)
    audit = pd.read_csv(AUDIT)
    assert len(audit) == 2 * len(HOLDOUT) and not audit.duplicated(KEY).any()
    assert not audit[["conflicts", "swaps"]].to_numpy().any()
    assert logs.donor.ne(logs.receiver).all()
    assert (logs.end > logs.tick).all() and (logs.tick - logs.since).between(0, HP["ttl_aa"]).all()
    assert not logs[logs.delivered > 0].duplicated(["mixed", "seed", "slot"]).any()
    assert logs.delivered.sum() == audit.recovered.sum() > 0
    assert (logs.delivered > 0).sum() == audit.fulfilled.sum()
    assert len(logs) == audit.transfers.sum()
    for mixed in (True, False):
        s = int(logs[logs.mixed == mixed].seed.iloc[0])
        c = make_case(s, mixed)
        data = evaluate(c)
        assert not verify(c, data)["conflicts"]
        orders, moves = review(data)
        for batch, df in [(moves, logs), (orders, pd.read_csv(ORDERS))]:
            pd.testing.assert_frame_equal(
                pd.DataFrame(batch),
                df[(df.seed == s) & (df.mixed == mixed)].reset_index(drop=True),
                check_dtype=False,
            )
        for move in moves:
            assert literal_eval(move["slot"]) in c.items


def test_chain_summary():
    d = pd.read_csv(ORDERS)
    assert (d.prefix <= d.length).all() and (d.prefix >= 0).all()
    assert d.prefix.eq(d.length).eq(d.done.astype(bool)).all()
    assert (d.first_p >= d.second_p).all() and (d.second_p >= d.probability).all()
    assert set(pd.read_csv(REFERENCE).seed) <= set(HOLDOUT)
    summary = compare(d)
    assert (summary.complete + summary.partial == summary["first"]).all()
    pd.testing.assert_frame_equal(summary, pd.read_csv(ROOT / "results/p5aa_chains.csv"))
    effects = paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY)
    pd.testing.assert_frame_equal(
        effects, pd.read_csv(ROOT / "results/p5aa_paired.csv"), check_dtype=False
    )


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_dashboard(mode):
    text = (ROOT / f"docs/handoff-{mode}.js").read_text(encoding="utf8")
    d = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    assert d["policy"] == POLICY and d["baseline"]["policy"] == "5Z Double-DQN"
    assert set(r["seed"] for r in d["unseen"]) == set(HOLDOUT)
    assert len(d["runs"]) == len(REPLAY)
    assert any(r["handoffs"] for r in d["runs"].values())
    for r in d["runs"].values():
        assert (
            len(r["outcomes"])
            == len(r["prefixes"])
            == len(r["admissions"])
            == len(r["probabilities"])
        )
        for a, p in zip(r["admissions"], r["probabilities"]):
            assert a[:3] == p[:3] and len(p) == 10
            assert 0 <= p[6] <= p[8] <= p[3] <= 1
        for t, i, j, s, _, _, end, _ in r["handoffs"]:
            assert i != j and end > t and r["robots"][j]["frames"][t][5] == s
