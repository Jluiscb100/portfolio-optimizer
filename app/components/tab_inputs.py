"""The Inputs tab: the numbers every method starts from.

All three blocks are the inputs the methods used (`cache.inputs_for`, the one place the app
builds them): the average return of each asset (`Inputs.mu`, the methods' expected return,
called "Average return" on screen), the annualized covariance matrix (`Inputs.cov`) and its
correlation heatmap (`metrics.correlation`, drawn with the Risk tab's chart). The covariance
and the correlation follow the estimator chosen under More options, and a caption under each
says which; the average returns are the same with either.
"""

from html import escape

import streamlit as st

import cache
from charts import risk as risk_chart
from components import page
from labels import (
    AVERAGE_COLUMN,
    AVERAGE_HELP,
    AVERAGE_NOTE,
    AVERAGE_REGION,
    AVERAGE_TITLE,
    CORRELATION_ALT,
    CORRELATION_HELP,
    CORRELATION_READ,
    CORRELATION_SOURCE,
    CORRELATION_TITLE,
    COVARIANCE_DECIMALS,
    COVARIANCE_HELP,
    COVARIANCE_READ,
    COVARIANCE_REGION,
    COVARIANCE_SOURCE,
    COVARIANCE_TITLE,
    INPUTS_INTRO,
    INPUTS_SECTIONS,
    WEIGHTS_FIRST_COLUMN,
    number,
    percent,
)
from optimizer.metrics import correlation


def heading(title: str, definition: str, block: str, links: dict[str, str]) -> str:
    """A block's heading with its info control (page.block_heading: no id)."""
    return page.block_heading(
        title, definition, f"po-def-inputs-{block}", links.get(INPUTS_SECTIONS[block])
    )


def table(region: str, kind: str, head: list[str], rows: list[tuple[str, list[str]]]) -> str:
    """A plain table in the look of the others: assets as rows, each with its cells, already
    printed. A cell given as (text, css class) gets that class."""
    head_cells = f'<th scope="col">{escape(WEIGHTS_FIRST_COLUMN)}</th>' + "".join(
        f'<th scope="col">{escape(h)}</th>' for h in head
    )
    body = "".join(
        f'<tr><th scope="row">{escape(asset)}</th>'
        + "".join(
            f'<td class="{c[1]}">{c[0]}</td>' if isinstance(c, tuple) else f"<td>{c}</td>"
            for c in cells
        )
        + "</tr>"
        for asset, cells in rows
    )
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(region)}" '
        f'tabindex="0"><table class="po-table po-table--data po-table--{kind}">'
        f'<caption class="po-sr">{escape(region)}</caption>'
        f"<thead><tr>{head_cells}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def average_table(mu) -> str:
    rows = [(str(asset), [percent(value)]) for asset, value in mu.items()]
    return table(AVERAGE_REGION, "average", [AVERAGE_COLUMN], rows)


def covariance_table(cov) -> str:
    """The diagonal (each asset's variance) is shaded, so the matrix reads at a glance."""
    assets = [str(asset) for asset in cov.index]
    rows = [
        (
            assets[i],
            [
                (number(v, COVARIANCE_DECIMALS), "po-cov-diagonal")
                if i == j
                else number(v, COVARIANCE_DECIMALS)
                for j, v in enumerate(row)
            ],
        )
        for i, row in enumerate(cov.to_numpy())
    ]
    return table(COVARIANCE_REGION, "covariance", assets, rows)


def note(text: str) -> str:
    return f'<p class="po-table-note">{escape(text)}</p>'


def render(view) -> None:
    """view is a components.tabs.View."""
    inputs = cache.inputs_for(view.prices, view.rf, view.max_weight, view.covariance, view.types)

    st.markdown(INPUTS_INTRO)

    page.html(
        heading(AVERAGE_TITLE, AVERAGE_HELP, "average", view.links)
        + average_table(inputs.mu)
        + note(AVERAGE_NOTE)
    )
    page.html(
        heading(COVARIANCE_TITLE, COVARIANCE_HELP, "covariance", view.links)
        + covariance_table(inputs.cov)
        + note(COVARIANCE_READ)
        + note(COVARIANCE_SOURCE[view.covariance])
    )
    with st.container(key="po-chart-inputs-correlation"):
        page.html(heading(CORRELATION_TITLE, CORRELATION_HELP, "correlation", view.links))
        page.chart(
            risk_chart.correlation(correlation(inputs.cov)),
            "correlation-inputs",
            CORRELATION_ALT,
        )
        page.html(
            f'<p class="po-chart-note">{escape(CORRELATION_READ)}</p>'
            f'<p class="po-chart-note">{escape(CORRELATION_SOURCE[view.covariance])}</p>'
        )
