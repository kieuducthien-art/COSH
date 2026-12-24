"""Outer plane. Workers receive serialized copies and return evidence, never vehicle commands."""

import json
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from itertools import combinations
from math import isfinite
from statistics import fmean

from .agents import REFLEX, Policy
from .cases import learn, propose, select_aisle

WINDOW = 900_000
MIN_SAMPLES = 3


def local_fit(records, cipher):
    """Least squares through the origin. No event, location or truck ID leaves the site."""
    samples = [(r["base"], r["energy"]) for r in records if r["aisle"] == "COLD"]
    if len(samples) < MIN_SAMPLES:
        return None
    slope = sum(x * y for x, y in samples) / sum(x * x for x, y in samples)
    return cipher.encrypt(json.dumps([len(samples), slope]).encode())


def aggregate(envelopes, cipher):
    stats = [json.loads(cipher.decrypt(p)) for p in envelopes if p]
    if len(stats) < 2:
        return None
    return sum(n * w for n, w in stats) / sum(n for n, _ in stats)


def federated(records, peers, previous, personalization=0.75):
    from cryptography.fernet import Fernet

    cipher = Fernet(Fernet.generate_key())
    cold = [r for r in records if r["aisle"] == "COLD"]
    split = len(cold) // 2
    train, validation = cold[:split], cold[split:]
    packet = local_fit(train, cipher)
    if not packet or len(validation) < MIN_SAMPLES:
        return None
    pooled = aggregate([packet] + [local_fit(site, cipher) for site in peers], cipher)
    if pooled is None:
        return None
    local = json.loads(cipher.decrypt(packet))[1]
    personalized = personalization * local + (1 - personalization) * pooled

    def error(slope):
        return fmean(abs(r["energy"] - slope * r["base"]) for r in validation)

    return dict(
        local=local,
        global_mean=pooled,
        personalized=personalized,
        validation=len(validation),
        before=error(previous),
        after=error(personalized),
    )


def bounded(policy, key, target):
    current = getattr(policy, key)
    return replace(policy, **{key: max(0.90 * current, min(1.10 * current, target))})


@dataclass(frozen=True)
class Metrics:
    cost: float
    sla: float
    violations: int
    completed: int
    outstanding: int


@dataclass
class Window:
    initial: object
    end: int
    inputs: dict
    events: list
    observed: Metrics


def measure(twin, start):
    remaining = list(twin.pending.values()) + [e.order for e in twin.edges.values() if e.order]
    risk = sum(
        twin.bridge.late(j, twin.now + 60000)
        for j in remaining
        if j.key not in twin.ledger.by_order
    )
    risk += sum(
        s.estimate()[1]
        for s in twin.ledger.shipments.values()
        if not s.closed and s.cutoff <= twin.now + 60000
    )
    remaining = {j.key for j in remaining} | twin.ledger.outstanding()
    sla = twin.loss - start.loss + risk
    return Metrics(
        twin.cost - start.cost + risk + 12 * len(remaining),
        sla,
        twin.violations - start.violations,
        twin.done - start.done,
        len(remaining),
    )


def replay(window, policy, failures=(), canary=False):
    twin = deepcopy(window.initial)
    twin.trial = policy if canary else None
    if not canary:
        twin.policy = policy
    # Preserve the input trace. Inject failures 15 min before the next dock.
    docks = list(twin.bridge.docks.values())
    docks.extend(s.cutoff for s in twin.ledger.shipments.values() if not s.closed)
    for batch in window.inputs.values():
        for topic, data in batch:
            if topic == "supply":
                docks.extend(data.get("docks", {}).values())
            if topic == "contract":
                docks.append(data["cutoff"])
    due = min(
        (d for d in docks if twin.now + WINDOW <= d < window.end + WINDOW),
        default=twin.now + WINDOW,
    )
    at = (due - WINDOW) // REFLEX * REFLEX
    while twin.now < window.end:
        batch = list(window.inputs.get(twin.now, ()))
        if twin.now >= at and failures:
            batch = [
                (kind, {**data, "fault": True})
                if kind == "sensor" and data["truck"] in failures
                else (kind, data)
                for kind, data in batch
            ]
        if twin.now == at:
            batch.extend(("sensor", dict(truck=k, fault=True)) for k in failures)
        twin.tick(batch)
    return measure(twin, window.initial)


