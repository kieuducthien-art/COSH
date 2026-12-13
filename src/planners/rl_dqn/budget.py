"""5G. Budgeted actions and fleet-size priors for three fine-tuned Q networks."""
from dataclasses import replace
from functools import lru_cache

import numpy as np

from src.planners.rl_dqn.dispatch import observations
from src.planners.rl_dqn.team import features
from src.planners.trip import HYBRID, PLANNERS
from src.simulation.dock_priority import ProtectedJoint
from src.simulation.env_warehouse_fire import exit_distances
from src.simulation.fleet import MANA
from src.simulation.replenishment import MixedVehicle

POLICY = "5G Double-DQN"
# Keep this cache separate from the exit map used on every trip.
distances = lru_cache(maxsize=96)(exit_distances.__wrapped__)


class BudgetVehicle(MixedVehicle):
    def corridor_margin(self, face, travel, lift, pace):
        """Check every step of a shortest static return against the current fire front."""
        time = travel + lift
        cell = face
        while cell != self.exit:
            if self.distance_to_fire(cell)*pace < time+4:
                return False
            cell = min(self.grid.get_neighbors(cell), key=self.home.get)
            time += 1
        return True

    def actions(self, claimed=()):
        available = super().actions(claimed)
        if self.parcel:
            return available
        door = self.distance_to_fire(self.exit)
        options = []
        for a in available:
            if not a.slot:
                options.append(a)
                continue
            # Pick a reachable face by total aisle distance. No future fire frames.
            dist = self.home if self.position == self.exit else distances(self.grid, self.position)
            faces = [p for p in self.layout.faces(a.slot) if p not in self.burned and p in dist]
            if not faces:
                continue
            p = min(faces, key=lambda p: (dist[p]+self.home[p], dist[p], p))
            travel, back = dist[p], self.home[p]
            danger = self.distance_to_fire(p)
            duration = travel+a.lift+back
            reserve = self.plan_config["buffer_ticks"]
            if duration > min(self.limit-self.tick, MANA-reserve):
                continue
            if self.mode != "queue" and duration+reserve > self.mana:
                continue
            if danger < 3 or travel+a.lift > danger*4 or duration > door*4:
                continue
            pace = self.plan_config.get("pace")
            if pace and door <= 25 and not self.corridor_margin(p, travel, a.lift, pace):
                continue
            options.append(replace(a, face=p, steps=travel, home=back, fire=danger,
                                   slack=self.limit-self.tick-duration))
        return options or [self.return_action()]


class BudgetDispatch(ProtectedJoint):
    def __init__(self, models, config, station, exploration=None):
        super().__init__(models, config, station)
        self.exploration = exploration
        self.capacity_q = []
        self.fire_recalls = []

    def step(self, case, t, fleet, live, entering):
        if t == 0:
            for r in fleet:
                r.plan_config = self.cfg
        pace = self.cfg.get("pace")
        if t < case.limit and pace:
            for r in live:
                if not r.goal or not r.goal.slot or r.distance_to_fire(r.exit) > 25:
                    continue
                left = max(0, r.goal.lift-r.lifting)
                # The floor is undirected. Reuse a single BFS for the whole approach.
                travel = distances(r.grid, r.goal.face)[r.position]
                if not r.corridor_margin(r.goal.face, travel, left, pace):
                    self.fire_recalls.append([t,r.number])
                    r.assign(r.return_action(), PLANNERS[HYBRID])
        super().step(case, t, fleet, live, entering)

    def capacity(self, case, t, fleet, live, distance):
        if t % self.cfg["interval"] == 0:
            x = observations(case, t, fleet, live, distance, self.cap)
            score, phi = self.observe(fleet, x)
            q = self.control.scores(x)
            self.capacity_q.append(q.tolist())
            k = np.arange(len(q))
            # Encourage parallel trips in open conditions, discourage congestion at a hot gate.
            bonus = self.cfg["parallel"] * k * min(1., max(0., (distance-5)/14))
            values = q + bonus - .45*np.maximum(0, k - distance/5)
            stop, single, pair = self.cfg.get("gate", (4, 0, 0))
            ceiling = 0 if distance <= stop else 1 if distance <= single else 2 if distance <= pair else 3
            values[ceiling+1:] -= 10
            if single and stop < distance <= single and len(q)>1:
                values[1] += .4
            self.cap = int(self.exploration[0].integers(len(q)) if self.exploring() else values.argmax())
            self.last = x[self.cap], score, phi
            self.log.append([t, self.cap, values.tolist()])
        return self.cap

    def offers_for(self, r, actions, live, distance):
        buffer = self.cfg["buffer_ticks"]
        x = np.column_stack((features(r, actions, live, distance),
            [[int(a.slot in r.case.incoming), r.mana/MANA, (r.mana-a.steps-a.lift-a.home)/MANA,
              len(r.run.memory.cartons)/self.cfg["fill_count"]] for a in actions]))
        q = self.model.scores(x)
        bids = self.cfg["q_weight"]*q
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            cost = a.steps+a.lift+a.home
            extra = max(1, cost-r.home[r.position])
            # A putaway can be followed immediately by a pick. It earns credit at the rack.
            fill = a.slot in r.case.incoming
            bids[i] += (a.value + 8*fill)/(5+extra)
            bids[i] -= .12*max(0, 1-3*x[i,25])
            bids[i] -= .3*(cost/(4*distance))**2
            if cost+buffer > r.mana:
                bids[i] -= 3
        if self.exploring():
            bids = self.exploration[0].random(len(actions))
        return x, q, bids

    def charge_scores(self, r, x):
        scores = self.network.scores(x).tolist()
        a = r.goal
        need = a.steps + a.lift + a.home + self.cfg["buffer_ticks"]
        if r.mode == "queue":
            # Prefer charging before departure to abandoning a load in the aisle.
            scores[1] += min(1., (need + 30 - r.mana)/100)
        else:
            scores[1] -= self.cfg["road_cost"]
        return scores
