"""Compare both settings of t(n) without mixing fire-free shifts into the fire holdout."""

import json
import pandas as pd
from experiments.run_p5u import ROOT, make_case, HP, variants, run
from experiments.audit_p5s import audit
from src.simulation.pedestrians import add_pedestrians

TRIAL = range(322000, 322010)
FILE = ROOT / "results/p5u_turns.csv"


def compare(seed, m):
    c = make_case(seed, m)
    c.frames = [frozenset()] * (c.limit + 1)
    add_pedestrians(c)
    config = variants(m)[HP["selected_u"][int(m)]]
    pair = {}
    for label, enabled in [("off", False), ("on", True)]:
        result, _ = run(c, {**config, "turn_enabled": enabled})
        result["metrics"].update(audit(c, result), fire="clear", turn_enabled=enabled)
        assert not any(result["metrics"][k] for k in ("conflicts", "swaps", "zero", "burned"))
        pair[label] = result
    return dict(
        seed=seed,
        fire="clear",
        people=c.people,
        waves=[[] for _ in c.frames],
        stock=[c.when, c.stockout],
        items=list(c.items.items()),
        incoming=list(c.incoming.items()),
        settings=pair,
    )


if __name__ == "__main__":
    rows = []
    for mixed, mode in [(True, "mixed"), (False, "pick")]:
        for seed in TRIAL:
            case = compare(seed, mixed)
            rows.extend(r["metrics"] for r in case["settings"].values())
            if seed == TRIAL[0]:
                payload = json.dumps(case, allow_nan=False, separators=(",", ":"))
                (ROOT / f"docs/turns-{mode}.js").write_text(
                    f"const turnDemo = {payload};\n", encoding="utf8"
                )
    d = pd.DataFrame(rows)
    d.to_csv(FILE, index=False)
    print(
        d.groupby(["mixed", "turn_enabled"])[
            ["delivered", "fills", "turn_cost", "mana_used"]
        ].mean()
    )
