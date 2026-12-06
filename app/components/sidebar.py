"""The control panel in the sidebar, drawn in two steps.

`data_controls` draws what the prices depend on (assets, period, risk-free rate). Home then
loads the prices, and `model_controls` draws the cap slider, with the 1/N warning right under
it for the number of assets that survived, and "More options".
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from components.page import day, notice, panel_close_button
from labels import CAP_ONE_ASSET, percent
from optimizer.constraints import CapCheck, check_cap, default_max_weight
from optimizer.data import DEFAULT_PRESET
from optimizer.estimators import annualization_note

PRESET_NAME = "Diversified US large caps"
EXACT_DATES = "Exact dates"
QUICK_PERIODS = {"3 years": 3, "5 years": 5, "10 years": 10}
# The page address names the period with one parameter; exact dates are one more value of it
# (address.py). On screen they are a checkbox under the three quick periods.
PERIODS = {**QUICK_PERIODS, EXACT_DATES: None}
EXACT_KEY = "exact_dates"  # session key of the "Exact dates" checkbox
DEFAULT_PERIOD = "5 years"
COVARIANCE = {"sample": "Sample", "ledoit_wolf": "Ledoit-Wolf (shrinkage)"}
EARLIEST = date(1980, 1, 1)
RF_MIN, RF_MAX, RF_STEP = 0.0, 10.0, 0.05  # the risk-free slider, in percent
CAP_MIN, CAP_MAX, CAP_STEP = 5, 100, 1  # the cap slider, in whole percent
# The most assets one selection can hold, typed or from the page address: the first ones are
# kept and a notice says so. The one place this number lives.
MAX_ASSETS = 30
ASSETS_CUT = "assets_cut"  # session key: the assets just typed that were over the limit
ASSETS_CUT_BY_LINK = "assets_cut_by_link"  # session key: how many of a link's were over it
ASSETS_TYPED = "assets_typed"  # session key: this run follows a change in the asset box
ASSETS_ADDED = "assets_added"  # session key: the tickers just typed into the box on this run
ASSETS_SEEN = "assets_seen"  # session key: the box as the last run left it
ASSETS_REFUSED = "assets_refused"  # session key: how many entries just given were not tickers
ASSETS_BY_LINK = "assets_by_link"  # session key: this run's assets were read from the address
ASSETS_LEFT_OUT = "assets_left_out"  # session key: how many of a link's assets had no prices
ASSETS_HELD_BACK = "assets_held_back"  # session key: a link's assets while Yahoo gave no answer
ASSETS_UNCHECKED = "assets_unchecked"  # session key: how many of them are not shown
# What a ticker may look like, typed or from the page address (`looks_like_ticker`). The length
# leaves room for the longest symbols of the assets this app takes: crypto ones, which can
# carry a name, a number and "-USD" (about 16 characters). A judgment, in one place.
TICKER_MAX = 20
TICKER_MARKS = ".-="  # between the letters and digits of real symbols: BRK.B, BTC-USD, ES=F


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
    box_notes: object  # the sidebar container under the asset box, for phone-width notices


@dataclass
class ModelChoice:
    max_weight: float  # decimal
    covariance: str  # "sample" or "ledoit_wolf"
    cap: CapCheck | None  # None when there are no assets to check against


def last_price_day(today: date) -> date:
    """The latest day the date boxes allow (N12): today, or the Friday before on a weekend.
    The true last day with prices is known only after the download, which comes after the boxes
    are drawn, so the bound is the latest day that can have them (no equity or fund quotes on
    a weekend). A holiday still passes; the data layer's note then says where the data ends."""
    return today - timedelta(days=max(0, today.weekday() - 4))


def years_back(end: date, years: int) -> date:
    return (pd.Timestamp(end) - pd.DateOffset(years=years)).date()


def entries(given: list[str]) -> list[str]:
    """What was given, typed or in the page address, as separate entries: split on spaces and
    commas, each one once."""
    return list(dict.fromkeys(" ".join(given).replace(",", " ").split()))


