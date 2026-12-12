"""Return corridor, independent training and paired-run checks."""
import json

import numpy as np
import pandas as pd
import pytest

from experiments.run_p4_fire_benchmark import CHECKPOINT, ROOT, settings
from experiments.run_p5_suite import SUITE, check_controls, controllers, run_suite
from experiments.train_p4c import HISTORY, WEIGHTS
from src.core.graph import GridMap
from src.planners.return_guard import assess
from src.planners.trip import DIRECT, GUARDED, HYBRID
from src.simulation.env_warehouse_fire import Scenario
from src.simulation.runner import evaluate


def test_guard_accounts_for_lift_and_cut_corridor():
    grid = GridMap(2, 5, frozenset((1, i) for i in range(5)))
    args = grid, (0, 2), (0, 4), (0, 0)
    assert assess(*args, {(0, 1)}, 1, 40, .12, 2).reason == "cut"
    assert assess(*args, {(0, 3)}, 1, 40, .12, 2).reason == "approach"
    assert assess(*args, set(), 2, 10, .12, 2).reason == "deadline"
    assert assess(*args, set(), 1, 10, .12, 2).margin == 1
    assert assess(*args, {(1, 4)}, 1, 50, .12, 2).reason == "pass"
    assert assess(*args, {(1, 4)}, 6, 50, .12, 2).reason == "spread"


def test_training_split_and_models():
    config, _ = settings()
    history = pd.read_csv(HISTORY)
    assert len(history) == config["train_episodes"]
    assert set(history.policy) == {DIRECT}
    assert history.seed.min() >= config["test_seeds"]
    assert history.seed.is_unique and history.updates.is_monotonic_increasing
    assert history.updates.iloc[-1] > 0
    assert set(history.width) == {60, 120}
    assert WEIGHTS != CHECKPOINT
    models = controllers()
    assert models[DIRECT] is models[GUARDED]
    assert not np.array_equal(models[DIRECT].online[0], models[HYBRID].online[0])


def test_guard_no_future_access():
    cfg, layouts = settings()
    model = controllers()[GUARDED]
    first = Scenario(layouts[1], cfg, 46)
    second = Scenario(layouts[1], cfg, 46)
    second.frame(second.limit)
    a, b = [evaluate(case, GUARDED, model)[0] for case in (first, second)]
    assert a.trace == b.trace and a.guard_events == b.guard_events
    assert len(first.frames) == a.tick + 1
    assert any(e["changed"] and e["chosen"] is None for e in a.guard_events)


@pytest.mark.parametrize("width,seed", [(60, 12), (120, 46)])
def test_reproduce_one_pair(width, seed):
    df = pd.read_csv(SUITE)
    rows = pd.DataFrame(run_suite(seed=seed, width=width))
    expected = df[(df.seed == seed) & df["map"].str.startswith(f"{width}×")]
    pd.testing.assert_frame_equal(rows.drop(columns="ms"), expected.drop(columns="ms").reset_index(drop=True))


def test_layer5_replay_data():
    df = pd.read_csv(SUITE)
    check_controls(df)
    assert len(df) == 700
    lookup = df.set_index(["map", "seed", "policy"])
    assert lookup.index.is_unique
    payload = (ROOT / "docs/replays.js").read_text(encoding="utf-8")
    data = json.loads(payload.removeprefix("const warehouseData = ").strip().removesuffix(";"))
    seen = set()
    for layout in data["maps"]:
        for i, case in enumerate(layout["cases"]):
            for name, key in ((DIRECT, "direct"), (GUARDED, "guarded")):
                run = case[key]
                assert len(run["modes"]) == len(run["path"])-1 < len(case["human"])
                assert sum(a["nodes"] for a in run["analysis"]) == run["expanded"]
                events = []
                for decision, detail in zip(run["choices"], run["analysis"], strict=True):
                    if "guard" in detail:
                        event = detail["guard"]
                        assert decision[0] == event["tick"] and decision[1] == event["chosen"]
                        assert event["changed"] == (event["chosen"] != event["target"])
                        events.append(event)
                if i < len(data["traps"]):
                    continue
                index = (layout["name"], i-len(data["traps"]), name)
                seen.add(index)
                row = lookup.loc[index]
                assert row.guard_nodes == sum(e["nodes"] for e in events)
                assert row.changes == sum(e["changed"] for e in events)
                assert row.checks == sum(e["checks"] for e in events)
                assert row.ticks == len(run["modes"])
                for col in ("status", "delivered", "net", "replans", "expanded"):
                    assert run[col] == row[col]
    assert len(seen) == 200
