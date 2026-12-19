"""Do not extend a mixed trip through a narrow north crossing after a putaway."""

from concurrent.futures import ProcessPoolExecutor
import pandas as pd
from experiments import deep_clearance_p5ac as previous
from src.simulation.cascade import initial_case


base = previous.base
path = previous.path
baseline = previous.baseline
LABEL = previous.LABEL
PILOT = previous.PILOT
REVIEW = previous.REVIEW
DELAY = range(1093000, 1093240)
KNOWN = (*previous.KNOWN, *DELAY)
VALID = previous.VALID


def exposed(c):
    if not c.incoming:
        return False
    (origin,) = c.frame(0)
    y, x = origin
    if y > 7:
        return False
    floor = c.layout.floor
    return any(
        slot[0] <= 5 and slot[1] < x and 12 <= floor.exit[1] - slot[1] <= 26 for slot in c.items
    )


def evaluate(c, *, wide=False, extra=()):
    guard = (wide or next(iter(c.frame(0)))[0] <= 5) and exposed(c)
    if not guard and not extra:
        return previous.evaluate(c)
    (origin,) = c.frame(0)
    y, x = origin
    floor = c.layout.floor
    blocked = {s for s in c.items if s[0] <= 5 and s[1] < x and 12 <= floor.exit[1] - s[1] <= 26}
    fill = previous.prev.risky(c) if baseline.lock.tight(c) else set()

    fill = set(fill) | set(extra)
    if not guard:
        blocked = set()

    class EarlyReturn(previous.prev.trial.OuterLane):
        def actions(self, claimed=()):
            if self.mode == "queue":
                claimed = set(claimed) | fill
            elif self.tick >= 5:
                claimed = set(claimed) | blocked
            return super().actions(claimed)

    return previous.prev.trial.evaluate(c, EarlyReturn)


def run(seed):
    if not exposed(initial_case(seed)):
        return None
    c = base.training.make_case(seed)
    return base.audit(c, evaluate(c, wide=True))[0]


def verify():
    old = pd.read_csv(path("deep")).drop(columns=["rechecked_pick"])
    pilot = pd.read_csv(path("delay"))
    ref = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(run, (*VALID, *KNOWN)) if r is not None]
    changed = pd.DataFrame(rows)
    mask = ref.mixed & ref.seed.isin(changed.seed)
    df = pd.concat([ref[~mask], changed], ignore_index=True)
    if len(df) != 2 * (len(VALID) + len(KNOWN)) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Missing pair")
    df["rechecked_delay"] = df.mixed & df.seed.isin(changed.seed)
    df.to_csv(path("delay_guard"), index=False)
    previous.prev.trial.fit.limited.expanded.report(df)
    previous.prev.trial.prior.prior.previous.validate(df)
    select()


def select():
    d = pd.read_csv(path("delay_guard"))
    retained = {
        int(k)
        for k in d.loc[d.rechecked_delay, "seed"]
        if next(iter(initial_case(int(k)).frame(0)))[0] <= 5
    }
    old = pd.read_csv(path("deep")).drop(columns=["rechecked_pick"])
    pilot = pd.read_csv(path("delay"))
    ref = pd.concat([old, pilot[pilot.policy == LABEL][old.columns]], ignore_index=True)
    df = pd.concat(
        [
            ref[~(ref.mixed & ref.seed.isin(retained))],
            d[d.mixed & d.seed.isin(retained)][ref.columns],
        ],
        ignore_index=True,
    )
    df["rechecked_delay"] = df.mixed & df.seed.isin(retained)
    if len(df) != len(ref) or df.duplicated(["seed", "mixed"]).any():
        raise ValueError("Missing pair")
    previous.prev.trial.fit.limited.expanded.report(df)
    previous.prev.trial.prior.prior.previous.validate(df)
    df.to_csv(path("final"), index=False)


if __name__ == "__main__":
    verify()
