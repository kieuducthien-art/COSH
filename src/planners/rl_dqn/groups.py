"""5AC.4. Joint route bids, exit checks, and a learned team opportunity cost."""

from dataclasses import replace

import numpy as np

from src.planners.rl_dqn.corridor import reverse_path
from src.planners.rl_dqn.packing import PackingDispatch, PackingVehicle
from src.planners.rl_dqn.cadence import travel_ticks, CadenceDispatch
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.bundles import Bundle
from src.simulation.pedestrians import nearby
from src.core.heuristics import manhattan
from src.simulation.steering import direction


class GroupVehicle(PackingVehicle):
    """Price the accessible side of each rack and verify the remaining way home."""

    def actions(self, claimed=()):
        actions = super().actions(claimed)
        cfg = self.plan_config
        for i, a in enumerate(actions):
            if not a.slot:
                continue

            def cost(face, walk, need, slack):
                fire = int(self.front.field[face])
                exposed = max(0, 5 + walk / 11 - fire)
                risk = cfg["danger4"] * exposed
                if self.rack_gap < 9 and any(manhattan(face, p) <= 2 for p in self.case.goods):
                    risk += 4
                return need + 0.2 * walk + risk - 0.035 * min(26, slack)

            best = cost(a.face, a.steps, self.costs[a.slot][1], self.margins[a.slot])
            for face in self.layout.faces(a.slot):
                if face == a.face or self.distance_to_fire(face) < 3:
                    continue
                home = self.home[face]
                estimate = self.estimate(face, a.lift)
                walk = int(estimate[1] - estimate[0] - a.lift - home)
                if (
                    estimate[1] > min(self.mana - cfg["buffer_ticks"], self.limit - self.tick)
                    or walk > 39
                ):
                    continue
                margin = self.margin(face, a.lift)
                if margin < 2:
                    continue
                trial = cost(face, walk, estimate[1], margin)
                if trial < best:
                    best = trial
                    actions[i] = replace(
                        a,
                        face=face,
                        steps=walk,
                        home=home,
                        fire=self.distance_to_fire(face),
                        slack=self.limit - self.tick - walk - home - a.lift,
                    )
                    self.costs[a.slot] = estimate
                    self.margins[a.slot] = margin
                    self.delays[a.slot] = int(face[0] in (1, 7, 9, 15))
        return actions

    def margin(self, face, lift):
        base = super().margin(face, lift)
        cfg = self.plan_config
        already = self.goal and self.goal.slot and self.goal.face == face
        far = self.home[face]
        # A secondary ignition can cut the entire top lane. After the
        # first wave of departures, never count on a narrow crossing being
        # open for the return journey beyond a volatile cluster.
        if (
            cfg.get("flank")
            and not already
            and self.tick >= 8
            and self.rack_gap <= 7
            and any(y <= 3 and face[1] < x and x >= self.exit[1] - 12 for y, x in self.case.goods)
            and far > self.home[self.position] - 3
        ):
            return -1000
        # A quiet front can still close the upper corridor after a long
        # extension. Keep progress toward the dock on late western stops.
        if (
            cfg.get("flank")
            and not already
            and face[1] < self.origin[1]
            and self.tick >= 18
            and self.top <= 5
            and far >= 19
            and far > self.home[self.position] - 4
        ):
            return -1000
        east = face[0] > self.origin[0]
        # To return from the south through the east aisle the robot must
        # clear the fire row, not just finish the lift. Budget three ticks
        # for yielding and one more for every two elapsed launch ticks
        # (capped at three). Do not count on an uninterrupted sprint.
        if (
            cfg.get("flank")
            and not already
            and east
            and self.gap <= 8
            and far >= 16
            and (not self.case.incoming or self.tick >= 10)
        ):
            # A loaded cart north-west of the ignition should return along
            # its own edge rather than cross behind the fire for a third item.
            if (
                self.tick >= 14
                and self.position[0] < self.origin[0]
                and self.position[1] < self.origin[1]
                and self.value
            ):
                return -1000
            service = travel_ticks(len(straight(self.grid, self.position, face, None)[2])) + lift
            crossing = service + travel_ticks(far - self.origin[0])
            reserve = 3 + min(3, self.tick // 2)
            if crossing + reserve > 3.15 * self.gap:
                return -1000
        if (
            not already
            and east
            and self.gap <= 8
            and far > 30
            and (not cfg.get("flank") or face[1] >= self.origin[1])
        ):
            return -1000
        if (
            not already
            and self.tick >= 16
            and far > 17
            and self.home[self.position] > 17
            and (self.gap <= 6 or self.top <= 4)
            and (
                not cfg.get("flank")
                or (east and self.gap <= 6)
                or (face[1] < self.origin[1] and self.top <= 4)
            )
            and far > self.home[self.position] - 4
        ):
            return -1000
        if (
            not already
            and self.tick >= 15
            and far >= 18
            and any(manhattan(face, p) <= 9 for p in self.case.goods)
            and self.rack_gap <= 6
            and self.home[self.position] > 14
            and (not cfg.get("flank") or self.top <= 4 or self.gap <= 5)
        ):
            return -1000
        if (
            self.rack_gap <= 8
            and self.tick >= 3
            and self.growth >= max(2, min(6, self.tick * 0.6))
            and any(yy <= 3 and xx >= 114 and face[1] < xx for yy, xx in self.case.goods)
        ):
            until = (
                travel_ticks(len(straight(self.grid, self.position, face, None)[2]))
                + lift
                + travel_ticks(far)
            )
            if until > 3.15 * (self.rack_gap - 1):
                return -1000
        # A second route can be viable when the generic guard rejects the
        # bounding rectangle. Check the actual crossing and every cell.
        if base >= 2 or self.door < 7 or self.distance_to_fire(face) < 3:
            return base
        active = already
        out = straight(self.grid, self.position, face, self.heading)[2]
        work = travel_ticks(len(out)) + lift
        total = work + travel_ticks(self.home[face])
        deep = self.home[face] > self.home[self.position] + 4
        if self.tick >= 5 and deep and self.home[face] > 24 and not active:
            return base
        if self.home[face] > 32 or self.tick > 34:
            return base
        if not active:
            if self.tick > 13 and deep and self.home[face] > 23:
                return base
            if self.tick >= 17 and work > 10:
                return base
            if (
                self.tick > 14
                and self.home[self.position] >= 17
                and total > travel_ticks(self.home[self.position]) + 9
            ):
                return base
        if self.gap <= 4 and self.top <= 4:
            return base
        if (
            not active
            and self.tick > 16
            and self.home[face] >= 17
            and self.gap <= 6
            and (not cfg.get("flank") or east)
        ):
            return base
        y, x = self.origin
        north = face[1] < x
        east = face[0] > y
        if north and east:
            if (
                self.gap <= 7
                and self.home[face] >= 18
                and (
                    not cfg.get("flank")
                    or self.top <= 6
                    or any(
                        yy <= 3 and xx < self.origin[1] and abs(xx - face[1]) <= 3
                        for yy, xx in self.case.goods
                    )
                )
            ):
                return base
            # Test which flank is actually traversed on the safest short route.
            via = self.forecast(face, lift)[-1]
            if not via:
                return base
            if self.home[face] > cfg.get("span", 26) or self.tick >= 14 and deep and not active:
                return base
            if next((q for q in via if q[0] <= y or q[1] >= x), self.exit)[0] <= y:
                east = False
            else:
                north = False
        if north and self.top <= 3:
            return base
        if east and self.gap <= 4:
            return base
        if self.rack_gap <= 5 and not self.danger.isdisjoint(out + (face,)):
            return base
        if any(self.front.field[q] < 3 for q in out):
            if any(self.front.field[q] < 3 for q in reverse_path(self.grid, self.position, face)):
                return base
        _, _, _, _, back = self.forecast(face, lift)
        if not back or back[-1] != self.exit:
            return base
        limit = cfg["passage"] - (0.5 if not active else 0)
        if self.growth >= 9:
            limit -= 0.6
        if (
            self.rack_gap < 6
            and self.tick >= 8
            and any(manhattan(q, p) <= 2 for q in self.case.goods for p in back)
        ):
            return base
        # Test the entire cluster, even if the first ignition is farther
        # from the dock. Secondary waves happen in the same tick.
        if self.rack_gap < 10:
            for yy, xx in self.case.goods:
                if (
                    not active
                    and yy <= 3
                    and xx >= 114
                    and face[1] < xx
                    and total - travel_ticks(self.exit[1] - xx) > 3.55 * (self.rack_gap - 1)
                ):
                    return base
                if (
                    not active
                    and xx >= 115
                    and face[0] > yy
                    and total - travel_ticks(yy) > 3.45 * (self.rack_gap - 1)
                ):
                    return base
                if (
                    north
                    and yy <= 3
                    and face[1] < xx
                    and total - travel_ticks(self.exit[1] - xx)
                    > cfg["flash4"] * (self.rack_gap - 1)
                ):
                    return base
                if (
                    east
                    and xx >= self.exit[1] - 4
                    and face[0] > yy
                    and total - travel_ticks(yy) > cfg["flash4"] * (self.rack_gap - 1)
                ):
                    return base
        if north and total - travel_ticks(self.gap) > min(5.2, limit) * self.top:
            return base
        if east and total - travel_ticks(y) > min(5.35, limit) * self.gap:
            return base
        slack = min(
            limit * int(self.front.field[q]) - work - travel_ticks(j)
            for j, q in enumerate((face,) + back[:-1])
        )
        if slack < 2:
            return base
        return slack

    def propose(self, policy, forbidden):
        a = self.goal
        if (
            a
            and self.position != a.face
            and not self.cut
            and not nearby(self.position, self.case.people[self.tick])
        ):
            self.refresh()
            path = straight(self.grid, self.position, a.face, self.heading)[2]
            if (
                self.front.halo.isdisjoint(path)
                and self.danger.isdisjoint(path)
                and path[0] not in forbidden
                and path[0] not in self.neighbors
                and (
                    a.slot
                    or self.home[self.position] < 10
                    or all(self.front.field[p] >= 4 for p in path[:-1])
                )
                and self.tick > getattr(self, "detour_until", -1)
            ):
                self.path = None
                return path[0], "go" if a.slot else "home"
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        end = super().extra_step(mid, mode, blocked)
        if end is not None:
            side = straight(self.grid, mid, self.goal.face, direction(self.position, mid))[2][0]
            if (
                side not in blocked
                and side not in self.danger
                and self.distance_to_fire(side) > 2
                and all(manhattan(side, p) > 1 for p in self.case.people[self.tick])
            ):
                end = side
        return end


class GroupDispatch(PackingDispatch):
    """Compare the best disjoint alternatives of the two remaining vehicles."""

    def reward_state(self, r):
        used = r.busy + r.turn_cost + len(r.boosts)
        return (
            30 * r.delivered
            + 50 * r.filled
            + 32 * r.extra_units
            - 19 * used
            - 270 * r.empty_count
            - 12000 * (r.mode in ("burn", "off", "empty"))
        )

    def step(self, case, t, fleet, live, entering):
        self.outbound = [
            r for r in live if r.home[r.position] < self.cfg["space4"] and r.goal and r.goal.slot
        ]
        super().step(case, t, fleet, live, entering)

    def assignment_features(self, r, actions, est, x):
        cfg = self.cfg
        firsts = [a for a in actions if a.slot]
        picks = [b for b in firsts if b.slot in r.case.items and b.slot not in self.claims]
        queue = r.mode == "queue"
        price = cfg["price3"] if queue else cfg["tail3"]
        r.utilities = {}
        options = []
        for a in firsts:
            fill = a.slot in r.case.incoming
            vals = cfg["credit3"] if fill else a.value
            direct = r.costs[a.slot][1] - r.costs[None][1]
            initial_turn, heading, path = straight(r.grid, r.position, a.face, r.heading)
            base = vals - price * direct
            if queue and not fill and r.case.incoming:
                base -= cfg["solo3"]
            if (
                queue
                and not fill
                and not r.case.incoming
                and a.home <= 13
                and a.steps + a.lift >= 5
                and r.tick < cfg["delay3"]
                and r.door >= 12
            ):
                base -= 8
            if not queue and a.slot in r.intended:
                base += 3
            free = min(2, r.run.pick.basket.free - int(not fill))

            def search(last, head, cost, travel, value, tail, margin, delta):
                gain = value - price * delta
                net = base + gain
                if queue:
                    if tail and fill:
                        net += cfg["lift4"] * max(0, delta)
                    if fill and tail:
                        net += cfg["couple3"]
                    if not tail and a.home >= 17:
                        net -= cfg["single4"]
                    if a.fire <= 4:
                        net -= cfg["hot4"]
                    if not tail and a.home > 24:
                        net -= 5
                    if a.home >= 26:
                        net -= cfg["long4"]
                    if not tail and fill and a.fire <= 4 and a.home > 10:
                        net -= 3
                    if (
                        not tail
                        and not fill
                        and not r.case.incoming
                        and a.home <= 13
                        and a.steps + a.lift >= 5
                        and r.tick < cfg["delay3"]
                        and r.door >= 12
                    ):
                        net -= 50
                    if tail:
                        net -= 0.05 * travel
                    if tail:
                        net += cfg["triple"] * len(tail)
                    if fill and tail:
                        net -= 0.12 * max(0, travel - 17)
                    if not fill and not tail:
                        net -= cfg["alone"]
                    if not fill and tail and last.home < a.home - 5:
                        net += cfg["reverse"]
                    if tail and not fill and a.home < max(last.home - 3, 0):
                        net -= cfg["sort4"]
                    if fill:
                        net -= cfg["early4"] * max(0, a.home - 14)
                    if a.slot in self.claims:
                        net -= 45
                bundle = Bundle(tail, gain, sum(r.costs[p][1] for p in tail) - delta, delta, margin)
                options.append((net, a, bundle, frozenset([a.slot, *tail])))
                if len(tail) >= free:
                    return
                for b in picks:
                    if b == a or b.slot in tail or manhattan(b.face, last.face) > 23:
                        continue
                    angle, h, leg = straight(r.grid, last.face, b.face, head)
                    endturn, _, _ = straight(r.grid, b.face, r.exit, h)
                    done = travel + travel_ticks(len(leg)) + b.lift
                    use = cost + angle + len(leg) + b.lift
                    total = use + endturn + b.home
                    detour = total - r.costs[a.slot][1]
                    left = min(margin, r.margins[b.slot] + travel_ticks(b.steps) + b.lift - done)
                    if left < 2 or total > r.mana - cfg["buffer_ticks"] or detour > 44:
                        continue
                    if done > 7 * (b.fire - 2) and done > 17:
                        continue
                    if done > cfg["max4"] - r.tick and b.home > 17:
                        continue
                    if tail and b.home > last.home + 9:
                        continue
                    seq = tail + (b.slot,)
                    search(b, h, use, done, value + b.value, seq, left, detour)

            search(
                a,
                heading,
                len(path) + a.lift + initial_turn,
                travel_ticks(a.steps) + a.lift,
                0,
                (),
                r.margins[a.slot],
                0,
            )
        ranked = sorted([o for o in options if o[0] > 0], key=lambda o: -o[0])

        def rest(exclude, n):
            # At most two remaining vehicles. The descending list yields
            # an upper bound n*val on unexplored combinations.
            if not n:
                return 0
            winner = 0
            for val, _, _, slots in ranked:
                if n * val <= winner:
                    break
                if not slots.isdisjoint(exclude):
                    continue
                if n == 1:
                    return val
                winner = max(winner, val + rest(exclude | slots, n - 1))
            return winner

        n = self.free - 1 if queue else 0
        alternative = rest(set(), n)
        features = {}
        for net, a, bundle, ids in options:
            score = net + cfg["team4"] * (rest(ids, n) - alternative)
            if score > r.utilities.get(a.slot, -1000):
                r.utilities[a.slot], r.plans[a.slot] = score, bundle
                features[a.slot] = [
                    net / 100,
                    (net - score) / 40,
                    bundle.buffer / 50,
                    float(queue) * len(bundle.tail) / 2,
                    float(queue) * min(1, len(self.outbound) / 2),
                    float(a.home >= 17),
                    float(a.fire <= 4),
                    float(bool(bundle.tail) and a.slot in r.case.incoming),
                ]
        base = CadenceDispatch.assignment_features(self, r, actions, est, x)
        return np.column_stack((base, [features.get(a.slot, [0.0] * 8) for a in actions]))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        cfg = self.cfg
        result = self.model.scores(x) * cfg["q_v2"]
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            relay = 0.18 * x[i, 168] * x[i, 178] * 100
            score = r.utilities[a.slot]
            if r.mode == "queue":
                score -= cfg["risk3"] * (1 - x[i, 148])
                if self.peers:
                    score -= cfg["crowd4"] * max(
                        0, 4 - min(manhattan(p, a.face) for p in self.peers)
                    )
                score += cfg["urgent4"] * min(22, a.home)
            elif not r.productive and not r.value:
                score += 9
            result[i] += score + relay
        # Hold a launch for one tick if it shares the departure lane.
        if self.outbound and r.mode == "queue" and r.case.incoming:
            choice = actions[result.argmax()]
            if choice.slot:
                for peer in self.outbound:
                    prefix = set(straight(r.grid, r.exit, choice.face, None)[2][:7])
                    if (
                        len(
                            prefix.intersection(
                                straight(r.grid, r.exit, peer.goal.face, None)[2][:7]
                            )
                        )
                        >= self.cfg["common4"]
                    ):
                        result[next(i for i, a in enumerate(actions) if a.slot is None)] = (
                            max(result) + 1
                        )
                        break
        return result
