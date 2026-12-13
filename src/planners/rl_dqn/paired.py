"""5I: evaluate a putaway and a whole basket together, reserving only the first stop."""

from functools import lru_cache
from itertools import permutations

import numpy as np

from src.planners.rl_dqn.delivery import DeliveryDispatch, steps
from src.planners.rl_dqn.team import features
from src.simulation.fleet import MANA

POLICY = "5I Double-DQN"


@lru_cache(maxsize=80)
def routes(n, free):
    # Keep starts contiguous so each first pick has an equally sized slice.
    paths = [
        seq + (-1,) * (3 - k)
        for k in range(1, min(3, n, free) + 1)
        for seq in permutations(range(n), k)
    ]
    return np.array(sorted(paths), dtype=int).T


def tours(r, actions):
    cfg = r.plan_config
    base = r.home[r.position]
    budget = min(r.limit - r.tick, (MANA if r.mode == "queue" else r.mana) - cfg["buffer_ticks"])
    picks = [a for a in actions if a.slot in r.case.items]
    fills = [a for a in actions if a.slot in r.case.incoming]
    n = len(picks)
    best = {None: (0.0, 0.0, 0.0, 0, 0)}

    def rate(v, c):
        return v / (cfg["overhead"] + np.maximum(1, c - base))

    if n:
        cols = r.grid.cols
        loc = [a.face[0] * cols + a.face[1] for a in picks]

        def legs(a):
            d = steps(r.grid, a.face)
            return [d[i] + b.lift for i, b in zip(loc, picks)] + [0]

        # Last row and column encode a missing second or third stop.
        edge = np.array([legs(a) for a in picks] + [[0] * (n + 1)])
        start = np.array([a.steps + a.lift for a in picks] + [0])
        home = np.array([a.home for a in picks])
        price = np.array([a.value for a in picks] + [0])
        latest = np.array(
            [a.steps + a.lift + r.margins[a.slot] - cfg["fire_buffer"] for a in picks] + [10**6]
        )
        i, j, k = routes(n, r.run.pick.basket.free)
        t1 = start[i]
        t2 = t1 + edge[i, j]
        t3 = t2 + edge[j, k]
        duration = t3 + home[np.where(k >= 0, k, np.where(j >= 0, j, i))]
        value = price[i] + price[j] + price[k]
        slack = np.minimum.reduce(
            [budget - duration, latest[i] - t1, latest[j] - t2, latest[k] - t3]
        )
        scores = np.where(slack >= 0, rate(value, duration), -np.inf)

        def record(h, credit=0, extra=0):
            v, cost = int(value[h]) + credit, int(duration[h]) + extra
            return (
                float(rate(v, cost)),
                v,
                cost,
                int(1 + (j[h] >= 0) * 1 + (k[h] >= 0) * 1),
                extra,
            )

        groups = scores.reshape(n, -1)
        for a, h in zip(picks, groups.argmax(axis=1) + np.arange(n) * groups.shape[1]):
            best[a.slot] = record(h)
    for a in fills:
        credit = cfg["fill_credit"]
        cost = a.steps + a.lift + a.home
        choice = (float(rate(credit, cost)), credit, cost, 0, cost)
        if n:
            # Prefix the same pickup permutations with this carton. The added
            # time shifts every service deadline as well as return to dock.
            extra = (a.steps + a.lift + np.array(legs(a)) - start)[i]
            scores = np.where(extra <= slack, rate(value + credit, duration + extra), -np.inf)
            h = scores.argmax()
            if scores[h] > choice[0]:
                choice = record(h, credit, int(extra[h]))
        best[a.slot] = choice
    return [best[a.slot] for a in actions]


class PairedDispatch(DeliveryDispatch):
    def reward_state(self, r):
        return super().reward_state(r) + r.filled

    def assignment_features(self, r, actions, est, x):
        return x

    def adjust_bids(self, r, actions, est, x, bids, distance):
        return bids

    def offers_for(self, r, actions, live, distance):
        est = tours(r, actions)
        state = [
            [
                int(a.slot in r.case.incoming),
                r.mana / MANA,
                (r.mana - a.steps - a.lift - a.home) / MANA,
                len(r.run.memory.cartons) / self.cfg["fill_count"],
                rate / 4,
                v / 150,
                cost / MANA,
                min(1, r.margins.get(a.slot, 100) / 100),
                count / 3,
                extra / MANA,
                (v - self.cfg["fill_credit"] * int(a.slot in r.case.incoming)) / 150,
            ]
            for a, (rate, v, cost, count, extra) in zip(actions, est)
        ]
        x = np.column_stack((features(r, actions, live, distance), state))
        x = self.assignment_features(r, actions, est, x)
        q = self.model.scores(x)
        bids = self.cfg["q_weight"] * q
        for h, (a, (rate, v, cost, count, extra)) in enumerate(zip(actions, est)):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            duration = a.steps + a.lift + a.home
            detour = max(1, duration - r.home[r.position])
            bids[h] += rate + 0.12 * a.value / (6 + detour) - 0.15 * max(0, 1 - 3 * x[h, 25])
            if fill:
                bids[h] += self.cfg["pair_bonus"] * 10 / (10 + extra)
                if any(p.slot in r.case.items for p in actions):
                    bids[h] -= self.cfg.get("detour_penalty", 0) * max(0, extra - 2)
            elif distance > 25:
                if r.mode == "queue" and r.tick < 150:
                    bids[h] += self.cfg["early"] * min(2, a.home / (8 + a.fire)) * v / 100
                elif r.mode != "queue":
                    bids[h] += self.cfg["combine"] * a.value / (8 + detour)
            if duration + self.cfg["buffer_ticks"] > r.mana:
                bids[h] -= 3
        bids = self.adjust_bids(r, actions, est, x, bids, distance)
        if self.exploring():
            bids = self.exploration[0].random(len(actions))
        if not self.exploration:
            self.bundles.append((r.tick, r.number, {a.slot: e for a, e in zip(actions, est)}))
        return x, q, bids
