from concurrent.futures import ThreadPoolExecutor
from math import inf

import pytest

from src.core.graph import GridMap, Layout
from src.core.memory_map import CellStatus
from src.warehouse.dynamic_agents import Humans, report_stockout
from src.warehouse.fire_dynamics import FireDynamics
from src.warehouse.memory_map import StatefulMemoryMap
from src.warehouse.pipelines import FillPipeline, PickPipeline
from src.warehouse.sku_manager import Basket, SKUOrder

A, B = (1, 1), (1, 3)


def test_pick_fill_and_mask():
    memory = StatefulMemoryMap([A, B], shelf_capacity=2)
    batch = Basket(3, {"A": 2, "B": 1})
    fill = FillPipeline(memory, batch)
    fill.commit_fill(A, "A", 1, 1)
    assert A in fill.targets("A") and A not in fill.targets("B")
    fill.commit_fill(A, "A", 1, 2)
    fill.commit_fill(B, "B", 1, 2)
    order = SKUOrder({"A": 2, "B": 1})
    basket = Basket(3)
    pick = PickPipeline(memory, basket, order)
    pick.commit_pick(A, "A", 1, 3)
    assert order.mask(basket.contents) == 0
    pick.commit_pick(B, "B", 1, 4)
    pick.commit_pick(A, "A", 1, 4)
    assert order.mask(basket.contents) == order.full_mask
    assert memory[A].status == CellStatus.EMPTY and memory[A].sku is None
    assert memory[A].timestamp == 4 and not pick.targets("A")
    assert not batch.contents and basket.free == 0


def test_rejected_transfers_preserve_inventory_and_basket():
    memory = StatefulMemoryMap([A], 2)
    memory.commit_fill(A, "A", 1, 2)
    basket = Basket(1)
    pick = PickPipeline(memory, basket, SKUOrder({"A": 2, "B": 1}))
    before = memory[A]
    for sku, qty, tick in [("B", 1, 2), ("A", 2, 2), ("A", 1, 1), ("A", -1, 2)]:
        with pytest.raises(ValueError):
            pick.commit_pick(A, sku, qty, tick)
        assert memory[A] == before and not basket.contents
    batch = Basket(3, {"B": 1, "A": 2})
    fill = FillPipeline(memory, batch)
    for sku, qty in [("B", 1), ("A", 2), ("B", 2)]:
        with pytest.raises(ValueError):
            fill.commit_fill(A, sku, qty, 3)
        assert memory[A] == before and batch.contents == {"B": 1, "A": 2}


def test_two_pickers_contest_last_unit():
    memory = StatefulMemoryMap([A])
    memory.commit_fill(A, "A", 1, 0)
    def attempt(_):
        pick = PickPipeline(memory, Basket(1), SKUOrder({"A": 1}))
        try:
            pick.commit_pick(A, "A", 1, 1)
        except ValueError:
            pass
        return pick.basket.contents.get("A", 0)
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(attempt, [0, 1])) == 1
    assert memory[A].qty == 0


def test_stockout_and_transient_human_costs():
    memory = StatefulMemoryMap([A, B])
    for p in (A, B):
        memory.commit_fill(p, "A", 1, 1)
    assert report_stockout(memory, A, 2) == [B]
    assert memory[A].timestamp == 2 and memory[A].status == CellStatus.EMPTY
    original = memory.snapshot()
    grid = GridMap(3, 5, {A, B})
    humans = Humans(grid, [(0, 0), (0, 2)], period=2, seed=8)
    assert humans.extra_cost((0, 0)) == inf and humans.extra_cost((0, 1)) == 2
    assert humans.step(1) == {(0, 0), (0, 2)}
    after = humans.step(2, blocked={(0, 1)})
    assert len(after) == 2 and (0, 1) not in after and A not in after
    assert memory.snapshot() == original


@pytest.mark.parametrize("probability", [0, 1])
def test_synchronous_fire_walls_stock_and_safe_exit(probability):
    layout = Layout(GridMap(3, 5, {A, B, (0, 1)}), frozenset({A, B}), (2, 4), (1, 0))
    memory = StatefulMemoryMap(layout.shelves)
    memory.commit_fill(A, "A", 2, 0)
    fire = FireDynamics(layout, memory, probability)
    assert fire.fire_dist(A) == inf
    fire.ignite((1, 2))
    assert fire.fire_dist(A) == 1 and fire.fire_dist(layout.exit) == inf
    fire.step(1)
    assert ((A in fire.burned) == bool(probability))
    if probability:
        assert memory[A].qty == 0 and memory[A].status == CellStatus.BURNING
        assert not fire.is_walkable((1, 2)) and (2, 1) not in fire.burned
        assert not report_stockout(memory, A, 2) and memory[A].status == CellStatus.BURNING
        with pytest.raises(ValueError):
            memory.commit_fill(A, "A", 1, 2)
    for tick in range(2, 7):
        fire.step(tick)
    assert layout.exit not in fire.burned and (0, 1) not in fire.burned
    assert fire.is_walkable(layout.exit)


def test_empty_observation_rejects_older_replenishment():
    memory = StatefulMemoryMap([A])
    report_stockout(memory, A, 5)
    with pytest.raises(ValueError):
        memory.commit_fill(A, "A", 1, 4)
    assert memory[A].timestamp == 5
    memory.commit_fill(A, "A", 1, 6)
    assert memory.find_sku("A") == [A]


def test_deliveries_complete_one_order_across_two_trips():
    memory = StatefulMemoryMap([A])
    memory.commit_fill(A, "A", 2, 0)
    pick = PickPipeline(memory, Basket(1), SKUOrder({"A": 2}), exit_node=(0, 0))
    pick.commit_pick(A, "A", 1, 1)
    with pytest.raises(ValueError):
        pick.deliver(A)
    assert pick.deliver((0, 0)) == {"A": 1}
    assert pick.targets("A") == [A]
    pick.commit_pick(A, "A", 1, 2)
    pick.deliver((0, 0))
    assert pick.delivered == {"A": 2} and pick.basket.free == 1
    memory.commit_fill(A, "A", 1, 3)
    assert pick.targets("A") == []
