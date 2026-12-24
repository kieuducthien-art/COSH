import json
from copy import deepcopy
from pathlib import Path

import pytest

from src.orchestration.agents import Policy
from src.orchestration.cases import BASE, CASES, CaseBook, check, initial, learn, propose
from src.orchestration.governance import WINDOW, Window, audit, measure, PolicyGate
from src.orchestration.runtime import Twin


PROFILE = "sme-ecom-brown"
TRACE = Path(__file__).resolve().parents[1] / "docs/orchestration/dry-canary.jsonl"


def test_initial_hypotheses_are_relative_and_never_active_at_start():
    assert len(set(CASES)) == 16
    for name in CASES:
        state = initial(name)
        check(state)
        assert state["policy"] == BASE
        candidate = propose(state, Policy(), None)
        assert all(abs(getattr(candidate, k) / v - 1) <= 0.100001 for k, v in BASE.items())
    with pytest.raises(ValueError):
        initial("sme-typo-brown")


def test_local_learning_bounded_and_missing_exposure_unchanged():
    s = initial(PROFILE)
    late = dict(topic="complete", aisle="DRY", late=1, battery=22)
    assert learn(s, [late] * 2) == s
    u = learn(s, [late] * 3)
    assert u["windows"] == 1 and u["factors"]["sla"] > s["factors"]["sla"]
    assert u["evidence"]["cold"] == 0 and u["factors"]["cold"] == 1
    assert s["windows"] == 0 and s["policy"] == u["policy"]
    for _ in range(200):
        u = learn(u, [late] * 10)
    check(u)
    assert u["factors"]["sla"] <= 1.25
    assert propose(u, Policy(), None).sla == 1.1
    u["factors"]["wear"] = float("nan")
    with pytest.raises(ValueError):
        check(u)


def test_site_profile_and_source_isolation_and_restart(tmp_path):
    path = tmp_path / "test.db"

    def read(mode="trace", site="A", profile=PROFILE):
        book = CaseBook(path, mode, site, profile)
        book.close()
        return book.state

    a = CaseBook(path, "trace", "A", PROFILE)
    a.save(dict(a.state, windows=3), Policy(sla=1.05), 2)
    a.close()
    assert read()["policy"]["sla"] == 1.05 and read()["windows"] == 3
    for s in (read("demo"), read("live"), read(site="B"), read(profile="sme-jit-green")):
        assert s["windows"] == 0 and s["policy"] == BASE


def window(twin, count):
    start = deepcopy(twin)
    trace = {}
    for line in TRACE.read_text(encoding="utf8").splitlines():
        r = json.loads(line)
        if start.now <= r["t"] < start.now + 150000 * count:
            trace.setdefault(r["t"], []).append((r["topic"], r["payload"]))
    first = twin.bus.sequence
    while twin.now < start.now + WINDOW:
        twin.tick(trace.get(twin.now, ()))
    events = [e for e in twin.bus.tap if e["seq"] > first and e["topic"] != "heartbeat"]
    return Window(start, twin.now, trace, events, measure(twin, start))


@pytest.mark.parametrize("n,action", [(3, "promote"), (2, "rollback")])
def test_dry_case_gate_and_independent_confirmation(n, action):
    t = Twin()
    g = PolicyGate()
    s = initial(PROFILE)
    w = window(t, 3)
    r = audit(w, case=s)
    assert r["trial_aisle"] == "DRY"
    assert r["candidate"]["sla"] == 1.09 and r["case_next"]["factors"]["sla"] < 1.09
    assert g.apply(t, r, 0) == "canary"
    t.trial_aisle = r["trial_aisle"]
    assert t.policy == Policy()
    next_report = audit(window(t, n), case=r["case_next"])
    assert next_report["exposure"] == n
    assert g.apply(t, next_report, 1) == action
    assert t.trial is None and (t.policy == Policy()) == (action == "rollback")


def test_case_veto_and_replay_mismatch():
    w = window(Twin(), 3)
    s = initial(PROFILE)
    r = audit(w, dict(before=1, after=2, personalized=1.5), case=s)
    assert r["decision"] == "veto"
    w.observed = measure(Twin(), Twin())
    r = audit(w, case=s)
    assert r["decision"] == "replay_mismatch" and "case_next" not in r


def test_pricing_and_layout_are_separate_experiment_keys(tmp_path):
    path = tmp_path / "arms.db"
    b = CaseBook(path, "trace", "A", PROFILE)
    b.save(dict(b.state, windows=1), Policy(), 1)
    b.close()
    for flags in [
        dict(pricing="shipment"),
        dict(pricing="guarded"),
        dict(bypass=True),
        dict(pricing="legacy"),
    ]:
        arm = CaseBook(path, "trace", "A", PROFILE, **flags)
        assert arm.state["windows"] == 0
        arm.close()


def test_incomplete_search_blocks_canary():
    t = Twin()
    w = window(t, 3)
    report = audit(w, case=initial(PROFILE))
    assert PolicyGate().apply(t, report, 0) == "canary"
    t.trial_aisle = report["trial_aisle"]
    second = window(t, 3)
    second.events.append(dict(topic="decision", timed_out=True))
    assert audit(second, case=report["case_next"])["decision"] == "rollback"
