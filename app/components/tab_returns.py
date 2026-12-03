"""The Returns tab: what 1 USD became in each ticked method, and its deepest fall.

Everything is the package's: the growth is `metrics.growth_of_one` of the prices every other
tab uses and each method's weights (constant weights, rebalanced daily, owner's decision of
2 Dec), and the fall is `metrics.max_drawdown` of that growth. The summary is a table like the
Risk tab's concentration block (metrics as rows, methods as columns, a method with no result
keeps its column with dashes), with no highlight.

The recovery time counts dates with a price: trading days, or days with a price when every
asset is crypto (the package's crypto-only rule, the one that annualizes over 365 days). The
unit is on a small line under the row's name, so the cells hold the bare count.
"""

from html import escape

import streamlit as st

from charts import returns as returns_chart
from components import page
from components.table import head_row, method_note, no_value
from labels import (
    GROWTH_ALT,
    GROWTH_HELP,
    GROWTH_IN_SAMPLE,
    GROWTH_INTRO,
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
from optimizer.metrics import growth_of_one, max_drawdown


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
    never squeeze the names. The caller decides it from the drawdown, not from the text."""
    css = ' class="po-table__words"' if words else ""
    return f"<td{css}>{escape(text)}</td>"


def summary_table(methods, growth: dict, unit: str, links: dict[str, str]) -> str:
    """methods the ticked ones, in the fixed order; growth the series of those with a result,
    by method key."""
    falls = {key: max_drawdown(series) for key, series in growth.items()}
    shown = {
        "ending": lambda key: usd(growth[key].iloc[-1]),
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
        f"<tbody>{''.join(body)}</tbody></table></div>"
    )


def render(view) -> None:
    """view is a components.tabs.View."""
    methods = [m for m in METHODS if m.key in view.selected]
    by_key = {r.key: r for r in view.run.results if r.key in view.selected}
    growth = {
        m.key: growth_of_one(view.prices, by_key[m.key].weights) for m in methods if m.key in by_key
    }
    unit = "crypto" if annualization_factor(dict(view.types)) == CALENDAR_DAYS else "trading"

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
            page.legend([(key, names[key]) for key in growth])
            page.chart(returns_chart.growth(growth, names), "growth", GROWTH_ALT)
            page.chart_note(GROWTH_IN_SAMPLE)

    page.html(
        heading(SUMMARY_TITLE, SUMMARY_HELP, "summary", view.links)
        + summary_table(methods, growth, unit, view.links)
        + f'<p class="po-table-note">{escape(RECOVERY_NOTE[unit])}</p>'
    )
