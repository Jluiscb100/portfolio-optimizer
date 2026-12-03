"""AppTest tests for the Risk tab (merge B), offline.

The tab's figures are read back from what the app sends to the browser (its HTML tables and
the Plotly figures as JSON) and compared with the package's own results, computed here
independently. The example runs on its saved prices; Yahoo is replaced by a failing stub.
"""

import json
import re
import sys
from html import unescape
from types import SimpleNamespace

import numpy as np
import pandas as pd

import optimizer.metrics
from optimizer.estimators import build_inputs
from optimizer.methods import METHODS, MaxSharpe, OptimizationError
from optimizer.metrics import correlation, run_all
from optimizer.narrative import format_percent
from test_app_smoke import (
    METHOD_NAMES,
    STYLE_FILE,
    example_prices,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)
from test_app_tabs import CONTRACT_COLORS, METHOD_HEADER, NO_RESULT, PALETTE, chart, numbers

KEYS = [m.key for m in METHODS]
NAMES = {m.key: m.name for m in METHODS}
ROWS = ["Effective N", "Largest weight", "Top 3 weight"]
RISK_LINKS = {  # the Methodology anchors the tab links to (docs/CONTRACTS.md, the table)
    "concentration",
    "risk-contribution",
    "correlation",
    "effective-n",
    "largest-weight",
    "top-3-weight",
}


def risk_tab(at):
    labels = [t.label for t in at.tabs]
    return at.tabs[labels.index("Risk")]


def risk_text(at) -> list[str]:
    return [m.value for m in risk_tab(at).markdown]


def risk_markup(at) -> str:
    return "\n".join(risk_text(at))


def concentration(at) -> tuple[list[str], dict[str, list[str]]]:
    """(method names of the columns, {row label: [cell text, ...]}) of the concentration block."""
    found = [v for v in risk_text(at) if "po-table--risk" in v]
    assert len(found) == 1
    markup = found[0]
    names = [unescape(name) for _, name in re.findall(METHOD_HEADER, markup)]
    rows = {}
    for label, cells in re.findall(
        r'<tr><th scope="row">.*?</span></span>([^<]+)</th>(.*?)</tr>', markup
    ):
        rows[unescape(label)] = re.findall(r"<td[^>]*>([^<]*)</td>", cells)
        assert len(rows[unescape(label)]) == len(names)
    return names, rows


def shares_table(at) -> tuple[list[str], dict[str, list[tuple[str, str]]]]:
    region = sys.modules["labels"].CONTRIBUTION_REGION
    found = [v for v in risk_text(at) if f'aria-label="{region}"' in v]
    assert len(found) == 1
    names = [unescape(name) for _, name in re.findall(METHOD_HEADER, found[0])]
    rows = {}
    for asset, cells in re.findall(r'<tr><th scope="row">([^<]*)</th>(<td.*?)</tr>', found[0]):
        rows[unescape(asset)] = [
            (text, attrs) for attrs, text in re.findall(r"<td([^>]*)>([^<]*)</td>", cells)
        ]
    return names, rows


def dots(figure: dict) -> dict[str, dict]:
    return {t["meta"]["key"]: t for t in figure["data"] if t["meta"]["kind"] == "risk"}


def risk_legend(at) -> list[str]:
    found = [v for v in risk_text(at) if 'class="po-legend"' in v]
    assert len(found) <= 1
    return re.findall(r"</span>([^<]+)</span>", found[0]) if found else []


def package(at, covariance: str = "sample"):
    inputs = build_inputs(example_prices(), at.slider(key="rf").value / 100, 0.30, covariance)
    return inputs, run_all(inputs)


def one_decimal(value: float) -> str:
    return f"{round(value, 1) + 0.0:.1f}"


def fail_max_sharpe(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)


# The frame.


def test_the_risk_tab_sits_between_weights_and_inputs():
    at = run_app()

    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Comparison",
        "Weights",
        "Risk",
        "Inputs",
        "Data",
        "Returns",
        "Methodology",
    ]
    assert sys.modules["labels"].TAB_RISK == "Risk"
    # An address names a tab by its name in lower case: "risk" opens it.
    assert sys.modules["components.tabs"].named("risk") == "Risk"


