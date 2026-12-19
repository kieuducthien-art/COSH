"""Matched 5AC scenarios. Fixed hazardous stock is separate from the order book."""

from random import Random
from src.core.heuristics import manhattan
from src.simulation.pedestrians import add_pedestrians
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.racks_3d import RackMemory


class CascadeFire(FireDynamics):
    def __init__(self, layout, memory, probability, seed, goods):
        super().__init__(layout, memory, probability, seed)
        self.remaining = set(goods)
        self.blasts = []

    def cascade(self, sources, tick):
        wave = set(sources)
        depth = 0
        while wave and self.remaining:
            triggers = sorted(
                p
                for p in self.remaining
                if p in wave or any(q in wave for q in self.layout.grid.adjacent(p))
            )
            self.remaining.difference_update(triggers)
            wave = set()
            for y, x in triggers:
                cells = {
                    (y + dy, x + dx)
                    for dy in range(-2, 3)
                    for dx in range(-2, 3)
                    if abs(dx) + abs(dy) <= 2 and self._flammable((y + dy, x + dx))
                }
                self.blasts.append([tick, depth, (y, x), sorted(cells)])
                wave.update(cells - self._burned)
            if wave:
                self._record(wave, tick)
            depth += 1

    def ignite(self, p, tick=0):
        super().ignite(p, tick)
        self.cascade([p], tick)

    def step(self, tick):
        new = super().step(tick)
        previous = self._burned.copy() if self.remaining else None
        self.cascade(new, tick)
        return new if previous is None else new | frozenset(self._burned - previous)


def initial_case(seed, mixed=True):
    """Only the initial warehouse, alarm and order book. No future fire or patrol frames."""
    from experiments.baseline_p5p import old

    case = old.train.make_case(1, "near", seed, True)
    floor = case.layout.floor
    rng = Random(seed + 31000)
    y = rng.randint(4, 10)
    origin = (y, floor.exit[1] - (13 + seed % 6 - y))
    occupied = {s[:2] for s in (*case.items, *case.incoming)}
    pool = sorted(p for p in floor.shelves - occupied if 5 <= manhattan(p, origin) <= 11)
    first = rng.choice(pool)
    goods = {first}
    for _ in range(2):
        peers = [p for p in pool if p not in goods and min(manhattan(p, s) for s in goods) <= 3]
        if peers:
            goods.add(rng.choice(peers))
    case.goods = sorted(goods)
    case.fire = CascadeFire(
        floor, RackMemory(case.layout.slots), case.cfg["spread_probability"], seed, goods
    )
    case.fire.ignite(origin)
    case.frames = [case.fire.burned]
    if not mixed:
        case.incoming = {}
    return case


def make_case(seed, mixed=True):
    return add_pedestrians(initial_case(seed, mixed))
