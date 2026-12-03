"""The tabs under the comparison table.

Adding a tab is one entry in TABS: its name (in labels.py) and the `render(view)` of its own
file. A tab that is not ready is not listed, so it does not appear at all.

Which tab is open lives in a plain session key, TAB_STORE, that only this module writes
(`open_on()` is how the page address sets it, components/address.py), because the tabs are not
drawn in every state of the page (the cap warning, an empty selection). The tabs are set from
it before they are drawn, and a click writes back to it in the tabs' callback (see
selection.py). Streamlit only tells the app which tab is open when the tabs have a callback,
at the price of one rerun per click.
"""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from cache import TypesKey
from components import (
    tab_comparison,
    tab_data,
    tab_inputs,
    tab_methodology,
    tab_returns,
    tab_risk,
    tab_weights,
)
from labels import (
    TAB_COMPARISON,
    TAB_DATA,
    TAB_INPUTS,
    TAB_METHODOLOGY,
    TAB_RETURNS,
    TAB_RISK,
    TAB_WEIGHTS,
)


@dataclass(frozen=True)
class View:
    """What a tab may read: the settings the cached calls are keyed on, the results the table
    shows, the methods ticked in the selector, and the "Learn more" address of each Methodology
    section (address.methodology_links). heatmap_link is the address of the Risk tab's
    correlation heatmap, for the line in the Inputs tab that points to it; names, the names the
    data layer knows, for the Data tab's Name column."""

    prices: pd.DataFrame
    rf: float
    max_weight: float
    covariance: str
    types: TypesKey
    run: object  # optimizer.metrics.RunResult
    selected: list[str]
    links: dict[str, str]
    heatmap_link: str
    names: dict[str, str]  # PriceData.names: the company or fund name of the tickers that have one


TABS = [
    (TAB_COMPARISON, tab_comparison.render),
    (TAB_WEIGHTS, tab_weights.render),
    (TAB_RISK, tab_risk.render),
    (TAB_INPUTS, tab_inputs.render),
    (TAB_DATA, tab_data.render),
    (TAB_RETURNS, tab_returns.render),
    (TAB_METHODOLOGY, tab_methodology.render),
]


FIRST_TAB = TABS[0][0]
TAB_STORE = "po-tab"  # session key: the open tab's name
TAB_WIDGET = "po-tabs"


def named(asked: str) -> str:
    """The tab a text names, in any case ("methodology"), or ValueError."""
    found = [name for name, _ in TABS if name.lower() == asked.lower()]
    if not found:
        raise ValueError
    return found[0]


def open_tab() -> str:
    """The open tab's name: the first one until the visitor or the address opens another."""
    return st.session_state.get(TAB_STORE, FIRST_TAB)


def open_on(name: str | None) -> None:
    """Open a tab from outside the tabs; None means the first one."""
    st.session_state[TAB_STORE] = name or FIRST_TAB


def tab_clicked() -> None:
    open_on(st.session_state[TAB_WIDGET])


def render(view: View) -> None:
    st.session_state[TAB_WIDGET] = open_tab()
    drawn = st.tabs([name for name, _ in TABS], key=TAB_WIDGET, on_change=tab_clicked)
    for tab, (_, draw) in zip(drawn, TABS, strict=True):
        with tab:
            draw(view)
