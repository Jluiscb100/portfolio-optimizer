"""AppTest smoke tests for app/Home.py, offline.

Yahoo is replaced by functions that fail, so the data layer falls back to the saved snapshot
of the example portfolio and the saved risk-free rate, as it does when Yahoo is down.
"""

import re
import sys
from datetime import date, timedelta
from html import escape, unescape
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
import yfinance
from streamlit.testing.v1 import AppTest

import optimizer.data
from optimizer.data import DEFAULT_PRESET, Note, get_prices
from optimizer.estimators import build_inputs, daily_returns
from optimizer.methods import METHODS, MaxSharpe, OptimizationError
from optimizer.metrics import historical_var_cvar, run_all
from optimizer.narrative import one_sentence_answer

HOME = Path(__file__).parent.parent / "app" / "Home.py"
METHOD_NAMES = [
    "Equal weight",
    "Minimum variance",
    "Maximum Sharpe",
    "Risk parity",
    "Inverse volatility",
]


def offline(*args, **kwargs):
    raise ConnectionError("no network in tests")


APP_MODULES = {"cache", "components", "charts", "labels"}


def forget_app_modules():
    # The app's own modules hold references to the optimizer package they were imported with;
    # drop them so each test imports them against the package currently in sys.modules.
    for name in [m for m in sys.modules if m.split(".")[0] in APP_MODULES]:
        del sys.modules[name]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(yfinance, "download", offline)
    monkeypatch.setattr(yfinance, "Ticker", offline)
    forget_app_modules()
    st.cache_data.clear()
    yield
    forget_app_modules()
    st.cache_data.clear()


def run_app() -> AppTest:
    return AppTest.from_file(str(HOME), default_timeout=60).run()


