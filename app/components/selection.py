"""Which methods the page shows: one piece of state for the table now and the charts later.

The selection lives in a plain session key, SELECTION_KEY, that only this module writes
(`choose()` is how the page address sets it, components/address.py).
Streamlit forgets a keyed widget's value after any run that does not draw it (the cap warning,
wrong dates, an empty selection...), so the checkboxes are not the store: each run they are set
from SELECTION_KEY before they are drawn, and a tick or untick writes back to it in the
checkbox's callback, which runs before the script.

`render()` draws a row of checkboxes, one per method, all on by default. Beside each checkbox,
outside its label, sits the method's info control with its one-line definition: a click, tap,
Enter or Space on it never ticks or unticks the box (Streamlit's own `help=` icon sits inside
the checkbox's <label>, so a click on it toggled the box). The last box still checked is
disabled, and an untick that would leave none is refused in the callback (two boxes unticked
before one rerun), so at least one method is always shown. `selected_methods()` returns the
chosen keys in the fixed order of METHODS; every view reads it.
"""

import streamlit as st

from components.page import info_control
from labels import METHOD_INFO, method_line
from optimizer.methods import METHODS

SELECTION_KEY = "po-methods"


def widget_key(method_key: str) -> str:
    return f"pick-{method_key}"


def selected_methods() -> list[str]:
    """The chosen methods in the order of METHODS; all five until the visitor changes them.

    An empty selection never reaches the page: the callback refuses it, and if one arrives
    anyway the page goes back to all five.
    """
    chosen = st.session_state.get(SELECTION_KEY)
    if not chosen:
        chosen = st.session_state[SELECTION_KEY] = [m.key for m in METHODS]
    return [m.key for m in METHODS if m.key in chosen]


def choose(method_keys: list[str] | None) -> None:
    """Set the selection from outside the checkboxes; None means all five."""
    st.session_state[SELECTION_KEY] = [
        m.key for m in METHODS if method_keys is None or m.key in method_keys
    ]


def toggled(method_key: str) -> None:
    """A checkbox changed: write it to SELECTION_KEY, unless it was the last one on."""
    chosen = set(selected_methods())
    if st.session_state[widget_key(method_key)]:
        chosen.add(method_key)
    elif chosen != {method_key}:
        chosen.discard(method_key)
    st.session_state[SELECTION_KEY] = [m.key for m in METHODS if m.key in chosen]


def method_info(method, links: dict[str, str]) -> str:
    return info_control(
        method.name,
        method_line(method.name, method.key),
        f"po-def-method-{method.key}",
        links.get(METHOD_INFO[method.key].section),
    )


def render(links: dict[str, str]) -> list[str]:
    """links: the "Learn more" address of each Methodology section (address.methodology_links)."""
    chosen = selected_methods()
    for method in METHODS:
        st.session_state[widget_key(method.key)] = method.key in chosen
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
                    on_change=toggled,
                    args=(method.key,),
                )
                st.markdown(method_info(method, links), unsafe_allow_html=True, width="content")
    if len(chosen) == 1:
        st.caption("At least one method stays on.")
    return chosen
