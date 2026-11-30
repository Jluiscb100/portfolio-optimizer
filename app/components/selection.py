"""Which methods the page shows: one piece of state for the table now and the charts later.

`render()` draws a row of checkboxes, one per method, all on by default. Beside each checkbox,
outside its label, sits the method's info control with its one-line definition: a click, tap,
Enter or Space on it never ticks or unticks the box (Streamlit's own `help=` icon sits inside
the checkbox's <label>, so a click on it toggled the box). The last box still checked is
disabled, so at least one method is always shown. `selected_methods()` returns the chosen
keys in the fixed order of METHODS; every view reads it.
"""

import streamlit as st

from components.page import info_control
from labels import METHOD_INFO, method_line
from optimizer.methods import METHODS


def widget_key(method_key: str) -> str:
    return f"pick-{method_key}"


def selected_methods() -> list[str]:
    return [m.key for m in METHODS if st.session_state.get(widget_key(m.key), True)]


def method_info(method) -> str:
    return info_control(
        method.name,
        method_line(method.name, method.key),
        f"po-def-method-{method.key}",
        METHOD_INFO[method.key].section,
    )


def render() -> list[str]:
    for method in METHODS:
        st.session_state.setdefault(widget_key(method.key), True)
    chosen = selected_methods()
    st.markdown("**Methods to compare**")
    with st.container(horizontal=True, gap="medium", key="po-selector"):
        for method in METHODS:
            with st.container(
                horizontal=True,
                gap="small",
                width="content",
                vertical_alignment="center",
                key=f"po-pick-{method.key}",
            ):
                st.checkbox(
                    method.name,
                    key=widget_key(method.key),
                    disabled=chosen == [method.key],
                )
                st.markdown(method_info(method), unsafe_allow_html=True, width="content")
    if len(chosen) == 1:
        st.caption("At least one method stays on.")
    return selected_methods()
