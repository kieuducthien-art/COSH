"""State and candidate action encoded together for a variable action set."""
import numpy as np

FEATURES = (
    "row", "column", "elapsed", "load", "cargo_value", "has_A", "has_B", "has_C",
    "fire_coverage", "fire_here", "exit_steps", "return", "value", "level",
    "approach", "return_steps", "fire_at_target", "slack", "A", "B", "C",
)


def encode(env, actions):
    grid = env.grid
    basket = env.run.pick.basket
    contents = basket.contents
    r, c = env.position
    common = [r / grid.rows, c / grid.cols, env.tick / env.limit,
              1 - basket.free / basket.capacity, env.value / 120,
              *(contents.get(s, 0) / 3 for s in "ABC"),
              len(env.burned) / (grid.rows * grid.cols),
              min(1, env.distance_to_fire(env.position) / 30),
              env.home_distance(env.position) / env.limit]
    rows = []
    for a in actions:
        rows.append(common + [a.slot is None, a.value / 50, a.lift / 3,
                              a.steps / env.limit, a.home / env.limit,
                              min(1, a.fire / 30), np.clip(a.slack / env.limit, -1, 1),
                              *(a.sku == s for s in "ABC")])
    return np.asarray(rows, dtype=float)
