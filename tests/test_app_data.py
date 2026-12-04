"""AppTest tests for the Data tab (merge C), offline.

The tab's figures are read back from what the app sends to the browser (its HTML table, the two
grids and the CSV files the buttons would serve) and compared with the package's own results,
computed here independently. The example runs on its saved prices; Yahoo is replaced by a
failing stub, or by the fixed random walk of test_app_smoke.fake_yahoo.
"""

import io
import json
import re
import sys
from datetime import date
from html import unescape

import numpy as np
import pandas as pd
import pytest
import streamlit

import optimizer.estimators
from optimizer.data import get_prices
from optimizer.estimators import asset_statistics, build_inputs, daily_returns
from optimizer.narrative import SHARPE_DECIMALS
from test_app_links import heading_ids
from test_app_methodology import DOC, doc_sections, opening_index
from test_app_smoke import (
    STYLE_FILE,
    example_prices,
    fake_yahoo,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)

STATS_LABELS = [
    "Average return",
    "Volatility (sample)",
    "Worst day",
    "Best day",
    "Coefficient of variation",
    "Sharpe",
]
DATA_LINKS = {"statistics-for-each-asset", "returns-and-inputs"}


def data_tab(at):
    labels = [t.label for t in at.tabs]
    return at.tabs[labels.index("Data")]


def data_text(at) -> list[str]:
    return [m.value for m in data_tab(at).markdown]


def data_markup(at) -> str:
    return "\n".join(data_text(at))


def stats_table(at) -> tuple[list[str], dict[str, list[str]]]:
    """(column headers, {asset: [cell text, ...]}) of the statistics table, the Name column
    included (the first cell of each row)."""
    found = [v for v in data_text(at) if "po-table--data" in v]
    assert len(found) == 1
    markup = found[0]
    heads = [unescape(h) for h in re.findall(r'<th scope="col"[^>]*>([^<]*)</th>', markup)]
    rows = {}
    name = r'(?:<span class="po-asset-name">[^<]*</span>)?'
    row = rf'<tr><th scope="row">([^<]*){name}</th>(<td.*?)</tr>'
    for asset, cells in re.findall(row, markup):
        rows[unescape(asset)] = [unescape(c) for c in re.findall(r"<td[^>]*>([^<]*)</td>", cells)]
    return heads, rows


def stats_rows(at) -> tuple[list[str], dict[str, list[str]]]:
    """The same without the Name column: the figures only, as the package computes them."""
    heads, rows = stats_table(at)
    return [h for h in heads if h != "Name"], {a: cells[1:] for a, cells in rows.items()}


def package_stats(at, prices: pd.DataFrame | None = None, covariance: str = "sample"):
    """The package's statistics for the selection on screen, built on the app's own path."""
    prices = example_prices() if prices is None else prices
    rf = at.slider(key="rf").value / 100
    inputs = build_inputs(prices, rf, at.slider(key="max_weight").value / 100, covariance)
    return asset_statistics(daily_returns(prices), rf, inputs.periods_per_year), rf


def printed(key: str, value: float) -> str:
    """A statistic as the table should print it, written here independently of the app."""
    if pd.isna(value):
        return "n/a"
    decimals = {"mean": 1, "std": 1, "min": 2, "max": 2}
    if key in decimals:
        return f"{round(value, decimals[key] + 2) + 0.0:.{decimals[key]}%}"
    places = SHARPE_DECIMALS if key == "sharpe" else 2
    return f"{round(value, places) + 0.0:.{places}f}"


@pytest.fixture
def downloads(monkeypatch) -> dict[str, dict]:
    """Every download button the app draws, by its key: its label, file name, how a click
    reruns the page, and the function that builds its file (called here as a click would)."""
    seen = {}
    real = streamlit.download_button

    def record(label, data, file_name=None, mime=None, key=None, **kwargs):
        seen[key] = {"label": label, "data": data, "file_name": file_name, "mime": mime, **kwargs}
        return real(label, data, file_name=file_name, mime=mime, key=key, **kwargs)

    monkeypatch.setattr(streamlit, "download_button", record)
    return seen


