"""Optimization methods. METHODS is the fixed order used across the app."""

from optimizer.methods.base import OptimizationError, Optimizer
from optimizer.methods.equal_weight import EqualWeight
from optimizer.methods.inverse_volatility import InverseVolatility
from optimizer.methods.max_sharpe import MaxSharpe
from optimizer.methods.min_variance import MinVariance
from optimizer.methods.risk_parity import RiskParity

METHODS: list[Optimizer] = [
    EqualWeight(),
    MinVariance(),
    MaxSharpe(),
    RiskParity(),
    InverseVolatility(),
]

__all__ = [
    "METHODS",
    "EqualWeight",
    "InverseVolatility",
    "MaxSharpe",
    "MinVariance",
    "OptimizationError",
    "Optimizer",
    "RiskParity",
]
