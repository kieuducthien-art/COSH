"""Offline visualization data. Replay the exact policies and retain their tick histories."""
import base64
import json
import struct
from math import isclose

import pandas as pd

from experiments.run_p4_fire_benchmark import ranked_actions, settings
from experiments.run_p5_suite import SUITE, controllers
from src.planners.trip import DIRECT, GUARDED, HYBRID
from src.simulation.runner import evaluate
from experiments.run_p3_dynamic_kho import ROOT
from src.handlers.in_transit import yield_in_bay
from src.simulation.env_warehouse_fire import FireTrip, Scenario
from src.warehouse.dynamic_agents import report_stockout
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.racks_3d import RackMemory


TRAPS = [
    ("Tham kệ gần", "Một món A trong hốc cạnh xe cạnh tranh với ba ngăn có giá trị cao trên cùng cột."),
    ("Tồn kho lỗi thời", "Kệ A vừa bị lấy hết trước lúc xuất phát. Xe phải chọn lại từ các ngăn còn hàng."),
    ("Đường thoát bị cắt", "Lửa xuất hiện gần cửa và đe dọa ô duy nhất dẫn vào Exit. Hãy theo dõi lượt về."),
    ("Nhường người", "Xe nhường vào hốc bên hành lang một làn, đợi người đi qua rồi mới chọn đường tiếp."),
    ("Cháy lối xuyên", "Lối xuyên dưới kệ bắt lửa khi xe đang tới. So sánh số đỉnh phải mở lại khi đường bị cắt."),
    ("Hết hàng giữa đường", "Ngăn A gần báo hết ở tick 3. Xe có thể chọn ngăn A dự phòng xa hơn."),
    ("Nguy hiểm khi nâng", "Lửa xuất hiện sát mặt kệ trong lúc nâng. Xe hủy lượt lấy nếu chưa hoàn tất."),
    ("Ghi tồn kho", "Ba ngăn cùng cột có nhãn riêng. Mỗi lần lấy thành công phải xóa đúng một món khỏi kệ."),
    ("Lấy thêm hay về", "Sau món đầu, xe có thể lấy thêm hàng giá trị cao. Lửa bắt đầu lan về lối ra."),
]


class TrapCase(Scenario):
    """Controlled variants for demonstration, separate from the fifty test seeds."""
    def __init__(self, layout, cfg, number):
        super().__init__(layout, cfg, 20000 + number)
        self.number = number
        w = layout.floor.grid.cols
        self.start = layout.floor.exit
        self.limit = w + 50
        self.when = -1
        self.ignitions = {}
        self.fire = FireDynamics(layout.floor, RackMemory(layout.slots), .06, self.seed)
        self.fire.ignite((layout.floor.grid.rows - 2, 1))
        a, b, c = (2, w-5, 1), (2, w-9, 2), (3, w-13, 3)
        self.items = {a: ("A", 18), b: ("B", 36), c: ("C", 49)}
        if number == 1:
            self.start = (3, 5)
            self.items = {(3, 3, 1): ("A", 8), (3, 11, 1): ("A", 29),
                          (3, 11, 2): ("B", 39), (3, 11, 3): ("C", 49)}
        elif number == 2:
            self.when, self.stockout = 0, a
            self.items[b] = ("A", 27)
        elif number == 3:
            self.fire.ignite((2, w-2))
            self.fire.probability = .24
        elif number == 4:
            self.start = (0, 15)
            self.items = {(2, 23, 1): ("A", 31), (3, 27, 2): ("B", 40)}
        elif number == 5:
            self.start = (4, 5)
            self.items = {(4, 11, 1): ("A", 42), (6, 15, 2): ("B", 30)}
            self.ignitions[1] = (4, 7)
        elif number == 6:
            self.when, self.stockout = 3, a
            self.items = {a: ("A", 48), b: ("A", 26)}
        elif number == 7:
            self.items = {(2, w-5, 3): ("A", 50), (6, w-13, 1): ("B", 20)}
            self.ignitions[7] = (1, w-4)
        elif number == 8:
            self.items = {(2, w-5, z): (sku, 15*z) for z, sku in enumerate("ABC", 1)}
        elif number == 9:
            self.ignitions[6] = (3, w-2)
            self.fire.probability = .18
        self.frames = [self.fire.burned]

    def frame(self, tick):
        while tick >= len(self.frames):
            t = len(self.frames)
            self.fire.step(t)
            if t in self.ignitions:
                self.fire.ignite(self.ignitions[t], t)
            self.frames.append(self.fire.burned)
        return self.frames[tick]

    def human(self, tick):
        if self.number == 4:
            return (0, max(12, 18-tick))
        return super().human(tick)


