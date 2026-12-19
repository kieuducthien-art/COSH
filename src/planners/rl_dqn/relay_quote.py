"""5AC.28. Reopen soft plans at the dock and recheck exposure during the trip."""

from src.core.heuristics import manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.fleet_quote import near_dock_stock
from src.planners.rl_dqn.peer_cost import incremental


def early_growth(case, tick):
    """Four new burning cells in four ticks, including movement north."""
    for j in range(8, min(11, tick) + 1):
        before, after = case.frame(j - 4), case.frame(j)
        if len(after) - len(before) >= 4 and min(y for y, x in after) < min(y for y, x in before):
            return True
    return False


class Burst:
    """Final veto after evaluating the remaining lift and return route."""

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if slack < 2 or self.mode == "queue" or self.tick < 4:
            return slack
        h = self.home[face]
        fy, fx = self.origin
        tick = self.tick
        n = len(self.case.frame(tick))
        if (
            face[1] <= fx - 6
            and h >= 18
            and self.top <= 5
            and self.door <= 12
            and tick >= 8
            and n >= 5
            and fy >= 6
            and fy + self.exit[1] - fx <= 14
        ):
            if travel_ticks(len(straight(self.grid, self.position, face, self.heading)[2])) + max(
                0, lift - (self.lifting if self.goal and self.goal.face == face else 0)
            ) + travel_ticks(h) - travel_ticks(self.gap) >= 14 and early_growth(self.case, tick):
                return -1000
        if near_dock_stock(self.exit, self.case.goods):
            if (
                self.gap <= 3
                and n >= 6
                and self.rack_gap <= 4
                and h >= 9
                and self.gap < self.exit[1] - fx
                and tick <= 10
            ):
                return -1000
            if (
                tick >= 12
                and n >= 8
                and self.top <= 5
                and face[0] > fy
                and h >= 18
                and self.rack_gap <= 6
                and (not self.goal or self.goal.face != face)
            ):
                if (
                    len(self.case.frame(min(tick, 14))) >= 8
                    and self.top < fy
                    and any(y <= 3 and x > fx and self.exit[1] - x <= 5 for y, x in self.case.goods)
                ):
                    return -1000
        if (
            tick >= 9
            and n >= 8
            and self.gap <= 6
            and self.exit[1] - fx - self.gap >= 3
            and h >= 23
            and face[0] > fy
        ):
            if (
                len(self.case.frame(min(tick, 10))) >= 8
                and self.exit[1] - max(x for y, x in self.case.frame(min(tick, 10))) <= 6
            ):
                return -1000
        return slack


class Share:
    """Expose only tentative claims. Keep the hard allocation mask throughout."""

    def actions(self, claimed=()):
        if self.mode != "queue" or self.case.incoming or self.tick > 5:
            return super().actions(claimed)
        s, b = self.saving, self.claimed_by
        self.saving = set()
        self.claimed_by = {}
        try:
            opts = super().actions(claimed)
        finally:
            self.saving, self.claimed_by = s, b
        return [
            a for a in opts if not a.slot or (a.slot not in b and a.slot not in s) or self.quick(a)
        ]

    def quick(self, a):
        cost = self.costs[a.slot][1]
        if a.value < 25 or a.fire < 4 or self.margins[a.slot] < 3 or cost > a.value * 1.10:
            return False
        for p in self.pool:
            if p is self or not p.goal or not p.goal.slot:
                continue
            start = p.goal.face
            _, h, leg = straight(self.grid, p.position, start, p.heading)
            eta = travel_ticks(len(leg)) + max(0, p.goal.lift - p.lifting)
            e, _, extension = incremental(p, start, h, a.face, a.lift)
            delta = eta + travel_ticks(len(extension)) - travel_ticks(a.steps)
            if a.slot not in p.intended and (a.slot in self.claimed_by or e > 14):
                continue
            slack = self.margins[a.slot] - delta
            if (
                e >= 0.67 * cost
                or slack < 4
                or (e >= 0.42 * cost and delta >= 9 and a.value > cost * 1.18)
            ):
                return True
        return False


