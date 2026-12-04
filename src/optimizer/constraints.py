"""Constraints shared by every method: long-only, fully invested, per-asset cap."""

import math
from dataclasses import dataclass

import numpy as np

TOLERANCE = 1e-9  # a cap of exactly 1/N is feasible despite floating point


@dataclass
class CapCheck:
    feasible: bool
    min_cap: float  # 1/N, the lowest cap that lets the weights add up to 1
    message: str | None  # plain-English warning when infeasible, else None


class InfeasibleCapError(ValueError):
    """The cap is below 1/N: no long-only portfolio can be fully invested."""


def percent_down(value: float) -> str:
    """Percentage with up to two decimals, rounded down: 0.1428 -> "14.28%", 0.30 -> "30%"."""
    return f"{math.floor(value * 10000 + 1e-6) / 100:.2f}".rstrip("0").rstrip(".") + "%"


def percent_up(value: float) -> str:
    """Percentage with up to two decimals, rounded up: 1/7 -> "14.29%".

    A limit is shown rounded down and what it is compared with rounded up, so a sentence such
    as "needs 14.29%, above the 14.28% cap" is true whatever the decimals.
    """
    return f"{math.ceil(value * 10000 - 1e-6) / 100:.2f}".rstrip("0").rstrip(".") + "%"


def check_cap(n_assets: int, max_weight: float) -> CapCheck:
    """Feasibility of the cap: N assets at the cap must reach 100%."""
    min_cap = 1 / n_assets
    if max_weight * n_assets >= 1 - TOLERANCE:
        return CapCheck(True, min_cap, None)
    assets = "1 asset" if n_assets == 1 else f"{n_assets} assets"
    message = (
        f"A cap of {percent_down(max_weight)} cannot be met with {assets}: "
        f"the weights would add up to {percent_down(max_weight * n_assets)} at most. "
        f"The lowest cap that works is {percent_up(min_cap)} (1 divided by the number of assets)."
    )
    return CapCheck(False, min_cap, message)


DEFAULT_CAP = 0.30  # the cap the app starts with when it is roomy enough for the assets
DEFAULT_CAP_MARGIN = 0.05  # otherwise 1/N plus this much, so the methods still have room


def default_max_weight(n_assets: int) -> float:
    """The cap the app's slider starts at: the larger of 30% and 1/N plus 5 percentage points,
    at most 100%, rounded to a whole percent. Always feasible for that number of assets."""
    cap = min(1.0, max(DEFAULT_CAP, 1 / n_assets + DEFAULT_CAP_MARGIN))
    return round(cap * 100) / 100


def require_feasible(n_assets: int, max_weight: float) -> None:
    check = check_cap(n_assets, max_weight)
    if not check.feasible:
        raise InfeasibleCapError(check.message)


def bounds(n_assets: int, max_weight: float) -> list[tuple[float, float]]:
    """Long-only with the cap: 0 <= w_i <= min(cap, 1)."""
    return [(0.0, min(max_weight, 1.0))] * n_assets


# Fully invested: the weights sum to 1 (scipy constraint dictionary).
FULLY_INVESTED = {
    "type": "eq",
    "fun": lambda w: np.sum(w) - 1,
    "jac": lambda w: np.ones_like(w),
}


def cap_and_renormalize(raw: np.ndarray, max_weight: float) -> np.ndarray:
    """Weights proportional to `raw` that sum to 1, with nothing above the cap.

    Assets above the cap are held at the cap and what is left is shared among the others in
    proportion to `raw`. Sharing can push another asset above the cap, hence the loop (at most
    N rounds). The cap must be feasible.
    """
    raw = np.asarray(raw, dtype=float)
    cap = min(max_weight, 1.0)
    w = raw / raw.sum()
    capped = np.zeros(len(w), dtype=bool)
    while (w > cap).any():
        capped |= w > cap
        w[capped] = cap
        share = raw[~capped]
        if share.sum() == 0:  # only zero weights are left to take the remainder
            share = np.ones_like(share)
        w[~capped] = share / share.sum() * (1 - cap * capped.sum())
    return w
