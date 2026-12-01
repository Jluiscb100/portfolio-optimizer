"""The tabs under the comparison table.

Adding a tab is one entry in TABS: its name (in labels.py) and the `render(view)` of its own
file. A tab that is not ready is not listed, so it does not appear at all.
"""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from cache import TypesKey
from components import tab_comparison, tab_weights
from labels import TAB_COMPARISON, TAB_WEIGHTS


@dataclass(frozen=True)
class View:
    """What a tab may read: the settings the cached calls are keyed on, the results the table
    shows, and the methods ticked in the selector."""

    prices: pd.DataFrame
    rf: float
    max_weight: float
    covariance: str
    types: TypesKey
    run: object  # optimizer.metrics.RunResult
    selected: list[str]


TABS = [
    (TAB_COMPARISON, tab_comparison.render),
    (TAB_WEIGHTS, tab_weights.render),
]


def render(view: View) -> None:
    drawn = st.tabs([name for name, _ in TABS], key="po-tabs")
    for tab, (_, draw) in zip(drawn, TABS, strict=True):
        with tab:
            draw(view)