def read_csv(text: str, index: str, dates: bool) -> pd.DataFrame:
    frame = pd.read_csv(io.StringIO(text), index_col=index)
    if dates:
        frame.index = pd.DatetimeIndex(frame.index).as_unit("ns")
    return frame


# The frame.


def test_the_data_tab_sits_between_risk_and_methodology_and_opens_from_its_address():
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
    assert sys.modules["labels"].TAB_DATA == "Data"
    assert sys.modules["components.tabs"].named("data") == "Data"

    opened = run_app_at(tab="data")
    assert not opened.exception and not opened.warning
    assert opening_index(opened) == 4
    assert dict(opened.query_params) == {"tab": "data"}


def run_app_at(**query):
    from test_app_methodology import run_app as run_with_query

    return run_with_query(**query)


# The statistics.


def test_the_statistics_are_the_packages_figures():
    at = run_app()
    stats, _ = package_stats(at)
    labels = sys.modules["labels"]

    heads, rows = stats_rows(at)
    assert heads == [labels.STATS_FIRST_COLUMN, *STATS_LABELS]
    assert list(rows) == list(example_prices().columns)
    for asset, cells in rows.items():
        assert cells == [printed(key, stats.loc[asset, key]) for key in stats.columns], asset
    assert list(stats.columns) == list(labels.STATS_COLUMNS)


def test_the_name_column_follows_the_ticker_and_holds_the_data_layers_names(monkeypatch):
    # H11: the example's ten tickers have a name (PriceData.names, from the saved names file,
    # no network call); a typed ticker has none and its cell stays empty, never a guess.
    at = run_app()
    labels = sys.modules["labels"]
    saved = pd.read_csv(
        STYLE_FILE.parents[2] / "data" / "snapshots" / "preset_names.csv", index_col="ticker"
    )["name"].to_dict()

    heads, rows = stats_table(at)
    assert heads == [labels.STATS_FIRST_COLUMN, labels.STATS_NAME_COLUMN, *STATS_LABELS]
    assert labels.STATS_NAME_COLUMN == "Name" and len(saved) == 10
    assert {asset: cells[0] for asset, cells in rows.items()} == saved

    fake_yahoo(monkeypatch)
    at.multiselect(key="assets").set_value(["AAPL", "NVDA"]).run()
    assert not at.exception
    _, rows = stats_table(at)
    assert {asset: cells[0] for asset, cells in rows.items()} == {"AAPL": saved["AAPL"], "NVDA": ""}


def test_the_name_is_also_under_the_ticker_for_phones():
    # N03: one markup. Above 640 px the Name column shows and the small name is hidden (the
    # Weights table shows it at every width); below
    # it the column goes and the name sits under the ticker, so only Asset stays frozen.
    at = run_app()
    markup = unescape(data_markup(at))
    assert '<th scope="row">AAPL<span class="po-asset-name">Apple Inc.</span></th>' in markup
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    assert "display: none" in css_rule(css, ".po-table--data .po-asset-name")
    start = "@media (max-width: 640px) {\n  .po-table--data thead th.po-table__name-head"
    phone = css[css.index(start) :]
    phone = phone[: phone.index("\n}\n")]
    assert "td.po-table__text" in phone and "display: none;" in phone
    assert ".po-table--data tbody th .po-asset-name" in phone and "display: block;" in phone
    assert "min-width: 4.5rem" in css_rule(css, ".po-table--data thead th")


def test_a_mean_of_zero_or_below_shows_n_a(monkeypatch):
    real = optimizer.estimators.asset_statistics
    first = example_prices().columns[0]

    def falling_first(returns, rf, periods_per_year):  # the first asset's returns turned over
        return real(returns.assign(**{first: -returns[first]}), rf, periods_per_year)

    monkeypatch.setattr(optimizer.estimators, "asset_statistics", falling_first)
    at = run_app()

    assert not at.exception
    stats = falling_first(daily_returns(example_prices()), at.slider(key="rf").value / 100, 252)
    assert stats.loc[first, "mean"] < 0 and np.isnan(stats.loc[first, "cv"])
    _, rows = stats_rows(at)
    cv = STATS_LABELS.index("Coefficient of variation")
    assert rows[first][cv] == "n/a"
    assert rows[first] == [printed(key, stats.loc[first, key]) for key in stats.columns]
    assert all(cells[cv] != "n/a" for asset, cells in rows.items() if asset != first)
    markup = [v for v in data_text(at) if "po-table--data" in v][0]
    assert '<td class="po-table__none">n/a</td>' in markup