def looks_like_ticker(symbol: str) -> bool:
    """Whether an entry has the shape of a Yahoo Finance symbol: at most TICKER_MAX plain
    (ASCII) characters; letters and digits, in groups joined by single TICKER_MARKS, so it
    starts and ends with a letter or a digit; at least one letter; and one "^" in front at
    most (an index, ^GSPC). AAPL, BRK-B, BRK.B, BTC-USD, 7203.T, ES=F and EURUSD=X pass.

    A check of the form only: it says nothing about what the asset is or whether it exists,
    which stay the data layer's checks. It is here because an entry that fails it is not
    looked up and not shown: a page address is text from anyone."""
    body = symbol.removeprefix("^")
    groups = "".join("." if mark in TICKER_MARKS else mark for mark in body).split(".")
    return (
        symbol.isascii()
        and len(symbol) <= TICKER_MAX
        and all(group.isalnum() for group in groups)
        and any(character.isalpha() for character in body)
    )


def clean_tickers(given: list[str]) -> list[str]:
    """Tickers in the form the app holds them, typed or from the page address: the entries
    that look like a ticker, upper case, no duplicates. Whether a ticker exists stays the
    data layer's check."""
    return list(dict.fromkeys(e.upper() for e in entries(given) if looks_like_ticker(e)))


def not_tickers(given: list[str]) -> int:
    """How many of the entries given do not look like a ticker. Only the count is kept: the
    entries themselves are never looked up, stored or shown."""
    return sum(not looks_like_ticker(e) for e in entries(given))


def hold_assets(tickers: list[str], refused: int = 0) -> None:
    """Put a selection in the asset box: the first MAX_ASSETS, remembering whether any were
    left out, and how many entries were refused as not tickers, so the page can say so. What
    was known about the selection before it (held-back assets) goes with it."""
    st.session_state["assets"] = tickers[:MAX_ASSETS]
    forget_what_was_dropped()
    st.session_state[ASSETS_CUT] = tickers[MAX_ASSETS:]
    st.session_state[ASSETS_REFUSED] = refused


def take_assets(given: list[str]) -> None:
    """What was typed in the asset box, or the text of an address, becomes the selection:
    one path for both."""
    hold_assets(clean_tickers(given), not_tickers(given))


def assets_typed() -> None:
    """The asset box changed: what was typed goes through the same steps as an address."""
    take_assets(st.session_state["assets"])
    before = st.session_state.get(ASSETS_SEEN, [])
    st.session_state[ASSETS_ADDED] = [t for t in st.session_state["assets"] if t not in before]
    st.session_state[ASSETS_TYPED] = True


def assets_typed_now() -> bool:
    """Whether this run follows a change in the asset box, not a link; asked once. The notices
    it causes are also drawn under the box, where a phone's visitor is looking."""
    return st.session_state.pop(ASSETS_TYPED, False)


def assets_added_now() -> list[str]:
    """The tickers this run's typing added to the box (none for a removal or a link); asked
    once. Only these may be taken out for a reason that depends on the period."""
    return st.session_state.pop(ASSETS_ADDED, [])


def remember_assets() -> None:
    """The box as this run leaves it, so the next typing can tell what it added."""
    st.session_state[ASSETS_SEEN] = list(st.session_state.get("assets", []))


def assets_cut() -> list[str]:
    """The assets just given that were over the limit, in the order given (none when within
    it); asked once, then forgotten."""
    return st.session_state.pop(ASSETS_CUT, [])


def assets_cut_by_link() -> int:
    """How many of a link's assets were over the limit; asked once, then forgotten."""
    return st.session_state.pop(ASSETS_CUT_BY_LINK, 0)


def assets_refused() -> int:
    """How many entries just given were not tickers; asked once, then forgotten."""
    return st.session_state.pop(ASSETS_REFUSED, 0)


def assets_arrived_by_link(arrived: bool) -> None:
    """Said by the address when it has just been read: whether it held the assets. Words in
    a link are someone else's, so what the data layer cannot use of them is never named, and
    neither are the ones past the limit: only their number is kept, the names are dropped."""
    st.session_state[ASSETS_BY_LINK] = arrived
    cut = st.session_state.pop(ASSETS_CUT, []) if arrived else []
    st.session_state[ASSETS_CUT_BY_LINK] = len(cut)


def assets_by_link() -> bool:
    """Whether this run's assets were read from the address; asked once, then forgotten, so
    the same assets on a later run are the visitor's own."""
    return st.session_state.pop(ASSETS_BY_LINK, False)


