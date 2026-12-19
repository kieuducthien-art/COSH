"""5AC.24. Price full tours at the dock and the remaining detour after handoff."""

import numpy as np
from src.planners.rl_dqn.rolling_return import straight, travel_ticks
from src.core.heuristics import manhattan

N_EXTRA = 12


def wide_lane(origin, face, gap):
    return gap >= 7 and face[1] >= origin[1] and face[0] > origin[0]


def clear_east(r, face, lift):
    """Check the time to clear the east crossing and nearby combustible stock."""
    h = r.home[face]
    if (
        not wide_lane(r.origin, face, r.gap)
        or r.door < 9
        or r.tick > 38
        or h > 40
        or h < 12
        or face in r.danger
        or r.distance_to_fire(face) < 4
    ):
        return False
    if r.tick >= 10 and h > r.home[r.position] + 14:
        return False
    path = straight(r.grid, r.position, face, r.heading)[2]
    work = travel_ticks(len(path)) + lift
    total = work + travel_ticks(h)
    clear = total - travel_ticks(max(0, r.origin[0] - 2))
    if r.tick + total > 72 or clear + 2 > 4.85 * r.gap:
        return False
    if r.rack_gap <= 9:
        for y, x in r.case.goods:
            edge = r.exit[1] - x
            if edge <= 6 and face[0] >= y:
                limit = 4 * (r.rack_gap - 1) + 3 * max(0, edge - 3)
                if total - travel_ticks(max(0, y - 2)) + 2 > limit:
                    return False
    if any(r.limit_cell(q) < travel_ticks(i) + 1 for i, q in enumerate(path, 1)):
        return False
    return r.safe_time(face) >= work + 2


class ReturnTrip:
    def margin(self, face, lift):
        slack = super().margin(face, lift)
        if slack >= 2:
            return slack
        if clear_east(self, face, lift):
            return 2
        # An order nearly serviced can finish only if a return path still exists.
        if not self.goal or not self.goal.slot or self.goal.face != face:
            return slack
        home = self.home[face]
        if home > 17 or self.door <= 6 or self.distance_to_fire(face) < 2 or face in self.danger:
            return slack
        if home >= 12:
            if face[1] < self.origin[1] and self.top <= 3:
                return slack
            if face[0] > self.origin[0] and self.gap <= 4:
                return slack
        path = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(path)) + lift
        if (
            len(path) > 4
            or work > 6
            or any(self.limit_cell(q) < travel_ticks(i) + 1 for i, q in enumerate(path, 1))
        ):
            return slack
        return 2 if self.safe_time(face) >= work + 1 else slack


class TourValue:
    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        new = np.zeros((len(actions), N_EXTRA))
        queue = r.mode == "queue"
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            b = r.plans[a.slot]
            tail = sum(r.case.items[s][1] for s in b.tail)
            detour = max(0, b.detour)
            risk = base[i, 260]
            fill = a.slot in r.case.incoming
            service = travel_ticks(a.steps) + a.lift
            end = service + travel_ticks(a.home)
            margin = 4.85 * r.gap - end + travel_ticks(max(0, r.origin[0] - 2))
            rack = min(manhattan(a.face, p) for p in r.case.goods)
            new[i] = [
                float(wide_lane(r.origin, a.face, r.gap)),
                margin / 25,
                (service - 4 * max(0, r.rack_gap - 1) - 3 * max(0, rack - 3)) / 20,
                (tail - detour) / 50,
                (a.value + tail) / (10 + cost + detour),
                (1 - risk) * (a.value + 0.85 * tail) / 60,
                cost * risk / 30,
                float(fill) * (30 - cost) / 20,
                float(queue and not b.tail) * (a.value - cost) / 30,
                float(not queue) * (a.value - cost) / 25,
                base[i, 168] * (a.value - cost) / 30,
                float(not queue and cost <= 12 and a.value >= cost),
            ]
        return np.column_stack((base, np.clip(new, -2, 2)))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        z = super().adjust_bids(r, actions, est, x, bids, distance)
        wait = next((z[i] for i, a in enumerate(actions) if not a.slot), 0.0)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = r.costs[a.slot][1] - r.costs[None][1]
            b = r.plans[a.slot]
            tail = sum(r.case.items[s][1] for s in b.tail)
            risk = x[i, 260]
            wide = wide_lane(r.origin, a.face, r.gap)
            if r.mode == "queue":
                if a.slot in r.case.incoming:
                    if risk < self.tariff.risk:
                        z[i] += 0.64 * (26 - cost) - 19 * risk + 0.42 * max(0, tail - b.detour)
                        if wide:
                            z[i] += 0.28 * (tail - 0.65 * b.detour)
                        if a.home < 15 and risk < 0.5:
                            z[i] = max(z[i], wait + 4)
                        if cost >= 43 and not b.tail:
                            z[i] = min(z[i], wait - 1)
                elif not r.case.incoming:
                    if wide and r.tick <= 5:
                        rate = 0.65 if r.gap >= 10 else 0.81
                        profit = (1 - 0.6 * risk) * (a.value + 0.85 * tail) - rate * (
                            cost + b.detour
                        )
                        z[i] = max(z[i], wait + profit + 0.15 * z[i])
                    if cost >= 44 and risk > 0.32 and not b.tail:
                        z[i] = min(z[i], wait - 1)
            elif a.slot in r.case.items:
                if wide:
                    z[i] = max(
                        z[i],
                        wait
                        + a.value
                        + 0.35 * tail
                        - 0.72 * (cost + b.detour)
                        - 14 * risk
                        + 0.08 * z[i],
                    )
                if cost <= 16 and a.value > cost:
                    z[i] = max(z[i], wait + a.value - cost + 0.10 * z[i])
        return z

    def reward_state(self, r):
        used = r.busy + r.turn_cost + len(r.boosts)
        return (
            60 * r.delivered
            + 117 * r.filled
            + 120 * r.extra_units
            + 100 * r.relay_units
            - 59 * used
            - 1400 * r.empty_count
            - 40000 * (r.mode in ("burn", "empty", "off"))
        )
