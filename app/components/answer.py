"""The answer (two to four sentences) at the top of the results, and the closed block under it
for someone new to the subject."""

from html import escape

import streamlit as st

from components.page import html, notice
from labels import (
    START_HOW,
    START_SHARE,
    START_TAKES,
    START_TAKES_CLOSING,
    START_TAKES_LINES,
    START_TITLE,
    START_WHY,
)
from optimizer.methods import METHODS


def render(sentence: str, short_period: str | None) -> None:
    """sentence comes from optimizer.narrative and is shown as it is (hard line 2)."""
    html(
        '<div class="po-answer"><span class="po-answer__label">What this period shows</span>'
        f'<p class="po-answer__text">{escape(sentence)}</p></div>'
    )
    if short_period:
        notice(short_period, kind="info")


def start_here() -> None:
    """ "New to this? Start here" (merge F, H10): an expander like the efficient frontier's
    points table, closed on load, so the sentence stays the first thing read. Why spreading
    money helps, what each method takes from the history (a list of facts, in the plan's order,
    each method with its color dot as everywhere else on the page), and how to read the page.
    The words are the plan's; nothing here ranks the methods."""
    names = {m.key: m.name for m in METHODS}
    items = "".join(
        f'<li class="po-method--{key}"><span class="po-dot"></span>'
        f"<span><b>{escape(names[key])}</b>: {escape(line)}</span></li>"
        for key, line in START_TAKES_LINES.items()
    )
    with st.container(key="po-start"), st.expander(START_TITLE):
        st.markdown(START_WHY)
        html(
            f'<div class="po-start__heading" role="heading" aria-level="3">{escape(START_TAKES)}'
            f'</div><ul class="po-start__list">{items}</ul>'
        )
        st.markdown(START_TAKES_CLOSING)
        st.markdown(START_HOW)
        st.markdown(START_SHARE)
