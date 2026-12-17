"""5X checks for causal decisions, same-trip credit, safety and publication."""

import json
import numpy as np
import pandas as pd
import pytest

from src.planners.rl_dqn.accept import AcceptanceVehicle, confidence
from experiments.run_p5x import (
    ROOT,
    DEV,
    HOLDOUT,
    STRESS,
    POLICY,
    POLICIES,
    KEY,
    AUDIT,
    REGRESSION,
    CHECK,
    RESULTS,
    ABLATION,
    FRESH,
    REPLAY,
    annotate,
    evaluate,
    make_case,
    verify,
)
from experiments.train_p5x import HP, VALID, HISTORY, ranking, initial, models
from experiments.tune_p5x import TUNING, variants
from experiments.compare_p5w import paired_effects


def test_confidence():
    assert confidence(-1, 15, 1) == 0 and confidence(40, 12, 1) == 1
    assert confidence(6, 20, 4) < confidence(6, 20, 0) < confidence(6, 10, 0)
    assert confidence(6, 20, 6) == 0


def test_only_credit_same_trip():
    s, t = (2, 1, 2), (2, 1, 1)
    data = {
        "admissions": [
            [0, 0, s, [t], 0.8, 0.6, 1, 20, 31, True],
            [3, 0, t, [], 0.3, 0, 1, 12, 8, True],
        ],
        "robots": [
            {
                "frames": [[None, mode] for mode in ["go", "fill", "queue", "go", "lift", "drop"]],
                "events": [[1, "fill", s, 20], [4, "pick", t, 17], [5, "drop", 1, 17]],
            }
        ],
    }
    rates = annotate(data)
    assert data["outcomes"] == [[2, True, False], [5, True, True]]
    assert rates["high_done"] == rates["low_done"] == 1
    data["robots"][0]["frames"][-1][1] = "empty"
    assert annotate(data)["fulfilled"] == 1


def test_immediate_redispatch_ends_previous_trip():
    from experiments.audit_p5s import trip_end

    frames = [
        [(0, 1), "go"],
        [(0, 1), "wait"],
        [(0, 0), "home"],
        [(0, 1), "go"],
        [(0, 0), "go"],
        [(0, 1), "drop"],
    ]
    assert trip_end(frames, 0, (0, 1)) == 3
    assert trip_end(frames, 3, (0, 1)) == 5


def test_causal_decision(monkeypatch):
    c = make_case(370007)
    original = AcceptanceVehicle.actions
    frame = c.frame

    def checked(self, *args, **kwargs):
        def past(t):
            assert t <= self.tick
            return frame(t)

        with monkeypatch.context() as patch:
            patch.setattr(c, "frame", past)
            return original(self, *args, **kwargs)

    monkeypatch.setattr(AcceptanceVehicle, "actions", checked)
    data = evaluate(c)
    assert data["admissions"] and data["deadlines"]


def test_training_and_split():
    train, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    sets = list(map(set, [train.seed, valid.seed, DEV, HOLDOUT, STRESS]))
    assert sum(map(len, sets)) == len(set.union(*sets))
    assert len(train) == HP["episodes"] and ranking(valid).index[0] == 64
    assert len(tune) == 2 * len(DEV) * len(variants(True))
    assert set(tune.seed) == set(DEV) and not tune.duplicated(KEY).any()
    assert set(pd.read_csv(ABLATION).seed) == set(FRESH)
    assert models()["assignment"].online[0].shape == (148, 64)
    assert not initial()["assignment"].online[0][140:].any()
    assert models()["assignment"].online[0][140:].any()
    for k, net in initial().items():
        assert not np.array_equal(net.online[0], models()[k].online[0])


