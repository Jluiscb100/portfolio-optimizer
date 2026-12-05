"""The Comparison tab: the efficient frontier with the selected methods on it, the layers a
visitor can add to it (random portfolios, the capital market line, the single assets) and the
portfolio for a
volatility of their choice.

The layers and the chosen volatility are not methods: they do not follow the method selector.
Their state lives in plain session keys that only this module writes, because Streamlit
forgets a keyed widget's value after any run that does not draw it (the cap warning, an empty
selection); the widgets are set from those keys before they are drawn (see selection.py).
The page address reads and sets the same keys through `layer_chosen`, `choose_layer`,
`target_chosen` and `choose_target` (components/address.py).
"""

import math
from html import escape

import streamlit as st

import cache
from charts import frontier as frontier_chart
from components import page
from labels import (
    CLOUD_NOTE,
    FRONTIER_APPROXIMATE,
    FRONTIER_ERROR_TITLE,
    FRONTIER_IN_SAMPLE,
    FRONTIER_NAME,
    FRONTIER_ONE_ASSET,
    FRONTIER_POINT_NAME,
    FRONTIER_SINGLE_POINT,
    LAYER_CLOUD,
    LAYER_CLOUD_HELP,
    LAYER_LINE,
    LAYER_LINE_HELP,
    LAYER_SECTIONS,
    LAYER_SINGLE,
    LAYER_SINGLE_HELP,
    LAYER_TARGET,
    LAYER_TARGET_HELP,
    LINE_NOTE,
    LINE_STAYS_ON,
    METRICS,
    POINTS_REGION,
    POINTS_TABLE,
    SINGLE_NOTE,
    SINGLE_NOTE_CAPPED,
    TARGET_ALL_CASH,
    TARGET_BELOW_FRONTIER,
    TARGET_BELOW_FRONTIER_BARELY,
    TARGET_CASH,
    TARGET_ERROR_TITLE,
    TARGET_INTRO,
    TARGET_MODEL,
    TARGET_NAMES,
    TARGET_NO_CASH_MIX,
    TARGET_ONE_LEVEL,
    TARGET_OUT_OF_RANGE,
    TARGET_SAME,
    TARGET_SLIDER,
    TARGET_SLIDER_HELP,
    TOP_HOLDINGS,
    frontier_alt,
    frontier_intro,
    percent,
    prints_as_zero,
    shared_point,
)
from optimizer.frontier import asset_points, target_risk_range
from optimizer.methods import OptimizationError

LAYERS = {  # name: (label, one-line help); all off until the visitor ticks them
    "cloud": (LAYER_CLOUD, LAYER_CLOUD_HELP),
    "line": (LAYER_LINE, LAYER_LINE_HELP),
    "single": (LAYER_SINGLE, LAYER_SINGLE_HELP),
    "target": (LAYER_TARGET, LAYER_TARGET_HELP),
}
TARGET_MARKS = {"with_cash": "cash", "fully_invested": "invested"}  # legend marks
TARGET_STORE = "po-target"  # the chosen volatility in slider steps; None follows the default
TARGET_WIDGET = "target"
# The slider moves in steps of the last digit volatility is printed with (0.1 point), so the
# figure under the slider's thumb is the one the result prints.
DECIMALS = METRICS["volatility"].decimals
STEPS_PER_UNIT = 10 ** (DECIMALS + 2)  # slider steps in a volatility of 1 (100%)
STEPS_PER_POINT = 10**DECIMALS  # slider steps in one percentage point


def layer_store(name: str) -> str:
    return f"po-layer-{name}"


def layer_widget(name: str) -> str:
    return f"layer-{name}"


def layer_chosen(name: str) -> bool:
    """The visitor's own choice for a layer, off until they tick it. For the line this is not
    the state its checkbox is held in while a mix with cash is shown."""
    return st.session_state.get(layer_store(name), False)


def choose_layer(name: str, on: bool) -> None:
    st.session_state[layer_store(name)] = on


def layer_toggled(name: str) -> None:
    choose_layer(name, st.session_state[layer_widget(name)])


def target_chosen() -> int | None:
    """The chosen volatility in slider steps, or None while it follows the default."""
    return st.session_state.get(TARGET_STORE)


