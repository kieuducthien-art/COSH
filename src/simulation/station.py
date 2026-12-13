"""One off-floor charger accessed only through the outbound dock."""
from collections import deque

from .fleet import MANA


class Station:
    def __init__(self, rate):
        if type(rate) is not int or rate <= 0:
            raise ValueError("Charge rate must be a positive integer")
        self.rate = rate
        self.inbound = set()
        self.line = deque()
        self.events = []

    def request(self, robot, tick):
        assert robot not in self.inbound and robot not in self.line
        self.inbound.add(robot)
        self.events.append([tick, robot.number, "request", robot.mana])
        if robot.mode == "queue":
            self.join(robot, tick)

    def join(self, robot, tick):
        assert robot.position == robot.exit and not robot.value
        self.inbound.remove(robot)
        self.line.append(robot)
        robot.mode = "plug_wait" if len(self.line) > 1 else "charge"
        self.events.append([tick, robot.number, robot.mode, robot.mana])

    def arrivals(self, fleet, tick):
        for r in fleet:
            if r not in self.inbound:
                continue
            if r.mode in ("burn", "off", "empty") or (not r.mana and r.position != r.exit):
                self.inbound.remove(r)
                self.events.append([tick, r.number, "failed", r.mana])
            elif r.mode == "queue":
                self.join(r, tick)

    def advance(self, tick):
        if not self.line:
            return
        r = self.line[0]
        r.mana = min(MANA, r.mana+self.rate)
        if r.mana == MANA:
            self.line.popleft()
            r.mode = "queue"
            self.events.append([tick, r.number, "full", r.mana])
            if self.line:
                nxt = self.line[0]
                nxt.mode = "charge"
                self.events.append([tick, nxt.number, "charge", nxt.mana])
