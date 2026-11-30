"""The Weights tab: how each selected method splits the money between the assets."""

import streamlit as st

from charts import weights as weights_chart
from components import page
from labels import WEIGHTS_ALT, WEIGHTS_INTRO, WEIGHTS_NONE
from optimizer.methods import METHODS


def render(view) -> None:
    """view is a components.tabs.View."""
    solved = {result.key for result in view.run.results}
    drawn = [(m.key, m.name) for m in METHODS if m.key in view.selected and m.key in solved]
    if not drawn:
        page.chart_note(WEIGHTS_NONE)
        return
    st.markdown(WEIGHTS_INTRO)
    with st.container(key="po-chart-weights"):
        page.legend(drawn)
        page.chart(weights_chart.figure(view.run, view.selected), "weights", WEIGHTS_ALT)
