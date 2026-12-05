"""AppTest tests for the tabs under the comparison table (Comparison and Weights), offline.

The charts are read back from what the app sends to the browser (the Plotly figure as JSON)
and compared with the package's own results, computed here independently.
"""

import base64
import dataclasses
import inspect
import io
import itertools
import json
import math
import re
import sys
import tomllib
from html import unescape
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import optimizer.data
import optimizer.frontier
from optimizer.constraints import default_max_weight
from optimizer.data import DEFAULT_PRESET
from optimizer.estimators import build_inputs
from optimizer.frontier import (
    CLOUD_CAPTION,
    NO_TANGENCY,
    TOO_LONG,
    capital_market_line,
    efficient_frontier,
    random_cloud,
    target_risk_portfolio,
    target_risk_range,
)
from optimizer.methods import METHODS, MaxSharpe, MinVariance, OptimizationError
from optimizer.metrics import run_all
from optimizer.narrative import format_percent
from test_app_phone_tables import rules as css_rules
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


def example_targets() -> SimpleNamespace:
    """Positions on the example's target slider, in percent, for the tests that move it. Each
    is worked out here from the package's range for the example on its saved prices, never
    typed: the saved data is refreshed every month, and only tests/test_example_figures.py
    pins its figures. The prices are read as the app reads them for the example, from the
    saved file alone: this runs when the tests are collected, before the fixture that keeps
    Yahoo out is in place.

    `opens` is the first step with a fully invested portfolio and `top` the last step of the
    range; `with_cash` lies below the minimum-variance volatility (one answer, with cash);
    `two` are two steps between `opens` and the maximum-Sharpe volatility, a third and two
    thirds of the way (two answers); `fully` lies between the maximum-Sharpe volatility and
    `top` (one answer, fully invested); `whole` is a whole number of percent on the slider."""
    rf = round(optimizer.data.saved_risk_free().rate * 100, 2) / 100  # the slider's default
    saved = optimizer.data.saved_prices(list(DEFAULT_PRESET), 5).prices
    inputs = build_inputs(saved, rf, default_max_weight(len(DEFAULT_PRESET)))
    limits = target_risk_range(efficient_frontier(inputs, run_all(inputs)))
    top = math.floor(round(limits.highest * 1000, 9)) / 10
    opens = min(math.ceil(round(limits.fully_invested_from * 1000, 9)) / 10, top)
    tangency = limits.tangency * 100
    found = SimpleNamespace(
        opens=opens,
        top=top,
        with_cash=round(opens / 2, 1),
        two=tuple(round(opens + (tangency - opens) * share, 1) for share in (1 / 3, 2 / 3)),
        fully=round((tangency + top) / 2, 1),
        whole=float(math.floor(opens)),
    )
    # What the tests below rely on. If a refresh of the saved prices ever breaks one of these,
    # the example's range has become too narrow for that kind of position, and the tests that
    # use it need another selection: nothing here is a figure to update.
    assert 0 < found.with_cash < limits.fully_invested_from * 100
    assert opens < found.two[0] < found.two[1] < tangency - 0.1
    assert tangency < found.fully <= top
    assert 0 < found.whole <= top
    return found


TARGETS = example_targets()
CONTRACT_COLORS = {  # docs/CONTRACTS.md
    "equal_weight": "#6B6878",
    "min_variance": "#3A8DF2",
    "max_sharpe": "#820AD1",
    "risk_parity": "#0BA376",
    "inverse_volatility": "#BE8610",  # amber, the owner's addition for this method
}
PALETTE = {  # CLAUDE.md, design system
    "#820AD1",
    "#3A8DF2",
    "#1F6FD4",
    "#0BA376",
    "#BE8610",  # the one method color outside the brand palette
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
# At a cap below 100%; at 100% the clause ", within the max weight per asset" goes.
FRONTIER_INTRO = (
    "The line shows, looking back, the highest average return available for each level of "
    "volatility, within the max weight per asset. Points below it earned less for the risk "
    "they took."
)
FRONTIER_INTRO_NO_CAP = FRONTIER_INTRO.replace(", within the max weight per asset", "")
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
WEIGHTS_INTRO = "Each cell is the share of the portfolio that a method puts in one asset."
WEIGHTS_SHADE = "Shade: darker means a larger weight."
STRONGEST = 0.5  # the strongest tint: violet at half strength, at the largest weight shown
METHOD_HEADER = r'<th scope="col" class="po-method--(\w+)"><span class="po-dot"></span>([^<]+)</th>'
NO_RESULT = ("–", ' class="po-table__none" aria-label="No result"')


def chart(at: AppTest, key: str) -> dict | None:
    """The Plotly figure the app drew under `key` ("frontier"), or None."""
    found = [e.proto for e in at.get("plotly_chart") if e.proto.id.endswith(f"-{key}")]
    assert len(found) <= 1
    return json.loads(found[0].spec) if found else None


def frontier_charts(at: AppTest) -> list:
    """The Comparison tab's chart elements (the Risk tab draws its own, tests/test_app_risk.py)."""
    return [e for e in at.get("plotly_chart") if e.proto.id.endswith("-frontier")]


def numbers(encoded) -> np.ndarray:
    """A trace's x or y: Plotly sends numpy arrays as base64 with their dtype."""
    if isinstance(encoded, dict):
        return np.frombuffer(base64.b64decode(encoded["bdata"]), dtype=encoded["dtype"])
    return np.asarray(encoded, dtype=float)


def traces(figure: dict, kind: str) -> dict[str, dict]:
    """{method key (or "line"): trace} for the traces of one kind."""
    return {t["meta"].get("key", "line"): t for t in figure["data"] if t["meta"]["kind"] == kind}


def package_run(at: AppTest, cap: float = 1.0):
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


SHARE = " share a point on the chart, marked "


def all_chart_notes(at: AppTest) -> list[str]:
    found = [re.fullmatch(r'<p class="po-chart-note">(.*)</p>', v) for v in tab_text(at, 0)]
    return [unescape(m.group(1)) for m in found if m]


def chart_notes(at: AppTest) -> list[str]:
    """The quiet lines under the frontier chart, in page order, without the lines about
    methods on one point: whether two methods of the example print alike depends on the saved
    prices, so those lines are checked against the results (`shared_lines`, `sharing`)."""
    return [note for note in all_chart_notes(at) if SHARE not in note]


def shared_lines(at: AppTest) -> list[str]:
    """The lines under the chart about methods on one point; they come before the others."""
    notes = all_chart_notes(at)
    found = [note for note in notes if SHARE in note]
    assert notes[: len(found)] == found
    return found


def sharing(run, selected: list[str] | None = None) -> list[list[str]]:
    """Names of the ticked methods of a run that print the same three figures, one list per
    point that two or more share, computed here from the results."""
    groups = {}
    for result in run.results:
        if selected is None or result.key in selected:
            groups.setdefault(tuple(shown(vars(result))), []).append(NAMES[result.key])
    return [names for names in groups.values() if len(names) > 1]


def expected_shared_lines(run, selected: list[str] | None = None) -> list[str]:
    return [
        f"{', '.join(names[:-1])} and {names[-1]}{SHARE}×{len(names)}."
        for names in sharing(run, selected)
    ]


def weights_markup(at: AppTest) -> str:
    found = [v for v in tab_text(at, 1) if "po-table--weights" in v]
    assert len(found) == 1
    return found[0]


def weights_table(markup: str) -> tuple[list[str], dict[str, list[tuple[str, str]]]]:
    """(method names of the columns, {asset: [(cell text, cell attributes), ...]}) of a weights
    table, in page order."""
    names = [unescape(name) for _, name in re.findall(METHOD_HEADER, markup)]
    rows = {}
    for asset, cells in re.findall(
        r'<tr><th scope="row">([^<]*)(?:<span class="po-asset-name">[^<]*</span>)?</th>'
        r"(<td.*?)</tr>",
        markup,
    ):
        tds = re.findall(r"<td([^>]*)>([^<]*)</td>", cells)
        assert len(tds) == len(names)
        rows[unescape(asset)] = [(text, attrs) for attrs, text in tds]
    return names, rows


def shade(attrs: str) -> float:
    """The weight a cell hands to the stylesheet's scale; 0 for a cell with no fill."""
    stated = re.search(r' style="--w: (\d\.\d{4})"$', attrs)
    if stated:
        assert attrs == f' class="po-heat"{stated.group(0)}'
        return float(stated.group(1))
    assert attrs == ' class="po-heat po-heat--zero"'
    return 0.0


def table_cap(markup: str) -> float:
    """The top of the shade scale the table hands to the stylesheet (--cap): the largest weight."""
    found = re.findall(
        r'<table class="po-table po-table--weights" style="--cap: (\d\.\d{4})">', markup
    )
    assert len(found) == 1
    return float(found[0])


def tint(weight: float, cap: float) -> float:
    """The violet's strength the stylesheet's rule gives a cell, written out in Python:
    min(--w / --cap, 1) * 0.5 (the rule itself is pinned in the shade test)."""
    return min(weight / cap, 1) * STRONGEST


def tints(at: AppTest) -> list[tuple[float, float]]:
    """(printed weight as a fraction, tint) for every cell of the weights table, all columns."""
    markup = weights_markup(at)
    cap = table_cap(markup)
    _, rows = weights_table(markup)
    cells = [cell for row in rows.values() for cell in row]
    return [(float(text.rstrip("%")) / 100, tint(shade(attrs), cap)) for text, attrs in cells]


def on_white(alpha: float, color: str = "#820AD1") -> list[float]:
    """A color at this strength over a white cell, as the 0 to 255 values a screen shows."""
    return [round(alpha * c + (1 - alpha) * 255) for c in rgb(color)]


def fake_run(weights: dict[str, pd.Series]) -> SimpleNamespace:
    """What the weights table reads of a RunResult."""
    return SimpleNamespace(results=[SimpleNamespace(key=k, weights=w) for k, w in weights.items()])


# The frame.


def test_the_tabs_are_the_listed_ones_and_the_table_is_above_them():
    at = run_app()

    assert not at.exception
    labels, tabs = sys.modules["labels"], sys.modules["components.tabs"]
    listed = [name for name, _ in tabs.TABS]
    assert [t.label for t in at.tabs] == listed  # no tab that is not in the list
    assert listed == ["Comparison", "Weights", "Risk", "Inputs", "Data", "Returns", "Methodology"]
    assert listed[:2] == [labels.TAB_COMPARISON, labels.TAB_WEIGHTS]
    text = page_text(at).lower()
    assert "coming soon" not in text
    # The table stays above the tabs, outside them (review T2): it is not inside any tab, and
    # on the page it comes before everything the first tab draws.
    assert len(method_columns(at)) == 5
    inside = [v for tab in at.tabs for v in (m.value for m in tab.markdown)]
    assert not any('class="po-table"' in v for v in inside)
    page = [m.value for m in at.markdown]
    table = next(i for i, v in enumerate(page) if 'class="po-table"' in v)
    assert table < page.index(tab_text(at, 0)[0])
    assert table < min(page.index(v) for v in inside)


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
    # The box's title is each point's own (H14): the line's name, or the name of the drawn
    # method whose point it is (the minimum-variance and maximum-Sharpe portfolios are on it).
    assert line["hovertemplate"].startswith("%{customdata[4]}<br>")
    methods = frontier.methods
    titled = set()
    for hover in line["customdata"]:
        found = re.findall(r"<b>([^<]+)</b>", hover[4])
        same = [NAMES[k] for k in methods.index if shown(methods.loc[k]) == hover[:3]]
        assert found == (same or ["Efficient frontier"])
        titled |= set(found)
    # Where the line meets a method's point the box names the method: here the two portfolios
    # the line passes through.
    assert {"Minimum variance", "Maximum Sharpe"} <= titled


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
        assert hover[:3] == shown(vars(result))
        cells = columns[NAMES[result.key]]  # the same text as the table's cells
        assert hover[:3] == [cells[row][0] for row in ["Average return", "Volatility", "Sharpe"]]
        # Every method's box lists its largest holdings, as the line's does (H14).
        assert "Largest holdings" in marker["hovertemplate"]
        top = result.weights.sort_values(ascending=False).head(3)
        for asset, weight in top.items():
            if format_percent(weight) != "0.0%":
                assert f">{asset}</span>  <b>{format_percent(weight)}</b>" in hover[3]
        assert 1 <= hover[3].count("<br>") + 1 <= 3
        assert f"<b>{NAMES[result.key]}</b>" in marker["hovertemplate"]
        # Its own name and three figures; a method that prints like it is named there too.
        alike = [r for r in run.results if shown(vars(r)) == shown(vars(result))]
        assert marker["hovertemplate"].count("<b>") == 3 + len(alike)
        assert all(f"<b>{NAMES[r.key]}</b>" in marker["hovertemplate"] for r in alike)
        assert marker["name"] == NAMES[result.key]
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES]


