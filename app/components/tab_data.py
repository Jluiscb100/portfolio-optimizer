"""The Data tab: each asset on its own, and the daily prices and returns, with CSV downloads.

Everything here is the package's: the returns are `daily_returns` of the prices every other tab
uses, and the statistics are `asset_statistics` of those returns, annualized with the package's
rule for the selection's types (`annualization_factor`, the one the inputs apply). The
volatility is always the sample one, whatever the estimator, and the screen says so (owner's
decision of 2 Dec).

The statistics are a plain HTML table like the others (sticky asset column on phones). Its
columns' definitions sit in a row of info controls above it, not in the headers: a bubble in a
header would be cut by the table's scrolling frame. The prices and returns can run to thousands
of rows, so they are `st.dataframe` grids in closed blocks that send only the rows in view.

One CSV file per table, because the three have different shapes. Each button builds its file
only when it is clicked, and the click does not rerun the page, so nothing on it changes. The
files hold the numbers at full precision.
"""

from html import escape

import pandas as pd
import streamlit as st

from components import page
from components.table import swipe_hint
from labels import (
    CSV_ASSET,
    CSV_DATE,
    CSV_NAME,
    CSV_RISK_FREE,
    CSV_STATS_COLUMNS,
    DATA_INTRO,
    DATA_SECTIONS,
    DATE_COLUMN,
    DOWNLOAD_PRICES,
    DOWNLOAD_RETURNS,
    DOWNLOAD_STATS,
    NOT_AVAILABLE,
    PRICES_TABLE,
    RETURNS_TABLE,
    SCROLL_HINT_COLUMNS,
    SERIES_HELP,
    SERIES_INTRO,
    SERIES_TITLE,
    STATS_COLUMNS,
    STATS_FIRST_COLUMN,
    STATS_HELP,
    STATS_KEYS,
    STATS_LEDOIT_WOLF,
    STATS_NAME_COLUMN,
    STATS_NOTE,
    STATS_REGION,
    STATS_SAMPLE,
    STATS_TITLE,
    SWIPE_HINT_COLUMNS,
    file_name,
    number,
    percent,
)
from optimizer.estimators import annualization_factor, asset_statistics, daily_returns

GRID_HEIGHT = 360  # px: about ten rows, the rest scrolls inside the grid
DOWNLOAD_ICON = ":material/download:"


def cell(key: str, value: float) -> str:
    """A statistic as the table prints it; a missing one (the package's NaN) as n/a."""
    if pd.isna(value):
        return f'<td class="po-table__none">{NOT_AVAILABLE}</td>'
    column = STATS_COLUMNS[key]
    if column.is_percent:
        return f"<td>{percent(value, column.decimals)}</td>"
    return f"<td>{number(value, column.decimals)}</td>"


def keys(links: dict[str, str]) -> str:
    """The row of info controls above the table, one per column, each with its definition."""
    href = links.get(DATA_SECTIONS["statistics"])

    def key_item(key: str, column) -> str:
        info = page.info_control(column.label, column.definition, f"po-def-data-{key}", href)
        return f'<span class="po-data-key">{info}{escape(column.label)}</span>'

    items = "".join(key_item(key, c) for key, c in STATS_COLUMNS.items())
    return (
        f'<div class="po-data-keys"><span class="po-data-keys__label">{escape(STATS_KEYS)}'
        f"</span>{items}</div>"
    )


def asset_name(name: str) -> str:
    """The name in small type under the ticker: in the statistics table on phones only, where
    the Name column is hidden so that only the Asset column stays frozen (style.css); the Weights
    table shows it at every width."""
    return f'<span class="po-asset-name">{escape(name)}</span>' if name else ""


def stats_table(stats: pd.DataFrame, names: dict[str, str]) -> str:
    """names: PriceData.names. The Name column follows the ticker; a ticker the data layer has
    no name for gets an empty cell, never a guess. The name also sits under the ticker, for
    phones."""
    head = (
        f'<th scope="col">{escape(STATS_FIRST_COLUMN)}</th>'
        f'<th scope="col" class="po-table__name-head">{escape(STATS_NAME_COLUMN)}</th>'
        + "".join(f'<th scope="col">{escape(c.label)}</th>' for c in STATS_COLUMNS.values())
    )
    body = "".join(
        f'<tr><th scope="row">{escape(str(asset))}{asset_name(names.get(asset, ""))}</th>'
        f'<td class="po-table__text">{escape(names.get(asset, ""))}</td>'
        + "".join(cell(key, row[key]) for key in STATS_COLUMNS)
        + "</tr>"
        for asset, row in stats.iterrows()
    )
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(STATS_REGION)}" '
        'tabindex="0"><table class="po-table po-table--data">'
        f'<caption class="po-sr">{escape(STATS_REGION)}</caption>'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
        + swipe_hint(SCROLL_HINT_COLUMNS, SWIPE_HINT_COLUMNS)
    )


