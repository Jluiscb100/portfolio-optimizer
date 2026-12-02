"""Brand palette, fonts, the fixed method colors and the Plotly template every chart uses.

Charts call `apply(fig)` (or pass `template=TEMPLATE_NAME`) and draw each method with
`METHOD_COLORS[key]`. With `st.plotly_chart`, pass `theme=None` so Streamlit does not
replace this template with its own.
"""

import plotly.graph_objects as go
import plotly.io as pio

# Brand palette (context/brand-identity.md, summarized in CLAUDE.md), plus the one method
# color the owner added (AMBER). No other colors.
VIOLET = "#820AD1"  # brand and actions
BLUE = "#3A8DF2"  # fill
BLUE_TEXT = "#1F6FD4"  # blue in text weight
AQUA = "#0BA376"  # data series
AQUA_TEXT = "#08805D"  # positive figures in text
INK = "#1A1A24"
SECONDARY = "#6B6878"
BACKGROUND = "#FBFAFC"
SURFACE = "#FFFFFF"
LINE = "#E4E1EC"
LINE_LIGHT = "#F0EEF5"
ALERT = "#B45309"
ALERT_BACKGROUND = "#FDF3E7"
# Inverse volatility only: an amber dark enough for a dot, a point or a legend entry (3:1 or
# more on white and on the page background, the only surfaces a method color sits on), far
# from the two blues.
AMBER = "#BE8610"

HEADING_FONT = "Space Grotesk, Inter, sans-serif"
BODY_FONT = "Inter, sans-serif"

# One fixed color per method across every chart, the table, the selector and the legends
# (docs/CONTRACTS.md). The one place they are set: the stylesheet's method rules are written
# from this map (components/page.py) and .streamlit/config.toml repeats it for native charts.
METHOD_COLORS = {
    "equal_weight": SECONDARY,
    "min_variance": BLUE,
    "max_sharpe": VIOLET,
    "risk_parity": AQUA,
    "inverse_volatility": AMBER,
}

TEMPLATE_NAME = "portfolio"

pio.templates[TEMPLATE_NAME] = go.layout.Template(
    layout=go.Layout(
        font=dict(family=BODY_FONT, size=13, color=INK),
        title=dict(font=dict(family=HEADING_FONT, size=18, color=INK), x=0, xanchor="left"),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        colorway=list(METHOD_COLORS.values()),
        margin=dict(l=8, r=8, t=48, b=8),
        xaxis=dict(
            showgrid=False,
            showline=True,
            linecolor=LINE,
            ticks="outside",
            tickcolor=LINE,
            tickfont=dict(color=SECONDARY),
            title=dict(font=dict(color=SECONDARY)),
            zeroline=False,
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=LINE_LIGHT,
            showline=False,
            tickfont=dict(color=SECONDARY),
            title=dict(font=dict(color=SECONDARY)),
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color=SECONDARY),
            bgcolor="rgba(0,0,0,0)",
        ),
        # The hover box: white, left-aligned, in the text face, with no pointer. Its rounded
        # corners, padding and soft shadow are the stylesheet's (Plotly has no setting for
        # them), which also replaces this border.
        hoverlabel=dict(
            bgcolor=SURFACE,
            bordercolor=LINE,
            align="left",
            showarrow=False,
            font=dict(family=BODY_FONT, size=13, color=INK),
        ),
        hovermode="closest",
        colorscale=dict(sequential=[[0, SURFACE], [1, VIOLET]]),
    )
)


def apply(fig: go.Figure) -> go.Figure:
    """Give a figure the brand template."""
    fig.update_layout(template=TEMPLATE_NAME)
    return fig


# For st.plotly_chart(config=...): no mode bar, and with the fixed axes below nothing zooms or
# pans, so a finger on the chart scrolls the page.
CONFIG = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False, "showTips": False}
FIXED = dict(fixedrange=True)

PERCENT_STEPS = (0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5)


def percent_axis(low: float, high: float, ticks: int = 6) -> dict:
    """Axis settings for fractions shown as percentages between low and high: round tick
    steps, at most about `ticks` of them (few enough for a phone), whole percents when the
    step allows."""
    step = next((s for s in PERCENT_STEPS if (high - low) / s <= ticks), PERCENT_STEPS[-1])
    return dict(
        range=[low, high], tick0=0, dtick=step, tickformat=".1%" if step < 0.01 else ".0%", **FIXED
    )


# Thin dotted guides from the hovered point to both axes, so the box's point can be told
# apart on a line and read off the scales. For a chart's xaxis and yaxis.
SPIKES = dict(
    showspikes=True,
    spikemode="toaxis",
    spikesnap="hovered data",
    spikethickness=1,
    spikedash="dot",
    spikecolor=SECONDARY,
)


def hover_title(name: str, color: str = "") -> str:
    """The first line of a hover box: the name in bold, after a dot in `color` when the box
    belongs to a method (a mark, like the legend's; the name itself stays ink)."""
    dot = f'<span style="color:{color}">●</span> ' if color else ""
    return f"{dot}<b>{name}</b>"


def hover_row(name: str, value: str) -> str:
    """One line of a hover box: the label in the secondary color, the value in bold ink."""
    return f'<span style="color:{SECONDARY}">{name}</span>  <b>{value}</b>'