def test_unticking_a_method_removes_its_marker_and_its_weights_column():
    at = run_app()
    before = chart(at, "frontier")["layout"]

    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    left = [k for k in KEYS if k != "max_sharpe"]
    figure = chart(at, "frontier")
    assert list(traces(figure, "method")) == list(traces(figure, "halo")) == left
    names, rows = weights_table(weights_markup(at))
    assert names == [NAMES[k] for k in left]  # its column is gone from the weights table
    assert all(len(cells) == 4 for cells in rows.values())
    assert "Maximum Sharpe" not in legend(at, 0)
    # The line and the axes do not move with the selection.
    assert len(traces(figure, "frontier")) == 1
    for axis in ["xaxis", "yaxis"]:
        assert figure["layout"][axis]["range"] == before[axis]["range"]


def test_a_failed_method_has_no_marker_and_a_column_of_dashes(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()

    assert not at.exception
    left = [k for k in KEYS if k != "max_sharpe"]
    assert list(traces(chart(at, "frontier"), "method")) == left
    assert "Maximum Sharpe" not in legend(at, 0)
    # The weights table keeps its column, with dashes, like the comparison table.
    names, rows = weights_table(weights_markup(at))
    assert names == METHOD_NAMES and len(rows) == 10
    for cells in rows.values():
        assert cells[2] == NO_RESULT
        assert all(text.endswith("%") for text, _ in cells[:2] + cells[3:])
    assert len(method_columns(at)) == 5


def test_only_a_failed_method_selected_still_draws_both_tabs(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()
    for key in [k for k in KEYS if k != "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    names, rows = weights_table(weights_markup(at))
    assert names == ["Maximum Sharpe"]
    assert list(rows) == list(example_prices().columns)
    assert all(cells == [NO_RESULT] for cells in rows.values())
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
    assert FRONTIER_INTRO not in text and FRONTIER_INTRO_NO_CAP not in text
    # No line entry when there is no line: the ring has its own.
    assert legend(at, 0) == ["Efficient frontier (one point)", *METHOD_NAMES]
    assert '<span class="po-legend__ring"></span>Efficient frontier (one point)' in "".join(text)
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
    assert weights_table(weights_markup(at))[0] == METHOD_NAMES


def test_an_unconfirmed_stretch_of_the_line_is_said_under_the_chart(monkeypatch):
    real = optimizer.frontier.efficient_frontier

    def approximate(inputs, run, n_points=11):
        frontier = real(inputs, run)
        frontier.unchecked_segments = 2
        return frontier

    monkeypatch.setattr(optimizer.frontier, "efficient_frontier", approximate)
    at = run_app()

    assert not at.exception
    assert chart_notes(at) == [FRONTIER_APPROXIMATE, FRONTIER_IN_SAMPLE]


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


def test_the_chart_keeps_streamlits_theme_off_and_hides_the_mode_bar():
    at = run_app()

    protos = [e.proto for e in at.get("plotly_chart")]
    # The frontier, then the Risk tab's two (tests/test_app_risk.py, the heatmap among them, on
    # that tab only) and the Returns tab's growth; the weights are a table.
    assert [p.id.rsplit("-", 1)[-1] for p in protos] == [
        "frontier",
        "risk",
        "correlation",
        "growth",
    ]
    for proto in protos:
        assert proto.theme == ""  # theme=None
        assert json.loads(proto.config)["displayModeBar"] is False
        assert proto.alt
        layout = json.loads(proto.spec)["layout"]
        assert layout["template"]["layout"]["font"]["family"] == "Inter, sans-serif"
        assert layout["template"]["layout"]["paper_bgcolor"] == "#FFFFFF"


def test_every_chart_color_is_a_palette_color_and_each_method_has_its_own():
    at = run_app()
    theme = sys.modules["charts.theme"]

    assert theme.METHOD_COLORS == CONTRACT_COLORS
    assert len(set(theme.METHOD_COLORS.values())) == 5
    frontier = chart(at, "frontier")
    for kind in ["method", "halo"]:
        for key, trace in traces(frontier, kind).items():
            assert trace["marker"]["color"] == theme.METHOD_COLORS[key]
    for key, trace in traces(frontier, "method").items():
        # The box says whose it is with a dot in the method's color before the name.
        dot = f'<span style="color:{theme.METHOD_COLORS[key]}">●</span> <b>{NAMES[key]}</b>'
        assert dot in trace["hovertemplate"].split("<br>")[: len(KEYS)]
    assert traces(frontier, "frontier")["line"]["line"]["color"] == "#1A1A24"
    used = set(re.findall(r"#[0-9A-Fa-f]{6}\b", json.dumps(frontier)))
    assert used and used <= PALETTE
    assert "rgb(" not in json.dumps(frontier)
    # Outside the method traces nothing is drawn in the method-only color.
    others = [t for t in frontier["data"] if "key" not in t["meta"]]
    assert "#BE8610" not in json.dumps(others) + json.dumps(frontier["layout"]["xaxis"])


def test_the_method_colors_come_from_one_place():
    # A method color written anywhere else (a stylesheet rule, the config, a chart module)
    # would drift from METHOD_COLORS; each of these fails if one is.
    at = run_app()
    theme = sys.modules["charts.theme"]
    app = STYLE_FILE.parent.parent

    # The stylesheet: the file sets --method nowhere and never names the method-only amber;
    # the injected sheet's method rules are exactly the map, one per method.
    css = STYLE_FILE.read_text(encoding="utf-8")
    assert "--method:" not in css and "#BE8610" not in css.upper()
    sheet = sys.modules["components.page"].stylesheet()
    declared = re.findall(
        r"\.po-method--(\w+), \.st-key-pick-(\w+) \{ --method: (#[0-9A-Fa-f]{6}); \}", sheet
    )
    assert declared == [(key, key, color) for key, color in theme.METHOD_COLORS.items()]
    assert sheet.count("--method:") == len(theme.METHOD_COLORS)
    # Every dot is painted with its method's variable, and nothing else paints one.
    dot_rules = [body for selector, body in rules().items() if "po-dot" in selector]
    assert any("background: var(--method);" in body for body in dot_rules)
    assert not any(re.search(r"background: (?!var\(--method\))", body) for body in dot_rules)
    assert not [m.value for m in at.markdown if "po-dot" in m.value and 'po-dot" style' in m.value]
    # The config's list for native charts repeats the map, in order.
    config = tomllib.loads((app.parent / ".streamlit" / "config.toml").read_text())
    assert config["theme"]["chartCategoricalColors"] == list(theme.METHOD_COLORS.values())
    # No chart or component names a color itself: hex values live in theme.py only (the
    # stylesheet has the brand palette, checked above for the method-only color).
    for source in [*app.glob("charts/*.py"), *app.glob("components/*.py"), app / "Home.py"]:
        if source.name != "theme.py":
            assert not re.findall(r"#[0-9A-Fa-f]{6}\b", source.read_text(encoding="utf-8")), source
    # A changed color reaches the stylesheet and the chart with no other edit.
    theme.METHOD_COLORS["risk_parity"] = "#123456"
    at.run()
    assert "--method: #123456" in sys.modules["components.page"].stylesheet()
    assert traces(chart(at, "frontier"), "method")["risk_parity"]["marker"]["color"] == "#123456"


# The weights table.


def test_the_weights_table_is_the_packages_weights():
    at = run_app()
    _, run = package_run(at)

    markup = weights_markup(at)
    names, rows = weights_table(markup)
    assert names == METHOD_NAMES  # the selected methods, in the fixed order
    assert list(rows) == list(example_prices().columns)  # the assets, as in the selection
    for column, result in enumerate(run.results):
        for asset, weight in result.weights.items():
            text, attrs = rows[asset][column]
            assert text == format_percent(weight)  # the table's formatter
            assert shade(attrs) == (0.0 if text == "0.0%" else round(weight, 4))
    # A real table with the comparison table's frame and header cells.
    largest = max(w.max() for r in run.results for w in [r.weights])
    assert markup.startswith(
        '<div class="po-table-wrap" role="region" '
        'aria-label="Weights of each asset under the selected methods" tabindex="0">'
        f'<table class="po-table po-table--weights" style="--cap: {largest:.4f}">'
        '<caption class="po-sr">Weights of each asset under the selected methods</caption>'
        '<thead><tr><th scope="col"><span class="po-sr">Asset</span></th>'
    )
    assert [key for key, _ in re.findall(METHOD_HEADER, markup)] == KEYS
    assert markup.count('<th scope="row">') == 10 and "<script" not in markup
    assert tab_text(at, 1)[0] == WEIGHTS_INTRO
    caption = "Shade: darker means a larger weight."
    hint = (
        '<p class="po-swipe"><span class="po-swipe__wide">Scroll the table sideways to see the '
        'other methods.</span><span class="po-swipe__narrow">Swipe the table to see the other '
        "methods.</span></p>"
    )
    assert markup.endswith(f'</table></div>{hint}<p class="po-table-note">{caption}</p>')
    assert one_sentence(WEIGHTS_INTRO)


def test_the_shade_is_straight_in_weight_over_cap_and_one_scale_across_columns():
    at = run_app()

    cells = tints(at)  # every column together
    assert len(cells) == 50 and len({t for _, t in cells}) > 10
    top = max(w for w, _ in cells)  # the largest weight shown is the table's scale
    for weight, strength in cells:
        # Straight: the printed weight over the largest, to the printing's rounding (0.05 points).
        assert strength == pytest.approx(weight / top * STRONGEST, abs=0.0005 / top)
    for (w1, s1), (w2, s2) in itertools.combinations(cells, 2):
        if w1 > w2:
            assert s1 >= s2  # a larger weight never has a lighter shade
        if w1 == w2:
            assert abs(s1 - s2) < 0.002  # equal on screen: the same shade, to the rounding
    # The cell states its weight and the table its cap; the proportion is the stylesheet's.
    _, rows = weights_table(weights_markup(at))
    equal_weight = [row[0] for row in rows.values()]
    assert equal_weight == [("10.0%", ' class="po-heat" style="--w: 0.1000"')] * 10
    # The largest weight shown is the strongest tint, and only it; 0% has none.
    strongest = max(t for _, t in cells)
    assert strongest == pytest.approx(STRONGEST, abs=1e-9)
    assert {w for w, t in cells if t == pytest.approx(STRONGEST, abs=1e-9)} == {top}
    assert all(t == 0 for w, t in cells if w == 0)
    # One scale for the table, not one per column: a smaller weight in another column is lighter.
    _, rows = weights_table(weights_markup(at))
    columns = list(zip(*rows.values(), strict=True))
    peaks = [max(shade(attrs) for _, attrs in column) for column in columns]
    assert len(set(peaks)) > 1  # the columns peak at different weights
    low = min(range(len(columns)), key=peaks.__getitem__)
    assert peaks[low] < top
    assert tint(peaks[low], top) < STRONGEST  # that column's own peak is lighter than the top

    found = rules()
    scale = found[".po-table td.po-heat"]
    # One rule, a straight line: the violet at half strength times weight over cap, at most 1.
    assert re.findall(r"background: ([^;]+);", scale) == [
        "rgb(130 10 209 / calc(min(var(--w) / var(--cap), 1) * 0.5))"
    ]
    assert (130, 10, 209) == rgb("#820AD1")  # the brand violet
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    assert "pow(" not in css and "sqrt(" not in css and "<" not in css
    assert [s for s in found if "po-heat" in s] == [
        ".po-table td.po-heat",
        ".po-table td.po-heat--zero",
    ]


def test_a_weight_at_the_cap_gets_the_strongest_tint_and_above_it_no_more():
    assert tint(0.30, 0.30) == STRONGEST
    assert tint(0.30001, 0.30) == STRONGEST  # above the cap by rounding: clamped
    assert tint(0.15, 0.30) == STRONGEST / 2
    assert tint(0.0, 0.30) == 0


def test_the_printed_weight_stays_readable_on_every_shade():
    # The ink on the strongest tint over a white cell; lighter tints only raise it.
    strongest = contrast(on_white(STRONGEST), rgb("#1A1A24"))
    assert strongest >= 4.5
    assert strongest == pytest.approx(6.33, abs=0.01)
    assert contrast(rgb("#FFFFFF"), rgb("#1A1A24")) > strongest  # a cell with almost no tint
    # A "0.0%" cell: secondary grey on white, no fill.
    assert contrast(rgb("#FFFFFF"), rgb("#6B6878")) >= 4.5


def test_at_a_lower_cap_every_cell_on_the_cap_has_the_strongest_tint():
    at = run_app()
    at.slider(key="max_weight").set_value(15).run()

    assert not at.exception
    markup = weights_markup(at)
    assert table_cap(markup) == 0.15  # the largest weight shown is the cap
    caption = "Shade: darker means a larger weight."  # the same words at every cap
    assert markup.endswith(f'<p class="po-table-note">{caption}</p>')
    cells = tints(at)
    on_cap = [t for w, t in cells if w == 0.15]
    assert len(on_cap) >= 2  # several cells sit on the cap on the example
    assert all(t == pytest.approx(STRONGEST, abs=1e-9) for t in on_cap)
    # Equal weight is 10%: two thirds of the strongest tint, as the scale is weight over 15%.
    _, rows = weights_table(markup)
    text, attrs = next(iter(rows.values()))[0]  # equal weight, first asset
    assert text == "10.0%"
    assert tint(shade(attrs), 0.15) == pytest.approx(STRONGEST * 10 / 15)
    for weight, strength in cells:
        assert strength == pytest.approx(min(weight / 0.15, 1) * STRONGEST, abs=0.0005 / 0.15)


def test_the_example_is_one_scale_up_to_its_largest_weight():
    at = run_app()  # the example opens at 100%
    assert at.slider(key="max_weight").value == 100

    assert not at.exception
    cells = tints(at)
    top = max(w for w, _ in cells)
    assert top < 1  # no method puts everything in one asset, so the cap is not the scale
    assert table_cap(weights_markup(at)) == pytest.approx(top, abs=0.0005)
    strongest = [(w, t) for w, t in cells if t == pytest.approx(STRONGEST, abs=1e-9)]
    assert strongest and all(w == top for w, _ in strongest)  # only the largest weight
    assert not [w for w, t in cells if w == 0 and t != 0]  # 0% has no fill
    assert any(w == 0 for w, _ in cells)


def test_a_cap_at_one_over_n_puts_every_cell_at_the_strongest_tint():
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()  # ten assets: every weight is 10%

    assert not at.exception
    cells = tints(at)
    assert len(cells) == 50
    assert all(w == 0.10 and t == pytest.approx(STRONGEST, abs=1e-3) for w, t in cells)


def test_a_weight_that_prints_as_zero_has_no_fill_and_no_dash():
    at = run_app()
    _, run = package_run(at)

    _, rows = weights_table(weights_markup(at))
    by_key = {r.key: r for r in run.results}
    zeros = by_key["max_sharpe"].weights[lambda w: w < 0.0005]
    assert len(zeros) >= 2  # maximum Sharpe leaves assets out on the example
    for asset in zeros.index:
        assert rows[asset][2] == ("0.0%", ' class="po-heat po-heat--zero"')
    assert not any(text == "–" for cells in rows.values() for text, _ in cells)
    zero = rules()[".po-table td.po-heat--zero"]
    assert "background: none;" in zero and "color: #6B6878;" in zero
    # Just above the line a cell has its fill; just below it prints as zero.
    tab_weights = sys.modules["components.tab_weights"]
    assert tab_weights.cell(0.00049) == '<td class="po-heat po-heat--zero">0.0%</td>'
    assert tab_weights.cell(0.0005) == '<td class="po-heat" style="--w: 0.0005">0.1%</td>'
    assert tab_weights.cell(1.0) == '<td class="po-heat" style="--w: 1.0000">100.0%</td>'
    # "Prints as zero" is decided on the number, by the formatter's own rounding.
    labels = sys.modules["labels"]
    for value in [-0.0004, 0.0, 0.0004, 0.00049999, 0.0005, 0.00051, 0.001, 0.3, 1.0]:
        assert labels.prints_as_zero(value) == (format_percent(value) == "0.0%"), value
    for value in [i / 7919 * 0.004 - 0.002 for i in range(7919)]:
        assert labels.prints_as_zero(value) == (format_percent(value) == "0.0%"), value


def test_thirty_assets_are_thirty_rows():
    run_app()  # loads the app's modules
    tab_weights = sys.modules["components.tab_weights"]
    rng = np.random.default_rng(3)
    days = pd.bdate_range("2024-01-01", periods=300)
    steps = rng.normal(0.0004, 0.012, (len(days), 30))
    assets = [f"A{i:02d}" for i in range(30)]
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), index=days, columns=assets)
    run = run_all(build_inputs(prices, 0.04, 0.30))

    names, rows = weights_table(tab_weights.table(assets, run, KEYS))
    assert names == METHOD_NAMES and list(rows) == assets
    assert len(run.results) >= 4
    for result in run.results:
        column = KEYS.index(result.key)
        assert [rows[a][column][0] for a in assets] == [format_percent(w) for w in result.weights]


def test_asset_names_are_escaped_in_the_weights_table():
    run_app()
    tab_weights = sys.modules["components.tab_weights"]
    assets = ["<b>X</b>", "A&B", '" onmouseover="x']
    run = fake_run({"equal_weight": pd.Series([0.5, 0.3, 0.2], index=assets)})

    markup = tab_weights.table(assets, run, ["equal_weight", "max_sharpe"])
    assert '<th scope="row">&lt;b&gt;X&lt;/b&gt;</th>' in markup
    assert '<th scope="row">A&amp;B</th>' in markup
    assert '<th scope="row">&quot; onmouseover=&quot;x</th>' in markup
    assert "<b>" not in markup and 'onmouseover="' not in markup
    names, rows = weights_table(markup)
    assert names == ["Equal weight", "Maximum Sharpe"] and list(rows) == assets
    assert [text for text, _ in rows["A&B"]] == ["30.0%", "–"]
    # Every tag in the table is one the app wrote: nothing else opens an element.
    tags = {"div", "table", "caption", "thead", "tbody", "tr", "th", "td", "span", "p"}
    assert set(re.findall(r"<(\w+)", markup)) == tags


def test_a_name_sits_under_its_ticker_in_the_weights_table_and_a_ticker_without_one_shows_nothing():
    at = run_app()
    tab_weights = sys.modules["components.tab_weights"]
    assets = ["AAA", "BBB", "C&C"]
    run = fake_run({"equal_weight": pd.Series([0.5, 0.3, 0.2], index=assets)})

    given = {"AAA": "Alpha <Inc>", "C&C": "C and C"}
    markup = tab_weights.table(assets, run, ["equal_weight"], given)
    assert '<th scope="row">AAA<span class="po-asset-name">Alpha &lt;Inc&gt;</span></th>' in markup
    assert '<th scope="row">BBB</th>' in markup  # no name: nothing extra
    assert '<th scope="row">C&amp;C<span class="po-asset-name">C and C</span></th>' in markup
    # On the example every ticker the data layer has a name for carries it, at every width.
    shown = weights_markup(at)
    assert shown.count('<span class="po-asset-name">') == 10
    css = Path(sys.modules["components.page"].__file__).parent.parent / "assets" / "style.css"
    rule = r"\.po-table--data \.po-asset-name \{\s*display: none;"
    assert re.search(rule, css.read_text(encoding="utf-8"))  # the Data tab's own rule


def test_the_weights_file_holds_the_packages_weights_one_column_per_ticked_method():
    at = run_app()
    tab_weights = sys.modules["components.tab_weights"]
    labels = sys.modules["labels"]
    _, run = package_run(at)
    assets = list(example_prices().columns)

    text = tab_weights.weights_csv(assets, run, ["equal_weight", "max_sharpe"])
    saved = pd.read_csv(io.StringIO(text), index_col="asset")
    assert list(saved.columns) == ["equal_weight", "max_sharpe"] and list(saved.index) == assets
    weights = {r.key: r.weights for r in run.results}
    for key in saved.columns:
        pd.testing.assert_series_equal(
            saved[key], weights[key].reindex(assets), check_names=False, check_exact=True
        )
        assert saved[key].sum() == pytest.approx(1.0)  # fractions at full precision
    buttons = [b for b in at.get("download_button") if b.proto.label == labels.DOWNLOAD_WEIGHTS]
    assert len(buttons) == 1 and labels.DOWNLOAD_WEIGHTS == "Download the weights (CSV)"
    assert buttons[0].proto.ignore_rerun and buttons[0].proto.deferred_file_id
    start, end = (f"{example_prices().index[i]:%Y-%m-%d}" for i in (0, -1))
    assert labels.file_name("weights", example_prices().index[0], example_prices().index[-1]) == (
        f"portfolio-weights-{start}-to-{end}.csv"
    )


# Wording.


def test_the_chart_wording_is_the_one_in_labels():
    at = run_app()
    labels = sys.modules["labels"]

    assert labels.frontier_intro(0.30) == FRONTIER_INTRO  # the owner's sentence, cap below 100%
    assert labels.frontier_intro(1.0) == FRONTIER_INTRO_NO_CAP  # without the cap clause at 100%
    assert "looking back" in labels.frontier_intro(1.0)
    assert labels.FRONTIER_SINGLE_POINT == FRONTIER_SINGLE_POINT
    assert labels.FRONTIER_IN_SAMPLE == FRONTIER_IN_SAMPLE
    assert labels.FRONTIER_APPROXIMATE == FRONTIER_APPROXIMATE
    assert labels.WEIGHTS_INTRO == WEIGHTS_INTRO and labels.WEIGHTS_SHADE == WEIGHTS_SHADE
    for sentence in [
        FRONTIER_SINGLE_POINT,
        FRONTIER_IN_SAMPLE,
        FRONTIER_APPROXIMATE,
        WEIGHTS_INTRO,
        labels.WEIGHTS_SHADE,  # the caption ends with a period like the others (S2)
        *FRONTIER_INTRO.replace(". ", ".\n").split("\n"),
        *FRONTIER_INTRO_NO_CAP.replace(". ", ".\n").split("\n"),
    ]:
        assert one_sentence(sentence), sentence
    for word in ["better", "best", "should", "recommend", "will "]:
        assert word not in (FRONTIER_INTRO + FRONTIER_IN_SAMPLE + WEIGHTS_INTRO).lower()

    assert tab_text(at, 0)[0] == FRONTIER_INTRO_NO_CAP  # the example is at a 100% cap
    assert FRONTIER_APPROXIMATE not in page_text(at)  # nothing unconfirmed on the example
    assert chart_notes(at)[-1] == labels.FRONTIER_IN_SAMPLE
    frontier = chart(at, "frontier")
    assert traces(frontier, "frontier")["line"]["name"] == labels.FRONTIER_NAME
    assert frontier["layout"]["xaxis"]["title"]["text"] == labels.label("volatility")
    assert frontier["layout"]["yaxis"]["title"]["text"] == labels.label("expected_return")
    weights = weights_markup(at)
    assert f'<span class="po-sr">{labels.WEIGHTS_FIRST_COLUMN}</span>' in weights
    assert f'aria-label="{labels.WEIGHTS_REGION}"' in weights
    assert f'<p class="po-table-note">{labels.WEIGHTS_SHADE}</p>' in weights
    assert "bar" not in (labels.WEIGHTS_INTRO + labels.WEIGHTS_SHADE).lower()
    alts = [e.proto.alt for e in frontier_charts(at)]
    assert alts == [labels.FRONTIER_ALT]


def test_the_chart_and_tab_code_writes_no_sentence_of_its_own():
    app = STYLE_FILE.parent.parent
    files = ["charts/frontier.py", "components/tabs.py"]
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
    assert calls == [1.0]

    at.slider(key="max_weight").set_value(20).run()
    assert calls == [1.0, 0.20]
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
    _, rows = weights_table(weights_markup(at))
    assert all(cells[1] == NO_RESULT for cells in rows.values())


# Styling a test can hold: the stylesheet's rules.


def contrast(a, b) -> float:
    """WCAG contrast ratio of two sRGB colors given as 0 to 255 triples."""

    def luminance(color):
        linear = [c / 255 for c in color]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in linear]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    high, low = sorted([luminance(a), luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def rgb(color: str) -> tuple[int, ...]:
    return tuple(bytes.fromhex(color.lstrip("#")))


def test_every_method_color_is_strong_enough_for_a_mark_where_it_sits():
    at = run_app()
    colors = sys.modules["charts.theme"].METHOD_COLORS
    # A method color is a dot (table headers, legend, selector) or a point on the chart, and
    # those sit on white (cards, tables, chart, sidebar) or on the page background: 3 to 1 is
    # the threshold for a graphical mark. No method color is used for text.
    for key, color in colors.items():
        for surface in ["#FFFFFF", "#FBFAFC"]:
            assert contrast(rgb(color), rgb(surface)) >= 3, (key, surface)
    css = STYLE_FILE.read_text(encoding="utf-8")
    assert "color: var(--method)" not in css.replace("background: var(--method)", "")
    # The highlight fill (#F0EEF5) is on figure cells only, where no dot is drawn: no method
    # color sits on it, so it is not one of the surfaces above.
    table = "".join(m.value for m in at.markdown if 'class="po-table"' in m.value)
    highlighted = re.findall(r'<td class="po-hl">.*?</td>', table)
    assert highlighted and not any("po-dot" in cell or "po-method" in cell for cell in highlighted)
    assert [s for s in rules() if "po-hl" in s] == [".po-table td.po-hl"]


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
    narrow = [sel for sel, _, inside in css_rules(css) if inside]  # every max-width block alone
    assert narrow and not [s for s in narrow if ".po-empty p" in s]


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

    frame = found[".st-key-po-chart-frontier"]
    assert "border-radius: 16px;" in frame and "background: #FFFFFF;" in frame
    assert "flex-wrap: wrap;" in found[".po-legend"]  # wraps on a phone
    markup = "".join(tab_text(at, 0))
    for key in KEYS:  # the legend's dots take the method colors like the table's headers
        assert f'<span class="po-legend__item po-method--{key}"><span class="po-dot"></span>' in (
            markup
        )


# The layers beside the chart (Part 7c): random portfolios, the capital market line, and the
# portfolio for a chosen volatility.


def tick(at: AppTest, *layers: str) -> AppTest:
    for name in layers:
        at.checkbox(key=f"layer-{name}").check().run()
    return at


def kinds(figure: dict) -> list[str]:
    return [t["meta"]["kind"] for t in figure["data"]]


def package_frontier(at: AppTest, cap: float = 1.0):
    inputs, run = package_run(at, cap)
    return inputs, run, efficient_frontier(inputs, run)


def cards(at: AppTest) -> dict[str, dict]:
    """{card name: {"figures": {label: text}, "holdings": [text, ...]}} of the result under the
    chart, in page order."""
    found = [v for v in tab_text(at, 0) if 'class="po-target"' in v]
    assert len(found) <= 1
    out = {}
    for card in found[0].split('<div class="po-target__card">')[1:] if found else []:
        name = re.search(r'<span class="po-legend__\w+"></span>([^<]+)</span>', card).group(1)
        figures = re.findall(
            r'<span class="po-target__label">([^<]+)</span>'
            r'<span class="po-target__value">([^<]+)</span>',
            card,
        )
        held = re.findall(r'<span class="po-target__holding">(.*?)</span>', card)
        out[name] = {
            "figures": dict(figures),
            "holdings": [re.sub(r"</?b>", "", h) for h in held],
        }
    return out


def target_notes(at: AppTest) -> list[str]:
    found = [v for v in tab_text(at, 0) if 'class="po-target"' in v]
    return re.findall(r'<p class="po-target__note">([^<]+)</p>', found[0]) if found else []


def target_intro(at: AppTest) -> str:
    """The sentence above the result cards."""
    found = [v for v in tab_text(at, 0) if 'class="po-target"' in v]
    return unescape(re.search(r'<p class="po-target__intro">([^<]+)</p>', found[0]).group(1))


BOTH = ("with_cash", "fully_invested")


def expected_card(target, row: str) -> dict:
    point = target.points.loc[row]
    top = target.weights.loc[row].nlargest(3)
    held = [f"{a} {format_percent(w)}" for a, w in top.items() if format_percent(w) != "0.0%"]
    return {
        "figures": {
            "Volatility": format_percent(point["volatility"]),
            "Average return": format_percent(point["expected_return"]),
            "In cash": format_percent(point["cash"]),
        },
        "holdings": held or ["None: everything is in cash."],
    }


def fail_max_sharpe(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)


def test_the_chart_opens_without_layers_and_each_has_a_checkbox_beside_it():
    at = run_app()
    labels = sys.modules["labels"]

    figure = chart(at, "frontier")
    assert set(kinds(figure)) == {"frontier", "halo", "method"}  # the approved first view
    assert "shapes" not in figure["layout"]
    _, run = package_run(at)
    # Counts and lines about shared points only where the results put methods on one point.
    assert len(figure["layout"].get("annotations", [])) == len(sharing(run))
    assert shared_lines(at) == expected_shared_lines(run)
    boxes = {
        name: at.checkbox(key=f"layer-{name}") for name in ["cloud", "line", "single", "target"]
    }
    assert [b.label for b in boxes.values()] == [
        labels.LAYER_CLOUD,
        labels.LAYER_LINE,
        labels.LAYER_SINGLE,
        labels.LAYER_TARGET,
    ]
    assert not any(b.value or b.disabled for b in boxes.values())
    assert "target" not in [s.key for s in at.slider]  # no target slider until it is asked for
    # Each has its one-line help in an info control beside it, outside the checkbox's label.
    text = "".join(tab_text(at, 0))
    for name, definition in [
        ("cloud", labels.LAYER_CLOUD_HELP),
        ("line", labels.LAYER_LINE_HELP),
        ("single", labels.LAYER_SINGLE_HELP),
        ("target", labels.LAYER_TARGET_HELP),
    ]:
        assert f'role="tooltip" id="po-def-layer-{name}">{definition}' in text
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES]
    assert [e.proto.alt for e in frontier_charts(at)] == [labels.FRONTIER_ALT]
    assert chart_notes(at) == [FRONTIER_IN_SAMPLE]


def test_the_cloud_is_the_packages_and_is_drawn_under_everything_only_when_ticked():
    at = tick(run_app(), "cloud")
    inputs, _, frontier = package_frontier(at)
    cloud = random_cloud(inputs)

    assert not at.exception
    figure = chart(at, "frontier")
    assert kinds(figure)[0] == "cloud" and kinds(figure).count("cloud") == 1  # the bottom layer
    trace = figure["data"][0]
    assert len(cloud.points) == 5000
    np.testing.assert_array_equal(numbers(trace["x"]), cloud.points["volatility"])
    np.testing.assert_array_equal(numbers(trace["y"]), cloud.points["expected_return"])
    # Quiet: small pale dots in a neutral, nothing to point at, drawn like the other traces
    # (a WebGL trace would paint over the line and the method points).
    assert trace["type"] == "scatter" and trace["mode"] == "markers"
    assert trace["hoverinfo"] == "skip" and "hovertemplate" not in trace
    assert trace["marker"]["color"] == "#E4E1EC" and trace["marker"]["size"] <= 4
    assert trace["marker"]["color"] not in CONTRACT_COLORS.values()
    # Said on screen, in the package's own words: not a simulation of returns.
    assert sys.modules["labels"].CLOUD_NOTE == CLOUD_CAPTION
    assert chart_notes(at) == [CLOUD_CAPTION, FRONTIER_IN_SAMPLE]
    assert "It is not a simulation of returns." in CLOUD_CAPTION
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES, "Random portfolios"]
    # The axes take in the whole cloud, the line and every method.
    for axis, column in [("xaxis", "volatility"), ("yaxis", "expected_return")]:
        every = pd.concat([frontier.points[column], frontier.methods[column], cloud.points[column]])
        low, high = figure["layout"][axis]["range"]
        assert low < every.min() and every.max() < high
    assert figure["layout"]["xaxis"]["range"][0] > 0  # zero is the line layer's business

    at.checkbox(key="layer-cloud").uncheck().run()
    assert "cloud" not in kinds(chart(at, "frontier"))
    assert CLOUD_CAPTION not in page_text(at)


