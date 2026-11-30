"""The Weights tab: a heatmap table, assets as rows and the selected methods as columns.

The same HTML table as the comparison table (its frame, header cells, sticky first column and
figures), with each cell shaded by its weight. The cell only states its weight (`--w`, a
fraction); the scale itself is in the stylesheet, one for every table.
"""

from html import escape

import streamlit as st

from components.page import html
from components.table import head_row, no_value
from labels import (
    WEIGHTS_FIRST_COLUMN,
    WEIGHTS_INTRO,
    WEIGHTS_REGION,
    WEIGHTS_SHADE,
    percent,
    prints_as_zero,
)
from optimizer.methods import METHODS


def cell(weight: float) -> str:
    if prints_as_zero(weight):  # said in the number; quieter, and no fill
        return f'<td class="po-heat po-heat--zero">{percent(weight)}</td>'
    return f'<td class="po-heat" style="--w: {weight:.4f}">{percent(weight)}</td>'


def table(assets: list[str], run, selected: list[str]) -> str:
    """assets in the order of the selection; run a RunResult; selected the method keys shown.
    A method with no result keeps its column, with dashes, as in the comparison table."""
    methods = [m for m in METHODS if m.key in selected]
    weights = {result.key: result.weights for result in run.results}
    body = []
    for asset in assets:
        cells = "".join(
            cell(weights[m.key][asset]) if m.key in weights else no_value() for m in methods
        )
        body.append(f'<tr><th scope="row">{escape(str(asset))}</th>{cells}</tr>')
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(WEIGHTS_REGION)}" '
        'tabindex="0"><table class="po-table po-table--weights">'
        f'<caption class="po-sr">{escape(WEIGHTS_REGION)}</caption>'
        f"<thead><tr>{head_row(WEIGHTS_FIRST_COLUMN, methods)}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table></div>"
    )


def render(view) -> None:
    """view is a components.tabs.View."""
    st.markdown(WEIGHTS_INTRO)
    html(
        table(list(view.prices.columns), view.run, view.selected)
        + f'<p class="po-table-note">{escape(WEIGHTS_SHADE)}</p>'
    )
