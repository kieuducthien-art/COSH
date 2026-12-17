"""5Q: reproducible splits, paired accounting and pedestrian interlocks."""

import json
import numpy as np
import pandas as pd
import pytest
from experiments.run_p5q import (
    ABLATION,
    CHECK,
    HOLDOUT,
    KEY,
    POLICY,
    RESULTS,
    REGRESSION,
    STRESS,
    ROOT,
    DEV,
    FRESH,
    evaluate,
    overview,
    old,
    prev,
    make_case,
)
from experiments.train_p5q import HP, HISTORY, VALID, initial, models, ranking
from experiments.tune_p5q import TUNING
from src.simulation.pedestrians import nearby


def test_yield_training():
    history, valid, tune = map(pd.read_csv, [HISTORY, VALID, TUNING])
    assert len(history) == HP["episodes"] == 192
    assert ranking(valid).index[0] == 64
    assert set(history.seed).isdisjoint(valid.seed)
    assert set(HOLDOUT).isdisjoint(
        set(history.seed) | set(valid.seed) | set(tune.seed) | set(DEV) | set(STRESS)
    )
    assert set(DEV).isdisjoint(STRESS)
    assert set(DEV) <= set(tune.seed) <= set(DEV) | set(STRESS)
    for head, net in initial().items():
        assert not np.array_equal(net.online[0], models()[head].online[0])
    assert initial()["assignment"].online[0].shape == (92, 64)
    assert not initial()["assignment"].online[0][84:].any()
    assert models()["assignment"].online[0][84:].any()
    main = pd.read_csv(RESULTS)
    ref = pd.read_csv(prev.CHECK)

    def keyed(df):
        return df[df.seed.isin(DEV)].set_index(KEY).sort_index()

    control = keyed(main[main.policy != POLICY])
    pd.testing.assert_frame_equal(keyed(ref), control[ref.columns.drop(KEY)], check_dtype=False)
    chosen = pd.concat(
        [tune[(tune.mixed == m) & (tune.policy == HP["selected_q"][int(m)])] for m in (False, True)]
    )
    actual = keyed(main[main.policy == POLICY])
    pd.testing.assert_frame_equal(keyed(chosen.assign(policy=POLICY)), actual, check_dtype=False)


@pytest.mark.parametrize(
    "file,seeds", [(RESULTS, DEV), (CHECK, HOLDOUT), (REGRESSION, STRESS), (ABLATION, FRESH)]
)
def test_yield_pairs(file, seeds):
    d = pd.read_csv(file)
    assert set(d.seed) == set(seeds) and not d.duplicated(KEY).any()
    policies = {POLICY, "5Q frozen 5P"} if file == ABLATION else {POLICY, prev.POLICY, old.POLICY}
    assert set(d.policy) == policies and len(d) == len(seeds) * 2 * len(policies)
    assert d.groupby(KEY[:-1]).distance.nunique().eq(1).all()
    assert (d.width.eq(120) & d.robots.eq(3) & d.fire.eq("near")).all()
    assert d.fills.between(0, 6).all() and not d.loc[~d.mixed, "fills"].any()
    assert d.mana_used.eq(d.active_ticks + d.turn_cost).all()
    np.testing.assert_allclose(
        d.total, d.delivered + 20 * d.fills - 100 * d.burned - 0.1 * d.mana_used
    )
    q = d[d.policy == POLICY]
    assert q.minimum.min() >= 22
    assert not q[["burned", "zero", "depleted"]].to_numpy().any()
    assert q.reroutes.sum() > 0 and q.detections.ge(q.close).all()


@pytest.mark.parametrize("mode", ["mixed", "pick"])
def test_yield_replay(mode):
    src = (ROOT / f"docs/yield-{mode}.js").read_text(encoding="utf8")
    data = json.loads(src.split("=", 1)[1].strip().rstrip(";"))
    main, check, stress = map(pd.read_csv, [RESULTS, CHECK, REGRESSION])
    full = overview(main, check, stress)
    for key, historic in [("historyO", True), ("overview", False)]:
        assert data[key] == [r for r in full if (r["policy"] == old.POLICY) == historic]
    assert len(data["archive"]) == 160 and len(data["unseen"]) == 2 * len(HOLDOUT)
    mixed = mode == "mixed"
    ref = check[(check.mixed == mixed) & (check.policy != old.POLICY)].set_index(KEY).sort_index()
    web = pd.DataFrame(data["unseen"]).set_index(KEY).sort_index()
    pd.testing.assert_frame_equal(web, ref[web.columns], check_dtype=False)
    rows = main.set_index(KEY)
    for scene in data["scene"]["maps"][0]["cases"]:
        seed = scene["seed"]
        people = scene["people"]
        assert all(len(group) == 5 for group in people)
        for view in [data, data["baseline"]]:
            replay = view["runs"][f"120/near/{seed}/3"]
            metrics = replay["metrics"]
            expected = rows.loc[(seed, mixed, view["policy"])]
            assert all(
                metrics[k] == expected[k]
                for k in ["delivered", "fills", "mana_used", "total", "reroutes"]
            )
            for i, bot in enumerate(replay["robots"]):
                assert len(bot["energy"]) == 361 and min(bot["energy"]) >= 22
                for t, frame in enumerate(bot["frames"]):
                    pos = frame[0]
                    if pos is None:
                        continue
                    assert pos not in people[t]
                    assert all(pos != other["frames"][t][0] for other in replay["robots"][:i])
                    if t:
                        assert not any(
                            pos == a and bot["frames"][t - 1][0] == b
                            for a, b in zip(people[t - 1], people[t])
                        )
            for t, i, seen, before, step, path in replay["avoidance"]:
                frames = replay["robots"][i]["frames"]
                assert nearby(frames[t][0], people[t]) == tuple(seen)
                assert step == path[0] == frames[t + 1][0] and step != before
    assert evaluate(make_case(data["example"], mixed))["metrics"]["reroutes"] > 0


@pytest.mark.parametrize("seed,mixed", [(210056, False), (210190, False), (210190, True)])
def test_return_after_stockout_or_fast_front(seed, mixed):
    row = evaluate(make_case(seed, mixed))["metrics"]
    ref = pd.read_csv(REGRESSION).set_index(KEY).loc[(seed, mixed, POLICY)]
    assert not row["burned"] and not row["zero"]
    for field in ["mana_used", "delivered", "fills", "reroutes", "minimum"]:
        assert row[field] == ref[field]
