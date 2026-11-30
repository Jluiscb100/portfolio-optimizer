"""Risk parity (equal risk contribution): every asset adds the same share of portfolio risk.

For a level lambda, take the weights that

    minimize 0.5 w' Sigma w - lambda * sum(ln w_i)   subject to 0 < w_i <= cap,

and choose lambda so that the weights sum to 1. For a given lambda this problem is convex and
has one solution. In it every asset under the cap has the same risk contribution
w_i (Sigma w)_i = lambda, and an asset held at the cap has less.

What is established about the answer:
- Without the cap it is the equal-risk-contribution portfolio, which exists and is unique for
  any positive-definite covariance. If that portfolio respects the cap, it is what is returned.
- With a binding cap and no negative covariance, the sum of the weights grows with lambda, so
  there is exactly one lambda and one answer.
- With a binding cap and negative covariances the sum does not always grow with lambda, so
  uniqueness is not proven. What is returned still has the property above (equal contributions
  under the cap, less at the cap); no input with several such answers under a binding cap is
  known.
"""

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from optimizer.constraints import (
    TOLERANCE,
    cap_and_renormalize,
    percent_down,
    percent_up,
    require_feasible,
)
from optimizer.estimators import Inputs
from optimizer.methods.base import OptimizationError, Optimizer

NEWTON_TOLERANCE = 1e-10
NEWTON_MAX_ITERATIONS = 500
MAX_HALVINGS = 60
MAX_BRACKET_STEPS = 200
NO_ANSWER = "Risk parity could not be solved for these assets and settings."


def risk_shares(w: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """Share of portfolio variance from each asset: w_i (Sigma w)_i / w' Sigma w."""
    marginal = cov @ w
    return w * marginal / (w @ marginal)


def bounded_minimum(matrix: np.ndarray, cap: float, start: np.ndarray) -> np.ndarray:
    """Minimize f(w) = 0.5 w' M w - sum(ln w_i) over 0 < w_i <= cap, starting from `start`.

    Projected Newton: a Newton step on the assets that can still move (an asset at the cap
    whose gradient says "more" stays at the cap), anything that lands above the cap is put
    back on it, and the step is halved until f goes down enough. Convergence from any start
    is not proven for this version (the textbook proof moves assets within a small band of
    the cap, this one only assets exactly at it); in practice it converged on every input
    tried except covariances that are singular to within about one part in a million, where
    it stops at the iteration limit and raises. At the minimum w_i (M w)_i = 1 for every asset under
    the cap and at most 1 for an asset at the cap.
    """

    def value(w):
        return 0.5 * w @ matrix @ w - np.log(w).sum()

    w = start.copy()
    for _ in range(NEWTON_MAX_ITERATIONS):
        gradient = matrix @ w - 1 / w
        moving = (w < cap) | (gradient > 0)
        hessian = matrix[np.ix_(moving, moving)] + np.diag(1 / w[moving] ** 2)
        step = np.zeros(len(w))
        try:
            step[moving] = np.linalg.solve(hessian, -gradient[moving])
        except np.linalg.LinAlgError:
            break
        decrease = -gradient @ step  # the squared Newton decrement
        if not np.isfinite(decrease):
            break
        if decrease < NEWTON_TOLERANCE**2:
            return w
        current = value(w)
        rounding = 1e-12 * (1 + abs(current))  # differences below this are not measurable
        for halvings in range(MAX_HALVINGS):
            size = 0.5**halvings
            trial = np.minimum(w + size * step, cap)
            if trial.min() > 0 and value(trial) <= current - 1e-4 * size * decrease + rounding:
                break
        else:
            break
        w = trial
    raise OptimizationError(NO_ANSWER, detail="Newton iteration did not converge")


def equal_contribution_weights(cov: np.ndarray) -> np.ndarray:
    """The long-only portfolio whose assets all contribute the same risk, ignoring the cap.

    Without a cap the level lambda only rescales the solution, so any level will do: solve at
    lambda = 1, where y_i (Sigma y)_i = 1 for every asset, and normalize.
    """
    scaled = cov / np.mean(np.diag(cov))
    y = bounded_minimum(scaled, np.inf, 1 / np.sqrt(np.diag(scaled)))
    return y / y.sum()


def capped_contribution_weights(cov: np.ndarray, cap: float, free: np.ndarray) -> np.ndarray:
    """The weights when the cap binds; `free` is the answer without the cap.

    Each level lambda gives one set of weights (`bounded_minimum`); the level at which they sum
    to 1 is found with Brent's root search, each solve starting from the previous one.
    """
    n = len(cov)
    if n * cap <= 1 + TOLERANCE:  # the cap is 1/N: every asset is at the cap
        return np.full(n, 1 / n)
    scaled = cov / np.mean(np.diag(cov))
    w = np.minimum(free, cap)

    def left_over(level):
        nonlocal w
        w = bounded_minimum(scaled / level, cap, w)
        return w.sum() - 1

    # Walk the level up or down from the level of the answer without the cap, by factors of
    # two, until the sum of the weights crosses 1; the root is between the last two levels.
    level = np.mean(free * (scaled @ free))
    upwards = left_over(level) < 0
    for _ in range(MAX_BRACKET_STEPS):
        following = level * 2 if upwards else level / 2
        if (left_over(following) >= 0) == upwards:
            break
        level = following
    else:
        raise OptimizationError(NO_ANSWER, detail="no bracket for the level lambda")
    low, high = sorted([level, following])
    left_over(brentq(left_over, low, high, xtol=1e-300, rtol=1e-14))
    return cap_and_renormalize(w, cap)


def share_text(share: float) -> str:
    """A risk share as a percentage with one decimal, never "-0.0%"."""
    return f"{round(share, 3) + 0.0:.1%}"


class RiskParity(Optimizer):
    name = "Risk parity"
    key = "risk_parity"
    formula = (
        r"\min_{w} \; \tfrac{1}{2} w^\top \Sigma w - \lambda \sum_i \ln w_i \quad \text{s.t.} "
        r"\quad 0 < w_i \le w_{\max}, \quad \lambda \text{ such that } \sum_i w_i = 1 "
        r"\quad \Rightarrow \quad w_i (\Sigma w)_i = \lambda \text{ for every asset under the cap}"
    )

    def weights(self, inputs: Inputs) -> pd.Series:
        cap = inputs.max_weight
        require_feasible(len(inputs.mu), cap)
        cov = inputs.cov.to_numpy()
        free = equal_contribution_weights(cov)
        if free.max() <= cap + TOLERANCE:
            w = cap_and_renormalize(free, cap)
        else:
            w = capped_contribution_weights(cov, min(cap, 1.0), free)
        return pd.Series(w, index=inputs.mu.index)

    def note(self, weights: pd.Series, inputs: Inputs) -> str | None:
        n = len(weights)
        cap = inputs.max_weight
        cov = inputs.cov.to_numpy()
        free = equal_contribution_weights(cov)
        if free.max() <= cap + TOLERANCE:
            return None
        shares = risk_shares(weights.to_numpy(), cov)
        gap = np.abs(shares - 1 / n).max() * 100
        text = (
            f"Equal risk contributions would need {percent_up(free.max())} in "
            f"{weights.index[free.argmax()]}, above the {percent_down(cap)} cap, so they cannot "
            f"be equal: they range from {share_text(shares.min())} to "
            f"{share_text(shares.max())} instead of {1 / n:.1%} each "
            f"(largest gap {gap:.1f} percentage points)."
        )
        if round(shares.min(), 3) < 0:
            text += " A negative contribution means that asset lowers the portfolio's risk."
        return text
