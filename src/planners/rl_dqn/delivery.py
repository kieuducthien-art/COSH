"""5H: delivery-aware Double-DQN with two-way fire screening."""

from dataclasses import replace
from functools import lru_cache

import numpy as np

from src.planners.rl_dqn.budget import BudgetDispatch
from src.planners.rl_dqn.team import features
from src.planners.trip import HYBRID, PLANNERS
from src.simulation.fleet import MANA
from src.simulation.replenishment import MixedVehicle

POLICY = "5H Double-DQN"


@lru_cache(maxsize=2)
def graph(grid):
    return {p: tuple(grid.get_neighbors(p)) for p in grid.nodes()}


@lru_cache(maxsize=2)
def _indexed_graph(grid):
    """Flatten the immutable graph once for repeated rack-distance queries."""
    cols = grid.cols
    adj = [()] * (grid.rows * cols)
    for (y, x), neighbors in graph(grid).items():
        adj[y * cols + x] = tuple(r * cols + c for r, c in neighbors)
    return adj


@lru_cache(maxsize=256)
def steps(grid, end):
    adj = _indexed_graph(grid)
    origin = end[0] * grid.cols + end[1]
    depth = [10**6] * len(adj)
    depth[origin] = 0
    todo = [origin]
    for p in todo:
        d = depth[p] + 1
        for i in adj[p]:
            if depth[i] > d:
                depth[i] = d
                todo.append(i)
    return depth


@lru_cache(maxsize=8192)
def path_to(grid, start, end):
    """Static witness with the same cardinal tie order as the navigator."""
    adj, d = graph(grid), steps(grid, end)

    def length(p):
        return d[p[0] * grid.cols + p[1]]

    if length(start) >= 10**6:
        return None
    result = []
    while start != end:
        start = min(adj[start], key=length)
        result.append(start)
    return tuple(result)


class FireField:
    """Incremental Manhattan lower bound. Only cells already observed can contribute."""

    def __init__(self, grid, exit_cell):
        self.yy, self.xx = np.ogrid[: grid.rows, : grid.cols]
        self.field = np.full((grid.rows, grid.cols), 10**6)
        self.seen = frozenset()
        self.halo = set()
        self.narrow = set()
        self.exit = exit_cell
        self.tick = -1

    def observe(self, t, fire):
        for y, x in fire - self.seen:
            np.minimum(self.field, np.abs(self.yy - y) + np.abs(self.xx - x), out=self.field)
            for dy in range(-2, 3):
                for dx in range(-2 + abs(dy), 3 - abs(dy)):
                    self.halo.add((y + dy, x + dx))
                    if (abs(dx) + abs(dy) <= 1 and 0 <= y+dy < self.field.shape[0]
                            and 0 <= x+dx < self.field.shape[1]):
                        self.narrow.add((y + dy, x + dx))
        self.narrow.discard(self.exit)
        self.halo.discard(self.exit)
        self.tick, self.seen = t, fire


class DeliveryVehicle(MixedVehicle):
    def distance_to_fire(self, p):
        if hasattr(self, "front") and self.front.tick == self.tick:
            return int(self.front.field[p])
        return super().distance_to_fire(p)

    def margin(self, face, lift):
        out = path_to(self.grid, self.position, face)
        back = path_to(self.grid, face, self.exit)
        if out is None or back is None:
            return -1000
        steps_left = out + (face,) * lift + back[:-1]
        field = self.front.field
        pace = self.plan_config["spread_ticks"]
        if self.plan_config.get("shield"):
            pace = self.plan_config["near_pace"] if int(field[self.exit]) <= 25 else 6
        return min((pace * int(field[p]) - t for t, p in enumerate(steps_left, 1)), default=1000)

    def actions(self, claimed=()):
        options = []
        cfg = self.plan_config
        reserve = cfg["buffer_ticks"]
        budget = min(
            self.limit - self.tick, (MANA if self.mode == "queue" else self.mana) - reserve
        )
        self.margins = {}
        if budget < self.home[self.position] or self.parcel:
            return [self.return_action()]
        dist = steps(self.grid, self.position)
        for a in super().actions(claimed):
            if not a.slot:
                options.append(a)
                continue
            faces = []
            for p in self.layout.faces(a.slot):
                walk = dist[p[0] * self.grid.cols + p[1]]
                cost = walk + a.lift + self.home[p]
                if cost <= budget and self.distance_to_fire(p) >= 3:
                    faces.append((cost, walk, p))
            for cost, walk, p in sorted(faces):
                if cfg.get("shield"):
                    if cost > cfg["door_budget"] * self.distance_to_fire(self.exit):
                        break
                    if walk + a.lift > 4 * self.distance_to_fire(p):
                        continue
                margin = self.margin(p, a.lift)
                if margin < cfg["fire_buffer"]:
                    continue
                options.append(
                    replace(
                        a,
                        face=p,
                        steps=walk,
                        home=self.home[p],
                        fire=self.distance_to_fire(p),
                        slack=self.limit - self.tick - cost,
                    )
                )
                self.margins[a.slot] = margin
                break
        return options or [self.return_action()]

    def propose(self, policy, forbidden):
        if self.plan_config.get("shield") and not self.goal.slot:
            # Prefer short evacuation over circling a fire. Try one cell
            # clearance, then the shortest currently open way if blocked.
            narrow = self.front.narrow
            dest, mode = super().propose(policy, forbidden | narrow)
            if mode == "wait" or (self.path and len(self.path) > self.home[self.position] + 3):
                self.cut = False
                return super().propose(policy, forbidden)
            return dest, mode
        # Neither D* Lite nor the fallback can cross a burning cell.
        # Drop the wider margin only for an obstructed return.
        dest, mode = super().propose(policy, forbidden | self.front.halo)
        if mode == "wait" and self.goal and not self.goal.slot and not self.cut:
            return super().propose(
                policy,
                forbidden
                | {
                    p
                    for p in self.front.halo
                    if 0 <= p[0] < self.grid.rows
                    and 0 <= p[1] < self.grid.cols
                    and self.front.field[p] <= 1
                },
            )
        return dest, mode


