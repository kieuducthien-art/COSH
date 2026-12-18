"""Estimate same-trip fulfillment using only features visible at dispatch."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from src.planners.rl_dqn.accept import AcceptanceDispatch

MODEL = Path(__file__).resolve().parents[3] / "data/checkpoints/completion.npz"
FIELDS = (
    "at_dock",
    "fill",
    "tick",
    "service",
    "home",
    "delay",
    "slack",
    "fire",
    "door",
    "growth",
    "top",
    "gap",
    "north_load",
    "east_load",
    "cargo",
    "peers",
    "index",
    "narrow",
)


def observe(r, a, x):
    y, col = r.origin
    work = a.steps + a.lift
    west = a.face[1] < col
    south = a.face[0] > y
    return [
        int(r.mode == "queue"),
        int(a.slot in r.case.incoming),
        r.tick / 40,
        work / 30,
        a.home / 30,
        r.delays.get(a.slot, 0) / 5,
        min(40, r.margins.get(a.slot, 0)) / 40,
        min(a.fire, 24) / 24,
        min(24, r.door) / 24,
        r.growth / 10,
        min(18, r.top) / 18,
        min(18, r.gap) / 18,
        min(3, (work + a.face[0] + max(0, r.right - a.face[1]) + 2) / (4 * max(1, r.top)))
        if west
        else 0,
        min(3, (work + max(0, a.home - y)) / (4 * max(1, r.gap))) if south else 0,
        r.value / 100,
        float(x[21]),
        float(x[140]),
        int(west and r.top <= 6 or south and r.gap <= 6),
    ]


class RecordDispatch(AcceptanceDispatch):
    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        if not hasattr(r, "snapshots"):
            r.snapshots = {}
        for a, row in zip(actions, x):
            if a.slot:
                r.snapshots[r.tick, a.slot] = observe(r, a, row)
        return x


@lru_cache
def weights():
    with np.load(MODEL) as z:
        return dict(z)


def predict(x, model=None):
    params = weights() if model is None else model
    scaled = np.clip((np.asarray(x) - params["mean"]) / params["scale"], -4, 4)
    z = np.tanh(scaled @ params["w"] + params["b"]) @ params["v"] + params["c"]
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))
