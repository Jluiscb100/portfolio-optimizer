"""Cached calls into the optimizer package, keyed on their inputs."""

import inspect
from datetime import date

import pandas as pd
import streamlit as st

from optimizer.data import PriceData, clean, get_prices, load_snapshot, risk_free_default
from optimizer.estimators import build_inputs, daily_returns, short_period_note
from optimizer.metrics import historical_var_cvar, run_all
from optimizer.narrative import one_sentence_answer


class NotFromYahoo(Exception):
    """Carries a result that must not be kept for long: empty, or from the saved data."""

    def __init__(self, data: PriceData):
        self.data = data


@st.cache_data(ttl="2m", show_spinner="Getting prices...")
def recent_prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    """Every download, kept two minutes so reruns while Yahoo is down do not wait on it."""
    return get_prices(list(tickers), start, end)


@st.cache_data(ttl="1h", show_spinner=False)
def yahoo_prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    """Only a usable Yahoo result is kept for an hour (an exception is never cached)."""
    data = recent_prices(tickers, start, end)
    if data.prices.empty or data.source != "yahoo":
        raise NotFromYahoo(data)
    return data


def prices(tickers: tuple[str, ...], start: date, end: date) -> PriceData:
    try:
        return yahoo_prices(tickers, start, end)
    except NotFromYahoo as fallback:
        return fallback.data


@st.cache_data(show_spinner=False)
def saved_example(tickers: tuple[str, ...], years: int) -> PriceData:
    """The ready-made example from the saved prices, with no network call: the last `years`
    years up to the saved data's last date, through the package's own cleaning rules.

    Interim, built from the package's public pieces until it offers this directly (see
    docs/STATUS.md, app-builder). The saved data is the example, so nothing is ever dropped.
    """
    last = load_snapshot(date(1900, 1, 1), date.today()).index[-1].date()
    start = (pd.Timestamp(last) - pd.DateOffset(years=years)).date()
    prices, dropped, notes = clean(load_snapshot(start, last), list(tickers), start)
    return PriceData(
        prices, "snapshot", prices.index[0].date(), prices.index[-1].date(), dropped, notes
    )


@st.cache_data(ttl="6h", show_spinner=False)
def risk_free():
    return risk_free_default()


@st.cache_data(show_spinner="Building the portfolios...")
def results(price_frame: pd.DataFrame, rf: float, max_weight: float, covariance: str):
    """(RunResult, short-period note, {method key: (VaR, CVaR)}). Raises InputError; call
    check_cap first."""
    inputs = build_inputs(price_frame, rf, max_weight, covariance)
    run = run_all(inputs)
    returns = daily_returns(price_frame)
    tail = {r.key: historical_var_cvar(returns, r.weights, level=0.95) for r in run.results}
    return run, short_period_note(returns), tail


# The answer follows the method selection once the package's one_sentence_answer takes
# `selected`; until then it covers all five. Checked on the function itself, so nothing needs
# flipping by hand.
ANSWER_FOLLOWS_SELECTION = "selected" in inspect.signature(one_sentence_answer).parameters


@st.cache_data(show_spinner=False)
def answer(
    price_frame: pd.DataFrame,
    rf: float,
    max_weight: float,
    covariance: str,
    selected: tuple[str, ...],
) -> str:
    """The one-sentence answer, the one place it is built; the selection is part of the key."""
    run = results(price_frame, rf, max_weight, covariance)[0]
    inputs = build_inputs(price_frame, rf, max_weight, covariance)
    if ANSWER_FOLLOWS_SELECTION:
        return one_sentence_answer(run, inputs, selected=list(selected))
    return one_sentence_answer(run, inputs)
