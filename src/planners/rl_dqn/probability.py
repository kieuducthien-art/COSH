"""5Y. Probability-weighted incremental bids and coordinated outbound reservations."""

from itertools import combinations
import numpy as np
from src.core.heuristics import manhattan
from src.planners.rl_dqn.completion import observe, predict
from src.planners.rl_dqn.accept import AcceptanceDispatch, AcceptanceVehicle

POLICY = "5Y Double-DQN"


def support(jobs, utilities, plans, free, penalty):
    """Best compatible team score per first job. Other two stops are tentative."""
    scores = np.zeros(len(jobs))
    if free < 2:
        return scores
    # Only the leading alternatives are relevant for a dock with one release per tick.
    ranked = sorted((i for i, a in enumerate(jobs) if a.slot), key=lambda i: -utilities[i])[:10]

    def conflict(i, j):
        a, b = jobs[i], jobs[j]
        ta, tb = plans[a.slot].tail, plans[b.slot].tail
        shared = int(a.slot in tb or b.slot in ta) + len(set(ta) & set(tb))
        return penalty * (shared + max(0, 1 - manhattan(a.face, b.face) / 6))

    for i, a in enumerate(jobs):
        if not a.slot:
            continue
        rest = [j for j in ranked if jobs[j].slot != a.slot]
        for size in range(1, min(free - 1, len(rest)) + 1):
            for peers in combinations(rest, size):
                value = sum(utilities[j] - conflict(i, j) for j in peers)
                if size == 2:
                    value -= conflict(*peers)
                scores[i] = max(scores[i], value)
    return scores


class ProbabilityVehicle(AcceptanceVehicle):
    def __init__(self, *args):
        super().__init__(*args)
        self.projections = {}
        self.chosen = []

    def actions(self, claimed=()):
        jobs = super().actions(claimed)
        if self.mode != "queue" or not jobs[0].slot:
            return jobs
        # Avoid speculative deep departures after the first wave. Do not
        # constrain short return pickups already on the floor.
        kept = []
        for a in jobs:
            if not a.slot:
                continue
            if self.tick >= 12 and a.home >= 16 and self.door <= 12:
                continue
            if self.tick >= 16 and self.gap <= 8 and a.face[0] > self.origin[0] and a.home >= 15:
                continue
            kept.append(a)
        return kept + [self.return_action()]

    def assign(self, a, strategy):
        if a.slot and (self.tick, a.slot) in self.projections:
            self.chosen.append(
                [self.tick, self.number, a.slot, *self.projections[self.tick, a.slot]]
            )
        super().assign(a, strategy)


class ProbabilityDispatch(AcceptanceDispatch):
    def reward_state(self, r):
        return (
            19 * r.delivered
            + 30 * r.filled
            - 2.35 * (r.busy + r.turn_cost)
            - 2 * r.waits
            - 250 * r.empty_count
            - 6500 * (r.mode in ("burn", "off", "empty"))
        )

    def offers_for(self, r, actions, live, distance):
        self.free = max(1, 3 - len(live)) if r.mode == "queue" else 1
        return super().offers_for(r, actions, live, distance)

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        prob = predict([observe(r, a, row) for a, row in zip(actions, x)])
        values = []
        for i, a in enumerate(actions):
            if not a.slot:
                values.append([0.0] * 7)
                continue
            p = float(prob[i])
            tail = r.plans[a.slot]
            gain = sum(r.case.items[s][1] for s in tail.tail)
            expected = p * (a.value + x[i, 141] * gain)
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            rate = expected / (10 + extra + tail.detour)
            risk = (1 - p) * extra
            fill = int(a.slot in r.case.incoming)
            values.append(
                [
                    p,
                    p * a.value / 50,
                    expected / 100,
                    rate,
                    risk / 40,
                    p * fill,
                    int(a.slot in self.claims),
                ]
            )
        features = np.array(values)
        utility = (
            features[:, 1]
            + features[:, 2]
            + features[:, 3]
            + features[:, 5]
            - features[:, 4]
            - features[:, 6]
        )
        other = support(actions, utility, r.plans, self.free, self.cfg["overlap_y"])
        for i, a in enumerate(actions):
            if a.slot:
                r.projections[r.tick, a.slot] = [
                    round(float(prob[i]), 6),
                    round(float(other[i]), 3),
                    self.free,
                ]
        return np.column_stack((x, features, other / 10))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        # All learned values remain in the final bid. The support term
        # prices competing stops while the dock admits the team sequentially.
        bids = super().adjust_bids(r, actions, est, x[:, :148], bids, distance)
        cfg = self.cfg
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            p, first, total, rate, risk, fill, claimed, support_score = x[i, 148:]
            bids[i] += (
                cfg["weight_y"] * (2 * first + total + rate + fill)
                + cfg["team_y"] * support_score * 10
            )
            bids[i] -= cfg["waste_y"] * risk + claimed * 3
            if r.mode == "queue":
                cutoff = cfg["min_fill_y"] if a.slot in r.case.incoming else cfg["min_pick_y"]
                if p < cutoff:
                    bids[i] -= 150
            if a.slot in r.case.incoming:
                bids[i] += cfg["restock_y"] * p / (1 + a.home / 10)
        return bids