class Price:
    def step(self, case, t, fleet, live, entering):
        if entering:
            entering.pool = live
        return super().step(case, t, fleet, live, entering)


class Opportunistic(Share):
    """Allow short completions with a clear approach and time to get home."""

    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if (
            slack >= 2
            or self.cut
            or self.mode == "queue"
            or self.tick > 28
            or self.door < 9
            or self.rack_gap < 5
            or self.front.field[self.position] < 4
            or self.front.field[face] < 4
        ):
            return slack
        h = self.home[face]
        if self.parcel:
            if (
                self.goal
                and self.goal.face == face
                and self.rack_gap >= 6
                and h <= 21
                and self.top >= 5
                and self.gap >= 6
            ):
                path = straight(self.grid, self.position, face, self.heading)[2]
                if (
                    len(path) + lift <= 7
                    and self.clear_leg(path)
                    and self.safe_time(face) > travel_ticks(len(path)) + lift + 2
                ):
                    return 2
            return slack
        if h < 12 or h > 26 or self.tick > 20 or self.top <= 4 or self.gap <= 5:
            return slack
        if face[1] < self.origin[1] and self.top < 6 or face[0] > self.origin[0] and self.gap < 7:
            return slack
        if near_dock_stock(self.exit, self.case.goods) and self.rack_gap <= 7:
            return slack
        if self.tick > 12 and h > self.home[self.position] + 7:
            return slack
        leg = straight(self.grid, self.position, face, self.heading)[2]
        extra = len(leg) + h + lift - self.home[self.position]
        if extra > 32 or len(leg) + lift > 23 or not self.clear_leg(leg):
            return slack
        if self.safe_time(face) < travel_ticks(len(leg)) + lift + 6:
            return slack
        if self.rack_gap <= 6 and min(manhattan(face, p) for p in self.case.goods) <= 5:
            return slack
        return 2


class RelayGuard(Burst, Opportunistic):
    """Apply the front check last, even to a recovered action."""


class RelayPrice(Price):
    """Adjust the learned auction without displacing profitable unclaimed work."""

    relay_limit = 52

    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            gap = r.margins[a.slot]
            risk = x[i, 260]
            plan = r.plans[a.slot]
            if r.mode == "queue" and not r.case.incoming and r.tick <= 5:
                gain = sum(r.case.items[s][1] for s in plan.tail)
                if (
                    a.fire >= 4
                    and cost <= self.relay_limit
                    and risk < 0.37
                    and a.value >= 25
                    and gap >= 4
                    and (a.value + 0.72 * gain) > 0.69 * (cost + plan.detour)
                ):
                    z[i] = max(wait + 1, z[i])
                if (
                    a.value >= 40
                    and cost <= 58
                    and gap >= 6
                    and risk < 0.22
                    and a.fire >= 6
                    and a.value >= 0.74 * cost
                ):
                    z[i] = max(wait + 0.5, z[i])
                if cost <= 36 and a.value > 0.87 * cost and gap >= 4 and risk <= 0.48:
                    z[i] = max(wait + 0.7, z[i])
            if (
                r.mode != "queue"
                and r.case.incoming
                and cost >= 22
                and a.value < 0.93 * cost
                and not plan.tail
            ):
                z[i] = wait - 1
            if (
                r.mode != "queue"
                and not r.case.incoming
                and a.value > cost * 1.1
                and cost <= 19
                and a.fire >= 4
                and gap >= 3
                and risk <= 0.25
            ):
                z[i] = max(wait + 0.45, z[i])
            if (
                r.mode == "queue"
                and a.slot in r.case.incoming
                and cost <= 32
                and gap >= 4
                and risk <= 0.42
                and r.tick < 5
            ):
                z[i] = max(wait + 0.5, z[i])
        if r.mode == "queue" and not r.case.incoming and r.tick <= 5:
            reserved = set(r.claimed_by) | set(r.saving)
            if any(
                a.slot and a.slot not in reserved and z[i] > wait for i, a in enumerate(actions)
            ):
                for i, a in enumerate(actions):
                    if a.slot in reserved:
                        z[i] = wait - 1
        return z
