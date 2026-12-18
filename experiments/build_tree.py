"""Build the small, offline comparison tables for docs/tree.html from paired results.

Run python -m experiments.build_tree after regenerating the CSVs.
"""
import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = ("map", "width", "fire", "seed", "mixed")


def read(name):
    with (ROOT / "results" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cases(name, policy, robots=3, mixed=None):
    result = {}
    for r in read(name):
        if r["policy"] != policy or int(r.get("robots", 3)) != robots:
            continue
        if mixed is not None and r["mixed"] != str(mixed):
            continue
        key = tuple(r.get(field) for field in KEY)
        if key in result:
            raise ValueError(f"Duplicate case in {name} for {policy}: {key}")
        result[key] = r
    return result


def metric(rows, field):
    def value(r):
        if field == "success":
            return int(r["status"] == "delivered")
        if field == "burned" and "status" in r:
            return int(r["status"] == "burned")
        if field == "expanded":
            return int(r[field]) + int(r.get("guard_nodes", 0))
        return Decimal(r[field])

    total = sum(map(value, rows.values()))
    if field in ("burned", "depleted", "zero", "fills", "success", "close",
                 "empty_returns", "returns"):
        return int(total)
    return float(total / len(rows))


def comparison(old, new, fields, labels, files):
    if not old or old.keys() != new.keys():
        raise ValueError(f"Unpaired scenarios for {labels}")
    return dict(labels=labels, count=len(old), files=files,
                values={k: [metric(old, k), metric(new, k)] for k in fields.split()})


def build():
    data = {}
    for key, before, after in (
        ("dstar", "A*", "D* Lite"),
        ("utility", "A*", "Utility"),
        ("q", "A*", "Double-DQN"),
        ("4b", "Double-DQN", "DQN + D*"),
        ("4c", "DQN + D*", "DQN 4C"),
        ("guard", "DQN 4C", "4C + Guard"),
    ):
        suite = "p5_suite"
        data[key] = comparison(cases(suite, before), cases(suite, after),
                               "net delivered success burned expanded", [before, after], [suite])

    fleet = "p5_fleet"
    data["5b"] = comparison(cases(fleet, "Utility", 1), cases(fleet, "Utility"),
                            "net delivered trips burned", ["1 xe", "3 xe"], [fleet])
    data["5c"] = comparison(cases(fleet, "DQN 4C"), cases("p5c_team", "5C Linh hoạt"),
                            "net delivered burned", ["5B · 4C", "5C linh hoạt"], [fleet, "p5c_team"])
    for key, file, before, after, labels, fields in (
        ("5d", "p5d_fleet", "5C Linh hoạt", "5D Double-DQN", ["5C", "5D"],
         "net delivered burned mana_used"),
        ("5e", "p5e_charge", "5D Ngưỡng 5C", "5E Double-DQN", ["5D ngưỡng", "5E"],
         "net delivered burned depleted mana_used"),
    ):
        data[key] = comparison(cases(file, before), cases(file, after), fields, labels, [file])

    previous = "5E"
    for letter in (*"fghijklmnopqrstuvwxyz", "aa", "ab", "ac"):
        stage = "5" + letter
        current = stage.upper()
        suffix = "joint" if letter == "f" else "unseen" if letter not in ("aa","ab","ac") and letter < "n" else "holdout"
        file = "p" + stage + "_" + suffix
        data[stage] = {}
        for mixed in (True, False):
            before, after = previous + " Double-DQN", current + " Double-DQN"
            if letter == "f":
                before = "5E + Fill" if mixed else "5E Double-DQN"
                after = "5F DDQN + dự phòng"
            if letter == "g":
                before = "5F DDQN + dự phòng"
            fields = "total delivered " + ("fills " if mixed else "") + "mana_used burned zero"
            if letter >= "p" or letter in ("aa","ab","ac"):
                fields += " close"
            if letter in ("s", "t", "u", "v", "w", "x", "y", "z", "aa", "ab", "ac"):
                fields += " empty_returns"
            labels = ["5E + Fill" if before == "5E + Fill" else previous, current]
            mode = "mixed" if mixed else "pick"
            old, new = cases(file, before, mixed=mixed), cases(file, after, mixed=mixed)
            result = comparison(old, new, fields, labels, [file])
            seeds = [int(row["seed"]) for row in new.values()]
            result["seeds"] = [min(seeds), max(seeds)]
            if letter == "ab":
                result["bands"] = []
                for low, high in ((0, 12), (13, 18), (19, 1000)):
                    keys = [k for k, r in new.items() if low <= int(r["distance"]) <= high]
                    changes = {
                        field: float(sum(Decimal(new[k][field]) - Decimal(old[k][field])
                                         for k in keys))
                        for field in ("delivered", "fills", "mana_used", "empty_returns")
                    }
                    result["bands"].append(dict(count=len(keys), **changes))
                assert sum(b["count"] for b in result["bands"]) == len(new)
            data[stage][mode] = result
            if letter in ("s", "t", "u", "v", "w", "x", "y", "z", "aa", "ab", "ac"):
                # These four policies share the exact same holdout. 5Q was not run here.
                key = "matched" if letter == "s" else "matched"+letter.upper()
                shared = data.setdefault(key, {}).setdefault(mode, {})
                versions = {"s": ("5O", "5P", "5R", "5S"),
                            "t": ("5O", "5R", "5S", "5T"),
                            "u": ("5O", "5S", "5T", "5U"),
                            "v": ("5O", "5S", "5U", "5V"),
                            "w": ("5O", "5S", "5V", "5W"),
                            "x": ("5O", "5S", "5W", "5X"),
                            "y": ("5O", "5S", "5X", "5Y"),
                            "z": ("5O", "5S", "5Y", "5Z"),
                            "aa": ("5O", "5S", "5Z", "5AA"),
                            "ab": ("5O", "5S", "5AA", "5AB"),
                            "ac": ("5O","5S","5AB","5AC")}[letter]
                for version in versions:
                    group = cases(file, version + " Double-DQN", mixed=mixed)
                    if group.keys() != new.keys():
                        raise ValueError(f"Unpaired {current} holdout for {version}")
                    shared[version] = {k: metric(group, k) for k in (fields + " returns").split()}
        previous = current
    data["static"] = {
        r["Algorithm"]: [int(r["Path Length"]), int(r["Expanded Nodes"])]
        for r in read("stage2_performance_results")
    }
    data["benchmarks"] = {}
    for r in read("stage2_benchmark"):
        group = data["benchmarks"].setdefault(r["algorithm"], {})
        group[r["scenario"]] = [int(r["path_length"]), int(r["expanded_nodes"])]
    return data


if __name__ == "__main__":
    output = ROOT / "docs" / "tree-data.js"
    payload = json.dumps(build(), ensure_ascii=False, indent=2)
    output.write_text("// Generated by experiments/build_tree.py\nconst comparisons = "
                      + payload + ";\n", encoding="utf-8")
