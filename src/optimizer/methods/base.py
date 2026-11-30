"""The interface every optimization method implements."""

from abc import ABC, abstractmethod

import pandas as pd

from optimizer.estimators import Inputs


class OptimizationError(RuntimeError):
    """A method could not produce valid weights.

    The message is plain English and can be shown on screen. `detail` keeps the technical
    cause (for example the solver's own message) for logs.
    """

    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message)
        self.detail = detail


class Optimizer(ABC):
    name: str  # display name
    key: str  # equal_weight, min_variance, max_sharpe, risk_parity or inverse_volatility
    formula: str  # LaTeX shown in the app

    @abstractmethod
    def weights(self, inputs: Inputs) -> pd.Series:
        """Weights indexed like inputs.mu: they sum to 1 and stay within 0 and the cap."""

    def note(self, weights: pd.Series, inputs: Inputs) -> str | None:
        """Optional remark about these weights, built from computed values."""
        return None