def page_text(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


ROW_LABELS = [
    "Average return",
    "Volatility",
    "Sharpe",
    "Effective N",
    "Largest weight",
    "1-day VaR (95%)",
    "1-day CVaR (95%)",
]


def table_markup(at: AppTest) -> str:
    found = [m.value for m in at.markdown if 'class="po-table"' in m.value]
    assert len(found) <= 1
    return found[0] if found else ""


def cards(at: AppTest) -> list[dict]:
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
    assert len(cards(at)) == 5


def test_path_insert_is_idempotent():
    at = run_app()
    before = list(sys.path)
    at.run()
    assert sys.path == before


def test_preset_shows_five_cards_from_the_snapshot():
    at = run_app()

    assert not at.exception
    found = cards(at)
    assert len(found) == 5
    assert [c["name"] for c in found] == METHOD_NAMES
    for card in found:
        assert list(card["cells"]) == ROW_LABELS
        assert all(text != "–" for text, _ in card["cells"].values())
    text = page_text(at)
    assert "saved data" in text  # the snapshot fallback is stated
    assert "these results come from the saved data" in text  # the package's note is shown
    assert "#placeholder" not in text  # the answer and the footer link are real
    assert 'href="https://jluiscb100.github.io/portfolio/" target="_blank" rel="noopener"' in text
    assert "Expected return" not in text
    assert "not investment advice" in text  # footer
    assert "accepts no responsibility" in text
    assert at.multiselect(key="assets").value[:2] == ["AAPL", "MSFT"]


def test_changing_a_control_recomputes():
    at = run_app()
    before = cards(at)

    at.slider(key="max_weight").set_value(12).run()

    assert not at.exception
    after = cards(at)
    assert len(after) == 5
    assert after != before


def test_covariance_option_recomputes():
    at = run_app()
    before = cards(at)

    at.radio(key="covariance").set_value("ledoit_wolf").run()

    assert not at.exception
    assert cards(at) != before


def test_infeasible_cap_shows_the_warning_and_no_cards():
    at = run_app()

    at.slider(key="max_weight").set_value(5).run()

    assert not at.exception
    assert cards(at) == []
    text = page_text(at)
    assert "cannot be met with 10 assets" in text
    assert "lowest cap that works is 10%" in text


def exact_dates(at: AppTest, days_back: int) -> AppTest:
    at.button_group[0].set_value("Exact dates").run()
    end = at.date_input(key="end").value
    return at.date_input(key="start").set_value(end - timedelta(days=days_back)).run()


def test_start_after_end_is_explained():
    at = exact_dates(run_app(), 0)

    assert not at.exception
    assert cards(at) == []
    assert "The start date must be before the end date." in page_text(at)


def test_too_short_period_shows_the_input_error():
    at = exact_dates(run_app(), 30)

    assert not at.exception
    assert cards(at) == []
    assert "Choose a longer period." in page_text(at)


def test_period_under_a_year_shows_the_short_period_note():
    at = exact_dates(run_app(), 240)

    assert not at.exception
    assert len(cards(at)) == 5
    assert "Short period" in page_text(at)


def test_unknown_ticker_only_shows_the_empty_state():
    at = run_app()

    at.multiselect(key="assets").set_value(["NOTATICKER"]).run()

    assert not at.exception
    assert cards(at) == []
    text = page_text(at)
    assert "None of these tickers could be used" in text
    assert "NOTATICKER removed" in text


def test_no_ticker_shows_the_empty_state():
    at = run_app()

    at.multiselect(key="assets").set_value([]).run()

    assert not at.exception
    assert cards(at) == []
    text = page_text(at)
    assert "Pick at least one asset" in text
    assert "could be used" not in text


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
    before = stat(cards(at)[0], "Sharpe")

    at.slider(key="rf").set_value(8.0).run()

    assert not at.exception
    after = stat(cards(at)[0], "Sharpe")
    assert after != before
    assert float(after) < float(before)


def test_a_failed_method_shows_its_reason_and_the_others_their_numbers(monkeypatch):
    def fail(self, inputs):
        raise OptimizationError("Test reason <b>not bold</b>.")

    monkeypatch.setattr(MaxSharpe, "weights", fail)
    at = run_app()

    assert not at.exception
    found = cards(at)
    assert len(found) == 5
    assert all(cell == ("–", False) for cell in found[2]["cells"].values())
    for card in found[:2] + found[3:]:
        assert all(text != "–" for text, _ in card["cells"].values())
    text = page_text(at)
    assert "Test reason &lt;b&gt;not bold&lt;/b&gt;." in text
    assert "<b>not bold</b>" not in text


def test_a_ticker_with_html_is_escaped():
    at = run_app()

    at.multiselect(key="assets").set_value(["<img src=x onerror=alert(1)>"]).run()

    assert not at.exception
    text = page_text(at)
    assert "&lt;IMG SRC=X ONERROR=ALERT(1)&gt;" in text
    assert "<IMG" not in text


def test_all_rejected_tickers_show_the_empty_state_and_their_notes(monkeypatch):
    class PesoQuote:  # what yfinance reports for a ticker quoted in Mexican pesos
        def __init__(self, ticker):
            self.fast_info = {"currency": "MXN", "quoteType": "EQUITY"}

    monkeypatch.setattr(yfinance, "Ticker", PesoQuote)
    at = run_app()

    at.multiselect(key="assets").set_value(["WALMEX.MX"]).run()

    assert not at.exception
    assert cards(at) == []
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
    at = run_app()

    assert not at.exception
    assert len(cards(at)) == 5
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
    at = run_app()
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

    end = date.today()
    start = (pd.Timestamp(end) - pd.DateOffset(years=5)).date()
    inputs = build_inputs(
        get_prices(DEFAULT_PRESET, start, end).prices, at.slider(key="rf").value / 100, 0.30
    )
    sentence = one_sentence_answer(run_all(inputs), inputs)
    shown = [m.value for m in at.markdown if "po-answer__text" in m.value]
    assert len(shown) == 1
    assert '<span class="po-answer__label">What this period shows</span>' in shown[0]
    assert f'<p class="po-answer__text">{escape(sentence)}</p>' in shown[0]


def test_the_answer_follows_the_selection_once_the_package_supports_it():
    at = run_app()
    at.checkbox(key="pick-max_sharpe").uncheck().run()

    end = date.today()
    start = (pd.Timestamp(end) - pd.DateOffset(years=5)).date()
    inputs = build_inputs(
        get_prices(DEFAULT_PRESET, start, end).prices, at.slider(key="rf").value / 100, 0.30
    )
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


def test_the_educational_line_comes_before_the_answer_and_the_cards():
    at = run_app()

    assert educational_before(at, "po-answer")
    values = [m.value for m in at.markdown]
    assert values.index(next(v for v in values if "po-meta" in v)) < values.index(
        next(v for v in values if "po-edu" in v)
    )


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
    assert cards(at) == []
    assert educational_before(at, "po-notice") or educational_before(at, "po-empty")


def test_the_cap_defaults_to_30_percent_for_ten_assets():
    at = run_app()

    assert at.slider(key="max_weight").value == 30
    assert len(cards(at)) == 5


@pytest.mark.parametrize(("assets", "cap"), [(["AAPL", "MSFT"], 55), (["AAPL", "MSFT", "KO"], 38)])
def test_a_small_selection_gets_a_feasible_default_cap(assets, cap):
    at = run_app()

    at.multiselect(key="assets").set_value(assets).run()

    assert not at.exception
    assert at.slider(key="max_weight").value == cap
    assert len(cards(at)) == 5
    assert "cannot be met" not in page_text(at) + "".join(m.value for m in at.sidebar.markdown)


def test_a_cap_the_visitor_chose_is_kept():
    at = run_app()
    at.slider(key="max_weight").set_value(60).run()

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO"]).run()
    assert at.slider(key="max_weight").value == 60
    assert len(cards(at)) == 5

    at.slider(key="max_weight").set_value(20).run()
    assert "cannot be met with 3 assets" in page_text(at)  # the visitor's value, not reset


FORMATS = {
    "Average return": ("expected_return", "{:.1%}", "higher"),
    "Volatility": ("volatility", "{:.1%}", "lower"),
    "Sharpe": ("sharpe", "{:.2f}", "higher"),
    "Effective N": ("effective_n", "{:.1f}", None),
    "Largest weight": ("max_weight", "{:.1%}", "lower"),
    "1-day VaR (95%)": ("var", "{:.2%}", "lower"),
    "1-day CVaR (95%)": ("cvar", "{:.2%}", "lower"),
}


def package_values(at: AppTest, cap: float) -> dict[str, dict[str, float]]:
    """{method name: {row label: unrounded value}} computed with the package directly."""
    end = date.today()
    start = (pd.Timestamp(end) - pd.DateOffset(years=5)).date()
    prices = get_prices(DEFAULT_PRESET, start, end).prices
    inputs = build_inputs(prices, at.slider(key="rf").value / 100, cap)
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
    return {name for name, v in row.items() if fmt.format(v) == fmt.format(best)}


def check_table(at: AppTest, values: dict[str, dict[str, float]]) -> None:
    columns = cards(at)
    assert [c["name"] for c in columns] == list(values)
    for label, (_, fmt, _) in FORMATS.items():
        for column in columns:
            assert column["cells"][label][0] == fmt.format(values[column["name"]][label])
        marked = {c["name"] for c in columns if c["cells"][label][1]}
        assert marked == expected_highlight(values, label), label


def test_every_cell_and_highlight_matches_the_package():
    at = run_app()

    values = package_values(at, 0.30)
    check_table(at, values)
    assert not any(c["cells"]["Effective N"][1] for c in cards(at))
    # Directions on this data: a highlight in every directional row, and not all in one column.
    marked = {label: {c["name"] for c in cards(at) if c["cells"][label][1]} for label in FORMATS}
    assert all(marked[label] for label in FORMATS if FORMATS[label][2])
    assert "Maximum Sharpe" in marked["Sharpe"]
    assert "Equal weight" in marked["Largest weight"]


def test_equal_values_are_all_highlighted():
    at = run_app()

    at.slider(key="max_weight").set_value(10).run()  # 1/N for ten assets: all five are 1/N

    values = package_values(at, 0.10)
    check_table(at, values)
    for label, (_, _, better) in FORMATS.items():
        marked = [c["cells"][label][1] for c in cards(at)]
        assert all(marked) if better else not any(marked)


def test_unticking_a_method_removes_its_column_and_recomputes_the_highlights():
    at = run_app()

    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    values = package_values(at, 0.30)
    del values["Maximum Sharpe"]
    check_table(at, values)
    assert "Maximum Sharpe" not in [c["name"] for c in cards(at)]


def test_the_last_method_cannot_be_unticked():
    at = run_app()
    for key in ["equal_weight", "min_variance", "max_sharpe", "risk_parity"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    assert [c["name"] for c in cards(at)] == ["Inverse volatility"]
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
    for color in ["#6B6878", "#3A8DF2", "#820AD1", "#0BA376", "#1F6FD4"]:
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
    "Sharpe": "Return above the risk-free rate for each unit of volatility.",
    "Effective N": "How many equal-sized holdings the mix is worth; higher means more spread out.",
    "Largest weight": "The share of money in the biggest single holding.",
    "1-day VaR (95%)": "On 1 day in 20, the loss was at least this much.",
    "1-day CVaR (95%)": "The average loss on those worst days, the worst 1 in 20.",
}
METHOD_LINES = {
    "equal_weight": "Equal weight: the same share in every asset.",
    "min_variance": "Minimum variance: the mix with the lowest past volatility.",
    "max_sharpe": "Maximum Sharpe: the mix with the most return above the risk-free rate for "
    "each unit of volatility.",
    "risk_parity": "Risk parity: each asset adds the same amount of risk.",
    "inverse_volatility": "Inverse volatility: calmer assets get more, in proportion to one over "
    "their volatility.",
}
HIGHLIGHT_NOTE = "Highlighted: the strongest value in each row among the methods shown."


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
        assert tip and tip.group(1) == escape(definition)
        assert one_sentence(definition)
    assert "What do these numbers mean?" not in [e.label for e in at.expander]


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
            info
        )
        assert one_sentence(line)
    ids = re.findall(r'id="(po-def-[^"]+)"', page_text(at))
    assert len(ids) == len(set(ids)) == len(DEFINITIONS) + len(METHOD_LINES)


