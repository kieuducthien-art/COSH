"""Select among short-trip priorities using a separate near-door sample."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.train_p5o import ROOT, parameters, run, train, prev

TUNING = ROOT / "results/p5o_calibration.csv"


def profiles(m):
    base = parameters(m)
    return [
        {**base, **settings}
        for settings in [
            {},
            dict(extra_margin=0, cut=8, q_weight=0.25, density_o=1.2, access=0, urgent_o=0.05),
            dict(extra_margin=0, open=6, q_weight=0.6, density_o=0.5, access=0.6, urgent_o=0.2),
            dict(
                extra_margin=3,
                open=7,
                q_weight=0.35,
                density_o=0.2,
                short=0.1,
                access=0.1,
                urgent_o=0.15,
            ),
            # Deployment profile refined on historical shifts after calibration.
            dict(
                extra_margin=3 if m else 4,
                open=6 if m else 0,
                gate=[4, 5, 6 if m else 7],
                patience=True,
                minimum_slack=8,
                finish=True,
                gate_width=4,
                parallel=0.6 if m else 0.45,
                q_weight=0.3 if m else 0.35,
                density_o=0.05 if m else 0.35,
                access=0.05,
                urgent_o=0.02 if m else 0.1,
                window=0.4,
                short=0.5,
                east=True,
                fill_straight=True,
                resupply=40,
                lane=True,
                efficiency=0.45 if m else 0.30,
            ),
        ]
    ]


def batch(seed):
    c = train.make_case(1, "near", seed, True)
    rows = []
    for m in (True, False):
        if not m:
            c.incoming = {}
        ref = prev.evaluate(c, "near")
        rows.append(dict(profile=-1, **ref["metrics"]))
        for k, hp in enumerate(profiles(m)[:4]):
            d, _ = run(c, hp)
            rows.append(dict(profile=k, **d["metrics"]))
    return rows


def report(df):
    return (
        df.groupby(["mixed", "profile"])
        .agg(
            {
                "delivered": "mean",
                "mana_used": "mean",
                "turn_cost": "mean",
                "yields": "mean",
                "fills": "sum",
                "burned": "sum",
                "minimum": "min",
                "total": "mean",
            }
        )
        .round(3)
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(12) as pool:
        rows = []
        for group in pool.map(batch, range(162000, 162048)):
            rows.extend(group)
            if len(rows) % 120 == 0:
                print(len(rows), flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(TUNING, index=False)
    print(report(df).to_string())
