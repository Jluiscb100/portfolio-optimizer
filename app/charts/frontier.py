"""The efficient frontier with one point per selected method, and its optional layers.

Every number comes from the package (`optimizer.frontier`: Frontier, Cloud, CapitalMarketLine,
TargetRisk) and is written with the table's own formatters, so the chart and the table print a
value alike. Nothing is computed here beyond where the axes start and end, where a ticker's
label fits, and each single asset's volatility, the square root of its own variance in the
package's covariance (`asset_points`).

Drawn from the bottom up: the random portfolios, the capital market line, the single assets,
the frontier, the method points, the markers of the chosen volatility. The layers are quiet and
in ink or a neutral, never in a method color.
"""

from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from charts.theme import (
    HEADING_FONT,
    INK,
    LINE,
    METHOD_COLORS,
    SECONDARY,
    SPIKES,
    SURFACE,
    apply,
    hover_row,
    hover_title,
    percent_axis,
)
from labels import (
    FRONTIER_NAME,
    LAYER_CLOUD,
    LAYER_LINE,
    LAYER_SINGLE,
    METRICS,
    RISK_FREE_NAME,
    TARGET_CASH,
    TARGET_NAMES,
    TOP_HOLDINGS,
    percent,
    prints_as_zero,
    shared_sign,
)

HEIGHT = 460
# Axes fit what is drawn (the line, every solved method and the layers that are on) with a
# margin; they do not start at zero unless the capital market line is on, because the
# portfolios of one selection sit close together. They never show less than MIN_SPAN (two
# percentage points) either, so differences of a few hundredths of a point are not blown up.
MIN_SPAN = 0.02
MIN_STRETCH = 0.02  # the shortest stretch of a line worth drawing, as a share of its axis
PADDING = 0.12  # share of the span left free on each side
HOLDINGS_SHOWN = 3
HOVER_ROWS = ("expected_return", "volatility", "sharpe")  # the table's order
RATE_DECIMALS = 2  # the risk-free rate, as its slider shows it


def axis_range(values: pd.Series) -> tuple[float, float]:
    low, high = values.min(), values.max()
    half = max(high - low, MIN_SPAN) * (0.5 + PADDING)
    middle = (low + high) / 2
    return middle - half, middle + half


def shown(row: pd.Series) -> list[str]:
    """Average return, volatility and Sharpe of a row, as the table prints them."""
    return [METRICS[key].show(row[key]) for key in HOVER_ROWS]


def top_holdings(weights: pd.Series) -> list[tuple[str, str]]:
    """The largest weights of one portfolio as (asset, printed weight), leaving out any that
    prints as zero."""
    top = weights.nlargest(HOLDINGS_SHOWN)
    return [(str(asset), percent(w)) for asset, w in top.items() if not prints_as_zero(w)]


def holdings(weights: pd.Series) -> str:
    """The largest weights of one frontier point, one hover line each ("AAPL  30.0%"), so the
    box stays narrow enough for a phone."""
    return "<br>".join(hover_row(escape(asset), weight) for asset, weight in top_holdings(weights))


def draws(fig: go.Figure, kind: str) -> bool:
    """Whether a figure built here holds a trace of that kind ("cml-theory", "target"...), so
    what the page says about the chart goes by what the chart draws."""
    return any(trace.meta["kind"] == kind for trace in fig.data)


def title_lines(titles: list[tuple[str, str]]) -> str:
    """The title of a hover box: one line per (name, dot color or "")."""
    return "<br>".join(hover_title(escape(name), color) for name, color in titles)


def hover(titles: list[tuple[str, str]], rows: list[str]) -> str:
    """A hover box: one title line per (name, dot color or ""), then the rows."""
    return "<br>".join([title_lines(titles), *rows]) + "<extra></extra>"


def shared_points(frontier, selected: list[str]) -> list[list[str]]:
    """Groups of two or more drawn methods that print the same three figures, so they sit on
    one spot of the chart and only the last one drawn can be seen (the table's rule for a
    tie). Method keys, in the fixed order."""
    groups = {}
    for key in frontier.methods.index:
        if key in selected:
            groups.setdefault(tuple(shown(frontier.methods.loc[key])), []).append(key)
    return [keys for keys in groups.values() if len(keys) > 1]


def cloud_trace(cloud) -> go.Scatter:
    """The random portfolios: small pale dots under everything, with no hover (thousands of
    hover targets would compete with the methods and slow the pointer down)."""
    return go.Scatter(
        x=cloud.points["volatility"],
        y=cloud.points["expected_return"],
        mode="markers",
        name=LAYER_CLOUD,
        uid="cloud",
        meta={"kind": "cloud"},
        marker=dict(size=4, color=LINE, opacity=0.9),
        hoverinfo="skip",
    )


