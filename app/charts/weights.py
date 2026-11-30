"""Weights: one group of bars per asset, one bar per selected method.

Horizontal bars, so every ticker is written level at any width and the chart grows downward
with the number of assets instead of squeezing them: the same reading on a phone and on a
desktop, with 10 assets or with 30. Values are the weights in `RunResult.results`, written
with the table's formatter.
"""

from html import escape

import plotly.graph_objects as go

from charts.theme import FIXED, INK, LINE_LIGHT, METHOD_COLORS, apply, hover_row, percent_axis
from labels import WEIGHTS_AXIS, percent
from optimizer.methods import METHODS

# Height: every bar keeps a readable thickness; past MANY_ASSETS the bars get thinner so 30
# assets with five methods stay near two screens tall.
MANY_ASSETS = 12
BAR, BAR_MANY = 9, 6  # pixels per bar
GROUP_GAP, GROUP_GAP_MANY = 16, 10  # pixels between two assets
FRAME = 64  # the axis on top and the margins
HEADROOM = 1.08  # the axis ends a little past the longest bar
SMALLEST_AXIS = 0.05


def sizes(n_assets: int) -> tuple[int, int]:
    """Pixels per bar and between two assets."""
    return (BAR_MANY, GROUP_GAP_MANY) if n_assets > MANY_ASSETS else (BAR, GROUP_GAP)


def height(n_assets: int, n_methods: int) -> int:
    bar, gap = sizes(n_assets)
    return FRAME + n_assets * (n_methods * bar + gap)


def figure(run, selected: list[str]) -> go.Figure:
    """run is a RunResult; selected the method keys to draw. A failed method has no bars."""
    names = {m.key: m.name for m in METHODS}
    drawn = [r for r in run.results if r.key in selected]
    fig = go.Figure()
    for result in drawn:
        name = names[result.key]
        fig.add_trace(
            go.Bar(
                y=[str(asset) for asset in result.weights.index],
                x=result.weights.to_numpy(),
                orientation="h",
                name=name,
                meta={"kind": "method", "key": result.key},
                marker=dict(color=METHOD_COLORS[result.key], line=dict(width=0)),
                customdata=[percent(weight) for weight in result.weights],
                hovertemplate=hover_row(escape(name), "%{customdata}") + "<extra></extra>",
            )
        )
    # The axis follows every method that solved, not the selection, so it stays still while
    # methods are ticked and unticked.
    longest = max((r.weights.max() for r in run.results), default=0.0)
    n_assets = len(drawn[0].weights) if drawn else 0
    bar, gap = sizes(n_assets)
    apply(fig)
    fig.update_layout(
        height=height(n_assets, len(drawn)),
        showlegend=False,  # the legend is drawn by the page, above the chart
        margin=dict(l=8, r=16, t=8, b=8),
        barmode="group",
        bargap=gap / (gap + max(len(drawn), 1) * bar),
        bargroupgap=0.12,
        barcornerradius=3,
        hovermode="y unified",
        dragmode=False,
        xaxis=dict(
            title=dict(text=WEIGHTS_AXIS, standoff=6),
            side="top",
            showgrid=True,
            gridcolor=LINE_LIGHT,
            showline=False,
            ticks="",
            automargin=True,
            **percent_axis(0, max(longest * HEADROOM, SMALLEST_AXIS)),
        ),
        yaxis=dict(
            autorange="reversed",  # the first asset of the selection on top
            showgrid=False,
            tickfont=dict(color=INK),
            ticklabelstandoff=8,
            automargin=True,
            **FIXED,
        ),
    )
    return fig