def test_the_risk_tab_does_not_repeat_var_and_cvar():
    at = run_app()

    text = risk_markup(at)
    assert "VaR" not in text and "CVaR" not in text


# Concentration.


def test_the_concentration_block_is_the_packages_figures():
    at = run_app()
    _, run = package(at)

    names, rows = concentration(at)
    assert names == METHOD_NAMES and list(rows) == ROWS
    for column, result in enumerate(run.results):
        w = result.weights.to_numpy()
        assert rows["Effective N"][column] == one_decimal(1 / np.sum(w**2))
        assert rows["Largest weight"][column] == format_percent(w.max())
        assert rows["Top 3 weight"][column] == format_percent(np.sort(w)[-3:].sum())
    # The two figures the comparison table also shows print alike in both places.
    table = sys.modules["labels"].METRICS
    for result, column in zip(run.results, range(5), strict=True):
        assert rows["Effective N"][column] == table["effective_n"].show(result.effective_n)


def test_each_concentration_row_and_block_has_a_definition_and_its_methodology_link():
    at = run_app()
    labels = sys.modules["labels"]
    markup = risk_markup(at)

    hrefs = {
        unescape(h).split("#")[1] for h in re.findall(r'<a class="po-learn" href="([^"]+)"', markup)
    }
    assert hrefs == RISK_LINKS
    for anchor in RISK_LINKS:  # each one is a heading the document has
        assert anchor in {
            labels.methodology_anchor(h) for h in labels.METHODOLOGY_SECTIONS.values()
        }
    for key in ["effective_n", "max_weight", "top3_weight"]:
        assert labels.METRICS[key].definition in unescape(markup)
    assert labels.METRICS["top3_weight"].label == "Top 3 weight"
    assert labels.METRICS["top3_weight"].section == "top-3-weight"
    assert labels.methodology_anchor(labels.METHODOLOGY_SECTIONS["concentration"]) == (
        "concentration"
    )
    for title in [labels.CONCENTRATION_TITLE, labels.CONTRIBUTION_TITLE, labels.CORRELATION_TITLE]:
        assert f'<div class="po-block-title" role="heading" aria-level="3">{title}</div>' in markup
    # The comparison table keeps its rows: top 3 is shown in the Risk tab only.
    assert "top3_weight" not in labels.TABLE_ROWS


# The ticked methods only, and a failed one as dashes.


def test_unticking_a_method_removes_it_from_every_risk_block():
    at = run_app()
    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    left = [n for n in METHOD_NAMES if n != "Maximum Sharpe"]
    assert concentration(at)[0] == left
    assert shares_table(at)[0] == left
    assert risk_legend(at) == left
    assert list(dots(chart(at, "risk"))) == [k for k in KEYS if k != "max_sharpe"]


