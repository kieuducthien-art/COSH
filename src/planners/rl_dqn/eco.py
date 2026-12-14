"""5N: steering-aware routing and value per unit of battery for large warehouses."""

from functools import lru_cache
import numpy as np

from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.delivery import path_to
from src.planners.rl_dqn.relay import RelayDispatch
from src.planners.trip import HYBRID, PLANNERS
from src.simulation.steering import MeteredVehicle, change, direction

POLICY = "5N Double-DQN"


@lru_cache(maxsize=16384)
def itinerary(grid, start, end, heading):
    """Pick the lower steering debit of two shortest static witnesses."""

    def measure(path):
        last, p, cost = heading, start, 0
        for q in path:
            d = direction(p, q)
            cost += change(last, d)
            last, p = d, q
        return cost * 0.5, last, path

    paths = (path_to(grid, start, end), reverse_path(grid, start, end))
    return min((measure(p) for p in paths if p is not None), key=lambda v: v[0])


def plan(r, actions, bids, reserved):
    """Maximise dock travel saved by a basket. Unbooked stops are soft claims."""
    from src.planners.rl_dqn.paired import routes
    from src.planners.rl_dqn.delivery import steps

    picks = [a for a in actions if a.slot in r.case.items and a.slot not in reserved]
    if not picks:
        return
    n = len(picks)
    cols = r.grid.cols
    indices = [a.face[0] * cols + a.face[1] for a in picks]

    def legs(a):
        d = steps(r.grid, a.face)
        return [d[idx] + b.lift for idx, b in zip(indices, picks)] + [0]

    i, j, k = routes(n, 3)
    edge = np.array([legs(a) for a in picks] + [[0] * (n + 1)])
    home = np.array([a.home for a in picks] + [0])
    value = np.array([a.value for a in picks] + [0])
    start = np.array([a.steps + a.lift for a in picks] + [0])
    price = value[i] + value[j] + value[k]
    travel = edge[i, j] + edge[j, k] + home[np.where(k >= 0, k, np.where(j >= 0, j, i))]
    direct = 2 * (home[i] + home[j] + home[k])
    margin = r.plan_config["buffer_ticks"]
    budget = min(200 - margin, r.limit - r.tick)
    cfg = r.plan_config
    groups = {}
    for idx, a in enumerate(actions):
        fill = a.slot in r.case.incoming
        if not fill and a.slot in reserved:
            bids[idx] -= 12
            continue
        if not a.slot:
            continue
        cost = travel + (a.steps + a.lift + np.array(legs(a))[i] if fill else start[i])
        feasible = cost <= budget - cfg["turn_allowance"]
        if not fill:
            feasible &= i == picks.index(a)
        if not feasible.any():
            continue
        quality = (
            direct
            - cost
            + cfg["worth"] * price
            - cfg["delay"] * cost
            + (cfg["fill_reward"] if fill else 0)
        )
        which = int(np.where(feasible, quality, -np.inf).argmax())
        seq = [picks[u].slot for u in (i[which], j[which], k[which]) if u >= 0]
        r.options[a.slot] = seq if fill else seq[1:]
        groups[idx] = quality[which] + bids[idx] * cfg["network_mix"]
    if groups:
        for idx, score in groups.items():
            bids[idx] = score / 30 + 12


class EcoVehicle(MeteredVehicle):
    planned = ()
    options = None

    def assign(self, a, strategy):
        if self.mode == "queue":
            self.planned = (self.options or {}).get(a.slot, ())
        elif not a.slot:
            self.planned = ()
        elif a.slot in self.planned:
            self.planned = self.planned[self.planned.index(a.slot) + 1 :]
        super().assign(a, strategy)

    def estimate(self, face, lift):
        first, h, path = itinerary(self.grid, self.position, face, self.heading)
        back, _, home = itinerary(self.grid, face, self.exit, h)
        return first + back, len(path) + lift + len(home) + first + back

    def actions(self, claimed=()):
        actions = super().actions(claimed)
        self.costs = {}
        valid = []
        budget = 200 if self.mode == "queue" else self.mana
        for a in actions:
            turns, need = self.estimate(a.face, a.lift)
            self.costs[a.slot] = turns, need
            reserve = self.plan_config["buffer_ticks"]
            if self.plan_config.get("stretch") and self.mode == "queue":
                reserve = 20 if self.tick else 19
            if not a.slot or need + reserve <= budget:
                valid.append(a)
        if valid:
            return valid
        self.costs[None] = self.estimate(self.exit, 0)
        return [self.return_action()]

    def propose(self, policy, forbidden):
        # Keep the inherited fire-aware planner near the door and whenever
        # pedestrians or the observed fire halo invalidate the static route.
        a = self.goal
        if not self.plan_config["alternate"] and self.position != a.face and not self.cut:
            if not self.plan_config.get("stretch"):
                _, _, path = itinerary(self.grid, self.position, a.face, self.heading)
                self.path = None
                if path[0] not in forbidden and self.front.halo.isdisjoint(path):
                    return path[0], "go" if a.slot else "home"
                return super().propose(policy, forbidden)
            if not self.path or self.path[0] != self.position:
                _, _, path = itinerary(self.grid, self.position, a.face, self.heading)
                self.path = [self.position, *path]
            if self.path[1] not in forbidden and self.front.halo.isdisjoint(self.path[1:]):
                return self.path[1], "go" if a.slot else "home"
            self.path = None
        return super().propose(policy, forbidden)