def asset_points(inputs) -> pd.DataFrame:
    """Each asset held on its own, from the inputs the chart's portfolios are measured with
    (`optimizer.estimators.Inputs`): its average return is its own in `mu`, its volatility the
    square root of its own variance in `cov`, so it follows the chosen estimator. One row per
    asset, in the inputs' order."""
    return pd.DataFrame(
        {
            "volatility": np.sqrt(np.diag(inputs.cov.to_numpy())),
            "expected_return": inputs.mu.to_numpy(),
        },
        index=inputs.mu.index,
    )


# The tickers drawn beside the single assets. Like the heatmap's figures (charts/risk.py), they
# are drawn only for a few assets: with more, hover says them. A label that would cover one
# already drawn is left to the hover too. The chart's plot is about PLOT_HEIGHT pixels tall at
# any width and at least LABEL_PLOT_WIDTH wide on a desktop; at phone width the stylesheet hides
# the labels (.st-key-po-chart-frontier g.textpoint) and a tap on a dot says it.
LABELS_UP_TO = 12
LABEL_SIZE = 11  # font size in pixels
LABEL_CHAR_WIDTH = 7.5  # pixels per character at that size, a capital letter's width
LABEL_HEIGHT = 15  # pixels, with a little air
LABEL_PLOT_WIDTH = 560


def asset_labels(points: pd.DataFrame, x_span: float, y_span: float) -> list[str]:
    """The ticker drawn above each single asset, or "" where none is drawn: none with more than
    LABELS_UP_TO assets, and, in the assets' order, none whose box would overlap a label
    already drawn, on axes that span `x_span` and `y_span`."""
    if len(points) > LABELS_UP_TO:
        return [""] * len(points)
    placed, texts = [], []
    for asset, row in points.iterrows():
        x = row["volatility"] / x_span * LABEL_PLOT_WIDTH
        y = row["expected_return"] / y_span * PLOT_HEIGHT
        width = len(str(asset)) * LABEL_CHAR_WIDTH
        free = all(
            abs(x - x2) >= (width + w2) / 2 or abs(y - y2) >= LABEL_HEIGHT for x2, y2, w2 in placed
        )
        if free:
            placed.append((x, y, width))
        texts.append(str(asset) if free else "")
    return texts


def asset_trace(points: pd.DataFrame, names: dict, x_span: float, y_span: float) -> go.Scatter:
    """The single assets: grey dots with a pale fill and a grey ring, so they cannot be taken
    for a method's dot (equal weight is a filled grey dot), the ticker above a few of them
    (`asset_labels`) and in every hover box, with the company or fund name when the data layer
    has one (`PriceData.names`)."""

    def title(asset: str) -> str:
        name = names.get(asset)
        return hover_title(escape(asset)) + (
            f'<br><span style="color:{SECONDARY}">{escape(name)}</span>' if name else ""
        )

    rows = [
        hover_row(METRICS[key].label, f"%{{customdata[{i}]}}")
        for i, key in enumerate(("expected_return", "volatility"), start=1)  # 0 is the title
    ]
    return go.Scatter(
        x=points["volatility"],
        y=points["expected_return"],
        mode="markers+text",
        name=LAYER_SINGLE,
        uid="assets",
        meta={"kind": "asset"},
        marker=dict(size=9, color=LINE, line=dict(color=SECONDARY, width=1.5)),
        text=asset_labels(points, x_span, y_span),
        textposition="top center",
        textfont=dict(size=LABEL_SIZE, color=SECONDARY),
        customdata=[
            [
                title(str(asset)),
                METRICS["expected_return"].show(row["expected_return"]),
                METRICS["volatility"].show(row["volatility"]),
            ]
            for asset, row in points.iterrows()
        ],
        hovertemplate="%{customdata[0]}<br>" + "<br>".join(rows) + "<extra></extra>",
    )


