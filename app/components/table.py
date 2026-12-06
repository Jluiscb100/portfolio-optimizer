"""The comparison table: metrics as rows, the selected methods as columns.

A plain HTML <table> rather than st.dataframe, which cannot show the colored dots in the
headers, the brand's highlight or a sticky first column in this look.
"""

from html import escape

from components.page import html, info_control, learn_more
from labels import (
    HIGHLIGHT_NOTE,
    HIGHLIGHT_SECTION,
    METRICS,
    MORE_BELOW,
    SCROLL_HINT,
    SWIPE_HINT,
    TABLE_ROWS,
)
from optimizer.constraints import TOLERANCE
from optimizer.methods import METHODS

NO_VALUE = "–"  # a method with no result


def row_values(run, tail) -> dict[str, dict[str, float]]:
    """{method key: {metric key: value}} for the methods that solved, as the package gave them."""
    values = {}
    for result in run.results:
        var, cvar = tail[result.key]
        values[result.key] = {
            **{key: getattr(result, key) for key in METRICS if key not in ("var", "cvar")},
            "var": var,
            "cvar": cvar,
        }
    return values


def highlighted(metric_key: str, cells: dict[str, float]) -> set[str]:
    """Methods whose value is highlighted in this row.

    The most favorable unrounded value (by the metric's direction) decides; every method that
    shows the same text at the displayed precision is highlighted too, so a highlight never
    contradicts the numbers on screen. No direction, or no values, means no highlight.
    """
    metric = METRICS[metric_key]
    if metric.better is None or not cells:
        return set()
    pick = max if metric.better == "higher" else min
    shown = metric.show(pick(cells.values()))
    return {key for key, value in cells.items() if metric.show(value) == shown}


def info(metric_key: str, opens_up: bool, links: dict[str, str]) -> str:
    metric = METRICS[metric_key]
    return info_control(
        metric.label,
        metric.definition,
        f"po-def-{metric_key}",
        links.get(metric.section),
        opens_up,
    )


def head_row(first: str, methods) -> str:
    """The header cells: a name for the first column that only screen readers get, then each
    method with its color dot. Shared with the weights table."""
    return f'<th scope="col"><span class="po-sr">{escape(first)}</span></th>' + "".join(
        f'<th scope="col" class="po-method--{m.key}"><span class="po-dot"></span>'
        f"{escape(m.name)}</th>"
        for m in methods
    )


def swipe_hint(scroll: str = SCROLL_HINT, swipe: str = SWIPE_HINT) -> str:
    """The line under a table that may scroll sideways; by default the wording for a table with
    a column for each method. The stylesheet shows it, at any width, only while the table's
    frame can scroll sideways (a scroll timeline on the frame); where the browser has none the
    hint stays hidden, since no count of columns tells reliably whether a table overflows. Two
    wordings in one line: "Swipe" up to 640 px (the app's phone width), "Scroll" above it, each
    shown by a media query. One hint per block: the timeline is scoped to the block."""
    return (
        '<p class="po-swipe">'
        f'<span class="po-swipe__wide">{scroll}</span>'
        f'<span class="po-swipe__narrow">{swipe}</span></p>'
    )


def no_value() -> str:
    """The cell of a method with no result."""
    return f'<td class="po-table__none" aria-label="No result">{NO_VALUE}</td>'


def table(selected: list[str], values: dict[str, dict[str, float]], links: dict[str, str]) -> str:
    methods = [m for m in METHODS if m.key in selected]
    head = head_row("Metric", methods)
    body = []
    for row, metric_key in enumerate(TABLE_ROWS):
        metric = METRICS[metric_key]
        # Bubbles in the lower half open upward, so every one stays inside the table's frame.
        opens_up = row >= len(TABLE_ROWS) // 2 + 1
        label = info(metric_key, opens_up, links) + escape(metric.label)
        cells = {m.key: values[m.key][metric_key] for m in methods if m.key in values}
        marked = highlighted(metric_key, cells)
        tds = []
        for m in methods:
            if m.key not in cells:
                tds.append(no_value())
            else:
                css = ' class="po-hl"' if m.key in marked else ""
                tds.append(f"<td{css}>{metric.show(cells[m.key])}</td>")
        body.append(f'<tr><th scope="row">{label}</th>{"".join(tds)}</tr>')
    return (
        '<div class="po-table-wrap" role="region" aria-label="Comparison of the methods" '
        'tabindex="0"><table class="po-table">'
        '<caption class="po-sr">How the selected methods compare</caption>'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>" + swipe_hint()
    )


def method_note(method, text: str, failed: bool) -> str:
    kind = " po-method-note--failure" if failed else ""
    return (
        f'<p class="po-method-note po-method--{method.key}{kind}">'
        f'<span class="po-dot"></span><strong>{escape(method.name)}.</strong> '
        f"{escape(text)}</p>"
    )


def only_one_portfolio(n_assets: int, max_weight: float) -> bool:
    """Whether the rules leave a single possible portfolio: one asset, or a cap of exactly 1/N
    (every asset at the cap). Then every method lands on it and no weight can move."""
    return n_assets * max_weight <= 1 + TOLERANCE


def render(run, tail, selected: list[str], links: dict[str, str], max_weight: float) -> None:
    """run is a RunResult, tail maps a method key to its (VaR, CVaR), selected the keys shown,
    links the "Learn more" address of each Methodology section (address.methodology_links),
    max_weight the cap of this run (decimal)."""
    values = row_values(run, tail)
    by_key = {r.key: r for r in run.results}
    # Maximum Sharpe's note says its weights can move a lot; with a single possible portfolio
    # they cannot (H26 for one asset, F03 of the fifth review for a cap of 1/N).
    fixed = bool(run.results) and only_one_portfolio(len(run.results[0].weights), max_weight)
    notes = []
    for method in METHODS:
        if method.key not in selected:
            continue
        if method.key in run.failures:
            notes.append(method_note(method, run.failures[method.key], failed=True))
        elif by_key[method.key].note and not (method.key == "max_sharpe" and fixed):
            notes.append(method_note(method, by_key[method.key].note, failed=False))
    html(
        table(selected, values, links)
        + f'<p class="po-table-note">{HIGHLIGHT_NOTE}{learn_more(links.get(HIGHLIGHT_SECTION))}</p>'
        + (f'<div class="po-method-notes">{"".join(notes)}</div>' if notes else "")
        + f'<p class="po-more-below">{MORE_BELOW}</p>'
    )
