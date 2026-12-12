"""Run the paired benchmark from the repository root with python -m experiments.run_p4_fire_benchmark."""
import argparse
import json
from time import perf_counter

import pandas as pd

from experiments.run_p3_dynamic_kho import ROOT, load_cases
from src.planners.trip import HYBRID, PLANNERS
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.trainer import train
from src.simulation.env_warehouse_fire import FireTrip, Scenario

POLICIES = ("A*", "D* Lite", "Utility", "Double-DQN")
CHECKPOINT = ROOT / "data/checkpoints/trip_dqn.npz"
RESULTS = ROOT / "results/p4_3d.csv"
HYBRID_RESULTS = ROOT / "results/p4_hybrid.csv"


def settings():
    cfg, layouts = load_cases()
    cfg.update(json.loads((ROOT / "configs/p4_warehouse_fire.yaml").read_text(encoding="utf-8")))
    return cfg, layouts


def ranked_actions(env, actions, policy, model):
    """Return (action, score) in decision order, preserving ties in input order."""
    return PLANNERS[policy].rank(env, actions, model)


def evaluate(case, policy, model, trip_class=FireTrip):
    env = trip_class(case)
    started = perf_counter()
    while actions := env.actions():
        choice = ranked_actions(env, actions, policy, model)[0][0]
        env.execute(choice, policy)
    return env, (perf_counter() - started) * 1000


def benchmark(cfg, layouts, model, policies=POLICIES):
    for layout in layouts:
        grid = layout.floor.grid
        for seed in range(cfg["test_seeds"]):
            case = Scenario(layout, cfg, seed)
            case.frame(case.limit)  # generation is excluded from every timing
            for policy in policies:
                env, ms = evaluate(case, policy, model)
                yield dict(map=f"{grid.cols}×{grid.rows}×3", seed=seed, policy=policy,
                           status=env.status, delivered=env.delivered, ticks=env.tick,
                           net=round(env.score, 4), replans=env.replans, expanded=env.expanded,
                           ms=round(ms, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hybrid", action="store_true",
                        help="Compare A* and D* Lite under the same saved Double-DQN checkpoint")
    args = parser.parse_args()
    config, warehouses = settings()
    if args.hybrid:
        policies, output = ("Double-DQN", HYBRID), HYBRID_RESULTS
    else:
        policies, output = POLICIES, RESULTS
        episodes = (FireTrip(Scenario(warehouses[i % 2], config, config["train_start"] + i))
                    for i in range(config["train_episodes"]))
        trained = train(episodes, config)
        trained.save(CHECKPOINT)
        print("Training updates:", trained.updates, flush=True)
    frame = pd.DataFrame(benchmark(config, warehouses, DoubleDQN.load(CHECKPOINT), policies))
    if args.hybrid:
        original = pd.read_csv(RESULTS)
        def baseline(df):
            return df.loc[df.policy == "Double-DQN"].drop(columns="ms").reset_index(drop=True)
        pd.testing.assert_frame_equal(baseline(frame), baseline(original))
    frame.to_csv(output, index=False, encoding="utf-8")
    print(frame.groupby(["map", "policy"])[["net", "delivered", "ticks", "expanded", "ms"]].mean())


if __name__ == "__main__":
    main()
