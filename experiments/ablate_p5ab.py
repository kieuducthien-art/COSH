"""Disable explicit net price and mask, keeping 5AB profiles and trained weights fixed."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.run_p5ab import DEV, ROOT, make_case, profile, run, variants

OUT = ROOT / "results/p5ab_no_net.csv"


def no_net(seed):
    case = make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        hp = dict(variants(mixed)[profile(case)], disable_net=True, guard_ab=True)
        data, _ = run(case, hp)
        rows.append(dict(data["metrics"], policy="5AB no net", handoffs=len(data["transfers"])))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        df = pd.DataFrame(row for group in pool.map(no_net, DEV) for row in group)
    df.to_csv(OUT, index=False)
    print(
        df.groupby("mixed")[
            ["delivered", "fills", "empty_returns", "mana_used", "total", "burned", "zero"]
        ]
        .sum()
        .to_string()
    )
