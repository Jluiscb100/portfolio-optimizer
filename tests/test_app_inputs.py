"""AppTest tests for the Inputs tab (merge D), offline.

The tab's figures are read back from what the app sends to the browser (its HTML tables and the
heatmap as JSON) and compared with the package's own inputs, built here independently. The
example runs on its saved prices; Yahoo is replaced by a failing stub, or by the fixed random
walk of test_app_smoke.fake_yahoo.
"""

import json
import re
import sys
from html import unescape

import numpy as np

from optimizer.estimators import build_inputs
from optimizer.metrics import correlation
from test_app_links import heading_ids
from test_app_smoke import (
    STYLE_FILE,
    example_prices,
    fake_yahoo,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)
from test_app_tabs import PALETTE, chart, numbers

TABS = ["Comparison", "Weights", "Risk", "Inputs", "Data", "Returns", "Methodology"]
INPUTS_LINKS = {"returns-and-inputs", "correlation"}


def inputs_tab(at):
    labels = [t.label for t in at.tabs]
    return at.tabs[labels.index("Inputs")]


def inputs_text(at) -> list[str]:
    return [m.value for m in inputs_tab(at).markdown]


def inputs_markup(at) -> str:
    return "\n".join(inputs_text(at))


def table_rows(at, kind: str) -> tuple[list[str], dict[str, list[tuple[str, str]]]]:
    """(column headers, {asset: [(cell text, cell attributes), ...]}) of one of the tab's
    tables ("average" or "covariance")."""
    found = [v for v in inputs_text(at) if f"po-table--{kind}" in v]
    assert len(found) == 1
    markup = found[0][found[0].index(f"po-table--{kind}") :]
    heads = [unescape(h) for h in re.findall(r'<th scope="col">([^<]*)</th>', markup)]
    rows = {}
    for asset, cells in re.findall(r'<tr><th scope="row">([^<]*)</th>(<td.*?)</tr>', markup):
        rows[unescape(asset)] = [
            (text, attrs) for attrs, text in re.findall(r"<td([^>]*)>([^<]*)</td>", cells)
        ]
    return heads, rows


def package(at, covariance: str = "sample", prices=None, asset_types=None):
    prices = example_prices() if prices is None else prices
    rf = at.slider(key="rf").value / 100
    cap = at.slider(key="max_weight").value / 100
    return build_inputs(prices, rf, cap, covariance, asset_types=asset_types)


def printed_percent(value: float) -> str:
    """One decimal, written here independently of the app."""
    return f"{round(value * 100, 1) + 0.0:.1f}%"


def printed_covariance(value: float) -> str:
    return f"{round(value, 4) + 0.0:.4f}"


# The frame.


def test_the_inputs_tab_sits_between_risk_and_data():
    at = run_app()

    assert not at.exception
    assert [t.label for t in at.tabs] == TABS
    assert sys.modules["labels"].TAB_INPUTS == "Inputs"
    assert sys.modules["components.tabs"].named("inputs") == "Inputs"


def test_the_inputs_tab_opens_from_the_address():
    from streamlit.testing.v1 import AppTest

    from test_app_methodology import opening_index
    from test_app_smoke import HOME

    at = AppTest.from_file(str(HOME), default_timeout=60)
    at.query_params["tab"] = "inputs"
    at.run()

    assert not at.exception
    assert opening_index(at) == TABS.index("Inputs")
    assert dict(at.query_params) == {"tab": "inputs"}


def test_the_tab_draws_no_heading_with_an_id_and_its_tips_are_unique():
    at = run_app()

    markup = inputs_markup(at)
    assert [i for m in inputs_text(at) for i in heading_ids(m)] == []
    ids = re.findall(r' id="([^"]+)"', "\n".join(m.value for m in at.main.markdown))
    assert len(ids) == len(set(ids))
    assert len(re.findall(r'id="po-def-inputs-[a-z]+"', markup)) == 3


def test_each_learn_more_opens_its_methodology_section():
    at = run_app()

    found = re.findall(r'href="\?tab=methodology#([^"]+)"', inputs_markup(at))
    assert set(found) == INPUTS_LINKS
    assert len(found) == 3  # one per block heading


