"""The Comparison tab: the efficient frontier with the selected methods on it."""

import streamlit as st

import cache
from charts import frontier as frontier_chart
from components import page
from labels import (
    FRONTIER_ALT,
    FRONTIER_APPROXIMATE,
    FRONTIER_ERROR_TITLE,
    FRONTIER_IN_SAMPLE,
    FRONTIER_INTRO,
    FRONTIER_NAME,
    FRONTIER_SINGLE_POINT,
)
from optimizer.methods import OptimizationError


def render(view) -> None:
    """view is a components.tabs.View."""
    try:
        frontier = cache.frontier(
            view.prices, view.rf, view.max_weight, view.covariance, view.types
        )
    except OptimizationError as error:
        page.notice(FRONTIER_ERROR_TITLE, str(error), kind="info")
        return

    has_line = len(frontier.points) > 1
    st.markdown(FRONTIER_INTRO if has_line else FRONTIER_SINGLE_POINT)
    with st.container(key="po-chart-frontier"):
        # Next round: the layer checkboxes (random portfolios, capital market line) and the
        # target-risk slider go here, above the legend, next to the chart they change.
        drawn = [(key, name) for key, name in frontier.methods["name"].items()]
        page.legend(
            [(key, name) for key, name in drawn if key in view.selected],
            line=FRONTIER_NAME if has_line else "",
        )
        page.chart(frontier_chart.figure(frontier, view.selected), "frontier", FRONTIER_ALT)
    if frontier.unchecked_segments > 0:
        page.chart_note(FRONTIER_APPROXIMATE)
    page.chart_note(FRONTIER_IN_SAMPLE)