class ReplayTrip(FireTrip):
    models = None

    def __init__(self, case):
        self.plans = []
        super().__init__(case, on_plan=self.record_plan)
        self.modes, self.picks, self.choices, self.analysis = [], [], [], []
        if isinstance(case, TrapCase):
            self.run.position = case.start
            self.trace = [case.start]
            if case.when == 0:
                report_stockout(self.run.memory, case.stockout, 0)
            if case.number == 4:
                human = [case.human(i) for i in range(7)]
                path = yield_in_bay(self.grid, self.position, self.layout.bays, human)
                for q in path[1:]:
                    self.mode = "yield"
                    self._step(q)

    def record_plan(self, tick, visited, path):
        # Send coordinates as little-endian floor indices. Retain counts before deduplication.
        def packed(points):
            indices = [r * self.grid.cols + c for r, c in points]
            return base64.b64encode(struct.pack(f"<{len(indices)}H", *indices)).decode("ascii")
        self.plans.append([tick, len(visited), packed(dict.fromkeys(visited)), packed(path or [])])

    def _step(self, destination):
        before = self.position
        super()._step(destination)
        self.modes.append("lift" if self.mode == "go" and before == destination else self.mode)

    def execute(self, action, policy):
        self.mode = "go" if action.slot else "home"
        ranked = ranked_actions(self, self.actions(), policy, self.models[policy])
        selected = next(i for i, (a, _) in enumerate(ranked) if a == action)
        assert policy == GUARDED or selected == 0
        _, metric = ranked[selected]
        detail = dict(count=len(ranked), steps=action.steps, lift=action.lift, value=action.value,
                      fire=action.fire if action.slot else None, slack=round(action.slack, 3))
        if len(ranked) > 1:
            other, score = ranked[0 if selected else 1]
            detail["next"] = [other.slot, round(float(score), 3)]
        if policy == GUARDED and ranked[0][0].slot is not None:
            detail["guard"] = self.guard_events[-1]
        self.analysis.append(detail)
        start_nodes = self.expanded
        choice = [self.tick, action.slot, action.face, round(float(metric), 3), action.sku]
        self.choices.append(choice)
        old_value = self.value
        super().execute(action, policy)
        detail.update(end=self.tick, nodes=self.expanded - start_nodes)
        if self.value > old_value:
            self.picks.append([self.tick, action.slot, self.value])
        elif action.slot is not None and self.status == "active":
            choice.append(self.tick)
            assert self.interruption
            detail["reason"] = self.interruption

    def record(self):
        return dict(path=self.trace, plans=self.plans, modes=self.modes, picks=self.picks, choices=self.choices,
                    status=self.status, net=round(self.score, 2), delivered=self.delivered,
                    expanded=self.expanded, replans=self.replans, analysis=self.analysis)


def export_case(case, reference=None):
    runs = {}
    for policy, model in ReplayTrip.models.items():
        env, _ = evaluate(case, policy, model, ReplayTrip)
        if reference is not None:
            row = reference.loc[policy]
            assert (env.status, env.tick, env.expanded, env.replans, env.delivered) == (
                row.status, row.ticks, row.expanded, row.replans, row.delivered)
            assert isclose(env.score, row.net, abs_tol=1e-8)
            assert sum(e["nodes"] for e in env.guard_events) == row.guard_nodes
            assert sum(e["changed"] for e in env.guard_events) == row.changes
        assert len(env.trace) == len(env.modes) + 1
        assert sum(plan[1] for plan in env.plans) == env.expanded
        runs[policy] = env.record()
    length = max(len(run["path"]) for run in runs.values())
    events = []
    last = frozenset()
    for t in range(length):
        current = case.frame(t)
        events.extend([t, r, c] for r, c in sorted(current - last))
        last = current
    hybrid = runs.pop(HYBRID)
    direct, guarded = runs.pop(DIRECT), runs.pop(GUARDED)
    return dict(runs=runs, hybrid=hybrid, direct=direct, guarded=guarded,
                items=[[list(slot), sku, value] for slot, (sku, value) in case.items.items()],
                human=[case.human(t) for t in range(length)], fire=events,
                stock=[case.when, case.stockout] if case.when >= 0 else None)


def generate():
    cfg, layouts = settings()
    ReplayTrip.models = controllers()
    saved = pd.read_csv(SUITE)
    saved = saved.set_index(["map", "seed", "policy"]).sort_index()
    assert saved.index.is_unique
    maps = []
    for layout in layouts:
        grid = layout.floor.grid
        key = f"{grid.cols}×{grid.rows}×3"
        cases = [export_case(TrapCase(layout, cfg, n)) for n in range(1, 10)]
        for seed in range(cfg["test_seeds"]):
            cases.append(export_case(Scenario(layout, cfg, seed), saved.loc[(key, seed)]))
        maps.append(dict(name=key, width=grid.cols, height=grid.rows, exit=layout.floor.exit,
                         racks=sorted(layout.floor.shelves), openings=sorted(layout.underpasses),
                         walls=sorted(grid.obstacles-layout.floor.shelves), cases=cases))
        print(key, len(cases), "cases", flush=True)
    payload = json.dumps(dict(maps=maps, traps=TRAPS), separators=(",", ":"), ensure_ascii=False)
    (ROOT / "docs/replays.js").write_text("const warehouseData = " + payload + ";\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