def test_the_capital_market_line_is_the_packages_and_the_axis_reaches_zero_only_with_it():
    at = run_app()
    before = chart(at, "frontier")["layout"]
    tick(at, "line")
    inputs, run, frontier = package_frontier(at)
    line = capital_market_line(inputs, run, frontier)
    labels = sys.modules["labels"]

    assert not at.exception
    figure = chart(at, "frontier")
    drawn = {t["meta"]["kind"]: t for t in figure["data"]}
    held, theory, start = drawn["cml"], drawn["cml-theory"], drawn["risk-free"]
    np.testing.assert_array_equal(
        numbers(held["x"]), line.points.loc[["risk_free", "tangency"], "volatility"]
    )
    np.testing.assert_array_equal(
        numbers(held["y"]), line.points.loc[["risk_free", "tangency"], "expected_return"]
    )
    np.testing.assert_array_equal(
        numbers(theory["x"]), line.points.loc[["tangency", "end"], "volatility"]
    )
    np.testing.assert_array_equal(
        numbers(theory["y"]), line.points.loc[["tangency", "end"], "expected_return"]
    )
    assert numbers(held["x"])[0] == 0 and numbers(held["y"])[0] == inputs.rf
    assert list(numbers(start["x"])) == [0] and list(numbers(start["y"])) == [inputs.rf]
    # The stretch that would need borrowing is theory: dashed and lighter than the rest.
    assert theory["line"]["dash"] == "dash" and "dash" not in held["line"]
    assert theory["opacity"] < held["opacity"] < 1
    for trace in (held, theory):
        assert trace["line"]["color"] == "#1A1A24" and trace["hoverinfo"] == "skip"
    assert "<b>Risk-free rate</b>" in start["hovertemplate"]
    assert f"<b>{inputs.rf:.2%}</b>" in start["hovertemplate"]  # as its slider shows it
    # Under the frontier and the points.
    order = kinds(figure)
    assert order.index("cml") < order.index("frontier") < order.index("method")
    assert chart_notes(at) == [labels.LINE_NOTE, FRONTIER_IN_SAMPLE]
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES, "Capital market line"]
    # The x axis now starts left of zero volatility and still holds everything.
    low, high = figure["layout"]["xaxis"]["range"]
    assert low < 0 < frontier.points["volatility"].max() < high
    assert figure["layout"]["xaxis"]["tick0"] == 0 and low > -figure["layout"]["xaxis"]["dtick"]
    low, high = figure["layout"]["yaxis"]["range"]
    assert low < inputs.rf and line.points["expected_return"].max() < high
    assert before["xaxis"]["range"][0] > 0.1  # without the layer the axis hugs the portfolios

    at.checkbox(key="layer-line").uncheck().run()
    after = chart(at, "frontier")
    assert not {"cml", "cml-theory", "risk-free"} & set(kinds(after))
    for axis in ["xaxis", "yaxis"]:
        assert after["layout"][axis]["range"] == before[axis]["range"]


