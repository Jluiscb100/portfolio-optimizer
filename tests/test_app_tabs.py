"""AppTest tests for the tabs under the comparison table (Comparison and Weights), offline.

The charts are read back from what the app sends to the browser (the Plotly figure as JSON)
and compared with the package's own results, computed here independently.
"""

import base64
import dataclasses
import inspect
import itertools
import json
import re
import sys
import tomllib
from html import unescape
from types import SimpleNamespace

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
WEIGHTS_INTRO = "Each cell is the share of the portfolio that a method puts in one asset."
WEIGHTS_SHADE = "Shade: darker means closer to the max weight per asset ({cap})."
STRONGEST = 0.5  # the strongest tint: violet at half strength, at a weight equal to the cap
METHOD_HEADER = r'<th scope="col" class="po-method--(\w+)"><span class="po-dot"></span>([^<]+)</th>'
NO_RESULT = ("–", ' class="po-table__none" aria-label="No result"')


def chart(at: AppTest, key: str) -> dict | None:
    """The Plotly figure the app drew under `key` ("frontier"), or None."""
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


def weights_markup(at: AppTest) -> str:
    found = [v for v in tab_text(at, 1) if "po-table--weights" in v]
    assert len(found) == 1
    return found[0]


def weights_table(markup: str) -> tuple[list[str], dict[str, list[tuple[str, str]]]]:
    """(method names of the columns, {asset: [(cell text, cell attributes), ...]}) of a weights
    table, in page order."""
    names = [unescape(name) for _, name in re.findall(METHOD_HEADER, markup)]
    rows = {}
    for asset, cells in re.findall(r'<tr><th scope="row">([^<]*)</th>(<td.*?)</tr>', markup):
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
    """The max weight per asset the table hands to the stylesheet (--cap)."""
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


def test_the_chart_keeps_streamlits_theme_off_and_hides_the_mode_bar():
    at = run_app()

    protos = [e.proto for e in at.get("plotly_chart")]
    assert len(protos) == 1  # the frontier; the weights are a table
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
        assert trace["hoverlabel"]["bordercolor"] == theme.METHOD_COLORS[key]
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
    assert markup.startswith(
        '<div class="po-table-wrap" role="region" '
        'aria-label="Weights of each asset under the selected methods" tabindex="0">'
        '<table class="po-table po-table--weights" style="--cap: 0.3000">'
        '<caption class="po-sr">Weights of each asset under the selected methods</caption>'
        '<thead><tr><th scope="col"><span class="po-sr">Asset</span></th>'
    )
    assert [key for key, _ in re.findall(METHOD_HEADER, markup)] == KEYS
    assert markup.count('<th scope="row">') == 10 and "<script" not in markup
    assert tab_text(at, 1)[0] == WEIGHTS_INTRO
    caption = "Shade: darker means closer to the max weight per asset (30%)."
    assert markup.endswith(f'</table></div><p class="po-table-note">{caption}</p>')
    assert one_sentence(WEIGHTS_INTRO)


def test_the_shade_is_straight_in_weight_over_cap_and_one_scale_across_columns():
    at = run_app()

    cells = tints(at)  # every column together
    assert len(cells) == 50 and len({t for _, t in cells}) > 10
    for weight, strength in cells:
        # Straight: the printed weight over the cap, to the printing's rounding (0.05 points).
        assert strength == pytest.approx(min(weight / 0.30, 1) * STRONGEST, abs=0.0005 / 0.30)
    for (w1, s1), (w2, s2) in itertools.combinations(cells, 2):
        if w1 > w2:
            assert s1 >= s2  # a larger weight never has a lighter shade
        if w1 == w2:
            assert abs(s1 - s2) < 0.002  # equal on screen: the same shade, to the rounding
    # The cell states its weight and the table its cap; the proportion is the stylesheet's.
    _, rows = weights_table(weights_markup(at))
    equal_weight = [row[0] for row in rows.values()]
    assert equal_weight == [("10.0%", ' class="po-heat" style="--w: 0.1000"')] * 10
    # The example's largest weights sit at the 30% cap: the strongest tint, not a third of it.
    assert max(t for _, t in cells) == pytest.approx(STRONGEST, abs=1e-3)
    assert any(w == 0.30 for w, _ in cells)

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


def test_changing_the_cap_changes_the_shade_and_the_caption():
    at = run_app()
    at.slider(key="max_weight").set_value(15).run()

    assert not at.exception
    markup = weights_markup(at)
    assert table_cap(markup) == 0.15
    caption = "Shade: darker means closer to the max weight per asset (15%)."
    assert markup.endswith(f'<p class="po-table-note">{caption}</p>')
    cells = tints(at)
    # Equal weight is 10% whatever the cap: two thirds of the strongest tint here, a third at 30%.
    _, rows = weights_table(markup)
    text, attrs = next(iter(rows.values()))[0]  # equal weight, first asset
    assert text == "10.0%"
    assert tint(shade(attrs), 0.15) == pytest.approx(STRONGEST * 10 / 15)
    assert tint(0.10, 0.30) == pytest.approx(STRONGEST / 3)
    for weight, strength in cells:
        assert strength == pytest.approx(min(weight / 0.15, 1) * STRONGEST, abs=0.0005 / 0.15)