def test_a_failed_method_has_dashes_and_no_dots(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()

    assert not at.exception
    names, rows = concentration(at)
    assert names == METHOD_NAMES
    for cells in rows.values():
        assert cells[2] == NO_RESULT[0]
        assert all(text != NO_RESULT[0] for text in cells[:2] + cells[3:])
    _, shares = shares_table(at)
    assert all(cells[2] == NO_RESULT for cells in shares.values())
    assert list(dots(chart(at, "risk"))) == [k for k in KEYS if k != "max_sharpe"]
    assert "Maximum Sharpe" not in risk_legend(at)


def test_only_a_failed_method_selected_still_draws_the_tab(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()
    for key in [k for k in KEYS if k != "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    names, rows = concentration(at)
    assert names == ["Maximum Sharpe"]
    assert all(cells == [NO_RESULT[0]] for cells in rows.values())
    assert chart(at, "risk") is None and risk_legend(at) == []
    assert chart(at, "correlation") is not None  # the assets' correlation needs no method
    # The risk card says why it has no dots, as the comparison table does (review B2): no
    # intro about dots, one line, and the method's own reason as the table's note gives it.
    labels = sys.modules["labels"]
    markup = unescape(risk_markup(at))
    assert labels.CONTRIBUTION_INTRO not in markup
    assert markup.count(labels.CONTRIBUTION_NONE) == 1
    failure = re.findall(
        r'<p class="po-method-note po-method--(\w+) po-method-note--failure">', markup
    )
    assert failure == ["max_sharpe"] and "Test reason." in markup


def test_a_failed_method_beside_a_drawn_one_keeps_the_intro_and_no_empty_line(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()

    labels = sys.modules["labels"]
    markup = unescape(risk_markup(at))
    assert labels.CONTRIBUTION_INTRO in markup and labels.CONTRIBUTION_NONE not in markup


# Risk contribution.


def test_the_dots_are_the_packages_shares_and_each_method_sums_to_100():
    at = run_app()
    _, run = package(at)
    assets = list(example_prices().columns)

    figure = chart(at, "risk")
    drawn = dots(figure)
    assert list(drawn) == KEYS
    for result in run.results:
        trace = drawn[result.key]
        x = numbers(trace["x"])
        assert trace["y"] == assets
        assert np.allclose(x, result.risk_contribution.to_numpy(), atol=1e-12)
        assert abs(x.sum() - 1) < 1e-9
        printed = [row[0] for row in trace["customdata"]]
        weights = [row[1] for row in trace["customdata"]]
        assert printed == [format_percent(s) for s in result.risk_contribution]
        assert weights == [format_percent(w) for w in result.weights]
        assert trace["marker"]["color"] == CONTRACT_COLORS[result.key]
    _, rows = shares_table(at)
    assert list(rows) == assets
    for column, result in enumerate(run.results):
        assert [rows[a][column][0] for a in assets] == [
            format_percent(result.risk_contribution[a]) for a in assets
        ]
    layout = figure["layout"]
    assert layout["hovermode"] == "y unified"
    assert layout["xaxis"]["zeroline"] is True and layout["yaxis"]["autorange"] == "reversed"
    assert layout["xaxis"]["range"][0] < 0 < layout["xaxis"]["range"][1]


def hedge(monkeypatch, shares: list[float]):
    """Every method's shares replaced by `shares` (they sum to 1), as a hedge would give."""

    def hedged(weights, cov):
        return pd.Series(shares, index=cov.index)

    monkeypatch.setattr(optimizer.metrics, "risk_contribution", hedged)


HEDGE = [-0.3, 1.25, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]  # sums to 100%


def test_a_negative_share_and_one_above_100_are_drawn_unclipped_and_explained(monkeypatch):
    hedge(monkeypatch, HEDGE)
    at = run_app()
    labels = sys.modules["labels"]

    assert not at.exception
    figure = chart(at, "risk")
    low, high = figure["layout"]["xaxis"]["range"]
    assert low < -0.3 and high > 1.25  # nothing is cut
    assert figure["layout"]["xaxis"]["zeroline"] is True
    for trace in dots(figure).values():
        assert np.allclose(numbers(trace["x"]), HEDGE)
        assert trace["customdata"][0][0] == "-30.0%" and trace["customdata"][1][0] == "125.0%"
    markup = risk_markup(at)
    note = re.findall(r'<p class="po-chart-note">([^<]*)<a class="po-learn" href="([^"]+)"', markup)
    assert len(note) == 1
    assert unescape(note[0][0]).strip() == labels.CONTRIBUTION_HEDGE
    assert note[0][1].endswith("#risk-contribution")
    _, rows = shares_table(at)
    assert rows[example_prices().columns[0]][0][0] == "-30.0%"


def test_the_hedge_line_shows_only_when_a_drawn_share_is_below_zero(monkeypatch):
    at = run_app()
    _, run = package(at)
    labels = sys.modules["labels"]

    negative = any((r.risk_contribution < -0.0005).any() for r in run.results)
    assert (labels.CONTRIBUTION_HEDGE in unescape(risk_markup(at))) == negative

    # A share below zero that prints as 0.0% is not said to be negative.
    hedge(monkeypatch, [-0.00001, 0.50001, *[0.5 / 8] * 8])
    at = run_app()
    assert labels.CONTRIBUTION_HEDGE not in unescape(risk_markup(at))


# Correlation.


def test_the_heatmap_follows_the_chosen_estimator_and_says_which():
    at = run_app()
    labels = sys.modules["labels"]
    assets = list(example_prices().columns)

    sample, _ = package(at, "sample")
    heat = chart(at, "correlation")["data"][0]
    assert heat["x"] == assets and heat["y"] == assets
    z = numbers(heat["z"]).reshape(len(assets), len(assets))
    assert np.allclose(z, correlation(sample.cov).to_numpy())
    assert labels.CORRELATION_SOURCE["sample"] in unescape(risk_markup(at))

    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    shrunk, _ = package(at, "ledoit_wolf")
    heat = chart(at, "correlation")["data"][0]
    after = numbers(heat["z"]).reshape(len(assets), len(assets))
    assert np.allclose(after, correlation(shrunk.cov).to_numpy())
    assert not np.allclose(after, z)
    text = unescape(risk_markup(at))
    assert labels.CORRELATION_SOURCE["ledoit_wolf"] in text
    assert labels.CORRELATION_SOURCE["sample"] not in text


def test_the_heatmap_scale_is_the_palette_from_minus_one_to_one():
    at = run_app()

    heat = chart(at, "correlation")["data"][0]
    assert heat["zmin"] == -1 and heat["zmax"] == 1
    assert heat["colorscale"] == [[0.0, "#3A8DF2"], [0.5, "#FFFFFF"], [1.0, "#820AD1"]]
    for key in ["risk", "correlation"]:
        figure = json.dumps(chart(at, key))
        assert set(re.findall(r"#[0-9A-Fa-f]{6}\b", figure)) <= PALETTE, key
        assert "rgb(" not in figure


def test_thirty_assets_stay_readable():
    run_app()  # loads the app's modules
    risk = sys.modules["charts.risk"]
    rng = np.random.default_rng(3)
    days = pd.bdate_range("2024-01-01", periods=300)
    steps = rng.normal(0.0004, 0.012, (len(days), 30))
    assets = [f"A{i:02d}" for i in range(30)]
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), index=days, columns=assets)
    inputs = build_inputs(prices, 0.04, 0.30)
    run = run_all(inputs)

    heat = risk.correlation(correlation(inputs.cov))
    assert heat.layout.height <= risk.MAX_HEIGHT
    assert heat.data[0].text is None  # too many cells for a figure in each: hover only
    assert heat.data[0].customdata[3][5][:2] == ["A03", "A05"]
    dot_plot = risk.contribution(assets, run.results, NAMES)
    assert list(dot_plot.data[1].y) == assets
    assert dot_plot.layout.height == risk.FRAME_HEIGHT + risk.ROW_HEIGHT * 30

    few = risk.correlation(correlation(inputs.cov.iloc[:4, :4]))
    assert re.sub(r"<[^>]+>", "", few.data[0].text[0][0]) == "1.00"  # a figure in each cell


def test_the_heatmap_figures_are_ink_or_white_whichever_reads_better_on_the_cell():
    run_app()
    risk = sys.modules["charts.risk"]
    values = [-1.0, -0.5, -0.1, 0.0, 0.3, 0.6, 0.8, 1.0]
    assets = [f"A{i}" for i in range(len(values))]
    corr = pd.DataFrame(np.eye(len(values)), index=assets, columns=assets)
    corr.iloc[0] = values
    heat = risk.correlation(corr).data[0]

    assert heat.textfont.color == "#1A1A24"  # never Plotly's own grey
    colors = [re.match(r'<span style="color:(#[0-9A-F]{6})">', t).group(1) for t in heat.text[0]]
    assert set(colors) <= {"#1A1A24", "#FFFFFF"}
    # Near white cells in ink; full violet in white; full blue (light enough) in ink.
    assert colors[2:6] == ["#1A1A24"] * 4
    assert colors[-1] == "#FFFFFF" and colors[0] == "#1A1A24"
    # Whichever is chosen reads at 4.5:1 or more on its cell, at these values.
    for value, color in zip(values, colors, strict=True):
        end = risk.rgb("#3A8DF2" if value < 0 else "#820AD1")
        cell = risk.luminance(risk.rgb("#FFFFFF") + abs(value) * (end - risk.rgb("#FFFFFF")))
        text = risk.luminance(risk.rgb(color))
        assert (max(cell, text) + 0.05) / (min(cell, text) + 0.05) >= 4.5, value


def test_the_heatmap_figures_are_left_out_at_phone_width():
    css = STYLE_FILE.read_text(encoding="utf-8")
    phone = css[css.index("@media (max-width: 640px) {") :]
    assert re.search(r"\.st-key-po-chart-correlation g\.heatmap-label \{\s*display: none;", phone)
    assert ".heatmap-label" not in css[: css.index("@media (max-width: 640px) {")]


def test_the_hover_box_is_narrow_and_its_guide_is_from_the_palette():
    at = run_app()
    figure = chart(at, "risk")

    for trace in dots(figure).values():
        name, figures = trace["hovertemplate"].removesuffix("<extra></extra>").split("<br>")
        assert name == NAMES[trace["meta"]["key"]]  # the name alone on the first line
        assert "Risk" in figures and "Weight" in figures
    assert figure["layout"]["yaxis"]["spikecolor"] == "#6B6878"


def test_asset_names_are_escaped_in_the_risk_tab():
    run_app()
    tab_risk, risk = sys.modules["components.tab_risk"], sys.modules["charts.risk"]
    assets = ["<b>X</b>", "A&B"]
    shares = pd.Series([0.6, 0.4], index=assets)
    result = SimpleNamespace(key="equal_weight", risk_contribution=shares, weights=shares)
    methods = [m for m in METHODS if m.key in ("equal_weight", "max_sharpe")]

    markup = tab_risk.shares_table(assets, methods, {"equal_weight": result})
    assert '<th scope="row">&lt;b&gt;X&lt;/b&gt;</th>' in markup and "<b>" not in markup
    heat = risk.correlation(pd.DataFrame(np.eye(2), index=assets, columns=assets))
    assert heat.data[0].customdata[0][1][:2] == ["&lt;b&gt;X&lt;/b&gt;", "A&amp;B"]


# Wording and style.


def test_the_risk_wording_is_the_one_in_labels():
    at = run_app()
    labels = sys.modules["labels"]
    text = risk_text(at)

    assert text[0] == labels.RISK_INTRO
    markup = unescape("\n".join(text))
    for sentence in [labels.CONTRIBUTION_INTRO, labels.CORRELATION_READ]:
        assert sentence in markup
    alts = {e.proto.id.rsplit("-", 1)[-1]: e.proto.alt for e in at.get("plotly_chart")}
    assert alts["risk"] == labels.CONTRIBUTION_ALT
    assert alts["correlation"] == labels.CORRELATION_ALT
    assert chart(at, "risk")["layout"]["xaxis"]["title"]["text"] == labels.CONTRIBUTION_AXIS
    words = [
        value
        for name, value in vars(labels).items()
        if name.startswith(("RISK_", "CONCENTRATION_", "CONTRIBUTION_", "CORRELATION_"))
    ]
    texts = [w for w in words if isinstance(w, str)]
    texts += [v for w in words if isinstance(w, dict) for v in w.values()]
    every = " ".join(texts)
    every += " " + labels.METRICS["top3_weight"].definition
    assert "—" not in every  # no em dash
    for word in ["best", "better", "should", "recommend", "optimal"]:
        assert word not in every.lower(), word
    assert "VaR" not in every


def test_the_risk_code_writes_no_sentence_of_its_own():
    app = STYLE_FILE.parent.parent
    for name in ["charts/risk.py", "components/tab_risk.py"]:
        source = (app / name).read_text(encoding="utf-8")
        code = re.sub(r'""".*?"""', "", source, flags=re.S)  # docstrings are not on screen
        code = re.sub(r"#.*", "", code)
        literals = re.findall(r'"([^"\n]*)"', code)
        assert not [text for text in literals if text.count(" ") >= 2], name


def test_the_risk_blocks_are_styled():
    css = STYLE_FILE.read_text(encoding="utf-8")

    for selector in [".po-block-head", ".st-key-po-chart-risk", ".st-key-po-chart-correlation"]:
        assert selector in css, selector
    # The card's rule may list the other chart cards beside it (merge D).
    card = re.search(r"\.st-key-po-chart-correlation(?:,[^{}]*)? \{(.*?)\}", css, re.S).group(1)
    assert "border-radius: 16px" in card and "#E4E1EC" in card
