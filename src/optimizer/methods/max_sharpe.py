"""Maximum Sharpe: the best expected excess return per unit of risk."""

import numpy as np
import pandas as pd

from optimizer.constraints import require_feasible
from optimizer.estimators import Inputs
from optimizer.methods.base import OptimizationError, Optimizer
from optimizer.methods.solver import solve


def max_return_weights(mu: np.ndarray, max_weight: float) -> np.ndarray:
    """The feasible portfolio with the highest expected return: fill the best assets to the cap."""
    w = np.zeros(len(mu))
    left = 1.0
    for i in np.argsort(-mu):
        w[i] = min(max_weight, left)
        left -= w[i]
    return w


class MaxSharpe(Optimizer):
    name = "Maximum Sharpe"
    key = "max_sharpe"
    formula = (
        r"\max_{w} \; \frac{w^\top \mu - r_f}{\sqrt{w^\top \Sigma w}} \quad \text{s.t.} \quad "
        r"\sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}"
    )

    def weights(self, inputs: Inputs) -> pd.Series:
        n = len(inputs.mu)
        require_feasible(n, inputs.max_weight)
        excess = inputs.mu.to_numpy() - inputs.rf
        cov = inputs.cov.to_numpy()

        # With no portfolio above the risk-free rate the Sharpe ratio is negative everywhere and
        # maximizing it rewards volatility: there is no meaningful answer, so say so.
        best_return = max_return_weights(excess, inputs.max_weight)
        if best_return @ excess <= 0:
            if n == 1:
                reason = "The asset's average return is not above the risk-free rate "
            else:
                reason = (
                    "No portfolio within the cap has an average return above the risk-free rate "
                )
            raise OptimizationError(
                f"{reason}of {inputs.rf:.2%}, so the Sharpe ratio cannot be maximized."
            )

        def negative_sharpe(w):
            return -(w @ excess) / np.sqrt(w @ cov @ w)

        def gradient(w):
            vol = np.sqrt(w @ cov @ w)
            return -(excess / vol - (w @ excess) * (cov @ w) / vol**3)

        # Where the excess return is positive every local maximum is the global one. Two starts
        # (the highest-return portfolio, which is in that region, and equal weights) guard
        # against a poor path; the better result is kept.
        solutions = []
        errors = []
        for start in (best_return, np.full(n, 1 / n)):
            try:
                solutions.append(solve(negative_sharpe, gradient, start, inputs.max_weight))
            except OptimizationError as error:
                errors.append(error)
        if not solutions:
            raise errors[0]
        return pd.Series(min(solutions, key=negative_sharpe), index=inputs.mu.index)

    def note(self, weights: pd.Series, inputs: Inputs) -> str | None:
        return (
            "This method depends on historical average returns, the least reliable input: "
            "a small change in them can move these weights a lot."
        )
