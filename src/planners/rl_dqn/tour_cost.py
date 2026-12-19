"""5AC.17. Estimate a pickup from the end of a putaway, including both steering legs."""

import numpy as np

from src.planners.rl_dqn.east_return import EastAuction, EastCrossing, EastReturn, NarrowReturn
from src.planners.rl_dqn.horizon import manhattan, straight, travel_ticks
from src.planners.rl_dqn.return_window import DockWindow, WindowDispatch


class Approach:
    """Try a time-bounded second approach behind the mandatory 5AC.16 screen."""

    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old >= 2 or self.door < 7 or self.distance_to_fire(face) < 4 or face in self.danger:
            return old
        y, x = self.origin
        h = self.home[face]
        here = self.home[self.position]
        east = self.exit[1] - x
        t = self.tick
        cfg = self.plan_config
        active = self.goal and self.goal.slot and self.goal.face == face
        if (
            cfg["compact"]
            or cfg["choke"]
            or h > 36
            or t > 38
            or not active
            and (t > 27 or (t >= 13 and h > here + 9))
        ):
            return old
        path = straight(self.grid, self.position, face, self.heading)[2]
        if not self.danger.isdisjoint(path) or any(self.front.field[z] < 3 for z in path):
            return old
        to = travel_ticks(len(path)) + lift
        finish = to + travel_ticks(h)
        if t + finish > 61:
            return old
        if (
            cfg["initial_gap"] <= 7
            and any(manhattan(face, q) <= 3 for q in self.case.goods)
            and t + to + 3 >= 3.1 * (cfg["initial_gap"] - 1)
        ):
            return old
        if to > 5.3 * (self.distance_to_fire(face) - 2) and h > 14:
            return old
        pace = cfg["pace17"]
        left = 64 - t - finish
        if face[0] > y:
            if east <= 7 and cfg["initial_gap"] <= 6:
                return old
            factor = pace if east >= 9 else 4.25
            left = min(
                left,
                min(self.gap * factor, east * factor - t)
                - finish
                + travel_ticks(y)
                - self.congestion(0, y),
            )
        if face[1] < x:
            factor = pace if y >= 8 else 4.1
            left = min(
                left,
                min(self.top * factor, y * factor - t)
                - finish
                + travel_ticks(east)
                - self.congestion(1, x),
            )
        if left < 1:
            return old
        for sy, sx in self.case.goods:
            base = min(4 * (cfg["initial_gap"] - 1) - t, (self.rack_gap - 1) * 4.1)
            if face[0] > sy:
                left = min(
                    left, base + max(0, self.exit[1] - sx - 2) * 4.7 + travel_ticks(sy) - finish
                )
            if face[1] < sx:
                left = min(
                    left, base + max(0, sy - 2) * 4.7 + travel_ticks(self.exit[1] - sx) - finish
                )
        return max(2, left) if left >= (0 if active else 2) else old

    def on_return(self, a):
        return super().on_return(a) or (
            a.slot in self.case.items
            and self.margins[a.slot] >= 3
            and a.steps + a.lift + a.home - self.home[self.position] <= min(13, a.value * 0.63)
        )


class OpenLane(EastCrossing, Approach, EastReturn):
    pass


class NorthLane(EastCrossing, Approach, NarrowReturn):
    pass


class DockLane(EastCrossing, Approach, DockWindow):
    pass


