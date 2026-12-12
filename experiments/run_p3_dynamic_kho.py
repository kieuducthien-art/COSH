"""Reproducible, independent case studies from worksheet 3, rows 3–11."""
import json
from pathlib import Path

from src.handlers.in_transit import repair_bottleneck, stockout_interrupt, yield_in_bay
from src.handlers.post_movement import after_pick
from src.handlers.pre_movement import live_target, plan_trip, route, safe_pick_return, safe_route
from src.planners.incremental import DStarLite
from src.simulation.env_warehouse import WarehouseRun
from src.warehouse.dynamic_agents import report_stockout
from src.warehouse.racks_3d import RackLayout

ROOT = Path(__file__).resolve().parents[1]


def load_cases():
    config = json.loads((ROOT / "configs/p3_forklift.yaml").read_text(encoding="utf-8"))
    return config, [RackLayout.load(ROOT / path) for path in config["maps"]]


def greedy_labels(layout, cfg):
    start = (3, 5)
    demand = {"A": 1, "B": 1, "C": 1}
    run = WarehouseRun(layout, cfg, demand, start=start)
    near = (3, 3, 1)
    for slot, sku in [(near, "A"), ((3, 11, 1), "A"), ((3, 11, 2), "B"), ((3, 11, 3), "C")]:
        run.memory.commit_fill(slot, sku, 1, 0)
    args = (layout, run.memory, start, demand, run.pick.basket.free, cfg)
    greedy = plan_trip(*args, greedy=True)
    cluster = plan_trip(*args)
    for stop in cluster.stops:
        run.drive(route(layout.floor.grid, run.position, [stop.face]))
        run.service("pick", stop.slot, stop.sku)
    run.drive(route(layout.floor.grid, run.position, [layout.floor.exit]))
    return {"gần nhất (tick)": greedy.ticks, "cả chuyến (tick)": cluster.ticks,
            "kệ đầu theo khoảng cách": greedy.stops[0].slot,
            "các ngăn đã lấy": [stop.slot for stop in cluster.stops],
            "tick bàn giao": run.tick, "đã giao": run.pick.deliver(run.position)}


def stale_map(layout, cfg):
    old, spare = (3, 3, 1), (3, 11, 2)
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(3, 5))
    for slot in (old, spare):
        run.memory.commit_fill(slot, "A", 1, 0)
    cached = run.memory.snapshot()
    run.advance()
    run.memory.commit_pick(old, "A", 1, run.tick)  # another picker
    target, path = stockout_interrupt(layout, run.pick, run.position, old, "A")
    decision_at = run.position
    run.drive(path)
    run.service("pick", target, "A")
    return {"ngăn dự kiến": old, "Qty đã đọc": cached[old].qty,
            "Qty lúc xuất phát": run.memory[old].qty, "vị trí đổi đích": decision_at,
            "ngăn vừa lấy": target, "giỏ": run.pick.basket.contents}


def exit_cutoff(layout, cfg):
    width = layout.floor.grid.cols
    slot, gate = (2, width - 5, 3), (0, width - 2)
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(0, width - 4), probability=1)
    run.memory.commit_fill(slot, "A", 1, 0)
    run.fire.ignite((5, width - 1))
    ticks = layout.service_ticks(slot, "pick", 1, cfg)
    trip = safe_pick_return(layout, run.position, slot, run.fire, ticks)
    escape = safe_route(layout.floor.grid, run.position, [layout.floor.exit], run.fire)
    # Even the fastest unconstrained visit cannot reach the mandatory gate earlier.
    gate_arrival = min(len(route(layout.floor.grid, run.position, [face])) - 1 + ticks
                       + len(route(layout.floor.grid, face, [gate])) - 1
                       for face in layout.faces(slot))
    deadline = run.fire.fire_dist(gate)
    if trip is None and escape:
        run.drive(escape)
    return {"lửa đến nút cửa": deadline, "qua nút nếu lấy": gate_arrival,
            "dư an toàn (tick)": deadline - gate_arrival, "chuyến lấy khả thi": trip is not None,
            "đã tới Exit": run.position == layout.floor.exit, "tick thoát": run.tick}


def human_deadlock(layout, cfg):
    path_h = [(0, c) for c in range(18, 11, -1)]
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(0, 15))
    run.humans = {path_h[0]}
    path_r = yield_in_bay(layout.floor.grid, run.position, layout.bays, path_h)
    def pedestrian(env):
        env.humans = {path_h[env.tick]}
    run.drive(path_r, pedestrian)
    bay = run.position
    goal = (0, 21)
    run.drive(route(layout.floor.grid, bay, [goal], run.blocked))
    return {"người theo tick": path_h, "xe khi nhường": path_r,
            "hốc tránh": bay, "đích sau khi nhường": run.position}


