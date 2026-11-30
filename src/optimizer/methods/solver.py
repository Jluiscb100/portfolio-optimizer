"""One call to scipy SLSQP shared by the methods that optimize."""

from collections.abc import Callable, Sequence

import numpy as np
from scipy.optimize import minimize

from optimizer.constraints import FULLY_INVESTED, bounds, cap_and_renormalize
from optimizer.methods.base import OptimizationError

FTOLS = (1e-12, 1e-10, 1e-8)  # tightest first; looser only if SLSQP cannot reach it
MAX_ITERATIONS = 1000
FEASIBILITY_TOLERANCE = 1e-8
ZERO_TOLERANCE = 1e-8  # a weight below this (0.000001%) is solver noise and becomes exactly 0
AT_CAP_TOLERANCE = 1e-6  # a weight this close to the cap counts as capped


def solve(
    objective: Callable[[np.ndarray], float],
    gradient: Callable[[np.ndarray], np.ndarray],
    start: np.ndarray,
    max_weight: float,
    extra_constraints: Sequence[dict] = (),
    ftols: Sequence[float] = FTOLS,
    max_iterations: int = MAX_ITERATIONS,
) -> np.ndarray:
    """Minimize `objective` over long-only, fully invested, capped weights.

    `extra_constraints` are further scipy constraint dictionaries (the frontier's target
    return). `ftols` and `max_iterations` are the stopping tolerances to try, in order, and
    the iteration limit for each; the methods use the defaults. Raises OptimizationError when
    SLSQP reports failure or its answer breaks a constraint, so a bad solution is never
    returned as if it were good.
    """
    cap = min(max_weight, 1.0)
    for ftol in ftols:
        result = minimize(
            objective,
            start,
            jac=gradient,
            method="SLSQP",
            bounds=bounds(len(start), max_weight),
            constraints=[FULLY_INVESTED, *extra_constraints],
            options={"ftol": ftol, "maxiter": max_iterations},
        )
        if result.success:
            break
    else:
        raise OptimizationError(
            "The calculation did not settle on an answer for these assets and settings.",
            detail=f"SLSQP: {result.message}",
        )
    w = result.x
    feasible = (
        np.all(np.isfinite(w))
        and abs(w.sum() - 1) <= FEASIBILITY_TOLERANCE
        and w.min() >= -FEASIBILITY_TOLERANCE
        and w.max() <= cap + FEASIBILITY_TOLERANCE
    )
    if not feasible:
        raise OptimizationError(
            "The calculation returned weights outside the allowed limits, so they are not shown.",
            detail=f"SLSQP weights: sum {w.sum()!r}, min {w.min()!r}, max {w.max()!r}",
        )
    # Solver noise such as 1e-17 becomes an exact zero; the sum goes back to exactly 1 under
    # the cap.
    w = np.clip(w, 0.0, cap)
    w[w < ZERO_TOLERANCE] = 0.0
    return cap_and_renormalize(w, max_weight)


def capped_tickers(weights, max_weight: float) -> list[str]:
    """Tickers whose weight sits at the cap."""
    return list(weights.index[weights >= max_weight - AT_CAP_TOLERANCE])
