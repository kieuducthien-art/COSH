"""Test first-alarm rollouts on synthetic timelines independent of the measured shift."""

from concurrent.futures import ProcessPoolExecutor
from random import Random
import pandas as pd

from experiments import release_balance_p5ac as baseline
from experiments.crossing_p5ac import audit
from src.planners.rl_dqn.horizon import Horizon, HorizonDispatch, CrossingGuard, ConvoyGuard
from src.planners.rl_dqn.horizon import CompactGuard, corner
from src.simulation.cascade import initial_case, CascadeFire, add_pedestrians
from src.simulation.env_warehouse_fire import Scenario
from src.warehouse.racks_3d import RackMemory

training = baseline.review.training
OUT = baseline.OUT
LABEL = "5AC.13 Double-DQN"
DEV = range(820000, 820240)
ARMS = ("a", "c", "o")
PRED = OUT / "p5ac_horizon_forecast.csv"
BRANCHES = OUT / "p5ac_horizon_branches.csv"


def imagine(scene, i):
    """Copy visible geometry and orders only. Resample even the stockout."""
    (point,) = scene.frame(0)
    # separate random stream based only on observable positions
    key = 928273 + 193 * i + point[0] * 239 + point[1]
    rng = Random(key)
    clone = Scenario.__new__(Scenario)
    clone.layout = scene.layout
    clone.seed = rng.randrange(10**8, 10**9)
    clone.limit = 76
    clone.cfg = scene.cfg
    clone.items = scene.items.copy()
    clone.incoming = scene.incoming.copy()
    clone.goods = scene.goods[:]
    clone.stockout = rng.choice(list(clone.items)[:6])
    clone.when = rng.randint(4, 12)
    clone.offset = rng.randrange(12)
    clone.fire = CascadeFire(
        scene.layout.floor,
        RackMemory(scene.layout.slots),
        scene.cfg["spread_probability"],
        rng.randrange(10**9),
        clone.goods,
    )
    clone.fire.ignite(point)
    clone.frames = [clone.fire.burned]
    return add_pedestrians(clone)


def branch(scene, name, *, guarded=False):
    if name == "compact":
        guarded = "compact"
    elif name == "o":
        return baseline.evaluate(scene)
    elif name not in ARMS:
        raise ValueError(name)
    extend = name == "c"
    price, fill, tail, pace, blast = (
        (1.15, 51, 1.03, 6.3, 4.35) if extend else (1.1, 40, 0.8, 6, 4.8)
    )
    mixed = bool(scene.incoming)
    cfg = dict(
        training.settings(mixed),
        extend13=extend,
        pace13=pace,
        blast13=blast,
        price3=price,
        tail3=tail,
        credit3=fill * price,
        solo3=65,
        couple3=2,
        team4=0.92,
        single4=0,
        delay3=7,
        triple=1,
        hot4=1,
    )
    if extend:
        cfg["pad11"] = 2
        if not mixed:
            cfg.update(price3=price - 0.14, tail3=tail - 0.27, team4=0.58)
    return training.run(
        scene,
        cfg,
        training.models(),
        vehicle=CompactGuard
        if guarded == "compact"
        else ConvoyGuard
        if guarded == "convoy"
        else CrossingGuard
        if guarded
        else Horizon,
        dispatcher=HorizonDispatch,
    )[0]


def forecast(scene):
    # Common random numbers: compare all three choices on each forecast.
    metrics = (
        "mixed",
        "delivered",
        "fills",
        "mana_used",
        "burned",
        "empty_returns",
        "unfinished",
        "departures",
    )
    for i in range(2):
        sample = imagine(scene, i)
        for name in ARMS:
            row = branch(sample, name)["metrics"]
            yield {k: row[k] for k in metrics} | dict(version=name, trial=i)


def development(seed):
    scene = initial_case(seed)
    predictions = []
    observations = []
    for mixed in (True, False):
        if not mixed:
            scene.incoming = {}
        predictions.extend(dict(row, seed=seed) for row in forecast(scene))
    scene = training.make_case(seed)
    for mixed in (True, False):
        if not mixed:
            scene.incoming = {}
        for name in ARMS:
            row, moves = audit(scene, branch(scene, name))
            observations.append(dict(row, version=name))
    return predictions, observations


def screen():
    predictions, observations = [], []
    with ProcessPoolExecutor(7) as pool:
        for i, (p, o) in enumerate(pool.map(development, DEV), 1):
            predictions.extend(p)
            observations.extend(o)
            if i % 30 == 0:
                print(i, flush=True)
    pd.DataFrame(predictions).to_csv(PRED, index=False)
    pd.DataFrame(observations).to_csv(BRANCHES, index=False)


def eligible(scene):
    """Observable risk gate for the top and right escape corridors."""
    (origin,) = scene.frame(0)
    y, x = origin
    dock = scene.layout.floor.exit
    north = min(p[0] for p in scene.goods)
    east = min(dock[1] - p[1] for p in scene.goods)
    gap = min(abs(sy - y) + abs(sx - x) for sy, sx in scene.goods)
    allowed = {"o"}
    if north > 3:
        allowed.add("a")
    if not ((gap <= 5 and y <= 7) or (y <= 6 and east <= 4) or (dock[1] - x <= 5 and north <= 4)):
        allowed.add("c")
    return allowed


