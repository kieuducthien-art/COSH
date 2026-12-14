"""Re-run the 5M policy with physical turn debits on the 120 by 60 layout."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
import pandas as pd
from experiments import run_p5m as old
from src.simulation.steering import MeteredVehicle

ROOT = old.ROOT
BASE = ROOT / "results/p5n_baseline.csv"
CONTROL = ROOT / "results/p5n_control.csv"
FRESH = range(153000, 153030)
VALIDATION = range(151000, 151008)


def seeds():
    return sorted(
        set(
            pd.read_csv(old.RESULTS).seed.tolist()
            + pd.read_csv(old.REGRESSION).seed.tolist()
            + pd.read_csv(old.STRESS).seed.tolist()
        )
    ) + list(FRESH)


def baseline(case, z):
    return old.simulate(case, z, old.parameters(case, z), vehicle=MeteredVehicle)


def batch(job):
    z, s = job
    case = old.make_case(1, z, s, True)
    rows = []
    for m in (True, False):
        if not m:
            case.incoming = {}
        run = baseline(case, z)
        rows.append(run["metrics"])
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as pool:
        for group, file in [(VALIDATION, CONTROL), (seeds(), BASE)]:
            rows = []
            for chunk in pool.map(batch, product(("far", "near"), group)):
                rows.extend(chunk)
                if len(rows) % 100 == 0:
                    print(len(rows), flush=True)
            df = pd.DataFrame(rows)
            df.to_csv(file, index=False)
            print(
                df.groupby(["fire", "mixed"]).agg(
                    {
                        "minimum": "min",
                        "burned": "sum",
                        "zero": "sum",
                        "delivered": "mean",
                        "mana_used": "mean",
                        "fills": "sum",
                        "turn_cost": "mean",
                    }
                ),
                flush=True,
            )