# The figures.


def test_the_average_returns_are_the_packages():
    at = run_app()
    inputs = package(at)
    labels = sys.modules["labels"]

    heads, rows = table_rows(at, "average")
    assert heads == ["Asset", labels.AVERAGE_COLUMN]
    assert list(rows) == list(example_prices().columns)
    for asset, cells in rows.items():
        assert [text for text, _ in cells] == [printed_percent(inputs.mu[asset])]
    assert labels.AVERAGE_NOTE in unescape(inputs_markup(at))
    assert "Expected return" not in inputs_markup(at)  # "Average return" on screen (Part 6 gate)


def test_the_covariance_matrix_is_the_packages_with_its_diagonal_shaded():
    at = run_app()
    inputs = package(at)
    assets = list(example_prices().columns)

    heads, rows = table_rows(at, "covariance")
    assert heads == ["Asset", *assets]
    assert list(rows) == assets
    for i, (asset, cells) in enumerate(rows.items()):
        expected = [printed_covariance(v) for v in inputs.cov.loc[asset, assets]]
        assert [text for text, _ in cells] == expected
        shaded = [j for j, (_, attrs) in enumerate(cells) if "po-cov-diagonal" in attrs]
        assert shaded == [i]


def test_everything_follows_the_chosen_estimator_and_says_which():
    at = run_app()
    labels = sys.modules["labels"]
    assets = list(example_prices().columns)
    text = unescape(inputs_markup(at))
    assert labels.COVARIANCE_SOURCE["sample"] in text
    assert labels.CORRELATION_SOURCE["sample"] in text
    heat = chart(at, "correlation-inputs")["data"][0]
    z = numbers(heat["z"]).reshape(len(assets), len(assets))
    assert np.allclose(z, correlation(package(at).cov).to_numpy())

    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    shrunk = package(at, "ledoit_wolf")
    _, rows = table_rows(at, "covariance")
    for asset, cells in rows.items():
        expected = [printed_covariance(v) for v in shrunk.cov.loc[asset, assets]]
        assert [t for t, _ in cells] == expected
    _, average = table_rows(at, "average")  # the same with either estimator
    assert {a: c[0][0] for a, c in average.items()} == {
        a: printed_percent(shrunk.mu[a]) for a in assets
    }
    heat = chart(at, "correlation-inputs")["data"][0]
    after = numbers(heat["z"]).reshape(len(assets), len(assets))
    assert np.allclose(after, correlation(shrunk.cov).to_numpy())
    assert not np.allclose(after, z)
    text = unescape(inputs_markup(at))
    assert labels.COVARIANCE_SOURCE["ledoit_wolf"] in text
    assert labels.CORRELATION_SOURCE["ledoit_wolf"] in text
    assert labels.COVARIANCE_SOURCE["sample"] not in text


def test_the_heatmap_is_the_risk_tabs_chart():
    at = run_app()

    ours, risk = chart(at, "correlation-inputs"), chart(at, "correlation")
    assert ours == risk  # same chart, same figures, the same choice of estimator
    figure = json.dumps(ours)
    assert set(re.findall(r"#[0-9A-Fa-f]{6}\b", figure)) <= PALETTE


def test_the_heatmap_figures_are_left_out_at_phone_width():
    css = STYLE_FILE.read_text(encoding="utf-8")
    phone = css.index("@media (max-width: 640px) {")
    rule = re.search(
        r"\.st-key-po-chart-inputs-correlation g\.heatmap-label \{\s*display: none;", css
    )
    assert rule and rule.start() > phone


# Other selections.


def test_one_asset_shows_its_inputs(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL"]).run()

    assert not at.exception
    _, average = table_rows(at, "average")
    heads, cov = table_rows(at, "covariance")
    assert list(average) == ["AAPL"] and heads == ["Asset", "AAPL"]
    assert len(cov["AAPL"]) == 1 and "po-cov-diagonal" in cov["AAPL"][0][1]
    heat = chart(at, "correlation-inputs")["data"][0]
    assert np.allclose(numbers(heat["z"]), [1.0])