def take_out(dropped: list[str]) -> None:
    """Take assets the data layer dropped for good out of the asset box. Called before the box
    is drawn: Streamlit allows no change to a widget's value after it is drawn in a run."""
    st.session_state["assets"] = [t for t in st.session_state["assets"] if t not in dropped]


def leave_out(dropped: list[str]) -> None:
    """Take the assets the data layer could not use out of a link's selection, before the
    asset box is drawn, keeping only their number for the notice."""
    take_out(dropped)
    st.session_state[ASSETS_LEFT_OUT] = len(dropped)


def assets_left_out() -> int:
    """How many of a link's assets were left out for lack of usable prices; asked once."""
    return st.session_state.pop(ASSETS_LEFT_OUT, 0)


def hold_back(confirmed: list[str]) -> None:
    """Yahoo Finance gave no answer for a link's selection as a whole, so nothing in it can be
    told from a mistyped ticker or from a stranger's word. Before the asset box is drawn, the
    box keeps the assets that could be confirmed (the saved data has them) and the rest are
    held back: not shown and not dropped, so the address keeps the link's whole selection and
    opening it again later brings it back. Only their number is kept for the notice."""
    link = st.session_state["assets"]
    st.session_state["assets"] = [t for t in link if t in confirmed]
    st.session_state[ASSETS_HELD_BACK] = link
    st.session_state[ASSETS_UNCHECKED] = len(link) - len(st.session_state["assets"])


def assets_unchecked() -> int:
    """How many of a link's assets are held back because Yahoo gave no answer; asked once."""
    return st.session_state.pop(ASSETS_UNCHECKED, 0)


def assets_held_back() -> list[str]:
    """The link's whole selection while part of it is held back, for the address; else empty."""
    return st.session_state.get(ASSETS_HELD_BACK, [])


def forget_what_was_dropped() -> None:
    """A new selection: what was held back belonged to the one before."""
    st.session_state.pop(ASSETS_HELD_BACK, None)


def chosen() -> tuple[list[str], date, date, int | None]:
    """The assets and the period the controls hold, readable before they are drawn: tickers,
    start, end, and the quick period in years (None for exact dates). Every starting value is
    put in the session here, so the widgets below open on the same ones."""
    today = date.today()
    tickers = st.session_state.setdefault("assets", list(DEFAULT_PRESET))
    quick = QUICK_PERIODS[st.session_state.setdefault("period", DEFAULT_PERIOD)]
    years = None if st.session_state.setdefault(EXACT_KEY, False) else quick
    if years is None:
        start = st.session_state.setdefault("start", default_start(today))
        return tickers, start, st.session_state.setdefault("end", last_price_day(today)), None
    return tickers, years_back(today, years), today, years


def is_saved_example(tickers: list[str], years: int | None) -> bool:
    """The example on a quick period opens on its saved prices, with no network call."""
    example = sorted(tickers) == sorted(DEFAULT_PRESET)
    return example and years is not None and not st.session_state.get("latest")


def back_to_example() -> None:
    st.session_state["assets"] = list(DEFAULT_PRESET)
    forget_what_was_dropped()


def default_start(today: date) -> date:
    """Where the "From" date box starts: the default quick period back from today."""
    return years_back(today, PERIODS[DEFAULT_PERIOD])


def default_rf(risk_free) -> float:
    """Where the risk-free slider starts, in percent: the saved rate (a RiskFreeRate)."""
    return round(risk_free.rate * 100, 2)


def use_latest() -> None:
    """From now on in this visit, the example comes from Yahoo Finance like any selection."""
    st.session_state["latest"] = True


PERIOD_BUTTONS = "period_buttons"  # session key of the three-button control (what it shows)
PERIOD_PRESSES = "period_presses"  # session key: presses on the period already selected


