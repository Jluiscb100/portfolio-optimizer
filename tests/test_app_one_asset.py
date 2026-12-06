"""One asset (owner, 2 Dec): the cap does not apply.

With a single asset every method holds all of it, whatever the max weight per asset says, and
the page shows no cap warning. The slider and the page address keep the visitor's cap, so a
second asset brings it back. Above the chart, the frontier text says why there is one point.
Every tab draws with one asset.
"""

import sys

from streamlit.testing.v1 import AppTest

from test_app_address import notices, open_at
from test_app_smoke import (
    fake_yahoo,
    method_columns,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    page_text,
    run_app,
    stat,
    table_markup,
)
from test_app_tabs import NO_RESULT, tab_text, weights_markup, weights_table

CAP_TITLE = "The cap is too low for these assets"
# The owner's sentence, exactly.
ONE_ASSET_FRONTIER = "With one asset there is only one portfolio, so the chart has a single point."


def sidebar_text(at: AppTest) -> str:
    return "\n".join([m.value for m in at.sidebar.markdown] + [c.value for c in at.sidebar.caption])


def one_asset_at_30(monkeypatch) -> AppTest:
    fake_yahoo(monkeypatch)
    return open_at({"assets": "AAPL", "cap": "30"})


def test_with_one_asset_a_low_cap_shows_no_warning_and_every_method_holds_it_whole(monkeypatch):
    at = one_asset_at_30(monkeypatch)

    assert not at.exception
    assert notices(at, CAP_TITLE) == []
    assert "lowest cap that works" not in page_text(at)
    assert "Too low" not in sidebar_text(at)
    assert len(at.tabs) == 7
    names, rows = weights_table(weights_markup(at))
    assert list(rows) == ["AAPL"] and len(names) == 5
    # Maximum Sharpe may have no result on this random walk; every method that has one holds
    # the asset whole.
    cells = [text for text, _ in rows["AAPL"]]
    assert set(cells) <= {"100.0%", NO_RESULT[0]} and cells.count("100.0%") >= 4


def test_with_one_asset_the_slider_and_the_address_keep_the_visitors_cap(monkeypatch):
    at = one_asset_at_30(monkeypatch)

    assert at.slider(key="max_weight").value == 30
    assert dict(at.query_params)["cap"] == "30"
    labels = sys.modules["labels"]
    assert labels.CAP_ONE_ASSET in [c.value for c in at.sidebar.caption]
    # Every link carries it too.
    assert "cap=30" in page_text(at)


def test_a_second_asset_brings_the_cap_back(monkeypatch):
    at = one_asset_at_30(monkeypatch)
    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()

    assert not at.exception
    assert len(notices(at, CAP_TITLE)) == 1  # 30% cannot be met by two assets
    assert at.slider(key="max_weight").value == 30
    labels = sys.modules["labels"]
    assert labels.CAP_ONE_ASSET not in [c.value for c in at.sidebar.caption]

    at.slider(key="max_weight").set_value(60).run()

    assert not at.exception and notices(at, CAP_TITLE) == []
    _, rows = weights_table(weights_markup(at))
    weights = [float(text.rstrip("%")) for row in rows.values() for text, _ in row if "%" in text]
    assert weights and max(weights) <= 60.0


