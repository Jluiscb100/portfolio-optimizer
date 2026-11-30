"""AppTest tests for the tabs under the comparison table (Comparison and Weights), offline.

The charts are read back from what the app sends to the browser (the Plotly figure as JSON)
and compared with the package's own results, computed here independently.
"""

import base64
import dataclasses
import inspect
import json
import re
import sys

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import optimizer.frontier
from optimizer.estimators import build_inputs
from optimizer.frontier import efficient_frontier
from optimizer.methods import METHODS, MaxSharpe, MinVariance, OptimizationError
from optimizer.metrics import run_all
from optimizer.narrative import format_percent
from test_app_smoke import (
    METHOD_NAMES,
    STYLE_FILE,
    example_prices,
    method_columns,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    one_sentence,
    page_text,
    run_app,
    two_decimals,
)

KEYS = [m.key for m in METHODS]
NAMES = {m.key: m.name for m in METHODS}
CONTRACT_COLORS = {  # docs/CONTRACTS.md
    "equal_weight": "#6B6878",
    "min_variance": "#3A8DF2",
    "max_sharpe": "#820AD1",
    "risk_parity": "#0BA376",
    "inverse_volatility": "#1F6FD4",
}
PALETTE = {  # CLAUDE.md, design system
    "#820AD1",
    "#3A8DF2",
    "#1F6FD4",
    "#0BA376",
    "#08805D",
    "#1A1A24",
    "#6B6878",
    "#FBFAFC",
    "#FFFFFF",
    "#E4E1EC",
    "#F0EEF5",
    "#B45309",
    "#FDF3E7",
}
# The owner's sentence beside the frontier, and the rest of the chart wording, pinned.
FRONTIER_INTRO = (
    "The line shows, looking back, the highest average return available for each level of "
    "volatility, within the max weight per asset. Points below it earned less for the risk "
    "they took."
)
FRONTIER_SINGLE_POINT = (
    "There is no line here: with these assets and this max weight per asset, the calmest "
    "portfolio is also the one with the highest average return, so the line is a single point."
)
FRONTIER_IN_SAMPLE = (
    "In-sample: the line and the points are measured on the same history, so this is not a "
    "forecast."
)
FRONTIER_APPROXIMATE = (
    "The line is approximate in places: some of its points could not be confirmed."
)
WEIGHTS_INTRO = "Each bar is the share of the portfolio that a method puts in one asset."
WEIGHTS_NONE = "None of the selected methods has weights to show for these settings."


def chart(at: AppTest, key: str) -> dict | None:
    """The Plotly figure the app drew under `key` ("frontier" or "weights"), or None."""
    found = [e.proto for e in at.get("plotly_chart") if e.proto.id.endswith(f"-{key}")]
    assert len(found) <= 1
    return json.loads(found[0].spec) if found else None


def numbers(encoded) -> np.ndarray:
    """A trace's x or y: Plotly sends numpy arrays as base64 with their dtype."""
    if isinstance(encoded, dict):
        return np.frombuffer(base64.b64decode(encoded["bdata"]), dtype=encoded["dtype"])
    return np.asarray(encoded, dtype=float)


def traces(figure: dict, kind: str) -> dict[str, dict]:
    """{method key (or "line"): trace} for the traces of one kind."""
    return {t["meta"].get("key", "line"): t for t in figure["data"] if t["meta"]["kind"] == kind}


def package_run(at: AppTest, cap: float = 0.30):
    inputs = build_inputs(example_prices(), at.slider(key="rf").value / 100, cap)
    run = run_all(inputs)
    return inputs, run


def shown(row) -> list[str]:
    """Average return, volatility and Sharpe as the table prints them (its own test formats)."""
    return [
        format_percent(row["expected_return"]),
        format_percent(row["volatility"]),
        two_decimals(row["sharpe"]),
    ]


def tab_text(at: AppTest, index: int) -> list[str]:
    return [m.value for m in at.tabs[index].markdown]


def legend(at: AppTest, index: int) -> list[str]:
    found = [v for v in tab_text(at, index) if 'class="po-legend"' in v]
    assert len(found) <= 1
    return re.findall(r"</span>([^<]+)</span>", found[0]) if found else []


# The frame.


