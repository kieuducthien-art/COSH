"""Compare ordered chains over all decisions on the same independent shifts."""

from concurrent.futures import ProcessPoolExecutor
import json
import pandas as pd
from experiments.run_p5z import CHECK, HOLDOUT, ROOT, ORDERS, prev, make_case, POLICY

BASE = ROOT / "results/p5z_baseline_orders.csv"
OUT = ROOT / "results/p5z_chains.csv"


def replay(seed):
    c = make_case(seed)
    rows, metrics = [], []
    for mixed in (True, False):
        if not mixed:
            c.incoming = {}
        data = prev.evaluate(c)
        metrics.append(data["metrics"])
        _, logs = prev.audit_orders(data)
        for row, a in zip(logs, data["admissions"], strict=True):
            rows.append(
                dict(
                    seed=seed,
                    mixed=mixed,
                    tick=row["tick"],
                    robot=row["robot"],
                    slot=row["slot"],
                    length=len(a[3]) + 1,
                    first_done=row["done"],
                    done=row["completed"],
                )
            )
    return rows, metrics


def summary():
    rows = []
    for policy, path in ((prev.POLICY, BASE), (POLICY, ORDERS)):
        df = pd.read_csv(path)
        for mode, d in [("all", df), ("pick", df[~df.mixed]), ("mixed", df[df.mixed])]:
            for size in (0, 2, 3):
                chain = d[d.length > 1] if not size else d[d.length == size]
                rows.append(
                    dict(
                        policy=policy[:2],
                        mode=mode,
                        length=size,
                        plans=len(chain),
                        first=int(chain.first_done.sum()),
                        complete=int(chain.done.sum()),
                    )
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    rows, checks = [], []
    with ProcessPoolExecutor(6) as pool:
        for batch, metrics in pool.map(replay, HOLDOUT):
            rows.extend(batch)
            checks.extend(metrics)
    original = pd.read_csv(CHECK)
    keys = ["seed", "mixed", "policy"]
    cols = [
        "delivered",
        "fills",
        "empty_returns",
        "mana_used",
        "total",
        "burned",
        "zero",
        "minimum",
    ]

    def match(d):
        return d.set_index(keys)[cols].sort_index()

    pd.testing.assert_frame_equal(
        match(pd.DataFrame(checks)),
        match(original[original.policy == prev.POLICY]),
        check_dtype=False,
    )
    pd.DataFrame(rows).to_csv(BASE, index=False)
    comparison = summary()
    comparison.to_csv(OUT, index=False)
    print(comparison.to_string(index=False))
    (ROOT / "docs/chain-comparison.js").write_text(
        "const chainComparison = " + json.dumps(comparison.to_dict("records")) + ";\n",
        encoding="utf8",
    )
