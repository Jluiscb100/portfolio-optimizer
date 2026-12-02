"""Returns, expected returns and covariance from prices; builds the Inputs every method takes."""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

# Periods per year for annualizing daily figures. These two numbers and the rule that picks
# one (`annualization_factor`) live here and nowhere else.
TRADING_DAYS = 252  # the usual count of stock trading days in a year
CALENDAR_DAYS = 365  # for assets that trade every day
CRYPTO = "cryptocurrency"  # the asset type, as PriceData.asset_types spells it
MIN_RETURNS = 60  # about three months of daily returns
MIN_RETURNS_PER_ASSET = 2  # and at least twice as many returns as assets
# Days from the first to the last daily return. One year of dates gives 359 to 365 (stocks
# lose a few days to weekends and holidays at each end, assets that trade every day give
# 364 or 365); eleven months gives 336 at most. 350 sits between the two on any calendar.
SHORT_PERIOD_DAYS = 350
SHORT_PERIOD_NOTE = "Short period: results are less reliable."
# Annualized (0.001%); below it an asset or a portfolio has no risk. In daily terms that is
# 6.3e-7 with 252 periods a year and 5.2e-7 with 365.
MIN_VOLATILITY = 1e-5
# How the annualization is said on screen, by factor; the number is filled in from the factor.
ANNUALIZATION_NOTES = {
    TRADING_DAYS: "Returns are daily simple returns, annualized with {periods} trading days.",
    CALENDAR_DAYS: (
        "Returns are daily simple returns, annualized with {periods} days, because every "
        "asset here is a cryptocurrency, which trades every day."
    ),
}


@dataclass
class Inputs:
    mu: pd.Series  # annualized expected returns
    cov: pd.DataFrame  # annualized covariance
    rf: float  # risk-free rate
    max_weight: float  # per-asset cap
    periods_per_year: int = TRADING_DAYS  # what mu and cov were annualized with


class InputError(ValueError):
    """The prices cannot be turned into usable inputs. The message is plain English."""


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Daily simple returns, P_t / P_{t-1} - 1. The first date has no return and is left out."""
    return (prices / prices.shift(1) - 1).iloc[1:]


def annualization_factor(asset_types: Mapping[str, str] | None) -> int:
    """Periods per year for a selection, from the type of each of its assets.

    CALENDAR_DAYS (365) only when there is at least one asset and every one is a
    cryptocurrency: such a selection has a price, and so a return, on every calendar day.
    TRADING_DAYS (252) otherwise: stocks and ETFs, any mix (the data layer measures crypto on
    stock trading days there), an unknown type, an empty map or None.
    """
    types = list((asset_types or {}).values())
    return CALENDAR_DAYS if types and all(t == CRYPTO for t in types) else TRADING_DAYS


def annualization_note(periods_per_year: int) -> str:
    """One line for the screen on how the figures were annualized; pass
    `Inputs.periods_per_year`."""
    return ANNUALIZATION_NOTES[periods_per_year].format(periods=periods_per_year)


def expected_returns(returns: pd.DataFrame, periods_per_year: int = TRADING_DAYS) -> pd.Series:
    """Historical mean of the daily returns, annualized x periods_per_year."""
    return returns.mean() * periods_per_year


def sample_covariance(returns: pd.DataFrame, periods_per_year: int = TRADING_DAYS) -> pd.DataFrame:
    """Sample covariance of the daily returns (divisor n - 1), annualized x periods_per_year."""
    return returns.cov(ddof=1) * periods_per_year


def ledoit_wolf_covariance(
    returns: pd.DataFrame, periods_per_year: int = TRADING_DAYS
) -> pd.DataFrame:
    """Ledoit-Wolf shrinkage towards a scaled identity (scikit-learn), annualized
    x periods_per_year.

    scikit-learn shrinks the covariance with divisor n, not n - 1. It is imported here, not at
    the top of the module, because loading it takes a noticeable part of a second and only
    this option needs it.
    """
    from sklearn.covariance import LedoitWolf

    cov = LedoitWolf().fit(returns.to_numpy()).covariance_ * periods_per_year
    return pd.DataFrame(cov, index=returns.columns, columns=returns.columns)


COVARIANCE_ESTIMATORS = {"sample": sample_covariance, "ledoit_wolf": ledoit_wolf_covariance}


def check_returns(returns: pd.DataFrame, periods_per_year: int = TRADING_DAYS) -> None:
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
    volatility = returns.std(ddof=1) * np.sqrt(periods_per_year)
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
    prices: pd.DataFrame,
    rf: float,
    max_weight: float,
    covariance: str = "sample",
    asset_types: Mapping[str, str] | None = None,
) -> Inputs:
    """Inputs from adjusted closes. `covariance` is "sample" or "ledoit_wolf".

    `asset_types` is `PriceData.asset_types` for these prices (ticker -> type). It decides the
    periods per year once, here (`annualization_factor`); that factor annualizes mu and cov
    and is kept in `Inputs.periods_per_year`, so everything computed from the inputs uses the
    same one. The types must describe the columns of `prices`: 365 is used only when every
    column has a type and every type given is "cryptocurrency". Without `asset_types`, when a
    column has no type, or when any type given is something else (also for a ticker that is
    not a column), it is 252.

    Raises InputError when the period is too short or an asset has zero volatility.
    """
    described = asset_types is not None and set(prices.columns) <= set(asset_types)
    periods_per_year = annualization_factor(asset_types) if described else TRADING_DAYS
    returns = daily_returns(prices)
    check_returns(returns, periods_per_year)
    return Inputs(
        mu=expected_returns(returns, periods_per_year),
        cov=COVARIANCE_ESTIMATORS[covariance](returns, periods_per_year),
        rf=rf,
        max_weight=max_weight,
        periods_per_year=periods_per_year,
    )


def asset_statistics(returns: pd.DataFrame, rf: float, periods_per_year: int) -> pd.DataFrame:
    """Per-asset statistics for the Data tab, one row per asset.

    mean and std are annualized (x periods_per_year and its square root); pass
    `Inputs.periods_per_year`, which is why it has no default. std is always the sample
    standard deviation (divisor n - 1), whatever covariance estimator the inputs use. min and
    max are the worst and best single day, never annualized. cv = std / mean, and NaN (not
    available) when the mean is zero or negative, where the ratio means nothing.
    sharpe = (mean - rf) / std.
    """
    mean = returns.mean() * periods_per_year
    std = returns.std(ddof=1) * np.sqrt(periods_per_year)
    return pd.DataFrame(
        {
            "mean": mean,
            "std": std,
            "min": returns.min(),
            "max": returns.max(),
            "cv": (std / mean).where(mean > 0),
            "sharpe": (mean - rf) / std,
        }
    )
