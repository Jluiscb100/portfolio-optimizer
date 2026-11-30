"""Inverse volatility: less weight to the more volatile assets; it ignores correlations."""

import numpy as np
import pandas as pd

from optimizer.constraints import cap_and_renormalize, percent_down, require_feasible
from optimizer.estimators import Inputs
from optimizer.methods.base import Optimizer
from optimizer.methods.solver import capped_tickers


class InverseVolatility(Optimizer):
    name = "Inverse volatility"
    key = "inverse_volatility"
    formula = (
        r"w_i = \frac{1 / \sigma_i}{\sum_j 1 / \sigma_j}, \quad \text{then any } w_i > w_{\max} "
        r"\text{ is set to } w_{\max} \text{ and the rest is rescaled to sum to 1}"
    )

    def weights(self, inputs: Inputs) -> pd.Series:
        require_feasible(len(inputs.mu), inputs.max_weight)
        inverse_vol = 1 / np.sqrt(np.diag(inputs.cov.to_numpy()))
        # Proportional to 1/volatility; assets above the cap are held at the cap and the rest
        # is shared among the others, still in proportion to 1/volatility.
        w = cap_and_renormalize(inverse_vol, inputs.max_weight)
        return pd.Series(w, index=inputs.mu.index)

    def note(self, weights: pd.Series, inputs: Inputs) -> str | None:
        at_cap = capped_tickers(weights, inputs.max_weight)
        if not at_cap or len(at_cap) == len(weights):
            return None
        held = "it is held" if len(at_cap) == 1 else "they are held"
        return (
            f"The {percent_down(inputs.max_weight)} cap binds on {', '.join(at_cap)}: {held} "
            "at the cap and the rest is shared among the other assets in proportion to "
            "1/volatility."
        )
