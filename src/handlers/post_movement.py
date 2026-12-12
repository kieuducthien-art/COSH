"""Tick-by-tick service safety, atomic transfers and post-pick decisions."""
from math import inf

from src.core.heuristics import manhattan
from .pre_movement import safe_pick_return, safe_route


def clearance(p, fire, humans):
    person = min((manhattan(p, h) for h in humans), default=inf)
    return min(person, fire.fire_dist(p))


def escape_step(grid, position, fire, humans):
    choices = [p for p in grid.get_neighbors(position) if clearance(p, fire, humans) > 1]
    return max(choices, key=lambda p: clearance(p, fire, humans), default=None)


def commit_service(operation, pipeline, slot, sku, qty, tick):
    if operation == "pick":
        pipeline.commit_pick(slot, sku, qty, tick)
    elif operation == "fill":
        pipeline.commit_fill(slot, sku, qty, tick)
    else:
        raise ValueError("Expected pick or fill")


def after_pick(layout, pick, position, candidate, fire, config, values, time_cost=1, blocked=()):
    """Compare delivered cargo value minus remaining ticks for both actions."""
    escape = safe_route(layout.floor.grid, position, [layout.floor.exit], fire, blocked=blocked)
    if not escape:
        return "hold", None
    cargo = sum(values[s] * qty for s, qty in pick.basket.contents.items())
    exit_score = cargo - time_cost * (len(escape) - 1)
    slot, sku = candidate
    if slot in pick.targets(sku):
        trip = safe_pick_return(layout, position, slot, fire,
                                layout.service_ticks(slot, "pick", 1, config), blocked)
        if trip and cargo + values[sku] - time_cost * trip[0] > exit_score:
            return "pick", trip[1]
    return "exit", escape