def bottleneck(layout, cfg):
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(5, 5))
    goal, crossing = (4, 9), (4, 7)
    planner = DStarLite(layout.floor.grid, run.position, goal)
    initial = planner.path(run.position, run.blocked)
    run.drive(initial[:2])
    current = run.position
    run.fire.ignite(crossing, run.tick)
    before = planner.expansions
    repaired = repair_bottleneck(planner, current, run.humans, run.fire, careful=True)
    run.drive(repaired)
    return {"đường cũ": initial, "ô cháy": crossing, "đổi đường tại": current,
            "đường đã sửa": repaired, "node mở thêm": planner.expansions - before,
            "đã tới đích": run.position == goal}


def stockout(layout, cfg):
    first, spare, wrong = (6, 15, 1), (6, 7, 2), (6, 3, 1)
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(6, 1))
    for slot, sku in [(first, "A"), (spare, "A"), (wrong, "B")]:
        run.memory.commit_fill(slot, sku, 1, 0)
    original = route(layout.floor.grid, run.position, layout.faces(first))
    run.drive(original[:3])
    event_at = run.position
    report_stockout(run.memory, first, run.tick)
    new, path = stockout_interrupt(layout, run.pick, event_at, first, "A", run.blocked)
    run.drive(path)
    run.service("pick", new, "A")
    return {"ngăn cũ": first, "vị trí khi báo hết": event_at, "đầu đường mới": path[0],
            "ngăn thay thế": new, "SKU B còn": run.memory[wrong].qty,
            "giỏ sau chuyển đích": run.pick.basket.contents}


def vulnerable_pickup(layout, cfg, hazard="fire"):
    slot = (3, 7, 3)
    start = (4, 7)
    run = WarehouseRun(layout, cfg, {"A": 1}, start=start)
    run.memory.commit_fill(slot, "A", 1, 0)
    def approaching(env):
        if env.tick == 2:
            if hazard == "fire":
                env.fire.ignite((4, 8), env.tick)
            else:
                env.humans = {(4, 8)}
    result = run.service("pick", slot, "A", event=approaching)
    return {"tick cần để lấy": layout.service_ticks(slot, "pick", 1, cfg),
            "tick phát hiện": 2, "kết quả": result.status, "ô trước": start,
            "ô sau": result.position, "Qty kệ": run.memory[slot].qty,
            "giỏ": run.pick.basket.contents}


def dirty_state(layout, cfg):
    slot = (4, 7, 2)
    run = WarehouseRun(layout, cfg, {"A": 1}, start=(4, 6), batch={"A": 1})
    initial = run.memory[slot].qty
    fill = run.service("fill", slot, "A")
    visible = live_target(run.memory, slot, "A")
    pick = run.service("pick", slot, "A")
    try:
        run.pick.commit_pick(slot, "A", 1, run.tick)
    except ValueError:
        duplicate_rejected = True
    else:
        duplicate_rejected = False
    return {"Qty đầu": initial, "giỏ nhập sau Fill": run.fill.basket.contents,
            "Pick thấy hàng sau Fill": visible, "tick Fill / Pick": (fill.ticks, pick.ticks),
            "Qty cuối": run.memory[slot].qty, "trạng thái cuối": run.memory[slot].status.value,
            "giỏ xuất": run.pick.basket.contents, "chặn lấy lặp": duplicate_rejected}


def post_pick_greed(layout, cfg):
    w = layout.floor.grid.cols
    first, next_slot = (2, w - 5, 1), (2, w - 5, 3)
    run = WarehouseRun(layout, cfg, {"A": 1, "B": 1}, start=(1, w - 5), probability=1)
    for slot, sku in [(first, "A"), (next_slot, "B")]:
        run.memory.commit_fill(slot, sku, 1, 0)
    run.service("pick", first, "A")
    values = {"A": 10, "B": 25}
    args = (layout, run.pick, run.position, (next_slot, "B"), run.fire, cfg, values)
    quiet, _ = after_pick(*args)
    run.fire.ignite((5, w - 1), run.tick)
    free = run.pick.basket.free
    action, path = after_pick(*args)
    run.drive(path)
    cargo = run.pick.deliver(run.position)
    return {"khi yên": quiet, "khi lửa thu hẹp lối": action, "chỗ trống trước khi về": free,
            "đã giao": cargo, "giá trị đã giao": sum(values[s] * n for s, n in cargo.items()),
            "Qty B còn": run.memory[next_slot].qty, "tick bàn giao": run.tick}


SCENARIOS = (greedy_labels, stale_map, exit_cutoff, human_deadlock, bottleneck,
             stockout, vulnerable_pickup, dirty_state, post_pick_greed)


if __name__ == "__main__":
    config, layouts = load_cases()
    for warehouse in layouts:
        print(warehouse.floor.grid.cols, warehouse.floor.grid.rows)
        for scenario in SCENARIOS:
            print(scenario.__name__, scenario(warehouse, config))
