"""Three Double-DQN policies operating on a shared shift and a per-tick energy reserve."""
import numpy as np

from src.planners.trip import HYBRID, PLANNERS
from .charging import Charging, LEARN
from .dispatch import observations
from .team import features

RAW = "5F DDQN"
SAFE = "5F DDQN + dự phòng"
BASE = "5E + Fill"
HEADS = ("capacity", "assignment", "charge")


class Joint(Charging):
    def __init__(self, models, config, station, guard=True, exploration=None):
        super().__init__(models["assignment"], config, station, LEARN, models["charge"], exploration)
        self.control, self.guard = models["capacity"], guard
        self.streams = {k: [] for k in HEADS}
        self.pending_jobs = {}
        self.guards = []

    def reward_state(self, r):
        score = super().reward_state(r) + r.filled
        return score - 200*(r.mode == "empty")

    def exploring(self):
        return self.exploration and self.exploration[0].random() < self.exploration[1]

    def capacity(self, case, t, fleet, live, distance):
        if t % self.cfg["interval"] == 0:
            x = observations(case, t, fleet, live, distance, self.cap)
            score, phi = self.observe(fleet, x)
            q = self.control.scores(x)
            self.cap = int(self.exploration[0].integers(len(q)) if self.exploring() else q.argmax())
            self.last = x[self.cap], score, phi
            self.log.append([t, self.cap, q.tolist()])
        return self.cap

    def offers_for(self, r, actions, live, distance):
        extra = [[int(a.slot in r.case.incoming), r.mana/200, (r.mana-a.steps-a.lift-a.home)/200,
                  len(r.run.memory.cartons)/self.cfg["fill_count"]] for a in actions]
        x = np.column_stack((features(r, actions, live, distance), extra))
        q = self.model.scores(x)
        bids = q.copy()
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            steps = a.home if r.position == r.exit else a.steps
            duration = steps + a.lift + a.home
            detour = max(1, duration-r.home[r.position])
            bids[i] += .65*a.value/(4+detour)
            bids[i] -= max(0, duration/max(1, min(distance, a.fire)*3.5)-1)*(1+r.value/70)
            if duration > min(r.mana, r.limit-r.tick) or a.fire <= 1:
                bids[i] -= 50
        if self.exploring():
            bids = self.exploration[0].random(len(actions))
        return x, q, bids

    def transition(self, robot, fleet, candidates, chosen=None):
        if not self.exploration:
            return
        score = (.7*self.reward_state(robot)+.3*sum(map(self.reward_state, fleet)))/100
        cargo = .004*robot.value if chosen is not None else 0.
        if robot in self.pending_jobs:
            x, before, potential = self.pending_jobs.pop(robot)
            reward = score-before+self.cfg["gamma"]*cargo-potential
            self.streams["assignment"].append((x, reward, candidates))
        if chosen is not None:
            self.pending_jobs[robot] = chosen, score, cargo

    def observe(self, fleet, choices):
        self.samples = self.streams["capacity"]
        return super().observe(fleet, choices)

    def transition_charge(self, r, fleet, choices, chosen=None):
        self.samples = self.streams["charge"]
        super().transition_charge(r, fleet, choices, chosen)

    def step(self, case, t, fleet, live, entering):
        if t == case.limit:
            self.observe(fleet, [])
            for r in list(self.pending_jobs):
                self.transition(r, fleet, [])
        super().step(case, t, fleet, live, entering)
        if not self.guard or t == case.limit:
            return
        # Check after the three decisions, even during a lift or an ordinary return.
        for r in live + ([entering] if entering and entering.goal else []):
            if r in self.station.inbound or r.mana > r.home[r.position]+self.cfg["buffer_ticks"]:
                continue
            self.guards.append([t, r.number, r.mana, r.home[r.position]])
            if r is entering:
                r.release()
            elif not r.goal or r.goal.slot:
                r.assign(r.return_action(), PLANNERS[HYBRID])
            self.station.request(r, t)