class EcoDispatch(RelayDispatch):
    def step(self, case, t, fleet, live, entering):
        if self.cfg.get("stretch") and t < case.limit:
            for r in live:
                if r.mode != "yield" or not r.goal or not r.goal.slot:
                    continue
                _, need = r.estimate(r.goal.face, r.goal.lift)
                if need + self.cfg["buffer_ticks"] > r.mana:
                    r.assign(r.return_action(), PLANNERS[HYBRID])
                    self.guards.append([t, r.number, r.mana, r.home[r.position]])
                    if r not in self.station.inbound:
                        self.station.request(r, t)
        super().step(case, t, fleet, live, entering)

    def offers_for(self, r, actions, live, distance):
        self.reserved = {
            slot for p in live if p is not r and p.goal and p.goal.slot for slot in p.planned
        }
        return super().offers_for(r, actions, live, distance)

    def capacity(self, case, t, fleet, live, distance):
        cap = super().capacity(case, t, fleet, live, distance)
        if self.cfg.get("open") and distance >= self.cfg["open"] and not self.exploration:
            cap = self.cap = 3
            if self.log and self.log[-1][0] == t:
                self.log[-1][1] = cap
        return cap

    def reward_state(self, r):
        return (
            super().reward_state(r)
            + 0.5 * r.delivered
            + 0.65 * r.filled
            - 0.24 * (r.busy + r.turn_cost)
            - 0.35 * r.turn_cost
        )

    def assignment_features(self, r, actions, est, x):
        x = super().assignment_features(r, actions, est, x)
        features = []
        for a, (_, value, ticks, count, _) in zip(actions, est):
            turns, need = r.costs[a.slot]
            detour = max(0, need - r.home[r.position])
            features.append(
                [
                    turns / 10,
                    need / 200,
                    (r.mana - need) / 200,
                    value / (20 + ticks + turns),
                    a.value / (8 + detour),
                    count * a.home / 240,
                ]
            )
        return np.column_stack((x, features))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, (a, (_, value, cost, count, extra)) in enumerate(zip(actions, est)):
            if not a.slot:
                continue
            turns, need = r.costs[a.slot]
            if self.cfg["alternate"]:
                if a.slot in r.case.incoming:
                    bids[i] += self.cfg.get("window", 0) * 30 / (12 + r.margins[a.slot])
                    bids[i] += self.cfg["short"] * 15 / (8 + a.lift + a.steps)
                continue
            bids[i] -= self.cfg["steer"] * turns
            if r.mode == "queue" and r.tick < 170:
                bids[i] += self.cfg["long"] * count * cost / 500
            if r.mode != "queue":
                detour = max(0, need - r.home[r.position])
                bids[i] += self.cfg["link"] * (a.value / (10 + detour) - detour / 65)
            if need + self.cfg["buffer_ticks"] > r.mana:
                bids[i] -= 1
        if self.cfg.get("pack") and not self.cfg["alternate"]:
            r.options = {}
            if r.mode == "queue":
                plan(r, actions, bids, self.reserved)
                # A distant target may only fit on a full first charge.
                # Dispatch legs with little scheduling slack while all cars are ready.
                if self.cfg.get("stretch") and r.tick < (1 if r.case.incoming else 10):
                    for idx, a in enumerate(actions):
                        need = r.costs[a.slot][1]
                        if a.slot not in self.reserved and need >= (
                            170 if r.case.incoming else 163
                        ):
                            bids[idx] = 50 + (need - 163) * 0.25 + a.value / 10 + 0.1 * bids[idx]
                if self.cfg.get("stretch") and r.case.incoming and r.tick >= 1:
                    for idx, a in enumerate(actions):
                        if a.slot in r.case.incoming:
                            bids[idx] += 35
            else:
                allowed = {a.slot for a in actions}
                next_job = next((s for s in r.planned if s in allowed), None)
                for idx, a in enumerate(actions):
                    if next_job and a.slot == next_job:
                        bids[idx] += 15
                    elif a.slot in self.reserved:
                        bids[idx] -= 8
        return bids

    def charge_scores(self, r, x):
        scores = super().charge_scores(r, x)
        if (
            r.mode == "queue"
            and r.mana < 200
            and r.costs[r.goal.slot][1] + self.cfg["buffer_ticks"] > r.mana
        ):
            scores[1] += 8
        return scores
