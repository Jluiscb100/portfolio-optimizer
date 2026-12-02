"""The control panel in the sidebar, drawn in two steps.

`data_controls` draws what the prices depend on (assets, period, risk-free rate). Home then
loads the prices, and `model_controls` draws the cap slider, with the 1/N warning right under
it for the number of assets that survived, and "More options".
"""

import math
from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

from components.page import day, notice
from labels import percent
from optimizer.constraints import CapCheck, check_cap, default_max_weight
from optimizer.data import DEFAULT_PRESET
from optimizer.estimators import annualization_note

PRESET_NAME = "Diversified US large caps"
EXACT_DATES = "Exact dates"
PERIODS = {"3 years": 3, "5 years": 5, "10 years": 10, EXACT_DATES: None}
DEFAULT_PERIOD = "5 years"
COVARIANCE = {"sample": "Sample", "ledoit_wolf": "Ledoit-Wolf (shrinkage)"}
EARLIEST = date(1980, 1, 1)
RF_MIN, RF_MAX, RF_STEP = 0.0, 10.0, 0.05  # the risk-free slider, in percent
CAP_MIN, CAP_MAX, CAP_STEP = 5, 100, 1  # the cap slider, in whole percent
# The most assets one selection can hold, typed or from the page address: the first ones are
# kept and a notice says so. The one place this number lives.
MAX_ASSETS = 30
ASSETS_CUT = "assets_cut"  # session key: the assets just given were over the limit


def lowest_cap_on_slider(min_cap: float) -> int:
    """The smallest value the cap slider can take that is at or above the package's exact
    minimum (`CapCheck.min_cap`, a fraction), in percent: 1/3 gives 34, 1/7 gives 15.

    The rounding to 9 decimals first keeps a floating-point error from pushing an exact
    value up a step (10% must stay 10%, not 11%).
    """
    steps = math.ceil(round(min_cap * 100 / CAP_STEP, 9))
    return max(CAP_MIN, steps * CAP_STEP)


@dataclass
class DataChoice:
    tickers: tuple[str, ...]
    start: date
    end: date
    rf: float  # annual, decimal
    years: int | None  # the quick period, or None for exact dates
    saved_example: bool  # the example on a quick period: saved prices, no network call


@dataclass
class ModelChoice:
    max_weight: float  # decimal
    covariance: str  # "sample" or "ledoit_wolf"
    cap: CapCheck | None  # None when there are no assets to check against


def years_back(end: date, years: int) -> date:
    return (pd.Timestamp(end) - pd.DateOffset(years=years)).date()


def clean_tickers(given: list[str]) -> list[str]:
    """Tickers in the form the app holds them, typed or from the page address: split on
    spaces and commas, upper case, no duplicates. Whether a ticker exists stays the data
    layer's check."""
    pieces = " ".join(given).replace(",", " ").split()
    return list(dict.fromkeys(piece.upper() for piece in pieces))


def hold_assets(tickers: list[str]) -> None:
    """Put a selection in the asset box: the first MAX_ASSETS, remembering whether any were
    left out so the page can say so."""
    st.session_state["assets"] = tickers[:MAX_ASSETS]
    st.session_state[ASSETS_CUT] = len(tickers) > MAX_ASSETS


def assets_typed() -> None:
    """The asset box changed: what was typed goes through the same two steps as an address."""
    hold_assets(clean_tickers(st.session_state["assets"]))


def assets_cut() -> bool:
    """Whether the assets just given were over the limit; asked once, then forgotten."""
    return st.session_state.pop(ASSETS_CUT, False)


def back_to_example() -> None:
    st.session_state["assets"] = list(DEFAULT_PRESET)


def default_start(today: date) -> date:
    """Where the "From" date box starts: the default quick period back from today."""
    return years_back(today, PERIODS[DEFAULT_PERIOD])


def default_rf(risk_free) -> float:
    """Where the risk-free slider starts, in percent: the saved rate (a RiskFreeRate)."""
    return round(risk_free.rate * 100, 2)


def use_latest() -> None:
    """From now on in this visit, the example comes from Yahoo Finance like any selection."""
    st.session_state["latest"] = True


