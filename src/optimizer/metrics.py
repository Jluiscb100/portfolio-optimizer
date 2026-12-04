"""Portfolio metrics, and the entry point that runs the five methods."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from optimizer.constraints import require_feasible
from optimizer.estimators import MIN_VOLATILITY, Inputs, daily_returns
from optimizer.methods import METHODS, OptimizationError

VALIDITY_TOLERANCE = 1e-8  # on the sum of the weights and on the bounds
INVALID_WEIGHTS = (
    "This method returned weights that do not add up to 100% within the allowed limits, so "
    "they are not shown."
)
UNDEFINED_RESULT = (
    "This method has no valid result for these assets: one of its numbers came out undefined "
    "(for example, a division by a volatility of zero)."
)


@dataclass
class PortfolioResult:
    key: str
    weights: pd.Series
    expected_return: float
    volatility: float
    sharpe: float
    effective_n: float
    max_weight: float
    top3_weight: float
    risk_contribution: pd.Series  # shares that sum to 1
    note: str | None  # e.g., ERC deviation when a cap binds


@dataclass
class RunResult:
    results: list[PortfolioResult]  # in the order of METHODS; only the methods that solved
    failures: dict[str, str]  # method key -> plain-English reason it has no result


def aligned(weights: pd.Series, index: pd.Index) -> pd.Series:
    """The weights in the order of `index`, matched by label; the labels must be the same."""
    if len(weights) != len(index) or set(weights.index) != set(index):
        raise ValueError("The weights and the inputs must cover the same assets.")
    return weights.reindex(index)


def risk_contribution(weights: pd.Series, cov: pd.DataFrame) -> pd.Series:
    """Share of portfolio variance from each asset, w_i (Sigma w)_i / w' Sigma w. Sums to 1.

    The weights are matched to the covariance by label; the result is in the covariance order.
    """
    w = aligned(weights, cov.index).to_numpy()
    contribution = w * (cov.to_numpy() @ w)
    return pd.Series(contribution / contribution.sum(), index=cov.index)


def correlation(cov: pd.DataFrame) -> pd.DataFrame:
    """Correlation matrix from the covariance: Sigma_ij / (sigma_i sigma_j)."""
    vol = np.sqrt(np.diag(cov.to_numpy()))
    return cov / np.outer(vol, vol)


def portfolio_result(
    key: str, weights: pd.Series, inputs: Inputs, note: str | None = None
) -> PortfolioResult:
    """Every metric for one set of weights, from the same mu and cov.

    The weights are matched to the inputs by label (ValueError if the assets differ) and are
    returned in the order of inputs.mu. Every result is checked here, whoever asks for it:
    OptimizationError if the weights are not a portfolio (finite, summing to 1, within 0 and
    the cap) or if a metric is undefined (portfolio volatility below MIN_VOLATILITY, or any
    number that is not finite). So a PortfolioResult never holds NaN or inf.

    Meant for named portfolios (a method, the target-risk portfolio). Lines and clouds of
    many portfolios compute their volatility and return directly, see frontier.py.
    """
    weights = aligned(weights, inputs.mu.index)
    w = weights.to_numpy()
    cap = min(inputs.max_weight, 1.0)
    if not (
        np.isfinite(w).all()
        and abs(w.sum() - 1) <= VALIDITY_TOLERANCE
        and w.min() >= -VALIDITY_TOLERANCE
        and w.max() <= cap + VALIDITY_TOLERANCE
    ):
        raise OptimizationError(INVALID_WEIGHTS)
    expected_return = float(w @ inputs.mu.to_numpy())
    volatility = float(np.sqrt(w @ inputs.cov.to_numpy() @ w))
    if not (np.isfinite(expected_return) and volatility >= MIN_VOLATILITY):
        raise OptimizationError(UNDEFINED_RESULT)
    result = PortfolioResult(
        key=key,
        weights=weights,
        expected_return=expected_return,
        volatility=volatility,
        sharpe=(expected_return - inputs.rf) / volatility,
        effective_n=float(1 / np.sum(w**2)),
        max_weight=float(w.max()),
        top3_weight=float(np.sort(w)[-3:].sum()),
        risk_contribution=risk_contribution(weights, inputs.cov),
        note=note,
    )
    if not (np.isfinite(result.sharpe) and np.isfinite(result.risk_contribution).all()):
        raise OptimizationError(UNDEFINED_RESULT)
    return result


def run_all(inputs: Inputs) -> RunResult:
    """Run the five methods in the fixed order.

    Raises InfeasibleCapError when the cap is below 1/N (check it first with
    constraints.check_cap). A method that cannot be solved, or whose result is not a valid
    portfolio (see portfolio_result), is left out of `results` and its plain-English reason is
    in `failures`; the other methods are still returned.
    """
    require_feasible(len(inputs.mu), inputs.max_weight)
    results = []
    failures = {}
    for method in METHODS:
        try:
            result = portfolio_result(method.key, method.weights(inputs), inputs)
            result.note = method.note(result.weights, inputs)
        except OptimizationError as error:
            failures[method.key] = str(error)
            continue
        results.append(result)
    return RunResult(results, failures)


def historical_var_cvar(
    returns: pd.DataFrame, weights: pd.Series, level: float = 0.95
) -> tuple[float, float]:
    """One-day historical VaR and CVaR of the portfolio, as positive losses.

    The portfolio's daily return is the weighted sum of the assets' simple returns (weights
    held constant every day). VaR is minus the (1 - level) quantile of that series; CVaR is
    minus the mean of the days at or below that quantile.
    """
    portfolio = portfolio_returns(returns, weights).to_numpy()
    cutoff = np.quantile(portfolio, 1 - level)
    return float(-cutoff), float(-portfolio[portfolio <= cutoff].mean())


def portfolio_returns(returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """The portfolio's daily simple return on each date of `returns`: sum_i w_i r_{i,t}.

    The weights are the same every day, so the portfolio is rebalanced daily back to them.
    They are matched to the columns by label; columns without a weight are ignored.
    """
    return pd.Series(returns[weights.index].to_numpy() @ weights.to_numpy(), index=returns.index)


def growth_of_one(prices: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """What 1 USD invested on the first price date is worth on each price date, rebalanced
    daily to the same weights: 1.0 on the first date, then the cumulative product of
    1 + the portfolio's daily return. The ending value is the last element.
    """
    growth = (1 + portfolio_returns(daily_returns(prices), weights)).cumprod()
    return pd.concat([pd.Series([1.0], index=prices.index[:1]), growth])


def growth_of_cash(prices: pd.DataFrame, rf: float, periods_per_year: int) -> pd.Series:
    """What 1 USD held as cash is worth on each price date: it earns rf / periods_per_year on
    every daily return of the prices, so 1.0 on the first date and (1 + rf / P) ** t after t
    daily returns. The basis of the average return and the Sharpe ratio: pass
    `Inputs.periods_per_year`, and cash averages exactly rf a year. The rate is the one given,
    held over the whole period (not what cash actually paid then).
    """
    steps = np.arange(len(prices))
    return pd.Series((1 + rf / periods_per_year) ** steps, index=prices.index)


def growth_per_year(growth: pd.Series, periods_per_year: int) -> float:
    """The compound growth per year (CAGR) of a value series such as growth_of_one:
    (W_T / W_0) ** (periods_per_year / T) - 1, with T the number of daily returns (one fewer
    than the values). On the same basis as the average return: pass `Inputs.periods_per_year`
    (252, or 365 when every asset is crypto), so a year is that many daily returns.
    """
    periods = len(growth) - 1
    return float(growth.iloc[-1] / growth.iloc[0]) ** (periods_per_year / periods) - 1


@dataclass
class Drawdown:
    depth: float  # the largest fall from a peak, as a positive fraction (0.25 is 25%); 0.0 if none
    peak_date: pd.Timestamp | None  # the last date at the peak before the fall; None if none
    trough_date: pd.Timestamp | None  # the lowest point of that fall; None if none
    recovery_date: pd.Timestamp | None  # the first date back at or above the peak
    recovered: bool  # False: the period ends before the peak is reached again
    duration_days: int | None  # price dates from peak to recovery; None if not recovered
    duration_calendar_days: int | None  # calendar days from peak to recovery; None likewise


NO_DRAWDOWN = Drawdown(0.0, None, None, None, True, 0, 0)


def max_drawdown(growth: pd.Series) -> Drawdown:
    """The maximum drawdown of a value series (such as growth_of_one) and its duration.

    Drawdown on each date: 1 - W_t / max(W_s, s <= t). The maximum is the deepest one. Ties:
    the earliest trough of that depth; its peak is the last date at the peak value before the
    trough (the fall starts there). Recovery is the first date after the trough with a value at
    or above the peak. The duration runs from the peak to the recovery, counted in price dates
    and in calendar days; when the period ends first, recovered is False and both are None. A
    series that never falls below an earlier value gives NO_DRAWDOWN.
    """
    w = growth.to_numpy()
    peaks = np.maximum.accumulate(w)
    falls = 1 - w / peaks
    trough = int(np.argmax(falls))
    if falls[trough] <= 0:
        return NO_DRAWDOWN
    peak = int(np.flatnonzero(w[: trough + 1] == peaks[trough])[-1])
    back = np.flatnonzero(w[trough + 1 :] >= w[peak])
    dates = growth.index
    if len(back) == 0:
        return Drawdown(float(falls[trough]), dates[peak], dates[trough], None, False, None, None)
    recovery = trough + 1 + int(back[0])
    return Drawdown(
        depth=float(falls[trough]),
        peak_date=dates[peak],
        trough_date=dates[trough],
        recovery_date=dates[recovery],
        recovered=True,
        duration_days=recovery - peak,
        duration_calendar_days=(dates[recovery] - dates[peak]).days,
    )
