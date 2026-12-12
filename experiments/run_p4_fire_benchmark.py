"""Run the paired benchmark from the repository root with python -m experiments.run_p4_fire_benchmark."""
import json
from time import perf_counter

import pandas as pd

from experiments.run_p3_dynamic_kho import ROOT, load_cases
from src.planners.rl_dqn.features import encode
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.trainer import train
from src.planners.utility_search import utility
from src.simulation.env_warehouse_fire import FireTrip, Scenario

POLICIES = ("A*", "D* Lite", "Utility", "Double-DQN")
CHECKPOINT = ROOT / "data/checkpoints/trip_dqn.npz"
RESULTS = ROOT / "results/p4_3d.csv"


def settings():
    cfg, layouts = load_cases()
    cfg.update(json.loads((ROOT / "configs/p4_warehouse_fire.yaml").read_text(encoding="utf-8")))
    return cfg, layouts


def evaluate(case, policy, model, trip_class=FireTrip):
    env = trip_class(case)
    started = perf_counter()
    while actions := env.actions():
        if policy == "Double-DQN":
            choice = actions[model.scores(encode(env, actions)).argmax()]
        elif policy == "Utility":
            choice = max(actions, key=utility)
        else:
            picks = [a for a in actions if a.slot]
            choice = min(picks, key=lambda a: a.steps + a.lift) if picks else actions[0]
        env.execute(choice, policy)
    return env, (perf_counter() - started) * 1000


def benchmark(cfg, layouts, model):
    for layout in layouts:
        grid = layout.floor.grid
        for seed in range(cfg["test_seeds"]):
            case = Scenario(layout, cfg, seed)
            case.frame(case.limit)  # generation is excluded from every timing
            for policy in POLICIES:
                env, ms = evaluate(case, policy, model)
                yield dict(map=f"{grid.cols}×{grid.rows}×3", seed=seed, policy=policy,
                           status=env.status, delivered=env.delivered, ticks=env.tick,
                           net=round(env.score, 4), replans=env.replans, expanded=env.expanded,
                           ms=round(ms, 3))


if __name__ == "__main__":
    config, warehouses = settings()
    episodes = (FireTrip(Scenario(warehouses[i % 2], config, config["train_start"] + i))
                for i in range(config["train_episodes"]))
    trained = train(episodes, config)
    trained.save(CHECKPOINT)
    print("Training updates:", trained.updates, flush=True)
    frame = pd.DataFrame(benchmark(config, warehouses, DoubleDQN.load(CHECKPOINT)))
    frame.to_csv(RESULTS, index=False, encoding="utf-8")
    print(frame.groupby(["map", "policy"])[["net", "delivered", "ticks", "expanded", "ms"]].mean())