def test_the_volatility_is_the_sample_one_and_says_so_whatever_the_estimator():
    at = run_app()
    labels = sys.modules["labels"]
    _, before = stats_rows(at)
    text = unescape(data_markup(at))
    assert "Volatility (sample)" in text
    assert f"{labels.STATS_NOTE} {labels.STATS_SAMPLE}" in text
    assert labels.STATS_LEDOIT_WOLF not in text
    # Review merge C, N1 and C2: it names the Inputs tab, which follows the estimator, and every
    # column here that rests on the sample volatility.
    assert labels.STATS_LEDOIT_WOLF == (
        "You chose Ledoit-Wolf under More options: the portfolios use it, and the Inputs tab "
        "shows it. The volatility, coefficient of variation and Sharpe columns here keep the "
        "sample figures."
    )
    assert labels.TAB_INPUTS in labels.STATS_LEDOIT_WOLF
    for key in ["std", "cv", "sharpe"]:
        assert labels.STATS_COLUMNS[key].label.split(" (")[0].lower() in (
            labels.STATS_LEDOIT_WOLF.lower()
        )
    assert "—" not in labels.STATS_LEDOIT_WOLF

    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    _, after = stats_rows(at)
    assert after == before  # every column, the volatility included, is unchanged
    stats, _ = package_stats(at, covariance="ledoit_wolf")
    sample = daily_returns(example_prices()).std(ddof=1) * np.sqrt(252)
    assert np.allclose(stats["std"], sample, rtol=0, atol=1e-15)
    text = unescape(data_markup(at))
    # Browser review of merge D, L2: the sample volatility is said once, not twice in a row.
    assert f"{labels.STATS_NOTE} {labels.STATS_LEDOIT_WOLF}" in text
    assert labels.STATS_SAMPLE not in text


def test_a_crypto_only_selection_is_annualized_over_365_days(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["BTC-USD", "ETH-USD"]).run()

    assert not at.exception
    today = date.today()
    window = sys.modules["components.sidebar"].years_back(today, 5), today  # the app's own
    data = get_prices(["BTC-USD", "ETH-USD"], *window)
    assert data.source == "yahoo"
    rf = at.slider(key="rf").value / 100
    inputs = build_inputs(data.prices, rf, 0.5, asset_types=data.asset_types)
    assert inputs.periods_per_year == 365
    stats = asset_statistics(daily_returns(data.prices), rf, 365)
    _, rows = stats_rows(at)
    assert list(rows) == ["BTC-USD", "ETH-USD"]
    for asset, cells in rows.items():
        assert cells == [printed(key, stats.loc[asset, key]) for key in stats.columns]
    grid = data_tab(at).expander[0].dataframe[0].value
    pd.testing.assert_frame_equal(grid, data.prices, check_exact=True, check_freq=False)


def test_every_column_and_block_has_a_definition_and_its_methodology_link():
    at = run_app()
    labels = sys.modules["labels"]
    markup = data_markup(at)

    hrefs = {
        unescape(h).split("#")[1] for h in re.findall(r'<a class="po-learn" href="([^"]+)"', markup)
    }
    assert hrefs == DATA_LINKS
    anchors = {labels.methodology_anchor(h) for h in doc_sections(DOC.read_text("utf-8"))}
    assert DATA_LINKS <= anchors
    for column in labels.STATS_COLUMNS.values():
        assert f'aria-label="About {column.label}"' in markup
        assert column.definition in unescape(markup)
    for title in [labels.STATS_TITLE, labels.SERIES_TITLE]:
        assert f'<div class="po-block-title" role="heading" aria-level="3">{title}</div>' in markup
    # One sentence each, no em dash.
    for text in [c.definition for c in labels.STATS_COLUMNS.values()] + [
        labels.STATS_HELP,
        labels.SERIES_HELP,
    ]:
        assert text.endswith(".") and text.count(". ") == 0 and "—" not in text


