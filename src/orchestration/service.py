"""Timed supervisor. Workers never hold a reference to the running twin."""

import json
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path
from queue import SimpleQueue
from threading import Thread

from .agents import SHIFT, WATCH, Policy, watchdog
from .governance import WINDOW, PolicyGate, Window, audit, federated, measure
from .runtime import Twin, validate
from .commit import solve, publish


class WatchThread:
    def __init__(self):
        self.requests = SimpleQueue()
        self.answers = SimpleQueue()
        self.thread = Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        while (msg := self.requests.get()) is not None:
            at, rows = msg
            self.answers.put((at, watchdog(at, rows)))

    def __call__(self, twin):
        while not self.answers.empty():
            at, truck = self.answers.get()
            if at == twin.now:
                twin.retreat(truck)
        self.requests.put((twin.now + WATCH, twin.stalled()))

    def close(self):
        self.requests.put(None)
        self.thread.join()


class Journal:
    def __init__(self, bus, path):
        self.queue = bus.outbox
        self.file = Path(path).open("x", encoding="utf8")
        self.error = None
        self.thread = Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            with self.file as stream:
                while (event := self.queue.get()) is not None:
                    stream.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
                    if event["topic"] in ("audit", "interrupt", "complete"):
                        stream.flush()
        except Exception as exc:
            self.error = exc

    def close(self):
        self.queue.put(None)
        self.thread.join()
        if self.error:
            raise self.error


class Supervisor:
    def __init__(self, path, live=False, peers=(), case=None, *, pricing="pallet", bypass=False):
        self.case = case
        self.twin = Twin(
            Policy(**case.state["policy"]) if case else Policy(), pricing=pricing, bypass=bypass
        )
        self.live = live
        self.dispatch_pool = ProcessPoolExecutor(max_workers=1) if live else None
        self.solving = None
        self.submitted_at = 0
        if live:
            self.twin.async_solve = self.submit_dispatch
        self.monitor = WatchThread() if live else None
        self.journal = Journal(self.twin.bus, path)
        self.peers = peers
        self.gate = PolicyGate()
        if case:
            self.gate.version = case.state["version"]
            self.twin.emit("case_start", key=case.key, state=case.state)
        self.pool = ProcessPoolExecutor(max_workers=2)
        self.review = self.training = self.fl = self.prior = None
        self.fl_time = None
        self.samples = deque(maxlen=50000)
        self.cut()

    def cut(self):
        self.start = deepcopy(self.twin)
        self.inputs = {}
        self.first = self.twin.bus.sequence
        self.version = self.gate.version

    def submit_dispatch(self, t):
        if self.solving is not None:
            t.dirty = True
            return
        self.submitted_at = t.now
        self.solving = self.dispatch_pool.submit(solve, deepcopy(t))

    def poll_dispatch(self):
        if not self.solving or not self.solving.done():
            return
        t = self.twin
        try:
            result = self.solving.result()
            if t.now - self.submitted_at > t.budget_ms or t.stop or not t.online:
                t.emit("commit_refused", reason="expired_or_offline")
                t.dirty = True
            else:
                publish(t, result)
        except Exception as exc:
            t.emit("worker_error", worker="dispatch", error=str(exc))
            t.dirty = True
        finally:
            self.solving = None

    def train(self):
        if self.solving is not None or self.review is not None:
            self.twin.emit("training_deferred", reason="dispatch_or_review_busy")
            return
        if not self.training:
            self.training = self.pool.submit(
                federated, list(self.samples), self.peers, self.twin.policy.cold
            )
            self.twin.emit("training", samples=len(self.samples))

    def poll(self, drain=False):
        t = self.twin
        if self.training and (drain or self.training.done()):
            try:
                self.fl = self.training.result()
                self.fl_time = t.now
                t.emit("federated", result=self.fl)
            except Exception as exc:
                t.emit("worker_error", worker="FL", error=str(exc))
            self.training = None
        if self.review and (drain or self.review.done()):
            try:
                result = self.review.result()
                action = self.gate.apply(t, result, self.review_version)
                if self.case and action not in ("stale", "rejected", "pending"):
                    if action == "canary":
                        t.trial_aisle = result["trial_aisle"]
                    if "case_next" in result or action in ("promote", "rollback"):
                        self.case.save(
                            result.get("case_next", self.case.state), t.policy, self.gate.version
                        )
                t.emit("audit", result=result, action=action, version=self.gate.version)
                if (
                    action not in ("stale", "rejected")
                    and result["decision"] != "replay_mismatch"
                    and "contingency" in result
                ):
                    reserve = result["contingency"]
                    if reserve != t.bridge.reserve:
                        t.bridge.reserve = reserve
                        t.bridge.horizon(t.now, t.pending.values())
                        t.emit("contingency", active=reserve)
                        self.cut()
                if action in ("canary", "promote", "rollback"):
                    self.cut()
            except Exception as exc:
                t.emit("worker_error", worker="critic", error=str(exc))
            self.review = None
        if t.trial and t.now - self.gate.started >= 2 * WINDOW:
            self.gate.apply(t, {"decision": "rollback"}, self.gate.version)
            t.emit("timeout_rollback")
            if self.case:
                self.case.save(self.case.state, t.policy, self.gate.version)
            self.cut()

    def step(self, batch=(), shift_end=False):
        t = self.twin
        if self.journal.error:
            raise self.journal.error
        self.poll()
        accepted = []
        for kind, data in batch:
            try:
                validate(kind, data)
                accepted.append((kind, data))
            except (TypeError, ValueError, KeyError, OverflowError):
                t.emit("rejected_input", reason="schema")
        if accepted:
            self.inputs[t.now] = accepted
        before = t.bus.sequence
        t.tick(accepted, self.monitor)
        if self.live:
            self.poll_dispatch()
        for event in reversed(t.bus.tap):
            if event["seq"] <= before:
                break
            if event["topic"] == "complete":
                self.samples.append(event)
        if t.now % SHIFT == 0 or shift_end:
            self.train()
            if not self.live:
                self.poll(True)
        if t.now - self.start.now >= WINDOW and not self.review:
            if t.bus.tap[0]["seq"] > self.first + 1:
                t.emit("incomplete_window")
                self.cut()
                return
            events = [e for e in t.bus.tap if e["seq"] > self.first and e["topic"] != "heartbeat"]
            observed = measure(t, self.start)
            window = Window(self.start, t.now, self.inputs, events, observed)
            self.review_version = self.version
            state = self.case.state if self.case else None
            # In case mode only use FL results available before this window.
            fl = self.fl
            if self.case and self.fl_time is not None and self.fl_time > self.start.now:
                fl = None
            self.review = self.pool.submit(audit, window, fl, self.prior, state)
            self.prior = observed
            if fl and not self.start.trial:
                self.fl = None
            self.cut()
            if not self.live:
                self.poll(True)

    def close(self):
        self.poll(True)
        if self.dispatch_pool:
            self.dispatch_pool.shutdown(cancel_futures=True)
        self.pool.shutdown()
        if self.monitor:
            self.monitor.close()
        self.journal.close()
        if self.case:
            self.case.close()