def line_traces(line, x_span: float) -> list[go.Scatter]:
    """The capital market line: solid from the risk-free rate to the maximum-Sharpe portfolio
    (mixes of cash and that portfolio), dashed and lighter beyond it (theory: it would need
    borrowing), and a small ring where it starts, at zero volatility. The dashed stretch is
    left out when it would have no length to see: shorter than MIN_STRETCH of the volatility
    axis, whose span is `x_span` (always so when the frontier is one point, because the line
    then ends at the maximum-Sharpe portfolio)."""
    at = line.points
    start = at.loc["risk_free"]
    length = at.loc["end", "volatility"] - at.loc["tangency", "volatility"]

    def stretch(rows: list[str], kind: str, **style) -> go.Scatter:
        return go.Scatter(
            x=at.loc[rows, "volatility"],
            y=at.loc[rows, "expected_return"],
            mode="lines",
            name=LAYER_LINE,
            uid=kind,
            meta={"kind": kind},
            hoverinfo="skip",
            **style,
        )

    rate = [
        hover_row(
            METRICS["expected_return"].label, percent(start["expected_return"], RATE_DECIMALS)
        ),
        hover_row(METRICS["volatility"].label, METRICS["volatility"].show(start["volatility"])),
    ]
    theory = stretch(
        ["tangency", "end"], "cml-theory", line=dict(color=INK, width=1.5, dash="dash"), opacity=0.4
    )
    return [
        *([theory] if length > MIN_STRETCH * x_span else []),
        stretch(["risk_free", "tangency"], "cml", line=dict(color=INK, width=1.5), opacity=0.7),
        go.Scatter(
            x=[start["volatility"]],
            y=[start["expected_return"]],
            mode="markers",
            name=RISK_FREE_NAME,
            uid="risk-free",
            meta={"kind": "risk-free"},
            marker=dict(size=9, color=SURFACE, line=dict(color=INK, width=1.5)),
            hovertemplate=hover([(RISK_FREE_NAME, "")], rate),
        ),
    ]


# The two answers for a chosen volatility: diamonds in ink, so they cannot be taken for a
# method's dot. The mix with cash is filled, the fully invested one is open.
TARGET_MARKERS = {
    "with_cash": dict(color=INK, line=dict(color=SURFACE, width=2)),
    "fully_invested": dict(color=SURFACE, line=dict(color=INK, width=2)),
}
TARGET_SIZE = 14
# A diamond is about 1.3 times its size from tip to tip. The two answers share a volatility, so
# they overlap when their returns are closer than that on the chart, whose plot is about
# PLOT_HEIGHT pixels tall at any screen width (HEIGHT less the margins and the axis labels).
DIAMOND_HEIGHT = 1.3
PLOT_HEIGHT = HEIGHT - 80
# When they overlap neither is moved, so each stays at its true place: the open diamond is
# drawn larger and underneath, the filled one smaller and on top, a diamond inside a diamond.
NESTED = {"fully_invested": 20, "with_cash": 9}


def targets_overlap(target: pd.DataFrame, y_span: float) -> bool:
    """Whether the two markers of a chosen volatility would cover each other on a return axis
    that spans `y_span`."""
    if len(target) < 2:
        return False
    apart = abs(target["expected_return"].iloc[0] - target["expected_return"].iloc[1])
    return apart / y_span * PLOT_HEIGHT < TARGET_SIZE * DIAMOND_HEIGHT


def target_traces(target: pd.DataFrame, y_span: float) -> list[go.Scatter]:
    """target: the rows of `TargetRisk.points` to mark (with_cash, fully_invested); y_span the
    span of the return axis, which decides whether the two overlap (see NESTED)."""
    nested = targets_overlap(target, y_span)
    if nested:
        target = target.loc[list(NESTED)]  # the larger, open one first: underneath
    rows = [
        hover_row(METRICS["expected_return"].label, "%{customdata[0]}"),
        hover_row(METRICS["volatility"].label, "%{customdata[1]}"),
        hover_row(TARGET_CASH, "%{customdata[2]}"),
    ]
    return [
        go.Scatter(
            x=[row["volatility"]],
            y=[row["expected_return"]],
            mode="markers",
            name=TARGET_NAMES[key],
            uid=f"target-{key}",
            meta={"kind": "target", "key": key},
            marker=dict(
                symbol="diamond",
                size=NESTED[key] if nested else TARGET_SIZE,
                **TARGET_MARKERS[key],
            ),
            customdata=[
                [
                    METRICS["expected_return"].show(row["expected_return"]),
                    METRICS["volatility"].show(row["volatility"]),
                    percent(row["cash"]),
                ]
            ],
            hovertemplate=hover([(TARGET_NAMES[key], "")], rows),
        )
        for key, row in target.iterrows()
    ]


