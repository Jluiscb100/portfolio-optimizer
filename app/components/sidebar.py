"""The control panel in the sidebar, drawn in two steps.

`data_controls` draws what the prices depend on (assets, period, risk-free rate). Home then
loads the prices, and `model_controls` draws the cap slider, with the 1/N warning right under
it for the number of assets that survived, and "More options".
"""

from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st

from components.page import day, notice
from optimizer.constraints import CapCheck, check_cap, default_max_weight, percent_up
from optimizer.data import DEFAULT_PRESET

PRESET_NAME = "Diversified US large caps"
PERIODS = {"3 years": 3, "5 years": 5, "10 years": 10, "Exact dates": None}
COVARIANCE = {"sample": "Sample", "ledoit_wolf": "Ledoit-Wolf (shrinkage)"}
EARLIEST = date(1980, 1, 1)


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


def back_to_example() -> None:
    st.session_state["assets"] = list(DEFAULT_PRESET)


def use_latest() -> None:
    """From now on in this visit, the example comes from Yahoo Finance like any selection."""
    st.session_state["latest"] = True


def data_controls(risk_free) -> DataChoice:
    """Assets, period and risk-free rate. risk_free is a RiskFreeRate."""
    today = date.today()
    with st.sidebar:
        st.header("Your portfolio")

        st.session_state.setdefault("assets", list(DEFAULT_PRESET))
        tickers = st.multiselect(
            "Assets",
            options=list(dict.fromkeys(DEFAULT_PRESET + st.session_state["assets"])),
            key="assets",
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

        period = st.segmented_control(
            "Period",
            options=list(PERIODS),
            default="5 years",
            required=True,
            key="period",
            help=(
                "How much price history to learn from, ending at the latest close. Pick exact "
                "dates to compare two different periods."
            ),
        )
        years = PERIODS[period]
        if years is None:
            left, right = st.columns(2)
            start = left.date_input(
                "From",
                value=years_back(today, 5),
                min_value=EARLIEST,
                max_value=today,
                key="start",
                help="First day of prices to use.",
            )
            end = right.date_input(
                "To",
                value=today,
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

        rf_percent = st.slider(
            "Risk-free rate",
            min_value=0.0,
            max_value=10.0,
            value=round(risk_free.rate * 100, 2),
            step=0.05,
            format="%.2f%%",
            key="rf",
            help=(
                "What a very safe investment pays per year, like a short US Treasury bill. "
                "Sharpe is the return above this rate for each unit of volatility."
            ),
        )
        source = "Yahoo Finance" if risk_free.source == "yahoo" else "saved value"
        st.caption(
            f"Default: 3-month US Treasury bill yield, {risk_free.rate:.2%} on "
            f"{day(risk_free.as_of)} ({source})."
        )
    return DataChoice(tuple(tickers), start, end, rf_percent / 100, years, saved_example)


def cap_chosen() -> None:
    st.session_state["cap_chosen"] = True


def model_controls(n_assets: int | None) -> ModelChoice:
    """Cap slider with its warning, and "More options".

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
            min_value=5,
            max_value=100,
            step=1,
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
            # One short line here; the full message is in the main area. The package's own
            # rounding (up), so the minimum stated is never one it would reject.
            notice(f"Too low: the minimum here is {percent_up(cap.min_cap)}.")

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
            st.caption("Returns are daily simple returns, annualized with 252 trading days.")
    return ModelChoice(cap_percent / 100, covariance, cap)
