"""Cached calls into the optimizer package, keyed on their inputs.

Every cache has a maximum number of entries (`max_entries`; the entry used longest ago goes
first), because a page address makes any combination of inputs scriptable and the app runs in
about 1 GB of memory on Streamlit Community Cloud. The numbers come from the measured size of
one stored entry, for the example (10 assets, 5 years) and for the largest selection the app
takes (30 assets since 1980): prices 0.1 to 3 MB, the cloud 0.5 to 1.3 MB, everything else
under 15 kB. At their limits the caches hold about 200 MB in that worst case and about 30 MB
for selections like the example. An entry that is dropped is computed again when asked for.

Only the two caches of downloaded prices have a time limit, so a visitor gets fresh prices
within the hour. The saved files do not change while the app runs, and a result is keyed on
the prices it was computed from, so neither can go stale.
"""

import inspect
from datetime import date

import pandas as pd
import streamlit as st

from optimizer.data import PriceData, get_prices, saved_prices, saved_risk_free
from optimizer.estimators import build_inputs, daily_returns, short_period_note
from optimizer.frontier import (
    CapitalMarketLine,
    Cloud,
    Frontier,
    TargetRisk,
    capital_market_line,
    efficient_frontier,
    random_cloud,
    target_risk_portfolio,
)
from optimizer.metrics import historical_var_cvar, run_all
from optimizer.narrative import one_sentence_answer


class NotFromYahoo(Exception):
    """Carries a result that must not be kept for long: empty, from the saved data, or a
    partial answer (Yahoo sent no prices for a symbol it knows), so trying again soon can
    bring the whole selection."""

    def __init__(self, data: PriceData):
        self.data = data


@st.cache_data(ttl="2m", max_entries=16, show_spinner="Getting prices...")
def recent_prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    """Every download, kept two minutes so reruns while Yahoo is down do not wait on it."""
    return get_prices(list(tickers), start, end)


@st.cache_data(ttl="1h", max_entries=32, show_spinner=False)
def yahoo_prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    """Only a usable and whole Yahoo result is kept for an hour (an exception is never
    cached)."""
    data = recent_prices(tickers, start, end)
    if data.prices.empty or data.source != "yahoo" or data.unanswered:
        raise NotFromYahoo(data)
    return data


def prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    try:
        return yahoo_prices(tickers, start, end)
    except NotFromYahoo as fallback:
        return fallback.data


# The example in each quick period; more entries only for the same tickers in another order.
@st.cache_data(max_entries=8, show_spinner=False)
def saved_example(tickers: tuple[str, ...], years: int) -> PriceData:
    """The ready-made example from the saved prices, with no network call (the package's)."""
    return saved_prices(list(tickers), years)


@st.cache_data(max_entries=1, show_spinner=False)
def risk_free():
    """The slider's default for every selection: the saved T-bill rate, with no network call,
    so the default never changes with the selection."""
    return saved_risk_free()


TypesKey = tuple[tuple[str, str], ...]


def types_key(asset_types: dict[str, str]) -> TypesKey:
    """`PriceData.asset_types` in a hashable form, part of the cache keys below: the types
    decide the annualization (365 days for crypto only, else 252)."""
    return tuple(sorted(asset_types.items()))


def inputs_for(
    price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str, types: TypesKey
):
    """The one place the app builds inputs, so the table and the sentence cannot differ."""
    return build_inputs(price_frame, rf, max_weight, covariance, asset_types=dict(types))


@st.cache_data(max_entries=500, show_spinner="Building the portfolios...")
def results(
    price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str, types: TypesKey
):
    """(RunResult, short-period note, {method key: (VaR, CVaR)}). Raises InputError; call
    check_cap first."""
    inputs = inputs_for(price_frame, rf, max_weight, covariance, types)
    run = run_all(inputs)
    returns = daily_returns(price_frame)
    tail = {r.key: historical_var_cvar(returns, r.weights, level=0.95) for r in run.results}
    return run, short_period_note(returns), tail


# The answer follows the method selection once the package's one_sentence_answer takes
# `selected`; until then it covers all five. Checked on the function itself, so nothing needs
# flipping by hand.
ANSWER_FOLLOWS_SELECTION = "selected" in inspect.signature(one_sentence_answer).parameters


@st.cache_data(max_entries=1000, show_spinner=False)
def answer(
    price_frame: pd.DataFrame,
    rf: float,
    max_weight: float,
    covariance: str,
    types: TypesKey,
    selected: tuple[str, ...],
) -> str:
    """The answer (two to five sentences), the one place it is built; the selection is part of
    the key."""
    run = results(price_frame, rf, max_weight, covariance, types)[0]
    inputs = inputs_for(price_frame, rf, max_weight, covariance, types)
    if ANSWER_FOLLOWS_SELECTION:
        return one_sentence_answer(run, inputs, selected=list(selected), prices=price_frame)
    return one_sentence_answer(run, inputs)


@st.cache_data(max_entries=500, show_spinner=False)
def frontier(
    price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str, types: TypesKey
) -> Frontier:
    """The efficient frontier and the method points, from the same run and inputs as the
    table. Raises OptimizationError (never cached) when minimum variance has no answer."""
    run = results(price_frame, rf, max_weight, covariance, types)[0]
    inputs = inputs_for(price_frame, rf, max_weight, covariance, types)
    return efficient_frontier(inputs, run)


@st.cache_data(max_entries=32, show_spinner=False)
def cloud(
    price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str, types: TypesKey
) -> Cloud:
    """The random-portfolio cloud, from the same inputs as the frontier (the package's own
    number of portfolios and seed, so the picture is the same on every run)."""
    return random_cloud(inputs_for(price_frame, rf, max_weight, covariance, types))


@st.cache_data(max_entries=500, show_spinner=False)
def market_line(
    price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str, types: TypesKey
) -> CapitalMarketLine:
    """The capital market line of the same run and frontier as the chart; it has no points and
    a plain `reason` when maximum Sharpe has no result."""
    run = results(price_frame, rf, max_weight, covariance, types)[0]
    inputs = inputs_for(price_frame, rf, max_weight, covariance, types)
    line = frontier(price_frame, rf, max_weight, covariance, types)
    return capital_market_line(inputs, run, line)


@st.cache_data(max_entries=2000, show_spinner=False)
def target_risk(
    price_frame: pd.DataFrame,
    rf: float,
    max_weight: float,
    covariance: str,
    types: TypesKey,
    target: float,
) -> TargetRisk:
    """The target-volatility portfolio for one volatility; the target is part of the key. Raises
    OptimizationError with a plain message when the search exceeds the package's fixed budget,
    and ValueError for a target outside the range (neither is cached)."""
    run = results(price_frame, rf, max_weight, covariance, types)[0]
    inputs = inputs_for(price_frame, rf, max_weight, covariance, types)
    line = frontier(price_frame, rf, max_weight, covariance, types)
    return target_risk_portfolio(inputs, run, line, target)
