"""Train on D* Lite transitions only, preserving the original A* checkpoint."""
import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from src.planners.rl_dqn.trainer import train
from src.planners.trip import DIRECT
from src.simulation.env_warehouse_fire import FireTrip, Scenario

WEIGHTS = ROOT / "data/checkpoints/trip_dstar.npz"
HISTORY = ROOT / "results/p4c_training.csv"


def main():
    cfg, layouts = settings()
    if cfg["train_start"] < cfg["test_seeds"]:
        raise ValueError("Training and evaluation seed ranges overlap")
    history = []
    episodes = (FireTrip(Scenario(layouts[i % len(layouts)], cfg, cfg["train_start"] + i))
                for i in range(cfg["train_episodes"]))
    model = train(episodes, cfg, policy=DIRECT, history=history)
    model.save(WEIGHTS)
    pd.DataFrame(history).to_csv(HISTORY, index=False)
    print(len(history), "D* Lite episodes,", model.updates, "updates")


if __name__ == "__main__":
    main()
