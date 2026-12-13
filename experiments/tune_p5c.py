"""Two-stage selection on unseen validation shifts. No 5B test scores enter selection."""
import json

import pandas as pd

from experiments.run_p4_fire_benchmark import ROOT, settings
from experiments.run_p5_fleet import CONFIG, summarize
from experiments.train_p5c import PARAMS, WEIGHTS
from src.planners.rl_dqn.model import DoubleDQN
from src.planners.rl_dqn.team import AUTO, MATCH, Team
from src.simulation.fleet import shift_case, simulate

VALIDATION = ROOT / "results/p5c_validation.csv"
SELECTED = ROOT / "configs/p5c_selected.json"


def tune():
    cfg, layouts = settings()
    hp = json.loads(PARAMS.read_text(encoding="utf8"))
    params = json.loads(CONFIG.read_text(encoding="utf8"))
    model = DoubleDQN.load(WEIGHTS)
    v = hp["validation_start"]
    assert v >= hp["train_start"] + hp["episodes"] and v >= params["seeds"]
    rows = []
    for policy, grid in [(MATCH, hp["assignment_grid"]), (AUTO, hp["limit_grid"])]:
        for number, values in enumerate(grid):
            if policy == MATCH:
                hp["productivity"], hp["crowding"] = values
            else:
                hp["door_distances"] = values
            for layout in layouts:
                for zone in (params["fires"] if policy == MATCH else ["near"]):
                    for seed in range(v, v+hp["validation_seeds"]):
                        case = shift_case(layout, cfg, seed, zone, params["ticks"])
                        team = Team(model, hp, policy)
                        robots = simulate(case, policy, model, 3, dispatcher=team)
                        rows.append(dict(candidate=number, **summarize(case, robots, zone, policy)))
            print(policy, values, len(rows), flush=True)
        result = pd.DataFrame(rows)
        scores = result[result.policy == policy].groupby("candidate").net.mean()
        winner = grid[scores.idxmax()]
        if policy == MATCH:
            hp["productivity"], hp["crowding"] = winner
        else:
            hp["door_distances"] = winner
        print("Means:", scores.tolist(), "selected:", winner, flush=True)
    result.to_csv(VALIDATION, index=False)
    selection = {k: hp[k] for k in ("productivity", "crowding", "door_distances")}
    SELECTED.write_text(json.dumps(selection, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    tune()
