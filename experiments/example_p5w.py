"""A post-evaluation case study, kept outside all development replay aggregates."""

import json
import pandas as pd
from experiments.run_p5w import AUDIT, ROOT, CHECK, evaluate, prev, make_case


def example():
    audit = pd.read_csv(AUDIT)
    row = audit.loc[audit.productive > 0].sort_values("seed").iloc[0]
    seed = int(row.seed)
    c = make_case(seed, bool(row.mixed))
    result = pd.read_csv(CHECK)
    case = result[(result.seed == seed) & (result.mixed == row.mixed)].set_index("policy")
    new = evaluate(c)
    t, i, slot, *_ = new["extensions"][0]
    end = next(u for u, kind, *_ in new["robots"][i]["events"] if u > t and kind == "drop")
    demo = dict(seed=seed, robot=i, start=t, end=end, slot=slot, tracks=[])
    for data in [prev.evaluate(c), new]:
        label = data["metrics"]["policy"]
        for k in ("delivered", "fills", "mana_used", "burned", "total"):
            assert abs(case.loc[label, k] - data["metrics"][k]) < 1e-6
        bot = data["robots"][i]
        demo["tracks"].append(
            dict(
                label=label[:2],
                frames=bot["frames"][: end + 1],
                energy=bot["energy"][: end + 1],
                events=bot["events"],
                recalls=data["fireRecalls"],
                extensions=data.get("extensions", []),
            )
        )
    return demo


if __name__ == "__main__":
    path = ROOT / "docs/finish-example.js"
    path.write_text(
        "const finishExample = " + json.dumps(example(), allow_nan=False) + ";\n", encoding="utf8"
    )