# The single assets (merge F, H17): each asset held on its own, from the chart's own inputs.


def asset_trace(figure: dict) -> dict:
    found = [t for t in figure["data"] if t["meta"]["kind"] == "asset"]
    assert len(found) == 1
    return found[0]


def beyond_the_line(frontier, x: np.ndarray, y: np.ndarray) -> list[int]:
    """The dots above and to the left of the frontier: inside its range of average return and
    calmer than the line at that return."""
    line = frontier.points.sort_values("expected_return")
    low, high = line["expected_return"].min(), line["expected_return"].max()
    return [
        i
        for i in range(len(x))
        if low <= y[i] <= high
        and x[i] < np.interp(y[i], line["expected_return"], line["volatility"]) - 1e-9
    ]


def test_the_single_assets_are_the_charts_inputs_and_drawn_only_when_ticked():
    at = run_app()
    before = chart(at, "frontier")["layout"]
    tick(at, "single")
    inputs, _, frontier = package_frontier(at)
    labels = sys.modules["labels"]
    names = optimizer.data.saved_prices(list(DEFAULT_PRESET), 5).names

    assert not at.exception
    figure = chart(at, "frontier")
    trace = asset_trace(figure)
    x, y = numbers(trace["x"]), numbers(trace["y"])
    # Ten dots on the example, each at its own average return and the square root of its own
    # variance in the inputs every portfolio on the chart is measured with.
    assert len(x) == len(DEFAULT_PRESET) == 10
    np.testing.assert_array_equal(x, np.sqrt(np.diag(inputs.cov.to_numpy())))
    np.testing.assert_array_equal(y, inputs.mu.to_numpy())
    assert beyond_the_line(frontier, x, y) == []
    # The hover box: the ticker, the name the data layer has for it, and the table's figures.
    for i, asset in enumerate(DEFAULT_PRESET):
        title, average, volatility = trace["customdata"][i]
        assert title.startswith(f"<b>{asset}</b>") and names[asset] in unescape(title)
        assert (average, volatility) == (format_percent(y[i]), format_percent(x[i]))
    assert "<b>%{customdata[1]}</b>" in trace["hovertemplate"]
    # Grey, and not a method's dot: a pale fill in a grey ring (equal weight is filled grey).
    assert trace["marker"]["color"] == "#E4E1EC"
    assert trace["marker"]["line"]["color"] == "#6B6878"
    assert trace["textfont"]["color"] == "#6B6878"
    # Over the random portfolios and the line, under the frontier and the methods.
    order = kinds(figure)
    assert order.index("asset") < order.index("frontier") < order.index("method")
    assert legend(at, 0) == ["Efficient frontier", *METHOD_NAMES, labels.LAYER_SINGLE]
    assert chart_notes(at) == [labels.SINGLE_NOTE, FRONTIER_IN_SAMPLE]
    assert [e.proto.alt for e in frontier_charts(at)] == [
        " ".join([labels.FRONTIER_ALT, labels.ALT_SINGLE])
    ]
    # The axes take in every dot; zero stays the line layer's business.
    for axis, values in [("xaxis", x), ("yaxis", y)]:
        low, high = figure["layout"][axis]["range"]
        assert low < values.min() and values.max() < high
    assert figure["layout"]["xaxis"]["range"][0] > 0

    at.checkbox(key="layer-single").uncheck().run()
    after = chart(at, "frontier")
    assert "asset" not in kinds(after) and labels.SINGLE_NOTE not in page_text(at)
    for axis in ["xaxis", "yaxis"]:
        assert after["layout"][axis]["range"] == before[axis]["range"]