def choose_target(steps: int | None) -> None:
    st.session_state[TARGET_STORE] = steps


def layer_controls(needs_line: bool, links: dict[str, str]) -> dict[str, bool]:
    """The row of layer checkboxes, each with its info control beside it (outside the label,
    like the method selector's, so opening the definition never ticks the box). Returns which
    layers are on; links holds the "Learn more" address of each Methodology section. With
    `needs_line` the chosen volatility has a mix with cash to show, which sits on the capital
    market line: while that layer is on the line is on too, its checkbox held, and the
    visitor's own choice for the line comes back afterwards."""
    on = {name: layer_chosen(name) for name in LAYERS}
    held = on["target"] and needs_line
    shown = on | {"line": on["line"] or held}
    with st.container(horizontal=True, gap="medium", key="po-layers"):
        for name, (label, definition) in LAYERS.items():
            st.session_state[layer_widget(name)] = shown[name]
            with st.container(
                horizontal=True,
                gap="small",
                width="content",
                vertical_alignment="center",
                key=f"po-layer-pick-{name}",
            ):
                st.checkbox(
                    label,
                    key=layer_widget(name),
                    disabled=held and name == "line",
                    on_change=layer_toggled,
                    args=(name,),
                )
                info = page.info_control(
                    label, definition, f"po-def-layer-{name}", links.get(LAYER_SECTIONS[name])
                )
                st.markdown(info, unsafe_allow_html=True, width="content")
    if held:
        st.caption(LINE_STAYS_ON)
    return shown


def slider_steps(limits) -> tuple[int, int, int] | None:
    """(lowest, highest, default) of the target slider in steps, from the package's range
    (a TargetRiskRange), or None when there are not two different steps to choose between.

    The ends are the range's own, moved inward to a whole step, so every position of the
    slider is a volatility the package accepts. Rounding to 9 decimals first keeps a
    floating-point error from costing a step. The default is where the two answers differ
    most: the first step at which a fully invested portfolio exists (the minimum-variance
    volatility); without a mix with cash, the middle of the range."""
    low = math.ceil(round(limits.lowest * STEPS_PER_UNIT, 9))
    high = math.floor(round(limits.highest * STEPS_PER_UNIT, 9))
    if low >= high:
        return None
    if limits.tangency is None:
        return low, high, (low + high) // 2
    first_invested = math.ceil(round(limits.fully_invested_from * STEPS_PER_UNIT, 9))
    return low, high, min(max(first_invested, low), high)


def settle_target(*key) -> None:
    """Called before anything is drawn from the results, with the cached calls' key. A chosen
    volatility that the range no longer holds (the visitor changed the assets or a setting, or
    a link asked for it) goes back to following the default here, so every link drawn in the
    same run, above the tabs too, already says so. `target_slider` checks again where the
    slider is drawn."""
    chosen = target_chosen()
    if chosen is None or not layer_chosen("target"):
        return
    try:
        steps = slider_steps(target_risk_range(cache.frontier(*key)))
    except OptimizationError:
        return  # no chart and no slider: the tab says why
    if steps is not None and not steps[0] <= chosen <= steps[1]:
        choose_target(None)


def target_moved() -> None:
    choose_target(round(st.session_state[TARGET_WIDGET] * STEPS_PER_POINT))


def target_slider(steps: tuple[int, int, int]) -> float:
    """The slider, in percent; returns the chosen volatility as a fraction. Streamlit sends a
    slider's value when the thumb is released, so the calculation runs once per choice.
    Until the visitor moves it, it follows the default for the current assets and settings; a
    choice that a later change of settings puts outside the range goes back to following it."""
    low, high, default = steps
    chosen = target_chosen()
    if chosen is None or not low <= chosen <= high:
        choose_target(None)
        chosen = default
    st.session_state[TARGET_WIDGET] = chosen / STEPS_PER_POINT
    value = st.slider(
        TARGET_SLIDER,
        min_value=low / STEPS_PER_POINT,
        max_value=high / STEPS_PER_POINT,
        step=1 / STEPS_PER_POINT,
        format=f"%.{DECIMALS}f%%",
        key=TARGET_WIDGET,
        on_change=target_moved,
        help=TARGET_SLIDER_HELP,
    )
    return round(value * STEPS_PER_POINT) / STEPS_PER_UNIT


