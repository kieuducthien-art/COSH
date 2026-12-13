"""Learn a shared action value function from multi-robot shifts on training seeds."""
from collections import deque
import json

import numpy as np
import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from experiments.run_p5_fleet import CONFIG, summarize
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.team import MATCH, TEAM_FEATURES, Team
from src.simulation.fleet import shift_case, simulate

WEIGHTS = ROOT / "data/checkpoints/team_dqn.npz"
HISTORY = ROOT / "results/p5c_training.csv"
PARAMS = ROOT / "configs/p5c_team.json"


def train():
    cfg, layouts = settings()
    env = json.loads(CONFIG.read_text(encoding="utf8"))
    hp = json.loads(PARAMS.read_text(encoding="utf8"))
    assert hp["train_start"] >= env["seeds"]
    net = DoubleDQN(hp["seed"], hidden=64, inputs=len(TEAM_FEATURES))
    rng = np.random.default_rng(hp["seed"])
    buffer, records = deque(maxlen=6000), []
    for i in range(hp["episodes"]):
        layout, zone = layouts[i%2], env["fires"][(i//2)%2]
        case = shift_case(layout, cfg, hp["train_start"]+i, zone, env["ticks"])
        epsilon = max(.06, .8-i/hp["episodes"])
        team = Team(net, hp, MATCH, rng, epsilon)
        robots = simulate(case, MATCH, net, 3, dispatcher=team)
        metrics = summarize(case, robots, zone, MATCH)
        buffer.extend(team.samples)
        if len(buffer) >= hp["batch_size"]:
            for _ in range(len(team.samples)):
                batch = [buffer[j] for j in rng.integers(len(buffer), size=hp["batch_size"])]
                net.learn(batch, hp["gamma"], hp["rate"])
                if net.updates % hp["sync"] == 0:
                    net.sync()
        records.append(dict(episode=i+1, transitions=len(team.samples), updates=net.updates,
                            epsilon=round(epsilon, 5), **metrics))
        if (i+1)%20 == 0:
            print(i+1, net.updates, flush=True)
    net.save(WEIGHTS)
    pd.DataFrame(records).to_csv(HISTORY, index=False)


if __name__ == "__main__":
    train()