def test_a_cap_of_100_percent_is_the_whole_scale():
    at = run_app()
    at.slider(key="max_weight").set_value(100).run()

    assert not at.exception
    markup = weights_markup(at)
    assert table_cap(markup) == 1.0
    caption = "Shade: darker means closer to the max weight per asset (100%)."
    assert markup.endswith(f'<p class="po-table-note">{caption}</p>')
    for weight, strength in tints(at):
        assert strength == pytest.approx(weight * STRONGEST, abs=0.0005)


def test_a_cap_at_one_over_n_puts_every_cell_at_the_strongest_tint():
    at = run_app()
    at.slider(key="max_weight").set_value(10).run()  # ten assets: every weight is 10%

    assert not at.exception
    markup = weights_markup(at)
    assert markup.endswith(
        '<p class="po-table-note">Shade: darker means closer to the max weight per asset (10%).</p>'
    )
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

    names, rows = weights_table(tab_weights.table(assets, run, KEYS, 0.30))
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

    markup = tab_weights.table(assets, run, ["equal_weight", "max_sharpe"], 0.5)
    assert '<th scope="row">&lt;b&gt;X&lt;/b&gt;</th>' in markup
    assert '<th scope="row">A&amp;B</th>' in markup
    assert '<th scope="row">&quot; onmouseover=&quot;x</th>' in markup
    assert "<b>" not in markup and 'onmouseover="' not in markup
    names, rows = weights_table(markup)
    assert names == ["Equal weight", "Maximum Sharpe"] and list(rows) == assets
    assert [text for text, _ in rows["A&B"]] == ["30.0%", "–"]
    # Every tag in the table is one the app wrote: nothing else opens an element.
    tags = {"div", "table", "caption", "thead", "tbody", "tr", "th", "td", "span"}
    assert set(re.findall(r"<(\w+)", markup)) == tags


# Wording.


def test_the_chart_wording_is_the_one_in_labels():
    at = run_app()
    labels = sys.modules["labels"]

    assert labels.FRONTIER_INTRO == FRONTIER_INTRO  # the owner's sentence
    assert "looking back" in labels.FRONTIER_INTRO
    assert labels.FRONTIER_SINGLE_POINT == FRONTIER_SINGLE_POINT
    assert labels.FRONTIER_IN_SAMPLE == FRONTIER_IN_SAMPLE
    assert labels.FRONTIER_APPROXIMATE == FRONTIER_APPROXIMATE
    assert labels.WEIGHTS_INTRO == WEIGHTS_INTRO and labels.WEIGHTS_SHADE == WEIGHTS_SHADE
    for sentence in [
        FRONTIER_SINGLE_POINT,
        FRONTIER_IN_SAMPLE,
        FRONTIER_APPROXIMATE,
        WEIGHTS_INTRO,
        *FRONTIER_INTRO.replace(". ", ".\n").split("\n"),
    ]:
        assert one_sentence(sentence), sentence
    for word in ["better", "best", "should", "recommend", "will "]:
        assert word not in (FRONTIER_INTRO + FRONTIER_IN_SAMPLE + WEIGHTS_INTRO).lower()

    assert tab_text(at, 0)[0] == labels.FRONTIER_INTRO
    assert FRONTIER_APPROXIMATE not in page_text(at)  # nothing unconfirmed on the example
    assert tab_text(at, 0)[-1] == f'<p class="po-chart-note">{labels.FRONTIER_IN_SAMPLE}</p>'
    frontier = chart(at, "frontier")
    assert traces(frontier, "frontier")["line"]["name"] == labels.FRONTIER_NAME
    assert frontier["layout"]["xaxis"]["title"]["text"] == labels.label("volatility")
    assert frontier["layout"]["yaxis"]["title"]["text"] == labels.label("expected_return")
    weights = weights_markup(at)
    assert f'<span class="po-sr">{labels.WEIGHTS_FIRST_COLUMN}</span>' in weights
    assert f'aria-label="{labels.WEIGHTS_REGION}"' in weights
    # The caption is the template with the slider's cap, as the slider shows it.
    assert labels.weights_shade(0.30) == WEIGHTS_SHADE.format(cap="30%")
    assert labels.weights_shade(0.05) == WEIGHTS_SHADE.format(cap="5%")
    assert labels.weights_shade(1.0) == WEIGHTS_SHADE.format(cap="100%")
    assert f'<p class="po-table-note">{labels.weights_shade(0.30)}</p>' in weights
    assert "bar" not in (labels.WEIGHTS_INTRO + labels.WEIGHTS_SHADE).lower()
    alts = [e.proto.alt for e in at.get("plotly_chart")]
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

    frame = found[".st-key-po-chart-frontier"]
    assert "border-radius: 16px;" in frame and "background: #FFFFFF;" in frame
    assert "flex-wrap: wrap;" in found[".po-legend"]  # wraps on a phone
    markup = "".join(tab_text(at, 0))
    for key in KEYS:  # the legend's dots take the method colors like the table's headers
        assert f'<span class="po-legend__item po-method--{key}"><span class="po-dot"></span>' in (
            markup
        )
