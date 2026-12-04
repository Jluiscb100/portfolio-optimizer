"""The Weights tab: a heatmap table, assets as rows and the selected methods as columns.

The same HTML table as the comparison table (its frame, header cells, sticky first column and
figures), with each cell shaded by its weight. The table states the max weight per asset
(`--cap`) and each cell its weight (`--w`), both as fractions; the scale itself, weight over
cap, is in the stylesheet.
"""

from html import escape

import pandas as pd
import streamlit as st

from components.page import html
from components.tab_data import asset_name, download
from components.table import head_row, no_value, swipe_hint
from labels import (
    CSV_ASSET,
    DOWNLOAD_WEIGHTS,
    WEIGHTS_FIRST_COLUMN,
    WEIGHTS_INTRO,
    WEIGHTS_REGION,
    file_name,
    percent,
    prints_as_zero,
    weights_shade,
)
from optimizer.methods import METHODS


def cell(weight: float) -> str:
    if prints_as_zero(weight):  # said in the number; quieter, and no fill
        return f'<td class="po-heat po-heat--zero">{percent(weight)}</td>'
    return f'<td class="po-heat" style="--w: {weight:.4f}">{percent(weight)}</td>'


def table(
    assets: list[str], run, selected: list[str], cap: float, names: dict[str, str] | None = None
) -> str:
    """assets in the order of the selection; run a RunResult; selected the method keys shown;
    cap the max weight per asset, where the shade is strongest; names PriceData.names: a
    ticker with a name has it in small type under it, one without shows nothing extra. A method
    with no result keeps its column, with dashes, as in the comparison table."""
    names = names or {}
    methods = [m for m in METHODS if m.key in selected]
    weights = {result.key: result.weights for result in run.results}
    body = []
    for asset in assets:
        cells = "".join(
            cell(weights[m.key][asset]) if m.key in weights else no_value() for m in methods
        )
        body.append(
            f'<tr><th scope="row">{escape(str(asset))}{asset_name(names.get(asset, ""))}</th>'
            f"{cells}</tr>"
        )
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(WEIGHTS_REGION)}" '
        f'tabindex="0"><table class="po-table po-table--weights" style="--cap: {cap:.4f}">'
        f'<caption class="po-sr">{escape(WEIGHTS_REGION)}</caption>'
        f"<thead><tr>{head_row(WEIGHTS_FIRST_COLUMN, methods)}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody></table></div>" + swipe_hint()
    )


def weights_csv(assets: list[str], run, selected: list[str]) -> str:
    """The table's weights as the package gave them, one column per ticked method."""
    weights = {result.key: result.weights for result in run.results}
    frame = pd.DataFrame(
        {
            m.key: [weights[m.key][a] for a in assets] if m.key in weights else None
            for m in METHODS
            if m.key in selected
        },
        index=assets,
    )
    return frame.rename_axis(CSV_ASSET).to_csv()


def render(view) -> None:
    """view is a components.tabs.View."""
    st.markdown(WEIGHTS_INTRO)
    html(
        table(list(view.prices.columns), view.run, view.selected, view.max_weight, view.names)
        + f'<p class="po-table-note">{escape(weights_shade(view.max_weight))}</p>'
    )
    assets = list(view.prices.columns)
    download(
        DOWNLOAD_WEIGHTS,
        lambda: weights_csv(assets, view.run, view.selected),
        file_name("weights", view.prices.index[0], view.prices.index[-1]),
        "po-download-weights",
    )
