"""5S: rolling bundles with soft reservations and an explicit empty-return penalty."""

from dataclasses import dataclass
import numpy as np
from src.planners.rl_dqn.crossing import CrossingDispatch, CrossingVehicle
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.delivery import steps
from src.core.heuristics import manhattan

POLICY = "5S Double-DQN"


def trip_counts(data, exit_cell):
    """Count real departures, including trips ending in a failure, from the common replay."""
    result = dict(departures=0, returns=0, empty_returns=0, multi=0, paired=0, unfinished=0)
    for bot in data["robots"]:
        events = {t: kind for t, kind, *_ in bot["events"]}
        away = False
        picks = fills = 0
        for t, (pos, mode, *_) in enumerate(bot["frames"]):
            if mode in ("burn", "off", "empty"):
                break
            if pos is not None and tuple(pos) != tuple(exit_cell):
                if not away:
                    away = True
                    result["departures"] += 1
                    picks = fills = 0
                picks += events.get(t) == "pick"
                fills += events.get(t) == "fill"
            elif away:
                # Queue, charger and dock are off the active floor.
                delivered = picks if events.get(t) == "drop" else 0
                result["returns"] += 1
                result["empty_returns"] += int(not (delivered or fills))
                result["multi"] += int(delivered + fills >= 2)
                result["paired"] += int(bool(delivered and fills))
                away = False
        result["unfinished"] += int(away)
    data["metrics"].update(result)
    return data["metrics"]


@dataclass(frozen=True)
class Bundle:
    tail: tuple = ()
    gain: float = 0
    saved: float = 0
    detour: float = 0
    buffer: float = 0


def bundle_plans(r, actions, peers):
    """Best optional suffix of up to two picks per first action, against current observations."""
    cfg = r.plan_config
    budget = min(r.limit - r.tick, (200 if r.mode == "queue" else r.mana) - cfg["buffer_ticks"])
    plans = {None: Bundle()}
    picks = [a for a in actions if a.slot in r.case.items and a.slot not in peers]

    def edge(a, b):
        return steps(r.grid, a.face)[b.face[0] * r.grid.cols + b.face[1]]

    for a in actions:
        if not a.slot:
            continue
        free = r.run.pick.basket.free - int(a.slot in r.case.items)
        best = Bundle()
        choices = [b for b in picks if b != a and manhattan(b.face, a.face) <= cfg["radius"]]
        first = a.steps + a.lift
        base = first + a.home

        def extend(last, tail, elapsed, credit, saved, slack):
            nonlocal best
            if len(tail) >= min(2, free):
                return
            for b in choices:
                if b.slot in tail:
                    continue
                work = elapsed + edge(last, b) + b.lift
                cost = work + b.home
                left = min(
                    slack,
                    r.margins[b.slot] + b.steps + b.lift - work,
                    cfg["cross_pace"] * b.fire - work,
                )
                if cost > budget or left < cfg["fire_buffer"] or cost - base > cfg["max_extra"]:
                    continue
                benefit = credit + b.value
                saved_home = saved + 2 * b.home + b.lift
                delta = cost - base
                gain = benefit - 0.65 * delta
                chain = tail + (b.slot,)
                if gain > best.gain:
                    best = Bundle(chain, gain, saved_home - delta, delta, left)
                extend(b, chain, work, benefit, saved_home, left)

        extend(a, (), first, 0, 0, r.margins[a.slot])
        plans[a.slot] = best
    return plans


