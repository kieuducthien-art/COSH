"""Central Double-DQN chooses an outbound fleet size, including zero for full recall."""
import numpy as np

from src.simulation.fleet import MANA
from .team import Team, door_limit, features

LEARNED = "5D Double-DQN"
FIXED = "5D Ngưỡng 5C"
INPUTS = 22


def observations(case, t, fleet, live, distance, previous):
    """One row per feasible cap. Only current and past observations are used."""
    alive = [r for r in fleet if r.mode not in ("burn", "off", "empty")]
    n = len(alive)
    working = [r for r in live if not r.goal or r.goal.slot]
    home = max((r.home[r.position] for r in live), default=0)
    pressure = 1 / (1 + distance/10)
    state = [t/case.limit, min(1, distance/25), pressure, min(1, len(case.frame(t))/200),
             n/3, len(live)/3, len(working)/3, previous/3,
             sum(r.value for r in live)/300, min(1, home/40),
             min((r.mana for r in alive), default=0)/MANA,
             sum(r.delivered for r in fleet)/500,
             sum(bool(fleet[0].run.memory[s].qty) for s in case.items)/max(1, len(case.items))]
    return np.array([state + [int(k == j) for j in range(4)] +
                     [k/3, k*pressure, k*t/(3*case.limit), max(0,len(working)-k)/3,
                      max(0,k-len(live))/3] for k in range(n+1)], dtype=float)


class Dispatch(Team):
    def __init__(self, picker, hp, control, policy=LEARNED, explore=None):
        super().__init__(picker, hp, policy)
        self.control, self.explore = control, explore
        self.cap, self.log, self.last = 0, [], None

    def observe(self, fleet, choices):
        # Potential-based shaping. No credit for undelivered cargo at timeout.
        score = sum(self.reward_state(r) for r in fleet)/100
        phi = .45*sum(r.value for r in fleet if r.mode not in ("off", "burn", "empty"))/100
        if self.last is not None:
            x, start, before = self.last
            reward = score-start-before + (self.cfg["gamma"]*phi if len(choices) else 0)
            self.samples.append((x, reward, choices))
        return score, phi

    def capacity(self, case, t, fleet, live, distance):
        if self.policy == FIXED:
            return door_limit(distance, len(fleet), self.cfg["door_distances"])
        if t % self.cfg["interval"] == 0:
            x = observations(case, t, fleet, live, distance, self.cap)
            score, phi = self.observe(fleet, x)
            q = self.control.scores(x)
            self.cap = int(q.argmax())
            if self.explore:
                rng, epsilon = self.explore
                if rng.random() < epsilon:
                    self.cap = int(rng.integers(len(q)))
            self.last = x[self.cap], score, phi
            self.log.append([t, self.cap, q.tolist()])
        return self.cap

    def step(self, case, t, fleet, live, entering):
        if t == case.limit:
            self.observe(fleet, [])
        super().step(case, t, fleet, live, entering)

    def offers_for(self, r, actions, live, distance):
        # Same local selector for both the learned and fixed-cap comparison.
        x = features(r, actions, live, distance)
        q = self.model.scores(x)
        bids = .25*q
        for i, a in enumerate(actions):
            if not a.slot:
                bids[i] = 0.
                continue
            steps = a.home if r.position == r.exit else a.steps
            duration = steps + a.lift + a.home
            detour = max(1, duration-r.home[r.position])
            budget = min(r.mana, r.limit-r.tick)
            pressure = max(0, duration/max(1, min(distance, a.fire)*3.5)-1)
            bids[i] += a.value/(4+detour) - .18*max(0, 1-3*x[i, -4])
            bids[i] -= (1+r.value/70)*pressure
            if duration > budget or a.fire <= 1:
                bids[i] -= 50
        return x, q, bids
