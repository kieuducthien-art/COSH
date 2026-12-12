"""Shelf-level transfers. Hold both locks until the shelf and basket agree."""
from .memory_map import positive_quantity


class PickPipeline:
    def __init__(self, memory, basket, order, *, exit_node=None):
        self.memory = memory
        self.basket = basket
        self.order = order
        self.exit_node = exit_node
        self._delivered = {}

    @property
    def delivered(self):
        with self.basket.lock:
            return self._delivered.copy()

    def _needed(self, sku):
        return (self.order.demand.get(sku, 0) - self._delivered.get(sku, 0)
                - self.basket.contents.get(sku, 0))

    def targets(self, sku):
        with self.memory.lock, self.basket.lock:
            need = self._needed(sku)
            return self.memory.find_sku(sku) if need > 0 and self.basket.free else []

    def commit_pick(self, position, sku, qty, tick):
        positive_quantity(qty)
        with self.memory.lock, self.basket.lock:
            need = self._needed(sku)
            if qty > min(need, self.basket.free):
                raise ValueError("Pick exceeds demand or basket capacity")
            self.memory.commit_pick(position, sku, qty, tick)
            self.basket.receive(sku, qty)


    def deliver(self, position):
        """Unload at the configured outbound station and update fulfilled quantities."""
        if self.exit_node is None or position != self.exit_node:
            raise ValueError("Delivery requires the outbound station")
        with self.basket.lock:
            cargo = self.basket.contents
            if any(self._needed(sku) < 0 for sku in cargo):
                raise ValueError("Cargo exceeds order")
            for sku, qty in cargo.items():
                self.basket.release(sku, qty)
                self._delivered[sku] = self._delivered.get(sku, 0) + qty
            return cargo


class FillPipeline:
    def __init__(self, memory, inbound_basket):
        self.memory = memory
        self.basket = inbound_basket

    def targets(self, sku):
        with self.memory.lock, self.basket.lock:
            return self.memory.fill_targets(sku) if sku in self.basket.contents else []

    def commit_fill(self, position, sku, qty, tick):
        positive_quantity(qty)
        with self.memory.lock, self.basket.lock:
            if self.basket.contents.get(sku, 0) < qty:
                raise ValueError("Fill exceeds inbound stock")
            self.memory.commit_fill(position, sku, qty, tick)
            self.basket.release(sku, qty)