def gate(old, new, base, shadow, stress, veto=False):
    if type(new) is not Policy or any(
        abs(getattr(new, k) / v - 1) > 0.100000001
        or abs(getattr(new, k) / getattr(Policy(), k) - 1) > 0.250000001
        for k, v in vars(old).items()
    ):
        return "bounds"
    if veto:
        return "veto"
    if not stress or base.completed < MIN_SAMPLES or base.cost <= 0:
        return "insufficient"
    for before, after in [(base, shadow), *stress]:
        if not all(isfinite(x) and x >= 0 for m in (before, after) for x in vars(m).values()):
            return "invalid"
        if after.violations or after.sla > before.sla or after.outstanding > before.outstanding:
            return "risk"
    if base.violations or shadow.completed < base.completed:
        return "risk"
    if shadow.cost >= 0.97 * base.cost:
        return "gain"
    return "canary"


def audit(window, fl=None, prior=None, case=None):
    active = window.initial.policy
    events = window.events
    completed = [e for e in events if e["topic"] == "complete"]
    awards = [e for e in events if e["topic"] == "award"]
    churn = sum(e["topic"] == "cancel" and e["reason"] in ("preempt", "recovery") for e in events)
    yields = sum(e["topic"] == "yield" for e in events)
    tickets = []

    def ticket(critic, agent, condition, loss, proposal):
        tickets.append(
            dict(critic=critic, agent=agent, condition=condition, loss=loss, proposal=proposal)
        )

    base = replay(window, active)
    report = dict(
        base=asdict(base), tickets=tickets, decision="keep", candidate=None, contingency=False
    )
    if window.initial.trial:
        # Same observed inputs, old policy as control. Fail closed on missing evidence.
        trial = window.observed
        aisle = getattr(window.initial, "trial_aisle", "COLD")
        cohort, delivered = {}, set()
        for event in events:
            if event["topic"] == "award":
                cohort[event["job"]] = event["aisle"] == aisle and event["policy"] == asdict(
                    window.initial.trial
                )
            elif event["topic"] == "cancel":
                cohort.pop(event["job"], None)
            elif event["topic"] == "complete" and cohort.get(event["job"]):
                delivered.add(event["job"])
        exposure = len(delivered)
        if case is not None:
            # Check both the actual canary and full rollout on the next window.
            proposed = window.initial.trial
            reproduced = replay(window, proposed, canary=True)
            full = replay(window, proposed)
            pairs = [
                (replay(window, active, pair), replay(window, proposed, pair))
                for pair in combinations(window.initial.edges, 2)
            ]
            confirmation = gate(active, proposed, base, full, pairs)
            report.update(
                exposure=exposure,
                trial_aisle=aisle,
                full=asdict(full),
                confirmation=confirmation,
                stress=[
                    dict(failed=p, before=asdict(a), after=asdict(b))
                    for p, (a, b) in zip(combinations(window.initial.edges, 2), pairs)
                ],
            )
            if (
                reproduced != trial
                or confirmation != "canary"
                or min(full.completed, trial.completed) < base.completed
            ):
                report.update(decision="rollback", shadow=asdict(trial))
                return report
        bad = (
            exposure < MIN_SAMPLES
            or any(e.get("timed_out") for e in events)
            or trial.cost > base.cost
            or trial.sla > base.sla
            or trial.violations
            or trial.outstanding > base.outstanding
        )
        report.update(
            decision="rollback" if bad else "promote", shadow=asdict(trial), exposure=exposure
        )
        return report
    if base != window.observed:
        report.update(decision="replay_mismatch")
        return report

    candidate = active
    depleted = [e for e in completed if e["battery"] < 25]
    change = 0
    if prior and prior.completed == base.completed and prior.cost > 0:
        change = base.cost / prior.cost - 1
    if depleted or change >= 0.08:
        candidate = bounded(active, "wear", active.wear * 1.1)
        ticket(
            "economic",
            "dispatcher",
            dict(low_soc=len(depleted), cost_change=change),
            sum(e["energy"] for e in depleted)
            + max(0, base.cost - (prior.cost if prior else base.cost)),
            "increase wear",
        )
    counts = [sum(e["aisle"] == a for e in awards) for a in ("COLD", "DRY", "VNA")]
    imbalance = max(counts) - min(counts)
    if churn / max(1, len(awards)) > 0.10 or yields >= 2 or imbalance >= 5:
        key = "theta" if churn or yields else "congestion"
        candidate = bounded(candidate, key, getattr(active, key) * 1.1)
        ticket(
            "health",
            "zone/dispatcher",
            dict(churn=churn, yields=yields, by_zone=counts),
            sum(e["waste"] for e in events if e["topic"] == "cancel"),
            "increase " + key,
        )
    veto = False
    if fl:
        veto = fl["after"] > fl["before"]
        candidate = bounded(candidate, "cold", fl["personalized"])
        report["fl"] = fl
        if veto:
            ticket("transfer", "FL", fl, fl["after"] - fl["before"], "veto")
    cases = list(combinations(window.initial.edges, 2))
    stress_before = [replay(window, active, pair) for pair in cases]
    worst = max(m.sla for m in stress_before)
    if worst > base.sla + 10:
        report["contingency"] = True
        candidate = bounded(candidate, "sla", active.sla * 1.1)
        ticket(
            "counterfactual", "bridge", dict(failed=2, lead_minutes=15), worst - base.sla, "reserve"
        )
    if case is not None:
        # Historical estimates generate the proposal. Current telemetry is
        # reserved for the next review. Critics retain veto and reserve rights.
        candidate = propose(case, active, fl)
        if sum(e["aisle"] == "COLD" for e in completed) < MIN_SAMPLES:
            candidate = replace(candidate, cold=active.cold)
        report["trial_aisle"] = "COLD" if candidate.cold != active.cold else select_aisle(events)
        if not base.violations and not any(e.get("timed_out") for e in events):
            report["case_next"] = learn(case, events)
        if base.violations or veto or any(e.get("timed_out") for e in events):
            report["decision"] = "veto"
            return report
    if candidate == active:
        report["worst_sla"] = worst
        return report
    shadow = replay(window, candidate)
    stress = list(zip(stress_before, [replay(window, candidate, pair) for pair in cases]))
    decision = gate(active, candidate, base, shadow, stress, veto)
    if case is not None and shadow.completed < base.completed:
        decision = "risk"
    if fl and (shadow.sla > base.sla or shadow.cost > base.cost):
        ticket(
            "transfer", "FL", dict(shadow=asdict(shadow)), max(0, shadow.cost - base.cost), "veto"
        )
        decision = "veto"
    report.update(
        candidate=asdict(candidate),
        decision=decision,
        shadow=asdict(shadow),
        stress=[
            dict(failed=p, before=asdict(a), after=asdict(b)) for p, (a, b) in zip(cases, stress)
        ],
    )
    return report