def test_the_one_asset_caption_shows_only_when_the_slider_is_below_100(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL"]).run()  # the slider follows: 100%

    assert not at.exception and at.slider(key="max_weight").value == 100
    labels = sys.modules["labels"]
    assert labels.CAP_ONE_ASSET not in [c.value for c in at.sidebar.caption]
    assert labels.CAP_ONE_ASSET == "With one asset the cap does not apply."


def test_with_one_asset_the_maximum_sharpe_note_is_gone_and_two_bring_it_back():
    note = "depends on historical average returns"
    at = run_app()
    assert note in table_markup(at)  # the example: ten assets

    at.multiselect(key="assets").set_value(["AAPL"]).run()
    assert not at.exception and note not in table_markup(at)

    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()
    assert not at.exception and note in table_markup(at)


def test_with_a_cap_of_1_over_n_the_maximum_sharpe_note_is_gone(monkeypatch):
    """F03 (fifth review): at a cap of exactly 1/N every method lands on the one possible
    portfolio, so the note that its weights can move a lot is not shown; one point above 1/N
    they can move again, and the note is back."""
    note = "depends on historical average returns"

    def sharpe_has_a_result(at) -> bool:
        (column,) = [c for c in method_columns(at) if c["name"] == "Maximum Sharpe"]
        return stat(column, "Sharpe") != NO_RESULT[0]

    fake_yahoo(monkeypatch)
    at = open_at({"assets": "AAPL MSFT", "cap": "50"})
    assert not at.exception and notices(at, CAP_TITLE) == []
    assert sharpe_has_a_result(at) and note not in table_markup(at)

    at.slider(key="max_weight").set_value(51).run()
    assert not at.exception and note in table_markup(at)

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "PG"]).run()
    at.slider(key="max_weight").set_value(25).run()
    assert not at.exception and notices(at, CAP_TITLE) == []
    assert sharpe_has_a_result(at) and note not in table_markup(at)


def test_with_one_asset_the_frontier_text_says_there_is_one_portfolio(monkeypatch):
    at = one_asset_at_30(monkeypatch)
    labels = sys.modules["labels"]

    assert labels.FRONTIER_ONE_ASSET == ONE_ASSET_FRONTIER
    text = tab_text(at, 0)
    assert text[0] == ONE_ASSET_FRONTIER
    assert labels.FRONTIER_SINGLE_POINT not in text
    assert labels.frontier_intro(0.30) not in text and labels.frontier_intro(1.0) not in text


def test_every_tab_draws_with_one_asset_and_each_layer_on(monkeypatch):
    fake_yahoo(monkeypatch)
    at = open_at({"assets": "AAPL", "cap": "30", "cloud": "1", "line": "1", "target": "auto"})

    assert not at.exception
    assert len(at.tabs) == 7
    for tab in at.tabs:
        assert tab.markdown or tab.get("plotly_chart"), tab.label
    for name in ["methodology", "returns", "inputs", "data", "risk", "weights"]:
        opened = open_at({"assets": "AAPL", "cap": "30", "tab": name})
        assert not opened.exception, name
        assert notices(opened, CAP_TITLE) == [], name


def comparison_cloud(at: AppTest) -> tuple[bool, bool, bool, bool]:
    """(cloud sentence shown, legend entry shown, cloud on the chart, checkbox ticked)."""
    from test_app_tabs import all_chart_notes, chart, kinds, legend

    labels = sys.modules["labels"]
    figure = chart(at, "frontier")
    return (
        labels.CLOUD_NOTE in all_chart_notes(at),
        labels.LAYER_CLOUD in legend(at, 0),
        "cloud" in kinds(figure),
        at.checkbox(key="layer-cloud").value,
    )


def test_with_one_asset_the_random_portfolios_say_nothing(monkeypatch):
    # Every mix of one asset is the asset itself: no dot shows, so no sentence or legend entry.
    fake_yahoo(monkeypatch)
    at = open_at({"assets": "AAPL", "cap": "30", "cloud": "1", "line": "1", "target": "auto"})

    assert not at.exception
    assert comparison_cloud(at) == (False, False, False, True)
    labels = sys.modules["labels"]
    assert labels.LAYER_TARGET in [c.label for c in at.checkbox]  # "Choose a volatility" stays
    assert at.checkbox(key="layer-target").value is True
    assert dict(at.query_params)["cloud"] == "1"


def test_with_two_assets_the_random_portfolios_are_unchanged(monkeypatch):
    fake_yahoo(monkeypatch)
    at = open_at({"assets": "AAPL MSFT", "cloud": "1"})

    assert not at.exception
    assert comparison_cloud(at) == (True, True, True, True)