@pytest.mark.parametrize("path,seeds", [(REGRESSION, STRESS), (RESULTS, DEV), (CHECK, HOLDOUT)])
def test_matching_and_reserve(path, seeds):
    d = pd.read_csv(path)
    assert set(d.policy) == POLICIES and set(d.seed) == set(seeds)
    assert len(d) == 8 * len(seeds) and not d.duplicated(KEY).any()
    assert d.groupby(KEY[:2]).distance.nunique().eq(1).all()
    x = d[d.policy == POLICY]
    assert not x[["burned", "depleted", "zero", "unfinished"]].to_numpy().any()
    assert x.minimum.min() >= 22 and x.reroutes.sum() > 0
    assert np.allclose(x.active_ticks + x.turn_cost, x.mana_used)
    assert np.allclose(x.delivered + 20 * x.fills - 0.1 * x.mana_used, x.total)
    assert (x.empty_returns <= x.returns).all()


def test_failed_crossings():
    trial = pd.read_csv(ROOT / "results/p5x_regression_trial.csv")
    assert trial.burned.sum() == 10
    for row in trial[trial.burned > 0].itertuples():
        c = make_case(row.seed, row.mixed)
        assert evaluate(c, profile="trial")["metrics"]["burned"] == row.burned
        result = verify(c, evaluate(c))
        assert not any(result[k] for k in ("conflicts", "swaps", "burned", "zero", "depleted"))


def test_second_departure_through_narrow_aisle():
    before = evaluate(make_case(181267), profile="witness")
    after = evaluate(make_case(181267))
    assert before["metrics"]["burned"] == 1 and not after["metrics"]["burned"]
    assert any(e[0] == 20 and e[9] and e[4] < 0.8 for e in before["admissions"])
    assert not any(e[0] == 20 and e[9] and e[4] < 0.8 for e in after["admissions"])


def test_audit_and_effects():
    d = pd.read_csv(CHECK)
    a = pd.read_csv(AUDIT)
    assert len(a) == 2 * len(HOLDOUT) and set(a.seed) == set(HOLDOUT)
    assert not a.duplicated(KEY).any() and not a[["conflicts", "swaps"]].to_numpy().any()
    assert (a.fulfilled == a.high_done + a.low_done).all()
    assert (a.accepted == a.high + a.low).all()
    assert (a.fulfilled <= a.accepted).all() and a.fulfilled.sum() > 0
    assert (a.completed <= a.followed).all() and (a.followed <= a.planned).all()
    effect = paired_effects(d, HOLDOUT, POLICIES, POLICY)
    pd.testing.assert_frame_equal(
        effect, pd.read_csv(ROOT / "results/p5x_paired.csv"), check_dtype=False
    )
    with pytest.raises(ValueError):
        paired_effects(d.iloc[1:], HOLDOUT, POLICIES, POLICY)
    assert (effect.better + effect.equal + effect.worse).eq(len(HOLDOUT)).all()
    assert load_js("accept-stats") == effect.to_dict("records")


def load_js(name):
    return json.loads(
        (ROOT / f"docs/{name}.js").read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";")
    )


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_replay_and_admissions(mode):
    doc = load_js("accept-" + mode)
    assert doc["policy"] == POLICY and doc["baseline"]["policy"] == "5W Double-DQN"
    assert len(doc["runs"]) == len(REPLAY)
    assert set(r["seed"] for r in doc["unseen"]) == set(HOLDOUT)
    assert doc["admissionAudit"] and doc["selected"] == 64
    for r in doc["runs"].values():
        assert r["metrics"]["seed"] in REPLAY
        expected = r["outcomes"]
        annotate(r)
        assert r["outcomes"] == expected
        for tick, i, slot, tail, first, chain, delay, need, value, launch in r["admissions"]:
            assert 0 <= first <= 1 and 0 <= chain <= 1 and 0 <= delay <= 5
            assert r["robots"][i]["frames"][tick][5] == slot
            assert len(tail) <= 2 and slot not in tail and need > 0 and value >= 0
    sample = doc["runs"][f"120/near/{REPLAY[0]}/3"]
    actual = evaluate(make_case(REPLAY[0], mode == "mixed"))
    assert sample["admissions"] == json.loads(json.dumps(actual["admissions"]))
