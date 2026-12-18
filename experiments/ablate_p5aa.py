"""Remove the transfer board, keeping 5AA profiles and trained weights fixed."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.run_p5aa import DEV, ROOT, make_case, profile, run, variants

OUT = ROOT / "results/p5aa_no_handoff.csv"


def no_handoff(seed):
    case = make_case(seed)
    rows = []
    for mixed in (True, False):
        if not mixed:
            case.incoming = {}
        hp = dict(variants(mixed)[profile(case)], disable_handoff=True)
        data, _ = run(case, hp)
        assert not data["transfers"]
        rows.append(dict(data["metrics"], policy="5AA no handoff"))
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        df = pd.DataFrame(row for group in pool.map(no_handoff, DEV) for row in group)
    df.to_csv(OUT, index=False)
    print(
        df.groupby("mixed")[
            ["delivered", "fills", "empty_returns", "mana_used", "total", "burned", "zero"]
        ]
        .sum()
        .to_string()
    )
