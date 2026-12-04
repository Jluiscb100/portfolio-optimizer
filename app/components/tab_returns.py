"""The Returns tab: what 1 USD became in each ticked method, and its deepest fall.

Everything is the package's: the growth is `metrics.growth_of_one` of the prices every other
tab uses and each method's weights (constant weights, rebalanced daily, owner's decision of
2 Dec), and the fall is `metrics.max_drawdown` of that growth. The summary is a table like the
Risk tab's concentration block (metrics as rows, methods as columns, a method with no result
keeps its column with dashes), with no highlight (so the growth per year, the compound rate,
is not highlighted either).

The recovery time counts dates with a price: trading days, or days with a price when every
asset is crypto (the package's crypto-only rule, the one that annualizes over 365 days). The
unit is on a small line under the row's name, so the cells hold the bare count.
"""

from html import escape

import streamlit as st

from charts import returns as returns_chart
from components import page
from components.table import head_row, method_note, no_value, swipe_hint
from labels import (
    GROWTH_ALT,
    GROWTH_ALT_LOG,
    GROWTH_HELP,
    GROWTH_INTRO,
    GROWTH_LOG,
    GROWTH_LOG_HELP,
    GROWTH_NONE,
    GROWTH_TITLE,
    NO_FALL,
    NOT_YET_RECOVERED,
    RECOVERY_NOTE,
    RECOVERY_UNITS,
    RETURNS_INTRO,
    RETURNS_SECTIONS,
    SUMMARY_HELP,
    SUMMARY_REGION,
    SUMMARY_ROWS,
    SUMMARY_TITLE,
    percent,
    usd,
)
from optimizer.estimators import CALENDAR_DAYS, annualization_factor
from optimizer.methods import METHODS
from optimizer.metrics import growth_of_one, growth_per_year, max_drawdown

LOG_STORE = "po-growth-log"  # the visitor's choice; only this module and the address write it
LOG_WIDGET = "growth-log"


def log_chosen() -> bool:
    """The "Log scale" checkbox, off until the visitor ticks it. Kept in a plain session key,
    like the Comparison tab's layers, because Streamlit forgets a keyed widget's value after a
    run that does not draw it (a state without results). The page address reads and sets it
    through this and `choose_log` (components/address.py)."""
    return st.session_state.get(LOG_STORE, False)


def choose_log(on: bool) -> None:
    st.session_state[LOG_STORE] = on


def log_toggled() -> None:
    choose_log(st.session_state[LOG_WIDGET])


def log_control() -> bool:
    """The checkbox with its info control beside it (outside the label, as the Comparison tab's
    layers have it, so opening the definition never ticks the box). Returns whether it is on."""
    st.session_state[LOG_WIDGET] = log_chosen()
    with st.container(
        horizontal=True, gap="small", vertical_alignment="center", key="po-growth-scale"
    ):
        st.checkbox(GROWTH_LOG, key=LOG_WIDGET, on_change=log_toggled)
        info = page.info_control(GROWTH_LOG, GROWTH_LOG_HELP, "po-def-returns-log", None)
        st.markdown(info, unsafe_allow_html=True, width="content")
    return log_chosen()


def heading(title: str, definition: str, block: str, links: dict[str, str]) -> str:
    """A block's heading with its info control (page.block_heading: no id)."""
    return page.block_heading(
        title, definition, f"po-def-returns-{block}", links.get(RETURNS_SECTIONS[block])
    )


def recovery(fall) -> str:
    """The count alone; the unit is under the row's name (labels.RECOVERY_UNITS)."""
    if fall.depth == 0:
        return NO_FALL
    if not fall.recovered:
        return NOT_YET_RECOVERED
    return str(fall.duration_days)


def cell(text: str, words: bool = False) -> str:
    """A figure; words is True for "Not yet recovered" and "No fall", which may wrap, so they
    never squeeze the names. The caller decides it from the drawdown, not from the text. The
    words sit in a span the stylesheet keeps narrow, so they wrap alike in every column (a
    table cell's own max-width does not hold)."""
    if words:
        return f'<td class="po-table__words"><span>{escape(text)}</span></td>'
    return f"<td>{escape(text)}</td>"


def summary_table(methods, growth: dict, unit: str, periods: int, links: dict[str, str]) -> str:
    """methods the ticked ones, in the fixed order; growth the series of those with a result,
    by method key."""
    falls = {key: max_drawdown(series) for key, series in growth.items()}
    shown = {
        "ending": lambda key: usd(growth[key].iloc[-1]),
        "growth_per_year": lambda key: percent(growth_per_year(growth[key], periods)),
        "drawdown": lambda key: percent(-falls[key].depth),
        "recovery": lambda key: recovery(falls[key]),
    }
    body = []
    for row_key, row in SUMMARY_ROWS.items():
        label, name = row.label, escape(row.label)
        if row_key == "recovery":  # its unit, on a small line of its own
            label = f"{row.label} {RECOVERY_UNITS[unit]}"
            name += f' <span class="po-row-unit">{escape(RECOVERY_UNITS[unit])}</span>'
        info = page.info_control(
            label,
            row.definition,
            f"po-def-returns-{row_key}",
            links.get(RETURNS_SECTIONS[row_key]),
            opens_up=row_key == "recovery",
        )
        cells = "".join(
            cell(
                shown[row_key](m.key),
                row_key == "recovery" and (falls[m.key].depth == 0 or not falls[m.key].recovered),
            )
            if m.key in growth
            else no_value()
            for m in methods
        )
        body.append(f'<tr><th scope="row">{info}{name}</th>{cells}</tr>')
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(SUMMARY_REGION)}" '
        'tabindex="0"><table class="po-table po-table--risk po-table--returns">'
        f'<caption class="po-sr">{escape(SUMMARY_REGION)}</caption>'
        f"<thead><tr>{head_row('Metric', methods)}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table></div>" + swipe_hint()
    )


def render(view) -> None:
    """view is a components.tabs.View."""
    methods = [m for m in METHODS if m.key in view.selected]
    by_key = {r.key: r for r in view.run.results if r.key in view.selected}
    growth = {
        m.key: growth_of_one(view.prices, by_key[m.key].weights) for m in methods if m.key in by_key
    }
    periods = annualization_factor(dict(view.types))  # the one the inputs were built with
    unit = "crypto" if periods == CALENDAR_DAYS else "trading"

    st.markdown(RETURNS_INTRO)

    with st.container(key="po-chart-growth"):
        top = heading(GROWTH_TITLE, GROWTH_HELP, "growth", view.links)
        if not growth:  # every ticked method failed: say so, with each one's reason
            reasons = "".join(
                method_note(m, view.run.failures[m.key], failed=True) for m in methods
            )
            page.html(
                top
                + f'<p class="po-block-intro">{escape(GROWTH_NONE)}</p>'
                + f'<div class="po-method-notes">{reasons}</div>'
            )
        else:
            page.html(top + f'<p class="po-block-intro">{escape(GROWTH_INTRO)}</p>')
            names = {m.key: m.name for m in methods}
            log = log_control()
            page.legend([(key, names[key]) for key in growth])
            alt = f"{GROWTH_ALT} {GROWTH_ALT_LOG}" if log else GROWTH_ALT
            page.chart(returns_chart.growth(growth, names, log), "growth", alt)

    page.html(
        heading(SUMMARY_TITLE, SUMMARY_HELP, "summary", view.links)
        + summary_table(methods, growth, unit, periods, view.links)
        + f'<p class="po-table-note">{escape(RECOVERY_NOTE[unit])}</p>'
    )