def best_followup(r, a, claimed):
    """Return net gain, marginal energy, steering, and remaining time.

    Evaluate all faces from the fill position. This is a soft estimate.
    Never reserve a pickup here. At service completion the regular
    availability, handoff and safety checks run on current observations.
    """
    best = (0.0, 0.0, 0.0, 0.0)
    turns, head, arrive = straight(r.grid, r.position, a.face, r.heading)
    direct = len(arrive) + a.lift + turns
    for slot, (_, value) in r.case.items.items():
        if slot in claimed or not r.run.memory[slot].qty or slot in r.excluded:
            continue
        lift = r.layout.service_ticks(slot, "pick", 1, r.case.cfg)
        for q in r.layout.faces(slot):
            if manhattan(q, a.face) > 14 or r.distance_to_fire(q) < 4 or q in r.danger:
                continue
            turn2, h, leg = straight(r.grid, a.face, q, head)
            turn3, _, back = straight(r.grid, q, r.exit, h)
            energy = direct + turn2 + len(leg) + lift + turn3 + len(back)
            detour = energy - r.costs[a.slot][1]
            if detour > 21 or energy > r.mana - r.plan_config["buffer_ticks"]:
                continue
            service = travel_ticks(a.steps) + a.lift + travel_ticks(len(leg)) + lift
            slack = r.latest_return(q) - service
            if slack < 1 or not r.danger.isdisjoint(leg):
                continue
            gain = value - r.plan_config["cost17"] * detour
            if gain > best[0]:
                best = (gain, detour, turn2 + turn3, slack)
    return best


class TourPricing:
    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        add = np.zeros((len(actions), 8))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            extra = r.costs[a.slot][1] - r.costs[None][1]
            fill = a.slot in r.case.incoming
            if fill and r.mode == "queue":
                gain, cost, turns, slack = best_followup(r, a, self.claims)
                add[i, :4] = gain / 50, cost / 25, turns / 8, min(1, slack / 24)
            group = r.plans[a.slot]
            value = sum(r.case.items[s][1] for s in group.tail) + (0 if fill else a.value)
            energy = max(1, extra + group.detour)
            add[i, 4:] = (
                min(2, value / energy),
                min(2, energy / 60),
                float(not fill and extra <= 12) * a.value / 50,
                base[i, 168] * max(0, base[i, 178]),
            )
        return np.column_stack((base, add))

    def reward_state(self, r):
        # Value is booked at the dock. A handoff never earns the same carton twice.
        used = r.busy + r.turn_cost + len(r.boosts)
        return (
            42 * r.delivered
            + 84 * r.filled
            + 40 * r.extra_units
            + 25 * r.relay_units
            - 36 * used
            - 720 * r.empty_count
            - 24000 * (r.mode in ("burn", "empty", "off"))
        )

    def adjust_bids(self, r, actions, est, x, bids, distance):
        val = super().adjust_bids(r, actions, est, x, bids, distance)
        cfg = self.cfg
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            group = r.plans[a.slot]
            extra = r.costs[a.slot][1] - r.costs[None][1]
            if r.mode != "queue":
                if extra <= 12:
                    val[i] += min(15, a.value * 0.55) + max(0, x[i, 178] * 10)
                elif a.value >= 27:
                    val[i] += min(10, max(0, a.value - extra))
                if extra >= 14 and not group.tail and r.productive and extra > a.value * 0.89:
                    val[i] -= 0.55 * extra
                continue
            if a.slot not in r.case.incoming:
                if not group.tail and extra > a.value + 2:
                    val[i] -= 14
                elif group.tail:
                    value = a.value + sum(r.case.items[s][1] for s in group.tail)
                    use = extra + group.detour
                    val[i] += min(14, max(-12, 0.78 * (value - use * 1.07)))
                    if r.margins[a.slot] <= 3:
                        val[i] -= 6
                continue
            best = 50 * x[i, 252]
            val[i] += cfg["credit17"] * max(0, best - 0.6 * group.gain)
            if a.home > 14 and a.fire <= 5 and not best:
                val[i] -= 8
            if a.home < 12:
                val[i] += 1.8 * (12 - a.home)
            if extra > 34 and best < 6 and not group.tail:
                val[i] -= cfg["trim17"] * (extra - 34)
            if r.tick >= 9 and extra >= 24 and not group.tail and not best:
                val[i] -= 9
        return val


class TourDispatch(TourPricing, WindowDispatch):
    pass


class EastTourDispatch(TourPricing, EastAuction):
    pass
