"""Run with python -m src.orchestration from the project root."""

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from queue import SimpleQueue
from threading import Thread

from .agents import REFLEX
from .cases import CASES, CaseBook
from .governance import WINDOW
from .runtime import Twin
from .service import Supervisor


def order(key, aisle, due, **kwargs):
    return "order", dict(key=key, aisle=aisle, due=due, penalty=45, **kwargs)


def demo():
    events = defaultdict(list)
    events[0] = [
        ("supply", {"tariff": 1.1, "docks": {"D1": 930000}}),
        order("P1", "VNA", 50000),
        order("P2", "DRY", 50000),
        order("P3", "COLD", 50000),
    ]
    events[1200] = [("block", dict(cell="cross", active=True))]
    events[7500] = [("block", dict(cell="cross", active=False))]
    events[10100] = [("network", dict(online=False))]
    events[16000] = [("network", dict(online=True))]
    events[20000] = [order("P4", "DRY", 90000)]
    events[20500] = [order("EXP", "DRY", 25100, urgent=True)]
    events[22500] = [("sensor", dict(truck="A", unstable=True))]
    events[23800] = [("sensor", dict(truck="A", unstable=False))]
    events[36000] = [("sensor", dict(truck="B", fault=True))]
    events[53000] = [("sensor", dict(truck="B", fault=False))]
    for i in range(16):
        t = 60000 + 50000 * i
        events[t] = [
            order(f"K{i}", "COLD", t + 30000, dock="D1"),
            order(f"L{i}", "VNA", t + 25000, fork="long", dock="D1"),
        ]
    events[590000] = [("supply", dict(tariff=0.55))]
    return events


def peer_samples():
    # A second simulated warehouse has lower measured cold-room energy consumption.
    site = Twin(cold_factor=1.1)
    for i in range(12):
        site.tick([order(str(i), "COLD", site.now + 20000)])
        for _ in range(139):
            site.tick()
    return [e for e in site.bus.tap if e["topic"] == "complete"]


def read_stream(inbox):
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            inbox.put((event["topic"], event["payload"]))
        except (ValueError, KeyError, TypeError) as exc:
            print(exc, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="real-time simulation, JSONL on stdin")
    parser.add_argument("--seconds", type=int, help="default: one demo window, unlimited live")
    parser.add_argument("--output", type=Path, default=Path("orchestration.jsonl"))
    parser.add_argument("--trace", type=Path, help="scheduled input JSONL, time t in milliseconds")
    parser.add_argument(
        "--peer", type=Path, action="append", default=[], help="simulated site JSONL"
    )
    parser.add_argument("--case", choices=CASES, help="relative calibration in the simulated twin")
    parser.add_argument("--site", help="persistent site identifier, required with --case")
    parser.add_argument(
        "--pricing",
        choices=("legacy", "pallet", "shipment", "guarded", "frontier"),
        default="pallet",
    )
    parser.add_argument("--bypass", action="store_true", help="enable alternate path around cross")
    parser.add_argument("--case-db", type=Path, default=Path("orchestration-cases.sqlite3"))
    args = parser.parse_args()
    if bool(args.case) != bool(args.site and args.site.strip()):
        parser.error("Supply both --case and --site")
    schedule = defaultdict(list)
    example = not args.live and not args.trace
    if example:
        schedule = demo()
    if args.trace:
        for line in args.trace.read_text(encoding="utf8").splitlines():
            e = json.loads(line)
            if e["topic"] in (
                "order",
                "network",
                "wan",
                "sensor",
                "emergency",
                "block",
                "supply",
                "contract",
                "eta",
                "loaded",
            ):
                if e["t"] < 0 or e["t"] % REFLEX:
                    parser.error("event off clock")
                schedule[e["t"]].append((e["topic"], e["payload"]))
    inbox = SimpleQueue()
    if args.live:
        Thread(target=read_stream, args=(inbox,), daemon=True).start()
    end = args.seconds * 1000 if args.seconds else (None if args.live else WINDOW)
    peers = [peer_samples()] if example else []
    for path in args.peer:
        rows = map(json.loads, path.read_text(encoding="utf8").splitlines())
        peers.append([r for r in rows if r["topic"] == "complete"])
    mode = "demo" if example else ("live" if args.live else "trace")
    case = (
        CaseBook(args.case_db, mode, args.site, args.case, pricing=args.pricing, bypass=args.bypass)
        if args.case
        else None
    )
    s = Supervisor(
        args.output, args.live, peers, case=case, pricing=args.pricing, bypass=args.bypass
    )
    t = s.twin
    origin = time.monotonic()
    try:
        while end is None or t.now < end:
            if args.live:
                time.sleep(max(0, origin + t.now / 1000 - time.monotonic()))
            batch = list(schedule.get(t.now, ()))
            while not inbox.empty():
                batch.append(inbox.get())
            s.step(batch, shift_end=not args.live and t.now + REFLEX == end)
    except KeyboardInterrupt:
        t.tick([("emergency", dict(active=True))])
    finally:
        s.close()
    print(
        json.dumps(
            dict(
                ms=t.now,
                completed=t.done,
                cost=t.cost,
                sla=t.loss,
                violations=t.violations,
                journal=str(args.output),
                **({"case": case.state, "trial_pending": bool(t.trial)} if case else {}),
            )
        )
    )


if __name__ == "__main__":
    main()
