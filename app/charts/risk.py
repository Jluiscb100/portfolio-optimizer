"""The Risk tab's two charts: the share of risk from each asset per method, and the correlation
heatmap.

Every number comes from the package (`PortfolioResult.risk_contribution`, `metrics.correlation`)
and is printed with the table's formatters. Nothing is computed here beyond where the axes
start and end, and whether a heatmap cell's figure is written in ink or white.

Risk contribution is a dot plot, one row per asset and one dot per method in its color, on a
single axis with a line at zero. It reads the same at 2 assets and at 30, with 1 method or 5:
the rows stay one line tall, a share below zero sits plainly left of the line and one above
100% plainly right of it, because the axis always takes in every share and zero. A thin bar
behind each row spans its smallest to its largest share, so how much the methods disagree on
an asset shows at a glance. Hovering a row lists every method for that asset, so dots that
sit on top of each other can still be read.
"""

from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from charts.theme import (
    BLUE,
    INK,
    LINE,
    LINE_LIGHT,
    METHOD_COLORS,
    SECONDARY,
    SURFACE,
    VIOLET,
    apply,
    hover_row,
    hover_title,
    percent_axis,
)
from labels import (
    CONTRIBUTION_AXIS,
    CONTRIBUTION_HOVER_RISK,
    CONTRIBUTION_HOVER_WEIGHT,
    CORRELATION_HOVER,
    CORRELATION_PAIR,
    number,
    percent,
)

ROW_HEIGHT = 30  # pixels per asset in the risk-contribution chart
FRAME_HEIGHT = 70  # its axis and margins
GAP = " "  # an em space between the parts of a hover line
PADDING = 0.06  # share of the span left free at each end of the share axis
MIN_SPAN = 0.1  # the share axis never spans less than 10 points


def share_range(shares: pd.DataFrame) -> tuple[float, float]:
    """The share axis: every share and zero, with a margin at both ends."""
    low = min(float(shares.min().min()), 0.0)
    high = max(float(shares.max().max()), 0.0)
    span = max(high - low, MIN_SPAN)
    return low - PADDING * span, high + PADDING * span


def contribution(assets: list[str], results: list, names: dict[str, str]) -> go.Figure:
    """assets in the order of the selection; results the PortfolioResults to draw, in the
    fixed method order; names the display name of each method key."""
    labels = [str(asset) for asset in assets]
    shares = pd.DataFrame({r.key: r.risk_contribution.reindex(assets) for r in results})
    fig = go.Figure()
    # The bar behind each row, from its smallest share to its largest.
    xs, ys = [], []
    for asset, label in zip(assets, labels, strict=True):
        xs += [shares.loc[asset].min(), shares.loc[asset].max(), None]
        ys += [label, label, None]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            uid="spread",
            meta={"kind": "spread"},
            line=dict(color=LINE, width=6),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    for result in results:
        weights = result.weights.reindex(assets)
        fig.add_trace(
            go.Scatter(
                x=shares[result.key].to_numpy(),
                y=labels,
                mode="markers",
                name=names[result.key],
                uid=f"risk-{result.key}",
                meta={"kind": "risk", "key": result.key},
                marker=dict(
                    size=12,
                    color=METHOD_COLORS[result.key],
                    line=dict(color=SURFACE, width=1.5),
                ),
                customdata=[
                    [percent(share), percent(weight)]
                    for share, weight in zip(shares[result.key], weights, strict=True)
                ],
                # The method's name on its own line, its two figures under it: the box stays
                # narrow enough for a phone (merge B review, R2).
                hovertemplate=escape(names[result.key])
                + "<br>"
                + GAP.join(
                    [
                        hover_row(CONTRIBUTION_HOVER_RISK, "%{customdata[0]}"),
                        hover_row(CONTRIBUTION_HOVER_WEIGHT, "%{customdata[1]}"),
                    ]
                )
                + "<extra></extra>",
            )
        )
    apply(fig)
    fig.update_layout(
        height=FRAME_HEIGHT + ROW_HEIGHT * len(assets),
        showlegend=False,  # the legend is drawn by the page, above the chart
        margin=dict(l=8, r=16, t=8, b=8),
        hovermode="y unified",
        dragmode=False,
        xaxis=dict(
            title=dict(text=CONTRIBUTION_AXIS, standoff=10),
            automargin=True,
            zeroline=True,
            zerolinecolor=INK,
            zerolinewidth=1.5,
            showgrid=True,
            gridcolor=LINE_LIGHT,
            **percent_axis(*share_range(shares)),
        ),
        yaxis=dict(
            type="category",
            autorange="reversed",  # the first asset at the top, as in the weights table
            automargin=True,
            showgrid=True,
            gridcolor=LINE_LIGHT,
            tickfont=dict(color=INK),
            fixedrange=True,
            spikecolor=SECONDARY,  # the hovered row's guide; Plotly's own grey otherwise
        ),
    )
    return fig


