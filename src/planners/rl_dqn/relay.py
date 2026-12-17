"""5M: coordinate early putaways and threatened pickups for three vehicles."""

import numpy as np

from src.core.heuristics import manhattan
from src.planners.rl_dqn.reserve import ReserveDispatch, ReserveVehicle
from src.simulation.fleet import MANA

POLICY = "5M Double-DQN"


def crossing_limit(initial, frame):
    """Detect rapid spread in both directions across the upper approach."""
    if not initial or len(frame) < 5:
        return None
    y, x = next(iter(initial))
    ys, xs = zip(*frame)
    if min(ys) <= 4 and min(ys) < y and max(ys) - min(ys) >= 3 and max(xs) > x:
        return max(xs)
    return None


class RelayVehicle(ReserveVehicle):
    """Recheck the time to the dock before extending a completed putaway."""

    cutoff = None

    def margin(self, face, lift):
        if self.cutoff is not None and face[1] <= self.cutoff:
            return -1000
        # Do not take a loaded vehicle farther from the dock when a
        # widening band of fire borders its upper return aisle.
        if (
            self.plan_config["alternate"]
            and self.value
            and face[1] < self.position[1]
            and self.position[0] <= 4
            and self.front.tick == self.tick
        ):
            x = self.position[1]
            for row in self.front.field[:5, x:]:
                blocked = row == 0
                if np.any(blocked[:-2] & blocked[1:-1] & blocked[2:]):
                    return -1000
        return super().margin(face, lift)

    def actions(self, claimed=()):
        actions = super().actions(claimed)
        if (
            self.plan_config["alternate"]
            and self.mode == "queue"
            and self.tick >= 10
            and len(self.case.frame(10)) >= 10
            and len(self.burned) >= self.tick
            and self.distance_to_fire(self.exit) <= 12
        ):
            # A rapidly growing fire near the dock shortens the next trip window.
            budget = 3 * self.distance_to_fire(self.exit)
            return [a for a in actions if not a.slot or a.steps + a.lift + a.home <= budget] or [
                self.return_action()
            ]
        if self.mode != "fill" or not self.plan_config["alternate"]:
            return actions
        distance = self.distance_to_fire(self.exit)
        if distance > 9 or distance >= self.initial_distance:
            return actions
        allowed = [a for a in actions if not a.slot or a.steps + a.lift + a.home <= 3 * distance]
        return allowed or [self.return_action()]


class RelayDispatch(ReserveDispatch):
    def __init__(self, *args):
        super().__init__(*args)
        self.peers = ()

    def step(self, case, t, fleet, live, entering):
        # In deployment only, check the first capacity interval for rapid growth.
        if isinstance(fleet[0], RelayVehicle) and self.cfg["alternate"] and 0 < t <= 10:
            limit = crossing_limit(case.frame(0), case.frame(t))
            if limit is not None:
                for r in fleet:
                    r.cutoff = limit
        super().step(case, t, fleet, live, entering)

    def reward_state(self, r):
        # Only completed putaways earn this bonus. Returning a carton earns none.
        early = sum((r.limit - t) / r.limit for t in r.fill_positions)
        return super().reward_state(r) + 0.8 * r.delivered + 0.45 * r.filled + 8 * early

    def offers_for(self, r, actions, live, distance):
        self.peers = tuple(p.goal.face for p in live if p is not r and p.goal and p.goal.slot)
        return super().offers_for(r, actions, live, distance)

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        left = len(r.run.memory.cartons)
        extra_features = []
        for a, (_, value, cost, count, detour) in zip(actions, est):
            fill = a.slot in r.case.incoming
            outbound = value - int(fill) * self.cfg["fill_credit"]
            # Prefer distant picks before their aisles close; never read future frames.
            urgency = min(2, a.home / (6 + a.fire))
            margin = min(1, max(0, r.margins.get(a.slot, 100)) / 100)
            separation = min([manhattan(a.face, p) for p in self.peers] + [24]) / 24
            need = left / max(1, (r.limit - r.tick) / 60)
            early = fill * (r.limit - r.tick) / r.limit
            extra_features.append(
                [
                    fill * min(2, need),
                    early,
                    fill * count / (3 + detour),
                    outbound / (10 + cost),
                    urgency * a.value / 50,
                    separation,
                    (1 - margin) * a.value / 50,
                    (r.mana - cost - self.cfg["buffer_ticks"]) / MANA * count / 3,
                ]
            )
        return np.column_stack((x, extra_features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        far = not self.cfg["alternate"]
        for i, (a, (_, value, cost, count, detour)) in enumerate(zip(actions, est)):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            if fill:
                if far:
                    # The first departures can serve distant goods. Once the
                    # second wave starts, secure one putaway on each departure.
                    bids[i] += self.cfg["prefix"] + self.cfg["on_way"] * x[i, 58]
                    if r.tick >= self.cfg["fill_by"]:
                        bids[i] += self.cfg["backlog"]
                else:
                    bids[i] += self.cfg["quick"] * 12 / (12 + a.steps + a.lift)
            elif far and r.grid.cols == 60 and distance > 25:
                bids[i] += (
                    self.cfg["urgent"]
                    * (x[i, 60] + 0.5 * x[i, 62])
                    * (1 if r.mode == "queue" else 0.45)
                )
            if far:
                bids[i] += self.cfg["separate"] * x[i, 61]
        return bids
