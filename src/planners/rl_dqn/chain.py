"""5Z. Price ordered chains and competing first stops for a team of three."""

import numpy as np
from src.planners.rl_dqn.probability import ProbabilityDispatch, support
from src.planners.rl_dqn.sequence import features, conditional

POLICY = "5Z Double-DQN"


class ChainDispatch(ProbabilityDispatch):
    def reward_state(self, r):
        return (
            26 * r.delivered
            + 38 * r.filled
            - 2.6 * (r.busy + r.turn_cost)
            - 3 * r.waits
            - 290 * r.empty_count
            - 8000 * (r.mode in ("burn", "off", "empty"))
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        suffix = [i for i, a in enumerate(actions) if a.slot and r.plans[a.slot].tail]
        q = np.ones(len(actions))
        if suffix:
            q[suffix] = conditional([features(r, actions[i], x[i]) for i in suffix])
        z = np.zeros((len(actions), 8))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            plan = r.plans[a.slot]
            p = x[i, 148]
            whole = p * q[i]
            gain = sum(r.case.items[s][1] for s in plan.tail)
            expected = p * a.value + whole * gain
            extra = max(0, r.costs[a.slot][1] - r.home[r.position])
            expected_cost = extra + whole * plan.detour
            # Suffix is optional: count value only if the full advertised list is completed.
            z[i, :7] = [
                whole,
                q[i],
                whole * gain / 50,
                expected / 50,
                expected / (8 + expected_cost),
                (1 - whole) * plan.detour / 40,
                float(bool(r.intended) and a.slot == r.intended[0]) * p,
            ]
        utility = z[:, 3] + z[:, 4] + x[:, 153] - z[:, 5] - x[:, 152] - x[:, 154]
        team = support(actions, utility, r.plans, self.free, self.cfg["conflict_z"])
        z[:, 7] = team / 10
        for i, a in enumerate(actions):
            if a.slot:
                row = r.projections[r.tick, a.slot]
                row[1] = round(float(team[i]), 3)
                row.extend(round(float(v), 6) for v in z[i, :2])
        return np.column_stack((x, z))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x[:, :156], bids, distance)
        cfg = self.cfg
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            whole, _, bonus, value, rate, detour, follow, team = x[i, 156:]
            bids[i] += (
                cfg["chain_z"] * (bonus + value + rate - detour) + cfg["support_z"] * 10 * team
            )
            bids[i] += cfg["follow_z"] * follow
            if a.slot in r.case.incoming:
                bids[i] += cfg["fill_z"] * x[i, 148] + cfg["pair_z"] * bonus
            elif r.mode != "queue":
                bids[i] += cfg["return_z"] * (value + whole)
        return bids
