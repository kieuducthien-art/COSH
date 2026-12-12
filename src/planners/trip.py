"""Compose a target selector with a shortest-path planner for each trip leg."""
from dataclasses import dataclass

from .base_planner import FreshAStar
from .incremental import DStarLite
from .rl_dqn.features import encode
from .utility_search import utility


@dataclass(frozen=True)
class TripPlanner:
    selector: str
    incremental: bool = False

    def navigator(self, grid, start, goal, on_expand=None):
        if self.incremental:
            return DStarLite(grid, start, goal, on_expand=on_expand)
        return FreshAStar(grid, goal, on_expand=on_expand)

    def rank(self, env, actions, model=None):
        """Stable order keeps ties reproducible across navigators."""
        if self.selector == "nearest":
            picks = [a for a in actions if a.slot] or actions
            return sorted(((a, a.steps + a.lift) for a in picks), key=lambda pair: pair[1])
        if self.selector == "utility":
            scores = [utility(a) for a in actions]
        elif self.selector == "q":
            scores = model.scores(encode(env, actions))
        else:
            raise ValueError(f"Unknown target selector {self.selector}")
        return sorted(zip(actions, scores), key=lambda pair: pair[1], reverse=True)


HYBRID = "DQN + D*"
DIRECT = "DQN 4C"
GUARDED = "4C + Guard"
PLANNERS = {
    "A*": TripPlanner("nearest"),
    "D* Lite": TripPlanner("nearest", incremental=True),
    "Utility": TripPlanner("utility"),
    "Double-DQN": TripPlanner("q"),
    HYBRID: TripPlanner("q", incremental=True),
    DIRECT: TripPlanner("q", incremental=True),
    GUARDED: TripPlanner("q", incremental=True),
}
