"""Run seven policies on identical scenarios. A filtered run only prints its results."""
import argparse

import pandas as pd

from experiments.run_p4_fire_benchmark import (
    CHECKPOINT, HYBRID_RESULTS, POLICIES, RESULTS, ROOT, settings,
)
from experiments.train_p4c import WEIGHTS
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.trip import DIRECT, GUARDED, HYBRID
from src.simulation.env_warehouse_fire import Scenario
from src.simulation.runner import paired_runs

SUITE = ROOT / "results/p5_suite.csv"


def controllers():
    original = DoubleDQN.load(CHECKPOINT)
    direct = DoubleDQN.load(WEIGHTS)
    return {**dict.fromkeys((*POLICIES, HYBRID), original), DIRECT: direct, GUARDED: direct}


def run_suite(seed=None, width=None):
    cfg, layouts = settings()
    if seed is not None and not 0 <= seed < cfg["test_seeds"]:
        raise ValueError("Seed outside evaluation set")
    models = controllers()
    for layout in layouts:
        if width is not None and width != layout.floor.grid.cols:
            continue
        for i in range(cfg["test_seeds"]) if seed is None else [seed]:
            yield from paired_runs(Scenario(layout, cfg, i), models)


def check_controls(frame):
    extra = pd.read_csv(HYBRID_RESULTS)
    control = pd.concat([pd.read_csv(RESULTS), extra[extra.policy == HYBRID]])
    keys = ["map", "seed", "policy"]
    cols = ["status", "delivered", "ticks", "net", "replans", "expanded"]
    prev = control.set_index(keys)[cols].sort_index()
    current = frame[frame.policy.isin((*POLICIES, HYBRID))].set_index(keys)[cols].sort_index()
    pd.testing.assert_frame_equal(current, prev)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--width", type=int, choices=[60, 120])
    args = parser.parse_args()
    frame = pd.DataFrame(run_suite(args.seed, args.width))
    if args.seed is None and args.width is None:
        check_controls(frame)
        frame.to_csv(SUITE, index=False)
    print(frame.groupby(["map", "policy"])[["net", "delivered", "ticks", "expanded", "guard_nodes"]].mean())


if __name__ == "__main__":
    main()
