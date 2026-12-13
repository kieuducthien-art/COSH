"""5K: evaluate a second shortest corridor and the cost of postponing a job."""

from functools import lru_cache

import numpy as np

from src.planners.rl_dqn.balanced import BalancedDispatch
from src.planners.rl_dqn.delivery import DeliveryVehicle, path_to
from src.simulation.fleet import MANA

POLICY = "5K Double-DQN"


@lru_cache(maxsize=4096)
def reverse_path(grid, start, end):
    """Another shortest-path tie order on the undirected aisle graph."""
    if start == end:
        return ()
    path = path_to(grid, end, start)
    if path is None:
        return None
    return tuple(reversed(path[:-1])) + (end,)


class CorridorVehicle(DeliveryVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.corridors = []
        self.proposal = None

    def commit(self, dest, mode):
        if self.proposal and self.proposal[0] == dest and self.proposal[1] == mode:
            self.corridors.append([self.tick, self.number, mode, int(self.proposal[2])])
        self.proposal = None
        super().commit(dest, mode)

    def alternative(self, face, lift):
        # Screen both directions and the service time using only current fire.
        field = self.front.field
        pace = self.plan_config["near_pace"] if field[self.exit] <= 25 else 6

        def best(start, end, offset, back):
            paths = (path_to(self.grid, start, end), reverse_path(self.grid, start, end))

            def margin(path):
                points = path[:-1] if back else path
                return min(
                    (pace * int(field[p]) - t for t, p in enumerate(points, offset + 1)),
                    default=1000,
                )

            return max(
                ((margin(path), path) for path in paths if path is not None),
                key=lambda x: x[0],
                default=(-1000, ()),
            )

        forward, out = best(self.position, face, 0, False)
        service = len(out) + lift
        backward, home = best(face, self.exit, service, True)
        score = min(forward, pace * int(field[face]) - service, backward)
        return score, out, home

    def margin(self, face, lift):
        normal = super().margin(face, lift)
        cfg = self.plan_config
        if normal >= cfg["fire_buffer"] or not cfg["alternate"]:
            return normal
        score, _, _ = self.alternative(face, lift)
        return max(normal, score - cfg["extra_margin"])

    def propose(self, policy, forbidden):
        a = self.goal
        if self.plan_config["alternate"] and a and self.position != a.face:
            if a.slot:
                lift = max(0, a.lift - self.lifting)
                if super().margin(a.face, lift) < self.plan_config["fire_buffer"]:
                    score, path, _ = self.alternative(a.face, lift)
                    if (
                        score >= self.plan_config["fire_buffer"] + self.plan_config["extra_margin"]
                        and path
                        and path[0] not in forbidden
                        and path[0] not in self.front.halo
                    ):
                        self.path = None
                        self.proposal = (path[0], "go", score)
                        return path[0], "go"
            else:
                # Prefer the safer of the two equal length routes on return.
                score, _, back = self.alternative(self.position, 0)
                direct = path_to(self.grid, self.position, self.exit)
                if (
                    back
                    and back != direct
                    and score >= self.plan_config["fire_buffer"]
                    and back[0] not in forbidden
                    and back[0] not in self.front.halo
                ):
                    self.path = None
                    self.proposal = (back[0], "home", score)
                    return back[0], "home"
        return super().propose(policy, forbidden)


class CorridorDispatch(BalancedDispatch):
    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        features = []
        for a, (_, _, cost, _, extra) in zip(actions, est):
            duration = a.steps + a.lift + a.home
            features.append(
                [
                    (r.mana - cost - self.cfg["buffer_ticks"]) / MANA,
                    max(0, duration - r.home[r.position]) / MANA,
                    min(1, a.home / (8 + a.fire)),
                    (a.slot in r.case.incoming) * max(0, 1 - extra / 15),
                ]
            )
        return np.column_stack((x, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for j, a in enumerate(actions):
            if not a.slot:
                continue
            if a.slot in r.case.incoming:
                bids[j] += self.cfg["pairing"] * x[j, 49]
            elif distance > 25 and r.mode == "queue":
                # Prioritise far jobs that could disappear before another trip.
                bids[j] += self.cfg["priority"] * x[j, 48] * a.value / 50
        return bids
