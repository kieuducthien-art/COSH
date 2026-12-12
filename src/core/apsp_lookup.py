"""Exact all-pairs distances on the immutable walking graph."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra


class DistanceLookup:
    def __init__(self, grid):
        self.grid = grid
        nodes = list(grid.nodes())
        self._index = {p: i for i, p in enumerate(nodes)}
        n = len(nodes)
        offsets = [0]
        targets = []
        for p in nodes:
            targets.extend(self._index[q] for q in grid.get_neighbors(p))
            offsets.append(len(targets))
        graph = csr_matrix((np.ones(len(targets)), targets, offsets), shape=(n, n))
        dtype = np.int16 if n <= 32768 else np.int32
        self._matrix = np.empty((n, n), dtype=dtype)
        # Only a small group of rows needs floating-point workspace at once.
        for first in range(0, n, 32):
            batch = np.arange(first, min(first + 32, n))
            rows = dijkstra(graph, indices=batch, unweighted=True)
            rows[~np.isfinite(rows)] = -1
            self._matrix[first:first + len(batch)] = rows

    @property
    def nbytes(self):
        return self._matrix.nbytes

    def distance(self, source, target):
        i, j = self._index.get(source), self._index.get(target)
        if i is None or j is None:
            return None
        value = int(self._matrix[i, j])
        return value if value >= 0 else None

    def path(self, source, target):
        distance = self.distance(source, target)
        if distance is None:
            return None
        path = [source]
        while distance:
            distance -= 1
            path.append(next(q for q in self.grid.get_neighbors(path[-1])
                             if self.distance(q, target) == distance))
        return path
