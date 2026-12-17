"""Control arm: original 5O weights and settings with the common five-person interlock."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import run_p5o as old
from src.simulation.pedestrians import add_pedestrians, nearby

ROOT = old.ROOT
CONTROL = ROOT / "results/p5p_control.csv"
DEV = range(172000, 172100)


def make_case(seed, mixed=True):
    return add_pedestrians(old.train.make_case(1, "near", seed, mixed))


def measure(case, data):
    row = data["metrics"]
    bots = data["robots"]
    row["detections"] = sum(
        bool(nearby(p, case.people[t]))
        for bot in bots
        for t, (p, mode, *_) in enumerate(bot["frames"][:-1])
        if p is not None and mode not in ("drop", "burn")
    )
    row["close"] = sum(
        any(abs(y - p[0]) + abs(x - p[1]) <= 1 for y, x in case.people[t])
        for bot in bots
        for t, (p, mode, *_) in enumerate(bot["frames"][:-1])
        if p is not None and mode not in ("drop", "burn")
    )
    row["reroutes"] = len(data.get("avoidance", []))
    row["distance"] = min((y + 119 - x for y, x in case.frame(0)), default=None)
    return row


def control(seed):
    c = make_case(seed)
    d = [measure(c, old.evaluate(c))]
    c.incoming = {}
    d.append(measure(c, old.evaluate(c)))
    return d


def stats(df):
    return (
        df.groupby(["mixed", "policy"])
        .agg(
            {
                "delivered": "mean",
                "fills": "sum",
                "mana_used": "mean",
                "turn_cost": "mean",
                "burned": "sum",
                "zero": "sum",
                "minimum": "min",
                "detections": "sum",
                "close": "sum",
                "reroutes": "sum",
                "total": "mean",
            }
        )
        .round(3)
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        rows = []
        for a in pool.map(control, DEV):
            rows.extend(a)
    df = pd.DataFrame(rows)
    df.to_csv(CONTROL, index=False)
    print(stats(df).to_string())
