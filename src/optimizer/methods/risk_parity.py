"""Risk parity (equal risk contribution): every asset adds the same share of portfolio risk.

Both cases solve the same convex problem, so the answer is unique whatever the signs of the
correlations:

    minimize 0.5 w' Sigma w - lambda * sum(ln w_i)   subject to 0 < w_i <= cap,

with lambda chosen so that the weights sum to 1. At the solution every asset under the cap has
the same risk contribution w_i (Sigma w)_i = lambda, and an asset held at the cap has less.
Without a binding cap that is equal risk contribution for all.
"""

import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize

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
SMALLEST_WEIGHT = 1e-12  # the logarithm needs weights above zero
FTOLS = (1e-14, 1e-12, 1e-10)  # tightest first; looser only if SLSQP cannot reach it
MAX_BRACKET_STEPS = 200
NO_ANSWER = "Risk parity could not be solved for these assets and settings."


def risk_shares(w: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """Share of portfolio variance from each asset: w_i (Sigma w)_i / w' Sigma w."""
    marginal = cov @ w
    return w * marginal / (w @ marginal)


def equal_contribution_weights(cov: np.ndarray) -> np.ndarray:
    """The long-only portfolio whose assets all contribute the same risk, ignoring the cap.

    Minimizes 0.5 y' Sigma y - sum(ln y_i) over y > 0. At the minimum y_i (Sigma y)_i = 1 for
    every asset, so w = y / sum(y) has equal risk contributions. The minimum exists and is
    unique for any positive-definite covariance. Solved with damped Newton steps: the step is
    divided by 1 + its Newton decrement, which keeps y positive and always converges for a
    function of this kind (quadratic plus logarithmic barrier).
    """
    scaled = cov / np.mean(np.diag(cov))
    y = 1 / np.sqrt(np.diag(scaled))  # exact when the assets are uncorrelated
    for _ in range(NEWTON_MAX_ITERATIONS):
        gradient = scaled @ y - 1 / y
        try:
            step = np.linalg.solve(scaled + np.diag(1 / y**2), -gradient)
        except np.linalg.LinAlgError:
            break
        decrement = np.sqrt(-gradient @ step)
        if not np.isfinite(decrement):
            break
        if decrement < NEWTON_TOLERANCE:
            return y / y.sum()
        y = y + step / (1 + decrement)
    raise OptimizationError(NO_ANSWER, detail="Newton iteration did not converge")


def capped_contribution_weights(cov: np.ndarray, cap: float, free: np.ndarray) -> np.ndarray:
    """The same problem with weights limited to the cap; `free` is the answer without the cap.

    For a given lambda the bounded problem is convex and scipy SLSQP solves it; a larger lambda
    gives larger weights, so lambda is found by bisection (Brent) on "the weights sum to 1".
    """
    n = len(cov)
    if n * cap <= 1 + TOLERANCE:  # the cap is 1/N: every asset is at the cap
        return np.full(n, 1 / n)
    scaled = cov / np.mean(np.diag(cov))
    box = [(SMALLEST_WEIGHT, cap)] * n
    start = np.minimum(free, cap)

    def weights_for(budget):
        for ftol in FTOLS:
            result = minimize(
                lambda w: (0.5 * w @ scaled @ w) / budget - np.log(w).sum(),
                start,
                jac=lambda w: scaled @ w / budget - 1 / w,
                method="SLSQP",
                bounds=box,
                options={"ftol": ftol, "maxiter": 1000},
            )
            if result.success and np.all(np.isfinite(result.x)):
                return np.clip(result.x, SMALLEST_WEIGHT, cap)
        raise OptimizationError(NO_ANSWER, detail=f"SLSQP: {result.message}")

    def left_over(budget):
        return weights_for(budget).sum() - 1

    low = high = np.mean(free * (scaled @ free))  # lambda of the answer without the cap
    for _ in range(MAX_BRACKET_STEPS):
        if left_over(low) <= 0 <= left_over(high):
            break
        low, high = low / 2, high * 2
    else:
        raise OptimizationError(NO_ANSWER, detail="no lambda bracket for the budget")
    budget = brentq(left_over, low, high, xtol=1e-300, rtol=1e-14)
    return cap_and_renormalize(weights_for(budget), cap)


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