def card_figures(result, row: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """What a result card prints for one row of a TargetRisk: (label, figure) for volatility,
    average return and cash, with the table's formatters, and the largest holdings as shares
    of the whole portfolio."""
    point = result.points.loc[row]
    figures = [
        (METRICS["volatility"].label, METRICS["volatility"].show(point["volatility"])),
        (
            METRICS["expected_return"].label,
            METRICS["expected_return"].show(point["expected_return"]),
        ),
        (TARGET_CASH, percent(point["cash"])),
    ]
    return figures, frontier_chart.top_holdings(result.weights.loc[row])


def answers(result) -> list[str]:
    """The rows of a TargetRisk to show. From the maximum-Sharpe volatility up the two rows
    are the same portfolio: when they print alike, one answer is shown, fully invested."""
    rows = list(result.points.index)
    if len(rows) == 2 and card_figures(result, rows[0]) == card_figures(result, rows[1]):
        return ["fully_invested"]
    return rows


def target_card(result, row: str) -> str:
    figures, top = card_figures(result, row)
    cells = "".join(
        f'<div class="po-target__figure"><span class="po-target__label">{escape(label)}</span>'
        f'<span class="po-target__value">{value}</span></div>'
        for label, value in figures
    )
    held = (
        "".join(
            f'<span class="po-target__holding">{escape(asset)} <b>{weight}</b></span>'
            for asset, weight in top
        )
        or f'<span class="po-target__holding">{escape(TARGET_ALL_CASH)}</span>'
    )
    return (
        '<div class="po-target__card">'
        f'<span class="po-target__name"><span class="po-legend__{TARGET_MARKS[row]}"></span>'
        f"{escape(TARGET_NAMES[row])}</span>"
        f'<div class="po-target__figures">{cells}</div>'
        f'<div class="po-target__holdings"><span class="po-target__label">'
        f"{escape(TOP_HOLDINGS)}</span>{held}</div></div>"
    )


def target_result(result, rows: list[str]) -> None:
    """The chosen volatility in words and numbers, under the chart: one card per answer and
    the sentences that say what they are. The sentence about cash goes by what the card
    prints: a mix whose cash prints as zero is still a mix with cash, and is said to be."""
    if rows == ["with_cash"]:
        barely = prints_as_zero(result.points.loc["with_cash", "cash"])
        why = TARGET_BELOW_FRONTIER_BARELY if barely else TARGET_BELOW_FRONTIER
    elif "with_cash" not in result.points.index:
        why = TARGET_NO_CASH_MIX
    elif rows == ["fully_invested"]:
        why = TARGET_SAME
    else:
        why = ""
    notes = [why] if why else []
    if "with_cash" in result.points.index:
        notes.append(TARGET_MODEL)
    intro = TARGET_INTRO[tuple(rows)]
    page.html(
        f'<div class="po-target"><p class="po-target__intro">{escape(intro)}</p>'
        f'<div class="po-target__cards">{"".join(target_card(result, row) for row in rows)}</div>'
        + "".join(f'<p class="po-target__note">{escape(note)}</p>' for note in notes)
        + "</div>"
    )


def points_table(frontier) -> str:
    """The line's points as a table, for readers who cannot hover: the same figures and
    largest holdings as the hover boxes, lowest volatility first."""
    head = "".join(
        f'<th scope="col">{escape(text)}</th>'
        for text in [*(METRICS[key].label for key in ROW_ORDER), TOP_HOLDINGS]
    )
    body = []
    for i in frontier.points.index:
        _, *rest = (METRICS[key].show(frontier.points.loc[i, key]) for key in ROW_ORDER)
        first = percent(frontier.points.loc[i, "volatility"], VOLATILITY_DECIMALS)
        top = ", ".join(
            f"{escape(asset)} {weight}"
            for asset, weight in frontier_chart.top_holdings(frontier.weights.loc[i])
        )
        cells = "".join(f"<td>{value}</td>" for value in rest)
        body.append(
            f'<tr><th scope="row">{first}</th>{cells}<td class="po-table__text">{top}</td></tr>'
        )
    return (
        f'<div class="po-table-wrap" role="region" aria-label="{escape(POINTS_REGION)}" '
        'tabindex="0"><table class="po-table po-table--points">'
        f'<caption class="po-sr">{escape(POINTS_REGION)}</caption>'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"
    )


# Two decimals in this table (T12): neighbouring points on the line differ by less than a tenth
# of a point near its low end, so one decimal repeated the same volatility on several rows.
VOLATILITY_DECIMALS = 2
ROW_ORDER = ("volatility", "expected_return", "sharpe")  # the points table: the x axis first


def render(view) -> None:
    """view is a components.tabs.View."""
    key = (view.prices, view.rf, view.max_weight, view.covariance, view.types)
    try:
        frontier = cache.frontier(*key)
    except OptimizationError as error:
        page.notice(FRONTIER_ERROR_TITLE, str(error), kind="info")
        return

    has_line = len(frontier.points) > 1
    limits = target_risk_range(frontier)
    one_asset = view.prices.shape[1] == 1
    if one_asset:
        st.markdown(FRONTIER_ONE_ASSET)
    else:
        st.markdown(frontier_intro(view.max_weight) if has_line else FRONTIER_SINGLE_POINT)
    with st.container(key="po-chart-frontier"):
        on = layer_controls(limits.tangency is not None, view.links)

        # Every mix of one asset is the asset itself, so no random portfolio shows: the
        # checkbox stays, but the chart, its legend and its note leave the layer out.
        cloud = cache.cloud(*key) if on["cloud"] and not one_asset else None
        # The same holds for the single assets: the one asset is the chart's single point.
        assets = asset_points(cache.inputs_for(*key)) if on["single"] and not one_asset else None
        market_line = cache.market_line(*key) if on["line"] else None
        line = market_line if market_line is not None and market_line.reason is None else None

        result, rows, trouble = None, [], ""
        if on["target"]:
            steps = slider_steps(limits)
            if steps is None:
                st.caption(TARGET_ONE_LEVEL)
            else:
                try:
                    result = cache.target_risk(*key, target_slider(steps))
                    rows = answers(result)
                except OptimizationError as error:  # the package's plain words
                    trouble = str(error)
                except ValueError:
                    trouble = TARGET_OUT_OF_RANGE

        drawn = [(k, name) for k, name in frontier.methods["name"].items() if k in view.selected]
        marks = [("cloud", LAYER_CLOUD)] if cloud is not None else []
        marks += [("cml", LAYER_LINE)] if line is not None else []
        marks += [("asset", LAYER_SINGLE)] if assets is not None else []
        marks += [(TARGET_MARKS[row], TARGET_NAMES[row]) for row in rows]
        page.legend(
            drawn,
            first=[("line", FRONTIER_NAME) if has_line else ("ring", FRONTIER_POINT_NAME)],
            last=marks,
        )
        figure = frontier_chart.figure(
            frontier,
            view.selected,
            {r.key: r.weights for r in view.run.results},
            cloud=cloud,
            line=line,
            target=result.points.loc[rows] if result is not None else None,
            assets=assets,
            names=view.names,
        )
        alt = frontier_alt(
            cloud is not None, line is not None, result is not None, assets is not None
        )
        page.chart(figure, "frontier", alt)
        if result is not None:
            target_result(result, rows)
        elif trouble:
            page.notice(TARGET_ERROR_TITLE, trouble, kind="info")

    names = frontier.methods["name"]
    for keys in frontier_chart.shared_points(frontier, view.selected):
        page.chart_note(shared_point([names[k] for k in keys]))
    if cloud is not None:
        page.chart_note(CLOUD_NOTE)
    if assets is not None:
        page.chart_note(SINGLE_NOTE if view.max_weight >= 1 else SINGLE_NOTE_CAPPED)
    if frontier_chart.draws(figure, "cml-theory"):  # only with a dashed stretch to see
        page.chart_note(LINE_NOTE)
    elif market_line is not None and line is None:
        page.chart_note(market_line.reason)  # no line to draw: the package's reason
    if frontier.unchecked_segments > 0:
        page.chart_note(FRONTIER_APPROXIMATE)
    page.chart_note(FRONTIER_IN_SAMPLE)
    with st.expander(POINTS_TABLE):
        page.html(points_table(frontier))
