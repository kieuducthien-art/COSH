"""5W · finish a short task if the observed aisle still allows a safe return."""

import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.passage import ForecastVehicle, ForecastDispatch
from src.planners.rl_dqn.delivery import path_to

POLICY = "5W Double-DQN"


def continuation(r, face, lift):
    """A second opinion on a rejected stop. No future frames, no safety overrides."""
    cfg = r.plan_config
    if r.mode == "queue" or r.door < 8 or r.growth > cfg["growth_w"]:
        return None
    if r.distance_to_fire(r.position) < 4 or r.distance_to_fire(face) < 4:
        return None
    # A vehicle may finish a nearby task, never venture behind a closing front.
    approach = path_to(r.grid, r.position, face)
    if approach is None:
        return None
    work = len(approach) + lift
    if work > cfg["finish_w"] or any(int(r.front.field[p]) < 3 for p in approach):
        return None
    east = min(r.position[1], face[1]) > r.right and r.gap >= 7
    north = max(r.position[0], face[0]) < r.top and r.top >= 6
    # A long western return can be cut by a second front near the dock
    # even while the top row at the rack is clear. Preserve the original
    # recall when the last eastern aisle is narrow or the crossing is far.
    if cfg.get("protect_west", False) and not east and (r.gap < 7 or r.home[face] > 18):
        return None
    if not (east or north) or (r.top <= 3 and r.gap <= 8):
        return None
    _, need = r.estimate(face, lift)
    if need > min(r.limit - r.tick, r.mana - cfg["buffer_ticks"] - 4):
        return None
    slack, cell, _, _, path = r.forecast(face, lift)
    if not path or path[-1] != r.exit:
        return None
    # Delays behind pedestrians are expensive. Stress-test the egress with
    # faster spread, including two ticks of waiting bias.
    margin = min(
        (
            min(r.speed, cfg["pace_w"]) * int(r.front.field[p]) - work - k - 2
            for k, p in enumerate((face,) + path[:-1])
        ),
        default=-1,
    )
    if min(margin, slack) < cfg["reserve_w"] or not r.front.halo.isdisjoint(path):
        return None
    return min(slack, margin), work, cell, path


class FinishVehicle(ForecastVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.kept = []
        self.last_extension = -1

    def margin(self, face, lift):
        base = super().margin(face, lift)
        if not self.burned or base >= self.plan_config["fire_buffer"]:
            return base
        check = continuation(self, face, lift)
        if not check:
            return base
        margin, work, cell, path = check
        if (
            self.goal
            and self.goal.slot
            and self.goal.face == face
            and self.last_extension != self.tick
        ):
            self.kept.append([self.tick, self.number, self.goal.slot, work, round(margin, 2), cell])
            self.last_extension = self.tick
        return margin

    def actions(self, claimed=()):
        choices = super().actions(claimed)
        if not self.burned:
            return choices
        # Reject a long solo launch with no companion if there is little
        # slack to absorb a detour. Retain short, productive connections.
        if self.mode == "queue":
            candidates = [a for a in choices if a.slot]
            result = []
            for a in candidates:
                slack = self.margins[a.slot]
                if a.slot in self.case.incoming:
                    if self.tick > 12 and slack < self.plan_config["late_w"] and a.home >= 10:
                        continue
                elif a.home >= 14:
                    paired = any(
                        b.slot in self.case.items and b != a and manhattan(a.face, b.face) <= 6
                        for b in candidates
                    )
                    if (
                        not paired
                        and a.value < self.plan_config["solo_w"] * self.costs[a.slot][1]
                        and slack < 20
                    ):
                        continue
                result.append(a)
            if not result:
                self.costs[None] = self.estimate(self.exit, 0)
                return [self.return_action()]
            return result
        return choices


class FinishDispatch(ForecastDispatch):
    def reward_state(self, r):
        return (
            14 * r.delivered
            + 24 * r.filled
            - 1.9 * (r.busy + r.turn_cost)
            - 1.4 * r.waits
            - 155 * r.empty_count
            - 4500 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        features = []
        for a in actions:
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            service = a.steps + a.lift
            buffer = r.margins.get(a.slot, 0)
            reliability = min(1, max(0, buffer) / (service + 6))
            productive = r.working and not r.productive and not r.value
            chain = r.plans[a.slot]
            features.append(
                [
                    service / 40,
                    reliability,
                    int(productive),
                    a.value * reliability / (6 + extra),
                    int(a.slot in r.case.incoming) * reliability,
                    chain.saved * reliability / 100,
                    int(a.face[1] > r.right),
                    int(a.face[0] < r.top),
                ]
            )
        return np.column_stack((base, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        # The 5V bid routine reads the last two 5V columns.
        bids = super().adjust_bids(r, actions, est, x[:, :132], bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            work, confidence, empty, rate, fill, saved, _, _ = x[i, 132:]
            bids[i] += self.cfg["rate_w"] * (rate + 0.5 * saved) + self.cfg["finish_bonus"] * (
                empty * confidence - work
            )
            if a.slot in r.case.incoming:
                if self.cfg.get("urgency_w") and r.tick < 6:
                    # Serve a feasible but exposed carton early, saving dock-side
                    # cartons for a later departure. Prefer a nearby pick on the way.
                    chain = r.plans[a.slot]
                    urgency = min(1, a.home / 18) * min(1, r.margins[a.slot] / 12)
                    bids[i] += self.cfg["urgency_w"] * (urgency + min(1, chain.gain / 45))
                bids[i] += self.cfg["put_w"] * (fill + 1 / (1 + a.steps + a.lift))
            elif r.mode != "queue" and a.home <= r.home[r.position] and confidence >= 0.5:
                bids[i] += self.cfg["back_w"] * a.value / 40
        return bids
