"""Compatibility entry point. Run python -m experiments.run_p2_traps_opt."""
from experiments.run_p2_traps_opt import (
    REPEATS, create_grid, create_scenarios, measure_algorithm, run_benchmark,
)

if __name__ == "__main__":
    run_benchmark()
