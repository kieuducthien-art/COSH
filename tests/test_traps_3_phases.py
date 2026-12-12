"""Verify physical geometry, forklift transactions and every worksheet-3 decision."""
from concurrent.futures import ThreadPoolExecutor
from random import Random

import pytest

from experiments import run_p3_dynamic_kho as cases
from src.core.graph import GridMap
from src.core.heuristics import manhattan
from src.handlers.in_transit import stockout_interrupt, yield_in_bay
from src.handlers.pre_movement import route, safe_pick_return
from src.planners.incremental import DStarLite
from src.simulation.env_warehouse import WarehouseRun
from src.warehouse.pipelines import PickPipeline
from src.warehouse.sku_manager import Basket, SKUOrder

CFG, LAYOUTS = cases.load_cases()


@pytest.fixture(params=LAYOUTS, ids=["60x30x3", "120x60x3"])
def layout(request):
    return request.param


def test_floor_overhead_slots_and_geometry(layout):
    grid = layout.floor.grid
    assert (grid.cols, grid.rows) in [(60, 30), (120, 60)]
    assert 0 < len(layout.underpasses) < len(layout.floor.shelves)
    for r, c in layout.floor.shelves:
        levels = {z for z in (1, 2, 3) if (r, c, z) in layout.slots}
        assert levels == ({2, 3} if (r, c) in layout.underpasses else {1, 2, 3})
        assert grid.is_walkable((r, c)) == ((r, c) in layout.underpasses)
        assert layout.faces((r, c, 3))
    run = WarehouseRun(layout, CFG, {"X": 1}, start=(4, 6), batch={"X": 1, "Y": 1})
    for z, sku in [(2, "X"), (3, "Y")]:
        run.service("fill", (4, 7, z), sku)
    run.drive([(4, 6), (4, 7), (4, 8)])
    assert run.memory[(4, 7, 2)].sku == "X" and run.memory[(4, 7, 3)].sku == "Y"
    with pytest.raises(KeyError):
        run.service("fill", (4, 7, 1), "X")


def test_three_independent_operations_and_costs(layout):
    cfg = dict(CFG, pick_base_ticks=2, fill_base_ticks=3)
    labels = ["A", "B", "C"]
    quantities = dict.fromkeys(labels, 1)
    run = WarehouseRun(layout, cfg, quantities, start=(3, 10), batch=quantities)
    for z, sku in enumerate(labels, 1):
        assert run.service("fill", (3, 11, z), sku).ticks == 3 * z
    for z, sku in enumerate(labels, 1):
        assert run.service("pick", (3, 11, z), sku).ticks == 2 * z
        assert run.memory[(3, 11, z)].qty == 0
    assert run.tick == 30 and run.pick.basket.contents == quantities
    assert layout.service_ticks((3, 11, 2), "fill", 2, cfg) == 12
    with pytest.raises(ValueError):
        run.service("pick", (3, 3, 1), "A")


def test_before_greedy_labels(layout):
    r = cases.greedy_labels(layout, CFG)
    assert r["gần nhất (tick)"] > r["cả chuyến (tick)"] == r["tick bàn giao"]
    assert r["kệ đầu theo khoảng cách"][:2] == (3, 3)
    assert {s[:2] for s in r["các ngăn đã lấy"]} == {(3, 11)}
    assert r["đã giao"] == {"A": 1, "B": 1, "C": 1}


def test_before_stale_map(layout):
    r = cases.stale_map(layout, CFG)
    assert r["Qty đã đọc"] == 1 and r["Qty lúc xuất phát"] == 0
    assert r["ngăn vừa lấy"] != r["ngăn dự kiến"] and r["giỏ"] == {"A": 1}


def test_before_cutoff(layout):
    r = cases.exit_cutoff(layout, CFG)
    assert r["dư an toàn (tick)"] < 0
    assert r["đã tới Exit"] and not r["chuyến lấy khả thi"]
    assert r["tick thoát"] < r["lửa đến nút cửa"] <= r["qua nút nếu lấy"]
    grid = layout.floor.grid
    assert grid.get_neighbors(layout.floor.exit) == [(0, grid.cols - 2)]


