"""Returns, expected returns and covariance from prices; builds the Inputs every method takes."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS = 252
MIN_RETURNS = 60  # about three months of daily returns
MIN_RETURNS_PER_ASSET = 2  # and at least twice as many returns as assets
# Days from the first to the last daily return. One year of dates gives 359 to 365 (stocks
# lose a few days to weekends and holidays at each end, assets that trade every day give
# 364 or 365); eleven months gives 336 at most. 350 sits between the two on any calendar.
SHORT_PERIOD_DAYS = 350
SHORT_PERIOD_NOTE = "Short period: results are less reliable."
MIN_VOLATILITY = 1e-5  # annualized (0.001%); below it an asset or a portfolio has no risk


@dataclass
class Inputs:
    mu: pd.Series  # annualized expected returns
    cov: pd.DataFrame  # annualized covariance
    rf: float  # risk-free rate
    max_weight: float  # per-asset cap


class InputError(ValueError):
    """The prices cannot be turned into usable inputs. The message is plain English."""


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Daily simple returns, P_t / P_{t-1} - 1. The first date has no return and is left out."""
    return (prices / prices.shift(1) - 1).iloc[1:]


def expected_returns(returns: pd.DataFrame) -> pd.Series:
    """Historical mean of the daily returns, annualized x 252."""
    return returns.mean() * TRADING_DAYS


def sample_covariance(returns: pd.DataFrame) -> pd.DataFrame:
    """Sample covariance of the daily returns (divisor n - 1), annualized x 252."""
    return returns.cov(ddof=1) * TRADING_DAYS


def ledoit_wolf_covariance(returns: pd.DataFrame) -> pd.DataFrame:
    """Ledoit-Wolf shrinkage towards a scaled identity (scikit-learn), annualized x 252.

    scikit-learn shrinks the covariance with divisor n, not n - 1. It is imported here, not at
    the top of the module, because loading it takes a noticeable part of a second and only
    this option needs it.
    """
    from sklearn.covariance import LedoitWolf

    cov = LedoitWolf().fit(returns.to_numpy()).covariance_ * TRADING_DAYS
    return pd.DataFrame(cov, index=returns.columns, columns=returns.columns)


COVARIANCE_ESTIMATORS = {"sample": sample_covariance, "ledoit_wolf": ledoit_wolf_covariance}


def check_returns(returns: pd.DataFrame) -> None:
    """Raise InputError when the returns cannot support the methods.

    Too few returns: with no more returns than assets the sample covariance is singular, and
    close to that it is mostly noise. Zero volatility: inverse volatility, risk parity,
    correlation and Sharpe all divide by it.
    """
    count, n_assets = returns.shape
    needed = max(MIN_RETURNS, MIN_RETURNS_PER_ASSET * n_assets)
    if count < needed:
        raise InputError(
            f"This period has {count} daily return{'' if count == 1 else 's'}, and at least "
            f"{needed} daily returns are needed for {n_assets} "
            f"asset{'' if n_assets == 1 else 's'}. Choose a longer period."
        )
    volatility = returns.std(ddof=1) * np.sqrt(TRADING_DAYS)
    flat = list(returns.columns[volatility < MIN_VOLATILITY])
    if flat:
        raise InputError(
            f"No day-to-day price variation for {', '.join(flat)} in this period: an asset "
            "with zero volatility cannot be used. Remove it or choose another period."
        )


def short_period_note(returns: pd.DataFrame) -> str | None:
    """The warning to show when the period is under one year, else None.

    The period is measured on the dates of the daily returns (first to last), not on how
    many there are, so it means the same for stocks and for assets that trade every day.
    """
    days = (returns.index[-1] - returns.index[0]).days if len(returns) else 0
    return SHORT_PERIOD_NOTE if days < SHORT_PERIOD_DAYS else None


def build_inputs(
    prices: pd.DataFrame, rf: float, max_weight: float, covariance: str = "sample"
) -> Inputs:
    """Inputs from adjusted closes. `covariance` is "sample" or "ledoit_wolf".

    Raises InputError when the period is too short or an asset has zero volatility.
    """
    returns = daily_returns(prices)
    check_returns(returns)
    return Inputs(
        mu=expected_returns(returns),
        cov=COVARIANCE_ESTIMATORS[covariance](returns),
        rf=rf,
        max_weight=max_weight,
    )


def asset_statistics(returns: pd.DataFrame, rf: float) -> pd.DataFrame:
    """Per-asset statistics for the Data tab, one row per asset.

    mean and std are annualized (x 252 and x sqrt(252)); min and max are the worst and best
    single day; cv = std / mean; sharpe = (mean - rf) / std.
    """
    mean = returns.mean() * TRADING_DAYS
    std = returns.std(ddof=1) * np.sqrt(TRADING_DAYS)
    return pd.DataFrame(
        {
            "mean": mean,
            "std": std,
            "min": returns.min(),
            "max": returns.max(),
            "cv": std / mean,
            "sharpe": (mean - rf) / std,
        }
    )