# Correlation: a diverging scale from the palette only, blue at -1, white at 0, violet at 1.
CORRELATION_SCALE = [[0.0, BLUE], [0.5, SURFACE], [1.0, VIOLET]]
CORRELATION_DECIMALS = 2
TEXT_UP_TO = 12  # assets; with more, the cells are too small for a figure and hover says it
# At phone width the cells are too small for a figure whatever the count: the stylesheet hides
# the figures there (.st-key-po-chart-correlation g.heatmap-label) and hover says them.
CELL_HEIGHT = 22
MIN_HEIGHT = 340
MAX_HEIGHT = 700


def rgb(color: str) -> np.ndarray:
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)


def luminance(channels: np.ndarray) -> float:
    """WCAG relative luminance of an RGB color with channels from 0 to 255."""
    c = channels / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


def figure_color(value: float) -> str:
    """Ink or white for a cell's figure, whichever contrasts more with the cell's color on
    CORRELATION_SCALE (Plotly would pick its own grey for light cells)."""
    v = min(max(value, -1.0), 1.0)
    end = rgb(BLUE) if v < 0 else rgb(VIOLET)
    cell = luminance(rgb(SURFACE) + abs(v) * (end - rgb(SURFACE)))
    on_ink = (cell + 0.05) / (luminance(rgb(INK)) + 0.05)
    on_white = (luminance(rgb(SURFACE)) + 0.05) / (cell + 0.05)
    return INK if on_ink >= on_white else SURFACE


def correlation(corr: pd.DataFrame) -> go.Figure:
    """corr is `optimizer.metrics.correlation(cov)` for the selection's covariance."""
    labels = [str(asset) for asset in corr.index]
    shown = [[number(v, CORRELATION_DECIMALS) for v in row] for row in corr.to_numpy()]
    pairs = [
        [[escape(a), escape(b), shown[i][j]] for j, b in enumerate(labels)]
        for i, a in enumerate(labels)
    ]
    few = len(labels) <= TEXT_UP_TO
    fig = go.Figure(
        go.Heatmap(
            z=np.clip(corr.to_numpy(), -1, 1),
            x=labels,
            y=labels,
            zmin=-1,
            zmax=1,
            zmid=0,
            colorscale=CORRELATION_SCALE,
            uid="correlation",
            meta={"kind": "correlation"},
            xgap=2,
            ygap=2,
            text=[
                [
                    f'<span style="color:{figure_color(v)}">{t}</span>'
                    for v, t in zip(row, row_shown, strict=True)
                ]
                for row, row_shown in zip(corr.to_numpy(), shown, strict=True)
            ]
            if few
            else None,
            texttemplate="%{text}" if few else None,
            textfont=dict(size=12, color=INK),
            customdata=pairs,
            hovertemplate=(
                hover_title(CORRELATION_PAIR.format(a="%{customdata[0]}", b="%{customdata[1]}"))
                + "<br>"
                + hover_row(CORRELATION_HOVER, "%{customdata[2]}")
                + "<extra></extra>"
            ),
            colorbar=dict(
                thickness=10,
                len=0.9,
                outlinewidth=0,
                tickvals=[-1, -0.5, 0, 0.5, 1],
                tickfont=dict(color=SECONDARY),
            ),
        )
    )
    apply(fig)
    fig.update_layout(
        height=min(max(MIN_HEIGHT, 120 + CELL_HEIGHT * len(labels)), MAX_HEIGHT),
        margin=dict(l=8, r=8, t=8, b=8),
        dragmode=False,
        xaxis=dict(
            type="category",
            showline=False,
            ticks="",
            tickfont=dict(color=INK),
            automargin=True,
            fixedrange=True,
        ),
        yaxis=dict(
            type="category",
            autorange="reversed",  # the first asset at the top left, the diagonal going down
            showgrid=False,
            ticks="",
            tickfont=dict(color=INK),
            automargin=True,
            fixedrange=True,
        ),
        plot_bgcolor=SURFACE,
    )
    return fig
