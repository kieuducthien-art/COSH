"""Paired near-door trials with the same time, energy and demand in both arms."""

from itertools import combinations
import json
import numpy as np
import pandas as pd
import pytest

from experiments.run_p5o import (
    ABLATION,
    CHECK,
    HOLDOUT,
    KEY,
    POLICY,
    RESULTS,
    REGRESSION,
    STRESS,
    ROOT,
    control,
    evaluate,
    overview,
    prev,
)
from experiments.train_p5o import HISTORY, VALID, initial, models, ranking, train
from experiments.tune_p5o import TUNING


def test_gate_training():
    history, valid, tune, main, check = map(pd.read_csv, [HISTORY, VALID, TUNING, RESULTS, CHECK])
    for x, y in combinations([history, valid, tune, main, check], 2):
        assert set(x.seed).isdisjoint(y.seed)
    assert len(history) == 160 and history.fire.eq("near").all()
    assert ranking(valid).index[0] == 160
    original = initial()
    for head, net in original.items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert (original["assignment"].online[0][70:] == 0).all()
    assert np.all(np.any(models()["assignment"].online[0][70:] != 0, axis=1))


def test_gate_pairs():
    d, check, ab = map(pd.read_csv, [RESULTS, CHECK, ABLATION])
    ref = control().set_index(KEY).sort_index()
    exported = d[d.policy == prev.POLICY].set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(ref, exported[ref.columns], check_dtype=False)
    assert set(check.seed) == set(HOLDOUT)
    assert set(ab.seed) == set(prev.FRESH)
    stress = pd.read_csv(REGRESSION)
    assert set(stress.seed) == set(STRESS)
    assert not set(stress.seed).intersection(set(d.seed) | set(check.seed))
    for group, n in [(stress, len(STRESS)), (d, 250), (check, 100), (ab, 30)]:
        assert len(group) == n * 4 and not group.duplicated(KEY).any()
        assert group.groupby(KEY[:-1]).size().eq(2).all()
        assert (
            group.robots.eq(3).all() and group.fire.eq("near").all() and group.width.eq(120).all()
        )
        assert group.mana_used.eq(group.active_ticks + group.turn_cost).all()
        assert group.fills.between(0, 6).all() and not group[~group.mixed].fills.any()
        np.testing.assert_allclose(
            group.total,
            group.delivered + 20 * group.fills - 100 * group.burned - 0.1 * group.mana_used,
        )
        candidate = group[group.policy == POLICY]
        assert len(candidate) == 2 * n
        assert candidate.minimum.min() >= 19
        assert not candidate[["burned", "zero", "depleted"]].to_numpy().any()
    a, b = [d[d.policy == p] for p in (prev.POLICY, POLICY)]
    assert b.fills.sum() > a.fills.sum()
    assert b.delivered.sum() > a.delivered.sum()
    assert b.mana_used.sum() < a.mana_used.sum()


@pytest.mark.parametrize(
    "seed,mixed",
    [
        (161000, False),
        (161000, True),
        (162006, True),
        (114009, False),
        (114026, True),
        (144006, True),
        (62006, True),
        (114015, True),
        (114015, False),
        (164023, True),
        (164024, True),
        (166019, False),
        (168041, True),
        (104003, True),
    ],
)
def test_return_aisle(seed, mixed):
    d = evaluate(train.make_case(1, "near", seed, mixed))["metrics"]
    assert d["burned"] == d["zero"] == d["depleted"] == 0
    assert d["minimum"] >= 19


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_gate_replay(mode):
    text = (ROOT / f"docs/gate-{mode}.js").read_text(encoding="utf8")
    data = json.loads(text.split("=", 1)[1].strip().rstrip(";"))
    main, check = map(pd.read_csv, [RESULTS, CHECK])
    assert data["overview"] == overview(main, check, pd.read_csv(REGRESSION))
    assert len(data["archive"]) == 460 and len(data["unseen"]) == 200
    rows = main.set_index(KEY)
    for version in [data, data["baseline"]]:
        assert len(version["runs"]) == 20
        for replay in version["runs"].values():
            row = replay["metrics"]
            assert row["mixed"] == (mode == "mixed")
            ref = rows.loc[tuple(row[k] for k in KEY)]
            assert all(
                ref[k] == row[k]
                for k in ["delivered", "fills", "minimum", "total", "turn_cost", "mana_used"]
            )
            assert len(replay["robots"]) == 3
            for robot in replay["robots"]:
                assert len(robot["energy"]) == 361 and robot["energy"][0] == 200
                assert min(robot["energy"]) >= 19