def test_nothing_in_the_tab_takes_the_id_of_a_methodology_heading():
    at = run_app()
    labels = sys.modules["labels"]
    methodology = {labels.methodology_anchor(h) for h in doc_sections(DOC.read_text("utf-8"))}
    markup = data_markup(at)

    assert "statistics-for-each-asset" in methodology  # the one the tab's title would take
    assert heading_ids(markup) == []
    ids = set(re.findall(r'\bid="([^"]+)"', markup))
    assert ids and not ids & methodology
    tab = data_tab(at)
    assert not (tab.title or tab.header or tab.subheader)
    assert not [e.label for e in tab.expander if labels.methodology_anchor(e.label) in methodology]


# The daily prices and returns.


def test_the_grids_are_the_prices_and_the_packages_returns_in_closed_blocks():
    at = run_app()
    labels = sys.modules["labels"]
    tab = data_tab(at)

    assert [e.label for e in tab.expander] == [labels.PRICES_TABLE, labels.RETURNS_TABLE]
    assert all(not e.proto.expanded for e in tab.expander)
    prices = tab.expander[0].dataframe[0].value
    returns = tab.expander[1].dataframe[0].value
    pd.testing.assert_frame_equal(prices, example_prices(), check_exact=True, check_freq=False)
    # Shown in percent (the grid's printf format "%.2f%%" does not scale): the package's
    # returns times 100, exactly.
    pd.testing.assert_frame_equal(
        returns, daily_returns(example_prices()) * 100, check_exact=True, check_freq=False
    )
    # Printf formats, which do not follow the browser's language as the named ones do.
    prices_config = json.loads(tab.expander[0].dataframe[0].proto.columns)
    returns_config = json.loads(tab.expander[1].dataframe[0].proto.columns)
    assert {returns_config[a]["type_config"]["format"] for a in prices.columns} == {"%.2f%%"}
    assert {prices_config[a]["type_config"]["format"] for a in prices.columns} == {"%.2f"}
    assert prices_config["_index"]["type_config"]["format"] == "YYYY-MM-DD"
    assert len(returns) == len(prices) - 1  # the returns start one day after the prices
    assert labels.SERIES_INTRO in unescape(data_markup(at))


# The downloads.


def test_each_csv_holds_the_packages_numbers_at_full_precision(downloads):
    at = run_app()
    stats, rf = package_stats(at)
    labels = sys.modules["labels"]
    prices = example_prices()
    start, end = f"{prices.index[0]:%Y-%m-%d}", f"{prices.index[-1]:%Y-%m-%d}"

    assert set(downloads) == {
        "po-download-statistics",
        "po-download-prices",
        "po-download-returns",
        "po-download-weights",  # the Weights tab's (N18); its own tests are in test_app_tabs
    }
    names = {key: d["file_name"] for key, d in downloads.items()}
    assert names == {
        "po-download-statistics": f"asset-statistics-{start}-to-{end}.csv",
        "po-download-prices": f"daily-prices-{start}-to-{end}.csv",
        "po-download-returns": f"daily-returns-{start}-to-{end}.csv",
        "po-download-weights": f"portfolio-weights-{start}-to-{end}.csv",
    }
    for name in names.values():
        assert re.fullmatch(r"[a-z]+(-[a-z0-9]+)*\.csv", name), name
    for d in downloads.values():
        # The file is built only on a click, and the click does not rerun the page.
        assert callable(d["data"]) and d["on_click"] == "ignore" and d["mime"] == "text/csv"

    saved = read_csv(downloads["po-download-statistics"]["data"](), labels.CSV_ASSET, False)
    expected = stats.rename(columns=labels.CSV_STATS_COLUMNS).assign(**{labels.CSV_RISK_FREE: rf})
    # The file carries the screen table's names, right after the asset (the example's ten).
    assert list(saved.columns[:1]) == [labels.CSV_NAME]
    assert saved[labels.CSV_NAME].notna().all() and saved[labels.CSV_NAME].str.len().min() > 0
    pd.testing.assert_frame_equal(
        saved.drop(columns=labels.CSV_NAME), expected.rename_axis("asset"), check_exact=True
    )

    saved = read_csv(downloads["po-download-prices"]["data"](), labels.CSV_DATE, True)
    pd.testing.assert_frame_equal(
        saved, prices.rename_axis("date"), check_exact=True, check_freq=False
    )
    saved = read_csv(downloads["po-download-returns"]["data"](), labels.CSV_DATE, True)
    pd.testing.assert_frame_equal(
        saved, daily_returns(prices).rename_axis("date"), check_exact=True, check_freq=False
    )


