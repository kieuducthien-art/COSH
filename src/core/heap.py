"""Stable min-heap. Lower primary and secondary keys are served first."""
from heapq import heappop, heappush
from itertools import count


class PriorityQueue:
    def __init__(self):
        self._heap = []
        self._sequence = count()

    def push(self, item, priority, tie=0):
        heappush(self._heap, (priority, tie, next(self._sequence), item))

    def pop(self):
        return heappop(self._heap)[-1]

    def __len__(self):
        return len(self._heap)
