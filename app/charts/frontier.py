"""The efficient frontier with one point per selected method.

Every number comes from `optimizer.frontier.Frontier` and is written with the table's own
formatters, so the chart and the table print a value alike. Nothing is computed here beyond
where the axes start and end.

Next round (the random-portfolio cloud, the capital market line, the target-risk point): each
is one more trace added in `figure`, below the method points, behind its own checkbox.
"""

from html import escape

import pandas as pd
import plotly.graph_objects as go

from charts.theme import INK, METHOD_COLORS, SURFACE, apply, hover_row, percent_axis
from labels import FRONTIER_NAME, METRICS, TOP_HOLDINGS, percent, prints_as_zero

HEIGHT = 460
# Axes fit the line and the points with a margin; they do not start at zero, because the
# portfolios of one selection sit close together. They never show less than MIN_SPAN (two
# percentage points) either, so differences of a few hundredths of a point are not blown up.
MIN_SPAN = 0.02
PADDING = 0.12  # share of the span left free on each side
HOLDINGS_SHOWN = 3
HOVER_ROWS = ("expected_return", "volatility", "sharpe")  # the table's order


def axis_range(values: pd.Series) -> tuple[float, float]:
    low, high = values.min(), values.max()
    half = max(high - low, MIN_SPAN) * (0.5 + PADDING)
    middle = (low + high) / 2
    return middle - half, middle + half


def shown(row: pd.Series) -> list[str]:
    """Average return, volatility and Sharpe of a row, as the table prints them."""
    return [METRICS[key].show(row[key]) for key in HOVER_ROWS]


def holdings(weights: pd.Series) -> str:
    """The largest weights of one frontier point, one hover line each ("AAPL  30.0%"), so the
    box stays narrow enough for a phone."""
    top = weights.nlargest(HOLDINGS_SHOWN)
    return "<br>".join(
        hover_row(escape(str(asset)), percent(weight))
        for asset, weight in top.items()
        if not prints_as_zero(weight)
    )


def hover(titles: list[str], rows: list[str]) -> str:
    return "<br>".join([*(f"<b>{escape(t)}</b>" for t in titles), *rows]) + "<extra></extra>"


def figure(frontier, selected: list[str]) -> go.Figure:
    """frontier is an optimizer.frontier.Frontier; selected the method keys to draw."""
    points, methods = frontier.points, frontier.methods
    metric_rows = [
        hover_row(METRICS[key].label, f"%{{customdata[{i}]}}") for i, key in enumerate(HOVER_ROWS)
    ]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=points["volatility"],
            y=points["expected_return"],
            # A frontier of one point has no line: the point is drawn as a ring.
            mode="lines" if len(points) > 1 else "markers",
            name=FRONTIER_NAME,
            meta={"kind": "frontier"},
            line=dict(color=INK, width=2.5),
            marker=dict(symbol="circle-open", size=26, color=INK, line=dict(width=2)),
            customdata=[
                [*shown(points.loc[i]), holdings(frontier.weights.loc[i])] for i in points.index
            ],
            hovertemplate=hover(
                [FRONTIER_NAME], [*metric_rows, f"<i>{TOP_HOLDINGS}</i>", "%{customdata[3]}"]
            ),
        )
    )
    drawn = [k for k in methods.index if k in selected]
    figures = {k: shown(methods.loc[k]) for k in drawn}
    for key in drawn:
        row = methods.loc[key]
        # Methods that print the same three figures sit on the same spot, and only the last
        # one drawn can be pointed at: its box names them all (the table's rule for a tie).
        together = [methods.loc[k, "name"] for k in drawn if figures[k] == figures[key]]
        at = dict(x=[row["volatility"]], y=[row["expected_return"]], name=row["name"])
        color = METHOD_COLORS[key]
        fig.add_trace(  # a soft halo under the point
            go.Scatter(
                **at,
                mode="markers",
                meta={"kind": "halo", "key": key},
                marker=dict(size=28, color=color, opacity=0.16),
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                **at,
                mode="markers",
                meta={"kind": "method", "key": key},
                marker=dict(size=13, color=color, line=dict(color=SURFACE, width=2)),
                customdata=[figures[key]],
                hovertemplate=hover(together, metric_rows),
                hoverlabel=dict(bordercolor=color),
            )
        )
    # The axes depend on the line and on every method that solved, not on the selection, so
    # they stay still while methods are ticked and unticked.
    x_range = axis_range(pd.concat([points["volatility"], methods["volatility"]]))
    y_range = axis_range(pd.concat([points["expected_return"], methods["expected_return"]]))
    apply(fig)
    fig.update_layout(
        height=HEIGHT,
        showlegend=False,  # the legend is drawn by the page, above the chart
        margin=dict(l=8, r=16, t=16, b=8),
        hoverdistance=30,
        dragmode=False,
        xaxis=dict(
            title=dict(text=METRICS["volatility"].label, standoff=12),
            automargin=True,
            **percent_axis(*x_range),
        ),
        yaxis=dict(
            title=dict(text=METRICS["expected_return"].label, standoff=8),
            automargin=True,
            **percent_axis(*y_range),
        ),
    )
    return fig