def test_the_method_info_controls_do_not_change_the_selection():
    at = run_app()
    before = [at.checkbox(key=f"pick-{k}").value for k in METHOD_LINES]

    at.run()  # all a test can drive here: the controls carry no state and no callback
    at.run()

    assert [at.checkbox(key=f"pick-{k}").value for k in METHOD_LINES] == before == [True] * 5
    assert len(cards(at)) == 5


def test_the_highlight_note_is_exact_and_has_no_link_without_the_methodology_tab():
    at = run_app()

    assert f'<p class="po-table-note">{HIGHLIGHT_NOTE}</p>' in table_markup(at)
    assert "Learn more" not in page_text(at)


def test_every_definition_and_the_note_link_to_methodology_once_the_tab_exists():
    at = run_app()
    sys.modules["labels"].METHODOLOGY_URL = "#methodology"

    at.run()

    markup = table_markup(at)
    tips = re.findall(r'<span class="po-info__tip"[^>]*>(.*?)</span></span>', markup)
    assert len(tips) == len(DEFINITIONS)
    assert all('<a class="po-learn" href="#methodology#' in tip for tip in tips)
    note = re.search(r'<p class="po-table-note">(.*?)</p>', markup).group(1)
    assert note.startswith(HIGHLIGHT_NOTE) and "Learn more" in note
    names = {m.key: m.name for m in METHODS}
    for key in METHOD_LINES:
        assert '<a class="po-learn" href="#methodology#' in method_info(at, names[key])[0]