def choose(rows, allowed):
    """Use only the two independent forecasts and initial corridor geometry."""
    scores = {"o": 2.0, "c": 6.0, "a": 0.0}
    seen = set()
    for row in rows:
        name = row["version"]
        key = (name, row["trial"])
        if key in seen:
            raise ValueError("Repeated forecast")
        seen.add(key)
        scores[name] += (
            row["delivered"]
            + 43 * row["fills"]
            - 0.91 * row["mana_used"]
            - 5 * row["empty_returns"]
            - 90 * row["unfinished"]
            - 1000 * row["burned"]
        ) / 2
    if seen != {(n, t) for n in ARMS for t in range(2)}:
        raise ValueError("Missing forecast")
    return max((k for k in scores if k in allowed), key=scores.get)


def evaluate(scene, *, guarded="final"):
    if guarded == "final":
        if corner(scene):
            data = branch(scene, "compact")
            data["metrics"]["policy"] = LABEL
            data["arm"] = "compact"
            data["forecast13"] = []
            return data
        guarded = "convoy"
    predictions = list(forecast(scene))
    arm = choose(predictions, eligible(scene))
    data = branch(scene, arm, guarded=guarded)
    data["metrics"]["policy"] = LABEL
    data["arm"] = arm
    data["forecast13"] = predictions
    return data


FRESH = range(892000, 892120)
TEST = OUT / "p5ac_horizon_external.csv"
TEST_PRED = OUT / "p5ac_horizon_external_forecast.csv"
EVENTS = OUT / "p5ac_horizon_external_events.csv"


BLIND = range(893000, 893120)
CONFIRM = OUT / "p5ac_horizon_confirm.csv"
CONFIRM_PRED = OUT / "p5ac_horizon_confirm_forecast.csv"
CONFIRM_EVENTS = OUT / "p5ac_horizon_confirm_events.csv"


INDEPENDENT = range(894000, 894120)
LAST = OUT / "p5ac_horizon_independent.csv"
LAST_PRED = OUT / "p5ac_horizon_independent_forecast.csv"
LAST_EVENTS = OUT / "p5ac_horizon_independent_events.csv"


FINAL_SAMPLE = range(895000, 895120)
HOLDOUT = OUT / "p5ac_horizon_holdout.csv"
HOLDOUT_PRED = OUT / "p5ac_horizon_holdout_forecast.csv"
HOLDOUT_EVENTS = OUT / "p5ac_horizon_holdout_events.csv"


def trial(seed, *, guarded=False):
    from experiments.controls_p5ac import references

    cases = initial_case(seed)
    rows = []
    predictions = []
    moves = []
    for mixed in (True, False):
        if not mixed:
            cases.incoming = {}
        # The selected branch runs on an entirely separate scenario.
        shadow = list(forecast(cases))
        predictions.extend(dict(row, seed=seed) for row in shadow)
        allowed = eligible(cases)
        name = choose(shadow, allowed)
        if guarded == "final" and corner(cases):
            name = "compact"
            allowed = {"compact"}
        actual = training.make_case(seed, mixed)
        control = branch(actual, "o")
        rows.append(audit(actual, control)[0])
        result = (
            branch(actual, name, guarded="convoy" if guarded == "final" else guarded)
            if name != "o"
            else control
        )
        row, handoffs = audit(actual, result)
        rows.append(dict(row, policy=LABEL, version=name, allowed="".join(sorted(allowed))))
        moves.extend(handoffs)
    return rows + references(seed)[0], predictions, moves


def external(guarded=False):
    from functools import partial

    seeds, path, pred, ledger = (
        (BLIND, CONFIRM, CONFIRM_PRED, CONFIRM_EVENTS)
        if guarded
        else (FRESH, TEST, TEST_PRED, EVENTS)
    )
    if guarded == "convoy":
        seeds, path, pred, ledger = INDEPENDENT, LAST, LAST_PRED, LAST_EVENTS
    if guarded == "final":
        seeds, path, pred, ledger = FINAL_SAMPLE, HOLDOUT, HOLDOUT_PRED, HOLDOUT_EVENTS
    rows = []
    predictions = []
    events = []
    with ProcessPoolExecutor(7) as pool:
        for i, (r, p, moves) in enumerate(pool.map(partial(trial, guarded=guarded), seeds), 1):
            rows.extend(r)
            predictions.extend(p)
            events.extend(moves)
            if i % 30 == 0:
                df = pd.DataFrame(rows)
                print(
                    i,
                    df.groupby("policy")[
                        ["delivered", "fills", "empty_returns", "mana_used", "burned", "zero"]
                    ]
                    .sum()
                    .to_string(),
                    flush=True,
                )
                print(df[(df.policy == LABEL) & (df.burned > 0)].seed.tolist(), flush=True)
    df.to_csv(path, index=False)
    pd.DataFrame(predictions).to_csv(pred, index=False)
    pd.DataFrame(events).to_csv(ledger, index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "cohort", choices=("development", "external", "confirm", "independent", "holdout")
    )
    args = parser.parse_args()
    if args.cohort == "holdout":
        external("final")
    elif args.cohort == "independent":
        external("convoy")
    elif args.cohort in ("external", "confirm"):
        external(args.cohort == "confirm")
    else:
        screen()
