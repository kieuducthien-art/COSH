"""5AC.3. Price complete routes against returning now, reserving nearby return pickups."""

from src.planners.rl_dqn.cadence import CadenceVehicle, CadenceDispatch, travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.bundles import Bundle
from src.simulation.pedestrians import nearby
from src.planners.rl_dqn.flow import forecast
from src.simulation.replenishment import MixedVehicle
from src.core.heuristics import manhattan
from dataclasses import replace


class PackingVehicle(CadenceVehicle):
    """Cross the exposed edge early and plan around pedestrian queues near the dock."""

    def egress(self, forbidden):
        self.refresh()
        p = self.position
        # When A* needs to move away from the door to round a burning
        # aisle, do not let the static distance heuristic undo the detour.
        if self.tick <= getattr(self, "detour_until", -1):
            return super().egress(forbidden)
        if self.home[p] >= 10 and p[0] >= self.origin[0] + 3:
            options = []
            for q in self.grid.get_neighbors(p):
                if (
                    self.home[q] >= self.home[p]
                    or q in forbidden
                    or q in self.burned
                    or q in self.neighbors
                    or q in self.danger
                ):
                    continue
                if self.front.field[q] <= 2:
                    continue
                options.append(q)
            if options and (int(self.front.field[p]) >= 5 or p[1] >= self.right + 2):
                return max(options, key=lambda q: q[1])
        way = super().egress(forbidden)
        if way and self.home[way] > self.home[p]:
            self.detour_until = self.tick + 5
        return way

    def propose(self, policy, forbidden):
        if (
            self.goal
            and not self.goal.slot
            and self.position[1] <= self.exit[1] - 11
            and self.position[0] <= 2
        ):
            seen = nearby(self.position, self.case.people[self.tick])
            tracks = forecast(self.case, self.tick, seen) if seen else []
            if len(seen) >= 2 or (
                self.position[0] == 2 and any(self.case.people[self.tick][i][0] == 1 for i in seen)
            ):
                best = {self.position: (0, ())}
                for i, (now, then) in enumerate(zip(tracks, tracks[1:])):
                    after = {}
                    for p, (cost, path) in best.items():
                        for q in (*self.grid.get_neighbors(p), p):
                            if (
                                q in now
                                or q in then
                                or q in self.burned
                                or (not i and (q in forbidden or q in self.neighbors and q != p))
                            ):
                                continue
                            if q in self.danger:
                                continue
                            risk = max(0, 4 - int(self.front.field[q]))
                            trial = cost + 1 + 1.5 * risk + 0.15 * (q == p)
                            if q not in after or trial < after[q][0]:
                                after[q] = (trial, path + (q,))
                    if not after:
                        break
                    best = after
                dest = min(
                    best,
                    key=lambda q: (
                        best[q][0]
                        + self.home[q]
                        + 3
                        * int(
                            q[0] < 2 and any(z[1] >= q[1] and z[1] <= q[1] + 1 for z in tracks[-1])
                        )
                    ),
                )
                plan = best[dest][1]
                if plan:
                    direct = straight(self.grid, self.position, self.exit, None)[2][0]
                    if direct != plan[0]:
                        self.avoidance.append([self.tick, self.number, seen, direct, plan[0], plan])
                    self.path = None
                    return plan[0], "wait" if plan[0] == self.position else "home"
        return super().propose(policy, forbidden)

    def extra_step(self, mid, mode, blocked):
        end = super().extra_step(mid, mode, blocked)
        if mode == "home" and self.tick <= getattr(self, "detour_until", -1):
            return None
        if end is not None and mode == "go" and self.distance_to_fire(end) <= 2:
            return None
        if end is not None and mode == "home" and mid[0] >= self.origin[0] + 3:
            side = (mid[0], mid[1] + 1)
            if (
                self.grid.is_walkable(side)
                and self.home[side] < self.home[mid]
                and side not in blocked
                and side not in self.danger
                and self.distance_to_fire(side) > 2
                and all(manhattan(side, p) > 1 for p in self.case.people[self.tick])
            ):
                return side
        return end

    def margin(self, face, lift):
        # The front and six previous observations constrain the time left to
        # cross each exposed aisle. An ongoing lift can finish with less slack.
        self.refresh()
        cfg = self.plan_config
        if self.door <= 4 or self.distance_to_fire(face) < 3:
            return -1000
        new = not self.goal or self.goal.face != face
        work = travel_ticks(len(straight(self.grid, self.position, face, None)[2])) + lift
        end = work + travel_ticks(self.home[face])
        north = face[1] < self.origin[1]
        east = face[0] > self.origin[0]
        # A rack beyond both axes needs an escape across at least one
        # bottleneck. Never make a deep commitment with a narrow east lane.
        if new and north and east and self.gap <= 7 and self.home[face] >= 18:
            return -1000
        # Avoid a deep lift beside volatile stock on the far side of the fire.
        if (
            new
            and east
            and self.gap <= 8
            and face[1] <= self.right + 2
            and self.home[face] >= 16
            and any(manhattan(face, q) <= 3 for q in self.case.goods)
        ):
            return -1000
        toll = cfg["rate3"]
        if north and self.top <= 4 and end - travel_ticks(self.gap) + 3 > 3.25 * self.top:
            return -1000
        if (
            new
            and east
            and self.tick >= 16
            and self.gap <= 7
            and face[1] <= self.right + 2
            and work >= 5
        ):
            return -1000
        if (
            new
            and self.tick >= 15
            and self.home[self.position] > 18
            and self.home[face] > self.home[self.position] + 3
        ):
            return -1000
        if (
            new
            and self.tick >= 16
            and self.home[self.position] > 18
            and (east and self.gap <= 6 or north and self.top <= 5)
            and self.home[face] > self.home[self.position] - 4
        ):
            return -1000
        if new and self.tick >= 13 and self.gap <= 6 and east and north:
            return -1000
        if (
            self.tick >= 11
            and self.position[1] < self.origin[1]
            and face[0] >= self.origin[0]
            and face[1] > self.origin[1]
        ):
            return -1000
        if (
            self.tick >= 11
            and self.position[0] > self.origin[0]
            and face[1] < self.origin[1]
            and face[0] < self.origin[0]
        ):
            return -1000
        if (
            self.tick >= 15
            and self.home[self.position] >= 15
            and self.home[face] < self.home[self.position]
            and work + travel_ticks(self.home[face]) > travel_ticks(self.home[self.position]) + 7
        ):
            return -1000
        if new and self.tick >= 5 and self.home[face] > max(23, self.home[self.position] + 4):
            return -1000
        if new and self.tick >= 14 and self.home[face] > max(18, self.home[self.position] + 4):
            return -1000
        if new and north and self.top <= 5 and end - travel_ticks(self.gap) > 4.0 * self.top:
            return -1000
        if (
            new
            and north
            and self.top <= 7
            and self.tick > 10
            and self.home[face] > self.home[self.position] + 5
            and self.home[face] > 17
        ):
            return -1000
        if new and north and self.top <= 6 and self.home[face] > 21:
            toll = min(4.4, toll)
        if new and north and self.top <= 7 and self.tick > 12 and self.home[face] > 19:
            toll = min(4.1, toll)
        if new and self.tick >= 7 and self.home[face] > 20 and self.gap < 8 and east:
            toll = min(4.2, toll)
        if not new:
            toll += 0.45
        if self.tick >= 6:
            old = self.case.frame(self.tick - 6)
            accel = (
                min(y for y, x in old) - self.top if north else self.right - max(x for y, x in old)
            )
            if accel >= 2:
                toll = min(toll - 1.5, 3.15)
        if self.door < 9:
            toll -= 0.6
        if new and east and self.gap <= 7 and self.home[face] >= 23:
            toll = min(toll, 4.0)
        if east and self.gap <= 6 and self.home[self.position] < self.origin[0] and self.tick >= 8:
            toll = min(toll, 3.6)
        if (
            new
            and self.home[self.position] >= 18
            and self.tick >= 14
            and self.mode == "home"
            and (self.top <= 5 or self.gap <= 5)
        ):
            return -1000
        if north and end - travel_ticks(self.gap) > toll * self.top:
            return -1000
        if east and end - travel_ticks(self.origin[0]) > toll * self.gap:
            return -1000
        if new and self.home[face] > 10 and work > 7 * (self.distance_to_fire(face) - 2):
            return -1000
        if (
            new
            and self.tick >= 10
            and self.top <= 4
            and north
            and self.home[face] > self.home[self.position] + 3
        ):
            return -1000
        # A blast at the edge can sever the return corridor before the
        # primary front arrives. Check the crossing, not just the target.
        if self.rack_gap <= 9:
            for y, x in self.case.goods:
                if (
                    new
                    and north
                    and y <= 3
                    and face[1] < x
                    and end - travel_ticks(self.exit[1] - x) > 3.7 * (self.rack_gap - 1)
                ):
                    return -1000
                if (
                    new
                    and east
                    and x >= self.exit[1] - 4
                    and face[0] > y
                    and end - travel_ticks(y) > 3.4 * (self.rack_gap - 1)
                ):
                    return -1000
                if manhattan((y, x), face) <= 2 and work > 3.5 * (self.rack_gap - 1):
                    return -1000
                if (
                    north
                    and y <= 4
                    and face[1] < x
                    and end - travel_ticks(self.exit[1] - x)
                    > 4 * (self.rack_gap - 1) + 3 * max(0, y - 2)
                ):
                    return -1000
                if (
                    east
                    and x >= self.exit[1] - 4
                    and face[0] > y
                    and end - travel_ticks(y)
                    > 4 * (self.rack_gap - 1) + 3 * max(0, self.exit[1] - 2 - x)
                ):
                    return -1000
        slack, _, _, _, back = self.forecast(face, lift)
        if slack < -200:
            return -1000
        if self.rack_gap <= 3 and not self.danger.isdisjoint((face,) + back[:-1]):
            return -1000
        return slack + 0.30 * (end - lift)

    def actions(self, claimed=()):
        self.refresh()
        cfg = self.plan_config
        queue = self.mode == "queue"
        self.costs = {None: self.estimate(self.exit, 0)}
        self.margins = {}
        self.delays = {}
        choices = []
        if self.parcel or self.door <= 5 or (queue and self.tick > 32):
            return [self.return_action()]
        for a in MixedVehicle.actions(self, claimed):
            if not a.slot or (queue and a.slot in self.cancelled):
                continue
            if (
                a.slot in self.case.items
                and queue
                and (a.slot in self.claimed_by or a.slot in self.saving)
            ):
                continue
            if manhattan(self.exit, a.slot[:2]) > 42:
                continue
            best = None
            for face in self.layout.faces(a.slot):
                home = self.home[face]
                if home > cfg["reach_x"] or self.distance_to_fire(face) < 3:
                    continue
                if queue and self.tick >= 10 and home > 15:
                    continue
                if queue and home > cfg["fill3"] and a.slot in self.case.incoming:
                    continue
                cost = self.estimate(face, a.lift)
                if cost[1] > min(self.mana - cfg["buffer_ticks"], self.limit - self.tick):
                    continue
                walk = int(cost[1] - cost[0] - a.lift - home)
                if walk > 39:
                    continue
                slack = self.margin(face, a.lift)
                if slack < cfg["fire_buffer"]:
                    continue
                delay = int(face[0] in (1, 7, 9, 15))
                price = cost[1] + delay * 1.6 + 0.1 * walk - 0.13 * min(slack, 22)
                if not best or price < best[0]:
                    best = (
                        price,
                        slack,
                        cost,
                        delay,
                        replace(
                            a,
                            face=face,
                            steps=walk,
                            home=home,
                            fire=self.distance_to_fire(face),
                            slack=self.limit - self.tick - walk - home - a.lift,
                        ),
                    )
            if best:
                _, slack, cost, delay, job = best
                self.margins[a.slot] = slack
                self.costs[a.slot] = cost
                self.delays[a.slot] = delay
                if getattr(self, "intercept", -1) != self.tick or self.on_return(job):
                    choices.append(job)
        choices.append(self.return_action())
        return choices


