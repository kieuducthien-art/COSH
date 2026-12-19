"""Features available at the dock before a departure decision."""

import json
from functools import lru_cache
from math import exp
from pathlib import Path

from src.core.heuristics import manhattan
from src.planners.rl_dqn.cadence import travel_ticks
from src.planners.rl_dqn.flow import straight
from src.planners.rl_dqn.peer_cost import EastPeerDispatch, PeerDispatch


def launch_features(r, a):
    y, x = r.origin
    e = r.exit[1] - x
    w = r.exit[1] - a.face[1]
    ticks = travel_ticks(a.steps) + a.lift
    finish = r.tick + ticks + travel_ticks(a.home)
    path = straight(r.grid, r.position, a.face, r.heading)[2]
    dist = min(int(r.front.field[z]) for z in path)
    rack = min(manhattan(a.face, g) for g in r.case.goods)
    near = min(manhattan(z, g) for g in r.case.goods for z in path)
    g = r.plan_config["initial_gap"]
    return dict(
        t=r.tick,
        who=r.number,
        h=a.home,
        fire=a.fire,
        lift=a.lift,
        border=min(r.top, r.gap),
        row=a.face[0],
        west=w,
        slack=r.margins[a.slot],
        door=r.door,
        top=r.top,
        east=r.gap,
        goods=r.rack_gap,
        ini=g,
        north=y,
        right=e,
        wave=len(r.burned),
        pulse=r.growth,
        qty=len(r.neighbors),
        proximity=rack,
        along=near,
        close=dist,
        reserve1=5 * dist - ticks,
        reserve2=(g - 1) * 4 + max(0, (near - 2)) * 4 - r.tick - ticks,
        left=4 * y + travel_ticks(e) - finish,
        down=4 * e + travel_ticks(y) - finish,
        gfirst=min(v for v, u in r.case.goods),
        glast=min(r.exit[1] - u for v, u in r.case.goods),
        load=int(a.slot in r.case.incoming),
        pair=len(r.plans[a.slot].tail),
        value=a.value,
    )


MODEL = Path(__file__).resolve().parents[3] / "data/checkpoints/empty_return.json"


@lru_cache(maxsize=1)
def load_model():
    return json.loads(MODEL.read_text(encoding="utf8"))


def predict_empty(model, features):
    """Evaluate the exported binary gradient-boosted trees without importing sklearn."""
    vector = [features[k] for k in model["columns"]]
    score = model["intercept"]
    for tree in model["forest"]:
        node = 0
        while True:
            index, threshold, left, right, value = tree[node]
            if left < 0:
                score += value
                break
            node = left if vector[index] <= threshold else right
    return 1 / (1 + exp(-score))


def departure_bid(
    score,
    risk,
    *,
    fill,
    mixed,
    energy,
    tick,
    margin,
    value,
    tail_value,
    detour,
    distance,
    widened,
    economical,
):
    """A rejected launch always loses to the private wait option. The safety mask is upstream."""
    if fill:
        if risk >= (0.30 if economical else 0.44):
            return min(score, -120)
        if widened and tick < 4 and risk < 0.25:
            # Serve time-sensitive racks before the easy ones.
            score += min(14, 85 * risk)
        if widened and risk < 0.12 and tick <= 8 and energy <= 40:
            score = max(score, 6)
    elif not mixed:
        if risk >= (0.31 if economical else 0.54):
            return min(score, -120)
        if economical and not tail_value and energy > 1.15 * value:
            return min(score, -120)
        if widened and tail_value and risk < 0.12 and margin >= 4 and tick <= 6 and distance >= 14:
            # A loaded route must cover its detour even after discounting optional pickups.
            net = (value + 0.75 * tail_value) * (1 - risk) - 0.95 * (energy + max(0, detour))
            if net > 0:
                score = max(score, 5 + 0.35 * net)
    return score


class RiskPricing:
    widened = False
    economical = False

    def adjust_bids(self, r, actions, est, x, bids, distance):
        scores = super().adjust_bids(r, actions, est, x, bids, distance)
        if r.mode != "queue":
            return scores
        for i, a in enumerate(actions):
            if not a.slot:
                continue
            risk = predict_empty(load_model(), launch_features(r, a))
            group = r.plans[a.slot]
            scores[i] = departure_bid(
                scores[i],
                risk,
                fill=a.slot in r.case.incoming,
                mixed=bool(r.case.incoming),
                energy=r.costs[a.slot][1] - r.costs[None][1],
                tick=r.tick,
                margin=r.margins[a.slot],
                value=a.value,
                tail_value=sum(r.case.items[s][1] for s in group.tail),
                detour=group.detour,
                distance=distance,
                widened=self.widened,
                economical=self.economical,
            )
        return scores


@lru_cache(maxsize=4)
def variants(widened=False, economical=False):
    return tuple(
        type(
            "Forecast" + base.__name__,
            (RiskPricing, base),
            dict(widened=widened, economical=economical),
        )
        for base in (PeerDispatch, EastPeerDispatch)
    )