def data_controls(risk_free) -> DataChoice:
    """Assets, period and risk-free rate. risk_free is a RiskFreeRate.

    Every starting value is put in the session before its widget is drawn, never passed to
    the widget, so a selection read from the page address (components/address.py) is set the
    same way.
    """
    today = date.today()
    with st.sidebar:
        st.header("Your portfolio")

        st.session_state.setdefault("assets", list(DEFAULT_PRESET))
        tickers = st.multiselect(
            "Assets",
            options=list(dict.fromkeys(DEFAULT_PRESET + st.session_state["assets"])),
            key="assets",
            on_change=assets_typed,
            accept_new_options=True,
            placeholder="Type a ticker, then press Enter",
            help=(
                "Stocks, ETFs and US-dollar crypto from Yahoo Finance. Type a ticker such as "
                "AAPL and press Enter; remove one with its x."
            ),
        )
        is_example = sorted(tickers) == sorted(DEFAULT_PRESET)
        if is_example:
            st.caption(f"Ready-made example: {PRESET_NAME}.")
        else:
            st.button(
                f"Back to the example ({PRESET_NAME})",
                type="tertiary",
                on_click=back_to_example,
            )

        st.session_state.setdefault("period", DEFAULT_PERIOD)
        period = st.segmented_control(
            "Period",
            options=list(PERIODS),
            required=True,
            key="period",
            help=(
                "How much price history to learn from, up to the most recent prices the app "
                "has; the exact dates are shown above the results. Pick exact dates to compare "
                "two different periods."
            ),
        )
        years = PERIODS[period]
        if years is None:
            st.session_state.setdefault("start", default_start(today))
            st.session_state.setdefault("end", today)
            left, right = st.columns(2)
            start = left.date_input(
                "From",
                min_value=EARLIEST,
                max_value=today,
                key="start",
                help="First day of prices to use.",
            )
            end = right.date_input(
                "To",
                min_value=EARLIEST,
                max_value=today,
                key="end",
                help="Last day of prices to use.",
            )
        else:
            end = today
            start = years_back(today, years)

        # The example opens on its saved prices, so the first view never waits on the network.
        saved_example = is_example and years is not None and not st.session_state.get("latest")
        if saved_example:
            st.button(
                "Use the latest prices",
                key="latest_button",
                type="tertiary",
                on_click=use_latest,
                help=(
                    "The example opens on saved prices so it shows at once. This gets the "
                    "latest prices from Yahoo Finance instead."
                ),
            )

        st.session_state.setdefault("rf", default_rf(risk_free))
        rf_percent = st.slider(
            "Risk-free rate",
            min_value=RF_MIN,
            max_value=RF_MAX,
            step=RF_STEP,
            format="%.2f%%",
            key="rf",
            help=(
                "What a very safe investment pays per year, like a short US Treasury bill. "
                "Sharpe is the return above this rate for each unit of volatility."
            ),
        )
        st.caption(
            f"Default: 3-month US Treasury bill yield, {percent(risk_free.rate, 2)} on "
            f"{day(risk_free.as_of)} (saved value)."
        )
    return DataChoice(tuple(tickers), start, end, rf_percent / 100, years, saved_example)


def cap_chosen() -> None:
    st.session_state["cap_chosen"] = True


def model_controls(n_assets: int | None, periods_per_year: int) -> ModelChoice:
    """Cap slider with its warning, and "More options".

    periods_per_year is the package's annualization factor for the selection, for the caption
    under the estimator (the package's own sentence; no figure is typed here).

    Until the visitor moves the cap slider it follows the package's default for the number of
    assets that survived (so it is always feasible). Once moved, the visitor's value is kept,
    and if a later selection makes it infeasible the cap warning says so.
    """
    if n_assets and not st.session_state.get("cap_chosen"):
        st.session_state["max_weight"] = round(default_max_weight(n_assets) * 100)
    st.session_state.setdefault("max_weight", 30)  # before any assets have loaded
    with st.sidebar:
        cap_percent = st.slider(
            "Max weight per asset",
            min_value=CAP_MIN,
            max_value=CAP_MAX,
            step=CAP_STEP,
            format="%d%%",
            key="max_weight",
            on_change=cap_chosen,
            help=(
                "The most any single asset can take. A lower cap forces the money to spread "
                "out; 100% means no limit."
            ),
        )
        cap = check_cap(n_assets, cap_percent / 100) if n_assets else None
        if cap is not None and not cap.feasible:
            # One short line here, the lowest value the slider can take; the full message,
            # with the exact minimum, is in the main area.
            notice(f"Too low: the minimum here is {lowest_cap_on_slider(cap.min_cap)}%.")

        with st.expander("More options"):
            covariance = st.radio(
                "Covariance estimator",
                options=list(COVARIANCE),
                format_func=COVARIANCE.get,
                key="covariance",
                help=(
                    "How the app measures the way assets move together. Sample uses the raw "
                    "history; Ledoit-Wolf blends it with a simpler target, which tames extreme "
                    "estimates and usually gives steadier weights."
                ),
            )
            st.caption(annualization_note(periods_per_year))
    return ModelChoice(cap_percent / 100, covariance, cap)
