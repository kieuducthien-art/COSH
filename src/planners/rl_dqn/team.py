"""Parameter-sharing Double-DQN with exclusive slot assignment on a shared floor."""
from itertools import product

import numpy as np

from src.core.heuristics import manhattan
from src.planners.trip import HYBRID, PLANNERS
from .features import FEATURES, encode


SHARED, MATCH, AUTO = "5C Q", "5C Ghép", "5C Linh hoạt"
POLICIES = (SHARED, MATCH, AUTO)
TEAM_FEATURES = FEATURES + ("active_peers", "peer_load", "peer_returns", "peer_distance",
                            "target_clearance", "exit_clearance", "yield_fraction", "value_per_tick")


def door_limit(distance, count, thresholds):
    """Limit outbound assignments, allowing returning vehicles to finish on the floor."""
    return min(count, sum(distance > edge for edge in thresholds))


def clearance(face, others):
    return min((manhattan(face, p) for p in others), default=12)


def features(robot, actions, live, distance):
    peers = [r for r in live if r is not robot]
    reserved = [r.goal.face for r in peers if r.goal and r.goal.slot]
    common = [len(peers)/2, sum(r.value for r in peers)/250,
              sum(bool(r.goal and not r.goal.slot) for r in peers)/2,
              min(12, clearance(robot.position, [r.position for r in peers]))/12]
    extra = [common + [min(12, clearance(a.face, reserved))/12, min(24, distance)/24,
                       robot.waits / max(1, robot.busy), a.value/(4*(1+a.steps+a.lift+a.home))]
             for a in actions]
    return np.column_stack((encode(robot, actions), extra))


def allocation(offers, penalty):
    """Exact search among simultaneous bids (up to three bidders), excluding duplicate slots."""
    best, value = None, -np.inf
    for combination in product(*offers):
        picks = [a for a, _, _ in combination if a.slot is not None]
        if len({a.slot for a in picks}) != len(picks):
            continue
        score = sum(bid for _, bid, _ in combination)
        score -= penalty*sum(max(0, 1-manhattan(a.face, b.face)/4)
                             for i, a in enumerate(picks) for b in picks[:i])
        if score > value:
            best, value = combination, score
    return best


class Team:
    """One instance per shift. Training collects transitions between each robot's decisions."""
    def __init__(self, model, config, policy, rng=None, epsilon=0):
        self.model, self.cfg, self.policy = model, config, policy
        self.rng, self.epsilon = rng, epsilon
        self.pending, self.samples = {}, []
        self.trace, self.decisions = [], []
        self.retiring = set()

    @staticmethod
    def reward_state(r):
        # Potential on undelivered cargo vanishes at the terminal state.
        penalty = 100 if r.mode in ("burn", "off") else 0
        return r.delivered - r.busy*r.case.cfg["time_cost"] - penalty

    def transition(self, robot, fleet, candidates, chosen=None):
        if self.rng is None:
            return
        score = .65*self.reward_state(robot)+.35*sum(self.reward_state(p) for p in fleet)
        if chosen is not None:
            score += .3*robot.value
        if robot in self.pending:
            x, start = self.pending.pop(robot)
            self.samples.append((x, (score-start)/100, candidates))
        if chosen is not None:
            self.pending[robot] = (chosen, score)

    def capacity(self, case, t, fleet, live, distance):
        return (door_limit(distance, len(fleet), self.cfg["door_distances"])
                if self.policy == AUTO else len(fleet))

    def offers_for(self, r, actions, live, distance):
        x = features(r, actions, live, distance)
        q = self.model.scores(x)
        bids = q.copy()
        if self.policy != SHARED:
            for i, a in enumerate(actions):
                if a.slot:
                    cost = 1+a.steps+a.lift+max(0, a.home-r.home[r.position])
                    bids[i] += self.cfg["productivity"]*a.value/cost
                    bids[i] -= self.cfg["crowding"]*max(0, 1-3*x[i, -4])
        return x, q, bids

    def door_distance(self, case, t):
        return min(manhattan(case.layout.floor.exit, p) for p in case.frame(t))

    def step(self, case, t, fleet, live, entering):
        if t == case.limit:
            for r in list(self.pending):
                self.transition(r, fleet, [])
            return
        distance = self.door_distance(case, t)
        limit = self.capacity(case, t, fleet, live, distance)
        self.retiring.intersection_update(live)
        # Prefer to recall vehicles with cargo and those closest to the exit.
        working = [r for r in live if r not in self.retiring and not (r.goal and not r.goal.slot)]
        excess = max(0, len(working)-limit)
        recalled = sorted(working, key=lambda r: (-r.value, r.home[r.position], r.number))[:excess]
        for r in recalled:
            r.assign(r.return_action(), PLANNERS[HYBRID])
            self.retiring.add(r)
        ready = [r for r in live if not r.goal]
        if entering and len(live) < limit:
            ready.append(entering)
        self.trace.append([distance, limit, [r.number for r in recalled]])
        if not ready:
            return
        taken = {r.goal.slot for r in live if r.goal and r.goal.slot}
        offers, candidates = [], []
        for r in ready:
            actions = r.actions(taken)
            if r is entering and not actions[0].slot:
                continue
            x, q, bids = self.offers_for(r, actions, live, distance)
            if self.rng is not None and self.rng.random() < self.epsilon:
                bids = self.rng.random(len(actions))
            choices = [(a, float(bids[i]), i) for i, a in enumerate(actions)]
            # A private return option makes scarce-stock assignments feasible.
            if not any(a.slot is None for a in actions):
                choices.append((r.return_action(), -1e4, None))
            offers.append(choices)
            candidates.append((r, x, q))
        if self.policy == SHARED:
            selected = []
            for options in offers:
                top = max((item for item in options if item[0].slot not in taken), key=lambda z: z[1])
                selected.append(top)
                if top[0].slot:
                    taken.add(top[0].slot)
        else:
            selected = allocation(offers, self.cfg["crowding"])
        for (r, x, q), (action, bid, index) in zip(candidates, selected):
            if index is not None:
                self.transition(r, fleet, x, x[index])
                self.decisions.append([t, r.number, action.slot, round(float(q[index]), 4),
                                       round(bid, 4), len(candidates), index != int(q.argmax())])
            if r is not entering or action.slot:
                r.assign(action, PLANNERS[HYBRID])
