"""AppTest smoke tests for app/Home.py, offline.

Yahoo is replaced by functions that fail and record what was asked. The example on a quick
period opens on its saved prices by design, with no price request at all; any other selection
asks Yahoo, which fails, so the data layer falls back to the saved snapshot of the example
portfolio, and the risk-free rate to its saved value, as they do when Yahoo is down.
"""

import dataclasses
import re
import sys
from datetime import date, timedelta
from html import escape, unescape
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import streamlit as st
import yfinance
from streamlit.testing.v1 import AppTest

import optimizer.data
import optimizer.metrics
import optimizer.narrative
from optimizer.data import DEFAULT_PRESET, Note, get_prices
from optimizer.estimators import TRADING_DAYS, annualization_note, build_inputs, daily_returns
from optimizer.methods import METHODS, MaxSharpe, OptimizationError
from optimizer.metrics import historical_var_cvar, run_all
from optimizer.narrative import format_percent, format_sharpe, one_sentence_answer

HOME = Path(__file__).parent.parent / "app" / "Home.py"
METHOD_NAMES = [
    "Equal weight",
    "Minimum variance",
    "Maximum Sharpe",
    "Risk parity",
    "Inverse volatility",
]


NETWORK_CALLS = []  # (function, first argument) of every Yahoo call the app attempted


def offline_call(name):
    def offline(*args, **kwargs):
        NETWORK_CALLS.append((name, args[0] if args else None))
        raise ConnectionError("no network in tests")

    return offline


APP_MODULES = {"cache", "components", "charts", "labels"}


def forget_app_modules():
    # The app's own modules hold references to the optimizer package they were imported with;
    # drop them so each test imports them against the package currently in sys.modules.
    for name in [m for m in sys.modules if m.split(".")[0] in APP_MODULES]:
        del sys.modules[name]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(yfinance, "download", offline_call("download"))
    monkeypatch.setattr(yfinance, "Ticker", offline_call("Ticker"))
    NETWORK_CALLS.clear()
    forget_app_modules()
    st.cache_data.clear()
    yield
    forget_app_modules()
    st.cache_data.clear()


def run_app() -> AppTest:
    return AppTest.from_file(str(HOME), default_timeout=60).run()


