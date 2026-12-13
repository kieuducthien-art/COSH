"""5J: compare every putaway to the best available outbound basket."""

import numpy as np

from src.planners.rl_dqn.paired import PairedDispatch
from src.simulation.fleet import MANA

POLICY = "5J Double-DQN"


class BalancedDispatch(PairedDispatch):
    def reward_state(self, r):
        # A small complementary reward only for completed work on both flows.
        return super().reward_state(r) + 0.35 * min(r.delivered, r.filled)

    def assignment_features(self, r, actions, est, x):
        picks = [e for a, e in zip(actions, est) if a.slot in r.case.items]
        _, v0, c0, _, _ = max(picks, default=(0, 0, 0, 0, 0))
        more = []
        for a, (_, v, cost, _, extra) in zip(actions, est):
            fill = a.slot in r.case.incoming
            outbound = v - int(fill) * self.cfg["fill_credit"]
            # Compare the whole basket, not just the first SKU.
            more.append(
                [
                    (outbound - v0) / 150,
                    (cost - c0) / MANA,
                    (r.mana - cost) / MANA,
                    min(1, (r.limit - r.tick - cost) / MANA),
                    int(bool(picks) and fill),
                    min(r.delivered, r.filled) / 120,
                ]
            )
        return np.column_stack((x, more))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        for j, (a, (_, value, cost, count, extra)) in enumerate(zip(actions, est)):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            v = value - int(fill) * self.cfg["fill_credit"]
            # High-value baskets are worth a longer trip. Avoid surrendering
            # valuable outbound stops for a carton that is easy to stage.
            bids[j] += self.cfg["basket_weight"] * v / 100
            if x[j, 44]:
                # When another robot is on the floor, prefer a quick putaway
                # while other vehicles cover outbound orders.
                if x[j, 21] > 0:
                    bids[j] += self.cfg.get("peer_fill", 0) * 12 / (12 + a.steps + a.lift)
                bids[j] += self.cfg["balance"] * min(0, x[j, 40] * 1.5)
                bids[j] -= self.cfg["time_weight"] * max(0, x[j, 41]) * 2
            if r.mode == "queue" and cost + self.cfg["buffer_ticks"] > r.mana:
                bids[j] -= 0.25
        return bids
