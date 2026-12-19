"""Price the same pickup at two vehicles' next available positions (5AC.18)."""

import numpy as np
from src.planners.rl_dqn.east_return import EastAuction
from src.planners.rl_dqn.return_window import WindowDispatch
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.cadence import travel_ticks
from src.core.heuristics import manhattan


def incremental(r, start, heading, face, lift):
    """Extra mana compared to going straight home. Include both changes of heading."""
    turns, head, leg = straight(r.grid, start, face, heading)
    back, _, path = straight(r.grid, face, r.exit, head)
    direct, _, plain = straight(r.grid, start, r.exit, heading)
    cost = turns + len(leg) + lift + back + len(path)
    return cost - direct - len(plain), cost, leg


def peer_option(r, p, a):
    """Estimate a peer's next opportunity. Never lock an order based on this."""
    if (
        p is r
        or not p.goal
        or not p.goal.slot
        or not p.run.pick.basket.free
        or p.goal.slot not in p.case.incoming
        and p.run.pick.basket.free < 2
    ):
        return None
    start = p.goal.face
    turns, h, path = straight(p.grid, p.position, start, p.heading)
    service = max(0, p.goal.lift - p.lifting)
    delay = travel_ticks(len(path)) + service
    if delay > 6 or p.position in r.danger:
        return None
    best = None
    for face in p.layout.faces(a.slot):
        if (
            manhattan(start, face) + p.home[face] - p.home[start] > 9
            or r.distance_to_fire(face) < 5
        ):
            continue
        extra, total, leg = incremental(p, start, h, face, a.lift)
        if turns + len(path) + service + total > p.mana - p.plan_config["buffer_ticks"]:
            continue
        if not r.danger.isdisjoint(leg) or any(r.front.field[q] < 3 for q in leg):
            continue
        eta = delay + travel_ticks(len(leg)) + a.lift
        if eta > r.margins[a.slot] + travel_ticks(a.steps) + a.lift - 2:
            continue
        offer = (extra, eta, p.number)
        if best is None or offer < best:
            best = offer
    return best


def launch_credit(value, energy, home, tick, margin, distance):
    """Separate an inexpensive early single from the penalty on speculative long trips."""
    net = value - 0.93 * energy
    bonus = min(24, max(0, net * 0.85))
    floor = -np.inf
    if tick <= 8 and home <= 13 and margin >= 8 and value >= 23 and distance >= 12:
        floor = net + 6
    if value >= 32 and energy <= value + 7 and tick < 8 and margin >= 5:
        floor = max(floor, 8 + 0.5 * net)
    if tick < 9 and margin >= 4 and value >= 27 and distance >= 10 and home <= 23:
        floor = max(floor, 3 + 0.3 * net)
    return bonus, floor


class PeerPricing:
    def options(self, r, a):
        return [
            v
            for p in self.fleet
            if p not in self.retiring and p not in self.station.inbound
            if (v := peer_option(r, p, a)) is not None
        ]

    def retained(self, r, slot):
        prior = super().retained(r, slot)
        if not prior or not self.cfg["exchange18"]:
            return prior
        owner = self.fleet[self.board[slot][0]]
        action = self.current18.get(slot)
        if action is None:
            return prior
        option = peer_option(r, owner, action)
        if option is None:
            return prior
        extra = r.costs[slot][1] - r.costs[None][1]
        # An expensive option for the donor is worth less than the original quote.
        return max(0, prior - max(0, option[0] - extra) * 1.3)

    def assignment_features(self, r, actions, est, x):
        self.current18 = {a.slot: a for a in actions if a.slot in r.case.items}
        base = super().assignment_features(r, actions, est, x)
        add = np.zeros((len(actions), 8))
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            energy = r.costs[a.slot][1] - r.costs[None][1]
            fill = a.slot in r.case.incoming
            queue = r.mode == "queue"
            options = [] if fill or queue or not self.cfg["exchange18"] else self.options(r, a)
            if options:
                extra, eta, _ = min(options)
                add[i, :4] = (1, (energy - extra) / 40, eta / 20, max(0, energy - extra - 5) / 30)
            add[i, 4:] = (
                float(queue and not fill) * max(0, a.value - 0.93 * energy) / 50,
                float(not queue and not fill and energy <= 11) * a.value / 50,
                min(1, max(0, r.margins[a.slot] - 2) / 16) * float(bool(options)),
                float(fill) * max(0, 36 - energy) / 36,
            )
        return np.column_stack((base, add))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        val = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            energy = r.costs[a.slot][1] - r.costs[None][1]
            margin = r.margins[a.slot]
            if r.mode == "queue":
                if not r.case.incoming:
                    bonus, floor = launch_credit(a.value, energy, a.home, r.tick, margin, distance)
                    val[i] = max(val[i] + bonus, floor)
                elif a.slot in r.case.incoming:
                    if r.tick <= 7 and energy <= 46 and margin >= 6:
                        val[i] = max(val[i], 4.5)
                    if energy < 26:
                        val[i] += 0.36 * (26 - energy)
            else:
                if energy <= 11 and a.value >= 18 and margin >= 4:
                    val[i] += 0.65 * a.value
                if (
                    r.case.incoming
                    and energy >= 7
                    and x[i, 255] > 0
                    and margin >= 6
                    and a.fire >= 5
                ):
                    val[i] -= 4 * 40 * x[i, 253] + 16
        return val

    def reward_state(self, r):
        energy = r.busy + r.turn_cost + len(r.boosts)
        return (
            45 * r.delivered
            + 82 * r.filled
            + 60 * r.extra_units
            + 60 * r.relay_units
            - 41 * energy
            - 760 * r.empty_count
            - 24000 * (r.mode in ("burn", "empty", "off"))
        )


