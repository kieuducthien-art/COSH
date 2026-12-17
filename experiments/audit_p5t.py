"""Replay all held-out 5T cases with the same audit used for 5S."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments.audit_p5s import audit
from experiments.run_p5t import HOLDOUT, ROOT, POLICY, KEY, CHECK, make_case, evaluate

AUDIT = ROOT / "results/p5t_audit.csv"


def both(seed):
    case = make_case(seed)
    mixed = audit(case, evaluate(case))
    case.incoming = {}
    return mixed, audit(case, evaluate(case))


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        d = pd.DataFrame([row for group in pool.map(both, HOLDOUT) for row in group])
    columns = ["conflicts", "swaps", "planned", "followed", "completed"]
    print(d.groupby("mixed")[columns + ["burned", "zero"]].sum().to_string())
    print(d[d.burned + d.zero > 0][KEY])
    assert not d[["conflicts", "swaps"]].to_numpy().any()
    if CHECK.exists():
        results = pd.read_csv(CHECK)
        ref = results[results.policy == POLICY].set_index(KEY).sort_index()
        pd.testing.assert_frame_equal(
            d.set_index(KEY).sort_index()[ref.columns], ref, check_dtype=False
        )
    d[KEY + columns].to_csv(AUDIT, index=False)
