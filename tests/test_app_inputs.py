"""AppTest tests for the Inputs tab (merge D), offline.

The tab's figures are read back from what the app sends to the browser (its HTML tables and the
heatmap as JSON) and compared with the package's own inputs, built here independently. The
example runs on its saved prices; Yahoo is replaced by a failing stub, or by the fixed random
walk of test_app_smoke.fake_yahoo.
"""

import re
import sys
from html import unescape

from optimizer.estimators import build_inputs
from test_app_links import heading_ids
from test_app_smoke import (
    example_prices,
    fake_yahoo,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)

TABS = ["Comparison", "Weights", "Risk", "Inputs", "Data", "Returns", "Methodology"]
INPUTS_LINKS = {"returns-and-inputs"}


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
    assert len(re.findall(r'id="po-def-inputs-[a-z]+"', markup)) == 2


def test_each_learn_more_opens_its_methodology_section():
    at = run_app()

    found = re.findall(r'href="\?tab=methodology#([^"]+)"', inputs_markup(at))
    assert set(found) == INPUTS_LINKS
    assert len(found) == 2  # one per block heading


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
    text = unescape(inputs_markup(at))
    assert labels.COVARIANCE_SOURCE["ledoit_wolf"] in text
    assert labels.COVARIANCE_SOURCE["sample"] not in text


def tab_text(at, name: str) -> str:
    labels = [t.label for t in at.tabs]
    return "\n".join(m.value for m in at.tabs[labels.index(name)].markdown)


def test_the_heatmap_is_on_the_risk_tab_only_and_the_inputs_tab_links_to_it():
    at = run_app()
    labels = sys.modules["labels"]

    # One heatmap on the page, the Risk tab's, drawn from the same covariance as the methods.
    assert [p.id.rsplit("-", 1)[-1] for p in at.get("plotly_chart")].count("correlation") == 1
    assert "correlation-inputs" not in {p.id for p in at.get("plotly_chart")}
    risk = tab_text(at, "Risk")
    assert f'<div class="po-block-head" id="{labels.HEATMAP_ANCHOR}">' in risk
    assert risk.count(f'id="{labels.HEATMAP_ANCHOR}"') == 1
    # The anchor is not the Methodology's "correlation": an id must be one on the page.
    assert labels.HEATMAP_ANCHOR != labels.methodology_anchor(labels.CORRELATION_TITLE)

    # Next to the covariance table, one line with a link that opens Risk on it, in this tab.
    line = (
        f'<p class="po-table-note po-tab-pointer"><a href="?tab=risk#{labels.HEATMAP_ANCHOR}" '
        'target="_self">The correlation heatmap is on the Risk tab.</a></p>'
    )
    assert labels.INPUTS_HEATMAP_LINK == "The correlation heatmap is on the Risk tab."
    text = inputs_markup(at)
    assert text.count(line) == 1
    assert text.index("po-table--covariance") < text.index(line)
    assert labels.CORRELATION_TITLE not in unescape(text)


def test_the_heatmap_link_carries_the_selection():
    at = run_app()
    at.slider(key="rf").set_value(2.5).run()

    link = re.search(r'<a href="([^"]+)" target="_self">The correlation heatmap', inputs_markup(at))
    assert unescape(link.group(1)) == "?rf=2.5&tab=risk#correlation-heatmap"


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