def test_a_missing_statistic_is_an_empty_field_in_the_file(downloads, monkeypatch):
    real = optimizer.estimators.asset_statistics
    first = example_prices().columns[0]
    monkeypatch.setattr(
        optimizer.estimators,
        "asset_statistics",
        lambda r, rf, n: real(r.assign(**{first: -r[first]}), rf, n),
    )
    run_app()

    text = downloads["po-download-statistics"]["data"]()
    row = next(line for line in text.splitlines() if line.startswith(f"{first},"))
    assert row.split(",")[6] == ""  # the coefficient of variation, after the name
    labels = sys.modules["labels"]
    assert text.splitlines()[0].split(",") == [
        labels.CSV_ASSET,
        labels.CSV_NAME,
        *labels.CSV_STATS_COLUMNS.values(),
        labels.CSV_RISK_FREE,
    ]


def test_a_download_click_does_not_rerun_the_page(downloads):
    at = run_app()
    at.radio(key="covariance").set_value("ledoit_wolf").run()
    before = (data_markup(at), dict(at.query_params), opening_index(at))

    # What the browser gets: each button is told not to rerun the page on a click, and its file
    # is served apart from the page (deferred), built when asked for.
    buttons = at.get("download_button")
    assert len(buttons) == 4  # the Weights tab's one included
    assert all(b.proto.ignore_rerun and b.proto.deferred_file_id for b in buttons)
    built = downloads["po-download-prices"]["data"]
    assert built() == built()
    assert (data_markup(at), dict(at.query_params), opening_index(at)) == before


# Wording and style.


def test_the_data_code_writes_no_sentence_of_its_own():
    source = (STYLE_FILE.parent.parent / "components" / "tab_data.py").read_text(encoding="utf-8")
    code = re.sub(r'""".*?"""', "", source, flags=re.S)  # docstrings are not on screen
    code = re.sub(r"#.*", "", code)
    literals = re.findall(r'"([^"\n]*)"', code)
    assert not [text for text in literals if text.count(" ") >= 2]


def test_the_data_wording_is_plain():
    run_app()
    labels = sys.modules["labels"]
    words = [labels.DATA_INTRO, labels.STATS_NOTE, labels.STATS_SAMPLE, labels.STATS_LEDOIT_WOLF]
    words += [labels.SERIES_INTRO]
    words += [labels.STATS_HELP, labels.SERIES_HELP, labels.STATS_KEYS]
    words += [c.definition for c in labels.STATS_COLUMNS.values()]
    every = " ".join(words)
    assert "—" not in every
    for word in ["should", "recommend", "optimal"]:
        assert word not in every.lower(), word


def test_the_data_blocks_are_styled():
    css = STYLE_FILE.read_text(encoding="utf-8")

    for selector in [".po-data-keys", ".po-data-key", ".po-table--data", ".st-key-po-downloads"]:
        assert selector in css, selector
    # The column bubbles are anchored to the row of keys, so they cannot be cut by the table's
    # scrolling frame nor leave a phone's screen.
    keys = re.search(r"\.po-data-keys \{(.*?)\}", css, re.S).group(1)
    assert "position: relative" in keys
    assert re.search(r"\.po-data-key,\s*\.po-data-keys \.po-info \{\s*position: static;", css)


def css_rule(css: str, selector: str) -> str:
    """The body of the stylesheet's first rule for exactly this selector."""
    return re.search(rf"(?:^|\}}\s*){re.escape(selector)} \{{(.*?)\}}", css, re.S).group(1)