def test_with_the_max_weight_at_100_the_line_reaches_the_asset_with_the_highest_return():
    at = tick(run_app(), "single")
    at.slider(key="max_weight").set_value(100).run()
    inputs, _, frontier = package_frontier(at, cap=1.0)

    trace = asset_trace(chart(at, "frontier"))
    x, y = numbers(trace["x"]), numbers(trace["y"])
    top = int(np.argmax(y))
    end = frontier.points.loc[frontier.points["expected_return"].idxmax()]
    assert end["expected_return"] == pytest.approx(y[top], rel=1e-12)
    assert end["volatility"] == pytest.approx(x[top], rel=1e-9)
    assert beyond_the_line(frontier, x, y) == []
    assert (
        chart_notes(at)[0] == sys.modules["labels"].SINGLE_NOTE
    )  # only the first sentence at 100%


def test_the_capped_single_assets_note_shows_when_the_cap_is_below_100():
    at = tick(run_app(), "single")
    at.slider(key="max_weight").set_value(30).run()

    assert not at.exception
    assert chart_notes(at) == [sys.modules["labels"].SINGLE_NOTE_CAPPED, FRONTIER_IN_SAMPLE]


def test_the_single_assets_follow_the_covariance_estimator():
    at = tick(run_app(), "single")
    at.radio(key="covariance").set_value("ledoit_wolf").run()
    shrunk = build_inputs(
        example_prices(), at.slider(key="rf").value / 100, 1.0, covariance="ledoit_wolf"
    )

    x = numbers(asset_trace(chart(at, "frontier"))["x"])
    np.testing.assert_array_equal(x, np.sqrt(np.diag(shrunk.cov.to_numpy())))
    assert not np.array_equal(x, np.sqrt(np.diag(package_run(at)[0].cov.to_numpy())))


def test_the_tickers_drawn_beside_the_dots_never_cover_each_other():
    run_app()
    chart_module = sys.modules["charts.frontier"]

    def labels_for(points: list[tuple[str, float, float]], span=(0.4, 0.4)) -> list[str]:
        frame = pd.DataFrame(
            [p[1:] for p in points],
            index=[p[0] for p in points],
            columns=["volatility", "expected_return"],
        )
        return chart_module.asset_labels(frame, *span)

    assert chart_module.LABELS_UP_TO == 12  # the heatmap's count for its figures
    apart = [(f"A{i}", 0.02 * i, 0.03 * i) for i in range(13)]
    assert labels_for(apart[:12]) == [name for name, _, _ in apart[:12]]
    assert labels_for(apart) == [""] * 13  # more than 12: hover only
    assert labels_for([(f"T{i}", 0.1 + 0.01 * i, 0.1) for i in range(30)]) == [""] * 30
    # Two on one spot: the first keeps its ticker, the second is left to the hover.
    assert labels_for([("KO", 0.17, 0.16), ("PG", 0.17, 0.16)]) == ["KO", ""]
    # Side by side at one height: drawn when the two boxes do not touch.
    wide = chart_module.LABEL_CHAR_WIDTH * 2 / chart_module.LABEL_PLOT_WIDTH * 0.4
    assert labels_for([("KO", 0.1, 0.1), ("PG", 0.1 + wide * 0.9, 0.1)]) == ["KO", ""]
    assert labels_for([("KO", 0.1, 0.1), ("PG", 0.1 + wide * 1.1, 0.1)]) == ["KO", "PG"]
    # One above the other: drawn when they are a label's height apart.
    tall = chart_module.LABEL_HEIGHT / chart_module.PLOT_HEIGHT * 0.4
    assert labels_for([("KO", 0.1, 0.1), ("PG", 0.1, 0.1 + tall * 0.9)]) == ["KO", ""]
    assert labels_for([("KO", 0.1, 0.1), ("PG", 0.1, 0.1 + tall * 1.1)]) == ["KO", "PG"]
    # Below 1024 px the plot can be narrower than the labels were spaced for: the stylesheet
    # hides them all; hover says each one.
    css = STYLE_FILE.read_text(encoding="utf-8")
    sheet = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    hidden = [s for s, body, inside in css_rules(sheet) if inside and "display: none" in body]
    assert ".st-key-po-chart-frontier g.textpoint" in hidden


def test_the_example_draws_every_ticker_that_has_room_and_the_legend_mark_is_styled():
    at = tick(run_app(), "single")
    chart_module = sys.modules["charts.frontier"]
    figure = chart(at, "frontier")
    trace = asset_trace(figure)
    points = pd.DataFrame(
        {"volatility": numbers(trace["x"]), "expected_return": numbers(trace["y"])},
        index=list(DEFAULT_PRESET),
    )
    spans = [
        figure["layout"][f"{a}axis"]["range"][1] - figure["layout"][f"{a}axis"]["range"][0]
        for a in "xy"
    ]

    assert trace["text"] == chart_module.asset_labels(points, *spans)
    assert trace["mode"] == "markers+text" and trace["textposition"] == "top center"
    assert set(trace["text"]) - {""} <= set(DEFAULT_PRESET)
    found = rules()
    assert '<span class="po-legend__asset"></span>' in "".join(tab_text(at, 0))
    body = " ".join(b for s, b in found.items() if ".po-legend__asset" in s)
    assert "var(--method)" not in body
    assert set(re.findall(r"#[0-9A-Fa-f]{6}\b", body)) <= {"#1A1A24", "#E4E1EC", "#6B6878"}