class BundleVehicle(CrossingVehicle):
    intended = ()
    empty_count = 0
    working = False
    productive = False

    def actions(self, claimed=()):
        options = super().actions(claimed)
        if self.mode != "queue" or not self.plan_config.get("hold"):
            return options
        # Do not send another vehicle down the same lane for a stop that
        # a teammate can serve on its way back without a separate trip.
        keep = []
        for a in options:
            if a.slot and a.slot in self.cancelled:
                continue
            if (
                a.slot
                and self.tick >= 8
                and self.margins[a.slot] < self.plan_config["late"]
                and a.home >= 10
            ):
                continue
            if a.slot in self.case.items:
                if any(
                    manhattan(p, a.face) + a.lift + a.home
                    <= self.home[p] + self.plan_config["hold"]
                    and a.home >= 8
                    for p in self.claimed_by.get(a.slot, ())
                ):
                    continue
            keep.append(a)
        if keep:
            return keep
        self.costs[None] = self.estimate(self.exit, 0)
        return [self.return_action()]

    def margin(self, face, lift):
        cfg = self.plan_config
        if not cfg.get("guard_s"):
            return super().margin(face, lift)
        y, x = next(iter(self.case.frame(0)))
        t = self.tick
        top = min(a for a, b in self.burned)
        gap = self.exit[1] - max(b for a, b in self.burned)
        service = len(straight(self.grid, self.position, face, self.heading)[2]) + lift
        if cfg.get("guard_exit"):
            # A shallow fire can reach the single eastern lane during a long
            # southern trip, even while the destination remains far from fire.
            if y <= 5 and face[0] >= y + 10 and self.home[face] >= 26:
                if (t >= 8 and (top < y or len(self.burned) >= t)) or service + self.home[
                    face
                ] - y > 4.5 * gap:
                    return -1000
            # Do not start an extension across a narrowing northern crossing.
            if t >= 14 and gap <= 4 and face[1] < x and top < y:
                crossing = service + face[0] + self.exit[1] - gap - face[1] + 2
                if crossing > 3 * top and self.home[face] >= self.home[self.position]:
                    return -1000
        if (
            self.value
            and t >= 20
            and face[1] < x
            and self.home[face] > max(23, self.home[self.position])
            and top < y
        ):
            if service + face[0] + (self.exit[1] - gap) - face[1] + 2 > 3 * top:
                return -1000
        if (
            t >= 10
            and top <= 4
            and face[1] < x
            and face[0] > y
            and self.position[0] <= y
            and service + face[0] + x - face[1] > 4 * top
        ):
            return -1000
        # For missions already in progress, check the actual remaining walk and
        # return instead of joining the most distant corners of the fire.
        right = self.exit[1] - gap
        if (
            cfg.get("witness")
            and self.mode != "queue"
            and self.distance_to_fire(face) >= 3
            and self.distance_to_fire(self.exit) >= 8
            and (
                (face[1] > right and gap >= 6 and (top >= 3 or self.home[face] <= 17))
                or (face[0] < top and top >= 5 and gap >= 4 and self.home[face] <= 23)
            )
        ):
            path = (
                straight(self.grid, self.position, face, self.heading)[2]
                + (face,) * lift
                + straight(self.grid, face, self.exit, self.heading)[2][:-1]
            )
            slack = min(
                (cfg["witness"] * int(self.front.field[p]) - i for i, p in enumerate(path, 1)),
                default=0,
            )
            if slack >= 5 and service <= 12:
                return slack
        if (
            self.goal
            and self.goal.slot
            and service <= cfg.get("finish_s", 0)
            and self.distance_to_fire(face) >= 3
            and self.distance_to_fire(self.exit) >= 8
        ):
            if (
                face[0] < top
                and top >= 5
                and gap >= 5
                or face[1] >= right + 2
                and gap >= 7
                and top >= 3
            ):
                return self.open_margin(face, lift, cfg)
        if (
            cfg.get("coast")
            and self.goal
            and self.goal.slot
            and service <= cfg["coast"]
            and self.distance_to_fire(face) >= 3
            and self.distance_to_fire(self.exit) >= 8
        ):
            if (face[1] >= right + 1 and gap >= 5 and top >= 2 and face[0] <= y + 11) or (
                top >= 4 and face[0] < top and gap >= 4 and self.home[face] <= 20
            ):
                return self.open_margin(face, lift, cfg)
        if (
            cfg.get("close_stop")
            and self.goal
            and self.goal.slot
            and service <= cfg["close_stop"]
            and self.distance_to_fire(face) >= 4
            and self.distance_to_fire(self.exit) >= 9
        ):
            if (face[0] < top and top >= 6) or (face[1] > right + 1 and gap >= 8 and top >= 4):
                return self.open_margin(face, lift, cfg)
        return super().margin(face, lift)

    def on_return(self, a):
        if not self.plan_config.get("guard_s") or self.value or self.productive:
            return super().on_return(a)
        return (
            a.slot in self.case.items
            and self.margins[a.slot] >= 5
            and a.steps + a.lift + a.home <= self.home[self.position] + 12
        )

    def commit(self, dest, mode):
        if self.position == self.exit and dest != self.exit:
            self.working = True
            self.productive = False
        before = self.filled
        super().commit(dest, mode)
        if self.filled > before or self.mode == "drop":
            self.productive = True
        if self.working and self.position == self.exit and self.mode in ("queue", "drop"):
            self.empty_count += int(not self.productive)
            self.working = False
            self.intended = ()

    def assign(self, a, strategy):
        chain = getattr(self, "plans", {}).get(a.slot, Bundle()).tail
        self.intended = chain
        if a.slot and chain:
            self.bundles_log.append([self.tick, self.number, a.slot, chain])
        super().assign(a, strategy)


