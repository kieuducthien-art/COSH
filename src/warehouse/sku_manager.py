"""Multi-label demand and a quantity-limited robot basket."""
from threading import RLock

from .memory_map import positive_quantity


class SKUOrder:
    def __init__(self, demand):
        if not demand or any(not isinstance(s, str) or not s.strip() for s in demand):
            raise ValueError("Expected a nonempty order with named SKUs")
        for qty in demand.values():
            positive_quantity(qty)
        self.demand = dict(demand)
        self.labels = tuple(sorted(demand))

    def mask(self, contents):
        """Set a bit only when the full quantity of that label is present."""
        return sum(1 << i for i, sku in enumerate(self.labels)
                   if contents.get(sku, 0) >= self.demand[sku])

    @property
    def full_mask(self):
        return (1 << len(self.labels)) - 1


class Basket:
    def __init__(self, capacity, contents=None):
        positive_quantity(capacity)
        self.capacity = capacity
        self._items = dict(contents or {})
        for sku, qty in self._items.items():
            if not isinstance(sku, str) or not sku.strip():
                raise ValueError("Expected a named SKU")
            positive_quantity(qty)
        if sum(self._items.values()) > capacity:
            raise ValueError("Basket overloaded")
        self.lock = RLock()

    @property
    def contents(self):
        with self.lock:
            return self._items.copy()

    @property
    def free(self):
        with self.lock:
            return self.capacity - sum(self._items.values())

    def receive(self, sku, qty):
        positive_quantity(qty)
        with self.lock:
            if not isinstance(sku, str) or not sku.strip() or qty > self.free:
                raise ValueError("Invalid SKU or insufficient space")
            self._items[sku] = self._items.get(sku, 0) + qty

    def release(self, sku, qty):
        positive_quantity(qty)
        with self.lock:
            if self._items.get(sku, 0) < qty:
                raise ValueError("Insufficient basket stock")
            self._items[sku] -= qty
            if not self._items[sku]:
                del self._items[sku]