def bundle(r, actions):
    """Estimate the best extra delivery per tick over a short sequence of picks.

    Only the first job is claimed. Later stops are evaluated again when it completes.
    """
    cfg = r.plan_config
    available = min(r.limit - r.tick, (MANA if r.mode == "queue" else r.mana) - cfg["buffer_ticks"])
    picks = [a for a in actions if a.slot in r.case.items]
    cols = r.grid.cols
    free = r.run.pick.basket.free
    result = []
    for a in actions:
        if not a.slot:
            result.append((0.0, 0.0, 0.0))
            continue
        fill = a.slot in r.case.incoming
        initial = a.steps + a.lift
        first = cfg["fill_credit"] if fill else a.value
        base = r.home[r.position]

        def score(value, duration):
            return value / (cfg["overhead"] + max(1, duration - base))

        best = (score(first, initial + a.home), first, initial + a.home)
        if free > int(not fill):
            d = steps(r.grid, a.face)
            for b in picks:
                if b is a:
                    continue
                arrive = initial + d[b.face[0] * cols + b.face[1]] + b.lift
                cost = arrive + b.home
                if (
                    cost > available
                    or cost - b.steps - b.lift - b.home > r.margins[b.slot] - cfg["fire_buffer"]
                ):
                    continue
                best = max(best, (score(first + b.value, cost), first + b.value, cost))
                if free <= 1 + int(not fill):
                    continue
                onward = steps(r.grid, b.face)
                for c in picks:
                    if c is a or c is b:
                        continue
                    cost = arrive + onward[c.face[0] * cols + c.face[1]] + c.lift + c.home
                    if (
                        cost <= available
                        and cost - c.steps - c.lift - c.home
                        <= r.margins[c.slot] - cfg["fire_buffer"]
                    ):
                        best = max(
                            best,
                            (
                                score(first + b.value + c.value, cost),
                                first + b.value + c.value,
                                cost,
                            ),
                        )
        result.append(best)
    return result


class DeliveryDispatch(BudgetDispatch):
    def __init__(self, models, config, station, exploration=None):
        super().__init__(models, config, station, exploration)
        self.safety = []
        self.bundles = []

    def reward_state(self, r):
        return (
            super().reward_state(r)
            + 0.6 * r.delivered
            - 0.4 * r.filled
            - 300 * (r.mode in ("burn", "off", "empty"))
        )

    def step(self, case, t, fleet, live, entering):
        if t == 0:
            self.front = FireField(fleet[0].grid, fleet[0].exit)
            for r in fleet:
                r.front = self.front
        self.front.observe(t, case.frame(t))
        if t < case.limit:
            for r in live:
                if not r.goal or not r.goal.slot:
                    continue
                margin = r.margin(r.goal.face, max(0, r.goal.lift - r.lifting))
                if margin < self.cfg["fire_buffer"] or int(self.front.field[r.position]) <= 2:
                    self.safety.append([t, r.number, margin, r.value])
                    self.fire_recalls.append([t, r.number])
                    r.assign(r.return_action(), PLANNERS[HYBRID])
        super().step(case, t, fleet, live, entering)

    def door_distance(self, case, t):
        # step() has already updated the exact Manhattan field for this tick.
        return int(self.front.field[self.front.exit])

    def offers_for(self, r, actions, live, distance):
        estimates = bundle(r, actions)
        state = []
        for a, (rate, value, cost) in zip(actions, estimates):
            state.append(
                [
                    int(a.slot in r.case.incoming),
                    r.mana / MANA,
                    (r.mana - a.steps - a.lift - a.home) / MANA,
                    len(r.run.memory.cartons) / self.cfg["fill_count"],
                    rate / 4,
                    value / 150,
                    cost / MANA,
                    min(1, r.margins.get(a.slot, 100) / 100),
                ]
            )
        x = np.column_stack((features(r, actions, live, distance), state))
        q = self.model.scores(x)
        bids = self.cfg["q_weight"] * q
        for i, (a, (rate, value, cost)) in enumerate(zip(actions, estimates)):
            if not a.slot:
                continue
            duration = a.steps + a.lift + a.home
            fill = a.slot in r.case.incoming
            bids[i] += (
                rate + 0.18 * a.value / (6 + max(1, duration - r.home[r.position])) + 0.09 * fill
            )
            bids[i] -= 0.15 * max(0, 1 - 3 * x[i, 25])
            if distance > 25 and not fill:
                bids[i] += self.cfg.get("urgency", 0) * a.value / (50 + r.margins[a.slot])
                if r.mode == "queue" and r.tick < 150:
                    weight = self.cfg.get("early", 0)
                    bids[i] += weight * min(2, a.home / (8 + a.fire)) * value / 100
                elif r.mode != "queue":
                    detour = max(0, duration - r.home[r.position])
                    bids[i] += self.cfg.get("combine", 0) * a.value / (8 + detour)
            if duration + self.cfg["buffer_ticks"] > r.mana:
                bids[i] -= 3
        if self.exploring():
            bids = self.exploration[0].random(len(actions))
        if not self.exploration:
            self.bundles.append((r.tick, r.number, {a.slot: e for a, e in zip(actions, estimates)}))
        return x, q, bids
