"""Causal queue pricing, switching costs and local-intercept federated updates."""

import numpy as np
from numba import njit
from ..study.plant import forecast, NO_HYST, DIST

HEAD_ONLY = 12


@njit
def choose(
    rows,
    remaining,
    head,
    last,
    now,
    lane_free,
    dock_ready,
    model,
    arm,
    theta,
    fleet,
    price_weight,
    wait_weight,
):
    # Keep eight oldest open jobs plus a bounded recent window under load.
    # After two hours of head waiting, reserve alternate 30 s windows for old work.
    # Both objective variants have identical access to already released work.
    best = head
    best_score = 1e30
    first = 0.0
    seen = 0
    tail = (
        arm != HEAD_ONLY
        and last - head >= 8
        and (now - rows[head, 0] < 7200.0 or int(now // 30.0) % 2 == 0)
    )
    cursor = head - 1
    cutoff = head
    for slot in range(16):
        if slot < 8:
            cursor += 1
            while cursor <= last and remaining[cursor] <= 0:
                cursor += 1
            if cursor > last:
                break
            i = cursor
            cutoff = i
        elif tail:
            i = last - (slot - 8)
            if i <= cutoff:
                break
        else:
            break
        if remaining[i] <= 0:
            continue
        at, qty, lane, cell, customer, nominal, due, price, shelf = rows[i]
        eta = forecast(model, int(cell), nominal)
        delay = max(0.0, lane_free[int(lane)] - now)
        score = eta + delay
        if arm != DIST:
            # Forecast occupation of the shared bottleneck as well as truck time.
            busy = max(0.0, dock_ready - now - delay - eta)
            use = eta + wait_weight * delay + busy * 0.55
            left = remaining[i]
            finish = now + eta + delay + busy + 12.0 + (left - 1.0) * max(12.0, eta / fleet)
            # A late job with a sunk fee has no further SLA loss from one slot.
            # Value the chance of saving the whole group per remaining pallet.
            width = max(10.0, eta * 0.18)
            gap = max(12.0, eta / fleet)
            late = 1.0 / (1.0 + np.exp(min(40.0, (due - finish) / width)))
            next_late = 1.0 / (1.0 + np.exp(min(40.0, (due - finish - gap) / width)))
            # During a long queue the next realistic slot can be lost to older
            # commitments. Give value to recoverable releases too.
            delay_risk = min(1.0, max(0.0, (now - rows[head, 0] - 180.0) / 480.0))
            exposure = price * (next_late - late + 0.45 * delay_risk * (1.0 - next_late)) / left
            score = use - price_weight * exposure
        if seen == 0:
            first = score
        if score < best_score:
            best, best_score = i, score
        seen += 1

    # Compare a provisional replacement with its incremental handling cost.
    # Contract prices, tariffs and settlement in the twin are never modified.
    if arm != NO_HYST and best != head:
        friction = theta * (0.25 + 0.002 * forecast(model, int(rows[head, 3]), rows[head, 5]))
        if (first - best_score) * 0.01 <= friction:
            return head
    return best


@njit
def residual_transfer(local, pooled, support, max_share):
    """Shrink cell contrasts toward the federation, preserving each site intercept."""
    proposed = local.copy()
    valid = support[:, 0] >= 24.0
    count = np.sum(valid)
    if count < 2:
        return proposed
    center = np.zeros(4)
    for c in range(4):
        if valid[c]:
            center += (pooled[c] - local[c]) / count
    for c in range(4):
        if valid[c]:
            share = max_share * 96.0 / (96.0 + support[c, 0])
            proposed[c] += share * (pooled[c] - local[c] - center)
            proposed[c, 1] = max(0.0025, proposed[c, 1])
            proposed[c, 2] = min(1.0, max(0.0, proposed[c, 2]))
            proposed[c, 3] = max(0.0, proposed[c, 3])
    return proposed


@njit
def one_loss(model, held):
    n, s, sq, wait, total = held
    mu, var, prob, seconds = model
    loss = sq - 2 * s * mu + n * mu * mu + 0.2 * (n * prob * prob + wait * (1.0 - 2 * prob))
    if wait:
        loss += 0.05 * wait * ((seconds - total / wait) / 25.0) ** 2
    return loss


@njit
def screen(local, proposal, held):
    # Four-cell validation, no cross-subsidy between peak and off-peak traffic.
    for c in range(4):
        if held[c, 0] < 4 or one_loss(proposal[c], held[c]) > one_loss(local[c], held[c]):
            proposal[c] = local[c]
    return proposal
