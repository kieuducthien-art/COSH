"""Independent three-vehicle shifts, with the same frozen weights and reserve."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from experiments.run_p5f import ROOT, SAFE, evaluate, inputs, make_case


def trial(job):
    index, zone, seed, mixed = job
    return evaluate(make_case(index, zone, seed, mixed), zone, 3, SAFE)["metrics"]


def main():
    hp, env, (_, layouts), _ = inputs()
    jobs = [(i, zone, seed, mixed) for seed in range(72000, 72010)
            for i in range(len(layouts)) for zone in env["fires"] for mixed in (False, True)]
    with ProcessPoolExecutor(hp["workers"]) as pool:
        df = pd.DataFrame(pool.map(trial, jobs))
    df.to_csv(ROOT / "results/p5f_stress.csv", index=False)
    print(df.groupby(["mixed", "fire"]).agg({"minimum": "min", "zero": "sum",
                                             "idle": "sum", "total": "mean"}))


if __name__ == "__main__":
    main()