class BundleDispatch(CrossingDispatch):
    def step(self, case, t, fleet, live, entering):
        if t == 0:
            self.cancelled = set()
            for r in fleet:
                r.bundles_log = []
                r.cancelled = self.cancelled
        # Once a charger has been requested, do not intercept the trip home.
        if entering is not None:
            entering.claimed_by = {}
            for p in live:
                if p.goal and p.goal.slot:
                    for slot in p.intended:
                        entering.claimed_by.setdefault(slot, []).append(p.goal.face)
        for r in self.station.inbound:
            r.retried = True
        pending = [(r, r.goal.slot) for r in live if r.goal and r.goal.slot]
        super().step(case, t, fleet, live, entering)
        for r, slot in pending:
            if r.goal and not r.goal.slot and r.mode not in ("lift", "fill"):
                self.cancelled.add(slot)

    def reward_state(self, r):
        return (
            5 * r.delivered
            + 4 * r.filled
            - 1.04 * (r.busy + r.turn_cost)
            - 0.6 * r.waits
            - 45 * r.empty_count
            - 1000 * (r.mode in ("burn", "off", "empty"))
        )

    def offers_for(self, r, actions, live, distance):
        self.claims = {
            slot for p in live if p is not r and p.goal and p.goal.slot for slot in p.intended
        }
        r.plans = bundle_plans(r, actions, self.claims)
        return super().offers_for(r, actions, live, distance)

    def assignment_features(self, r, actions, est, x):
        base = super().assignment_features(r, actions, est, x)
        extra = []
        for a in actions:
            b = r.plans[a.slot]
            extra.append(
                [
                    len(b.tail) / 2,
                    b.gain / 80,
                    b.saved / 120,
                    b.detour / 50,
                    min(1, b.buffer / 50),
                    int(a.slot in self.claims),
                    int(bool(r.intended) and r.intended[0] == a.slot),
                    int(a.slot in r.case.incoming and bool(b.tail)),
                    int(r.working and not r.productive and not r.value),
                    r.empty_count / 3,
                ]
            )
        return np.column_stack((base, extra))

    def adjust_bids(self, r, actions, est, x, bids, distance):
        bids = super().adjust_bids(r, actions, est, x, bids, distance)
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            b = r.plans[a.slot]
            bids[i] += self.cfg["bundle"] * (b.gain / 40 + b.saved / 90 - b.detour / 65)
            bids[i] += self.cfg["follow"] * (x[i, 106] - x[i, 105])
            if a.slot in r.case.incoming:
                bids[i] += self.cfg["pair_s"] * x[i, 107]
        return bids
