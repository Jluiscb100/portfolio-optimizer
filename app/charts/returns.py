"""The Returns tab's chart: what 1 USD became in each ticked method, day by day.

Every value is the package's (`optimizer.metrics.growth_of_one`), printed with the table's
formatters. Nothing is computed here beyond where the value axis starts and ends and, on a log
scale, which values it labels.

One line per method in its fixed color, over a dotted line at 1 USD, the starting value. The
hover is one box per date that lists every method, so lines that run close together can still
be read; the date is its title.
"""

import math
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


def log_range(growth: pd.DataFrame) -> tuple[float, float]:
    """The value axis on a log scale, in powers of ten as Plotly takes it: every value and the
    start at 1, with the same share of the span free at each end, measured in ratios."""
    low = math.log10(min(float(growth.min().min()), 1.0))
    high = math.log10(max(float(growth.max().max()), 1.0))
    span = high - low or math.log10(2)
    return low - PADDING * span, high + PADDING * span


# Labels of the log scale, finest first: the values in each power of ten that get one. The
# finest ladder that puts at most LOG_TICKS labels in the range is used, so they never crowd
# (the chart's height does not change with the screen's width).
LADDERS = [
    (1, 1.2, 1.4, 1.6, 1.8, 2, 2.5, 3, 4, 5, 6, 8),
    (1, 1.5, 2, 3, 5, 7.5),
    (1, 2, 5),
    (1, 3),
    (1,),
]
LOG_TICKS = 7


def tick_text(value: float) -> str:
    """A label in the linear axis's form, two decimals ("2.00", "10.00"), or as many as a value
    under 0.01 USD needs."""
    return f"{value:,.2f}" if round(value, 2) == value else f"{value:g}"


def log_ticks(low: float, high: float) -> dict:
    """tickvals and ticktext for a log axis whose range is low to high in powers of ten. Under
    three labels even on the finest ladder (a range narrower than a fifth or so), Plotly picks
    them, in the linear axis's format."""
    decades = range(math.floor(low), math.ceil(high) + 1)
    for ladder in LADDERS:
        values = [
            round(m * 10.0**d, 12)
            for d in decades
            for m in ladder
            if low <= math.log10(m) + d <= high
        ]
        if len(values) <= LOG_TICKS:
            break
    else:  # more than seven powers of ten: one label every few of them
        step = math.ceil((high - low) / LOG_TICKS)
        values = [10.0**d for d in decades if d % step == 0 and low <= d <= high]
    if len(values) < 3:
        return dict(tickformat=".2f", nticks=LOG_TICKS)
    return dict(tickvals=values, ticktext=[tick_text(v) for v in values])


def date_ticks(dates: pd.DatetimeIndex) -> dict:
    """Few, short date labels that fit side by side on a phone, the narrowest screen (the
    server does not know the width): a label each January ("2024"), or every other January
    past six years, and for less than two years at most four labels that Plotly picks."""
    years = (dates[-1] - dates[0]).days / 365.25
    if years < 2:
        return dict(nticks=4)
    return dict(tick0="2000-01-01", dtick="M24" if years > 6 else "M12", tickformat="%Y")


def growth(series: dict[str, pd.Series], names: dict[str, str], log: bool = False) -> go.Figure:
    """series is `growth_of_one` of each method to draw, by method key in the fixed method
    order; names the display name of each method key; log puts the value axis on a log scale
    (the "Log scale" checkbox), with the same lines, start line and hover."""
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
    if log:
        low, high = log_range(frame)
        scale = dict(type="log", range=[low, high], **log_ticks(low, high))
    else:
        low, high = value_range(frame)
        scale = dict(range=[low, high], tickformat=".2f", nticks=6)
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
            **scale,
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
