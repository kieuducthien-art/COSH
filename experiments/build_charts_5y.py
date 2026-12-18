"""Rebuild docs/progress-data.js with python -m experiments.build_charts_5y."""
import json
from decimal import Decimal

import numpy as np

from experiments.build_tree import ROOT, cases, read

STAGES = (*"pqrstuvwxyz", "aa")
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
    if rows[keys[0]]["policy"].split()[0] in ("5Y", "5Z", "5AA"):
        record.update(multi=int(total("multi")), paired=int(total("paired")),
                      units=int(total("units")))
    return record


def paired_interval(delta, samples):
    by_seed = np.array(delta, dtype=float).reshape(samples.shape[1], -1).mean(axis=1)
    limits = np.quantile(by_seed[samples].mean(axis=1), [0.025, 0.975])
    return limits.round(6).tolist()


def handoff_check():
    """Separate development ablation from the fresh 5Z–5AA comparison."""
    off = cases("p5aa_no_handoff", "5AA no handoff")
    on = load("aa", "handoff", "aa")
    if off.keys() != on.keys() or len(on) != 200:
        raise ValueError("Incomplete 5AA development ablation")
    audit = read("p5aa_audit")
    return off, on, audit


def build():
    regression = {c: load(c, "regression", c) for c in STAGES}
    common = set.intersection(*(set(rows) for rows in regression.values()))
    control = load("p", "regression", "o")
    result = {"seeds": sorted({int(k[-2]) for k in common})}
    chains = {c: read(f"p5{c}_chains") for c in ("z", "aa")}
    off, on, audit = handoff_check()
    calibration = read("p5z_calibration")
    if len(common) != 42 or len(result["seeds"]) != 21:
        raise ValueError("Recheck the shared regression cohort and commentary")
    for prior, c in zip(("o", *STAGES[:-1]), STAGES, strict=True):
        rows = regression[c]
        # The 5O control must reproduce the same outcomes in every suite.
        reference = load(c, "regression", "o")
        if any(control[k][f] != reference[k][f] for k in common for f in control[k]):
            raise ValueError(f"Changed 5O control in 5{c}")
        old = load(c, "holdout", prior)
        new = load(c, "holdout", c)
        if old.keys() != new.keys() or len(new) != (400 if c in ("p", "q", "r") else 200):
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
            # Subtract in float64 as in paired_effects before rounding bootstrap limits.
            delta = [float(new[k]["total"]) - float(old[k]["total"]) for k in keys]
            record = dict(
                label="5" + c.upper(), previous="5" + prior.upper(),
                n=len(keys), seeds=[seeds[0], seeds[-1]],
                interval=paired_interval(delta, samples),
                common=summarize(rows, shared),
                before=summarize(old, keys), after=summarize(new, keys),
                wins=sum(v > 0 for v in delta), ties=delta.count(0))
            if c in chains:
                group = "all" if mode == "both" else mode
                for side, label in (("before", record["previous"]), ("after", record["label"])):
                    entry, = [r for r in chains[c] if r["policy"] == label and r["mode"] == group
                              and r["length"] == "0"]
                    record[side].update(plans=int(entry["plans"]), complete=int(entry["complete"]))
                    if "partial" in entry:
                        record[side]["partial"] = int(entry["partial"])
                if c == "z":
                    report, = [r for r in calibration if r["mode"] == group and r["band"] == "-1"]
                    if (int(report["count"]), int(report["done"])) != (
                            record["after"]["plans"], record["after"]["complete"]):
                        raise ValueError(f"5Z chain counts disagree in {mode}")
                    record["expected"] = float(report["predicted"])
                else:
                    logs = [r for r in audit if mixed is None or r["mixed"] == mixed]
                    if (len(logs) != len(keys) or {(r["seed"], r["mixed"]) for r in logs}
                            != {k[-2:] for k in keys}):
                        raise ValueError("5AA audit does not match holdout")
                    record["handoff"] = {f: sum(int(r[f]) for r in logs)
                                         for f in ("transfers", "fulfilled", "recovered")}
                    dev = [k for k in on if mixed is None or k[-1] == mixed]
                    if set(dev) & set(keys):
                        raise ValueError("5AA ablation overlaps holdout")
                    record["ablation"] = dict(n=len(dev), off=summarize(off, dev),
                                              on=summarize(on, dev))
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