class PolicyGate:
    """Only this boundary writes configuration. No arbitrary key paths or direct actions."""

    def __init__(self):
        self.started = None
        self.version = 0
        self.require_full = False

    def apply(self, twin, report, version):
        if version != self.version:
            return "stale"
        action = report["decision"]
        if twin.trial:
            if action not in ("promote", "rollback") or twin.now - self.started < WINDOW:
                return "pending"
            if action == "promote":
                if report.get("exposure", 0) < MIN_SAMPLES:
                    return "rejected"
                baseline = Metrics(**report["base"])
                trial = Metrics(**report["shadow"])
                if self.require_full:
                    stress = report.get("stress", [])
                    if (
                        not report.get("full")
                        or report.get("confirmation") != "canary"
                        or len(stress) != len(list(combinations(twin.edges, 2)))
                        or {tuple(s["failed"]) for s in stress} != set(combinations(twin.edges, 2))
                        or gate(
                            twin.policy,
                            twin.trial,
                            baseline,
                            Metrics(**report["full"]),
                            [(Metrics(**s["before"]), Metrics(**s["after"])) for s in stress],
                        )
                        != "canary"
                    ):
                        return "rejected"
                if (
                    trial.violations
                    or trial.completed < baseline.completed
                    or trial.cost > baseline.cost
                    or trial.sla > baseline.sla
                    or trial.outstanding > baseline.outstanding
                    or not all(isfinite(x) for m in (baseline, trial) for x in vars(m).values())
                ):
                    return "rejected"
                twin.policy = twin.trial
            twin.trial = None
            self.started = None
        elif action == "canary":
            new = Policy(**report["candidate"])
            pairs = [(Metrics(**s["before"]), Metrics(**s["after"])) for s in report["stress"]]
            if {tuple(s["failed"]) for s in report["stress"]} != set(
                combinations(twin.edges, 2)
            ) or gate(
                twin.policy,
                new,
                Metrics(**report["base"]),
                Metrics(**report["shadow"]),
                pairs,
                any(t["critic"] == "transfer" for t in report["tickets"]),
            ) != "canary":
                return "rejected"
            twin.trial = new
            self.require_full = "trial_aisle" in report
            self.started = twin.now
        else:
            return "keep"
        self.version += 1
        return action
