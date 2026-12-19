"""A rolling fire deadline and a common price for dispatch and handoff in 5AC.23."""

from dataclasses import dataclass
from functools import lru_cache

from src.core.heuristics import manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.clearance_price import ClearanceDock, ClearanceEast
from src.planners.rl_dqn.flow import graph, straight


@dataclass(frozen=True)
class Price:
    pace: float
    price: float
    credit: float
    rate: float
    risk: float
    bonus: float
    charge: float
    economy: bool = False


def cutoff(distance, pace, rack_gap, nearest):
    """Remaining ticks before the primary or secondary front can cut an aisle.

    This is an estimate, not a deterministic bound on the random spread.
    Reserve one cell around both the main front and the two-cell shelf fire.
    """
    if distance < 2:
        return -1000
    normal = (distance - 1) * pace
    if rack_gap > 11:
        return normal
    return min(normal, (rack_gap - 1) * (pace - 0.6) + max(0, nearest - 3) * pace)


def delayed_extension(face, dock, goods, gap, total):
    """Check both sides of each shelf cluster before accepting another job."""
    for row, col in goods:
        west = dock[1] - col
        if (
            row <= 5
            and face[1] < col
            and total - travel_ticks(max(0, west - 2)) + 3 > 3.7 * (gap - 1) + 3.6 * max(0, row - 3)
        ):
            return True
        if (
            west <= 8
            and face[0] > row
            and total - travel_ticks(max(0, row - 2)) + 2 > 3.7 * (gap - 1) + 3.6 * max(0, west - 3)
        ):
            return True
    return False


class RollingReturn:
    """Evaluate a stop on the observed fire map and a feasible return corridor."""

    def refresh(self):
        if self.last_tick != self.tick:
            self.bounds = {}
            self.end_times = {}
        super().refresh()

    def limit_cell(self, p):
        if p == self.exit:
            return 1000
        if p in self.danger:
            return -1000
        if p not in self.bounds:
            nearest = min(manhattan(g, p) for g in self.case.goods) if self.rack_gap <= 11 else 100
            self.bounds[p] = cutoff(int(self.front.field[p]), self.pace, self.rack_gap, nearest)
        return self.bounds[p]

    def safe_time(self, q):
        """Latest departure via any sequence of decreasing BFS distances."""
        if q == self.exit:
            return 1000
        if q not in self.end_times:
            value = self.limit_cell(q)
            if value > 0:
                best = max(
                    self.safe_time(u) for u in graph(self.grid)[q] if self.home[u] < self.home[q]
                )
                value = min(value, best - (0.80 if q[0] < 3 else 0.7))
            self.end_times[q] = value
        return self.end_times[q]

    def margin(self, face, lift):
        self.refresh()
        active = self.goal and self.goal.slot and self.goal.face == face
        h = self.home[face]
        if self.door < 6 or self.distance_to_fire(face) < 3 or face in self.danger:
            return -1000
        if not active and (
            h > 36
            or self.tick > 28
            or self.tick >= 8
            and h > max(16, self.home[self.position] + 13)
        ):
            return -1000
        path = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(path)) + lift
        total = work + travel_ticks(h)
        if not active and (
            self.tick + total > 57
            or self.tick >= 11
            and total - travel_ticks(self.home[self.position]) > 20
        ):
            return -1000
        if any(self.limit_cell(q) < travel_ticks(i) + 1 for i, q in enumerate(path, 1)):
            return -1000
        slack = self.safe_time(face) - work
        if slack < (0 if active else 2):
            return -1000
        if (
            not active
            and self.tick >= 5
            and self.mode != "queue"
            and h > 10
            and self.rack_gap < 8
            and delayed_extension(face, self.exit, self.case.goods, self.rack_gap, total)
        ):
            return -1000
        return max(2, slack)


class RollingBids:
    """The Double-DQN assignment value is combined with marginal costs, not total trip costs."""

    def adjust_bids(self, r, actions, est, x, bids, distance):
        p = self.tariff
        queue = r.mode == "queue"
        z = self.model.scores(x) * 0.48
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            fill = a.slot in r.case.incoming
            chain = r.plans[a.slot]
            extra = max(0, chain.detour)
            tail = sum(r.case.items[s][1] for s in chain.tail)
            risk = x[i, 260]
            score = (p.credit if fill else a.value) + 0.75 * max(0, tail - 0.86 * extra)
            if queue:
                launch = (1 - risk) * score - p.price * cost - 10 * risk
                if r.case.incoming and not fill:
                    launch -= 28
            else:
                # Retain the peer's cheaper next opportunity when available.
                launch = score - 0.85 * cost + 12 * x[i, 168] * x[i, 178]
                if x[i, 252] and cost > 9:
                    launch -= 35 * x[i, 253]
            z[i] += launch
            if queue and fill:
                if risk >= p.risk:
                    z[i] = min(z[i], wait - 30)
                else:
                    value = p.credit - p.rate * cost - 25 * risk
                    z[i] = max(z[i] + 2 + (22 - cost) * 0.15, wait + value)
                    if r.tick < 4 and a.home <= 10:
                        z[i] += p.bonus
                    if p.economy:
                        if p.rate >= 1.35 and a.home <= 13:
                            z[i] += 1.5 * (14 - a.home)
                        if r.tick >= 8 and cost > 30 and risk > p.risk * 0.6:
                            z[i] = min(z[i], wait - 1)
            elif queue and r.case.incoming:
                if r.tick < 8:
                    z[i] -= 8
                if p.economy and cost > 26 and a.value < cost and not chain.tail:
                    z[i] = min(z[i], wait - 1)
            elif queue:
                if p.economy and risk > 0.36 and cost >= 36 and not chain.tail:
                    z[i] = min(z[i], wait - 1)
            elif cost > (11 if p.economy else 16) and a.value < cost * p.charge and not chain.tail:
                z[i] = min(z[i], wait - 5)
        return z


@lru_cache
def dispatchers(tariff):
    return tuple(
        type("Rolling" + cls.__name__, (RollingBids, cls), dict(tariff=tariff))
        for cls in (ClearanceDock, ClearanceEast)
    )