def test_there_are_exactly_two_tabs_below_the_table():
    at = run_app()

    assert not at.exception
    assert [t.label for t in at.tabs] == ["Comparison", "Weights"]
    labels, tabs = sys.modules["labels"], sys.modules["components.tabs"]
    assert [name for name, _ in tabs.TABS] == [labels.TAB_COMPARISON, labels.TAB_WEIGHTS]
    text = page_text(at).lower()
    for absent in ["coming soon", "risk contribution", "methodology tab"]:
        assert absent not in text
    # The table stays above the tabs, outside them.
    assert len(method_columns(at)) == 5
    assert not any('class="po-table"' in v for i in range(2) for v in tab_text(at, i))


def test_the_tabs_need_results():
    at = run_app()
    at.slider(key="max_weight").set_value(5).run()  # the cap warning: no table, no tabs

    assert not at.exception
    assert len(at.tabs) == 0 and len(at.get("plotly_chart")) == 0


# The frontier chart.


def test_the_frontier_line_is_the_packages_points():
    at = run_app()
    inputs, run = package_run(at)
    frontier = efficient_frontier(inputs, run)

    line = traces(chart(at, "frontier"), "frontier")["line"]
    assert line["mode"] == "lines" and len(frontier.points) > 20
    np.testing.assert_allclose(numbers(line["x"]), frontier.points["volatility"], rtol=1e-9)
    np.testing.assert_allclose(numbers(line["y"]), frontier.points["expected_return"], rtol=1e-9)
    assert line.get("line", {}).get("shape", "linear") == "linear"  # straight segments
    for i, hover in enumerate(line["customdata"]):
        assert hover[:3] == shown(frontier.points.loc[i])
        top = frontier.weights.loc[i].sort_values(ascending=False).head(3)
        for asset, weight in top.items():
            if format_percent(weight) != "0.0%":
                assert f">{asset}</span>  <b>{format_percent(weight)}</b>" in hover[3]
        assert 1 <= hover[3].count("<br>") + 1 <= 3
    for label in ["Average return", "Volatility", "Sharpe", "Largest holdings"]:
        assert label in line["hovertemplate"]
    assert "<b>Efficient frontier</b>" in line["hovertemplate"]


def test_the_markers_are_the_tables_numbers_for_the_selected_methods():
    at = run_app()
    _, run = package_run(at)

    markers = traces(chart(at, "frontier"), "method")
    assert list(markers) == KEYS
    columns = {c["name"]: c["cells"] for c in method_columns(at)}
    for result in run.results:
        marker = markers[result.key]
        np.testing.assert_allclose(numbers(marker["x"]), [result.volatility], rtol=1e-12)
        np.testing.assert_allclose(numbers(marker["y"]), [result.expected_return], rtol=1e-12)
        hover = marker["customdata"][0]
        assert hover == shown(vars(result))
        cells = columns[NAMES[result.key]]  # the same text as the table's cells
        assert hover == [cells[row][0] for row in ["Average return", "Volatility", "Sharpe"]]
        assert f"<b>{NAMES[result.key]}</b>" in marker["hovertemplate"]
        assert marker["hovertemplate"].count("<b>") == 4  # its own name and three figures
        assert marker["name"] == NAMES[result.key]
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES]


def test_unticking_a_method_removes_its_marker_and_its_bars():
    at = run_app()
    before = chart(at, "frontier")["layout"]

    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    left = [k for k in KEYS if k != "max_sharpe"]
    figure = chart(at, "frontier")
    assert list(traces(figure, "method")) == list(traces(figure, "halo")) == left
    assert list(traces(chart(at, "weights"), "method")) == left
    assert "Maximum Sharpe" not in legend(at, 0) + legend(at, 1)
    # The line and the axes do not move with the selection.
    assert len(traces(figure, "frontier")) == 1
    for axis in ["xaxis", "yaxis"]:
        assert figure["layout"][axis]["range"] == before[axis]["range"]