def figure(
    frontier,
    selected: list[str],
    weights: dict,
    cloud=None,
    line=None,
    target=None,
    assets=None,
    names=None,
) -> go.Figure:
    """frontier is an optimizer.frontier.Frontier; selected the method keys to draw; weights
    each method's weights by method key (`PortfolioResult.weights`), for the largest holdings
    in its hover box.

    The layers, each drawn only when given: cloud, an optimizer.frontier.Cloud; line, a
    CapitalMarketLine that has points; target, the rows of `TargetRisk.points` to mark;
    assets, the single assets (`asset_points`), with names, `PriceData.names`, for their hover.
    """
    points, methods = frontier.points, frontier.methods
    metric_rows = [
        hover_row(METRICS[key].label, f"%{{customdata[{i}]}}") for i, key in enumerate(HOVER_ROWS)
    ]
    # The axes depend on the line, on every method that solved and on the layers that are on,
    # never on the method selection, so they stay still while methods are ticked and unticked.
    layers = [layer.points for layer in (cloud, line) if layer is not None]
    layers += [frame for frame in (target, assets) if frame is not None]
    x_range = axis_range(pd.concat(frame["volatility"] for frame in [points, methods, *layers]))
    y_range = axis_range(
        pd.concat(frame["expected_return"] for frame in [points, methods, *layers])
    )
    drawn = [k for k in methods.index if k in selected]
    figures = {k: shown(methods.loc[k]) for k in drawn}
    holdings_rows = [f"<i>{TOP_HOLDINGS}</i>", "%{customdata[3]}"]

    def named_like(figs: list[str]) -> list[tuple[str, str]]:
        """The drawn methods that print these three figures, as (name, dot color): they sit on
        one spot, and the box there names them all (the table's rule for a tie)."""
        return [(methods.loc[k, "name"], METHOD_COLORS[k]) for k in drawn if figures[k] == figs]

    fig = go.Figure()
    if cloud is not None:
        fig.add_trace(cloud_trace(cloud))
    if line is not None:
        fig.add_traces(line_traces(line, x_range[1] - x_range[0]))
    if assets is not None:
        fig.add_trace(
            asset_trace(assets, names or {}, x_range[1] - x_range[0], y_range[1] - y_range[0])
        )
    # A point of the line that prints the figures of a drawn method is that method's point (the
    # minimum-variance and the maximum-Sharpe portfolios are on the line): its box is titled with
    # the method's name, not the line's, whichever of the two the pointer picks (H14). The title
    # is part of each point's data for that reason.
    fig.add_trace(
        go.Scatter(
            x=points["volatility"],
            y=points["expected_return"],
            # A frontier of one point has no line: the point is drawn as a ring.
            mode="lines" if len(points) > 1 else "markers",
            name=FRONTIER_NAME,
            uid="frontier",
            meta={"kind": "frontier"},
            line=dict(color=INK, width=2.5),
            marker=dict(symbol="circle-open", size=26, color=INK, line=dict(width=2)),
            customdata=[
                [
                    *shown(points.loc[i]),
                    holdings(frontier.weights.loc[i]),
                    title_lines(named_like(shown(points.loc[i])) or [(FRONTIER_NAME, "")]),
                ]
                for i in points.index
            ],
            hovertemplate="%{customdata[4]}<br>"
            + "<br>".join([*metric_rows, *holdings_rows])
            + "<extra></extra>",
        )
    )
    for key in drawn:
        row = methods.loc[key]
        together = named_like(figures[key])
        at = dict(x=[row["volatility"]], y=[row["expected_return"]], name=row["name"])
        color = METHOD_COLORS[key]
        fig.add_trace(  # a soft halo under the point
            go.Scatter(
                **at,
                mode="markers",
                uid=f"halo-{key}",
                meta={"kind": "halo", "key": key},
                marker=dict(size=28, color=color, opacity=0.16),
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                **at,
                mode="markers",
                uid=f"method-{key}",
                meta={"kind": "method", "key": key},
                marker=dict(size=13, color=color, line=dict(color=SURFACE, width=2)),
                customdata=[[*figures[key], holdings(weights[key])]],
                hovertemplate=hover(together, [*metric_rows, *holdings_rows]),
            )
        )
    # A small count beside a point that several methods share, in ink: it says how many dots
    # are there, not which is ahead.
    for keys in shared_points(frontier, selected):
        spot = methods.loc[keys[-1]]
        fig.add_annotation(
            x=spot["volatility"],
            y=spot["expected_return"],
            text=f"<b>{shared_sign(len(keys))}</b>",
            name="shared",
            showarrow=False,
            xanchor="left",
            yanchor="bottom",
            xshift=11,
            yshift=7,
            font=dict(family=HEADING_FONT, size=13, color=INK),
        )
    if target is not None:
        # A faint upright guide at the chosen volatility ties the two answers together.
        fig.add_shape(
            type="line",
            name="target",
            x0=target["volatility"].iloc[0],
            x1=target["volatility"].iloc[0],
            yref="paper",
            y0=0,
            y1=1,
            line=dict(color=INK, width=1, dash="dot"),
            opacity=0.35,
            layer="below",
        )
        fig.add_traces(target_traces(target, y_range[1] - y_range[0]))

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
            **SPIKES,
            **percent_axis(*x_range),
        ),
        yaxis=dict(
            title=dict(text=METRICS["expected_return"].label, standoff=8),
            automargin=True,
            **SPIKES,
            **percent_axis(*y_range),
        ),
    )
    return fig