class PackingDispatch(CadenceDispatch):
    """Replace tentative bundles before projecting completion and pricing handoffs."""

    def step(self, case, t, fleet, live, entering):
        if entering:
            # A teammate can serve these racks on its return leg.
            entering.saving = set()
            for peer in live:
                if peer.goal and peer.goal.slot and peer.run.pick.basket.free:
                    for slot in case.items:
                        if slot in peer.intended or slot == peer.goal.slot:
                            continue
                        if any(
                            manhattan(peer.goal.face, p) + peer.home[p] + slot[2]
                            <= peer.home[peer.goal.face] + self.cfg["saving3"]
                            for p in peer.layout.faces(slot)
                        ):
                            entering.saving.add(slot)
                elif peer.intended and peer.run.pick.basket.free and not peer.goal:
                    entering.saving.update(peer.intended)
        super().step(case, t, fleet, live, entering)

    def assignment_features(self, r, actions, est, x):
        cfg = self.cfg
        firsts = [a for a in actions if a.slot]
        picks = [b for b in firsts if b.slot in r.case.items and b.slot not in self.claims]
        queue = r.mode == "queue"
        price = cfg["price3"] if queue else cfg["tail3"]
        r.utilities = {}
        r.group_values = {}
        for a in firsts:
            fill = a.slot in r.case.incoming
            vals = cfg["credit3"] if fill else a.value
            direct = r.costs[a.slot][1] - r.costs[None][1]
            initial_turn, heading, path = straight(r.grid, r.position, a.face, r.heading)
            base = vals - price * direct
            best = (base, Bundle())
            r.group_values[a.slot] = [(base, {a.slot})]
            free = min(2, r.run.pick.basket.free - int(not fill))

            def search(last, head, cost, travel, value, tail, margin):
                # Travel uses boosted ticks. Energy includes every cell, lift and turn.
                nonlocal best
                if len(tail) >= free:
                    return
                for b in picks:
                    if b == a or b.slot in tail or manhattan(b.face, last.face) > 19:
                        continue
                    angle, h, leg = straight(r.grid, last.face, b.face, head)
                    endturn, _, _ = straight(r.grid, b.face, r.exit, h)
                    done = travel + travel_ticks(len(leg)) + b.lift
                    use = cost + angle + len(leg) + b.lift
                    total = use + endturn + b.home
                    detour = total - r.costs[a.slot][1]
                    left = min(margin, r.margins[b.slot] + travel_ticks(b.steps) + b.lift - done)
                    if (
                        left < 2
                        or total > min(r.mana - cfg["buffer_ticks"], r.limit - r.tick)
                        or detour > 40
                    ):
                        continue
                    if done > 6 * (b.fire - 2) and done > 13:
                        continue
                    score = value + b.value
                    seq = tail + (b.slot,)
                    gain = score - price * detour
                    net = base + gain
                    r.group_values[a.slot].append((net, {a.slot, *seq}))
                    if net > best[0]:
                        best = (
                            net,
                            Bundle(
                                seq, gain, sum(r.costs[p][1] for p in seq) - detour, detour, left
                            ),
                        )
                    search(b, h, use, done, score, seq, left)

            search(
                a,
                heading,
                len(path) + a.lift + initial_turn,
                travel_ticks(a.steps) + a.lift,
                0,
                (),
                r.margins[a.slot],
            )
            r.utilities[a.slot], r.plans[a.slot] = best
        return super().assignment_features(r, actions, est, x)

    def adjust_bids(self, r, actions, est, x, bids, distance):
        cfg = self.cfg
        result = self.model.scores(x) * cfg["q_v2"]
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            fill = a.slot in r.case.incoming
            relay = 0.18 * x[i, 168] * x[i, 178] * 100
            score = r.utilities[a.slot]
            if r.mode == "queue":
                # Wait for inventory updates on short solo trips when the dock is safe.
                if (
                    not fill
                    and not r.case.incoming
                    and not r.plans[a.slot].tail
                    and a.home <= 13
                    and a.steps + a.lift >= 5
                    and r.tick < cfg["delay3"]
                    and r.door >= 12
                ):
                    score -= 90
                if not fill and r.case.incoming:
                    score -= cfg["solo3"]
                if fill and r.plans[a.slot].tail:
                    score += cfg["couple3"]
                if not fill and a.slot in self.claims:
                    score -= 45
                if not fill and r.plans[a.slot].tail:
                    score += cfg["depth3"] * min(
                        0,
                        a.home
                        - max(r.home[p] for s in r.plans[a.slot].tail for p in r.layout.faces(s)),
                    )
                if fill:
                    score -= 0.16 * a.home
                    if not r.plans[a.slot].tail and a.home >= 17:
                        score -= cfg["bulk3"]
                if a.fire <= 4 and not r.plans[a.slot].tail:
                    score -= cfg["thin3"]
                score -= cfg["risk3"] * (1 - x[i, 148])
            else:
                if a.slot in r.intended:
                    score += 9
                if not r.productive and not r.value:
                    score += 12
            result[i] += score + relay
        # Price the best compatible alternative for the other vehicles.
        if r.mode == "queue" and self.free >= 2:
            for i, a in enumerate(actions):
                if a.slot:
                    ids = {a.slot, *r.plans[a.slot].tail}
                    opportunity = sum(
                        max(
                            0,
                            r.utilities[b.slot]
                            - max(
                                [0]
                                + [
                                    v
                                    for v, other in r.group_values[b.slot]
                                    if ids.isdisjoint(other)
                                ]
                            ),
                        )
                        for b in actions
                        if b.slot in r.case.incoming and b != a
                    )
                    result[i] -= cfg["opp3"] * opportunity
        return result
