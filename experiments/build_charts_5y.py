"""Rebuild docs/progress-data.js with python -m experiments.build_charts_5y."""
import json
from decimal import Decimal

import numpy as np

from experiments.build_tree import ROOT, cases, read

STAGES = "pqrstuvwxyz"
MODES = {"both": None, "pick": "False", "mixed": "True"}


def load(letter, subset, version):
    return cases(f"p5{letter}_{subset}", f"5{version.upper()} Double-DQN")


def summarize(rows, keys):
    def total(field):
        return sum(Decimal(rows[k][field]) for k in keys)

    n = len(keys)
    goods = total("delivered") + total("fill_value")
    energy = total("mana_used")
    if any(Decimal(rows[k]["total"]) != Decimal(rows[k]["delivered"])
           + 20 * Decimal(rows[k]["fills"]) - Decimal(rows[k]["mana_used"]) / 10
           - 100 * Decimal(rows[k]["burned"]) for k in keys):
        raise ValueError("Unexpected score formula")
    record = dict(score=float(total("total") / n), delivery=float(total("delivered") / n),
                  fills=int(total("fills")), energy=float(energy / n),
                  cost=float(100 * energy / goods), close=int(total("close")),
                  burned=int(total("burned")), zero=int(total("zero")))
    if "empty_returns" in rows[keys[0]]:
        record.update(empty=int(total("empty_returns")), returns=int(total("returns")))
    if "multi" in rows[keys[0]] and rows[keys[0]]["policy"][:2] in ("5Y", "5Z"):
        record.update(multi=int(total("multi")), paired=int(total("paired")),
                      units=int(total("units")))
    return record


def paired_interval(delta, samples):
    by_seed = np.array(delta, dtype=float).reshape(samples.shape[1], -1).mean(axis=1)
    limits = np.quantile(by_seed[samples].mean(axis=1), [0.025, 0.975])
    return limits.round(6).tolist()


def build():
    regression = {c: load(c, "regression", c) for c in STAGES}
    common = set.intersection(*(set(rows) for rows in regression.values()))
    control = load("p", "regression", "o")
    result = {"seeds": sorted({int(k[-2]) for k in common})}
    chains = read("p5z_chains")
    calibration = read("p5z_calibration")
    if len(common) != 42 or len(result["seeds"]) != 21:
        raise ValueError("Recheck the shared regression cohort and commentary")
    for c, rows in regression.items():
        # The 5O control must reproduce the same outcomes in every suite.
        reference = load(c, "regression", "o")
        if any(control[k][f] != reference[k][f] for k in common for f in control[k]):
            raise ValueError(f"Changed 5O control in 5{c}")
        old = load(c, "holdout", chr(ord(c) - 1))
        new = load(c, "holdout", c)
        if old.keys() != new.keys() or len(new) != (400 if c < "s" else 200):
            raise ValueError(f"Incomplete holdout for 5{c}")
        seeds = sorted({int(k[-2]) for k in new})
        if len(seeds) * 2 != len(new) or seeds != list(range(seeds[0], seeds[-1]+1)):
            raise ValueError(f"Check seed range in 5{c}")
        if any(k[:3] != (None, "120", "near") or k[-1] not in ("False", "True")
               or old[k]["distance"] != new[k]["distance"] for k in new):
            raise ValueError(f"Check matched conditions in 5{c}")
        # As in compare_p5w.paired_effects, resample whole seeds, keeping modes together.
        samples = np.random.default_rng(507).integers(0, len(seeds), size=(10000, len(seeds)))
        for mode, mixed in MODES.items():
            keys = sorted(k for k in new if mixed is None or k[-1] == mixed)
            shared = sorted(k for k in common if mixed is None or k[-1] == mixed)
            delta = [Decimal(new[k]["total"]) - Decimal(old[k]["total"]) for k in keys]
            record = dict(
                label="5" + c.upper(), n=len(keys), seeds=[seeds[0], seeds[-1]],
                interval=paired_interval(delta, samples),
                common=summarize(rows, shared),
                before=summarize(old, keys), after=summarize(new, keys),
                wins=sum(v > 0 for v in delta), ties=delta.count(0))
            if c == "z":
                group = "all" if mode == "both" else mode
                for side, label in (("before", "5Y"), ("after", "5Z")):
                    entry, = [r for r in chains if r["policy"] == label and r["mode"] == group
                              and r["length"] == "0"]
                    record[side].update(plans=int(entry["plans"]), complete=int(entry["complete"]))
                report, = [r for r in calibration if r["mode"] == group and r["band"] == "-1"]
                if (int(report["count"]), int(report["done"])) != (
                        record["after"]["plans"], record["after"]["complete"]):
                    raise ValueError(f"5Z chain counts disagree in {mode}")
                record["expected"] = float(report["predicted"])
                record["limits"] = {
                    metric: paired_interval([Decimal(new[k][field]) - Decimal(old[k][field])
                                             for k in keys], samples)
                    for metric, field in (("energy", "mana_used"), ("delivery", "delivered"),
                                          ("empty", "empty_returns"), ("multi", "multi"))
                }
            result.setdefault(mode, []).append(record)
    return result


if __name__ == "__main__":
    output = ROOT / "docs/progress-data.js"
    output.write_text("// Generated by experiments/build_charts_5y.py\nconst progressData = "
                      + json.dumps(build(), indent=2, allow_nan=False) + ";\n", encoding="utf-8")
