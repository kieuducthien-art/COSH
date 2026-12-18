"""Conditional probability of completing the ordered suffix before returning."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from src.planners.rl_dqn.completion import observe, predict
from src.planners.rl_dqn.probability import ProbabilityDispatch

MODEL = Path(__file__).resolve().parents[3] / "data/checkpoints/sequence.npz"
FIELDS = (
    "launch",
    "fill",
    "time",
    "service",
    "home",
    "delay",
    "slack",
    "fire",
    "door",
    "growth",
    "cargo",
    "peers",
    "first_p",
    "count",
    "extra",
    "reserve",
    "gain",
    "tail_index",
    "claimed",
    "support",
)


def features(r, a, x):
    obs = observe(r, a, x)
    plan = r.plans[a.slot]
    return [
        *obs[:10],
        obs[14],
        obs[15],
        x[148],
        len(plan.tail),
        plan.detour / 30,
        min(40, plan.buffer) / 40,
        plan.gain / 100,
        x[141],
        sum(s in r.claimed_by for s in plan.tail),
        x[155],
    ]


@lru_cache
def weights():
    with np.load(MODEL) as z:
        return dict(z)


def conditional(x):
    return predict(x, weights())


class Record(ProbabilityDispatch):
    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        if not hasattr(r, "log_z"):
            r.log_z = {}
        for a, row in zip(actions, x):
            if a.slot and r.plans[a.slot].tail:
                r.log_z[r.tick, a.slot] = features(r, a, row)
        return x