def stats_csv(stats: pd.DataFrame, rf: float, names: dict[str, str]) -> str:
    """The statistics as the package gave them, at full precision, with the rate the Sharpe
    ratios used; a missing value is an empty field. The name column is the screen table's own
    (same names, empty where there is none), right after the asset."""
    table = stats[list(CSV_STATS_COLUMNS)].rename(columns=CSV_STATS_COLUMNS)
    table.insert(0, CSV_NAME, [names.get(asset, "") for asset in table.index])
    table[CSV_RISK_FREE] = rf
    return table.rename_axis(CSV_ASSET).to_csv()


def series_csv(frame: pd.DataFrame) -> str:
    """Prices or returns, one row per date (2026-11-30), at full precision."""
    return frame.rename_axis(CSV_DATE).to_csv(date_format="%Y-%m-%d")


def grid(frame: pd.DataFrame, as_percent: bool) -> None:
    """A scrolling grid with the dates pinned on the left. Returns print as percentages with
    two decimals; prices with two, or six for an asset priced below 1. Printf formats, because
    the grid's named formats follow the browser's language ("3,16 %") and the page is in
    English; so returns are shown times 100 (the files hold them as fractions)."""

    def number_format(column: str) -> str:
        if as_percent:
            return "%.2f%%"
        return "%.2f" if frame[column].min() >= 1 else "%.6f"

    config = {"_index": st.column_config.DateColumn(DATE_COLUMN, format="YYYY-MM-DD")}
    config |= {c: st.column_config.NumberColumn(format=number_format(c)) for c in frame.columns}
    shown = frame * 100 if as_percent else frame
    st.dataframe(shown, height=GRID_HEIGHT, column_config=config, lazy=True)


def download(label: str, content, name: str, key: str) -> None:
    """content is a function that builds the file: it runs only on a click, and the click
    does not rerun the page."""
    st.download_button(
        label,
        data=content,
        file_name=name,
        mime="text/csv",
        key=key,
        on_click="ignore",
        icon=DOWNLOAD_ICON,
    )


def render(view) -> None:
    """view is a components.tabs.View."""
    prices = view.prices
    returns = daily_returns(prices)
    stats = asset_statistics(returns, view.rf, annualization_factor(dict(view.types)))
    start, end = prices.index[0], prices.index[-1]

    st.markdown(DATA_INTRO)

    chosen = STATS_LEDOIT_WOLF if view.covariance == "ledoit_wolf" else STATS_SAMPLE
    note = f"{STATS_NOTE} {chosen}"
    page.html(
        page.block_heading(
            STATS_TITLE,
            STATS_HELP,
            "po-def-data-statistics",
            view.links.get(DATA_SECTIONS["statistics"]),
        )
        + keys(view.links)
        + stats_table(stats, view.names)
        + f'<p class="po-table-note">{escape(note)}</p>'
    )
    download(
        DOWNLOAD_STATS,
        lambda: stats_csv(stats, view.rf, view.names),
        file_name("statistics", start, end),
        "po-download-statistics",
    )

    page.html(
        page.block_heading(
            SERIES_TITLE, SERIES_HELP, "po-def-data-series", view.links.get(DATA_SECTIONS["series"])
        )
        + f'<p class="po-block-intro">{escape(SERIES_INTRO)}</p>'
    )
    with st.expander(PRICES_TABLE):
        grid(prices, as_percent=False)
    with st.expander(RETURNS_TABLE):
        grid(returns, as_percent=True)
    with st.container(horizontal=True, key="po-downloads"):
        download(
            DOWNLOAD_PRICES,
            lambda: series_csv(prices),
            file_name("prices", start, end),
            "po-download-prices",
        )
        download(
            DOWNLOAD_RETURNS,
            lambda: series_csv(returns),
            file_name("returns", start, end),
            "po-download-returns",
        )
