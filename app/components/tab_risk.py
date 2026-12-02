"""The Risk tab: concentration, risk contribution and correlation, for the ticked methods.

Concentration is a table like the comparison table (metrics as rows, methods as columns, a
method with no result keeps its column with dashes). Risk contribution is a dot plot (see
charts/risk.py) with its figures also as a table in a closed block, for readers who cannot
hover. The correlation heatmap is computed by the package from the covariance the methods
used, so it follows the estimator chosen in the sidebar. VaR and CVaR are in the comparison
table and are not repeated here (owner's decision of 2 Dec).
"""

from html import escape

import streamlit as st

import cache
from charts import risk as risk_chart
from components import page
from components.table import head_row, method_note, no_value
from labels import (
    CONCENTRATION_HELP,
    CONCENTRATION_REGION,
    CONCENTRATION_ROWS,
    CONCENTRATION_TITLE,
    CONTRIBUTION_ALT,
    CONTRIBUTION_HEDGE,
    CONTRIBUTION_HELP,
    CONTRIBUTION_INTRO,
    CONTRIBUTION_NONE,
    CONTRIBUTION_REGION,
    CONTRIBUTION_TABLE,
    CONTRIBUTION_TITLE,
    CORRELATION_ALT,
    CORRELATION_HELP,
    CORRELATION_READ,
    CORRELATION_SOURCE,
    CORRELATION_TITLE,
    METRICS,
    RISK_INTRO,
    RISK_SECTIONS,
    WEIGHTS_FIRST_COLUMN,
    percent,
    prints_as_zero,
)
from optimizer.methods import METHODS
from optimizer.metrics import correlation


def heading(title: str, definition: str, block: str, links: dict[str, str]) -> str:
    """A block's heading with its info control: the one-line definition and "Learn more".

    Not an h3: Streamlit gives every markdown heading an id from its text, and these titles
    are also Methodology headings, so a link to that section would find this one first, in its
    hidden tab. A heading role keeps it a heading for assistive technology, with no id."""
    info = page.info_control(
        title, definition, f"po-def-risk-{block}", links.get(RISK_SECTIONS[block])
    )
    return (
        f'<div class="po-risk-head"><div class="po-risk-title" role="heading" aria-level="3">'
        f"{escape(title)}</div>{info}</div>"
    )


def concentration_table(methods, by_key: dict, links: dict[str, str]) -> str:
    """methods the ticked ones, in the fixed order; by_key their results, by method key. Each
    row's key is also the PortfolioResult field it prints."""
    body = []
    for metric_key in CONCENTRATION_ROWS:
        metric = METRICS[metric_key]
        info = page.info_control(
            metric.label,
            metric.definition,
            f"po-def-risk-{metric_key}",
            links.get(metric.section),
            opens_up=metric_key == CONCENTRATION_ROWS[-1],
        )
        cells = "".join(
            f"<td>{metric.show(getattr(by_key[m.key], metric_key))}</td>"
            if m.key in by_key
            else no_value()
            for m in methods
        )
        body.append(f'<tr><th scope="row">{info}{escape(metric.label)}</th>{cells}</tr>')
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(CONCENTRATION_REGION)}" '
        'tabindex="0"><table class="po-table po-table--risk">'
        f'<caption class="po-sr">{escape(CONCENTRATION_REGION)}</caption>'
        f"<thead><tr>{head_row('Metric', methods)}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table></div>"
    )


def shares_table(assets: list[str], methods, by_key: dict) -> str:
    """The share of risk of each asset under each ticked method, as the chart's hover prints
    it; a method with no result keeps its column, with dashes."""
    body = []
    for asset in assets:
        cells = "".join(
            f"<td>{percent(by_key[m.key].risk_contribution[asset])}</td>"
            if m.key in by_key
            else no_value()
            for m in methods
        )
        body.append(f'<tr><th scope="row">{escape(str(asset))}</th>{cells}</tr>')
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(CONTRIBUTION_REGION)}" '
        'tabindex="0"><table class="po-table po-table--weights">'
        f'<caption class="po-sr">{escape(CONTRIBUTION_REGION)}</caption>'
        f"<thead><tr>{head_row(WEIGHTS_FIRST_COLUMN, methods)}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table></div>"
    )


def hedged(results) -> bool:
    """Whether any share drawn is below zero as printed (a share that prints as 0.0% is not
    said to be negative)."""
    return any(
        share < 0 and not prints_as_zero(share)
        for result in results
        for share in result.risk_contribution
    )


def note(text: str, href: str | None = None) -> str:
    return f'<p class="po-chart-note">{escape(text)}{page.learn_more(href)}</p>'


def render(view) -> None:
    """view is a components.tabs.View."""
    assets = list(view.prices.columns)
    methods = [m for m in METHODS if m.key in view.selected]
    by_key = {r.key: r for r in view.run.results if r.key in view.selected}
    drawn = [by_key[m.key] for m in methods if m.key in by_key]

    st.markdown(RISK_INTRO)

    page.html(
        heading(CONCENTRATION_TITLE, CONCENTRATION_HELP, "concentration", view.links)
        + concentration_table(methods, by_key, view.links)
    )

    with st.container(key="po-chart-risk"):
        top = heading(CONTRIBUTION_TITLE, CONTRIBUTION_HELP, "contribution", view.links)
        if not drawn:  # every ticked method failed: say so, with each one's reason (review B2)
            reasons = "".join(
                method_note(m, view.run.failures[m.key], failed=True) for m in methods
            )
            page.html(
                top
                + f'<p class="po-risk-intro">{escape(CONTRIBUTION_NONE)}</p>'
                + f'<div class="po-method-notes">{reasons}</div>'
            )
        else:
            page.html(top + f'<p class="po-risk-intro">{escape(CONTRIBUTION_INTRO)}</p>')
            names = {m.key: m.name for m in methods}
            page.legend([(r.key, names[r.key]) for r in drawn])
            page.chart(risk_chart.contribution(assets, drawn, names), "risk", CONTRIBUTION_ALT)
        if hedged(drawn):
            page.html(note(CONTRIBUTION_HEDGE, view.links.get(RISK_SECTIONS["contribution"])))
    with st.expander(CONTRIBUTION_TABLE):
        page.html(shares_table(assets, methods, by_key))

    inputs = cache.inputs_for(view.prices, view.rf, view.max_weight, view.covariance, view.types)
    with st.container(key="po-chart-correlation"):
        page.html(heading(CORRELATION_TITLE, CORRELATION_HELP, "correlation", view.links))
        page.chart(risk_chart.correlation(correlation(inputs.cov)), "correlation", CORRELATION_ALT)
        page.html(note(CORRELATION_READ) + note(CORRELATION_SOURCE[view.covariance]))
