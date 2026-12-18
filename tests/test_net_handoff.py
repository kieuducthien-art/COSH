"""Post-rollout credit, transfer integrity, disjoint samples and dashboard checks."""

import json
from ast import literal_eval
import pandas as pd
import pytest
import numpy as np
from experiments.run_p5ab import (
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
    PILOT,
    RECHECK,
    RESULTS,
    CONTROL,
    make_case,
    verify,
    paired_effects,
)
from experiments.audit_p5ab import compare, REFERENCE
from experiments.train_p5ab import models, initial, HISTORY, VALID, ranking
from experiments.tune_p5ab import TUNING, variants
from src.planners.rl_dqn.net_handoff import ExitGuardVehicle
from src.planners.rl_dqn.net_handoff import price, marginal_cost


def test_incremental_cost_and_positive_margin():
    # Estimate already includes turns, including the turns on a direct return.
    assert marginal_cost((3, 19), (1, 10), 0.25, 8) == 11
    assert marginal_cost((1, 8), (2, 10), 0, 8) == 0
    assert price(24, 10, 0.3, 2, 7, 9, 0) == [24, 10, 3, 2, 7, 9, 3, 1]
    assert price(21, 10, 0.3, 2, 7, 9, 0)[-1] == 0
    assert price(20, 10, 0.3, 2, 7, 9, 0)[-1] == 0


def test_margin_audit():
    logs = pd.read_csv(TRANSFERS)
    assert (logs.net > 0).all() and logs.eligible.eq(1).all()
    assert np.allclose(
        logs.net, logs.gain - logs.energy - logs.risk - logs.retained - logs.alternative
    )
    assert logs[logs.reason == "released"].retained.eq(0).all()
    assert (logs.retained > 0).any() and (logs.alternative > 0).any()
    assert pd.read_csv(AUDIT).rejected.sum() > 0


def test_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    split = list(map(set, [history.seed, valid.seed, DEV, HOLDOUT, STRESS, PILOT]))
    assert sum(map(len, split)) == len(set.union(*split))
    assert len(history) == HP["episodes"] and ranking(valid).index[0] == 64
    assert len(tune) == len(DEV) * 2 * len(variants(True)) and set(tune.seed) == set(DEV)
    assert not tune.duplicated(KEY).any()
    assert models()["assignment"].online[0].shape == (180, 64)
    for name, net in initial().items():
        assert not np.array_equal(net.online[0], models()[name].online[0])
    assert np.any(models()["assignment"].online[0][172:])
    assert not np.any(initial()["assignment"].online[0][172:])


def test_observations(monkeypatch):
    case = make_case(510000)
    frame = case.frame
    original = ExitGuardVehicle.actions
    calls = []

    def legal(self, *args, **kwargs):
        def checked(t):
            calls.append(t)
            assert t <= self.tick
            return frame(t)

        with monkeypatch.context() as patch:
            patch.setattr(case, "frame", checked)
            return original(self, *args, **kwargs)

    monkeypatch.setattr(ExitGuardVehicle, "actions", legal)
    evaluate(case)
    assert calls


@pytest.mark.parametrize(
    "path,seeds", [(RESULTS, DEV), (REGRESSION, STRESS), (RECHECK, PILOT), (CHECK, HOLDOUT)]
)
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
            assert row.distance == before.distance
            # The deployment guard is applied after the tuning grid.
            if row.total != before.total:
                case = make_case(row.seed, row.mixed)
                assert row.total == pytest.approx(evaluate(case)["metrics"]["total"])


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
    pd.testing.assert_frame_equal(summary, pd.read_csv(ROOT / "results/p5ab_chains.csv"))
    effects = paired_effects(pd.read_csv(CHECK), HOLDOUT, POLICIES, POLICY)
    pd.testing.assert_frame_equal(
        effects, pd.read_csv(ROOT / "results/p5ab_paired.csv"), check_dtype=False
    )


@pytest.mark.parametrize("mode", ["pick", "mixed"])
def test_dashboard(mode):
    text = (ROOT / f"docs/net-handoff-{mode}.js").read_text(encoding="utf8")
    d = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    assert d["policy"] == POLICY and d["baseline"]["policy"] == "5AA Double-DQN"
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
        assert len(r["prices"]) == len(r["handoffs"])
        assert all(q[-2] > 0 and q[-1] for q in r["prices"])
        assert all(q[-2] <= 0 and not q[-1] for q in r["rejected"])
        for t, i, j, s, _, _, end, _ in r["handoffs"]:
            assert i != j and end > t and r["robots"][j]["frames"][t][5] == s


def test_net_mask_during_exploration():
    from experiments.train_p5ab import run

    case = make_case(510000)
    cfg = dict(variants(True)[profile(case)], floor_ab=1e6)
    data, _ = run(case, cfg, eps=1.0)
    assert not data["transfers"]
    data, _ = run(case, cfg)
    assert not data["transfers"] and data["rejected"]


def test_ablation_and_reference():
    from experiments.ablate_p5ab import OUT
    from experiments.audit_p5ab import BASE_MOVES

    off = pd.read_csv(OUT)
    assert set(off.seed) == set(DEV) and len(off) == 2 * len(DEV)
    assert not off.duplicated(["seed", "mixed"]).any()
    assert off.handoffs.sum() > 0
    ref = pd.read_csv(BASE_MOVES)
    assert set(ref.seed) <= set(HOLDOUT)
    assert not ref[ref.delivered > 0].duplicated(["mixed", "seed", "slot"]).any()
    s = (ROOT / "docs/net-handoff-stats.js").read_text(encoding="utf8")
    counts = json.loads(s.split("const handoffCounts = ")[1].strip().rstrip(";"))
    for row in counts:
        d = ref if row["mode"] == "all" else ref[ref.mixed == (row["mode"] == "mixed")]
        assert row["before"] == len(d)
        assert row["completed"] == d.delivered.gt(0).sum()
        assert row["points"] == d.delivered.sum()


@pytest.mark.parametrize("seed", [290074, 550047])
def test_return_after_fill(seed):
    case = make_case(seed)
    data = evaluate(case)
    m = data["metrics"]
    assert m["fills"] and not (m["burned"] or m["zero"] or m["unfinished"])
    assert m["minimum"] >= 22
    checks = verify(case, data)
    assert not checks["conflicts"] and not checks["swaps"]


def test_guard_prevents_known_loss():
    from experiments.train_p5ab import run

    case = make_case(550047)
    cfg = variants(True)[profile(case)]
    before, _ = run(case, cfg)
    assert before["metrics"]["burned"] == 1 and not before["transfers"]
    after = evaluate(case)
    assert after["metrics"]["burned"] == 0 and after["metrics"]["minimum"] == 166
    pilot = pd.read_csv(ROOT / "results/p5ab_pilot_holdout.csv")
    fixed = pd.read_csv(RECHECK)
    assert set(pilot.seed) == set(PILOT)
    pd.testing.assert_frame_equal(
        pilot[pilot.policy != POLICY].reset_index(drop=True),
        fixed[fixed.policy != POLICY].reset_index(drop=True),
        check_dtype=False,
    )
