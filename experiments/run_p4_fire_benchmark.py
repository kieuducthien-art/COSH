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


def ranked_actions(env, actions, policy, model):
    """Return (action, score) in decision order, preserving ties in input order."""
    if policy == "Double-DQN":
        scores = model.scores(encode(env, actions))
    elif policy == "Utility":
        scores = [utility(a) for a in actions]
    else:
        # The baseline returns only after exhausting eligible picks.
        actions = [a for a in actions if a.slot] or actions
        return sorted(((a, a.steps + a.lift) for a in actions), key=lambda pair: pair[1])
    return sorted(zip(actions, scores), key=lambda pair: pair[1], reverse=True)


def evaluate(case, policy, model, trip_class=FireTrip):
    env = trip_class(case)
    started = perf_counter()
    while actions := env.actions():
        choice = ranked_actions(env, actions, policy, model)[0][0]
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