def test_a_failed_method_has_no_marker_and_no_bars(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()

    assert not at.exception
    left = [k for k in KEYS if k != "max_sharpe"]
    assert list(traces(chart(at, "frontier"), "method")) == left
    assert list(traces(chart(at, "weights"), "method")) == left
    assert "Maximum Sharpe" not in legend(at, 0) + legend(at, 1)
    assert len(method_columns(at)) == 5  # the table still shows its column, with dashes


def test_only_a_failed_method_selected_shows_a_sentence_instead_of_bars(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()
    for key in [k for k in KEYS if k != "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    assert chart(at, "weights") is None
    assert tab_text(at, 1) == [f'<p class="po-chart-note">{WEIGHTS_NONE}</p>']
    figure = chart(at, "frontier")  # the line is still drawn, with no point on it
    assert len(traces(figure, "frontier")) == 1 and traces(figure, "method") == {}


def test_a_single_point_frontier_shows_the_point_and_says_why():
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()  # 1/N for ten assets: one portfolio

    assert not at.exception
    inputs, run = package_run(at, 0.10)
    frontier = efficient_frontier(inputs, run)
    assert len(frontier.points) == 1
    figure = chart(at, "frontier")
    line = traces(figure, "frontier")["line"]
    assert line["mode"] == "markers"  # a ring, not a line
    np.testing.assert_allclose(numbers(line["x"]), frontier.points["volatility"])
    assert list(traces(figure, "method")) == KEYS
    for marker in traces(figure, "method").values():
        # All five print the same figures and sit on one spot: each box names them all.
        assert all(f"<b>{name}</b>" in marker["hovertemplate"] for name in METHOD_NAMES)
    text = tab_text(at, 0)
    assert text[0] == FRONTIER_SINGLE_POINT
    assert FRONTIER_INTRO not in text
    assert legend(at, 0) == METHOD_NAMES  # no line entry when there is no line
    # The axes are still a sensible window around the point, not Plotly's default for one value.
    for axis, column in [("xaxis", "volatility"), ("yaxis", "expected_return")]:
        low, high = figure["layout"][axis]["range"]
        assert low < frontier.points[column][0] < high
        assert 0.02 <= high - low <= 0.03


def test_a_frontier_error_is_a_calm_notice_and_the_rest_of_the_page_stays(monkeypatch):
    def fail(inputs, run, n_points=11):
        raise OptimizationError("Plain reason <b>from the package</b>.", detail="solver words")

    monkeypatch.setattr(optimizer.frontier, "efficient_frontier", fail)
    at = run_app()

    assert not at.exception
    assert chart(at, "frontier") is None
    text = tab_text(at, 0)
    assert len(text) == 1 and 'class="po-notice po-notice--info"' in text[0]
    assert "The chart could not be drawn" in text[0]
    assert "Plain reason &lt;b&gt;from the package&lt;/b&gt;." in text[0]
    assert "solver words" not in page_text(at)
    assert len(method_columns(at)) == 5
    assert list(traces(chart(at, "weights"), "method")) == KEYS


def test_an_unconfirmed_stretch_of_the_line_is_said_under_the_chart(monkeypatch):
    real = optimizer.frontier.efficient_frontier

    def approximate(inputs, run, n_points=11):
        frontier = real(inputs, run)
        frontier.unchecked_segments = 2
        return frontier

    monkeypatch.setattr(optimizer.frontier, "efficient_frontier", approximate)
    at = run_app()

    assert not at.exception
    notes = [v for v in tab_text(at, 0) if "po-chart-note" in v]
    assert notes == [
        f'<p class="po-chart-note">{FRONTIER_APPROXIMATE}</p>',
        f'<p class="po-chart-note">{FRONTIER_IN_SAMPLE}</p>',
    ]


def test_the_axes_are_percentages_fitted_to_the_data():
    at = run_app()
    inputs, run = package_run(at)
    frontier = efficient_frontier(inputs, run)

    layout = chart(at, "frontier")["layout"]
    assert layout["xaxis"]["title"]["text"] == "Volatility"
    assert layout["yaxis"]["title"]["text"] == "Average return"
    for axis, column in [("xaxis", "volatility"), ("yaxis", "expected_return")]:
        every = pd.concat([frontier.points[column], frontier.methods[column]])
        low, high = layout[axis]["range"]
        span = every.max() - every.min()
        assert low < every.min() and every.max() < high  # nothing on the edge
        assert low > 0  # not started at zero by reflex
        assert span < high - low <= 1.3 * max(span, 0.02)  # and not blown up either
        assert layout[axis]["tickformat"].endswith("%")
        assert layout[axis]["fixedrange"] is True
        assert (high - low) / layout[axis]["dtick"] <= 6  # few ticks: readable on a phone
    assert layout["showlegend"] is False and layout["dragmode"] is False


def test_the_charts_keep_streamlits_theme_off_and_hide_the_mode_bar():
    at = run_app()

    protos = [e.proto for e in at.get("plotly_chart")]
    assert len(protos) == 2
    for proto in protos:
        assert proto.theme == ""  # theme=None
        assert json.loads(proto.config)["displayModeBar"] is False
        assert proto.alt
        layout = json.loads(proto.spec)["layout"]
        assert layout["template"]["layout"]["font"]["family"] == "Inter, sans-serif"
        assert layout["template"]["layout"]["paper_bgcolor"] == "#FFFFFF"


def test_every_color_is_a_palette_color_and_each_method_has_its_own():
    at = run_app()
    theme = sys.modules["charts.theme"]

    assert theme.METHOD_COLORS == CONTRACT_COLORS
    frontier, weights = chart(at, "frontier"), chart(at, "weights")
    for kind in ["method", "halo"]:
        for key, trace in traces(frontier, kind).items():
            assert trace["marker"]["color"] == theme.METHOD_COLORS[key]
    for key, trace in traces(weights, "method").items():
        assert trace["marker"]["color"] == theme.METHOD_COLORS[key]
    assert traces(frontier, "frontier")["line"]["line"]["color"] == "#1A1A24"
    for figure in [frontier, weights]:
        used = set(re.findall(r"#[0-9A-Fa-f]{6}\b", json.dumps(figure)))
        assert used and used <= PALETTE
        assert "rgb(" not in json.dumps(figure)


# The weights chart.


def test_the_bars_are_the_packages_weights():
    at = run_app()
    _, run = package_run(at)

    figure = chart(at, "weights")
    bars = traces(figure, "method")
    assert list(bars) == KEYS
    assets = list(example_prices().columns)  # as in the selection
    for result in run.results:
        bar = bars[result.key]
        assert bar["type"] == "bar" and bar["orientation"] == "h"
        assert bar["y"] == assets == list(result.weights.index)
        np.testing.assert_allclose(numbers(bar["x"]), result.weights, rtol=1e-12, atol=0)
        assert bar["customdata"] == [format_percent(w) for w in result.weights]
        assert NAMES[result.key] in bar["hovertemplate"] and "%{customdata}" in bar["hovertemplate"]
    layout = figure["layout"]
    assert layout["barmode"] == "group" and layout["hovermode"] == "y unified"
    assert layout["xaxis"]["title"]["text"] == "Weight"
    assert layout["xaxis"]["range"][0] == 0  # bars start at zero
    assert layout["xaxis"]["range"][1] > max(r.weights.max() for r in run.results)
    assert layout["yaxis"]["autorange"] == "reversed"  # the first asset on top
    assert legend(at, 1) == METHOD_NAMES
    assert tab_text(at, 1)[0] == WEIGHTS_INTRO


def test_the_weights_chart_grows_with_the_assets_instead_of_squeezing_them():
    run_app()  # loads the app's modules
    weights_chart = sys.modules["charts.weights"]
    rng = np.random.default_rng(3)
    days = pd.bdate_range("2024-01-01", periods=300)
    heights = {}
    for n in [10, 30]:
        steps = rng.normal(0.0004, 0.012, (len(days), n))
        prices = pd.DataFrame(
            100 * np.exp(np.cumsum(steps, axis=0)),
            index=days,
            columns=[f"A{i:02d}" for i in range(n)],
        )
        run = run_all(build_inputs(prices, 0.04, 0.30))
        figure = weights_chart.figure(run, KEYS)
        assert [len(t.y) for t in figure.data] == [n] * len(run.results)
        assert list(figure.data[0].y) == list(prices.columns)
        heights[n] = figure.layout.height
        per_bar = (heights[n] - weights_chart.FRAME) / (n * len(run.results))
        assert per_bar >= 6  # every bar keeps a readable thickness
    assert 500 <= heights[10] <= 800 and heights[10] < heights[30] <= 1400
    assert weights_chart.figure(run, ["equal_weight"]).layout.height < heights[30] / 2


# Wording.


def test_the_chart_wording_is_the_one_in_labels():
    at = run_app()
    labels = sys.modules["labels"]

    assert labels.FRONTIER_INTRO == FRONTIER_INTRO  # the owner's sentence
    assert "looking back" in labels.FRONTIER_INTRO
    assert labels.FRONTIER_SINGLE_POINT == FRONTIER_SINGLE_POINT
    assert labels.FRONTIER_IN_SAMPLE == FRONTIER_IN_SAMPLE
    assert labels.FRONTIER_APPROXIMATE == FRONTIER_APPROXIMATE
    assert labels.WEIGHTS_INTRO == WEIGHTS_INTRO and labels.WEIGHTS_NONE == WEIGHTS_NONE
    for sentence in [
        FRONTIER_SINGLE_POINT,
        FRONTIER_IN_SAMPLE,
        FRONTIER_APPROXIMATE,
        WEIGHTS_INTRO,
        WEIGHTS_NONE,
        *FRONTIER_INTRO.replace(". ", ".\n").split("\n"),
    ]:
        assert one_sentence(sentence), sentence
    for word in ["better", "best", "should", "recommend", "will "]:
        assert word not in (FRONTIER_INTRO + FRONTIER_IN_SAMPLE + WEIGHTS_INTRO).lower()

    assert tab_text(at, 0)[0] == labels.FRONTIER_INTRO
    assert FRONTIER_APPROXIMATE not in page_text(at)  # nothing unconfirmed on the example
    assert tab_text(at, 0)[-1] == f'<p class="po-chart-note">{labels.FRONTIER_IN_SAMPLE}</p>'
    frontier, weights = chart(at, "frontier"), chart(at, "weights")
    assert traces(frontier, "frontier")["line"]["name"] == labels.FRONTIER_NAME
    assert frontier["layout"]["xaxis"]["title"]["text"] == labels.label("volatility")
    assert frontier["layout"]["yaxis"]["title"]["text"] == labels.label("expected_return")
    assert weights["layout"]["xaxis"]["title"]["text"] == labels.WEIGHTS_AXIS
    alts = [e.proto.alt for e in at.get("plotly_chart")]
    assert alts == [labels.FRONTIER_ALT, labels.WEIGHTS_ALT]


def test_the_chart_and_tab_code_writes_no_sentence_of_its_own():
    app = STYLE_FILE.parent.parent
    files = ["charts/frontier.py", "charts/weights.py", "components/tabs.py"]
    files += ["components/tab_comparison.py", "components/tab_weights.py"]
    for name in files:
        source = (app / name).read_text(encoding="utf-8")
        code = re.sub(r'""".*?"""', "", source, flags=re.S)  # docstrings are not on screen
        code = re.sub(r"#.*", "", code)
        literals = re.findall(r'"([^"\n]*)"', code)
        assert not [text for text in literals if text.count(" ") >= 2], name


def test_a_relabelled_metric_reaches_the_chart():
    at = run_app()
    labels = sys.modules["labels"]
    labels.METRICS["volatility"] = dataclasses.replace(labels.METRICS["volatility"], label="Swings")
    at.run()

    figure = chart(at, "frontier")
    assert figure["layout"]["xaxis"]["title"]["text"] == "Swings"
    assert "Swings" in traces(figure, "method")["equal_weight"]["hovertemplate"]


# The cache.


def test_the_frontier_is_computed_once_in_the_cache_not_in_the_rendering(monkeypatch):
    real = optimizer.frontier.efficient_frontier
    calls = []

    def counted(inputs, run, n_points=11):
        calls.append(inputs.max_weight)
        return real(inputs, run)

    monkeypatch.setattr(optimizer.frontier, "efficient_frontier", counted)
    at = run_app()
    at.run()
    at.checkbox(key="pick-risk_parity").uncheck().run()  # the selection is not in the key
    assert calls == [0.30]

    at.slider(key="max_weight").set_value(20).run()
    assert calls == [0.30, 0.20]
    for name in ["charts/frontier.py", "components/tab_comparison.py"]:
        source = (STYLE_FILE.parent.parent / name).read_text(encoding="utf-8")
        assert "efficient_frontier" not in source


def test_the_frontier_cache_key_holds_the_asset_types():
    run_app()  # loads the app's modules
    cache = sys.modules["cache"]

    parameters = list(inspect.signature(cache.frontier).parameters)
    assert parameters == ["price_frame", "rf", "max_weight", "covariance", "types"]
    assert hasattr(cache.frontier, "clear")  # an st.cache_data function

    prices = example_prices()[["AAPL", "MSFT", "KO"]]
    stocks = cache.types_key(dict.fromkeys(prices.columns, "equity"))
    crypto = cache.types_key(dict.fromkeys(prices.columns, "cryptocurrency"))
    as_stocks = cache.frontier(prices, 0.04, 0.5, "sample", stocks)
    as_crypto = cache.frontier(prices, 0.04, 0.5, "sample", crypto)
    # Same prices, another annualization (252 against 365): a key without the types would
    # hand back the first result for both.
    ratio = as_crypto.points["volatility"][0] / as_stocks.points["volatility"][0]
    assert ratio == pytest.approx(np.sqrt(365 / 252), rel=1e-6)
    inputs = build_inputs(prices, 0.04, 0.5, asset_types=dict(crypto))
    expected = efficient_frontier(inputs, run_all(inputs))
    pd.testing.assert_frame_equal(as_crypto.points, expected.points)
    pd.testing.assert_frame_equal(as_crypto.methods, expected.methods)


def test_a_failed_minimum_variance_leaves_the_page_standing(monkeypatch):
    # The package's own path to a frontier error: minimum variance has no answer.
    def fail(self, inputs):
        raise OptimizationError("No answer for minimum variance.")

    monkeypatch.setattr(MinVariance, "weights", fail)
    at = run_app()

    assert not at.exception
    assert chart(at, "frontier") is None
    assert "The chart could not be drawn" in tab_text(at, 0)[0]
    assert "No answer for minimum variance." in tab_text(at, 0)[0]
    assert "min_variance" not in traces(chart(at, "weights"), "method")


# Styling a test can hold: the stylesheet's rules.


def rules() -> dict[str, str]:
    """{selector: every declaration given to it anywhere in the stylesheet}."""
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    found = {}
    for selector, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", css):
        selector = " ".join(selector.split())
        found[selector] = found.get(selector, "") + body
    return found


def test_the_empty_state_message_is_centered_at_every_width():
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    found = rules()

    message = '.stMainBlockContainer [data-testid="stMarkdownContainer"] .po-empty p'
    assert "text-align: center;" in found[message]
    assert "text-align: center;" in found[".po-empty"]  # the heading
    # No other rule names the message, so nothing sets it left; and the phone rule for body
    # paragraphs has one class-level selector fewer, so it cannot win at any width.
    assert [s for s in found if ".po-empty p" in s] == [message]
    phone = '.stMainBlockContainer [data-testid="stMarkdownContainer"] p'
    assert "text-align: left;" in found[phone] or "text-align: justify;" in found[phone]
    assert len(re.findall(r"\.[\w-]+|\[[^\]]+\]", message)) > len(
        re.findall(r"\.[\w-]+|\[[^\]]+\]", phone)
    )
    assert "po-empty p" not in re.search(r"@media \(max-width: 640px\) \{(.*)\n\}\n", css, re.S)[1]


def test_the_table_fits_its_frame_by_wrapping_method_names_only():
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    found = rules()

    assert "width: 100%;" in found[".po-table"]
    assert "white-space: nowrap;" in found[".po-table th, .po-table td"]  # figures, metric names
    assert "white-space: normal;" in found[".po-table thead th"]  # a method's name may wrap
    assert "overflow-x: auto;" in found[".po-table-wrap"]  # sideways scroll only inside the frame
    assert "position: sticky;" in found[".po-table th:first-child"]
    # The dot takes no room on the line, so it never sits alone above a wrapped name.
    dot = found[".po-table thead th .po-dot"]
    assert "margin-left: -1rem;" in dot and "margin-right: 0.4rem;" in dot
    assert "width: 0.6rem;" in found[".po-dot"]
    # Tighter cells go by the frame's own width, not the screen's.
    assert "container-type: inline-size;" in found[".po-table-wrap"]
    assert re.search(r"@container \(max-width: 44rem\) \{\s*\.po-table th,\s*\.po-table td \{", css)


def test_the_chart_frames_and_the_legend_are_styled():
    at = run_app()
    found = rules()

    frame = found[".st-key-po-chart-frontier, .st-key-po-chart-weights"]
    assert "border-radius: 16px;" in frame and "background: #FFFFFF;" in frame
    assert "flex-wrap: wrap;" in found[".po-legend"]  # wraps on a phone
    markup = "".join(tab_text(at, 0))
    for key in KEYS:  # the legend's dots take the method colors like the table's headers
        assert f'<span class="po-legend__item po-method--{key}"><span class="po-dot"></span>' in (
            markup
        )