def test_transit_yield(layout):
    r = cases.human_deadlock(layout, CFG)
    robot, human = r["xe khi nhường"], r["người theo tick"]
    assert len(robot) == len(human) and r["hốc tránh"] in layout.bays
    assert r["đích sau khi nhường"] == (0, 21)
    assert all(a != b for a, b in zip(robot, human))
    assert all(not (a == d and b == c) for a, b, c, d in
               zip(robot, robot[1:], human, human[1:]))


def test_transit_repair(layout):
    r = cases.bottleneck(layout, CFG)
    assert r["ô cháy"] in r["đường cũ"]
    assert r["đã tới đích"] and r["node mở thêm"] > 0
    assert r["đổi đường tại"] == r["đường đã sửa"][0]
    assert all(manhattan(p, r["ô cháy"]) > 1 for p in r["đường đã sửa"])


def test_transit_stockout(layout):
    r = cases.stockout(layout, CFG)
    assert r["ngăn thay thế"] != r["ngăn cũ"]
    assert r["đầu đường mới"] == r["vị trí khi báo hết"] != (6, 1)
    assert r["SKU B còn"] == 1 and r["giỏ sau chuyển đích"] == {"A": 1}


@pytest.mark.parametrize("hazard", ["fire", "human"])
def test_post_abort(layout, hazard):
    r = cases.vulnerable_pickup(layout, CFG, hazard)
    assert r["tick phát hiện"] < r["tick cần để lấy"]
    assert r["kết quả"] == "escaped" and r["ô trước"] != r["ô sau"]
    assert r["Qty kệ"] == 1 and r["giỏ"] == {}


def test_post_dirty_state(layout):
    r = cases.dirty_state(layout, CFG)
    assert r["giỏ nhập sau Fill"] == {} and r["Pick thấy hàng sau Fill"]
    assert r["trạng thái cuối"] == "EMPTY" and r["Qty cuối"] == 0
    assert r["giỏ xuất"] == {"A": 1} and r["chặn lấy lặp"]


def test_post_greed(layout):
    r = cases.post_pick_greed(layout, CFG)
    assert r["khi yên"] == "pick" and r["khi lửa thu hẹp lối"] == "exit"
    assert r["chỗ trống trước khi về"] > 0 and r["Qty B còn"] == 1
    assert r["đã giao"] == {"A": 1} and r["giá trị đã giao"] == 10


def test_burned_stack_and_no_substitute(layout):
    run = WarehouseRun(layout, CFG, {"A": 1})
    for z in (2, 3):
        run.memory.commit_fill((4, 7, z), "A", 1, 0)
    run.fire.ignite((4, 7))
    assert not run.fire.is_walkable((4, 7))
    assert all(run.memory[(4, 7, z)].status.value == "BURNING" for z in (2, 3))
    assert stockout_interrupt(layout, run.pick, run.position, (4, 7, 2), "A") is None
    assert safe_pick_return(layout, run.position, (4, 7, 3), run.fire, 3) is None


def test_concurrent_last_unit_on_upper_level(layout):
    run = WarehouseRun(layout, CFG, {"A": 1})
    slot = (4, 7, 3)
    run.memory.commit_fill(slot, "A", 1, 0)
    def try_pick(_):
        pick = PickPipeline(run.memory, Basket(1), SKUOrder({"A": 1}))
        try:
            pick.commit_pick(slot, "A", 1, 1)
        except ValueError:
            pass
        return pick.basket.contents.get("A", 0)
    with ThreadPoolExecutor(2) as workers:
        assert sum(workers.map(try_pick, [0, 1])) == 1
    assert run.memory[slot].qty == 0


def test_incremental_repair_matches_bfs_after_closures_and_reopening():
    grid = GridMap(8, 11)
    p, goal = (0, 0), (7, 10)
    planner = DStarLite(grid, p, goal)
    rng = Random(17)
    wall = {(r, 6) for r in range(8)}
    for blocked in [set(), wall, wall - {(1, 6)}, set(), {goal}, set()] + [
            set(rng.sample(list(grid.nodes()), 14)) for _ in range(15)]:
        expected = route(grid, p, [goal], blocked)
        actual = planner.path(p, blocked)
        assert (expected is None) == (actual is None)
        if actual:
            assert len(actual) == len(expected) and not set(actual) & blocked
            p = actual[min(1, len(actual)-1)]
    assert yield_in_bay(GridMap(1, 3), (0, 1), [], [(0, 2), (0, 1)]) is None
