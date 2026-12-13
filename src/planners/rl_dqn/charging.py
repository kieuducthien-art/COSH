"""Shared Double-DQN for charging, with a frozen 5D fixed-cap picker."""
import numpy as np

from src.core.heuristics import manhattan
from src.planners.trip import HYBRID, PLANNERS
from src.simulation.fleet import MANA
from .dispatch import Dispatch, FIXED

RULE = "5D + sạc 50"
LEARN = "5E Double-DQN"
INPUTS = 20


def encode_charge(r, station, distance):
    a = r.goal
    home = r.home[r.position]
    steps = a.home if r.position == r.exit else manhattan(r.position, a.face)
    duration = steps + max(0, a.lift-r.lifting) + a.home
    left = r.limit-r.tick
    deficit = (duration-r.mana)/100
    reserve = (r.mana-home)/MANA
    waiting = sum((MANA-p.mana+station.rate-1)//station.rate for p in station.line)
    state = [r.mana/MANA, home/100, reserve, duration/MANA, deficit, left/r.limit,
             r.value/120, a.value/50, int(r.position == r.exit), min(1, distance/40),
             min(1, r.distance_to_fire(a.face)/30), waiting/40, len(station.inbound)/3,
             min(1, (left-r.mana)/100)]
    return np.array([state+[k, k*reserve, k*deficit, k*waiting/40,
                            k*int(home == 0), k*r.value/120] for k in (0, 1)])


class Charging(Dispatch):
    def __init__(self, picker, config, station, name, network=None, exploration=None):
        super().__init__(picker, config, None, FIXED)
        self.station, self.name, self.network = station, name, network
        self.exploration = exploration
        self.reviews, self.previous = [], {}

    def transition_charge(self, r, fleet, choices, chosen=None):
        if not self.exploration:
            return
        score = (.8*self.reward_state(r) + .2*sum(map(self.reward_state, fleet)))/100
        if r in self.previous:
            x, start, cargo, cost = self.previous.pop(r)
            reward = score-start-cargo-cost
            if chosen is not None:
                reward += self.cfg["gamma"]*.004*r.value
            elif r.mode == "empty":
                reward -= .45
            self.samples.append((x, reward, choices))
        if chosen is not None:
            self.previous[r] = choices[chosen], score, .004*r.value, .05*chosen

    def step(self, case, t, fleet, live, entering):
        if t == case.limit:
            for r in list(self.previous):
                self.transition_charge(r, fleet, [])
            return
        fresh = {r for r in live if r.goal is None}
        super().step(case, t, fleet, live, entering)
        for r in live + ([entering] if entering else []):
            if not r.goal or not r.goal.slot or r.mana >= min(MANA, case.limit-t):
                continue
            if r is not entering and r not in fresh and t % self.cfg["review"]:
                continue
            x = encode_charge(r, self.station, self.trace[-1][0])
            if self.name == RULE:
                values, action = [], int(r.mana <= self.cfg["reserve"])
            else:
                values = self.network.scores(x).tolist()
                # Two action biases selected out of sample, kept at zero during training.
                dock, road = self.cfg.get("bias", (0., 0.))
                values[1] += dock if r.position == r.exit else road
                action = int(np.argmax(values))
                if self.exploration:
                    rng, eps = self.exploration
                    if rng.random() < eps:
                        action = int(rng.integers(2))
            self.transition_charge(r, fleet, x, action)
            self.reviews.append([t, r.number, action, values, r.mana, r.home[r.position]])
            if action:
                r.release()
                if r is not entering:
                    r.assign(r.return_action(), PLANNERS[HYBRID])
                self.station.request(r, t)
