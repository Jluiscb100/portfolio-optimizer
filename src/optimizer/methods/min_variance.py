"""Minimum variance: the lowest-risk portfolio; it ignores expected returns."""

import numpy as np
import pandas as pd

from optimizer.constraints import require_feasible
from optimizer.estimators import Inputs
from optimizer.methods.base import Optimizer
from optimizer.methods.solver import solve


class MinVariance(Optimizer):
    name = "Minimum variance"
    key = "min_variance"
    formula = (
        r"\min_{w} \; w^\top \Sigma w \quad \text{s.t.} \quad "
        r"\sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}"
    )

    def weights(self, inputs: Inputs) -> pd.Series:
        n = len(inputs.mu)
        require_feasible(n, inputs.max_weight)
        cov = inputs.cov.to_numpy()
        # Divided by the average variance so the objective is near 1 whatever the units.
        scale = np.trace(cov) / n
        w = solve(
            objective=lambda w: w @ cov @ w / scale,
            gradient=lambda w: 2 * cov @ w / scale,
            start=np.full(n, 1 / n),
            max_weight=inputs.max_weight,
        )
        return pd.Series(w, index=inputs.mu.index)