def test_without_maximum_sharpe_the_line_checkbox_shows_the_packages_reason(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()
    before = chart(at, "frontier")["layout"]
    tick(at, "line")

    assert not at.exception
    figure = chart(at, "frontier")
    assert set(kinds(figure)) == {"frontier", "halo", "method"}
    assert at.checkbox(key="layer-line").value is True
    inputs, run, frontier = package_frontier(at)
    reason = capital_market_line(inputs, run, frontier).reason
    assert reason == "Test reason."  # the failure's own words, from the package
    assert chart_notes(at) == [reason, FRONTIER_IN_SAMPLE]
    assert "Capital market line" not in legend(at, 0)
    assert figure["layout"]["xaxis"]["range"] == before["xaxis"]["range"]
    assert NO_TANGENCY.endswith("there is no capital market line to draw.")


def test_the_target_slider_takes_its_limits_from_the_packages_range():
    at = tick(run_app(), "target")
    _, _, frontier = package_frontier(at)
    limits = target_risk_range(frontier)

    assert not at.exception
    slider = at.slider(key="target")
    assert slider.label == "Target volatility" and slider.help
    assert slider.step == 0.1 and slider.proto.format == "%.1f%%"  # as volatility is printed
    # The range's own ends, moved inward to a whole step: every position is a valid target.
    assert slider.min == 0.0 == limits.lowest
    assert slider.max == np.floor(round(limits.highest * 1000, 9)) / 10
    assert limits.highest - 0.001 < slider.max / 100 <= limits.highest
    # It opens at the first step where a fully invested portfolio exists.
    assert slider.value == np.ceil(round(limits.fully_invested_from * 1000, 9)) / 10
    assert limits.fully_invested_from <= slider.value / 100 < limits.tangency


@pytest.mark.parametrize(
    "percent", [None, *TARGETS.two], ids=["where it opens", "a third", "two thirds"]
)
def test_the_target_result_is_the_packages_rows_on_the_chart_and_in_the_cards(percent):
    # Three positions between the minimum-variance and the maximum-Sharpe volatility, taken
    # from the package's range (example_targets): each has both answers.
    at = tick(run_app(), "target")
    if percent is not None:
        at.slider(key="target").set_value(percent).run()
    inputs, run, frontier = package_frontier(at)
    value = at.slider(key="target").value
    target = target_risk_portfolio(inputs, run, frontier, round(value * 10) / 1000)
    labels = sys.modules["labels"]

    assert not at.exception
    assert list(target.points.index) == ["with_cash", "fully_invested"]
    figure = chart(at, "frontier")
    markers = traces(figure, "target")
    assert set(markers) == {"with_cash", "fully_invested"}
    for row, marker in markers.items():
        point = target.points.loc[row]
        np.testing.assert_allclose(numbers(marker["x"]), [point["volatility"]], rtol=1e-12)
        np.testing.assert_allclose(numbers(marker["y"]), [point["expected_return"]], rtol=1e-12)
        assert marker["customdata"] == [
            [
                format_percent(point["expected_return"]),
                format_percent(point["volatility"]),
                format_percent(point["cash"]),
            ]
        ]
        # A diamond in ink or white: never a method's dot, never a method's color.
        assert marker["marker"]["symbol"] == "diamond"
        assert {marker["marker"]["color"], marker["marker"]["line"]["color"]} == {
            "#1A1A24",
            "#FFFFFF",
        }
        assert f"<b>{labels.TARGET_NAMES[row]}</b>" in marker["hovertemplate"]
    assert kinds(figure)[-2:] == ["target", "target"]  # on top of the method points
    assert markers["with_cash"]["marker"]["color"] != markers["fully_invested"]["marker"]["color"]
    assert format_percent(target.points["volatility"].iloc[0]) == f"{value:.1f}%"
    # In words and numbers: one card per answer, with the table's formatting.
    assert cards(at) == {
        "Mix with cash": expected_card(target, "with_cash"),
        "Fully invested": expected_card(target, "fully_invested"),
    }
    assert target_notes(at) == [labels.TARGET_MODEL]
    assert target_intro(at) == labels.TARGET_INTRO[BOTH]
    assert legend(at, 0)[-3:] == ["Capital market line", "Mix with cash", "Fully invested"]
    # A faint upright guide at the chosen volatility.
    (guide,) = figure["layout"]["shapes"]
    assert guide["x0"] == guide["x1"] == pytest.approx(value / 100)


def test_the_capital_market_line_stays_on_while_a_mix_with_cash_is_shown():
    at = tick(run_app(), "target")
    labels = sys.modules["labels"]

    line = at.checkbox(key="layer-line")
    assert line.value is True and line.disabled
    assert labels.LINE_STAYS_ON in [c.value for c in at.caption]
    figure = chart(at, "frontier")
    assert {"cml", "cml-theory", "risk-free"} <= set(kinds(figure))
    assert figure["layout"]["xaxis"]["range"][0] < 0  # the axis holds any target from zero up
    # The visitor's own choice for the line comes back when the slider goes.
    at.checkbox(key="layer-target").uncheck().run()
    line = at.checkbox(key="layer-line")
    assert line.value is False and not line.disabled
    assert "cml" not in kinds(chart(at, "frontier"))
    assert labels.LINE_STAYS_ON not in [c.value for c in at.caption]


def test_a_target_below_minimum_variance_has_only_the_mix_with_cash():
    at = tick(run_app(), "target")
    at.slider(key="target").set_value(TARGETS.with_cash).run()
    inputs, run, frontier = package_frontier(at)
    target = target_risk_portfolio(inputs, run, frontier, round(TARGETS.with_cash * 10) / 1000)
    labels = sys.modules["labels"]

    assert not at.exception
    assert list(target.points.index) == ["with_cash"]
    assert list(traces(chart(at, "frontier"), "target")) == ["with_cash"]
    assert cards(at) == {"Mix with cash": expected_card(target, "with_cash")}
    assert target_notes(at) == [labels.TARGET_BELOW_FRONTIER, labels.TARGET_MODEL]
    assert target_intro(at) == labels.TARGET_INTRO[("with_cash",)]
    assert "Fully invested" not in legend(at, 0)

    at.slider(key="target").set_value(0.0).run()  # the far end: everything in cash
    assert not at.exception
    assert cards(at)["Mix with cash"] == {
        "figures": {
            "Volatility": "0.0%",
            "Average return": format_percent(inputs.rf),
            "In cash": "100.0%",
        },
        "holdings": [labels.TARGET_ALL_CASH],
    }
    assert "nan" not in "".join(v for v in tab_text(at, 0) if "po-target" in v).lower()


def test_a_target_above_maximum_sharpe_is_one_answer_fully_invested():
    at = tick(run_app(), "target")
    at.slider(key="target").set_value(TARGETS.fully).run()
    inputs, run, frontier = package_frontier(at)
    target = target_risk_portfolio(inputs, run, frontier, round(TARGETS.fully * 10) / 1000)
    labels = sys.modules["labels"]

    assert not at.exception
    assert list(target.points.index) == ["with_cash", "fully_invested"]  # the same portfolio
    assert list(traces(chart(at, "frontier"), "target")) == ["fully_invested"]
    assert cards(at) == {"Fully invested": expected_card(target, "fully_invested")}
    assert cards(at)["Fully invested"]["figures"]["In cash"] == "0.0%"
    assert target_notes(at) == [labels.TARGET_SAME, labels.TARGET_MODEL]
    assert target_intro(at) == labels.TARGET_INTRO[("fully_invested",)]
    assert legend(at, 0)[-2:] == ["Capital market line", "Fully invested"]


def test_the_sentence_above_the_cards_is_true_of_every_marker_shown():
    # Review J1. With two markers at one volatility, both cannot be "the portfolio that had the
    # highest average return": each is the highest of its kind, and the sentence says which.
    at = tick(run_app(), "target")
    labels = sys.modules["labels"]
    inputs, run, frontier = package_frontier(at)
    value = at.slider(key="target").value
    points = target_risk_portfolio(inputs, run, frontier, round(value * 10) / 1000).points

    assert set(labels.TARGET_INTRO) == {("with_cash",), ("fully_invested",), BOTH}
    assert list(points.index) == list(BOTH)
    # The case the old sentence got wrong: same volatility, the mix with cash ahead.
    assert (
        points.loc["with_cash", "expected_return"] > points.loc["fully_invested", "expected_return"]
    )
    both = labels.TARGET_INTRO[BOTH]
    assert target_intro(at) == both and both.startswith("Each marker had the highest")
    assert "the mix with cash among all portfolios" in both
    assert "the fully invested one among those that hold no cash" in both
    # With one marker the sentence speaks of one, and names the kind when it is the highest
    # only among fully invested portfolios (no mix with cash to compare with).
    for rows in [("with_cash",), ("fully_invested",)]:
        assert labels.TARGET_INTRO[rows].startswith("The marker is the ")
        assert "Each" not in labels.TARGET_INTRO[rows]
    assert "the fully invested portfolio" in labels.TARGET_INTRO[("fully_invested",)]
    for sentence in labels.TARGET_INTRO.values():  # hindsight, in the owner's words
        assert "had the highest average return" in sentence
        assert "over the period you chose" in sentence
    assert "with cash and without" in labels.LAYER_TARGET_HELP
    assert "the portfolio that had the highest" not in labels.LAYER_TARGET_HELP


def test_without_maximum_sharpe_the_slider_covers_the_fully_invested_range_only(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = tick(run_app(), "target")
    inputs, run, frontier = package_frontier(at)
    limits = target_risk_range(frontier)
    labels = sys.modules["labels"]

    assert not at.exception
    assert limits.tangency is None and limits.lowest == limits.fully_invested_from > 0
    slider = at.slider(key="target")
    assert slider.min == np.ceil(round(limits.lowest * 1000, 9)) / 10
    assert slider.max == np.floor(round(limits.highest * 1000, 9)) / 10
    assert limits.lowest <= slider.min / 100 and slider.max / 100 <= limits.highest
    assert slider.min < slider.value < slider.max  # opens in the middle
    target = target_risk_portfolio(inputs, run, frontier, round(slider.value * 10) / 1000)
    assert list(target.points.index) == ["fully_invested"]
    assert cards(at) == {"Fully invested": expected_card(target, "fully_invested")}
    assert target_notes(at) == [labels.TARGET_NO_CASH_MIX]
    assert target_intro(at) == labels.TARGET_INTRO[("fully_invested",)]
    figure = chart(at, "frontier")
    assert list(traces(figure, "target")) == ["fully_invested"]
    assert "cml" not in kinds(figure) and figure["layout"]["xaxis"]["range"][0] > 0
    # No mix with cash to sit on the line, so the line's checkbox stays the visitor's.
    line = at.checkbox(key="layer-line")
    assert line.value is False and not line.disabled
    assert labels.LINE_STAYS_ON not in [c.value for c in at.caption]


def test_a_frontier_of_one_point_without_maximum_sharpe_has_a_sentence_instead_of_a_slider(
    monkeypatch,
):
    fail_max_sharpe(monkeypatch)
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()
    tick(at, "target")
    _, _, frontier = package_frontier(at, 0.10)
    limits = target_risk_range(frontier)
    labels = sys.modules["labels"]

    assert not at.exception
    assert limits.lowest == limits.highest  # nothing to slide between
    assert "target" not in [s.key for s in at.slider]
    assert labels.TARGET_ONE_LEVEL in [c.value for c in at.caption]
    assert cards(at) == {} and traces(chart(at, "frontier"), "target") == {}
    assert at.checkbox(key="layer-target").value is True


def test_a_one_point_frontier_with_maximum_sharpe_slides_along_the_mix_with_cash():
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()
    tick(at, "target")
    inputs, run, frontier = package_frontier(at, 0.10)
    limits = target_risk_range(frontier)

    assert not at.exception
    assert len(frontier.points) == 1 and limits.lowest == 0 < limits.highest
    slider = at.slider(key="target")
    assert slider.min == 0 and slider.max / 100 <= limits.highest
    target = target_risk_portfolio(inputs, run, frontier, round(slider.value * 10) / 1000)
    assert set(cards(at)) == {sys.modules["labels"].TARGET_NAMES[r] for r in target.points.index}


def test_a_mix_whose_cash_prints_as_zero_is_still_said_to_hold_cash(monkeypatch):
    # Review B3. On a frontier of one point, a target a hair under that point has no fully
    # invested answer, and its mix with cash holds so little cash that the card prints 0.0%.
    # The card is the package's and is not touched; the sentence under it goes by what the
    # card prints. The target is the package's own lowest fully invested volatility less a
    # ten-thousandth of itself, given in place of the slider's, so no figure here is typed.
    real = target_risk_portfolio

    def a_hair_under(inputs, run, frontier, value):
        point = target_risk_range(frontier).fully_invested_from
        return real(inputs, run, frontier, point * (1 - 1e-4))

    monkeypatch.setattr(optimizer.frontier, "target_risk_portfolio", a_hair_under)
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()
    tick(at, "target")
    labels = sys.modules["labels"]
    inputs, run, frontier = package_frontier(at, 0.10)
    target = a_hair_under(inputs, run, frontier, None)

    assert not at.exception
    assert list(target.points.index) == ["with_cash"]
    cash = target.points.loc["with_cash", "cash"]
    assert 0 < cash < 0.0005 and format_percent(cash) == "0.0%"  # held, and printed as zero
    assert cards(at) == {"Mix with cash": expected_card(target, "with_cash")}
    assert cards(at)["Mix with cash"]["figures"]["In cash"] == "0.0%"
    assert target_notes(at) == [labels.TARGET_BELOW_FRONTIER_BARELY, labels.TARGET_MODEL]
    assert labels.TARGET_BELOW_FRONTIER not in target_notes(at)
    # The same sentence with one clause more, and no number in it.
    assert labels.TARGET_BELOW_FRONTIER_BARELY == (
        labels.TARGET_BELOW_FRONTIER[:-1] + ", though too little to show in the figure above."
    )
    assert not re.search(r"\d", labels.TARGET_BELOW_FRONTIER_BARELY)


def test_a_mix_whose_cash_shows_keeps_the_plain_sentence():
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()  # a frontier of one point
    tick(at, "target")  # the slider opens on its top step, just under that point
    labels = sys.modules["labels"]

    shown = cards(at)["Mix with cash"]["figures"]["In cash"]
    expected = (
        labels.TARGET_BELOW_FRONTIER_BARELY if shown == "0.0%" else labels.TARGET_BELOW_FRONTIER
    )
    assert set(cards(at)) == {"Mix with cash"}
    assert target_notes(at) == [expected, labels.TARGET_MODEL]  # whichever the card prints


def test_slider_steps_follow_the_range_and_need_two_positions():
    run_app()
    steps = sys.modules["components.tab_comparison"].slider_steps
    limits = optimizer.frontier.TargetRiskRange

    assert steps(limits(0.0, 0.12222, 0.14067, 0.16795)) == (0, 167, 123)
    assert steps(limits(0.12222, 0.12222, None, 0.16795)) == (123, 167, 145)
    assert steps(limits(0.0, 0.123, 0.14, 0.167)) == (0, 167, 123)  # exact steps stay put
    assert steps(limits(0.0, 0.1327, 0.1327, 0.1327)) == (0, 132, 132)  # held inside the range
    assert steps(limits(0.1327, 0.1327, None, 0.1327)) is None  # one point
    assert steps(limits(0.1221, 0.1221, None, 0.1229)) is None  # under one step wide
    assert steps(limits(0.122, 0.122, None, 0.123)) == (122, 123, 122)


@pytest.mark.parametrize(
    ("error", "shown"),
    [
        (OptimizationError(TOO_LONG, detail="solver words"), TOO_LONG),
        (ValueError("The target volatility 9 is outside 0 to 1."), None),
    ],
)
def test_a_target_that_cannot_be_worked_out_is_a_calm_notice(monkeypatch, error, shown):
    def fail(inputs, run, frontier, target):
        raise error

    monkeypatch.setattr(optimizer.frontier, "target_risk_portfolio", fail)
    at = tick(run_app(), "target")
    labels = sys.modules["labels"]

    assert not at.exception
    assert (
        TOO_LONG == "This took too long for these assets. Try a different target or fewer assets."
    )
    notices = [v for v in tab_text(at, 0) if "po-notice" in v]
    assert len(notices) == 1 and 'class="po-notice po-notice--info"' in notices[0]
    assert labels.TARGET_ERROR_TITLE in notices[0]
    assert (shown or labels.TARGET_OUT_OF_RANGE) in unescape(notices[0])
    for hidden in ["solver words", "outside 0 to 1", "Traceback"]:
        assert hidden not in page_text(at)
    # The rest of the tab keeps working: the chart with its line, the slider, both tables.
    figure = chart(at, "frontier")
    assert "frontier" in kinds(figure) and "target" not in kinds(figure)
    assert "shapes" not in figure["layout"]
    assert at.slider(key="target").value > 0 and cards(at) == {}
    assert len(method_columns(at)) == 5 and weights_table(weights_markup(at))[0] == METHOD_NAMES


def test_the_layers_do_not_follow_the_method_selector_and_survive_a_run_without_tabs():
    at = tick(run_app(), "cloud", "target")
    at.slider(key="target").set_value(TARGETS.two[0]).run()
    before = chart(at, "frontier")

    at.checkbox(key="pick-max_sharpe").uncheck().run()  # the method the line goes through
    assert not at.exception
    after = chart(at, "frontier")
    for kind in ["cloud", "cml", "cml-theory", "risk-free", "target"]:
        assert [t for t in after["data"] if t["meta"]["kind"] == kind] == [
            t for t in before["data"] if t["meta"]["kind"] == kind
        ]
    assert "max_sharpe" not in traces(after, "method")
    for axis in ["xaxis", "yaxis"]:
        assert after["layout"][axis]["range"] == before["layout"][axis]["range"]

    at.slider(key="max_weight").set_value(5).run()  # the cap warning: no tabs are drawn
    assert len(at.tabs) == 0
    at.slider(key="max_weight").set_value(30).run()
    assert at.checkbox(key="layer-cloud").value and at.checkbox(key="layer-target").value
    assert at.slider(key="target").value == TARGETS.two[0]  # the visitor's own target is kept
    assert "cloud" in kinds(chart(at, "frontier"))


def test_the_target_follows_its_default_until_moved_and_resets_when_out_of_range():
    def opens_at(cap: float) -> float:
        """The first step with a fully invested portfolio, from the package's range."""
        limits = target_risk_range(package_frontier(at, cap)[2])
        return np.ceil(round(limits.fully_invested_from * 1000, 9)) / 10

    at = tick(run_app(), "target")
    first = at.slider(key="target").value
    assert first == opens_at(1.0)
    at.slider(key="max_weight").set_value(30).run()  # another frontier, another default
    assert at.slider(key="target").value == opens_at(0.30)

    top = at.slider(key="target").max
    at.slider(key="target").set_value(top).run()
    at.slider(key="max_weight").set_value(12).run()  # a shorter line: that target is gone
    assert not at.exception
    slider = at.slider(key="target")
    assert slider.max < top and slider.min <= slider.value <= slider.max


# Methods on one point (review V2).


def test_methods_that_share_a_point_get_a_count_beside_it_and_a_line_that_names_them():
    at = run_app()
    _, run = package_run(at)  # on the example: only what its own results share, if anything
    assert len(chart(at, "frontier")["layout"].get("annotations", [])) == len(sharing(run))
    assert shared_lines(at) == expected_shared_lines(run)

    at.slider(key="max_weight").set_value(10).run()  # 1/N: all five are one portfolio
    _, run, _ = package_frontier(at, 0.10)
    (sign,) = chart(at, "frontier")["layout"]["annotations"]
    assert sign["text"] == "<b>×5</b>" and sign["showarrow"] is False
    assert sign["font"]["color"] == "#1A1A24"  # ink: a count, not a rank or a method
    assert sign["x"] == pytest.approx(run.results[0].volatility)
    assert sign["y"] == pytest.approx(run.results[0].expected_return)
    assert sign["xshift"] > 6.5  # clear of the dot
    names = "Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility"
    assert shared_lines(at) == [f"{names} share a point on the chart, marked ×5."]
    for marker in traces(chart(at, "frontier"), "method").values():  # the hover is as it was
        assert all(f"<b>{name}</b>" in marker["hovertemplate"] for name in METHOD_NAMES)

    for key in ["equal_weight", "min_variance", "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()
    (sign,) = chart(at, "frontier")["layout"]["annotations"]
    assert sign["text"] == "<b>×2</b>"  # only the dots that are drawn are counted
    assert shared_lines(at) == [
        "Risk parity and Inverse volatility share a point on the chart, marked ×2."
    ]
    at.checkbox(key="pick-risk_parity").uncheck().run()
    assert "annotations" not in chart(at, "frontier")["layout"]  # one dot left: no count
    assert shared_lines(at) == []


def test_two_separate_shared_points_each_get_their_own_count():
    run_app()
    chart_module = sys.modules["charts.frontier"]
    rows = {
        "equal_weight": (0.572, 0.078),
        "min_variance": (0.551, 0.060),
        "max_sharpe": (0.551, 0.060),
        "risk_parity": (0.558, 0.087),
        "inverse_volatility": (0.558, 0.087),
    }
    methods = pd.DataFrame(
        [[NAMES[k], v, r, r / v] for k, (v, r) in rows.items()],
        index=list(rows),
        columns=["name", "volatility", "expected_return", "sharpe"],
    )
    frontier = SimpleNamespace(
        points=methods.iloc[[1]].drop(columns="name").reset_index(drop=True),
        weights=pd.DataFrame([[1.0, 0.0]], columns=["BTC-USD", "ETH-USD"]),
        methods=methods,
    )
    assert chart_module.shared_points(frontier, KEYS) == [
        ["min_variance", "max_sharpe"],
        ["risk_parity", "inverse_volatility"],
    ]
    assert chart_module.shared_points(frontier, ["equal_weight", "max_sharpe", "risk_parity"]) == []
    alone = pd.Series([1.0, 0.0], index=["BTC-USD", "ETH-USD"])
    figure = chart_module.figure(frontier, KEYS, dict.fromkeys(KEYS, alone)).to_plotly_json()
    signs = figure["layout"]["annotations"]
    assert [a["text"] for a in signs] == ["<b>×2</b>", "<b>×2</b>"]
    assert [(a["x"], a["y"]) for a in signs] == [(0.551, 0.060), (0.558, 0.087)]


# Review items T1 and K1.


def test_the_axes_follow_every_solved_method_not_the_ticked_ones():
    at = run_app()
    _, run, frontier = package_frontier(at)
    held = {r.key: r.weights for r in run.results}
    before = chart(at, "frontier")["layout"]
    # Whichever method sets an end of an axis on the example (which one changes with the saved
    # prices), unticking it must not move the axes: each of the five is unticked in turn.
    for key in frontier.methods.index:
        at.checkbox(key=f"pick-{key}").uncheck().run()
        after = chart(at, "frontier")
        assert key not in traces(after, "method")
        for axis in ["xaxis", "yaxis"]:
            assert after["layout"][axis]["range"] == before[axis]["range"], key
            assert after["layout"][axis]["dtick"] == before[axis]["dtick"], key
        at.checkbox(key=f"pick-{key}").check().run()
    # The same on the figure itself, with a method put where it alone sets an axis: to the
    # right of the line's end, then under everything else drawn. Axes that followed the ticks
    # would move when it is unticked.
    figure = sys.modules["charts.frontier"].figure
    without = [k for k in KEYS if k != "equal_weight"]
    wide = dataclasses.replace(frontier, methods=frontier.methods.copy())
    wide.methods.loc["equal_weight", "volatility"] = frontier.points["volatility"].max() + 0.05
    ticked = figure(wide, KEYS, held).to_plotly_json()["layout"]
    unticked = figure(wide, without, held).to_plotly_json()["layout"]
    assert list(ticked["xaxis"]["range"]) == list(unticked["xaxis"]["range"])
    assert ticked["xaxis"]["range"][1] > wide.methods.loc["equal_weight", "volatility"]
    low = dataclasses.replace(frontier, methods=frontier.methods.copy())
    drawn = pd.concat([frontier.methods["expected_return"], frontier.points["expected_return"]])
    low.methods.loc["equal_weight", "expected_return"] = drawn.min() - 0.05
    ticked = figure(low, KEYS, held).to_plotly_json()["layout"]
    unticked = figure(low, without, held).to_plotly_json()["layout"]
    assert list(ticked["yaxis"]["range"]) == list(unticked["yaxis"]["range"])
    assert ticked["yaxis"]["range"][0] < low.methods.loc["equal_weight", "expected_return"]


def test_the_lines_points_are_also_a_table_that_needs_no_pointer():
    at = run_app()
    _, _, frontier = package_frontier(at)
    labels = sys.modules["labels"]

    assert labels.POINTS_TABLE in [e.label for e in at.tabs[0].expander]
    found = [v for v in tab_text(at, 0) if "po-table--points" in v]
    assert len(found) == 1
    markup = found[0]
    assert markup.startswith(
        f'<div class="po-table-wrap" role="region" aria-label="{labels.POINTS_REGION}" '
        'tabindex="0"><table class="po-table po-table--points">'
    )
    heads = re.findall(r'<th scope="col">([^<]+)</th>', markup)
    assert heads == ["Volatility", "Average return", "Sharpe", "Largest holdings"]
    rows = re.findall(
        r'<tr><th scope="row">([^<]+)</th><td>([^<]+)</td><td>([^<]+)</td>'
        r'<td class="po-table__text">([^<]*)</td></tr>',
        markup,
    )
    assert len(rows) == len(frontier.points) == markup.count("<tr>") - 1
    line = traces(chart(at, "frontier"), "frontier")["line"]
    for i, (volatility, average, sharpe, held) in enumerate(rows):
        point = frontier.points.loc[i]
        # The hover box keeps the metric's own decimals; the table's volatility has two (T12).
        hover = line["customdata"][i][:3]
        assert [average, sharpe] == [shown(point)[0], shown(point)[2]] == [hover[0], hover[2]]
        assert volatility == f"{point['volatility'] * 100:.2f}%"
        top = frontier.weights.loc[i].nlargest(3)
        assert held == ", ".join(
            f"{a} {format_percent(w)}" for a, w in top.items() if format_percent(w) != "0.0%"
        )


# The caches of the layers, and their wording and styling.


def test_the_layer_caches_hold_the_asset_types_and_the_target():
    run_app()
    cache = sys.modules["cache"]
    base = ["price_frame", "rf", "max_weight", "covariance", "types"]
    assert list(inspect.signature(cache.cloud).parameters) == base
    assert list(inspect.signature(cache.market_line).parameters) == base
    assert list(inspect.signature(cache.target_risk).parameters) == [*base, "target"]
    for cached in (cache.cloud, cache.market_line, cache.target_risk):
        assert hasattr(cached, "clear")  # st.cache_data functions

    prices = example_prices()[["AAPL", "MSFT", "KO"]]
    stocks = cache.types_key(dict.fromkeys(prices.columns, "equity"))
    crypto = cache.types_key(dict.fromkeys(prices.columns, "cryptocurrency"))
    for types in (stocks, crypto):  # crypto second: a key without the types would repeat stocks
        inputs = build_inputs(prices, 0.04, 0.5, asset_types=dict(types))
        run = run_all(inputs)
        frontier = efficient_frontier(inputs, run)
        key = (prices, 0.04, 0.5, "sample", types)
        pd.testing.assert_frame_equal(cache.cloud(*key).points, random_cloud(inputs).points)
        pd.testing.assert_frame_equal(
            cache.market_line(*key).points, capital_market_line(inputs, run, frontier).points
        )
        limits = target_risk_range(frontier)
        for target in [limits.tangency / 2, (limits.fully_invested_from + limits.highest) / 2]:
            expected = target_risk_portfolio(inputs, run, frontier, target)
            got = cache.target_risk(*key, target)
            pd.testing.assert_frame_equal(got.points, expected.points)
            pd.testing.assert_frame_equal(got.weights, expected.weights)
    ratio = (
        cache.cloud(prices, 0.04, 0.5, "sample", crypto).points["volatility"]
        / (cache.cloud(prices, 0.04, 0.5, "sample", stocks).points["volatility"])
    )
    np.testing.assert_allclose(ratio, np.sqrt(365 / 252), rtol=1e-9)


def test_the_layers_are_computed_in_the_cache_once_per_setting(monkeypatch):
    calls = []
    real_cloud, real_target = optimizer.frontier.random_cloud, target_risk_portfolio

    def cloud(inputs, *args):
        calls.append("cloud")
        return real_cloud(inputs, *args)

    def target(inputs, run, frontier, value):
        calls.append(round(value, 6))
        return real_target(inputs, run, frontier, value)

    monkeypatch.setattr(optimizer.frontier, "random_cloud", cloud)
    monkeypatch.setattr(optimizer.frontier, "target_risk_portfolio", target)
    at = tick(run_app(), "cloud", "target")
    at.run()
    at.checkbox(key="pick-risk_parity").uncheck().run()
    opened = at.slider(key="target").value  # where the slider opens on these prices
    other = at.slider(key="target").max
    assert other != opened
    assert calls == ["cloud", round(opened / 100, 6)]
    at.slider(key="target").set_value(other).run()
    at.slider(key="target").set_value(opened).run()  # back to a target already worked out
    assert calls == ["cloud", round(opened / 100, 6), round(other / 100, 6)]
    app = STYLE_FILE.parent.parent
    for file in ["components/tab_comparison.py", "charts/frontier.py"]:
        source = (app / file).read_text(encoding="utf-8")
        for name in ["random_cloud", "capital_market_line", "target_risk_portfolio", "run_all"]:
            assert name not in source, (file, name)


def test_the_layers_wording_is_the_one_in_labels():
    at = tick(run_app(), "cloud", "target")
    labels = sys.modules["labels"]

    sentences = [
        labels.LAYER_CLOUD_HELP,
        labels.LAYER_LINE_HELP,
        labels.LAYER_TARGET_HELP,
        labels.LAYER_SINGLE_HELP,
        labels.ALT_SINGLE,
        *labels.SINGLE_NOTE_CAPPED.replace(". ", ".\n").split("\n"),
        labels.LINE_NOTE,
        labels.LINE_STAYS_ON,
        *labels.TARGET_INTRO.values(),
        labels.TARGET_MODEL,
        labels.TARGET_ALL_CASH,
        labels.TARGET_SAME,
        labels.TARGET_BELOW_FRONTIER,
        labels.TARGET_BELOW_FRONTIER_BARELY,
        labels.TARGET_NO_CASH_MIX,
        labels.TARGET_ONE_LEVEL,
        labels.shared_point(["Risk parity", "Inverse volatility"]),
        *labels.TARGET_SLIDER_HELP.replace(". ", ".\n").split("\n"),
        *labels.TARGET_OUT_OF_RANGE.replace(". ", ".\n").split("\n"),
        *CLOUD_CAPTION.replace(". ", ".\n").split("\n"),
    ]
    for sentence in sentences:
        assert one_sentence(sentence), sentence
    every = " ".join([*sentences, labels.LAYER_TARGET, labels.TARGET_SLIDER, labels.POINTS_TABLE])
    for word in ["best", "better", "should", "recommend", "will ", "optimal", "–"]:
        assert word not in every.lower(), word
    # Descriptive and in hindsight: what the portfolio "had", over the period chosen.
    for intro in labels.TARGET_INTRO.values():
        assert "had the highest average return" in intro
        assert "over the period you chose" in intro
    assert labels.LINE_NOTE == (  # the owner's wording
        "Beyond Maximum Sharpe the line is dashed: reaching it would mean borrowing at the "
        "risk-free rate, which this app does not model, so it is shown only as theory."
    )
    assert "max weight per asset applies to the invested part" in labels.TARGET_MODEL
    assert labels.MAX_SHARPE == "Maximum Sharpe" and labels.MAX_SHARPE in labels.TARGET_MODEL
    assert labels.name_list(["A"]) == "A" and labels.name_list(["A", "B", "C"]) == "A, B and C"
    assert labels.shared_sign(3) == "×3"
    # On the page: the alt text says what was added, the info controls link to their sections.
    assert [e.proto.alt for e in frontier_charts(at)] == [
        " ".join([labels.FRONTIER_ALT, labels.ALT_CLOUD, labels.ALT_LINE, labels.ALT_TARGET])
    ]
    for name, section in labels.LAYER_SECTIONS.items():
        assert section in labels.METHODOLOGY_SECTIONS, name
    figure = chart(at, "frontier")
    used = set(re.findall(r"#[0-9A-Fa-f]{6}\b", json.dumps(figure)))
    assert used <= PALETTE and "rgb(" not in json.dumps(figure)
    layers = [t for t in figure["data"] if t["meta"]["kind"] not in ("method", "halo")]
    drawn_with = set(
        re.findall(r"#[0-9A-Fa-f]{6}\b", json.dumps([t.get("marker") for t in layers]))
    )
    drawn_with |= {t["line"]["color"] for t in layers if "line" in t}
    assert drawn_with <= {"#1A1A24", "#FFFFFF", "#E4E1EC"}  # ink and neutrals, no method color


def test_the_layers_and_the_hover_boxes_are_styled():
    at = tick(run_app(), "cloud", "target")
    found = rules()
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)

    assert "<" not in css
    # The hover box: rounded and padded through its outline, with a soft shadow (review V1).
    box = found[".st-key-po-chart-frontier .hoverlayer .hovertext path"]
    assert "stroke-linejoin: round;" in box and "stroke: #FFFFFF !important;" in box
    assert "drop-shadow(" in box and "#E4E1EC" in box
    figure = chart(at, "frontier")
    label = figure["layout"]["template"]["layout"]["hoverlabel"]
    assert label["showarrow"] is False and label["font"]["family"] == "Inter, sans-serif"
    for axis in ["xaxis", "yaxis"]:  # dotted guides from the hovered point to the axes
        assert figure["layout"][axis]["showspikes"] is True
        assert figure["layout"][axis]["spikecolor"] == "#6B6878"
    # The layer row wraps on a phone and its bubbles stay inside it; the cards wrap too.
    assert "position: relative;" in found[".st-key-po-layers"]
    assert "max-width: min(24rem, 100%);" in found[".st-key-po-layers .po-info__tip"]
    assert "flex-wrap: wrap;" in found[".po-target__cards"]
    assert "min-width: 0;" in found[".po-target__card"]
    # Every legend mark used on the page has its rule, and none takes a method color.
    marks = set(re.findall(r'<span class="(po-legend__\w+)"></span>', "".join(tab_text(at, 0))))
    assert marks == {
        "po-legend__line",
        "po-legend__cloud",
        "po-legend__cml",
        "po-legend__cash",
        "po-legend__invested",
    }
    selectors = " ".join(found)
    for mark in [*marks, "po-legend__ring"]:
        assert f".{mark}" in selectors
        body = " ".join(b for s, b in found.items() if f".{mark}" in s)
        assert "var(--method)" not in body
        assert set(re.findall(r"#[0-9A-Fa-f]{6}\b", body)) <= {"#1A1A24", "#FFFFFF", "#E4E1EC"}


# The borrowing note goes with the dashed stretch, and close target markers nest (round two).


def test_the_borrowing_note_shows_only_with_a_dashed_stretch_on_the_chart():
    at = tick(run_app(), "line")
    labels = sys.modules["labels"]
    assert "cml-theory" in kinds(chart(at, "frontier"))
    assert labels.LINE_NOTE in chart_notes(at)

    at.slider(key="max_weight").set_value(10).run()  # one point: the line ends at maximum Sharpe
    inputs, run, frontier = package_frontier(at, 0.10)
    line = capital_market_line(inputs, run, frontier)
    # The same point, to the last digit or one off it: the two come from separate solves.
    end, tangency = line.points.loc["end", "volatility"], line.points.loc["tangency", "volatility"]
    assert end == pytest.approx(tangency, rel=1e-12)
    figure = chart(at, "frontier")
    assert "cml" in kinds(figure) and "cml-theory" not in kinds(figure)  # the line, no stretch
    assert labels.LINE_NOTE not in page_text(at)
    assert "Capital market line" in legend(at, 0)
    assert not [n for n in chart_notes(at) if "borrowing" in n]


def test_a_dashed_stretch_too_short_to_see_is_not_drawn():
    run_app()
    chart_module = sys.modules["charts.frontier"]

    def line(end: float):
        points = pd.DataFrame(
            [[0.0, 0.04], [0.14, 0.22], [end, 0.04 + end * 0.18 / 0.14]],
            index=["risk_free", "tangency", "end"],
            columns=["volatility", "expected_return"],
        )
        return SimpleNamespace(points=points)

    def drawn(end: float, span: float) -> list[str]:
        return [t.meta["kind"] for t in chart_module.line_traces(line(end), span)]

    assert chart_module.MIN_STRETCH == 0.02
    assert drawn(0.17, 0.20) == ["cml-theory", "cml", "risk-free"]
    assert drawn(0.14, 0.20) == ["cml", "risk-free"]  # the tangency and the end coincide
    assert drawn(0.143, 0.20) == ["cml", "risk-free"]  # 1.5% of the axis: no length to see
    assert drawn(0.145, 0.20) == ["cml-theory", "cml", "risk-free"]  # 2.5% of it
    figure = chart_module.go.Figure(chart_module.line_traces(line(0.17), 0.20))
    assert chart_module.draws(figure, "cml-theory") and not chart_module.draws(figure, "cloud")


def test_target_markers_that_would_cover_each_other_are_nested_not_moved():
    # Where the two answers sit on the example changes with the saved prices, so the two
    # positions are found with the package: they are far apart where the slider opens or
    # nowhere, and they close in on each other towards the maximum-Sharpe volatility.
    at = tick(run_app(), "target")
    chart_module = sys.modules["charts.frontier"]
    inputs, run, frontier = package_frontier(at)

    def gap(percent: float) -> tuple[float, object]:
        """How far apart the two answers are drawn at this target, in pixels of the chart."""
        target = target_risk_portfolio(inputs, run, frontier, round(percent * 10) / 1000)
        low, high = chart(at, "frontier")["layout"]["yaxis"]["range"]
        apart = abs(target.points["expected_return"].diff().iloc[1])
        return apart / (high - low) * (460 - 80), target

    opening = at.slider(key="target").value
    if gap(opening)[0] >= 14 * 1.3:  # farther apart than a diamond is tall: side by side
        apart = traces(chart(at, "frontier"), "target")
        assert list(apart) == ["with_cash", "fully_invested"]
        assert [m["marker"]["size"] for m in apart.values()] == [14, 14]

    # The first step, going up from the opening, where the two would cover each other.
    tangency = target_risk_range(frontier).tangency * 100
    steps = [round(opening + k / 10, 1) for k in range(1, int((tangency - opening) * 10))]
    close = next(step for step in steps if gap(step)[0] < 14 * 1.3)
    at.slider(key="target").set_value(close).run()
    distance, target = gap(close)
    assert distance < 14 * 1.3  # closer on the chart than a diamond is tall
    figure = chart(at, "frontier")
    nested = traces(figure, "target")
    # The open one larger and underneath, the filled one smaller on top: both can be seen.
    assert list(nested) == ["fully_invested", "with_cash"]
    assert nested["fully_invested"]["marker"]["size"] == 20
    assert nested["with_cash"]["marker"]["size"] == 9
    assert nested["fully_invested"]["marker"]["color"] == "#FFFFFF"
    assert nested["with_cash"]["marker"]["color"] == "#1A1A24"
    for row, marker in nested.items():  # and neither is moved: each at its true place
        point = target.points.loc[row]
        np.testing.assert_allclose(numbers(marker["x"]), [point["volatility"]], rtol=1e-12)
        np.testing.assert_allclose(numbers(marker["y"]), [point["expected_return"]], rtol=1e-12)
    assert set(cards(at)) == {"Mix with cash", "Fully invested"}  # the cards are as before

    def rows(returns: list[float]) -> pd.DataFrame:
        names = ["with_cash", "fully_invested"][: len(returns)]
        return pd.DataFrame({"volatility": 0.13, "expected_return": returns}, index=names)

    overlap = chart_module.targets_overlap
    assert overlap(rows([0.205, 0.202]), 0.26) and overlap(rows([0.2, 0.2]), 0.26)
    assert not overlap(rows([0.196, 0.176]), 0.26)
    assert not overlap(rows([0.2]), 0.26)  # one marker has nothing to cover
    assert overlap(rows([0.20, 0.19]), 0.26) and not overlap(rows([0.20, 0.19]), 0.10)


def test_the_copy_document_quotes_the_labels_exactly():
    run_app()
    labels = sys.modules["labels"]
    document = (STYLE_FILE.parent.parent.parent / "docs" / "copy-7c.md").read_text("utf-8")

    on_screen = set()
    for value in vars(labels).values():
        if isinstance(value, str):
            on_screen.add(value)
        elif isinstance(value, dict):
            on_screen |= {v for v in value.values() if isinstance(v, str)}
    quoted = [row.split(" | ")[0][2:] for row in document.splitlines() if row.startswith("| ")]
    quoted = [text for text in quoted if text not in ("Text", "---")]
    # 45 of the tabs, 25 of the "Page address" table, 1 of the empty state, 2 of the footer, 10 of
    # "Start here" under the answer, 2 of the Inputs and Data tabs
    assert len(quoted) == 87
    assert len(set(quoted)) == len(quoted)
    assert [text for text in quoted if text not in on_screen] == []
    for name in ["LINE_NOTE", "TARGET_MODEL", "LAYER_TARGET_HELP", "METHODOLOGY_UNAVAILABLE"]:
        assert getattr(labels, name) in quoted, name
    assert "TARGET_BELOW_FRONTIER_BARELY" in vars(labels)
    assert labels.TARGET_BELOW_FRONTIER_BARELY in quoted
    assert set(labels.TARGET_INTRO.values()) <= set(quoted)
    for name in ["LINK_ONE_ASSET_LEFT_OUT", "LINK_SEVERAL_ASSETS_LEFT_OUT"]:
        assert getattr(labels, name) in quoted, name
    for name in ["LINK_ONE_ASSET_UNCHECKED", "LINK_SEVERAL_ASSETS_UNCHECKED", "FOOTER_DISCLAIMER"]:
        assert getattr(labels, name) in quoted, name
    for name in [
        "LINK_ONE_DROPPED",
        "LINK_SEVERAL_DROPPED",
        "ASSETS_LIMIT",
        "LINK_ONE_ASSET_CUT",
        "LINK_SEVERAL_ASSETS_CUT",
    ]:
        assert getattr(labels, name) in quoted, name
    for name in ["ASSETS_REFUSED_TITLE", "ASSETS_ONE_REFUSED", "ASSETS_SEVERAL_REFUSED"]:
        assert getattr(labels, name) in quoted, name
    assert labels.EXAMPLE_BUTTON in quoted
    assert set(labels.LINK_CONTROLS.values()) <= set(quoted)
    # The two sentences shown in the calculation package's own words are quoted from it
    # exactly (they are not in labels.py, so the table above cannot hold them; review I4).
    for sentence in [NO_TANGENCY, TOO_LONG]:
        assert f'"{sentence}"' in document, sentence
    assert "\u2014" not in document and ":\\" not in document  # no em dash, no local path
