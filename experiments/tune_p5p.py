"""Compare deployment options only on development shifts."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5p import make_case, ROOT, parameters, run
from experiments.baseline_p5p import CONTROL, DEV, stats

TUNING = ROOT / "results/p5p_calibration.csv"


def variants(m):
    hp = {
        **parameters(m),
        "deploy": True,
        "yield_weight": 3,
        "pair_weight": 0.3,
        "min_rate": 0.28,
        "east_pace": 8,
        "personal_space": 0.55,
        "traffic": 0.08,
        "effort": 0.32,
        "efficiency": 0.68,
        "q_weight": 0.34,
        "resupply": 32,
        "short": 0.8,
        "extra_margin": 1,
        "minimum_slack": 5,
        "fire_buffer": 4,
    }
    return [
        {**hp, **param}
        for param in [
            dict(),
            dict(min_rate=0.35, efficiency=0.75, short=0.85, minimum_slack=5, resupply=32),
            dict(
                min_rate=0.38, efficiency=0.76, short=0.9, minimum_slack=5, resupply=29, effort=0.5
            ),
        ]
    ]


def trial(seed):
    c = make_case(seed)
    out = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        for i, hp in enumerate(variants(m)):
            d, _ = run(c, hp)
            out.append({**d["metrics"], "policy": str(i)})
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        rows = []
        for group in pool.map(trial, DEV):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)

    d = pd.DataFrame(rows)
    d.to_csv(TUNING, index=False)
    both = pd.concat([d, pd.read_csv(CONTROL)])
    print(stats(both).to_string())
    print(
        both[both.burned > 0][["policy", "mixed", "seed", "distance", "burned"]].to_string(
            index=False
        )
    )