class PeerDispatch(PeerPricing, WindowDispatch):
    pass


class EastPeerDispatch(PeerPricing, EastAuction):
    pass


class CrossingReserve:
    """Check a new job's return across the east aisle and exposed stock.

    Only the current fire, initial alarm geometry and observed traffic are
    available. An existing order still goes through the rolling safety check.
    """

    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or (self.goal and self.goal.slot and self.goal.face == face):
            return old
        initial = self.plan_config["initial_gap"]
        h = self.home[face]
        y, x = self.origin
        east = self.exit[1] - x
        if self.tick < 4 or h < 14:
            return old
        if (
            self.mode == "queue"
            and self.tick >= 8
            and any(s in self.burned for s in self.case.goods)
        ):
            # A cascade has already reached the volatile cluster.
            # Keep open only short jobs close to the dock.
            return -1000
        route = straight(self.grid, self.position, face, self.heading)[2]
        finish = self.tick + travel_ticks(len(route)) + lift + travel_ticks(h)
        if (
            self.tick >= 15
            and face[0] > y
            and finish - travel_ticks(y) + self.congestion(0, y) > 3.7 * east
        ):
            return -1000
        if initial > 9:
            return old
        for sy, sx in self.case.goods:
            gap = self.exit[1] - sx
            if gap > 4 or sy > 6 or sy >= face[0]:
                continue
            cross = finish - travel_ticks(sy) + self.congestion(0, sy)
            if cross + 2 > 3.7 * (initial - 1) + 3.45 * max(0, gap - 2):
                return -1000
        return old


class LocalReserve:
    """Bound exposure when a loaded robot extends a trip behind the front."""

    def margin(self, face, lift):
        old = super().margin(face, lift)
        if old < 2 or (self.goal and self.goal.slot and self.goal.face == face):
            return old
        initial = self.plan_config["initial_gap"]
        h = self.home[face]
        y, x = self.origin
        east = self.exit[1] - x
        if self.tick < 4 or h < 14:
            return old
        if (
            self.mode == "queue"
            and self.tick >= 8
            and any(s in self.burned for s in self.case.goods)
        ):
            return -1000
        if face[0] <= y:
            return old
        route = straight(self.grid, self.position, face, self.heading)[2]
        finish = self.tick + travel_ticks(len(route)) + lift + travel_ticks(h)
        if (
            self.value
            and self.tick >= 18
            and self.gap <= 6
            and finish - travel_ticks(y) + self.congestion(0, y) > 3.85 * east
        ):
            return -1000
        if initial > 9 or h < 20 or old >= 8:
            return old
        for sy, sx in self.case.goods:
            gap = self.exit[1] - sx
            if gap > 4 or sy > 6 or sy >= face[0]:
                continue
            cross = finish - travel_ticks(sy) + self.congestion(0, sy)
            if cross + 2 > 3.7 * (initial - 1) + 3.45 * max(0, gap - 2):
                return -1000
        return old