def page_text(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def latest_prices(at: AppTest) -> AppTest:
    """Press "Use the latest prices": the example then asks Yahoo like any selection."""
    return at.button(key="latest_button").click().run()


# The saved prices' own last date, read from the whole file whatever today's date is.
SAVED = optimizer.data.load_snapshot(pd.Timestamp.min, pd.Timestamp.max).index[-1].date()


def example_prices(years: int = 5) -> pd.DataFrame:
    """The example's saved window computed by the package's own path: the last `years` years
    up to the saved data's last date (Yahoo fails in these tests, so this is the snapshot)."""
    start = (pd.Timestamp(SAVED) - pd.DateOffset(years=years)).date()
    return get_prices(DEFAULT_PRESET, start, SAVED).prices


ROW_LABELS = [
    "Average return",
    "Volatility",
    "Sharpe",
    "Largest weight",
    "Effective N",
    "1-day VaR (95%)",
    "1-day CVaR (95%)",
]


def table_markup(at: AppTest) -> str:
    found = [m.value for m in at.markdown if 'class="po-table"' in m.value]
    assert len(found) <= 1
    return found[0] if found else ""


def method_columns(at: AppTest) -> list[dict]:
    """One entry per method column of the comparison table, in page order:
    {"name": ..., "cells": {row label: (text, highlighted)}}. Empty when there is no table."""
    markup = table_markup(at)
    if not markup:
        return []
    names = re.findall(
        r'<th scope="col" class="po-method--\w+"><span class="po-dot"></span>([^<]+)</th>', markup
    )
    columns = [{"name": n, "cells": {}} for n in names]
    for head, cells in re.findall(r'<tr><th scope="row">(.*?)</th>(<td.*?)</tr>', markup):
        label = head.rsplit("</span>", 1)[-1]  # the name after the info control
        tds = re.findall(r"<td([^>]*)>([^<]*)</td>", cells)
        assert len(tds) == len(columns)
        for column, (attrs, text) in zip(columns, tds, strict=True):
            column["cells"][unescape(label)] = (text, "po-hl" in attrs)
    return columns


def stat(card: dict, label: str) -> str:
    return card["cells"][label][0]


def test_home_runs_without_installed_package(monkeypatch):
    # Hide the editable install so only the sys.path insert in Home.py can find the package.
    monkeypatch.setattr(
        sys, "path", [p for p in sys.path if not p.replace("\\", "/").endswith("/src")]
    )
    loaded = [m for m in sys.modules if m == "optimizer" or m.startswith("optimizer.")]
    for name in loaded:
        monkeypatch.delitem(sys.modules, name)

    try:
        at = run_app()
    finally:
        # Modules first imported by this run would otherwise outlive the test and point
        # other tests at a second copy of the package.
        for name in [m for m in sys.modules if m.split(".")[0] == "optimizer"]:
            if name not in loaded:
                del sys.modules[name]

    assert not at.exception
    assert len(method_columns(at)) == 5


def test_path_insert_is_idempotent():
    at = run_app()
    before = list(sys.path)
    at.run()
    assert sys.path == before


def test_the_example_shows_five_method_columns_from_its_saved_prices():
    at = run_app()

    assert not at.exception
    found = method_columns(at)
    assert len(found) == 5
    assert [c["name"] for c in found] == METHOD_NAMES
    for card in found:
        assert list(card["cells"]) == ROW_LABELS
        assert all(text != "–" for text, _ in card["cells"].values())
    text = page_text(at)
    saved_to = f"to <strong>{SAVED.day} {SAVED:%b %Y}</strong> · the example's saved prices"
    assert saved_to in text
    assert "Yahoo Finance was unavailable" not in text  # by design, not an outage
    assert "po-notice" not in text  # no note at all on the example's first view
    assert NETWORK_CALLS == []  # no yfinance.download and no yfinance.Ticker, of any kind
    assert "#placeholder" not in text  # the answer and the footer link are real
    assert (
        'href="https://www.linkedin.com/in/joseluiscruzbalderas/" target="_blank" rel="noopener"'
        in text
    )
    assert "Expected return" not in text
    assert "not investment advice" in text  # footer
    assert "accepts no responsibility" in text
    assert at.multiselect(key="assets").value[:2] == ["AAPL", "MSFT"]


def test_changing_a_control_recomputes():
    at = run_app()
    before = method_columns(at)

    at.slider(key="max_weight").set_value(12).run()

    assert not at.exception
    after = method_columns(at)
    assert len(after) == 5
    assert after != before


def test_covariance_option_recomputes():
    at = run_app()
    before = method_columns(at)

    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    assert method_columns(at) != before


def test_infeasible_cap_shows_the_warning_and_no_table():
    at = run_app()

    at.slider(key="max_weight").set_value(5).run()

    assert not at.exception
    assert method_columns(at) == []
    text = page_text(at)
    assert "cannot be met with 10 assets" in text
    assert "lowest cap that works is 10%" in text


def exact_dates(at: AppTest, days_back: int) -> AppTest:
    """Exact dates: the `days_back` days up to the saved prices' own last date. Nothing here
    goes by today's date, so the saved file's age (a late monthly refresh) cannot change how
    many prices a test gets."""
    at.checkbox(key="exact_dates").check().run()
    at.date_input(key="end").set_value(SAVED)
    return at.date_input(key="start").set_value(SAVED - timedelta(days=days_back)).run()


def test_start_after_end_is_explained():
    at = exact_dates(run_app(), 0)

    assert not at.exception
    assert method_columns(at) == []
    assert "The start date must be before the end date." in page_text(at)


def test_too_short_period_shows_the_input_error():
    at = exact_dates(run_app(), 30)

    assert not at.exception
    assert method_columns(at) == []
    assert "Choose a longer period." in page_text(at)


def test_period_under_a_year_shows_the_short_period_note():
    at = exact_dates(run_app(), 240)

    assert not at.exception
    assert len(method_columns(at)) == 5
    assert "Short period" in page_text(at)


def test_unknown_ticker_only_shows_the_empty_state():
    at = run_app()

    at.multiselect(key="assets").set_value(["NOTATICKER"]).run()

    assert not at.exception
    assert method_columns(at) == []
    text = page_text(at)
    assert "None of these tickers could be used" in text
    assert "NOTATICKER removed" in text


def test_no_ticker_shows_the_empty_state():
    at = run_app()

    at.multiselect(key="assets").set_value([]).run()

    assert not at.exception
    assert method_columns(at) == []
    text = page_text(at)
    assert "Pick at least one asset" in text
    # Owner's wording (V3, 3 Dec): true at every width, also before the panel is opened on a phone
    assert "Type a ticker in the asset panel, or use the ready-made example." in text
    assert "could be used" not in text


def test_the_empty_state_brings_the_example_back_in_one_tap():
    # H25: the button is in the message, in the main area, so it works with the panel closed.
    at = run_app()
    at.multiselect(key="assets").set_value([]).run()

    button = at.main.button(key="example_button")
    assert button.label == "Use the ready-made example"
    button.click().run()

    assert not at.exception
    assert at.multiselect(key="assets").value == list(DEFAULT_PRESET)
    assert len(method_columns(at)) == 5 and "Pick at least one asset" not in page_text(at)
    assert [b for b in at.main.button if b.key == "example_button"] == []
    assert dict(at.query_params) == {}


def test_the_example_button_sits_inside_the_empty_state_card():
    css = STYLE_FILE.read_text(encoding="utf-8")
    assert ".st-key-po-empty-assets" in css


def test_quick_period_changes_the_dates():
    at = run_app()
    five_years = [m.value for m in at.markdown if "po-meta" in m.value]

    at.button_group[0].set_value("3 years").run()

    assert not at.exception
    three_years = [m.value for m in at.markdown if "po-meta" in m.value]
    assert three_years and three_years != five_years
    assert at.button_group[0].value == "3 years"


def test_risk_free_rate_changes_the_sharpe():
    at = run_app()
    before = stat(method_columns(at)[0], "Sharpe")

    at.slider(key="rf").set_value(8.0).run()

    assert not at.exception
    after = stat(method_columns(at)[0], "Sharpe")
    assert after != before
    assert float(after) < float(before)


def test_a_failed_method_shows_its_reason_and_the_others_their_numbers(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason <b>not bold</b>.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()

    assert not at.exception
    found = method_columns(at)
    assert len(found) == 5
    assert all(cell == ("–", False) for cell in found[2]["cells"].values())
    for card in found[:2] + found[3:]:
        assert all(text != "–" for text, _ in card["cells"].values())
    text = page_text(at)
    assert "Test reason &lt;b&gt;not bold&lt;/b&gt;." in text
    assert "<b>not bold</b>" not in text


def test_a_typed_entry_with_html_is_refused_and_never_shown():
    at = run_app()

    at.multiselect(key="assets").set_value(["<img src=x onerror=alert(1)>"]).run()

    assert not at.exception
    # Typed entries are split on spaces, as an address's are: three entries. The middle one
    # has the form of a ticker (like ES=F) and goes on to the data layer; the two with markup
    # are left out and never shown, escaped or not.
    assert at.multiselect(key="assets").value == ["SRC=X"]
    assert "<img" not in str(NETWORK_CALLS).lower() and "alert" not in str(NETWORK_CALLS).lower()
    text = page_text(at)
    assert "None of these tickers could be used" in text and "SRC=X removed" in text
    assert "2 entries were left out because they do not look like ticker symbols" in text
    for part in ["<img", "&lt;img", "onerror", "alert(1)"]:
        assert part not in text.lower(), part


def test_all_rejected_tickers_show_the_empty_state_and_their_notes(monkeypatch):
    class PesoQuote:  # what yfinance reports for a ticker quoted in Mexican pesos
        def __init__(self, ticker):
            self.fast_info = {"currency": "MXN", "quoteType": "EQUITY"}

    monkeypatch.setattr(yfinance, "Ticker", PesoQuote)
    at = run_app()

    at.multiselect(key="assets").set_value(["WALMEX.MX"]).run()

    assert not at.exception
    assert method_columns(at) == []
    text = page_text(at)
    assert "None of these tickers could be used" in text
    assert "WALMEX.MX" in text


def notice_with(at: AppTest, text: str) -> list[str]:
    return [m.value for m in at.markdown if "po-notice" in m.value and text in m.value]


@pytest.mark.parametrize(
    ("kind", "style"),
    [("info", "po-notice--info"), ("warning", "po-notice--alert"), ("other", "po-notice--alert")],
)
def test_a_note_is_shown_by_its_kind_whatever_its_text(monkeypatch, kind, style):
    real = optimizer.data.get_prices
    texts = ["Any wording at all.", "1 date left out because of anything."]

    def with_notes(*args, **kwargs):
        data = real(*args, **kwargs)
        data.notes = [Note(kind, t) for t in texts]
        return data

    monkeypatch.setattr(optimizer.data, "get_prices", with_notes)
    at = latest_prices(run_app())

    assert not at.exception
    assert len(method_columns(at)) == 5
    for text in texts:
        shown = notice_with(at, text)
        assert len(shown) == 1 and style in shown[0]


def test_a_failed_download_is_not_kept_once_yahoo_is_back(monkeypatch):
    real = optimizer.data.get_prices
    yahoo_up = False

    def flaky(*args, **kwargs):
        data = real(*args, **kwargs)  # the snapshot, as Yahoo is replaced in these tests
        if yahoo_up:
            data.source = "yahoo"
        return data

    monkeypatch.setattr(optimizer.data, "get_prices", flaky)
    at = latest_prices(run_app())
    assert "saved data (Yahoo Finance was unavailable)" in page_text(at)

    yahoo_up = True
    sys.modules["cache"].recent_prices.clear()  # what the two-minute expiry does
    at.run()

    assert not at.exception
    text = page_text(at)
    assert "saved data (Yahoo Finance was unavailable)" not in text
    assert "· Yahoo Finance</p>" in text


def test_the_answer_on_screen_is_the_packages_sentence():
    at = run_app()

    inputs = build_inputs(example_prices(), at.slider(key="rf").value / 100, 1.0)
    run = run_all(inputs)
    if sys.modules["cache"].ANSWER_FOLLOWS_SELECTION:
        sentence = one_sentence_answer(run, inputs, selected=[m.key for m in METHODS])
    else:
        sentence = one_sentence_answer(run, inputs)
    shown = [m.value for m in at.markdown if "po-answer__text" in m.value]
    assert len(shown) == 1
    assert '<span class="po-answer__label">What this period shows</span>' in shown[0]
    assert f'<p class="po-answer__text">{escape(sentence)}</p>' in shown[0]


def test_the_answer_follows_the_selection_once_the_package_supports_it():
    at = run_app()
    at.checkbox(key="pick-max_sharpe").uncheck().run()

    inputs = build_inputs(example_prices(), at.slider(key="rf").value / 100, 1.0)
    run = run_all(inputs)
    selected = ["equal_weight", "min_variance", "risk_parity", "inverse_volatility"]
    if sys.modules["cache"].ANSWER_FOLLOWS_SELECTION:
        sentence = one_sentence_answer(run, inputs, selected=selected)
    else:
        sentence = one_sentence_answer(run, inputs)
    shown = [m.value for m in at.markdown if "po-answer__text" in m.value]
    assert f'<p class="po-answer__text">{escape(sentence)}</p>' in shown[0]


EDUCATIONAL = (
    "Educational tool. Not investment advice. Past performance does not guarantee future results."
)


def educational_before(at: AppTest, marker: str) -> bool:
    """The educational line is shown, and before the first element containing `marker`."""
    values = [m.value for m in at.markdown]
    edu = [i for i, v in enumerate(values) if EDUCATIONAL in v and "po-edu" in v]
    later = [i for i, v in enumerate(values) if marker in v]
    return len(edu) == 1 and (not later or edu[0] < later[0])


def test_the_educational_line_comes_before_the_answer_and_the_table():
    at = run_app()

    assert educational_before(at, "po-answer")
    values = [m.value for m in at.markdown]
    assert values.index(next(v for v in values if "po-meta" in v)) < values.index(
        next(v for v in values if "po-edu" in v)
    )


def test_a_closed_block_under_the_answer_says_where_to_start_and_what_each_method_takes():
    # H10. Its words are the plan's (docs/PLAN.md 9.3); the list is facts about inputs, in the
    # plan's order, each method with its color dot; nothing in it ranks the methods.
    at = run_app()
    labels = sys.modules["labels"]

    found = [e for e in at.expander if e.label == "New to this? Start here"]
    assert len(found) == 1 and labels.START_TITLE == found[0].label
    block = found[0]
    assert block.proto.expanded is False  # closed on load: the answer is the first thing read
    paragraphs = [m.value for m in block.markdown]
    assert paragraphs[0].startswith("Putting all your money in one stock")
    assert paragraphs[0].endswith("over the period you choose.")
    assert paragraphs[2] == (
        "The more a method takes from the history, the more its result depends on the future "
        "looking like the past."
    )
    assert paragraphs[3].startswith("How to read this page. Each of the five methods follows")
    assert paragraphs[3].endswith("the data behind them and the methodology.")
    assert paragraphs[4] == "The page address keeps your selection, so you can share it."
    heading_and_list = paragraphs[1]
    assert '<div class="po-start__heading" role="heading" aria-level="3">' in heading_and_list
    assert "What each method takes from the history</div>" in heading_and_list
    lines = [
        unescape(re.sub(r"<[^>]+>", "", li))
        for li in re.findall(r"<li[^>]*>(.*?)</li>", heading_and_list)
    ]
    assert lines == [
        "Equal weight: nothing. Every asset gets the same share.",
        "Inverse volatility: how much each asset moves on its own.",
        "Risk parity: how much each asset moves and how they move together, to give each one the "
        "same share of the risk.",
        "Minimum variance: the same information, to find the calmest mix.",
        "Maximum Sharpe: all of that, plus each asset's average return.",
    ]
    colors = re.findall(r'<li class="po-method--([a-z_]+)"><span class="po-dot">', heading_and_list)
    assert colors == list(labels.START_TAKES_LINES)
    # Never a claim about trust, bets or a ranking.
    everything = " ".join(paragraphs).lower()
    for word in ["trust", "bet", "best", "worst", "winner", "backtest"]:
        assert not re.search(rf"\b{word}\b", everything), word
    # In place: after the answer sentence, before the comparison table.
    values = [m.value for m in at.markdown]
    answer = next(i for i, v in enumerate(values) if "po-answer__text" in v)
    first = next(i for i, v in enumerate(values) if v == paragraphs[0])
    table = next(i for i, v in enumerate(values) if "po-table" in v and i > answer)
    assert answer < first < table


@pytest.mark.parametrize(
    ("assets", "cap"),
    [(None, 5), ([], None), (["NOTATICKER"], None)],
)
def test_the_educational_line_shows_without_results(assets, cap):
    at = run_app()
    if assets is not None:
        at.multiselect(key="assets").set_value(assets).run()
    if cap is not None:
        at.slider(key="max_weight").set_value(cap).run()

    assert not at.exception
    assert method_columns(at) == []
    assert educational_before(at, "po-notice") or educational_before(at, "po-empty")


def test_the_cap_defaults_to_100_percent_for_ten_assets():
    at = run_app()

    assert at.slider(key="max_weight").value == 100
    assert len(method_columns(at)) == 5


@pytest.mark.parametrize("assets", [["AAPL", "MSFT"], ["AAPL", "MSFT", "KO"]])
def test_a_small_selection_gets_a_feasible_default_cap(assets):
    at = run_app()

    at.multiselect(key="assets").set_value(assets).run()

    assert not at.exception
    assert at.slider(key="max_weight").value == 100
    assert len(method_columns(at)) == 5
    assert "cannot be met" not in page_text(at) + "".join(m.value for m in at.sidebar.markdown)


def test_a_cap_the_visitor_chose_is_kept():
    at = run_app()
    at.slider(key="max_weight").set_value(60).run()

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO"]).run()
    assert at.slider(key="max_weight").value == 60
    assert len(method_columns(at)) == 5

    at.slider(key="max_weight").set_value(20).run()
    assert "cannot be met with 3 assets" in page_text(at)  # the visitor's value, not reset


def two_decimal_percent(value: float) -> str:
    """Two decimals, never "-0.00%" (the same rule as the package's format_percent)."""
    text = f"{value:.2%}"
    return text[1:] if text.startswith("-") and not text.strip("-0.%") else text


def two_decimals(value: float) -> str:
    text = f"{value:.2f}"
    return text[1:] if text.startswith("-") and not text.strip("-0.") else text


FORMATS = {
    "Average return": ("expected_return", format_percent, "higher"),
    "Volatility": ("volatility", format_percent, "lower"),
    "Sharpe": ("sharpe", two_decimals, "higher"),
    "Effective N": ("effective_n", "{:.1f}".format, "higher"),
    "Largest weight": ("max_weight", format_percent, "lower"),
    "1-day VaR (95%)": ("var", two_decimal_percent, "lower"),
    "1-day CVaR (95%)": ("cvar", two_decimal_percent, "lower"),
}


def package_values(
    at: AppTest, cap: float, prices: pd.DataFrame | None = None, asset_types=None
) -> dict[str, dict[str, float]]:
    """{method name: {row label: unrounded value}} computed with the package directly; the
    example's saved window unless other prices are given."""
    prices = example_prices() if prices is None else prices
    inputs = build_inputs(prices, at.slider(key="rf").value / 100, cap, asset_types=asset_types)
    returns = daily_returns(prices)
    names = {m.key: m.name for m in METHODS}
    values = {}
    for r in run_all(inputs).results:
        var, cvar = historical_var_cvar(returns, r.weights, level=0.95)
        fields = {**vars(r), "var": var, "cvar": cvar}
        values[names[r.key]] = {label: fields[f] for label, (f, _, _) in FORMATS.items()}
    return values


def expected_highlight(values: dict[str, dict[str, float]], label: str) -> set[str]:
    _, fmt, better = FORMATS[label]
    if better is None:
        return set()
    row = {name: v[label] for name, v in values.items()}
    best = (max if better == "higher" else min)(row.values())
    return {name for name, v in row.items() if fmt(v) == fmt(best)}


def check_table(at: AppTest, values: dict[str, dict[str, float]]) -> None:
    columns = method_columns(at)
    assert [c["name"] for c in columns] == list(values)
    for label, (_, fmt, _) in FORMATS.items():
        for column in columns:
            assert column["cells"][label][0] == fmt(values[column["name"]][label])
        marked = {c["name"] for c in columns if c["cells"][label][1]}
        assert marked == expected_highlight(values, label), label


def test_every_cell_and_highlight_matches_the_package():
    at = run_app()

    values = package_values(at, 1.0)
    check_table(at, values)
    assert any(c["cells"]["Effective N"][1] for c in method_columns(at))  # highest is best (N24)
    # Directions on this data: a highlight in every directional row, and not all in one column.
    marked = {
        label: {c["name"] for c in method_columns(at) if c["cells"][label][1]} for label in FORMATS
    }
    assert all(marked[label] for label in FORMATS if FORMATS[label][2])
    assert "Maximum Sharpe" in marked["Sharpe"]
    assert "Equal weight" in marked["Largest weight"]


def test_equal_values_are_all_highlighted():
    at = run_app()

    at.slider(key="max_weight").set_value(10).run()  # 1/N for ten assets: all five are 1/N

    values = package_values(at, 0.10)
    check_table(at, values)
    for label, (_, _, better) in FORMATS.items():
        marked = [c["cells"][label][1] for c in method_columns(at)]
        assert all(marked) if better else not any(marked)


def test_unticking_a_method_removes_its_column_and_recomputes_the_highlights():
    at = run_app()

    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    values = package_values(at, 1.0)
    del values["Maximum Sharpe"]
    check_table(at, values)
    assert "Maximum Sharpe" not in [c["name"] for c in method_columns(at)]


def test_the_last_method_cannot_be_unticked():
    at = run_app()
    for key in ["equal_weight", "min_variance", "max_sharpe", "risk_parity"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    assert [c["name"] for c in method_columns(at)] == ["Inverse volatility"]
    assert at.checkbox(key="pick-inverse_volatility").disabled
    assert not at.checkbox(key="pick-risk_parity").disabled
    assert "At least one method stays on." in [c.value for c in at.caption]


STYLE_FILE = Path(__file__).parent.parent / "app" / "assets" / "style.css"


def injected_style(at: AppTest) -> str:
    styles = [e.proto.body for e in at.get("html") if e.proto.body.startswith("<style>")]
    assert len(styles) == 1
    return styles[0]


def test_the_stylesheet_has_nothing_a_sanitizer_could_read_as_markup():
    # st.html runs DOMPurify in the browser (SAFE_FOR_XML is on by default): a style element
    # whose text matches <[/\w!] is removed whole, and the page loses every custom style.
    at = run_app()

    body = injected_style(at)
    assert body.startswith("<style>") and body.endswith("</style>")
    inner = body[len("<style>") : -len("</style>")]
    assert "<" not in inner  # not in a rule, a value or a comment
    assert "<" not in STYLE_FILE.read_text(encoding="utf-8")


def test_the_style_element_is_exactly_the_stylesheet():
    at = run_app()

    stylesheet = sys.modules["components.page"].stylesheet()
    assert injected_style(at) == f"<style>{stylesheet}</style>"
    assert stylesheet.startswith(STYLE_FILE.read_text(encoding="utf-8"))
    for color in ["#6B6878", "#3A8DF2", "#820AD1", "#0BA376", "#BE8610"]:
        assert color in stylesheet


def markup_classes(at: AppTest) -> set[str]:
    found = set()
    for element in list(at.markdown) + list(at.sidebar.markdown):
        for attr in re.findall(r'class="([^"]*)"', element.value):
            found |= {c for c in attr.split() if c.startswith("po-")}
    return found


def test_every_class_in_the_markup_has_a_rule_and_every_rule_is_used(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason.")

    seen = set()
    at = run_app()  # header, data line, educational line, answer, table, notes, footer
    seen |= markup_classes(at)
    for layer in LAYERS:  # the chart's layers: their legend marks and the target's cards
        at.checkbox(key=f"layer-{layer}").check().run()
    seen |= markup_classes(at)
    few = ["min_variance", "max_sharpe", "risk_parity", "inverse_volatility"]
    for key in few:  # one method: the swipe hint's mark for a table too narrow to overflow
        at.checkbox(key=f"pick-{key}").uncheck().run()
    seen |= markup_classes(at)
    for key in few:
        at.checkbox(key=f"pick-{key}").check().run()
    at.slider(key="max_weight").set_value(10).run()  # a frontier of one point: the ring
    seen |= markup_classes(at)
    at.slider(key="max_weight").set_value(5).run()  # alerts with a detail line, in both places
    seen |= markup_classes(at)
    at.multiselect(key="assets").set_value([]).run()  # empty state
    seen |= markup_classes(at)
    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()  # a failed method: dash cells and a failure note
    seen |= markup_classes(at)
    at = exact_dates(at, 240)  # the quiet info notice
    seen |= markup_classes(at)
    sys.modules["labels"].METHODOLOGY_URL = "#methodology"  # the "Learn more" links
    at.run()
    seen |= markup_classes(at)

    stylesheet = sys.modules["components.page"].stylesheet()
    styled = set(re.findall(r"\.(po-[\w-]+)", stylesheet))
    assert seen - styled == set(), "classes in the markup with no rule"
    assert styled - seen == set(), "rules for classes the markup never uses"


DEFINITIONS = {
    "Average return": "The historical average of the daily returns over the period, "
    "annualized, not a forecast.",
    "Volatility": "How much the value swings in a year; lower is calmer.",
    "Sharpe": "What it earned above cash for each unit of swings (volatility) it went through; "
    "higher is better.",
    "Largest weight": "The share of money in the biggest single holding.",
    "Effective N": "How many equal-sized holdings the mix is worth; higher means more spread out.",
    "1-day VaR (95%)": "On 1 day in 20, the loss was at least this much.",
    "1-day CVaR (95%)": "On the worst 1 day in 20, the loss averaged this much.",
}
METHOD_LINES = {
    "equal_weight": "Equal weight: the same share in every asset.",
    "min_variance": "Minimum variance: the mix with the lowest past volatility.",
    "max_sharpe": "Maximum Sharpe: the mix that earned the most above cash for each unit of swings "
    "(volatility) it went through.",
    "risk_parity": "Risk parity: each asset adds the same amount of risk.",
    "inverse_volatility": "Inverse volatility: calmer assets get more, in proportion to one over "
    "their volatility.",
}
HIGHLIGHT_NOTE = "Highlighted: the strongest value in each row among the methods shown."
# The layer checkboxes beside the frontier chart (Comparison tab), each with an info control
# like a method's: {layer: the control's name}. tests/test_app_tabs.py holds their wording.
LAYERS = {
    "cloud": "Random portfolios",
    "line": "Capital market line",
    "single": "Single assets",
    "target": "Choose a volatility",
}
# The Risk tab's info controls (tests/test_app_risk.py holds their wording): one beside each
# block's heading and one before each row of the concentration block, which repeats two of the
# comparison table's metrics with top 3.
RISK_CONTROLS = [
    "Concentration",
    "Effective N",
    "Largest weight",
    "Top 3 weight",
    "Risk contribution",
    "Correlation",
]
# The Data tab's info controls (tests/test_app_data.py holds their wording): one beside each
# block's heading and one for each column of the statistics table, in the row above it.
DATA_CONTROLS = [
    "Statistics for each asset",
    "Average return",
    "Volatility (sample)",
    "Worst day",
    "Best day",
    "Coefficient of variation",
    "Sharpe",
    "Daily prices and returns",
]
# The Inputs and Returns tabs' info controls (tests/test_app_inputs.py and test_app_returns.py):
# one beside each block's heading, and one for each row of the Returns summary.
INPUTS_CONTROLS = ["Average return of each asset", "Covariance matrix (annualized)"]
RETURNS_CONTROLS = [
    "Growth of 1 USD",
    "Log scale",  # the chart's checkbox, its info control beside it (merge E)
    "Over the whole period",
    "Ending value of 1 USD",
    "Growth per year (compound)",
    "Maximum drawdown",
    "Recovery time of the deepest fall in trading days",
]


def one_sentence(text: str) -> bool:
    return (
        "\n" not in text
        and "—" not in text  # no em dash
        and text.endswith(".")
        and text.count(". ") == 0
        and "?" not in text
        and "!" not in text
    )


def test_every_metric_row_has_an_info_control_with_its_definition():
    at = run_app()
    markup = table_markup(at)

    rows = re.findall(r'<tr><th scope="row">(.*?)</th><td', markup)
    assert len(rows) == len(DEFINITIONS)
    for head, (label, definition) in zip(rows, DEFINITIONS.items(), strict=True):
        button = re.search(r'<button type="button" class="po-info__button" ([^>]*)>', head)
        assert button, label
        assert f'aria-label="About {escape(label)}"' in button.group(1)
        tip_id = re.search(r'aria-describedby="([^"]+)"', button.group(1)).group(1)
        tip = re.search(
            rf'<span class="po-info__tip" role="tooltip" id="{tip_id}">(.*?)</span>', head
        )
        assert tip and LEARN_MORE.sub("", tip.group(1)) == escape(definition)
        assert one_sentence(definition)
    assert "What do these numbers mean?" not in [e.label for e in at.expander]


# The "Learn more" link a definition ends with (tests/test_app_methodology.py checks where it
# goes); stripped here to compare the definition itself.
LEARN_MORE = re.compile(r' <a class="po-learn" [^>]*>Learn more</a>')


def method_info(at: AppTest, name: str) -> list[str]:
    return [m.value for m in at.markdown if f'aria-label="About {escape(name)}"' in m.value]


def test_every_method_has_its_own_info_control_outside_the_checkbox():
    at = run_app()

    names = {m.key: m.name for m in METHODS}
    for key, line in METHOD_LINES.items():
        box = at.checkbox(key=f"pick-{key}")
        # Nothing interactive inside the checkbox's label: the label is the plain name and
        # Streamlit's help icon (which sits inside the label and toggled the box) is not used.
        assert box.label == names[key]
        assert not box.help
        found = method_info(at, names[key])
        assert len(found) == 1  # its own markdown element, a sibling of the checkbox
        info = found[0]
        assert info.startswith('<span class="po-info">')
        tip_id = re.search(r'aria-describedby="([^"]+)"', info).group(1)
        assert f'<span class="po-info__tip" role="tooltip" id="{tip_id}">{escape(line)}</span>' in (
            LEARN_MORE.sub("", info)
        )
        assert one_sentence(line)
    ids = re.findall(r'id="(po-def-[^"]+)"', page_text(at))
    # Each control has two ids: its definition and its open state.
    controls = (
        len(DEFINITIONS)
        + len(METHOD_LINES)
        + len(LAYERS)
        + len(RISK_CONTROLS)
        + len(DATA_CONTROLS)
        + len(INPUTS_CONTROLS)
        + len(RETURNS_CONTROLS)
    )
    assert len(ids) == len(set(ids)) == 2 * controls
    # The layer checkboxes follow the same rule: a plain label, the info control beside it.
    for layer, name in LAYERS.items():
        box = at.checkbox(key=f"layer-{layer}")
        assert box.label == name and not box.help
        assert len(method_info(at, name)) == 1
        assert method_info(at, name)[0].startswith('<span class="po-info">')


def test_the_method_info_controls_do_not_change_the_selection():
    at = run_app()
    before = [at.checkbox(key=f"pick-{k}").value for k in METHOD_LINES]

    at.run()  # all a test can drive here: the controls carry no state and no callback
    at.run()

    assert [at.checkbox(key=f"pick-{k}").value for k in METHOD_LINES] == before == [True] * 5
    assert len(method_columns(at)) == 5


def test_the_highlight_note_is_exact_and_links_to_how_the_metrics_are_built():
    at = run_app()

    assert (
        f'<p class="po-table-note">{HIGHLIGHT_NOTE} <a class="po-learn" '
        'href="?tab=methodology#the-metrics" target="_self">Learn more</a></p>'
    ) in table_markup(at)


def test_under_the_table_a_quiet_line_says_where_the_rest_of_the_page_is():
    at = run_app()
    markup = table_markup(at)

    line = "More below: weights, risk, inputs, data, returns and the methodology."
    assert sys.modules["labels"].MORE_BELOW == line
    assert markup.endswith(f'<p class="po-more-below">{line}</p>')  # after the table and its notes
    assert [t.label for t in at.tabs][:6] == [
        "Comparison",
        "Weights",
        "Risk",
        "Inputs",
        "Data",
        "Returns",
    ]
    # Quiet and left-aligned at every width (the stylesheet's rule).
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    rule = re.search(r"p\.po-more-below \{(.*?)\}", css, flags=re.S).group(1)
    assert "color: #6B6878;" in rule and "text-align: left;" in rule


def test_a_table_with_a_column_for_each_method_has_a_scroll_hint_at_any_width():
    at = run_app()
    swipe = "Swipe the table to see the other methods."
    scroll = "Scroll the table sideways to see the other methods."

    assert sys.modules["labels"].SWIPE_HINT == swipe
    assert sys.modules["labels"].SCROLL_HINT == scroll
    hint = (
        f'<p class="po-swipe"><span class="po-swipe__wide">{scroll}</span>'
        f'<span class="po-swipe__narrow">{swipe}</span></p>'
    )
    assert hint in table_markup(at)
    # The stylesheet shows it only while the frame can scroll, at any width (T04): the
    # animation sits in a support query, not a width query. "Swipe" up to 640 px, "Scroll" above.
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    assert re.search(r"p\.po-swipe \{\s*display: none;", css)
    assert "timeline-scope: --po-table;" in css
    start = css.index("@supports (animation-timeline: scroll()) {" + chr(10) + "  [data-testid")
    support = css[start:]
    support = support[: support.index(chr(10) + "}" + chr(10))]
    assert "p.po-swipe" in support and "animation-timeline: --po-table;" in support
    assert "@media" not in support
    phone = css[css.index(".po-swipe__narrow") :]
    assert re.search(
        r"@media \(max-width: 640px\) \{\s*\.po-swipe__wide \{\s*display: none;", phone
    )


def test_the_statistics_and_the_covariance_tables_have_a_scroll_hint_for_columns():
    """F01, F02 (fifth review): the two wide tables whose columns are not methods get the same
    hint, worded for columns, right after their frame, in the block that holds the frame (the
    hint's timeline is scoped to that block). The average-return table, one column, has none."""
    at = run_app()
    labels = sys.modules["labels"]
    swipe = "Swipe the table to see the other columns."
    scroll = "Scroll the table sideways to see the other columns."
    assert labels.SWIPE_HINT_COLUMNS == swipe and labels.SCROLL_HINT_COLUMNS == scroll
    hint = (
        f'<p class="po-swipe"><span class="po-swipe__wide">{scroll}</span>'
        f'<span class="po-swipe__narrow">{swipe}</span></p>'
    )
    tab_names = [t.label for t in at.tabs]
    blocks = {
        name: [m.value for m in at.tabs[tab_names.index(name)].markdown]
        for name in ("Inputs", "Data")
    }
    (stats,) = [v for v in blocks["Data"] if "po-table po-table--data" in v]
    assert stats.count(hint) == 1 and f"</table></div>{hint}" in stats
    (covariance,) = [v for v in blocks["Inputs"] if "po-table--covariance" in v]
    assert covariance.count(hint) == 1 and f"</table></div>{hint}" in covariance
    (average,) = [v for v in blocks["Inputs"] if "po-table--average" in v]
    assert "po-swipe" not in average
    # Every block that holds a hint holds one table frame: one timeline per block.
    for value in blocks["Inputs"] + blocks["Data"]:
        if "po-swipe" in value:
            assert value.count('class="po-table-wrap"') == 1


def test_every_definition_and_the_note_link_to_the_methodology_tab():
    at = run_app()

    markup = table_markup(at)
    tips = re.findall(r'<span class="po-info__tip"[^>]*>(.*?)</span></span>', markup)
    assert len(tips) == len(DEFINITIONS)
    assert all('<a class="po-learn" href="?tab=methodology#' in tip for tip in tips)
    note = re.search(r'<p class="po-table-note">(.*?)</p>', markup).group(1)
    assert note.startswith(HIGHLIGHT_NOTE) and "Learn more" in note
    names = {m.key: m.name for m in METHODS}
    for key in METHOD_LINES:
        assert '<a class="po-learn" href="?tab=methodology#' in method_info(at, names[key])[0]


def test_the_links_stay_off_while_the_methodology_address_is_unset():
    at = run_app()
    sys.modules["labels"].METHODOLOGY_URL = None

    at.run()

    assert "Learn more" not in page_text(at)
    assert f'<p class="po-table-note">{HIGHLIGHT_NOTE}</p>' in table_markup(at)


INFO_CONTROL = re.compile(
    r'<span class="po-info(?: po-info--up)?">'
    r'<button type="button" class="po-info__button" popovertarget="(?P<state>[^"]+)" '
    r'aria-label="About (?P<name>[^"]+)" aria-describedby="(?P<tip>[^"]+)">'
    r'<span aria-hidden="true">i</span></button>'
    r'<span class="po-info__open" id="(?P<state_id>[^"]+)" popover="auto"></span>'
    r'<span class="po-info__tip" role="tooltip" id="(?P<tip_id>[^"]+)">'
)


def test_every_info_control_opens_and_closes_through_a_native_popover():
    # Enter, Space, a click or a tap toggle the popover the button targets; Escape and a click
    # elsewhere close it. All of that is the browser's, so what a test can hold is the markup.
    at = run_app()

    controls = [m.groupdict() for m in INFO_CONTROL.finditer(page_text(at))]
    names = [m.name for m in METHODS] + list(DEFINITIONS) + list(LAYERS.values())
    names += RISK_CONTROLS + DATA_CONTROLS + INPUTS_CONTROLS + RETURNS_CONTROLS
    assert sorted(unescape(c["name"]) for c in controls) == sorted(names)
    for c in controls:
        assert c["state"] == c["state_id"] != c["tip"] == c["tip_id"]
    # Every popover is targeted by exactly one button, and nothing else on the page is one.
    assert page_text(at).count("popover=") == page_text(at).count("popovertarget=") == len(names)
    # No script has a part in it: the page's only one lands a link on its heading
    # (tests/test_app_links.py holds that it is the file app/assets/anchor.js and nothing else).
    plain = [e.proto.body for e in at.get("html") if not e.proto.unsafe_allow_javascript]
    assert "<script" not in page_text(at) + "".join(plain)


def test_the_bubble_shows_on_hover_or_while_its_popover_is_open_and_never_on_focus_alone():
    css = STYLE_FILE.read_text(encoding="utf-8")
    rules = {
        selector.strip(): body
        for selector, body in re.findall(
            r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        )
    }
    # (The panel's collapse button, shown below 1024 px by merge G's N09, is not a bubble.)
    shows = {
        s
        for s, body in rules.items()
        if "visibility: visible" in body and "stSidebarCollapseButton" not in s
    }
    assert shows == {
        ".po-info:hover .po-info__tip",
        ".po-info:has(.po-info__open:popover-open):focus-within .po-info__tip,\n"
        ".po-info:has(.po-info__open:popover-open):hover .po-info__tip",
        ".po-info:focus-within .po-info__tip",  # inside the fallback below
    }
    assert "@supports not selector(:popover-open) {\n  .po-info:focus-within .po-info__tip {" in css
    # The state element has no box, and its display stays the browser's (hidden while closed).
    state = rules[".po-info__open"]
    assert "display" not in state
    for declaration in ["width: 0", "height: 0", "opacity: 0", "pointer-events: none", "border: 0"]:
        assert declaration in state


@pytest.mark.parametrize("years", [3, 5, 10])
def test_the_saved_example_is_the_packages_own_window_with_no_network(years):
    run_app()  # loads the app's modules

    data = sys.modules["cache"].saved_example(tuple(DEFAULT_PRESET), years)
    assert NETWORK_CALLS == []

    # Values, dates and columns equal the package's own path over the same window; only the
    # index's time unit may differ, which no calculation reads.
    pd.testing.assert_frame_equal(data.prices, example_prices(years), check_index_type=False)
    assert data.end == SAVED and data.notes == [] and data.dropped == []


@pytest.mark.parametrize("label", ["3 years", "10 years"])
def test_every_quick_period_of_the_example_opens_on_saved_prices(label):
    at = run_app()
    at.button_group[0].set_value(label).run()

    assert not at.exception
    assert len(method_columns(at)) == 5
    assert "the example's saved prices" in page_text(at)
    assert NETWORK_CALLS == []


def test_the_cap_rate_and_estimator_recompute_from_the_saved_prices():
    at = run_app()
    before = method_columns(at)

    at.slider(key="max_weight").set_value(20).run()
    at.slider(key="rf").set_value(2.0).run()
    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    assert method_columns(at) != before and len(method_columns(at)) == 5
    assert "the example's saved prices" in page_text(at)
    assert NETWORK_CALLS == []


@pytest.mark.parametrize(
    "change",
    [
        lambda at: latest_prices(at),
        lambda at: exact_dates(at, 400),
        lambda at: at.multiselect(key="assets").set_value(DEFAULT_PRESET[:9]).run(),
    ],
    ids=["latest prices", "exact dates", "another selection"],
)
def test_anything_but_the_example_on_a_quick_period_asks_yahoo(change):
    at = change(run_app())

    assert not at.exception
    assert len(method_columns(at)) == 5
    text = page_text(at)
    assert "the example's saved prices" not in text
    assert "saved data (Yahoo Finance was unavailable)" in text  # Yahoo fails in these tests
    assert ("Ticker", DEFAULT_PRESET[0]) in NETWORK_CALLS  # the currency lookup ran
    assert not [b for b in at.button if b.key == "latest_button"]


def test_the_latest_prices_stay_for_the_visit():
    at = latest_prices(run_app())
    at.button_group[0].set_value("3 years").run()

    assert "the example's saved prices" not in page_text(at)
    assert "saved data (Yahoo Finance was unavailable)" in page_text(at)


def test_the_header_says_assets():
    at = run_app()

    assert (
        '<p class="po-lead">Pick a few assets and compare five ways to split money between '
        "them, side by side, on the same history.</p>"
    ) in page_text(at)


@pytest.mark.parametrize(
    ("n_assets", "on_slider", "exact"), [(10, 10, "10%"), (7, 15, "14.29%"), (3, 34, "33.34%")]
)
def test_the_sidebar_states_the_lowest_cap_in_one_short_line(n_assets, on_slider, exact):
    at = run_app()
    if n_assets != len(DEFAULT_PRESET):
        at.multiselect(key="assets").set_value(DEFAULT_PRESET[:n_assets]).run()
    at.slider(key="max_weight").set_value(5).run()

    assert not at.exception
    sidebar = "".join(m.value for m in at.sidebar.markdown)
    assert f"Too low: the minimum here is {on_slider}%." in sidebar
    assert "cannot be met" not in sidebar  # the full message is in the main area only
    assert f"cannot be met with {n_assets} assets" in page_text(at)
    assert f"The lowest cap that works is {exact}" in page_text(at)  # the package's words


def test_the_toolbar_is_minimal():
    import tomllib

    config = tomllib.loads((HOME.parent.parent / ".streamlit" / "config.toml").read_text())
    assert config["client"]["toolbarMode"] == "minimal"
    assert config["client"]["showErrorDetails"] == "none"
    assert config["server"]["fileWatcherType"] == "none"


@pytest.mark.parametrize(
    ("n_assets", "expected"), [(2, 50), (3, 34), (6, 17), (7, 15), (10, 10), (30, 5)]
)
def test_the_lowest_cap_on_the_slider(n_assets, expected):
    run_app()  # loads the app's modules
    sidebar = sys.modules["components.sidebar"]
    from optimizer.constraints import check_cap

    lowest = sidebar.lowest_cap_on_slider(1 / n_assets)

    assert lowest == expected
    assert (lowest - sidebar.CAP_MIN) % sidebar.CAP_STEP == 0  # a value the slider can take
    assert check_cap(n_assets, lowest / 100).feasible
    if lowest > sidebar.CAP_MIN:  # one step lower would be rejected
        assert not check_cap(n_assets, (lowest - sidebar.CAP_STEP) / 100).feasible


@pytest.mark.parametrize("value", [0.1, 0.2, 0.05, 1 / 5, 3 * 0.1, 0.07, 0.29, 0.57])
def test_an_exact_cap_is_not_pushed_up_a_step_by_floating_point(value):
    run_app()
    sidebar = sys.modules["components.sidebar"]

    assert sidebar.lowest_cap_on_slider(value) == round(value * 100)


def test_the_default_rate_is_the_saved_one_for_every_selection():
    at = run_app()
    rate = optimizer.data.saved_risk_free()
    caption = (
        f"Default: 3-month US Treasury bill yield, {rate.rate:.2%} on "
        f"{rate.as_of.day} {rate.as_of:%b %Y} (saved value)."
    )
    assert caption in [c.value for c in at.sidebar.caption]
    assert at.slider(key="rf").value == round(rate.rate * 100, 2)

    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()

    assert caption in [c.value for c in at.sidebar.caption]
    assert ("download", "^IRX") not in NETWORK_CALLS  # never asked for the rate


# The selection is page-wide state (review findings A1 and A4).


def ticked(at: AppTest) -> list[str]:
    return [m.key for m in METHODS if at.checkbox(key=f"pick-{m.key}").value]


def column_names(at: AppTest) -> list[str]:
    return [c["name"] for c in method_columns(at)]


WITHOUT_EQUAL_WEIGHT = METHOD_NAMES[1:]


@pytest.mark.parametrize(
    ("leave", "back"),
    [
        (
            lambda at: at.slider(key="max_weight").set_value(5).run(),
            lambda at: at.slider(key="max_weight").set_value(30).run(),
        ),
        (
            lambda at: at.multiselect(key="assets").set_value([]).run(),
            lambda at: at.multiselect(key="assets").set_value(DEFAULT_PRESET).run(),
        ),
        (
            lambda at: exact_dates(at, 0),
            lambda at: at.checkbox(key="exact_dates").uncheck().run(),
        ),
        (
            lambda at: exact_dates(at, 30),  # too little history: an input error
            lambda at: at.checkbox(key="exact_dates").uncheck().run(),
        ),
    ],
    ids=["cap warning", "empty selection", "wrong dates", "input error"],
)
def test_the_method_selection_survives_a_state_without_results(leave, back):
    at = run_app()
    at.checkbox(key="pick-equal_weight").uncheck().run()

    at = leave(at)
    assert method_columns(at) == []  # the selector was not drawn in this run
    at = back(at)

    assert not at.exception
    assert column_names(at) == WITHOUT_EQUAL_WEIGHT
    assert ticked(at) == [m.key for m in METHODS][1:]


def test_two_boxes_unticked_in_one_run_leave_one_method_on():
    at = run_app()
    for key in ["equal_weight", "min_variance", "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    at.checkbox(key="pick-risk_parity").uncheck()
    at.checkbox(key="pick-inverse_volatility").uncheck()
    at.run()  # both changes arrive in the same rerun

    assert not at.exception
    assert len(ticked(at)) == 1
    assert column_names(at) == [m.name for m in METHODS if m.key == ticked(at)[0]]
    assert "No method is selected." not in page_text(at)
    assert "At least one method stays on." in [c.value for c in at.caption]


def test_an_empty_selection_arriving_in_state_goes_back_to_all_five():
    at = run_app()
    at.checkbox(key="pick-max_sharpe").uncheck().run()

    at.session_state["po-methods"] = []
    at.run()

    assert not at.exception
    assert column_names(at) == METHOD_NAMES
    assert ticked(at) == [m.key for m in METHODS]
    assert "No method is selected." not in page_text(at)


# The frame of the page: the educational line and the footer in every state (A6 and the
# owner's footer sentence).

# The owner's approved disclaimer of 2 Dec: "Educational content. Not investment advice, and it
# does not consider your particular situation. Any securities named are used only to
# illustrate the method." The footer's opening holds each idea, the last two in his words.
FOOTER_OPENING = (
    "<p>For education only. This is not investment advice or a recommendation to buy or sell "
    "any security, and it does not consider your particular situation. Any securities named "
    "are used only to illustrate the method. The author accepts no responsibility"
)
FOOTER_SENTENCE = (
    "Figures ignore fees, taxes and trading costs, include only assets that still trade today "
    "(survivorship bias), and rest on simplified model assumptions described in the "
    "{link}methodology</a>."
)


def github_url() -> str:
    """The repository's address, from the app's one constant for the GitHub user (asked after
    the app has run, which is when its modules are loaded)."""
    labels = sys.modules["labels"]
    return f"https://github.com/{labels.GITHUB_USER}/{labels.GITHUB_REPO}"


def methodology_on_github() -> str:
    return f"{github_url()}/blob/main/docs/methodology.md"


# The footer's last line (H22): the owner's site and the repository, both in a new browser tab.
MADE_BY = (
    '<p>Made by <a href="https://www.linkedin.com/in/joseluiscruzbalderas/" target="_blank" '
    'rel="noopener">Luis Cruz</a>, CFA. Source code and tests on <a href="{github}" '
    'target="_blank" rel="noopener">GitHub</a>.</p>'
)


def footer(at: AppTest) -> str:
    found = [m.value for m in at.markdown if "po-footer" in m.value]
    assert len(found) == 1
    return found[0]


def check_frame(at: AppTest) -> None:
    """The educational line, then the footer with every disclosure, as the last markdown."""
    assert educational_before(at, "po-footer")
    assert "po-footer" in at.main.markdown[-1].value
    text = footer(at)
    if len(at.tabs):
        # The link opens the Methodology tab at Limitations in this browser tab; the selection
        # it carries with it depends on the state (tests/test_app_links.py).
        found = re.search(r'described in the <a href="(\?[^"]*tab=methodology#limitations)"', text)
        assert found is not None
        link = f'<a href="{found.group(1)}" target="_self">'
    else:
        # No tabs in this run, so no Methodology tab to open: the public document, which holds
        # the full disclosures, in a new browser tab.
        link = f'<a href="{methodology_on_github()}" target="_blank" rel="noopener">'
    sentence = FOOTER_SENTENCE.format(link=link)
    assert sentence in text
    assert text.endswith(MADE_BY.format(github=github_url()) + "</div>")
    assert text.startswith('<div class="po-footer">' + FOOTER_OPENING)
    # After the earlier disclosures, before the data source.
    assert text.index("guarantee future results.") < text.index(sentence)
    assert text.index(sentence) < text.index("Prices from Yahoo Finance")


@pytest.mark.parametrize(
    "state",
    [
        lambda at: at,
        lambda at: at.slider(key="max_weight").set_value(5).run(),
        lambda at: at.multiselect(key="assets").set_value([]).run(),
        lambda at: exact_dates(at, 0),
        lambda at: exact_dates(at, 30),
        lambda at: at.multiselect(key="assets").set_value(["NOTATICKER"]).run(),
    ],
    ids=["results", "cap warning", "empty selection", "wrong dates", "input error", "unusable"],
)
def test_the_educational_line_and_the_footer_show_in_every_state(state):
    at = state(run_app())

    assert not at.exception
    check_frame(at)


def test_the_educational_line_shows_when_the_dates_are_wrong():
    at = exact_dates(run_app(), 0)

    assert method_columns(at) == []
    assert "The start date must be before the end date." in page_text(at)
    assert educational_before(at, "po-notice")


def test_the_frame_stays_after_an_unexpected_error(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("an unexpected failure")

    monkeypatch.setattr(optimizer.metrics, "historical_var_cvar", broken)
    at = run_app()

    assert len(at.exception) == 1  # Streamlit's own error box, redacted
    assert "original error message is redacted" in at.exception[0].message
    assert "an unexpected failure" not in at.exception[0].message + page_text(at)
    assert method_columns(at) == []
    check_frame(at)


def test_the_footer_link_opens_the_methodology_tab_at_limitations():
    at = run_app()
    labels = sys.modules["labels"]

    assert labels.METHODOLOGY_URL == "?tab=methodology"  # the "Learn more" links' address too
    links = sys.modules["components.address"].methodology_links({})  # the example
    assert links[labels.FOOTER_SECTION] == "?tab=methodology#limitations"
    assert labels.METHODOLOGY_GITHUB_URL == methodology_on_github()
    assert labels.GITHUB_URL == github_url()  # one constant for the user, both addresses on it
    assert footer(at).count("<a ") == 3
    # The methodology in this browser tab; the owner's site and the repository, which leave the
    # app, in a new one each.
    assert footer(at).count('target="_self"') == 1
    assert footer(at).count('target="_blank" rel="noopener"') == 2


# Escaping of text that reaches markup.


def test_the_sentence_is_escaped(monkeypatch):
    def with_markup(run, inputs, selected=None, prices=None):
        return "Over this period, <b>BOLD</b> & more."

    monkeypatch.setattr(optimizer.narrative, "one_sentence_answer", with_markup)
    at = run_app()

    shown = [m.value for m in at.markdown if "po-answer__text" in m.value]
    escaped = "Over this period, &lt;b&gt;BOLD&lt;/b&gt; &amp; more."
    assert f'<p class="po-answer__text">{escaped}</p>' in shown[0]


def test_a_definition_is_escaped():
    at = run_app()
    labels = sys.modules["labels"]
    labels.METRICS["sharpe"] = dataclasses.replace(
        labels.METRICS["sharpe"], definition="Return <i>above</i> & beyond."
    )

    at.run()

    markup = table_markup(at)
    assert "Return &lt;i&gt;above&lt;/i&gt; &amp; beyond." in markup
    assert "<i>above</i>" not in markup


def test_the_empty_state_and_a_one_line_notice_are_escaped(monkeypatch):
    at = run_app()
    page = sys.modules["components.page"]

    def with_markup(back_to_example):
        page.empty_state("<b>Title</b>", "<i>Text</i>")
        page.notice("<b>Notice</b>", "<i>One line</i>", detail="<u>Detail</u>")

    monkeypatch.setattr(page, "no_assets", with_markup)
    at.multiselect(key="assets").set_value([]).run()

    text = page_text(at)
    for tag, word in [("b", "Title"), ("i", "Text"), ("b", "Notice"), ("i", "One line")]:
        assert f"&lt;{tag}&gt;{word}&lt;/{tag}&gt;" in text
        assert f"<{tag}>{word}" not in text
    assert "&lt;u&gt;Detail&lt;/u&gt;" in text


# Numbers as text (A5): one rule for every figure, and never a negative zero.


def test_one_decimal_percentages_print_exactly_as_the_sentence_does():
    run_app()
    labels = sys.modules["labels"]
    values = [-0.0004, -0.00049999, -0.0005, -0.00051, 0.0, -0.0, 0.0125, 0.12345, 0.9999]
    values += [i / 7919 - 0.5 for i in range(7919)]

    for value in values:
        assert labels.percent(value) == format_percent(value), value


def test_a_sharpe_ratio_prints_exactly_as_the_package_formats_it():
    # The sentence decides ties on format_sharpe's strings; the table and the charts print
    # with labels.METRICS["sharpe"].show. One precision, the package's.
    run_app()
    sharpe = sys.modules["labels"].METRICS["sharpe"]
    values = [-0.004, -0.005, -0.0050001, -0.006, 0.0, -0.0, 0.125, 0.995, 1.005, 1.2549, 2.0]
    values += [i / 7919 * 6 - 3 for i in range(7919)]

    assert sharpe.decimals == optimizer.narrative.SHARPE_DECIMALS
    for value in values:
        assert sharpe.show(value) == format_sharpe(value), value


def test_no_figure_reads_as_a_negative_zero():
    run_app()

    for metric in sys.modules["labels"].METRICS.values():
        for value in [-1e-9, -0.00004, -0.0004, -0.004]:
            assert not re.fullmatch(r"-[0.]+%?", metric.show(value)), (metric.label, value)
    sharpe = sys.modules["labels"].METRICS["sharpe"]
    assert sharpe.show(-0.004) == "0.00" and sharpe.show(-0.006) == "-0.01"


def test_the_rate_caption_uses_the_same_rule():
    run_app()
    labels = sys.modules["labels"]

    assert labels.percent(0.0415, 2) == "4.15%"
    assert labels.percent(-0.00001, 2) == "0.00%"


# Copy (A8, A9).


def test_the_period_help_does_not_promise_the_latest_close():
    at = run_app()

    help_text = at.button_group[0].help
    assert "latest close" not in help_text
    assert help_text == (
        "How much price history to learn from, up to the most recent prices the app has; the "
        "exact dates are shown above the results. Tick exact dates to compare two different "
        "periods."
    )


# Styling that only a browser shows; what a test can hold is the stylesheet (A3, A9).


def test_narrow_text_aligns_left_by_its_own_width_not_the_screens():
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)

    containers = re.search(r"([^{}]+)\{\s*container-type: inline-size;\s*\}", css).group(1)
    assert {s.strip() for s in containers.split(",")} == {
        ".po-notice",
        ".po-method-notes",
        ".po-footer",
    }
    query = re.search(r"@container \(max-width: 23em\) \{(.*?)\}\s*\}", css, flags=re.S).group(1)
    for paragraph in [".po-notice p", "p.po-method-note", ".po-footer p"]:
        assert paragraph in query
    assert "text-align: left;" in query and "hyphens: manual;" in query


def test_the_answer_sentence_is_left_aligned_at_every_width():
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)

    rule = re.search(
        re.escape(".stMainBlockContainer .po-answer p.po-answer__text") + r" \{(.*?)\}", css, re.S
    ).group(1)
    assert "text-align: left;" in rule and "hyphens: manual;" in rule
    assert "justify" not in rule


def test_body_paragraphs_are_justified_on_desktop_only():
    css = re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)
    body = '.stMainBlockContainer [data-testid="stMarkdownContainer"] p'

    # Desktop default, outside any media query: justified with hyphenation.
    outside = re.sub(r"@media[^{]*\{.*?\n\}", "", css, flags=re.S)
    default = re.search(re.escape(body) + r" \{(.*?)\}", outside, flags=re.S).group(1)
    assert "text-align: justify;" in default and "hyphens: auto;" in default

    # Phone: below 640px the same paragraphs align left, whatever their block's width.
    start = css.rindex("@media (max-width: 640px) {", 0, css.rindex(body + " {"))
    phone = re.match(r"@media \(max-width: 640px\) \{(.*?)\n\}\n", css[start:], flags=re.S).group(1)
    rule = re.search(re.escape(body) + r" \{(.*?)\}", phone, flags=re.S).group(1)
    assert "text-align: left;" in rule and "hyphens: manual;" in rule
    assert "justify" not in phone

    # The phone rule comes after every justifying rule, so it wins at equal specificity.
    assert css.index(default) < css.index(rule)
    assert css.rindex("text-align: justify;") < css.index(rule)


def fake_yahoo(monkeypatch) -> None:
    """Yahoo replaced offline: a fixed random walk for every ticker (stocks on weekdays only,
    "-USD" crypto every day), and quote lookups that say crypto for "-USD", else a US stock."""

    def download(tickers, start, end, **kwargs):
        tickers = [tickers] if isinstance(tickers, str) else list(tickers)
        days = pd.date_range(start, pd.Timestamp(end) - pd.Timedelta(days=1), freq="D")
        rng = np.random.default_rng(7)
        close = {}
        for i, ticker in enumerate(tickers):
            steps = rng.normal(0.0003 * (i + 1), 0.02 + 0.005 * i, len(days))
            walk = pd.Series(100 * np.exp(np.cumsum(steps)), index=days)
            if not ticker.endswith("-USD"):
                walk[days.day_of_week >= 5] = np.nan
            close[ticker] = walk
        return pd.concat({"Close": pd.DataFrame(close)}, axis=1)

    class Quote:
        def __init__(self, ticker):
            kind = "CRYPTOCURRENCY" if ticker.endswith("-USD") else "EQUITY"
            self.fast_info = {"currency": "USD", "quoteType": kind}

    monkeypatch.setattr(yfinance, "download", download)
    monkeypatch.setattr(yfinance, "Ticker", Quote)


def annualization_caption(at: AppTest) -> str:
    found = [c.value for c in at.sidebar.caption if c.value.startswith("Returns are daily")]
    assert len(found) == 1
    return found[0]


@pytest.mark.parametrize(
    ("tickers", "periods"), [(["BTC-USD", "ETH-USD"], 365), (["AAPL", "BTC-USD"], 252)]
)
def test_the_annualization_follows_the_asset_types(monkeypatch, tickers, periods):
    fake_yahoo(monkeypatch)
    at = run_app()

    at.multiselect(key="assets").set_value(tickers).run()

    assert not at.exception
    sidebar = sys.modules["components.sidebar"]
    today = date.today()
    data = get_prices(tickers, sidebar.years_back(today, 5), today)  # the app's own window
    assert data.source == "yahoo"
    cap = at.slider(key="max_weight").value / 100
    inputs = build_inputs(
        data.prices, at.slider(key="rf").value / 100, cap, asset_types=data.asset_types
    )
    assert inputs.periods_per_year == periods
    assert annualization_caption(at) == annualization_note(inputs.periods_per_year)
    assert f"annualized with {periods} " in annualization_caption(at)
    check_table(at, package_values(at, cap, data.prices, data.asset_types))


def test_the_example_stays_at_252_with_unchanged_figures():
    at = run_app()

    assert annualization_caption(at) == annualization_note(252)
    data = optimizer.data.saved_prices(DEFAULT_PRESET, 5)
    rf = at.slider(key="rf").value / 100
    typed = build_inputs(data.prices, rf, 1.0, asset_types=data.asset_types)
    assert typed.periods_per_year == 252
    untyped = build_inputs(data.prices, rf, 1.0)
    pd.testing.assert_series_equal(typed.mu, untyped.mu)
    check_table(at, package_values(at, 1.0))


def test_the_caption_has_no_typed_figure_without_prices():
    at = run_app()
    at.multiselect(key="assets").set_value([]).run()

    assert annualization_caption(at) == annualization_note(TRADING_DAYS)
    source = (HOME.parent / "components" / "sidebar.py").read_text(encoding="utf-8")
    assert "252" not in source and "365" not in source


def test_the_heading_anchors_are_hidden():
    css = STYLE_FILE.read_text(encoding="utf-8")

    assert (
        '.po-header [data-testid="stHeaderActionElements"],\n'
        '.po-empty [data-testid="stHeaderActionElements"] {\n  display: none;\n}'
    ) in css


# The asset types are part of everything cached (review T1) and of the sentence's inputs (T4).


def test_the_cached_results_and_answer_hold_the_asset_types_in_their_keys():
    run_app()  # loads the app's modules
    cache = sys.modules["cache"]
    prices = example_prices()[["AAPL", "MSFT", "KO"]]
    selected = [m.key for m in METHODS]
    got = {}
    # Same prices, rate, cap and estimator; only the types change (365 days against 252). A
    # key without the types would hand the first answer back for the second call.
    for kind in ["cryptocurrency", "equity"]:
        types = dict.fromkeys(prices.columns, kind)
        key = cache.types_key(types)
        run = cache.results(prices, 0.04, 0.5, "sample", key)[0]
        sentence = cache.answer(prices, 0.04, 0.5, "sample", key, tuple(selected))

        inputs = build_inputs(prices, 0.04, 0.5, asset_types=types)
        expected = run_all(inputs)
        assert [r.key for r in run.results] == [r.key for r in expected.results] == selected
        for mine, theirs in zip(run.results, expected.results, strict=True):
            pd.testing.assert_series_equal(mine.weights, theirs.weights)
            assert mine.expected_return == pytest.approx(theirs.expected_return, rel=1e-12)
            assert mine.volatility == pytest.approx(theirs.volatility, rel=1e-12)
        assert sentence == one_sentence_answer(expected, inputs, selected=selected)
        got[kind] = (run, sentence)

    crypto, stocks = got["cryptocurrency"], got["equity"]
    assert crypto[1] != stocks[1]
    ratio = crypto[0].results[0].volatility / stocks[0].results[0].volatility
    assert ratio == pytest.approx(np.sqrt(365 / 252), rel=1e-9)


def test_the_sentence_is_built_from_inputs_that_carry_the_asset_types(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    cache = sys.modules["cache"]
    real = cache.one_sentence_answer
    seen = []

    def spy(run, inputs, **kwargs):
        seen.append(inputs)
        return real(run, inputs, **kwargs)

    monkeypatch.setattr(cache, "one_sentence_answer", spy)
    tickers = ["BTC-USD", "ETH-USD"]
    at.multiselect(key="assets").set_value(tickers).run()

    assert not at.exception
    assert len(seen) == 1 and seen[0].periods_per_year == 365
    today = date.today()
    data = get_prices(tickers, sys.modules["components.sidebar"].years_back(today, 5), today)
    assert set(data.asset_types.values()) == {"cryptocurrency"}
    expected = cache.inputs_for(
        data.prices,
        at.slider(key="rf").value / 100,
        at.slider(key="max_weight").value / 100,
        "sample",
        cache.types_key(data.asset_types),
    )
    assert expected.periods_per_year == 365
    pd.testing.assert_series_equal(seen[0].mu, expected.mu)
    pd.testing.assert_frame_equal(seen[0].cov, expected.cov)
    assert (seen[0].rf, seen[0].max_weight) == (expected.rf, expected.max_weight)


# The panel, merge F (H04, H06, H28, H32, H34, H36, H39, O1).


def css_rule(css: str, selector: str) -> str:
    """The body of the stylesheet's first rule for exactly this selector."""
    return re.search(rf"(?:^|\}}\s*){re.escape(selector)} \{{(.*?)\}}", css, re.S).group(1)


def css_text() -> str:
    return re.sub(r"/\*.*?\*/", "", STYLE_FILE.read_text(encoding="utf-8"), flags=re.S)


def test_tables_are_set_in_inter_with_tabular_figures():
    """C09: every table is a `.po-table`, set in Inter with tabular figures, and no rule for a
    table, its headers or its cells brings Space Grotesk back (titles, headings and key figures
    keep it). What the browser draws is checked there."""
    css = css_text()
    table = css_rule(css, ".po-table")
    assert "font-family: Inter, sans-serif;" in table
    assert "font-variant-numeric: tabular-nums;" in table
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    assert [sel.strip() for sel, body in rules if "po-table" in sel and "Grotesk" in body] == []
    assert any("Grotesk" in body for _, body in rules)  # the search can find one
    # Every table the app writes carries the class.
    written = "".join(
        p.read_text(encoding="utf-8")
        for p in (STYLE_FILE.parent.parent / "components").glob("*.py")
    )
    assert written.count("<table ") == written.count('<table class="po-table') == 8


def test_the_period_is_three_options_and_an_exact_dates_checkbox_below():
    at = run_app()

    assert at.button_group[0].options == ["3 years", "5 years", "10 years"]
    box = at.checkbox(key="exact_dates")
    assert box.label == "Exact dates" and box.value is False
    # N01: the help is a control beside the box, not in its label, so pressing the "?" never
    # ticks it (checked with a real click and taps in the browser).
    assert not box.help
    helps = [m.help for m in at.sidebar.markdown if m.help and "first and last day" in m.help]
    assert helps == ["Choose the first and last day yourself, for example to compare two periods."]
    assert not at.date_input  # the date pickers appear only when it is ticked

    at = box.check().run()
    assert not at.exception
    assert [d.label for d in at.date_input] == ["From", "To"]

    # While the box is ticked no quick period is shown as selected (owner, 3 Dec); the period
    # the app remembers (the address's) is still there.
    assert at.button_group[0].value is None and at.session_state["period"] == "5 years"

    at.button_group[0].set_value("10 years").run()  # a quick period leaves exact dates
    assert at.checkbox(key="exact_dates").value is False and not at.date_input
    assert at.button_group[0].value == "10 years" and at.session_state["period"] == "10 years"

    at = at.checkbox(key="exact_dates").check().run()  # ticking again clears it, keeps 10 years
    assert at.button_group[0].value is None and at.session_state["period"] == "10 years"
    at = at.checkbox(key="exact_dates").uncheck().run()
    assert at.button_group[0].value == "10 years"


def test_the_asset_box_asks_for_a_ticker_and_has_no_select_all():
    box = run_app().multiselect(key="assets").proto

    assert box.placeholder == "Type a ticker, press Enter"
    assert box.select_all == 0  # False: the menu does not offer "Select all"


def test_the_table_and_start_rules_of_merge_g():
    css = css_text()

    # N04: no right margin on the tables at phone width; the desktop margin stays.
    assert "margin: 0.25rem 2.5rem 0.75rem 0;" in css_rule(css, ".po-table-wrap")
    phone = css[css.rindex("@media (max-width: 640px)") :]
    assert re.search(r"\.po-table-wrap \{\s*margin-right: 0;", phone)
    # N05: the "Start here" box spans the column; only what is inside it keeps 50rem.
    assert ".st-key-po-start {" not in css  # the box itself has no width of its own
    inner = css_rule(css, ".st-key-po-start details > :not(summary)")
    assert "max-width: 50rem" in inner and "container-type: inline-size" in inner


def test_the_date_boxes_stop_at_the_last_day_that_can_have_prices():
    # N12 (merge G): no later day than today, or the Friday before on a weekend, so the box's
    # own "Date set outside allowed range" never comes from a day that could not have prices.
    run_app()  # loads the app's modules
    last_price_day = sys.modules["components.sidebar"].last_price_day
    assert last_price_day(date(2026, 12, 4)) == date(2026, 12, 4)  # a Friday
    assert last_price_day(date(2026, 12, 5)) == date(2026, 12, 4)  # a Saturday
    assert last_price_day(date(2026, 12, 6)) == date(2026, 12, 4)  # a Sunday
    assert last_price_day(date(2026, 12, 7)) == date(2026, 12, 7)  # a Monday

    at = run_app().checkbox(key="exact_dates").check().run()
    last = last_price_day(date.today())
    for key in ("start", "end"):
        assert at.date_input(key=key).proto.max == last.isoformat()
    assert at.date_input(key="end").value == last


def test_the_tablet_and_phone_rules_of_merge_g():
    css = css_text()
    raw = STYLE_FILE.read_text(encoding="utf-8")

    # N09: below 1024 px the panel's "<<" is visible without hover, and the header band that
    # takes real clicks keeps its position and z-index (3 Dec regression).
    tail = css[css.rindex("@media (max-width: 1023px)") :]
    assert (
        '[data-testid="stSidebarCollapseButton"] button' in tail and "visibility: visible" in tail
    )
    header = css_rule(css, '[data-testid="stSidebarHeader"]')
    assert "position: relative" in header and re.search(r"z-index: [1-9]", header)
    # N10: at phone width each method's cell fills its grid column and the box inside grows,
    # so the "i" sits at the cell's end.
    phone = raw[raw.index("The panel, merge F") :]
    phone = phone[phone.index("@media (max-width: 640px)") :]
    assert re.search(
        r'stLayoutWrapper"\]:has\(\[class\*="st-key-po-pick-"\]\) \{\s*width: 100%', phone
    )
    assert re.search(r'\[class\*="st-key-po-pick-"\] \{[^}]*width: 100%', phone)
    assert re.search(r'has\(\[data-testid="stCheckbox"\]\) \{\s*flex: 1 1 auto', phone)
    # N22: the "?" of the panel has more padding below than above (the header band covers the
    # top of it), so it reaches 24 px both ways; the "i" keeps its even padding.
    assert re.search(
        r'\[data-testid="stTooltipHoverTarget"\] button::after \{[^}]*inset: -5px -5px -8px;', phone
    )
    assert re.search(r"\.po-info__button::after \{[^}]*inset: -5px;", phone)
    # N05: from 641 px the answer card and the "Start here" box end where the tables end (2.5rem
    # in from the column's edge); phone width is left alone.
    wide = css[css.rindex("@media (min-width: 641px)") :]
    assert re.search(r"\.po-answer \{\s*margin-right: 2\.5rem;", wide)
    assert re.search(
        r'\.st-key-po-start \[data-testid="stExpander"\] \{\s*width: calc\(100% - 2\.5rem\);', wide
    )
    assert "margin: 0.25rem 2.5rem 0.75rem 0;" in css_rule(css, ".po-table-wrap")


def test_the_panel_stylesheet_rules_of_merge_f():
    css = css_text()

    # H04: the two quiet buttons carry the border of "More options".
    button = re.search(r'\[data-testid="stBaseButton-tertiary"\]\s*\{([^}]*)\}', css).group(1)
    assert "border: 1px solid #E4E1EC" in button
    # H28: the chips scroll inside the box past a maximum height.
    chips = re.search(r'\[data-testid="stMultiSelectTagsContainer"\]\s*\{([^}]*)\}', css).group(1)
    assert "max-height: 12.5rem" in chips and "overflow-y: auto" in chips
    # O1: the title is pulled up beside the collapse button.
    assert re.search(r'\[data-testid="stSidebarUserContent"\]\s*\{\s*margin-top: -', css)
    # The header band with the collapse button stays above the lifted content, or the title
    # would take the click meant for the button (found on the public app, 3 Dec).
    header = re.search(r'\[data-testid="stSidebarHeader"\]\s*\{([^}]*)\}', css).group(1)
    assert "position: relative" in header and re.search(r"z-index: [1-9]", header)
    # H32 and H34 hold at phone width only: both are inside the block's media query.
    raw = STYLE_FILE.read_text(encoding="utf-8")
    block = raw[raw.index("The panel, merge F") :]
    phone = block[block.index("@media (max-width: 640px)") :]
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in phone
    assert phone.count("inset: -5px;") == 1 and "inset: -9px -5px;" in phone
    assert '[data-testid="stCheckbox"] label::after' in phone
    assert "grid-template-columns" not in block[: block.index("@media (max-width: 640px)")]
