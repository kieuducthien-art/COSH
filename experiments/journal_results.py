"""Build per-policy time series from run-level COSH data, never from subtotal rows."""
import csv
import re
from collections import Counter, defaultdict

# Select one measurement per revision and split. Some "fresh" CSVs contain
# repaired runs. These assignments follow the experiment notes, not the suffix.
FRESH = {
    "5AC.2": "cadence_test", "5AC.3": "packing_test", "5AC.4": "group_test",
    "5AC.6": "crossing_test", "5AC.7": "window_test", "5AC.8": "lane_test",
    "5AC.9": "boundary_external", "5AC.10": "escape_external",
    "5AC.11": "slack_external", "5AC.12": "balance_confirm",
    "5AC.13": "horizon_holdout", "5AC.14": "passage_fresh",
    "5AC.15": "window_fresh", "5AC.16": "east_fresh", "5AC.17": "tour_test",
    "5AC.18": "peer_fresh", "5AC.19": "departure_fresh", "5AC.20": "launch_fresh",
    "5AC.21": "recovery_fresh", "5AC.22": "clearance_blind",
    "5AC.25": "remaining_fresh", "5AC.25R": "remaining_blind",
    "5AC.25S": "remaining_final", "5AC.26": "quote_independent",
    "5AC.27": "timed_independent", "5AC.28": "relay_independent",
}
KNOWN = {
    "4": "p4_3d", "4B": "p4_hybrid", "4C": "p5_suite", "5": "p5_suite",
    "5B": "p5_fleet", "5C": "p5c_team", "5D": "p5d_fleet", "5E": "p5e_charge",
    "5F": "p5f_joint", "5G": "p5g_budget", "5H": "p5h_delivery", "5I": "p5i_paired",
    "5J": "p5j_balanced", "5K": "p5k_corridor", "5L": "p5l_reserve",
    "5M": "p5m_relay", "5N": "p5n_eco", "5O": "p5o_gate", "5P": "p5p_flow",
    "5Q": "p5q_yield", "5R": "p5r_crossing", "5S": "p5s_bundles",
    "5T": "p5t_routes", "5U": "p5u_local", "5V": "p5v_passage", "5W": "p5w_finish",
    "5X": "p5x_accept", "5Y": "p5y_probability", "5Z": "p5z_chain",
    "5AA": "p5aa_handoff", "5AB": "p5ab_handoff", "5AC": "p5ac_handoff",
    "5AC.23": "p5ac_rolling_reserve", "5AC.24": "p5ac_tour_value_dev",
    "5AC.25": "p5ac_remaining_dev", "5AC.26": "p5ac_quote_dev",
    "5AC.27": "p5ac_timed_dev", "5AC.28": "p5ac_relay_dev",
}
REPLAY = {
    "5AC.2": "cadence_check", "5AC.3": "packing_check", "5AC.4": "group_check",
    "5AC.5": "short_check short_extended", "5AC.6": "crossing_check",
    "5AC.7": "window_check", "5AC.8": "lane_check", "5AC.9": "boundary_retest",
    "5AC.10": "escape_review", "5AC.11": "slack_review", "5AC.12": "balance_final",
    "5AC.13": "horizon_release", "5AC.14": "passage_repair", "5AC.15": "window_release",
    "5AC.16": "east_release", "5AC.17": "tour_release_selected", "5AC.18": "peer_release",
    "5AC.19": "departure_selected", "5AC.20": "launch_focus", "5AC.21": "recovery_approach",
    "5AC.22": "clearance_retest", "5AC.24R": "tour_value_revised",
    "5AC.25R": "remaining_retest", "5AC.25S": "remaining_safety", "5AC.25T": "remaining_east",
    "5AC.26R": "quote_retest", "5AC.27R": "timed_retest", "5AC.28R": "relay_retest",
}
FOCUS = {"4": "Double-DQN", "4B": "DQN + D*", "4C": "DQN 4C", "5": "4C + Guard",
         "5B": "4C + Guard", "5C": "5C Linh hoạt", "5F": "5F DDQN + dự phòng"}
FIELDS = ("delivered", "fills", "empty_returns", "mana_used", "burned", "zero", "depleted")


def sources(folder, version, note):
    stem = "p" + version.lower()
    if version in FRESH:
        yield "fresh", ["p5ac_" + FRESH[version]]
    elif re.fullmatch(r"5(?:[G-Z]|A[ABC])", version):
        yield "fresh", [stem + ("_unseen" if version <= "5M" and len(version) == 2 else "_holdout")]
    if version in KNOWN:
        yield "known", [KNOWN[version]]
    if version in REPLAY:
        yield "replay", ["p5ac_" + x for x in REPLAY[version].split()]
    elif (folder / (stem + "_regression.csv")).exists():
        yield "replay", [stem + "_regression"]
    elif version in ("5G", "5M"):
        yield "replay", [stem + ("_recheck" if version == "5G" else "_regressions")]
    match = re.search(r"results/(\w+)_training\.csv", note)
    if match:
        yield "train", [match[1] + "_training"]
        if (folder / (match[1] + "_validation.csv")).exists():
            yield "validation", [match[1] + "_validation"]


def aggregate(folder, stems, version, split):
    totals = defaultdict(dict)
    samples = defaultdict(lambda: defaultdict(Counter))
    for stem in stems:
        with (folder / (stem + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                policy = row["policy"].removesuffix(" Double-DQN")
                mode = {"True": "mixed", "False": "pick"}.get(row.get("mixed"))
                sample = tuple(row.get(k) for k in ("map", "width", "fire", "seed", "robots", "mixed"))
                if "burned" not in row and row.get("status"):
                    row["burned"] = int(row["status"] == "burned")
                for group in (("all", mode) if mode else ("all",)):
                    samples[group][policy][sample] += 1
                    result = totals[group].setdefault(policy, [0] * (1 + len(FIELDS)))
                    result[0] += 1
                    for i, key in enumerate(FIELDS, 1):
                        if row.get(key) in (None, ""):
                            result[i] = None
                        elif result[i] is not None:
                            result[i] += float(row[key])
    focus = FOCUS.get(version, version)
    if version == "5C" and split == "train":
        focus = "5C Ghép"
    if focus not in totals["all"]:
        raise ValueError((version, stems, focus, list(totals["all"])))
    # Include a comparator only when both policies cover the same scenarios
    # with the same multiplicities, including multiple validation checkpoints.
    matched = {}
    for group, entries in totals.items():
        if focus in entries:
            matched[group] = {
                name: [int(x) if x is not None and int(x) == x else x for x in values]
                for name, values in entries.items()
                if samples[group][name] == samples[group][focus]
            }
    return dict(version=version, split=split, sources=stems, focus=focus, values=matched)


def results(folder, journal):
    series = []
    for line in journal.splitlines():
        row = re.match(r"\| (\d+/\d+/\d+) \| \*\*\[([\w.]+)\]", line)
        if row:
            date, version = row.groups()
            for split, stems in sources(folder, version, line):
                point = aggregate(folder, stems, version, split)
                point["date"] = date
                series.append(point)
    return series
