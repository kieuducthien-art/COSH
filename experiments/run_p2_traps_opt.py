import csv
import time
import statistics
from functools import partial
from pathlib import Path

from src.core.apsp_lookup import DistanceLookup
from src.core.graph import GridMap
from src.planners.informed import (
    astar,
    astar_pruning,
    astar_tiebreaking,
    astar_lookup
)


REPEATS = 50


def create_scenarios():
    """Create three different warehouse layouts."""

    scenarios = {}

    # Scenario 1: Trap warehouse with U-shaped dead-end
    obstacles = []

    for row in range(1, 9):
        if row != 4:
            obstacles.append((row, 4))

    for row in range(1, 9):
        if row != 7:
            obstacles.append((row, 9))

    obstacles.extend([
        (2, 11), (3, 11), (4, 11),
        (5, 11), (6, 11),
        (6, 12), (6, 13),
        (2, 13), (3, 13), (4, 13),
        (5, 13)
    ])

    scenarios["Trap"] = obstacles

    # Scenario 2: Long corridors
    obstacles = []

    for col, opening in [(3, 2), (6, 7), (9, 3), (12, 7)]:
        for row in range(10):
            if row != opening:
                obstacles.append((row, col))

    scenarios["Corridor"] = obstacles

    # Scenario 3: Open warehouse with scattered obstacles
    obstacles = [
        (1, 3), (2, 3), (3, 3),
        (5, 5), (6, 5), (7, 5),
        (2, 8), (3, 8), (4, 8),
        (6, 10), (7, 10), (8, 10),
        (1, 12), (2, 12)
    ]

    scenarios["Open"] = obstacles

    return scenarios


def create_grid(obstacles):
    return GridMap(
        rows=10,
        cols=15,
        obstacles=obstacles
    )


def measure_algorithm(algorithm, grid, start, goal, repeats, expected_distance):
    """Measure repeated search runs."""

    times = []
    path_length = None
    expanded_nodes = None

    for _ in range(repeats):
        start_time = time.perf_counter()

        result = algorithm(grid, start, goal)

        elapsed = (time.perf_counter() - start_time) * 1000
        times.append(elapsed)

        path = result[0]
        expanded_nodes = result[1]

        assert (path is None) == (expected_distance is None)
        if path is not None:
            assert path[0] == start
            assert path[-1] == goal

            for i in range(len(path) - 1):
                assert path[i + 1] in grid.get_neighbors(path[i])

            assert len(path) - 1 == expected_distance

        if path is not None:
            path_length = len(path) - 1
        else:
            path_length = None

    return {
        "path_length": path_length,
        "expanded_nodes": expanded_nodes,
        "search_time_ms": statistics.mean(times)
    }


def run_benchmark():
    scenarios = create_scenarios()

    start = (0, 0)
    goal = (9, 13)

    results = []

    for scenario_name, obstacles in scenarios.items():

        print(f"\nRunning scenario: {scenario_name}")

        # Each scenario gets its own GridMap
        grid = create_grid(obstacles)

        # Measure construction once, outside the repeated searches.
        start_time = time.perf_counter()
        lookup = DistanceLookup(grid)
        precompute_time = (time.perf_counter() - start_time) * 1000
        expected_distance = lookup.distance(start, goal)

        algorithms = [
            ("A* Baseline", astar),
            ("A* Pruning", astar_pruning),
            ("A* Tie-breaking", astar_tiebreaking)
        ]

        for algorithm_name, algorithm in algorithms:

            result = measure_algorithm(
                algorithm,
                grid,
                start,
                goal,
                REPEATS,
                expected_distance,
            )

            results.append({
                "scenario": scenario_name,
                "algorithm": algorithm_name,
                **result,
                "precompute_time_ms": 0.0,
                "first_use_total_ms": result["search_time_ms"]
            })

        lookup_result = measure_algorithm(
            partial(astar_lookup, lookup=lookup),
            grid,
            start,
            goal,
            REPEATS,
            expected_distance,
        )

        results.append({
            "scenario": scenario_name,
            "algorithm": "A* Lookup + Tie-breaking",
            **lookup_result,
            "precompute_time_ms": precompute_time,
            "first_use_total_ms": (
                precompute_time + lookup_result["search_time_ms"]
            )
        })

    # Display benchmark results
    print("\n========== STAGE 2 BENCHMARK ==========")
    print(f"Number of repetitions: {REPEATS}")

    header = (
        f"{'Scenario':<12}"
        f"{'Algorithm':<30}"
        f"{'Path':>7}"
        f"{'Expanded':>11}"
        f"{'Search(ms)':>14}"
        f"{'Precompute(ms)':>17}"
    )

    print(header)
    print("-" * len(header))

    for result in results:
        print(
            f"{result['scenario']:<12}"
            f"{result['algorithm']:<30}"
            f"{str(result['path_length']):>7}"
            f"{result['expanded_nodes']:>11}"
            f"{result['search_time_ms']:>14.4f}"
            f"{result['precompute_time_ms']:>17.4f}"
        )

    # Export results to CSV
    output_dir = Path("results")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "stage2_benchmark.csv"

    fieldnames = [
        "scenario",
        "algorithm",
        "path_length",
        "expanded_nodes",
        "search_time_ms",
        "precompute_time_ms",
        "first_use_total_ms"
    ]

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to: {output_file}")


if __name__ == "__main__":
    run_benchmark()
