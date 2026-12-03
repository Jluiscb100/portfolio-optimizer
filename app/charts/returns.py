"""The Returns tab's chart: what 1 USD became in each ticked method, day by day.

Every value is the package's (`optimizer.metrics.growth_of_one`), printed with the table's
formatters. Nothing is computed here beyond where the value axis starts and ends.

One line per method in its fixed color, over a dotted line at 1 USD, the starting value. The
hover is one box per date that lists every method, so lines that run close together can still
be read; the date is its title.
"""

from html import escape

import pandas as pd
import plotly.graph_objects as go

from charts.theme import FIXED, INK, LINE, LINE_LIGHT, METHOD_COLORS, SECONDARY, apply
from labels import GROWTH_AXIS, usd

HEIGHT = 400
PADDING = 0.06  # share of the value span left free at each end of the axis


def value_range(growth: pd.DataFrame) -> tuple[float, float]:
    """The value axis: every value and the start at 1, with a margin at both ends."""
    low = min(float(growth.min().min()), 1.0)
    high = max(float(growth.max().max()), 1.0)
    span = high - low or 1.0
    return low - PADDING * span, high + PADDING * span


def date_ticks(dates: pd.DatetimeIndex) -> dict:
    """Few, short date labels that fit side by side on a phone, the narrowest screen (the
    server does not know the width): a label each January ("2024"), or every other January
    past six years, and for less than two years at most four labels that Plotly picks."""
    years = (dates[-1] - dates[0]).days / 365.25
    if years < 2:
        return dict(nticks=4)
    return dict(tick0="2000-01-01", dtick="M24" if years > 6 else "M12", tickformat="%Y")


def growth(series: dict[str, pd.Series], names: dict[str, str]) -> go.Figure:
    """series is `growth_of_one` of each method to draw, by method key in the fixed method
    order; names the display name of each method key."""
    frame = pd.DataFrame(series)
    dates = frame.index
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[dates[0], dates[-1]],
            y=[1.0, 1.0],
            mode="lines",
            uid="start",
            meta={"kind": "start"},
            line=dict(color=SECONDARY, width=1, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    for key, values in series.items():
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=values.to_numpy(),
                mode="lines",
                name=names[key],
                uid=f"growth-{key}",
                meta={"kind": "growth", "key": key},
                line=dict(color=METHOD_COLORS[key], width=2),
                customdata=[usd(v) for v in values],
                hovertemplate=f"{escape(names[key])}  <b>%{{customdata}}</b><extra></extra>",
            )
        )
    apply(fig)
    low, high = value_range(frame)
    fig.update_layout(
        height=HEIGHT,
        showlegend=False,  # the legend is drawn by the page, above the chart
        margin=dict(l=8, r=16, t=8, b=8),
        hovermode="x unified",
        dragmode=False,
        xaxis=dict(
            type="date",
            range=[dates[0], dates[-1]],
            hoverformat="%-d %b %Y",
            **date_ticks(dates),
            tickangle=0,  # the labels never slant
            automargin=True,
            spikecolor=SECONDARY,  # the hovered date's guide; Plotly's own grey otherwise
            spikethickness=1,
            spikedash="dot",
            **FIXED,
        ),
        yaxis=dict(
            title=dict(text=GROWTH_AXIS, standoff=10),
            range=[low, high],
            tickformat=".2f",
            nticks=6,
            showgrid=True,
            gridcolor=LINE_LIGHT,
            zeroline=False,
            automargin=True,
            tickfont=dict(color=SECONDARY),
            **FIXED,
        ),
        hoverlabel=dict(bordercolor=LINE, font=dict(color=INK)),
    )
    return fig