def z_index(body: str) -> int:
    return int(re.search(r"z-index: (\d+);", body).group(1))


def test_a_heading_bubble_opens_above_the_keys_and_inside_its_heading_row():
    # Review merge C, D1 and D2: the bubble of a block's heading (Data and Risk) is anchored to
    # the whole heading row, like the keys' bubbles to theirs, so it opens from the row's left
    # edge at most the row's width (on screen at 390 px), and the row stacks above the row of
    # keys that follows it, so nothing draws over the open bubble or catches its taps.
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)

    head = css_rule(css, ".po-block-head")
    assert "position: relative" in head
    assert z_index(head) > z_index(css_rule(css, ".po-data-keys"))
    assert "position: static" in css_rule(css, ".po-block-head .po-info")
    tip = css_rule(css, ".po-block-head .po-info__tip")
    assert "left: 0" in tip and "max-width: min(24rem, 100%)" in tip


def test_the_data_tab_reads_the_periods_per_year_without_building_the_inputs():
    # Review merge C, code L1: the package's rule for the selection's types, as Home.py uses it,
    # instead of the whole inputs (with their covariance) for one number.
    source = (STYLE_FILE.parent.parent / "components" / "tab_data.py").read_text(encoding="utf-8")
    assert "inputs_for" not in source and "build_inputs" not in source
    assert "annualization_factor(dict(view.types))" in source


def test_a_price_below_one_shows_six_decimals_in_the_grid(monkeypatch):
    # Review merge C, code L2: an asset priced below 1 (here MSFT's walk divided by 1000, about
    # 0.1) prints six decimals, so it never reads 0.10 for 0.104321; the others keep two.
    import yfinance

    fake_yahoo(monkeypatch)
    walk = yfinance.download

    def cheap_msft(tickers, start, end, **kwargs):
        frame = walk(tickers, start, end, **kwargs)
        frame[("Close", "MSFT")] = frame[("Close", "MSFT")] / 1000
        return frame

    monkeypatch.setattr(yfinance, "download", cheap_msft)
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()

    assert not at.exception
    grid = data_tab(at).expander[0].dataframe[0]
    assert grid.value["MSFT"].max() < 1 <= grid.value["AAPL"].min()
    config = json.loads(grid.proto.columns)
    assert config["MSFT"]["type_config"]["format"] == "%.6f"
    assert config["AAPL"]["type_config"]["format"] == "%.2f"
    returns = json.loads(data_tab(at).expander[1].dataframe[0].proto.columns)
    assert {returns[a]["type_config"]["format"] for a in ["AAPL", "MSFT"]} == {"%.2f%%"}


def test_the_asset_header_starts_where_the_tickers_start():
    # Review merge C, L2: the comparison table's header padding (room for a dot) is not used
    # here, where the rows have no icon; the comparison table keeps its own.
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    assert "padding-left: 0.7rem" in css_rule(css, ".po-table--data thead th:first-child")
    narrow = re.search(
        r"@container \(max-width: 44rem\) \{\s*\.po-table--data thead th:first-child", css
    )
    assert narrow
    assert "padding-left: 1.6rem" in css_rule(css, ".po-table thead th")


def test_the_tab_bar_says_when_it_scrolls():
    # Review merge C, L1: a fade at each edge of the tab bar where names are hidden, driven by
    # the bar's own scroll, so it shows only while the bar can scroll; a right-edge fade at
    # phone width where scroll timelines are not known. The tabs stay Streamlit's own.
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    bar = '.st-key-po-tabs [role="tablist"]'
    timed = re.search(
        r"@supports \(animation-timeline: scroll\(\)\) \{\s*" + re.escape(bar) + r" \{(.*?)\}",
        css,
        re.S,
    )
    assert timed and "animation-timeline: scroll(self inline)" in timed.group(1)
    assert "po-tabs-edge" in timed.group(1) and "@keyframes po-tabs-edge" in css
    fallback = css[css.index("@supports not (animation-timeline: scroll())") :]
    assert bar in fallback[: fallback.index("\n}\n")]
    assert "@media (max-width: 640px)" in fallback[: fallback.index("\n}\n")]