def quick_period_chosen() -> None:
    """Picking one of the three periods leaves exact dates and becomes the period. The control
    shows no selection while exact dates are ticked (the period it remembers is in
    session["period"], which the address reads); clicking the selected button would clear it,
    so that is put back. Putting it back leaves every control as the last run ended, so the
    press is counted (PERIOD_PRESSES): the count is then the control that changed, and the
    address this run carries, which can be one run behind after a quick second press on the
    option just chosen, is not read as navigation (C02; address.control_changed)."""
    shown = st.session_state[PERIOD_BUTTONS]
    if shown is not None:
        st.session_state["period"] = shown
        st.session_state[EXACT_KEY] = False
    elif not st.session_state[EXACT_KEY]:
        st.session_state[PERIOD_BUTTONS] = st.session_state["period"]
        st.session_state[PERIOD_PRESSES] = st.session_state.get(PERIOD_PRESSES, 0) + 1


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
            select_all=False,  # no "Select all": the menu would add every ready-made ticker
            placeholder="Type a ticker, press Enter",
            help=(
                "Stocks, ETFs and US-dollar crypto from Yahoo Finance. Each one goes by its "
                "ticker, a short code such as TSLA for Tesla, which you can look up there. Type "
                "one ticker or several, separated by spaces or commas, and press Enter; remove "
                "one with its x."
            ),
        )
        # Filled after the results are drawn. The stylesheet shows it at phone widths only,
        # where the sidebar covers the page and a notice in the main area is out of sight.
        box_notes = st.container(key="po-phone-notes")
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
        st.session_state.setdefault(EXACT_KEY, False)
        # Before the control is drawn: with exact dates ticked it shows no selection.
        st.session_state[PERIOD_BUTTONS] = (
            None if st.session_state[EXACT_KEY] else st.session_state["period"]
        )
        st.segmented_control(
            "Period",
            options=list(QUICK_PERIODS),
            key=PERIOD_BUTTONS,
            on_change=quick_period_chosen,
            help=(
                "How much price history to learn from, up to the most recent prices the app "
                "has; the exact dates are shown above the results. Tick exact dates to compare "
                "two different periods."
            ),
        )
        # The "?" sits beside the checkbox, not in its label, so pressing it never ticks the box.
        with st.container(
            horizontal=True, gap="small", vertical_alignment="center", key="po-exact"
        ):
            exact = st.checkbox(EXACT_DATES, key=EXACT_KEY)
            st.markdown(
                "​",
                width="content",
                help="Choose the first and last day yourself, for example to compare two periods.",
            )
        years = None if exact else QUICK_PERIODS[st.session_state["period"]]
        if years is None:
            st.session_state.setdefault("start", default_start(today))
            st.session_state.setdefault("end", last_price_day(today))
            # One under the other: side by side, the boxes cut the day off ("2021/12").
            start = st.date_input(
                "From",
                min_value=EARLIEST,
                max_value=last_price_day(today),
                key="start",
                help="First day of prices to use.",
            )
            end = st.date_input(
                "To",
                min_value=EARLIEST,
                max_value=last_price_day(today),
                key="end",
                help="Last day of prices to use.",
            )
        else:
            end = today
            start = years_back(today, years)

        # The example opens on its saved prices, so the first view never waits on the network.
        saved_example = is_saved_example(tickers, years)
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
    return DataChoice(tuple(tickers), start, end, rf_percent / 100, years, saved_example, box_notes)


def cap_chosen() -> None:
    st.session_state["cap_chosen"] = True


def model_controls(n_assets: int | None, periods_per_year: int) -> ModelChoice:
    """Cap slider with its warning, and "More options".

    periods_per_year is the package's annualization factor for the selection, for the caption
    under the estimator (the package's own sentence; no figure is typed here).

    Until the visitor moves the cap slider it follows the package's default for the number of
    assets that survived (so it is always feasible). Once moved, the visitor's value is kept,
    and if a later selection makes it infeasible the cap warning says so. With one asset the
    cap does not apply: the choice carries 100%, whatever the slider shows.
    """
    if n_assets and not st.session_state.get("cap_chosen"):
        st.session_state["max_weight"] = round(default_max_weight(n_assets) * 100)
    st.session_state.setdefault("max_weight", 100)  # before any assets have loaded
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
        # With one asset the cap does not apply: every method holds all of it, with no warning
        # (owner, 2 Dec). The slider and the address keep the visitor's value, so a second
        # asset brings it back.
        max_weight = 1.0 if n_assets == 1 else cap_percent / 100
        cap = check_cap(n_assets, max_weight) if n_assets else None
        if n_assets == 1 and cap_percent < CAP_MAX:
            st.caption(CAP_ONE_ASSET)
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
        panel_close_button()
    return ModelChoice(max_weight, covariance, cap)
