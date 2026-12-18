"""Cross-check real events after rollout. No outcome data is visible to dispatch."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.controls_p5ab import CONTROL, HOLDOUT, prev, ROOT, make_case


REFERENCE = ROOT / "results/p5ab_baseline_orders.csv"


BASE_MOVES = ROOT / "results/p5ab_baseline_transfers.csv"


def reference(seed):
    c = make_case(seed)
    records, checks, transfers = [], [], []
    for m in (True, False):
        if not m:
            c.incoming = {}
        data = prev.evaluate(c)
        checks.append(data["metrics"])
        orders, logs = prev.review(data)
        records.extend(orders)
        transfers.extend(logs)
    return checks, records, transfers


def compare(df):
    base = pd.read_csv(REFERENCE)
    rows = []
    for policy, d in (("5AA", base), ("5AB", df)):
        for mode, subset in [("all", d), ("pick", d[~d.mixed]), ("mixed", d[d.mixed])]:
            for length in (0, 2, 3):
                x = subset[subset.length == length] if length else subset[subset.length > 1]
                rows.append(
                    dict(
                        policy=policy,
                        mode=mode,
                        length=length,
                        plans=len(x),
                        first=int(x.prefix.gt(0).sum()),
                        partial=int(((x.prefix > 0) & (x.prefix < x.length)).sum()),
                        complete=int(x.prefix.eq(x.length).sum()),
                    )
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    rows, metrics, moves = [], [], []
    with ProcessPoolExecutor(6) as pool:
        for checks, records, batch in pool.map(reference, HOLDOUT):
            rows.extend(records)
            moves.extend(batch)
            metrics.extend(checks)
    src = pd.read_csv(CONTROL)

    def index(d):
        return d.set_index(["seed", "mixed", "policy"])[
            ["delivered", "fills", "total", "mana_used", "empty_returns", "burned", "zero"]
        ].sort_index()

    pd.testing.assert_frame_equal(
        index(src[src.policy == prev.POLICY]), index(pd.DataFrame(metrics)), check_dtype=False
    )
    pd.DataFrame(rows).to_csv(REFERENCE, index=False)
    pd.DataFrame(moves).to_csv(BASE_MOVES, index=False)
    print(len(rows), len(moves))
