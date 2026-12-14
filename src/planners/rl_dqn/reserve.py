"""5L: score the energy of the whole basket before committing to a first stop."""

import numpy as np

from src.planners.rl_dqn.corridor import CorridorDispatch, CorridorVehicle
from src.simulation.fleet import MANA

POLICY = "5L Double-DQN"


class ReserveVehicle(CorridorVehicle):
    """Tighten both legs when the fire front is advancing rapidly toward the dock."""

    def actions(self, claimed=()):
        if not self.plan_config["alternate"]:
            return super().actions(claimed)
        # The optimistic calibration is capped at six ticks per cell.
        # Switch to five after a fast approach, including later departures.
        if not hasattr(self, "initial_distance"):
            self.initial_distance = min(
                abs(y - self.exit[0]) + abs(x - self.exit[1]) for y, x in self.case.frame(0)
            )
        approach = self.initial_distance - self.distance_to_fire(self.exit)
        if approach * 5 > self.tick and approach >= 2:
            self.fast_front = True
        pace = 5 if getattr(self, "fast_front", False) else 6
        self.plan_config = {**self.plan_config, "near_pace": pace, "door_budget": pace}
        return super().actions(claimed)


class ReserveDispatch(CorridorDispatch):
    def __init__(self, *args):
        super().__init__(*args)
        self.departures = {}
        self.forecasts = []

    def reward_state(self, r):
        # Reward completed work. Charge once per loss of the running minimum.
        low = min(r.mana, getattr(r, "lowest", MANA))
        r.lowest = low
        return (
            super().reward_state(r)
            + 0.55 * r.delivered
            + (0.8 if self.cfg["solo"] else 0.1) * r.filled
            - 3 * max(0, 24 - low)
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        rate = self.station.rate
        delay = sum((MANA - p.mana + rate - 1) // rate for p in [*self.station.line, r])
        features = []
        self.departures[r] = {}
        for a, (_, v, cost, count, extra) in zip(actions, est):
            charge = r.mode == "queue" and cost + self.cfg["buffer_ticks"] > r.mana
            wait = delay if charge else 0
            slack = r.limit - r.tick - cost - wait
            fill = a.slot in r.case.incoming
            features.append(
                [
                    wait / 40,
                    min(slack, MANA) / MANA,
                    float(self.cfg["solo"] and fill),
                    float(fill) * count / (3 + extra),
                    max(0, cost + self.cfg["buffer_ticks"] - r.mana) / MANA,
                    v / (10 + cost + wait),
                ]
            )
            self.departures[r][a.slot] = (cost, wait, slack)
        return np.column_stack((x, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost, wait, slack = self.departures[r][a.slot]
            if wait and slack < 0:
                bids[i] -= 2.0
            if a.slot in r.case.incoming and self.cfg["solo"]:
                bids[i] += self.cfg["match"] * x[i, 53]
            if r.mode == "queue" and distance > 25:
                bids[i] += self.cfg["density"] * x[i, 55]
        return bids

    def charge_scores(self, r, x):
        scores = super().charge_scores(r, x)
        if r.mode == "queue":
            cost, wait, slack = self.departures[r][r.goal.slot]
            self.forecasts.append([r.tick, r.number, r.mana, cost, wait, slack])
            if wait and slack >= 0:
                scores[1] += self.cfg["advance"]
            elif not wait:
                scores[1] -= self.cfg["skip"]
        return scores
