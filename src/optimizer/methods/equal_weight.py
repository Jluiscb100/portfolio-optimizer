"""Equal weight: the baseline."""

import pandas as pd

from optimizer.constraints import require_feasible
from optimizer.estimators import Inputs
from optimizer.methods.base import Optimizer


class EqualWeight(Optimizer):
    name = "Equal weight"
    key = "equal_weight"
    formula = r"w_i = \frac{1}{N}"

    def weights(self, inputs: Inputs) -> pd.Series:
        n = len(inputs.mu)
        require_feasible(n, inputs.max_weight)
        return pd.Series(1 / n, index=inputs.mu.index)
