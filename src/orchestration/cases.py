"""Case-local calibration for the simulation. No commands or safety parameters."""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
from itertools import product
from math import isfinite

from .agents import AISLES, Policy

CASES = tuple(
    "-".join(x)
    for x in product(("sme", "large"), ("cold", "fmcg", "ecom", "jit"), ("brown", "green"))
)
BASE = asdict(Policy())
STRENGTH = 24  # pseudo-observations for the initial case hypothesis
LIMIT = 0.25


def initial(profile):
    """Relative hypotheses only. Full Policy() remains active until the gate passes."""
    if profile not in CASES:
        raise ValueError("Unknown case")
    size, sector, layout = profile.split("-")
    prior = dict.fromkeys(BASE, 1.0)
    prior.update(
        {
            "cold": dict(wear=1.09, cold=1.08),
            "fmcg": dict(sla=1.05),
            "ecom": dict(sla=1.09, theta=0.96),
            "jit": dict(sla=1.10, theta=0.94),
        }[sector]
    )
    prior["congestion"] += (0.06 if layout == "brown" else 0) + (0.04 if size == "large" else 0)
    if size == "sme":
        prior["wear"] += 0.01
    return dict(
        profile=profile,
        windows=0,
        policy=BASE.copy(),
        version=0,
        factors=prior,
        evidence=dict.fromkeys(BASE, 0),
    )


def check(state):
    if state["profile"] not in CASES:
        raise ValueError("case mismatch")
    for key in ("windows", "version", *BASE):
        n = state[key] if key in ("windows", "version") else state["evidence"][key]
        if type(n) is not int or n < 0:
            raise ValueError("invalid count")
    if set(state["policy"]) != set(BASE) or set(state["factors"]) != set(BASE):
        raise ValueError("unknown policy field")
    Policy(**state["policy"])
    for k, v in BASE.items():
        for x in (state["policy"][k] / v, state["factors"][k]):
            if not isfinite(x) or abs(x - 1) > LIMIT + 1e-8:
                raise ValueError("invalid relative weight")


def learn(state, events):
    """Fading means of normalized signals. Missing exposures do not become zeroes."""
    completed = [e for e in events if e["topic"] == "complete"]
    awards = [e for e in events if e["topic"] == "award"]
    if len(completed) < 3:
        return state
    factors, evidence = state["factors"].copy(), state["evidence"].copy()

    def observe(key, n, value):
        if n:
            n = min(n, 100)
            weight = STRENGTH + min(100, evidence[key])
            value = min(1 + LIMIT, max(1 - LIMIT, value))
            factors[key] += n / (n + weight) * (value - factors[key])
            evidence[key] += n

    count = len(completed)
    # One SLA observation per closed shipment. Staged or accepted individual
    # pallets cannot provide evidence that the entire commitment was kept.
    outcomes = [e["late"] > 0 for e in completed if "shipment" not in e]
    outcomes += [e["reason"] != "full" for e in events if e["topic"] == "settled"]
    if outcomes:
        observe("sla", len(outcomes), 1 + sum(outcomes) / len(outcomes))
    observe("wear", count, 1 + sum(e["battery"] < 25 for e in completed) / count)
    cold = [e for e in completed if e["aisle"] == "COLD" and e["base"] > 0]
    if cold:
        observe(
            "cold", len(cold), sum(e["energy"] / e["base"] for e in cold) / len(cold) / BASE["cold"]
        )
    if awards:
        churn = sum(
            e["topic"] == "cancel" and e["reason"] in ("preempt", "recovery") for e in events
        )
        observe("theta", len(awards), 1 + churn / len(awards) - 0.10)
        observe(
            "congestion", len(awards), 1 + sum(e["topic"] == "yield" for e in events) / len(awards)
        )
    return dict(state, factors=factors, evidence=evidence, windows=state["windows"] + 1)


def propose(state, active, fl):
    target = {k: BASE[k] * v for k, v in state["factors"].items()}
    if fl:
        if not all(isfinite(fl[k]) and fl[k] >= 0 for k in ("personalized", "after", "before")):
            raise ValueError("invalid federated estimate")
        target["cold"] = max(
            BASE["cold"] * (1 - LIMIT), min(BASE["cold"] * (1 + LIMIT), fl["personalized"])
        )
    return Policy(**{k: min(v * 1.1, max(v * 0.9, target[k])) for k, v in vars(active).items()})


def select_aisle(events):
    counts = {a: sum(e["topic"] == "complete" and e["aisle"] == a for e in events) for a in AISLES}
    return max(counts, key=counts.get)


class CaseBook:
    """Persist confirmed weights and calibration separately. One writer per site/case."""

    def __init__(self, path, mode, site, profile, *, pricing="pallet", bypass=False):
        if not site.strip() or mode not in ("demo", "trace", "live"):
            raise ValueError("Specify a non-empty site and valid mode")
        self.path = path
        # Keep existing production-style keys for the default arm only.
        key = [1, mode, site, profile]
        if pricing != "pallet" or bypass:
            key.extend([pricing, bypass])
        self.key = json.dumps(key)
        self.state = initial(profile)
        with closing(sqlite3.connect(path)) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, rev INTEGER, data TEXT)"
            )
            row = db.execute("SELECT rev,data FROM cases WHERE id=?", (self.key,)).fetchone()
        self.rev = 0
        if row:
            self.rev, raw = row
            self.state = json.loads(raw)
            check(self.state)
            if self.state["profile"] != profile:
                raise ValueError("case mismatch")
        self.writer = ThreadPoolExecutor(max_workers=1)
        self.future = None

    def _write(self, rev, data):
        with closing(sqlite3.connect(self.path)) as db, db:
            if rev == 0:
                db.execute("INSERT INTO cases VALUES (?,1,?)", (self.key, data))
            elif (
                db.execute(
                    "UPDATE cases SET rev=rev+1,data=? WHERE id=? AND rev=?", (data, self.key, rev)
                ).rowcount
                != 1
            ):
                raise RuntimeError("Case changed by another process")

    def save(self, state, policy, version):
        self.state = dict(state, policy=asdict(policy), version=version)
        check(self.state)
        if self.future and self.future.done():
            self.future.result()
        self.future = self.writer.submit(
            self._write, self.rev, json.dumps(self.state, allow_nan=False)
        )
        self.rev += 1

    def close(self):
        self.writer.shutdown()
        if self.future:
            self.future.result()
