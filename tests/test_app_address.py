"""The selection in the page address (app/components/address.py), offline.

Driven with AppTest: `at.query_params` is the address the page opens on before a run, and the
address the app wrote after it. Yahoo is replaced as in the smoke tests, so any selection but
the example on a quick period comes from the saved prices of the example's tickers.
"""

import math
import re
import sys
from datetime import date, timedelta
from html import escape

import numpy as np
import pandas as pd
import pytest
import yfinance
from streamlit.testing.v1 import AppTest

import optimizer.data
from optimizer.data import DEFAULT_PRESET
from optimizer.estimators import build_inputs
from optimizer.frontier import efficient_frontier, target_risk_range
from optimizer.methods import METHODS
from optimizer.metrics import run_all
from test_app_methodology import opening_index
from test_app_smoke import (
    HOME,
    METHOD_NAMES,
    NETWORK_CALLS,
    SAVED,
    column_names,
    exact_dates,
    fake_yahoo,
    latest_prices,
    method_columns,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    one_sentence,
    page_text,
    run_app,
    table_markup,
    ticked,
)
from test_app_tabs import TARGETS, cards, chart, kinds, legend, tick

KEYS = [m.key for m in METHODS]
DEFAULT_RF = round(optimizer.data.saved_risk_free().rate * 100, 2)
LINK_TITLE = "A note on this link"
LIMIT_TITLE = "Too many assets"
LIMIT_SENTENCE = "This app compares up to 30 assets at a time, so only the first 30 are used."


def limit_note(left_out: list[str]) -> str:
    """The sentence of the "Too many assets" note, naming what was left out (N16)."""
    return f"{LIMIT_SENTENCE} Left out: {', '.join(left_out)}."


def link_limit_note(count: int) -> str:
    """The sentence of the "Too many assets" note for a link: the number only, no names."""
    tail = (
        "1 asset in this link was left out."
        if count == 1
        else (f"{count} assets in this link were left out.")
    )
    return f"{LIMIT_SENTENCE} {tail}"


REFUSED_TITLE = "Check the tickers"
ONE_REFUSED = (
    "1 entry was left out because it does not look like a ticker symbol such as AAPL or BTC-USD."
)


def several_refused(count: int) -> str:
    return (
        f"{count} entries were left out because they do not look like ticker symbols such as "
        "AAPL or BTC-USD."
    )


def open_at(params: dict) -> AppTest:
    """A first load of the page on an address with these parameters."""
    at = AppTest.from_file(str(HOME), default_timeout=60)
    for name, value in params.items():
        at.query_params[name] = value
    return at.run()


def notices(at: AppTest, title: str) -> list[str]:
    """The notices with this title in the main area (a typed entry's are also in the sidebar,
    under the asset box: tests/test_app_phone_notices.py)."""
    return [
        m.value for m in at.main.markdown if "po-notice" in m.value and escape(title) in m.value
    ]


def input_notices(at: AppTest) -> list[str]:
    """The notices about a link, entries that are not tickers or the asset limit (the data
    layer's own notes are not these)."""
    return notices(at, LINK_TITLE) + notices(at, REFUSED_TITLE) + notices(at, LIMIT_TITLE)


def link_sentence(*controls: str) -> str:
    if len(controls) == 1:
        return f"The link's value for {controls[0]} could not be used, so the default is shown."
    names = f"{', '.join(controls[:-1])} and {controls[-1]}"
    return f"The link's values for {names} could not be used, so the defaults are shown."


def everything_shown(at: AppTest, box_copies: bool = True) -> str:
    """All the text and markup the page sends: main area, sidebar and raw HTML elements. The
    page's one script is left out: it is the file app/assets/anchor.js and nothing else, which
    tests/test_app_links.py holds, also for an address like the ones tried here."""
    parts = [m.value for m in at.main.markdown] + [m.value for m in at.sidebar.markdown]
    if not box_copies:  # a typed entry's notices are also drawn under the asset box
        parts = [m.value for m in at.main.markdown]
        parts += [m.value for m in at.sidebar.markdown if "po-notice" not in m.value]
    parts += [e.proto.body for e in at.get("html") if not e.proto.unsafe_allow_javascript]
    parts += [c.value for c in at.caption] + [c.value for c in at.sidebar.caption]
    return "\n".join(parts)


def period(at: AppTest) -> str:
    """What the period controls show: "Exact dates" while that box is ticked (the address
    still has one parameter for both), else the quick period selected."""
    return "Exact dates" if at.checkbox(key="exact_dates").value else at.button_group[0].value


def controls(at: AppTest) -> dict:
    """The selection as the controls show it."""
    return {
        "assets": at.multiselect(key="assets").value,
        "period": period(at),
        "rf": at.slider(key="rf").value,
        "cap": at.slider(key="max_weight").value,
        "methods": ticked(at),
        "cov": at.radio(key="covariance").value,
    }


DEFAULTS = {
    "assets": list(DEFAULT_PRESET),
    "period": "5 years",
    "rf": DEFAULT_RF,
    "cap": 100,
    "methods": KEYS,
    "cov": "sample",
}


def address() -> object:
    """The app's address module, as the last run of the app imported it."""
    return sys.modules["components.address"]


# The ready-made example has a clean address.


def test_the_example_has_no_parameters():
    at = run_app()

    assert not at.exception
    assert dict(at.query_params) == {}
    assert controls(at) == DEFAULTS
    assert "po-notice" not in page_text(at)

    at.run()  # and a rerun writes nothing either
    assert dict(at.query_params) == {}


# Address to controls and results.

THREE = ["AAPL", "MSFT", "KO"]
EXACT = {"period": "dates", "from": (SAVED - timedelta(days=400)).isoformat(), "to": str(SAVED)}


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"assets": "AAPL MSFT KO"}, {"assets": THREE}),
        ({"period": "3y"}, {"period": "3 years"}),
        ({"period": "10y"}, {"period": "10 years"}),
        ({"period": "5y"}, {}),  # the default, spelled out
        (EXACT, {"period": "Exact dates"}),
        ({"rf": "2.5"}, {"rf": 2.5}),
        ({"rf": "4.35"}, {"rf": 4.35}),
        ({"rf": "0"}, {"rf": 0.0}),
        ({"rf": "10"}, {"rf": 10.0}),
        ({"cap": "20"}, {"cap": 20}),
        ({"cap": "100"}, {"cap": 100}),
        ({"methods": "equal_weight max_sharpe"}, {"methods": ["equal_weight", "max_sharpe"]}),
        ({"methods": "risk_parity"}, {"methods": ["risk_parity"]}),
        ({"cov": "ledoit_wolf"}, {"cov": "ledoit_wolf"}),
    ],
    ids=lambda value: " ".join(f"{k}={v}" for k, v in value.items()) if "cap" not in value else "",
)
def test_a_parameter_sets_its_control_and_stays_in_the_address(params, expected):
    at = open_at(params)

    assert not at.exception
    assert not at.warning  # Streamlit's own warning for a widget given a value twice
    assert controls(at) == DEFAULTS | expected
    assert input_notices(at) == []
    assert len(method_columns(at)) == len(expected.get("methods", KEYS))
    canonical = {k: v for k, v in params.items() if (k, v) != ("period", "5y")}
    assert dict(at.query_params) == canonical


def test_the_dates_of_an_address_fill_the_date_boxes():
    at = open_at(EXACT)

    assert at.date_input(key="start").value == SAVED - timedelta(days=400)
    assert at.date_input(key="end").value == SAVED
    start, end = SAVED - timedelta(days=400), SAVED
    assert f"to <strong>{end.day} {end:%b %Y}</strong>" in page_text(at)
    assert start < end and len(method_columns(at)) == 5


def test_a_number_from_the_address_is_the_number_the_slider_gives():
    # The cached results are keyed on these values: the same type and the same float.
    at = open_at({"rf": "2.50", "cap": "020"})

    rf, cap = at.slider(key="rf").value, at.slider(key="max_weight").value
    assert (rf, type(rf)) == (2.5, float) and (cap, type(cap)) == (20, int)
    assert dict(at.query_params) == {"rf": "2.5", "cap": "20"}  # written in one form


@pytest.mark.parametrize(
    "written", ["aapl,msft,ko", " aapl  MSFT,ko ", "AAPL MSFT KO AAPL msft", "AAPL,MSFT, KO,"]
)
def test_assets_are_read_in_any_case_with_spaces_or_commas_and_no_duplicates(written):
    at = open_at({"assets": written})

    assert at.multiselect(key="assets").value == THREE
    assert at.query_params["assets"] == "AAPL MSFT KO"
    assert len(method_columns(at)) == 5 and input_notices(at) == []


def test_a_cap_from_the_address_is_a_chosen_cap():
    at = open_at({"cap": "60"})

    at.multiselect(key="assets").set_value(THREE).run()  # the default is 100, whatever the count

    assert at.slider(key="max_weight").value == 60
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO", "cap": "60"}


def test_a_link_without_cap_opens_at_100_and_a_link_with_cap_30_keeps_30():
    plain = open_at({})
    assert plain.slider(key="max_weight").value == 100
    assert "cap" not in dict(plain.query_params)  # the default is not written to the address

    plain.multiselect(key="assets").set_value(THREE).run()
    assert plain.slider(key="max_weight").value == 100  # whatever the number of assets

    chosen = open_at({"cap": "30"})
    assert chosen.slider(key="max_weight").value == 30
    assert dict(chosen.query_params) == {"cap": "30"}

    chosen.slider(key="max_weight").set_value(100).run()  # moved by the visitor: written
    assert dict(chosen.query_params) == {"cap": "100"}


def test_a_cap_below_one_over_n_is_handled_as_a_typed_one():
    at = open_at({"cap": "5"})

    assert not at.exception
    assert at.slider(key="max_weight").value == 5
    assert notices(at, LINK_TITLE) == []  # a valid value: the app's own cap warning speaks
    assert "cannot be met with 10 assets" in page_text(at)
    assert method_columns(at) == []
    assert dict(at.query_params) == {"cap": "5"}


def test_an_empty_selection_can_be_shared_too():
    at = open_at({"assets": ""})

    assert not at.exception
    assert at.multiselect(key="assets").value == []
    assert "Pick at least one asset" in page_text(at)
    assert dict(at.query_params) == {"assets": ""}


def test_dates_without_exact_dates_are_not_read():
    at = open_at({"period": "3y", "from": "not a date", "to": "2020-01-01"})

    assert not at.exception
    assert period(at) == "3 years" and "po-notice" not in page_text(at)
    assert dict(at.query_params) == {"period": "3y"}


def test_a_repeated_parameter_counts_once():
    at = open_at({"rf": ["2", "3"]})

    assert not at.exception
    assert at.slider(key="rf").value == 3.0
    assert dict(at.query_params) == {"rf": "3"}


# A control change to the written address.


def test_each_control_writes_its_parameter_and_a_default_takes_it_out():
    at = run_app()

    at.multiselect(key="assets").set_value(["aapl", " msft", "KO"]).run()
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"}  # typed lower case, normalised
    assert at.multiselect(key="assets").value == THREE

    at.button_group[0].set_value("3 years").run()
    assert at.query_params["period"] == "3y"
    at.slider(key="rf").set_value(4.35).run()
    assert at.query_params["rf"] == "4.35"
    at.slider(key="rf").set_value(3.0).run()
    assert at.query_params["rf"] == "3"
    at.slider(key="max_weight").set_value(45).run()
    assert at.query_params["cap"] == "45"
    at.checkbox(key="pick-equal_weight").uncheck().run()
    at.checkbox(key="pick-max_sharpe").uncheck().run()
    assert at.query_params["methods"] == "min_variance risk_parity inverse_volatility"
    at.radio(key="covariance").set_value("ledoit_wolf").run()
    assert dict(at.query_params) == {
        "assets": "AAPL MSFT KO",
        "period": "3y",
        "rf": "3",
        "cap": "45",
        "methods": "min_variance risk_parity inverse_volatility",
        "cov": "ledoit_wolf",
    }
    assert not at.exception

    # Back to each default by hand. The cap stays: once chosen, it is the visitor's.
    at.multiselect(key="assets").set_value(list(DEFAULT_PRESET)).run()
    at.button_group[0].set_value("5 years").run()
    at.slider(key="rf").set_value(DEFAULT_RF).run()
    at.checkbox(key="pick-equal_weight").check().run()
    at.checkbox(key="pick-max_sharpe").check().run()
    at.radio(key="covariance").set_value("sample").run()
    assert dict(at.query_params) == {"cap": "45"}


def test_exact_dates_are_always_written_with_both_days():
    at = run_app()

    at.checkbox(key="exact_dates").check().run()

    # The "To" box opens on the last day it allows: today, or the Friday before on a weekend.
    last = sys.modules["components.sidebar"].last_price_day(date.today())
    start = at.date_input(key="start").value
    assert dict(at.query_params) == {"period": "dates", "from": str(start), "to": str(last)}

    at.date_input(key="start").set_value(SAVED - timedelta(days=400)).run()
    assert at.query_params["from"] == str(SAVED - timedelta(days=400))

    at.button_group[0].set_value("10 years").run()
    assert dict(at.query_params) == {"period": "10y"}


def test_the_preset_in_another_order_is_a_selection_of_its_own():
    at = run_app()

    at.multiselect(key="assets").set_value(list(reversed(DEFAULT_PRESET))).run()

    assert at.query_params["assets"] == " ".join(reversed(DEFAULT_PRESET))


def test_use_the_latest_prices_never_reaches_the_address():
    at = run_app()

    at.button(key="latest_button").click().run()
    assert at.session_state["latest"] is True
    assert dict(at.query_params) == {}

    at.slider(key="rf").set_value(2.0).run()
    assert dict(at.query_params) == {"rf": "2"}

    # And an address cannot switch it on: the parameter is not the app's.
    other = open_at({"latest": "1"})
    assert "latest" not in other.session_state
    assert [b for b in other.button if b.key == "latest_button"]
    assert "the example's saved prices" in page_text(other)


# Values that cannot be used: the default, a notice that names the control, no exception.

FUTURE = str(date.today() + timedelta(days=1))
SCRIPT = "<script>alert(1)</script>"


@pytest.mark.parametrize(
    ("params", "named"),
    [
        ({"period": "7y"}, ["the period"]),
        ({"period": "5 years"}, ["the period"]),
        ({"period": SCRIPT}, ["the period"]),
        ({"period": "dates", "from": "2023-02-30"}, ["the start date"]),
        ({"period": "dates", "from": "yesterday"}, ["the start date"]),
        ({"period": "dates", "from": "1979-12-31"}, ["the start date"]),
        ({"period": "dates", "to": FUTURE}, ["the end date"]),
        ({"period": "dates", "to": "2024-13-01"}, ["the end date"]),
        (
            {"period": "dates", "from": "2024-06-01", "to": "2023-06-01"},
            ["the start date", "the end date"],
        ),
        (
            {"period": "dates", "from": "2024-06-01", "to": "2024-06-01"},
            ["the start date", "the end date"],
        ),
        ({"period": "dates", "to": "1990-01-01"}, ["the end date"]),  # before the default start
        ({"rf": "4.33"}, ["the risk-free rate"]),
        ({"rf": "10.05"}, ["the risk-free rate"]),
        ({"rf": "-1"}, ["the risk-free rate"]),
        ({"rf": "abc"}, ["the risk-free rate"]),
        ({"rf": "nan"}, ["the risk-free rate"]),
        ({"rf": "1e0"}, ["the risk-free rate"]),
        ({"rf": "2_0"}, ["the risk-free rate"]),
        ({"rf": ""}, ["the risk-free rate"]),
        ({"cap": "abc"}, ["the max weight per asset"]),
        ({"cap": "4"}, ["the max weight per asset"]),
        ({"cap": "101"}, ["the max weight per asset"]),
        ({"cap": "30.5"}, ["the max weight per asset"]),
        ({"cap": "9" * 5000}, ["the max weight per asset"]),
        ({"methods": "equal_weight bogus"}, ["the methods to compare"]),
        ({"methods": "Equal weight"}, ["the methods to compare"]),
        ({"methods": ""}, ["the methods to compare"]),
        ({"methods": " , "}, ["the methods to compare"]),
        ({"cov": "bogus"}, ["the covariance estimator"]),
        ({"cov": "Sample"}, ["the covariance estimator"]),
        (
            {"period": "x", "rf": "x", "cap": "x", "methods": "x", "cov": SCRIPT},
            [
                "the period",
                "the risk-free rate",
                "the max weight per asset",
                "the methods to compare",
                "the covariance estimator",
            ],
        ),
    ],
    ids=lambda value: (
        "&".join(f"{k}={v[:12]}" for k, v in value.items()) if isinstance(value, dict) else ""
    ),
)
def test_an_unusable_value_falls_back_to_the_default_with_a_notice(params, named):
    at = open_at(params)

    assert not at.exception and not at.warning
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1
    assert f"<p>{escape(link_sentence(*named))}</p>" in shown[0]
    assert "po-notice--alert" in shown[0]
    # Everything but a valid "period=dates" is back on its default, and out of the address.
    exact = params.get("period") == "dates"
    assert controls(at) == DEFAULTS | ({"period": "Exact dates"} if exact else {})
    if exact:
        start = at.date_input(key="start").value
        assert dict(at.query_params) == {
            "period": "dates",
            "from": str(start),
            "to": str(sys.modules["components.sidebar"].last_price_day(date.today())),
        }
        assert start < date.today()
    else:
        assert dict(at.query_params) == {}
        assert len(method_columns(at)) == 5
    # The notice names the control and never repeats the value, and no markup gets through.
    for name, value in params.items():
        if (name, value) != ("period", "dates") and len(value.strip(" ,")) > 2:
            assert value not in shown[0] and escape(value) not in shown[0], name
    sent = everything_shown(at)
    assert "<script" not in sent.lower() and "alert(1)" not in sent.lower()


def test_usable_values_are_kept_beside_an_unusable_one():
    at = open_at({"assets": "AAPL MSFT KO", "rf": "2.5", "cap": "abc", "cov": "ledoit_wolf"})

    assert not at.exception
    assert len(notices(at, LINK_TITLE)) == 1
    assert escape(link_sentence("the max weight per asset")) in page_text(at)
    assert controls(at) == DEFAULTS | {
        "assets": THREE,
        "rf": 2.5,
        "cov": "ledoit_wolf",
    }
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO", "rf": "2.5", "cov": "ledoit_wolf"}


def test_the_link_notice_is_said_once():
    at = open_at({"rf": "abc"})
    assert len(notices(at, LINK_TITLE)) == 1

    at.run()

    assert notices(at, LINK_TITLE) == []
    assert dict(at.query_params) == {}


# The assets: an entry is used, looked up and shown only if it looks like a ticker (review C1).


def asked_of_yahoo() -> str:
    """Everything the app tried to send to Yahoo in this test, as one text."""
    return " ".join(str(argument) for _, argument in NETWORK_CALLS)


def refused_notice(at: AppTest) -> str:
    shown = notices(at, REFUSED_TITLE)
    assert len(shown) == 1 and "po-notice--alert" in shown[0]
    return shown[0]


def saved_tickers() -> set[str]:
    """Every ticker of the saved prices, the fixture and the frozen windows."""
    root = HOME.parent.parent
    files = [
        root / "data" / "snapshots" / "preset_prices.csv",
        root / "tests" / "resources" / "prices_fixture.csv",
        root / "tests" / "resources" / "frozen_windows.csv",
    ]
    found = set()
    for file in files:
        rows = [row for row in file.read_text(encoding="utf-8").splitlines() if row[0] != "#"]
        found |= set(rows[0].split(",")[1:])  # the header: the date column, then the tickers
    return found


TICKERS = [  # one of each kind of symbol Yahoo Finance uses
    "AAPL",  # a stock
    "F",
    "SPY",  # an ETF
    "BRK-B",  # a share class, both ways of writing it
    "BRK.B",
    "BAC-PL",  # a preferred share
    "VFIAX",  # a fund
    "BTC-USD",  # crypto
    "1INCH-USD",
    "PEPE24478-USD",
    "VIRTUAL29420-USD",
    "7203.T",  # other exchanges
    "0700.HK",
    "WALMEX.MX",
    "BAJAJ-AUTO.NS",
    "^GSPC",  # an index
    "ES=F",  # a future
    "EURUSD=X",  # a currency pair
    "NOTATICKER",  # the form of one, whether or not it exists
    # Known remainder: a word, or a word with digits, has the form of a ticker too. The check
    # cannot tell these from one, so the data layer is asked about them. What it drops is named
    # only when the visitor typed it; from a link it is counted, never named (tests below).
    "CALL-555-0100",
    "A" * 20,
]
NOT_TICKERS = [
    "555-0100",  # no letter
    "12345",
    "A" * 21,  # too long
    "A" * 3000,
    "^",
    "^^GSPC",
    "GSPC^",
    "A^B",
    "-A",
    "A-",
    ".A",
    "A.",
    "=X",
    "A..B",
    "A.-B",
    "A--B",
    "A&B",
    "A/B",
    "A:B",
    "A_B",
    "A+B",
    "A'B",
    'A"B',
    "$AAPL",
    "AAPL!",
    "(AAPL)",
    "#AAPL",
    "@AAPL",
    "A%20B",
    "<B>X</B>",
    SCRIPT,
    "stra\u00dfe",  # a letter whose upper case is two
    "\uff21\uff21\uff30\uff2c",  # full-width AAPL
    "A\u200bB",  # a zero-width space
    "\u0410\u0410PL",  # Cyrillic letters that look Latin
    "A\u00b2",  # a superscript digit
    "A\x00B",
]


def test_a_ticker_has_the_shape_of_a_yahoo_symbol():
    run_app()
    sidebar = sys.modules["components.sidebar"]

    assert sidebar.TICKER_MAX == 20 and sidebar.TICKER_MARKS == ".-="
    for ticker in [*TICKERS, *saved_tickers(), *DEFAULT_PRESET, *MANY]:
        assert sidebar.looks_like_ticker(ticker), ticker
        assert sidebar.looks_like_ticker(ticker.lower()), ticker  # typed in any case
    assert len(saved_tickers()) >= 10
    for entry in NOT_TICKERS:
        assert not sidebar.looks_like_ticker(entry), repr(entry[:30])
    assert not sidebar.looks_like_ticker("")
    # The two halves agree: every entry is either a ticker or counted, never both.
    given = [" ".join(TICKERS), ",".join(e for e in NOT_TICKERS if " " not in e and "," not in e)]
    kept, refused = sidebar.clean_tickers(given), sidebar.not_tickers(given)
    assert kept == TICKERS
    assert refused == len({e for e in NOT_TICKERS if " " not in e and "," not in e})
    assert sidebar.clean_tickers(["aapl,AAPL Aapl"]) == ["AAPL"]
    assert sidebar.not_tickers(["a!b a!b A!B"]) == 2  # counted as written, each once


@pytest.mark.parametrize("ticker", TICKERS[1:-1])
def test_a_ticker_of_each_kind_in_an_address_goes_on_to_the_data_layer(monkeypatch, ticker):
    fake_yahoo(monkeypatch)  # a Yahoo that knows every ticker it is asked for
    at = open_at({"assets": f"{ticker.lower()} AAPL"})

    assert not at.exception
    assert at.multiselect(key="assets").value == [ticker, "AAPL"]
    assert at.query_params["assets"] == f"{ticker} AAPL"
    assert input_notices(at) == []
    assert len(method_columns(at)) == 5 and "<strong>2 assets</strong>" in page_text(at)


# A link's assets that the data layer cannot use are left out and only counted: a word with a
# ticker's form is still someone else's word, so it is never put on the page (review C1).


def yahoo_that_knows(
    monkeypatch,
    known=DEFAULT_PRESET,
    no_lookup=(),
    no_column=(),
    no_prices=(),
    download_fails=False,
) -> None:
    """Yahoo replaced offline by one that answers and knows only these symbols: a lookup of
    any other fails, as it does for a mistyped ticker, and its prices come back empty. Calls
    are recorded like the failing stand-in's.

    For the partial failures: the lookup of the `no_lookup` symbols fails though their prices
    come back; the `no_column` symbols are missing from the price answer altogether; the
    `no_prices` symbols are looked up but their column comes back empty; with
    `download_fails` the lookups answer and the one price request times out."""

    def download(tickers, start, end, **kwargs):
        tickers = [tickers] if isinstance(tickers, str) else list(tickers)
        NETWORK_CALLS.append(("download", tickers))
        if download_fails:
            raise TimeoutError("the price request timed out")
        days = pd.bdate_range(start, pd.Timestamp(end) - pd.Timedelta(days=1))
        rng = np.random.default_rng(11)
        close = {}
        for i, ticker in enumerate(tickers):
            steps = rng.normal(0.0003 * (i + 1), 0.01 + 0.002 * i, len(days))
            walk = pd.Series(100 * np.exp(np.cumsum(steps)), index=days)
            close[ticker] = walk if ticker in known and ticker not in no_prices else walk * np.nan
        if not set(tickers) & set(known):
            return pd.DataFrame()
        answered = pd.DataFrame(close).drop(columns=[t for t in no_column if t in close])
        return pd.concat({"Close": answered}, axis=1)

    class Quote:
        def __init__(self, ticker):
            NETWORK_CALLS.append(("Ticker", ticker))
            if ticker not in known or ticker in no_lookup:
                raise KeyError(ticker)
            self.fast_info = {"currency": "USD", "quoteType": "EQUITY"}

    monkeypatch.setattr(yfinance, "download", download)
    monkeypatch.setattr(yfinance, "Ticker", Quote)


def one_left_out() -> str:
    return "1 asset in this link had no usable prices and was left out."


def unchecked(count: int) -> str:
    """The sentence for a link's assets while Yahoo gave no answer for the selection."""
    if count == 1:
        return (
            "Yahoo Finance returned no usable prices for 1 asset in this link, so it is not "
            "shown. Check the link or try again later."
        )
    return (
        f"Yahoo Finance returned no usable prices for {count} assets in this link, so they are "
        "not shown. Check the link or try again later."
    )


def hrefs(at: AppTest) -> list[str]:
    """Every link the page holds, as written in its markup."""
    return re.findall(r'href="([^"]*)"', everything_shown(at))


def several_left_out(count: int) -> str:
    return f"{count} assets in this link had no usable prices and were left out."


def page_and_box(at: AppTest) -> str:
    """Everything on the page itself: all it sends as text and markup, and the asset box with
    its tags and its list."""
    box = at.multiselect(key="assets")
    return "\n".join([everything_shown(at), *box.value, *box.options])


def whole_page(at: AppTest) -> str:
    """The page and the address the app wrote."""
    return "\n".join([page_and_box(at), str(dict(at.query_params))])


def rows_shown(at: AppTest, but: tuple[str, ...] = ()) -> list[str]:
    """Everything the page sends, row by row, without the elements given, and without the
    copies of notices under the asset box."""
    shown = everything_shown(at, box_copies=False)
    for element in but:
        assert shown.count(element) == 1
        shown = shown.replace(element, "")
    return [row for row in shown.split(chr(10)) if row]


def without_input_notices(at: AppTest) -> list[str]:
    return rows_shown(at, tuple(input_notices(at)))


MESSAGES = {
    # The review's reproduction: six words with a ticker's form and a telephone number.
    "the review's": ("your account is locked, call 555-0100 now", 6, 1),
    # The worst case left by the form check alone: the number joined to a word.
    "number joined to a word": ("your account is locked call-555-0100 now", 6, 0),
    "one word": ("locked", 1, 0),
}
YAHOO_GIVES_NOTHING = {  # for a link of words, both look the same to the data layer
    "Yahoo down": lambda monkeypatch: None,  # the tests' own stand-in: every call fails
    "Yahoo knows none": lambda monkeypatch: yahoo_that_knows(monkeypatch, known=()),
}


@pytest.mark.parametrize("yahoo", list(YAHOO_GIVES_NOTHING))
@pytest.mark.parametrize("name", list(MESSAGES))
def test_a_message_in_a_link_is_nowhere_on_the_page(monkeypatch, name, yahoo):
    YAHOO_GIVES_NOTHING[yahoo](monkeypatch)
    message, held_back, refused = MESSAGES[name]
    at = open_at({"assets": message})
    sidebar = sys.modules["components.sidebar"]

    assert not at.exception and not at.warning
    # Nothing of the link is shown: the empty selection. Yahoo gave nothing for any of it, so
    # nothing is dropped either: the address keeps the link's assets, in the app's own form.
    assert at.multiselect(key="assets").value == [] and at.session_state["assets"] == []
    assert dict(at.query_params) == {"assets": " ".join(sidebar.clean_tickers([message]))}
    assert "Pick at least one asset" in page_text(at)
    # One notice with the number, among the link notices, above the results.
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{unchecked(held_back)}</p>" in shown[0]
    assert "po-notice--alert" in shown[0]
    assert len(notices(at, REFUSED_TITLE)) == refused
    page = [m.value for m in at.markdown]
    assert page.index(shown[0]) < next(i for i, v in enumerate(page) if "po-empty" in v)
    # The whole page, in any case: the words that are no part of the app's own text...
    everywhere = page_and_box(at).lower()
    for word in ["account", "locked", "555", "0100", "removed", "no prices returned"]:
        assert word not in everywhere, word
    # ...and for the everyday ones ("your", "is", "now", "call"): without its notices the
    # page is, to the letter, the page of an empty selection nobody sent anything to.
    assert input_notices(at) and without_input_notices(at) == rows_shown(open_at({"assets": ""}))
    assert at.multiselect(key="assets").options == list(DEFAULT_PRESET)
    # No link on the page carries them either.
    assert "tab=methodology" not in page_text(at)
    assert all("assets" not in href for href in hrefs(at))

    kept = dict(at.query_params)
    at.run()
    assert input_notices(at) == []  # said once
    assert dict(at.query_params) == kept and at.multiselect(key="assets").value == []
    assert "locked" not in page_and_box(at).lower()


def test_the_lookups_for_a_message_in_a_link_are_bounded_and_happen_once():
    at = open_at({"assets": "your account is locked, call 555-0100 now"})
    words = ["YOUR", "ACCOUNT", "IS", "LOCKED", "CALL", "NOW"]

    # One currency and type lookup for each word with a ticker's form, and one request for
    # their prices; nothing at all for the telephone number.
    assert sorted(NETWORK_CALLS, key=str) == sorted(
        [*(("Ticker", word) for word in words), ("download", words)], key=str
    )
    assert "555" not in asked_of_yahoo()

    at.run()  # the address was read once and the box holds none of them: nothing is asked again
    at.slider(key="rf").set_value(2.0).run()
    assert len(NETWORK_CALLS) == len(words) + 1


MIXED = "aapl your msft account ko locked call-555-0100"


def test_a_link_with_real_and_unknown_assets_keeps_the_real_ones_and_names_no_other(monkeypatch):
    yahoo_that_knows(monkeypatch)  # it answers, and does not know the words
    at = open_at({"assets": MIXED})

    assert not at.exception
    assert at.multiselect(key="assets").value == THREE
    assert at.query_params["assets"] == "AAPL MSFT KO"
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{several_left_out(4)}</p>" in shown[0]
    everywhere = whole_page(at)
    for word in ["YOUR", "ACCOUNT", "LOCKED", "CALL", "locked", "555", "0100", " removed:"]:
        assert word not in everywhere, word  # ("account" is a word of the methodology)
    # The results are those of the three real assets chosen by hand, to the letter.
    mine = run_app()
    mine.multiselect(key="assets").set_value(THREE).run()
    assert without_input_notices(at) == rows_shown(mine)
    assert table_markup(at) == table_markup(mine) and len(method_columns(at)) == 5
    assert at.slider(key="max_weight").value == mine.slider(key="max_weight").value == 100
    # Every link of that run carries the kept assets only.
    assert "?assets=AAPL+MSFT+KO&amp;tab=methodology#limitations" in page_text(at)

    at.run()
    assert input_notices(at) == [] and at.multiselect(key="assets").value == THREE


def test_the_assets_left_out_share_the_link_notice_with_other_unusable_values(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = open_at({"assets": "aapl msft ko locked", "rf": "abc"})

    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1  # one notice, a line each
    assert f"<li>{escape(link_sentence('the risk-free rate'))}</li>" in shown[0]
    assert f"<li>{one_left_out()}</li>" in shown[0]
    assert shown[0].index("risk-free") < shown[0].index("1 asset")
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"}


def go_to(at: AppTest, params: dict) -> None:
    """What Back or Forward does: the same session, on another address."""
    for name in list(at.query_params):
        del at.query_params[name]
    for name, value in params.items():
        at.query_params[name] = value
    at.run()


def test_back_onto_an_address_with_unknown_assets_names_none_of_them(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(THREE).run()

    go_to(at, {"assets": "AAPL LOCKED MSFT ACCOUNT"})

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL", "MSFT"]
    assert dict(at.query_params) == {"assets": "AAPL MSFT"}
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{several_left_out(2)}</p>" in shown[0]
    everywhere = whole_page(at)
    for word in ["LOCKED", "locked", "ACCOUNT", " removed:"]:
        assert word not in everywhere, word
    assert len(method_columns(at)) == 5


# An asset the visitor typed and the data layer dropped for good is named with the reason once,
# on the run that takes it out of the asset box (owner, 2 Dec, H07, replacing his earlier rule
# that it stays in the box). It is never written into the address or into a link: a reload,
# Back and the app's own links carry only what is used, and count nothing (review N1).


def test_a_typed_unknown_ticker_is_named_once_and_taken_out_of_the_box(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "locked"]).run()

    assert not at.exception
    assert at.multiselect(key="assets").value == THREE  # the chip is gone
    assert "LOCKED removed: no prices returned." in page_text(at) and input_notices(at) == []
    assert "<strong>3 assets</strong>" in page_text(at)  # the header counts the chips
    assert len(method_columns(at)) == 5
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"}
    links = [href for href in hrefs(at) if "tab=methodology" in href]
    assert links and all("assets=AAPL+MSFT+KO&" in href for href in links)
    assert not [href for href in hrefs(at) if "LOCKED" in href]

    at.slider(key="rf").set_value(2.0).run()  # the note was said; the next run is quiet
    assert at.multiselect(key="assets").value == THREE
    assert "LOCKED" not in page_and_box(at) and input_notices(at) == []
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO", "rf": "2"}

    # A reload, or one of the app's own links: the address the app wrote, in a new session.
    # Nothing in it was dropped, so there is nothing to count and no notice about a link.
    again = open_at(dict(at.query_params))
    assert again.multiselect(key="assets").value == THREE
    assert input_notices(again) == [] and "LOCKED" not in whole_page(again)
    assert table_markup(again) == table_markup(at)  # the same results: the word never counted

    # Back, in the same session, onto the address before the rate moved: the same.
    go_to(at, {"assets": "AAPL MSFT KO"})
    assert at.multiselect(key="assets").value == THREE and input_notices(at) == []

    # The word in a link from someone else is still theirs: left out and only counted.
    theirs = open_at({"assets": "AAPL MSFT KO LOCKED"})
    assert theirs.multiselect(key="assets").value == THREE
    assert "locked" not in whole_page(theirs).lower()
    assert f"<p>{one_left_out()}</p>" in notices(theirs, LINK_TITLE)[0]


def test_typing_a_dropped_ticker_again_names_it_again(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL", "ZZZZQQ", "MSFT"]).run()
    assert at.multiselect(key="assets").value == ["AAPL", "MSFT"]
    assert dict(at.query_params) == {"assets": "AAPL MSFT"}

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "ZZZZQQ"]).run()

    assert at.multiselect(key="assets").value == THREE
    assert "ZZZZQQ removed" in page_text(at)  # asked again with the new selection, named again
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"}


def test_a_dropped_ticker_beside_the_example_leaves_the_example(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()

    at.multiselect(key="assets").set_value([*DEFAULT_PRESET, "ZZZZQQ"]).run()

    # What is left is the example, on its saved prices, and its address has no parameter.
    assert at.multiselect(key="assets").value == list(DEFAULT_PRESET)
    assert "ZZZZQQ removed" in page_text(at) and len(method_columns(at)) == 5
    assert "<strong>10 assets</strong>" in page_text(at)
    assert "Ready-made example: Diversified US large caps." in [c.value for c in at.sidebar.caption]
    assert dict(at.query_params) == {}
    assert "?tab=methodology#limitations" in page_text(at)


@pytest.mark.parametrize(
    ("ticker", "quote", "reason"),
    [
        ("WALMEX.MX", {"currency": "MXN", "quoteType": "EQUITY"}, optimizer.data.REJECT_REASON),
        ("^GSPC", {"currency": "USD", "quoteType": "INDEX"}, optimizer.data.REJECT_TYPE_REASON),
    ],
)
def test_a_typed_ticker_of_another_currency_or_type_is_named_and_taken_out(
    monkeypatch, ticker, quote, reason
):
    yahoo_that_knows(monkeypatch, known=[*THREE, ticker])
    known_quote = yfinance.Ticker

    class Quote:
        def __init__(self, symbol):
            known_quote(symbol)  # recorded, and refused when unknown, as before
            self.fast_info = (
                quote if symbol == ticker else {"currency": "USD", "quoteType": "EQUITY"}
            )

    monkeypatch.setattr(yfinance, "Ticker", Quote)
    at = run_app()

    at.multiselect(key="assets").set_value([*THREE, ticker]).run()

    assert not at.exception
    assert at.multiselect(key="assets").value == THREE
    assert escape(f"{ticker} removed: {reason}") in page_text(at)
    assert "<strong>3 assets</strong>" in page_text(at)
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"}


def test_back_to_the_example_after_a_removal_says_nothing_more(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value([*THREE, "ZZZZQQ"]).run()

    back = [b for b in at.sidebar.button if b.label.startswith("Back to the example")]
    back[0].click().run()

    assert at.multiselect(key="assets").value == list(DEFAULT_PRESET)
    assert "ZZZZQQ" not in page_and_box(at) and dict(at.query_params) == {}


def test_dropped_tickers_stay_out_of_the_address_on_exact_dates(monkeypatch):
    yahoo_that_knows(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value([*THREE, "ZZZZQQ"]).run()
    assert "ZZZZQQ removed" in page_text(at)

    exact_dates(at, 400)

    assert not at.exception and at.multiselect(key="assets").value == THREE
    assert dict(at.query_params) == {"assets": "AAPL MSFT KO"} | EXACT
    again = open_at(dict(at.query_params))
    assert again.multiselect(key="assets").value == THREE and input_notices(again) == []


def test_use_the_latest_prices_takes_out_what_yahoo_dropped(monkeypatch):
    kept = [t for t in DEFAULT_PRESET if t != "XOM"]
    yahoo_that_knows(monkeypatch, known=kept)  # one asset of the example has no prices today
    at = latest_prices(run_app())

    assert not at.exception and "XOM removed" in page_text(at)
    assert at.multiselect(key="assets").value == kept  # taken out of the box with its note
    assert "<strong>9 assets</strong>" in page_text(at)
    assert dict(at.query_params) == {"assets": " ".join(kept)}

    at.run()
    assert "XOM removed" not in page_text(at)  # said once
    assert at.multiselect(key="assets").value == kept


def test_a_period_change_keeps_what_the_period_dropped_in_the_box(monkeypatch):
    # Merge F, F1: ABNB has about 7 years of prices. On 5 years it is used; on 10 years the data
    # layer drops it for no full history, which depends on the period, so on a run where
    # nothing was typed it stays in the box with its note and 5 years brings it back.
    yahoo_that_knows(monkeypatch, known=[*THREE, "ABNB"])
    all_prices = yfinance.download

    def listed_seven_years_ago(*args, **kwargs):
        prices = all_prices(*args, **kwargs)
        before_listing = prices.index < pd.Timestamp.today() - pd.DateOffset(years=7)
        if not prices.empty and ("Close", "ABNB") in prices.columns:
            prices.loc[before_listing, ("Close", "ABNB")] = np.nan
        return prices

    monkeypatch.setattr(yfinance, "download", listed_seven_years_ago)
    with_abnb = [*THREE, "ABNB"]
    at = open_at({"assets": " ".join(with_abnb)})
    assert at.multiselect(key="assets").value == with_abnb
    assert "<strong>4 assets</strong>" in page_text(at) and "ABNB removed" not in page_text(at)

    at.button_group[0].set_value("10 years").run()

    assert not at.exception
    assert at.multiselect(key="assets").value == with_abnb  # still a chip
    assert "ABNB is left out of this period: no full history" in page_text(
        at
    )  # the data layer's note
    assert "<strong>3 assets</strong>" in page_text(at)  # used: the three that fit
    assert at.query_params["assets"] == " ".join(with_abnb)

    at.button_group[0].set_value("5 years").run()

    assert at.multiselect(key="assets").value == with_abnb
    assert "ABNB removed" not in page_text(at) and "<strong>4 assets</strong>" in page_text(at)

    # Typing another ticker does not take out what stayed for the period (G4): ABNB stays, and
    # only the ticker just typed and not usable (H07) leaves.
    at.button_group[0].set_value("10 years").run()
    at.multiselect(key="assets").set_value([*with_abnb, "ZZZZQQ"]).run()
    assert at.multiselect(key="assets").value == with_abnb
    assert "ZZZZQQ removed" in page_text(at) and "ABNB removed" not in page_text(at)

    # Typing the period-dependent ticker itself on a run is the visitor's own: H07 applies.
    at.multiselect(key="assets").set_value([*THREE, "ABNB"]).run()
    assert at.multiselect(key="assets").value == with_abnb  # it was already in the box: stays
    at.multiselect(key="assets").set_value(THREE).run()
    at.multiselect(key="assets").set_value([*THREE, "ABNB"]).run()
    assert at.multiselect(key="assets").value == THREE  # added on this run: taken out


def test_use_the_latest_prices_without_an_answer_leaves_the_address_clean():
    at = latest_prices(run_app())  # Yahoo fails: the saved data stands in, nothing is dropped

    assert not at.exception and len(method_columns(at)) == 5
    assert dict(at.query_params) == {}


def test_when_every_typed_asset_is_dropped_the_address_keeps_them(monkeypatch):
    # No prices at all for the selection: the data layer cannot tell a mistyped ticker from a
    # Yahoo that did not answer (its own note says "check the symbols or try again later"), so
    # nothing counts as dropped. The address keeps what was typed; it never becomes the
    # example's clean address, and never the empty selection's either.
    yahoo_that_knows(monkeypatch)
    at = run_app()

    at.multiselect(key="assets").set_value(["ZZZZQQ", "XQZWVV"]).run()

    assert at.multiselect(key="assets").value == ["ZZZZQQ", "XQZWVV"]  # nothing taken out
    assert "None of these tickers could be used" in page_text(at)
    assert "ZZZZQQ removed" in page_text(at)  # typed: named, as before
    assert dict(at.query_params) == {"assets": "ZZZZQQ XQZWVV"}


# While Yahoo gives no answer at all, nothing is dropped for being unknown (review Y1): the
# address keeps every asset, typed or from a link. A link's assets that cannot be confirmed
# are held back from the page, counted and never named, since a good ticker and a stranger's
# word look alike then; the ones the saved data has are shown, with the data layer's own note.

FALLBACK_NOTE = optimizer.data.TEXT_FALLBACK


def test_a_good_link_keeps_its_address_while_yahoo_does_not_answer():
    at = open_at({"assets": "NVDA TSLA GOOGL"})  # the tests' Yahoo: down

    assert not at.exception
    assert dict(at.query_params) == {"assets": "NVDA TSLA GOOGL"}  # as it was
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{unchecked(3)}</p>" in shown[0]
    assert "Yahoo Finance returned no usable prices" in shown[0] and "later" in shown[0]
    assert "left out" not in shown[0]  # the assets are not blamed and not dropped
    # Nothing that is not a confirmed ticker is named, in the box or anywhere on the page.
    assert at.multiselect(key="assets").value == []
    for ticker in ["NVDA", "TSLA", "GOOGL"]:
        assert ticker not in page_and_box(at)
    assert all("assets" not in href for href in hrefs(at))

    at.slider(key="rf").set_value(2.0).run()  # another control: the assets stay in the address
    assert dict(at.query_params) == {"assets": "NVDA TSLA GOOGL", "rf": "2"}
    assert input_notices(at) == []


def test_the_link_shows_its_whole_selection_once_yahoo_answers_again(monkeypatch):
    down = open_at({"assets": "NVDA TSLA GOOGL"})
    assert down.multiselect(key="assets").value == []

    fake_yahoo(monkeypatch)  # Yahoo is back
    sys.modules["cache"].recent_prices.clear()  # the two minutes a failed download is kept
    again = open_at(dict(down.query_params))  # a reload of the address the app left alone

    assert again.multiselect(key="assets").value == ["NVDA", "TSLA", "GOOGL"]
    assert input_notices(again) == [] and len(method_columns(again)) == 5


def test_a_link_shows_what_the_saved_data_confirms_while_yahoo_does_not_answer():
    at = open_at({"assets": "AAPL NVDA TSLA"})

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL"]  # confirmed by the saved data
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}  # as it was
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{unchecked(2)}</p>" in shown[0]
    assert FALLBACK_NOTE in page_text(at)  # the data layer's own message for this situation
    for ticker in ["NVDA", "TSLA"]:
        assert ticker not in page_and_box(at)
    # The links of the page carry what is shown; the address keeps the link's selection.
    links = [href for href in hrefs(at) if "tab=methodology" in href]
    assert links and all("assets=AAPL&" in href for href in links)

    at.run()
    assert input_notices(at) == [] and dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}
    # Once the visitor changes the assets, the selection is theirs and the address follows it.
    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()
    assert dict(at.query_params) == {"assets": "AAPL MSFT"}


def test_a_message_beside_real_assets_is_nowhere_on_the_page_while_yahoo_is_down():
    at = open_at({"assets": MIXED})  # the tests' Yahoo: every call fails

    assert not at.exception
    assert at.multiselect(key="assets").value == THREE
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{unchecked(4)}</p>" in shown[0]
    everywhere = page_and_box(at)
    for word in ["YOUR", "ACCOUNT", "LOCKED", "CALL", "locked", "555", "0100", " removed:"]:
        assert word not in everywhere, word
    # The page is the one of the three real assets chosen by hand while Yahoo is down.
    mine = run_app()
    mine.multiselect(key="assets").set_value(THREE).run()
    assert FALLBACK_NOTE in page_text(mine)
    assert without_input_notices(at) == rows_shown(mine)
    assert "?assets=AAPL+MSFT+KO&amp;tab=methodology#limitations" in page_text(at)
    assert at.query_params["assets"] == "AAPL YOUR MSFT ACCOUNT KO LOCKED CALL-555-0100"


# Partial failures (the owner's question of 2 Dec): Yahoo answers for some assets of a link and
# not for others. What the data layer reports in each case, and what the page then does. An
# asset Yahoo knows (its lookup answered) but sent no prices for in this download is in
# `PriceData.unanswered`: the page treats it as in the no-answer case, held back and counted,
# never dropped. Only `dropped` without `unanswered` is a link's unusable asset.

GOOD = ["AAPL", "NVDA", "TSLA"]  # a link of three good assets, all known to this Yahoo


def data_for(tickers: list[str]):
    """What the data layer returns for these tickers under the stand-in in place."""
    end = date.today()
    return optimizer.data.get_prices(tickers, end - timedelta(days=5 * 365), end)


def test_a_lookup_that_fails_for_one_asset_of_a_link_drops_nothing(monkeypatch):
    yahoo_that_knows(monkeypatch, known=GOOD, no_lookup=["NVDA"])
    data = data_for(GOOD)
    # The data layer: the asset is kept, with type "unknown" and a warning that names it.
    assert data.dropped == [] and data.source == "yahoo"
    assert list(data.prices.columns) == GOOD and data.asset_types["NVDA"] == "unknown"
    assert [n.kind for n in data.notes] == ["warning"] and "NVDA" in data.notes[0].text

    at = open_at({"assets": " ".join(GOOD)})

    assert at.multiselect(key="assets").value == GOOD and input_notices(at) == []
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}
    assert data.notes[0].text in page_text(at)  # shown: the asset has prices, so it is real
    assert len(method_columns(at)) == 5


PARTIAL = {"an empty column": {"no_prices": ["NVDA"]}, "no column": {"no_column": ["NVDA"]}}


@pytest.mark.parametrize("how", list(PARTIAL))
def test_a_price_answer_without_one_good_asset_of_a_link_holds_it_back(monkeypatch, how):
    # The price request came back for AAPL and TSLA and with nothing for NVDA, which Yahoo
    # knows (a throttled or partial answer). NVDA is not shown or named, it is counted with
    # the notice that says to try again later, and the address keeps the link's selection.
    yahoo_that_knows(monkeypatch, known=GOOD, **PARTIAL[how])
    data = data_for(GOOD)
    assert data.dropped == ["NVDA"] and data.unanswered == ["NVDA"] and data.source == "yahoo"
    assert list(data.prices.columns) == ["AAPL", "TSLA"]

    at = open_at({"assets": " ".join(GOOD)})

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL", "TSLA"]
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{unchecked(1)}</p>" in shown[0]
    assert "left out" not in shown[0]  # not blamed, not dropped
    assert "NVDA" not in page_and_box(at)  # counted, never named
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}  # as it was
    links = [href for href in hrefs(at) if "tab=methodology" in href]
    assert links and all("assets=AAPL+TSLA&" in href for href in links)  # what is shown
    assert len(method_columns(at)) == 5

    at.run()  # the notice is said once; the address still keeps the link's selection
    assert input_notices(at) == [] and dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}

    yahoo_that_knows(monkeypatch, known=GOOD)  # Yahoo answers in full again
    sys.modules["cache"].recent_prices.clear()  # the two minutes a download is kept
    reloaded = open_at(dict(at.query_params))  # a partial answer is not kept for an hour
    assert reloaded.multiselect(key="assets").value == GOOD and input_notices(reloaded) == []


def test_an_unknown_asset_in_a_partial_answer_is_still_left_out(monkeypatch):
    yahoo_that_knows(monkeypatch, known=GOOD, no_prices=["NVDA"])
    link = ["AAPL", "NVDA", "ZZZZQQ", "TSLA"]
    data = data_for(link)
    assert data.dropped == ["NVDA", "ZZZZQQ"] and data.unanswered == ["NVDA"]

    at = open_at({"assets": " ".join(link)})

    assert at.multiselect(key="assets").value == ["AAPL", "TSLA"]
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1
    assert f"<li>{one_left_out()}</li>" in shown[0] and f"<li>{unchecked(1)}</li>" in shown[0]
    for ticker in ["NVDA", "ZZZZQQ"]:
        assert ticker not in page_and_box(at)
    # The unknown one is rewritten out of the address; the unanswered one stays.
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}
    assert len(method_columns(at)) == 5


def test_a_good_asset_whose_lookup_also_fails_is_still_counted_as_dropped(monkeypatch):
    # The data layer's limit: no prices and no lookup for NVDA cannot be told from a typo.
    yahoo_that_knows(monkeypatch, known=["AAPL", "TSLA"])
    data = data_for(GOOD)
    assert data.dropped == ["NVDA"] and data.unanswered == [] and data.source == "yahoo"

    at = open_at({"assets": " ".join(GOOD)})

    assert at.multiselect(key="assets").value == ["AAPL", "TSLA"]
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{one_left_out()}</p>" in shown[0]
    assert "NVDA" not in whole_page(at)
    assert dict(at.query_params) == {"assets": "AAPL TSLA"}  # rewritten without it


def test_a_typed_asset_yahoo_sent_no_prices_for_is_named_and_kept_in_the_address(monkeypatch):
    # As while Yahoo does not answer at all: a typed asset is named in the data notes, stays
    # in the box, and is not dropped from the address or the links, since it is retried. An
    # unknown one beside it is dropped for good and taken out of the box (H07).
    yahoo_that_knows(monkeypatch, known=GOOD, no_prices=["NVDA"])
    at = run_app()

    at.multiselect(key="assets").set_value(["AAPL", "NVDA", "ZZZZQQ", "TSLA"]).run()

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL", "NVDA", "TSLA"]
    text = page_text(at)
    assert "NVDA: Yahoo Finance sent no prices this time. Try again later." in text
    assert "ZZZZQQ removed" in text
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"} and input_notices(at) == []
    links = [href for href in hrefs(at) if "tab=methodology" in href]
    assert links and all("assets=AAPL+NVDA+TSLA&" in href for href in links)
    assert len(method_columns(at)) == 5


def test_a_price_request_that_times_out_drops_nothing_from_a_link(monkeypatch):
    yahoo_that_knows(monkeypatch, known=GOOD, download_fails=True)  # the lookups answer
    data = data_for(GOOD)
    # The data layer: the saved data stands in, and says so in its first field.
    assert data.source == "snapshot" and list(data.prices.columns) == ["AAPL"]
    assert data.dropped == ["NVDA", "TSLA"]

    at = open_at({"assets": " ".join(GOOD)})

    assert at.multiselect(key="assets").value == ["AAPL"]
    assert f"<p>{unchecked(2)}</p>" in notices(at, LINK_TITLE)[0]
    assert FALLBACK_NOTE in page_text(at) and "NVDA" not in page_and_box(at)
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"}  # as it was

    yahoo_that_knows(monkeypatch, known=GOOD)
    sys.modules["cache"].recent_prices.clear()
    reloaded = open_at(dict(at.query_params))  # a reload recovers the whole selection
    assert reloaded.multiselect(key="assets").value == GOOD and input_notices(reloaded) == []


def test_a_price_request_that_times_out_with_nothing_saved_drops_nothing_either(monkeypatch):
    yahoo_that_knows(monkeypatch, known=["NVDA", "TSLA"], download_fails=True)
    data = data_for(["NVDA", "TSLA"])
    assert data.prices.empty and data.source == "yahoo" and data.dropped == ["NVDA", "TSLA"]

    at = open_at({"assets": "NVDA TSLA"})

    assert at.multiselect(key="assets").value == []
    assert f"<p>{unchecked(2)}</p>" in notices(at, LINK_TITLE)[0]
    assert "NVDA" not in page_and_box(at) and dict(at.query_params) == {"assets": "NVDA TSLA"}


def test_typed_assets_stay_in_the_address_while_yahoo_does_not_answer():
    at = run_app()

    at.multiselect(key="assets").set_value(["AAPL", "NVDA", "TSLA"]).run()

    # Typed by the visitor: named with the reason, as before, and not dropped from the address.
    assert at.multiselect(key="assets").value == ["AAPL", "NVDA", "TSLA"]
    assert "NVDA removed" in page_text(at) and FALLBACK_NOTE in page_text(at)
    assert dict(at.query_params) == {"assets": "AAPL NVDA TSLA"} and input_notices(at) == []


def test_a_note_about_a_kept_asset_of_a_link_shows_as_it_does_for_a_typed_one(monkeypatch):
    fake_yahoo(monkeypatch)
    theirs = open_at({"assets": "AAPL MSFT BTC-USD"})
    mine = run_app()
    mine.multiselect(key="assets").set_value(["AAPL", "MSFT", "BTC-USD"]).run()

    assert input_notices(theirs) == [] and theirs.multiselect(key="assets").value[-1] == "BTC-USD"
    good_to_know = notices(theirs, "Good to know")
    assert len(good_to_know) == 1 and "Crypto" in good_to_know[0]  # the mixed-calendar note
    assert good_to_know == notices(mine, "Good to know")
    assert everything_shown(theirs) == everything_shown(mine, box_copies=False)


def test_the_example_in_a_link_makes_no_lookup_and_drops_nothing():
    at = open_at({"assets": " ".join(reversed(DEFAULT_PRESET))})

    assert NETWORK_CALLS == [] and input_notices(at) == []
    assert at.multiselect(key="assets").value == list(reversed(DEFAULT_PRESET))
    assert len(method_columns(at)) == 5


def test_a_message_in_punctuation_or_another_script_is_refused_whole():
    hostile = "call:555-0100! frozen_account <b>locked</b> a/b x&y (urgent) $$$ "
    hostile += "\u0431\u0430\u043d\u043a"  # a word in Cyrillic
    at = open_at({"assets": hostile})

    assert not at.exception
    assert at.multiselect(key="assets").value == []
    assert "Pick at least one asset" in page_text(at)
    assert f"<p>{several_refused(8)}</p>" in refused_notice(at)
    assert dict(at.query_params) == {"assets": ""}
    assert NETWORK_CALLS == []
    sent = everything_shown(at).lower()
    for word in ["555", "frozen", "locked", "x&amp;y", "urgent", "$$$", "\u0431\u0430"]:
        assert word not in sent, word
    assert at.session_state["assets"] == []


def test_a_word_of_three_thousand_characters_is_refused_before_any_lookup():
    long = "A" * 3000
    at = open_at({"assets": f"AAPL {long} MSFT"})

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL", "MSFT"]
    assert at.query_params["assets"] == "AAPL MSFT"
    assert f"<p>{ONE_REFUSED}</p>" in refused_notice(at)
    assert len(method_columns(at)) == 5  # the two tickers are used as usual
    for text in [asked_of_yahoo(), everything_shown(at), str(at.session_state["assets"])]:
        assert "AAAAA" not in text


def test_a_script_tag_as_a_ticker_is_refused_and_never_shown():
    at = open_at({"assets": SCRIPT})

    assert not at.exception
    assert at.multiselect(key="assets").value == []
    assert notices(at, LINK_TITLE) == [] and f"<p>{ONE_REFUSED}</p>" in refused_notice(at)
    assert "Pick at least one asset" in page_text(at) and NETWORK_CALLS == []
    sent = everything_shown(at).lower()
    assert "<script" not in sent and "&lt;script" not in sent and "alert(1)" not in sent


def test_typed_entries_that_are_not_tickers_are_refused_like_a_links():
    at = run_app()

    at.multiselect(key="assets").set_value(["aapl", "call:555-0100!", "msft <b>x</b>"]).run()

    assert not at.exception
    assert at.multiselect(key="assets").value == ["AAPL", "MSFT"]
    assert at.query_params["assets"] == "AAPL MSFT"
    assert f"<p>{several_refused(2)}</p>" in refused_notice(at)
    assert len(method_columns(at)) == 5
    for text in [asked_of_yahoo(), everything_shown(at)]:
        assert "555" not in text and "<b>x" not in text.lower() and "&lt;b" not in text.lower()

    at.run()
    assert notices(at, REFUSED_TITLE) == []  # said once
    # The same entries in a link give the same selection and the same notice.
    theirs = open_at({"assets": "aapl call:555-0100! msft <b>x</b>"})
    assert at.multiselect(key="assets").value == theirs.multiselect(key="assets").value
    assert f"<p>{several_refused(2)}</p>" in refused_notice(theirs)


def test_refused_entries_do_not_count_towards_the_limit_and_both_notices_can_show(monkeypatch):
    fake_yahoo(monkeypatch)  # a Yahoo that knows every ticker it is asked for
    at = open_at({"assets": " ".join(["a!b", *MANY[:30], "c?d"])})
    assert at.multiselect(key="assets").value == MANY[:30]
    assert f"<p>{several_refused(2)}</p>" in refused_notice(at)
    assert notices(at, LIMIT_TITLE) == []  # thirty tickers: within the limit

    over = open_at({"assets": " ".join(["a!b", *MANY[:31]])})
    assert over.multiselect(key="assets").value == MANY[:30]
    assert f"<p>{ONE_REFUSED}</p>" in refused_notice(over)
    assert len(notices(over, LIMIT_TITLE)) == 1


# The asset limit, for an address and for typed input alike.

MANY = [f"T{i:03d}" for i in range(200)]


def test_two_hundred_assets_in_an_address_become_the_first_thirty(monkeypatch):
    fake_yahoo(monkeypatch)  # a Yahoo that knows every ticker it is asked for
    at = open_at({"assets": " ".join(MANY)})

    assert not at.exception
    assert at.multiselect(key="assets").value == MANY[:30]
    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{link_limit_note(170)}</p>" in shown[0]
    assert notices(at, LINK_TITLE) == []
    assert at.query_params["assets"] == " ".join(MANY[:30])

    at.run()
    assert notices(at, LIMIT_TITLE) == []  # said once


def test_thirty_assets_are_within_the_limit(monkeypatch):
    fake_yahoo(monkeypatch)  # a Yahoo that knows every ticker it is asked for
    at = open_at({"assets": " ".join(MANY[:30])})

    assert at.multiselect(key="assets").value == MANY[:30]
    assert notices(at, LIMIT_TITLE) == []


def test_two_hundred_unknown_link_words_cost_thirty_lookups_and_cut_ones_are_counted():
    at = open_at({"assets": " ".join(MANY)})  # the tests' Yahoo answers for none of them

    assert not at.exception
    assert at.multiselect(key="assets").value == []
    assert f"<p>{unchecked(30)}</p>" in notices(at, LINK_TITLE)[0]
    assert len(NETWORK_CALLS) == 30 + 1  # the limit bounds the lookups: thirty and one request
    assert dict(at.query_params) == {"assets": " ".join(MANY[:30])}  # the first thirty, kept
    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{link_limit_note(170)}</p>" in shown[0]
    everything = page_and_box(at)
    for word in MANY:  # the thirty looked up and the 170 cut are named nowhere
        assert word not in everything


def test_typed_assets_over_the_limit_become_the_first_thirty():
    at = run_app()

    at.multiselect(key="assets").set_value(MANY[:31]).run()

    assert not at.exception
    assert at.multiselect(key="assets").value == MANY[:30]
    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{limit_note(MANY[30:31])}</p>" in shown[0]
    assert at.query_params["assets"] == " ".join(MANY[:30])


def test_a_thirty_first_and_a_thirty_second_asset_are_both_named():
    at = run_app()

    at.multiselect(key="assets").set_value(MANY[:32]).run()

    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{limit_note([MANY[30], MANY[31]])}</p>" in shown[0]


def test_a_link_past_the_limit_never_puts_its_words_on_the_page(monkeypatch):
    fake_yahoo(monkeypatch)  # a Yahoo that knows every ticker it is asked for
    real = ["AAPL", "MSFT", "KO", "JNJ", "XOM", "JPM", "PG", "WMT", "HD", "CVX"]
    first = real + [f"Q{i:02d}" for i in range(20)]
    words = ["BUYNOW", "SCAM", "CALLME", "WWW.X.CO"]
    at = open_at({"assets": " ".join(first + words)})

    assert not at.exception
    assert at.multiselect(key="assets").value == first
    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{link_limit_note(4)}</p>" in shown[0]
    everything = page_and_box(at)
    for word in words:
        assert word not in everything and word.lower() not in everything.lower()
    assert "Left out:" not in everything

    one = open_at({"assets": " ".join(first + ["BUYNOW"])})
    assert f"<p>{link_limit_note(1)}</p>" in notices(one, LIMIT_TITLE)[0]
    assert "BUYNOW" not in page_and_box(one)


def test_typing_after_a_link_past_the_limit_names_only_what_was_typed(monkeypatch):
    fake_yahoo(monkeypatch)
    at = open_at({"assets": " ".join([*MANY[:30], "BUYNOW", "SCAM"])})
    assert f"<p>{link_limit_note(2)}</p>" in notices(at, LIMIT_TITLE)[0]

    at.multiselect(key="assets").set_value([*MANY[:30], "IBM"]).run()
    shown = notices(at, LIMIT_TITLE)
    assert len(shown) == 1 and f"<p>{limit_note(['IBM'])}</p>" in shown[0]
    everything = page_and_box(at)
    assert "BUYNOW" not in everything and "SCAM" not in everything

    at.multiselect(key="assets").set_value([*MANY[:30], "IBM", "INTC"]).run()
    assert f"<p>{limit_note(['IBM', 'INTC'])}</p>" in notices(at, LIMIT_TITLE)[0]
    assert "BUYNOW" not in page_and_box(at)


def test_the_limit_is_one_number_in_one_place():
    run_app()
    sidebar = sys.modules["components.sidebar"]

    assert sidebar.MAX_ASSETS == 30
    assert sys.modules["labels"].assets_limit(sidebar.MAX_ASSETS, ["IBM"]) == (
        f"{LIMIT_SENTENCE} Left out: IBM."
    )
    # Nowhere else: the sentence takes the number, and the address module and Home ask for it.
    assert "30" not in sys.modules["labels"].ASSETS_LIMIT
    assert sys.modules["labels"].link_assets_limit(sidebar.MAX_ASSETS, 2) == link_limit_note(2)
    assert sys.modules["labels"].link_assets_limit(sidebar.MAX_ASSETS, 1) == link_limit_note(1)
    for name in ["Home.py", "components/address.py"]:
        assert "30" not in (HOME.parent / name).read_text(encoding="utf-8"), name


# Parameters the app does not own.


def test_foreign_parameters_are_kept():
    at = open_at({"utm_source": "newsletter", "rf": "2.5", "x": ["1", "2"]})
    assert not at.exception
    kept = {"utm_source": "newsletter", "x": ["1", "2"]}
    assert dict(at.query_params) == kept | {"rf": "2.5"}

    at.slider(key="max_weight").set_value(40).run()
    assert dict(at.query_params) == kept | {"rf": "2.5", "cap": "40"}

    at.slider(key="rf").set_value(DEFAULT_RF).run()
    assert dict(at.query_params) == kept | {"cap": "40"}


def test_the_tab_parameter_still_opens_the_methodology_tab():
    at = open_at({"tab": "methodology", "cap": "abc"})  # a write happens: the cap is dropped

    assert not at.exception
    assert dict(at.query_params) == {"tab": "methodology"}
    assert opening_index(at) == 6


# The open tab, the chart's two layers and the chosen volatility.

TAB_NAMES = ["Comparison", "Weights", "Risk", "Inputs", "Data", "Returns", "Methodology"]


def click_tab(at: AppTest, name: str) -> AppTest:
    """A click on a tab. AppTest has no click for tabs, so this sends what the browser sends:
    the tabs' new value beside every other widget's, which runs the tabs' callback."""
    containers = [
        n.proto.tab_container
        for n in at
        if type(n).__name__ == "Block" and n.proto is not None and n.proto.HasField("tab_container")
    ]
    assert len(containers) == 1 and containers[0].id  # an id: the tabs report their state
    states = at._tree.get_widget_states()
    state = states.widgets.add()
    state.id, state.string_value = containers[0].id, name
    return at._run(states)


def layers(at: AppTest) -> dict[str, tuple[bool, bool]]:
    """(ticked, disabled) for each layer checkbox beside the chart."""
    boxes = {
        name: at.checkbox(key=f"layer-{name}") for name in ["cloud", "line", "single", "target"]
    }
    return {name: (box.value, box.disabled) for name, box in boxes.items()}


OFF = {name: (False, False) for name in ["cloud", "line", "single", "target"]}
HELD = (True, True)  # the line beside a mix with cash: on, and not the visitor's to untick


def example_slider() -> tuple[float, float]:
    """Where the example's target slider opens and where it ends, in percent: the first step
    with a fully invested portfolio and the last step inside the package's range. Worked out
    here from the package and the saved prices, never typed: the saved data is refreshed
    every month, and only tests/test_example_figures.py pins its figures. The prices are read
    as the app reads them for the example, from the saved file alone: this runs when the
    tests are collected, before the fixture that keeps Yahoo out is in place."""
    saved = optimizer.data.saved_prices(list(DEFAULT_PRESET), 5).prices
    inputs = build_inputs(saved, DEFAULT_RF / 100, DEFAULTS["cap"] / 100)
    limits = target_risk_range(efficient_frontier(inputs, run_all(inputs)))
    top = math.floor(round(limits.highest * 1000, 9)) / 10
    return min(math.ceil(round(limits.fully_invested_from * 1000, 9)) / 10, top), top


EXAMPLE_DEFAULT, EXAMPLE_TOP = example_slider()
# Other positions on the example's slider, also from the package's range (test_app_tabs.py,
# `example_targets`): two with both answers, one above the maximum-Sharpe volatility, and a
# whole number of percent. As the address writes them: one decimal.
STEP, OTHER_STEP, HIGH_STEP, WHOLE_STEP = *TARGETS.two, TARGETS.fully, TARGETS.whole
STEP_TEXT, OTHER_TEXT, HIGH_TEXT = f"{STEP:.1f}", f"{OTHER_STEP:.1f}", f"{HIGH_STEP:.1f}"
WHOLE_TEXT, WHOLE_SHORT = f"{WHOLE_STEP:.1f}", f"{WHOLE_STEP:.0f}"  # "12.0" and "12"
ABOVE_THE_TOP = f"{EXAMPLE_TOP + 0.1:.1f}"  # one step past the slider's end


def target(at: AppTest) -> float | None:
    found = [s.value for s in at.slider if s.key == "target"]
    return found[0] if found else None


@pytest.mark.parametrize(
    ("value", "index", "written"),
    [
        ("weights", 1, "weights"),
        ("risk", 2, "risk"),
        ("inputs", 3, "inputs"),
        ("data", 4, "data"),
        ("Data", 4, "data"),
        ("returns", 5, "returns"),
        ("methodology", 6, "methodology"),
        ("Methodology", 6, "methodology"),
        ("WEIGHTS", 1, "weights"),
        ("comparison", 0, None),  # the default, spelled out
    ],
)
def test_the_tab_of_an_address_is_the_open_tab(value, index, written):
    at = open_at({"tab": value})

    assert not at.exception and not at.warning
    assert opening_index(at) == index
    assert input_notices(at) == []
    assert dict(at.query_params) == ({"tab": written} if written else {})
    assert controls(at) == DEFAULTS and layers(at) == OFF


def test_a_click_on_a_tab_writes_it_and_the_first_tab_takes_it_out():
    at = run_app()

    for name, written in [
        ("Weights", "weights"),
        ("Risk", "risk"),
        ("Data", "data"),
        ("Methodology", "methodology"),
    ]:
        click_tab(at, name)
        assert not at.exception
        assert opening_index(at) == TAB_NAMES.index(name)
        assert dict(at.query_params) == {"tab": written}
        at.run()  # a rerun for anything else keeps the tab open
        assert opening_index(at) == TAB_NAMES.index(name)
    at.slider(key="rf").set_value(2.0).run()  # and so does another control
    assert opening_index(at) == 6 and dict(at.query_params) == {"rf": "2", "tab": "methodology"}

    click_tab(at, "Comparison")
    assert opening_index(at) == 0 and dict(at.query_params) == {"rf": "2"}


@pytest.mark.parametrize(
    ("params", "ticked", "slider", "written"),
    [
        ({"cloud": "1"}, {"cloud": (True, False)}, None, None),
        ({"line": "1"}, {"line": (True, False)}, None, None),
        ({"single": "1"}, {"single": (True, False)}, None, None),
        ({"target": "auto"}, {"target": (True, False), "line": HELD}, EXAMPLE_DEFAULT, None),
        ({"target": STEP_TEXT}, {"target": (True, False), "line": HELD}, STEP, None),
        (
            {"target": WHOLE_SHORT},
            {"target": (True, False), "line": HELD},
            WHOLE_STEP,
            {"target": WHOLE_TEXT},
        ),
        ({"target": "0"}, {"target": (True, False), "line": HELD}, 0.0, {"target": "0.0"}),
        (
            {"target": f"{EXAMPLE_TOP:.1f}"},
            {"target": (True, False), "line": HELD},
            EXAMPLE_TOP,
            None,
        ),
        (
            {"cloud": "1", "line": "1", "single": "1", "target": HIGH_TEXT},
            {
                "cloud": (True, False),
                "line": HELD,
                "single": (True, False),
                "target": (True, False),
            },
            HIGH_STEP,
            None,
        ),
    ],
    ids=["cloud", "line", "single", "auto", "a step", "no decimal", "0", "top", "all four"],
)
def test_the_layers_of_an_address_are_on_the_chart(params, ticked, slider, written):
    at = open_at(params)

    assert not at.exception and not at.warning
    assert layers(at) == OFF | ticked
    assert target(at) == slider and type(target(at)) in (float, type(None))
    assert input_notices(at) == []
    assert dict(at.query_params) == (written or params)
    drawn = kinds(chart(at, "frontier"))
    assert ("cloud" in drawn) == ("cloud" in params)
    assert ("cml" in drawn) == ("line" in params or "target" in params)
    assert ("asset" in drawn) == ("single" in params)
    assert ("target" in drawn) == ("target" in params)
    assert bool(cards(at)) == ("target" in params)
    assert controls(at) == DEFAULTS and opening_index(at) == 0


def test_each_layer_writes_its_parameter_and_unticking_takes_it_out():
    at = run_app()

    tick(at, "cloud")
    assert dict(at.query_params) == {"cloud": "1"}
    tick(at, "line")
    assert dict(at.query_params) == {"cloud": "1", "line": "1"}
    tick(at, "single")
    assert dict(at.query_params) == {"cloud": "1", "line": "1", "single": "1"}
    at.checkbox(key="layer-cloud").uncheck().run()
    at.checkbox(key="layer-line").uncheck().run()
    assert dict(at.query_params) == {"single": "1"}
    at.checkbox(key="layer-single").uncheck().run()
    assert dict(at.query_params) == {}

    tick(at, "target")
    assert dict(at.query_params) == {"target": "auto"} and target(at) == EXAMPLE_DEFAULT
    at.slider(key="target").set_value(HIGH_STEP).run()
    assert dict(at.query_params) == {"target": HIGH_TEXT}
    at.slider(key="target").set_value(WHOLE_STEP).run()
    assert dict(at.query_params) == {"target": WHOLE_TEXT}  # always one decimal
    assert WHOLE_TEXT.endswith(".0")
    at.slider(key="target").set_value(EXAMPLE_DEFAULT).run()
    # Moved there: the visitor's now.
    assert dict(at.query_params) == {"target": f"{EXAMPLE_DEFAULT:.1f}"}
    at.checkbox(key="layer-target").uncheck().run()
    assert dict(at.query_params) == {} and not at.exception


def single_assets(at: AppTest) -> list[dict]:
    return [t for t in chart(at, "frontier")["data"] if t["meta"]["kind"] == "asset"]


def test_with_one_asset_the_single_assets_box_stays_and_adds_nothing(monkeypatch):
    # The one asset is the chart's single point already: like the random portfolios, the box
    # stays ticked and in the address, and the chart, its legend and its notes leave it out.
    fake_yahoo(monkeypatch)
    at = open_at({"assets": "NVDA", "single": "1"})
    labels = sys.modules["labels"]

    assert not at.exception and notices(at, LINK_TITLE) == []
    assert layers(at) == OFF | {"single": (True, False)}
    assert dict(at.query_params) == {"assets": "NVDA", "single": "1"}
    assert single_assets(at) == []
    assert labels.LAYER_SINGLE not in legend(at, 0)
    assert labels.SINGLE_NOTE not in page_text(at)


def test_thirty_single_assets_are_dots_with_their_tickers_in_hover_only(monkeypatch):
    fake_yahoo(monkeypatch)
    tickers = [f"T{chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(30)]
    at = open_at({"assets": " ".join(tickers), "single": "1"})

    assert not at.exception
    (trace,) = single_assets(at)
    assert len(trace["customdata"]) == 30 and trace["text"] == [""] * 30
    # No name for a ticker the data layer has none for: the ticker alone, never a guess.
    assert [row[0] for row in trace["customdata"]] == [f"<b>{t}</b>" for t in tickers]


def test_the_line_held_on_by_the_slider_is_not_written_as_the_visitors_choice():
    at = tick(run_app(), "target")  # a mix with cash: the line is on and its checkbox held
    assert layers(at)["line"] == HELD
    assert dict(at.query_params) == {"target": "auto"}
    at.checkbox(key="layer-target").uncheck().run()
    assert layers(at) == OFF and dict(at.query_params) == {}

    tick(at, "line", "target")  # their own line first, then the slider
    assert layers(at)["line"] == HELD
    assert dict(at.query_params) == {"line": "1", "target": "auto"}
    at.checkbox(key="layer-target").uncheck().run()
    assert layers(at) == OFF | {"line": (True, False)}  # what they had comes back
    assert dict(at.query_params) == {"line": "1"}

    # The same from a link, with and without the visitor's own line.
    for own in [{}, {"line": "1"}]:
        theirs = open_at(own | {"target": OTHER_TEXT})
        assert layers(theirs)["line"] == HELD and "cml" in kinds(chart(theirs, "frontier"))
        assert dict(theirs.query_params) == own | {"target": OTHER_TEXT}
        theirs.checkbox(key="layer-target").uncheck().run()
        assert layers(theirs) == OFF | ({"line": (True, False)} if own else {})
        assert dict(theirs.query_params) == own
        assert ("cml" in kinds(chart(theirs, "frontier"))) == bool(own)


@pytest.mark.parametrize(
    ("params", "named"),
    [
        ({"tab": "nothing"}, "the open tab"),
        ({"tab": ""}, "the open tab"),
        ({"tab": SCRIPT}, "the open tab"),
        ({"cloud": "yes"}, "the random portfolios"),
        ({"cloud": "0"}, "the random portfolios"),
        ({"cloud": ""}, "the random portfolios"),
        ({"line": "2"}, "the capital market line"),
        ({"line": "true"}, "the capital market line"),
        ({"single": "yes"}, "the single assets"),
        ({"single": "0"}, "the single assets"),
        ({"single": ""}, "the single assets"),
        ({"target": "-3"}, "the target volatility"),
        ({"target": "abc"}, "the target volatility"),
        ({"target": "15.25"}, "the target volatility"),  # between two steps of the slider
        ({"target": "12.34"}, "the target volatility"),
        ({"target": "Auto"}, "the target volatility"),
        ({"target": ""}, "the target volatility"),
        ({"target": "1e1"}, "the target volatility"),
        ({"target": "9" * 5000}, "the target volatility"),
        ({"target": SCRIPT}, "the target volatility"),
    ],
    ids=lambda value: (
        "&".join(f"{k}={v[:12]}" for k, v in value.items()) if isinstance(value, dict) else ""
    ),
)
def test_an_unusable_tab_layer_or_target_falls_back_with_the_notice(params, named):
    at = open_at(params)

    assert not at.exception and not at.warning
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1 and f"<p>{escape(link_sentence(named))}</p>" in shown[0]
    assert controls(at) == DEFAULTS and layers(at) == OFF and target(at) is None
    assert opening_index(at) == 0 and len(method_columns(at)) == 5
    assert dict(at.query_params) == {}
    for value in params.values():
        if len(value) > 2:
            assert value not in shown[0] and escape(value) not in shown[0]
    assert "<script" not in everything_shown(at).lower()

    at.run()
    assert notices(at, LINK_TITLE) == []  # said once


@pytest.mark.parametrize(
    "asked", [ABOVE_THE_TOP, "99", "99.9", "1000"], ids=["one step above", "99", "99.9", "1000"]
)
def test_a_target_outside_this_selections_range_goes_back_to_the_default_with_the_notice(asked):
    # Only known once the prices are loaded and the frontier is computed: the example's slider
    # ends at EXAMPLE_TOP.
    assert float(asked) > EXAMPLE_TOP
    at = open_at({"target": asked})

    assert not at.exception and not at.warning
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1
    assert f"<p>{escape(link_sentence('the target volatility'))}</p>" in shown[0]
    assert asked not in shown[0]
    # The notice is above the results, where the others are.
    page = [m.value for m in at.markdown]
    assert page.index(shown[0]) < next(i for i, v in enumerate(page) if 'class="po-table"' in v)
    # The layer the link asked for stays on, following its default.
    assert layers(at) == OFF | {"target": (True, False), "line": HELD}
    assert target(at) == EXAMPLE_DEFAULT and at.slider(key="target").max == EXAMPLE_TOP
    assert set(cards(at)) == {"Mix with cash", "Fully invested"}
    assert dict(at.query_params) == {"target": "auto"}

    at.run()
    assert notices(at, LINK_TITLE) == [] and dict(at.query_params) == {"target": "auto"}


def test_early_and_late_unusable_values_share_one_notice_in_the_tables_order():
    at = open_at({"tab": "zzz", "target": "99", "rf": "x", "cloud": "1"})

    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1
    names = ["the risk-free rate", "the target volatility", "the open tab"]
    assert f"<p>{escape(link_sentence(*names))}</p>" in shown[0]
    assert dict(at.query_params) == {"cloud": "1", "target": "auto"}
    assert layers(at)["cloud"] == (True, False)


def test_a_target_a_change_of_selection_puts_out_of_range_is_written_as_auto():
    at = tick(run_app(), "target")
    top = at.slider(key="target").max  # the example opens at 100%: the longest line
    at.slider(key="target").set_value(top).run()
    assert top == EXAMPLE_TOP
    assert dict(at.query_params) == {"target": f"{top:.1f}"}

    at.slider(key="max_weight").set_value(12).run()  # a shorter line: that target is gone

    assert not at.exception
    assert at.slider(key="target").max < top
    assert dict(at.query_params) == {"cap": "12", "target": "auto"}
    assert input_notices(at) == []  # the visitor's own change, not a link's value

    # The same target in a link to the shorter line is a link's value: it gets the notice.
    theirs = open_at({"cap": "12", "target": f"{top:.1f}"})
    assert len(notices(theirs, LINK_TITLE)) == 1
    assert dict(theirs.query_params) == {"cap": "12", "target": "auto"}
    assert target(theirs) == target(at)


def test_the_tab_the_layers_and_the_target_survive_the_states_without_results():
    at = tick(run_app(), "cloud", "target")
    at.slider(key="target").set_value(STEP).run()
    click_tab(at, "Weights")
    mine = {"cloud": "1", "target": STEP_TEXT, "tab": "weights"}
    assert dict(at.query_params) == mine

    at.slider(key="max_weight").set_value(5).run()  # the cap warning: no tabs are drawn
    assert len(at.tabs) == 0 and "cannot be met with 10 assets" in page_text(at)
    assert dict(at.query_params) == {"cap": "5"} | mine
    at.run()
    assert dict(at.query_params) == {"cap": "5"} | mine

    at.slider(key="max_weight").set_value(30).run()  # results again
    assert opening_index(at) == 1 and target(at) == STEP
    assert layers(at) == OFF | {"cloud": (True, False), "target": (True, False), "line": HELD}
    assert dict(at.query_params) == {"cap": "30"} | mine

    at.multiselect(key="assets").set_value([]).run()  # an empty selection
    assert len(at.tabs) == 0 and "Pick at least one asset" in page_text(at)
    assert dict(at.query_params) == {"assets": "", "cap": "30"} | mine

    at.multiselect(key="assets").set_value(list(DEFAULT_PRESET)).run()
    assert not at.exception
    assert opening_index(at) == 1 and target(at) == STEP
    assert dict(at.query_params) == {"cap": "30"} | mine


def test_an_address_that_opens_on_a_state_without_results_keeps_its_tab_and_layers():
    shared = {"cap": "5", "cloud": "1", "line": "1", "target": STEP_TEXT, "tab": "methodology"}
    at = open_at(shared)

    assert not at.exception and len(at.tabs) == 0
    assert input_notices(at) == []
    assert dict(at.query_params) == shared

    at.slider(key="max_weight").set_value(30).run()

    assert opening_index(at) == 6 and target(at) == STEP
    assert layers(at) == OFF | {"cloud": (True, False), "line": HELD, "target": (True, False)}
    assert dict(at.query_params) == shared | {"cap": "30"}


def test_back_and_forward_restore_the_tab_and_the_layers():
    at = tick(run_app(), "cloud")
    click_tab(at, "Weights")
    first = dict(at.query_params)
    tick(at, "target")
    at.slider(key="target").set_value(OTHER_STEP).run()
    click_tab(at, "Comparison")
    last = dict(at.query_params)
    assert first == {"cloud": "1", "tab": "weights"}
    assert last == {"cloud": "1", "target": OTHER_TEXT}

    def go_to(params: dict) -> None:
        for name in list(at.query_params):
            del at.query_params[name]
        for name, value in params.items():
            at.query_params[name] = value
        at.run()

    go_to(first)
    assert opening_index(at) == 1 and layers(at) == OFF | {"cloud": (True, False)}
    assert dict(at.query_params) == first

    go_to({})
    assert opening_index(at) == 0 and layers(at) == OFF and dict(at.query_params) == {}

    go_to(last)
    assert opening_index(at) == 0 and target(at) == OTHER_STEP
    assert layers(at) == OFF | {"cloud": (True, False), "line": HELD, "target": (True, False)}
    assert dict(at.query_params) == last and input_notices(at) == []


# A shared address gives the same page as the same selection made by hand.


def whole_view(at: AppTest) -> dict:
    """What a visitor sees of a selection: the controls, the answer, the table, the open tab,
    the chart with its layers and legend, and the chosen volatility with its cards."""
    return {
        "controls": controls(at),
        "answer": [m.value for m in at.markdown if "po-answer__text" in m.value],
        "table": table_markup(at),
        "tab": opening_index(at),
        "layers": layers(at),
        "chart": chart(at, "frontier"),
        "legend": legend(at, 0),
        "target": target(at),
        "cards": cards(at),
        "growth": chart(at, "growth"),
    }


def test_a_full_address_gives_the_same_view_as_the_same_choices_made_by_hand():
    mine = run_app()
    mine.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "JPM", "XOM"]).run()
    mine.button_group[0].set_value("3 years").run()
    mine.slider(key="rf").set_value(2.35).run()
    mine.slider(key="max_weight").set_value(45).run()
    mine.checkbox(key="pick-risk_parity").uncheck().run()
    mine.radio(key="covariance").set_value("ledoit_wolf").run()
    tick(mine, "cloud", "line", "single", "target")
    slider = mine.slider(key="target")
    chosen = round(slider.max - 1.0, 1)
    assert slider.min < chosen < slider.max and chosen != slider.value
    slider.set_value(chosen).run()
    mine.checkbox(key="growth-log").check().run()
    click_tab(mine, "Weights")
    assert not mine.exception
    shared = dict(mine.query_params)
    assert shared["scale"] == "log"
    names = [p.name for p in address().PARAMS if p.name not in ("from", "to")]
    assert list(shared) == names  # every parameter, in the table's order
    assert shared["target"] == f"{chosen:.1f}" and shared["tab"] == "weights"

    theirs = open_at(shared)

    assert not theirs.exception and not theirs.warning and input_notices(theirs) == []
    assert whole_view(theirs) == whole_view(mine)
    view = whole_view(theirs)
    assert view["tab"] == 1 and view["target"] == chosen and len(view["cards"]) >= 1
    assert view["layers"] == OFF | {
        "cloud": (True, False),
        "line": HELD,
        "single": (True, False),
        "target": (True, False),
    }
    assert {"cloud", "cml", "asset", "target"} <= set(kinds(view["chart"]))
    assert view["table"] != "" and view["answer"] != []
    assert dict(theirs.query_params) == shared


def test_a_shared_address_gives_the_same_results_as_the_selection_made_by_hand():
    mine = run_app()
    mine.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "JPM", "XOM"]).run()
    mine.button_group[0].set_value("3 years").run()
    mine.slider(key="rf").set_value(2.35).run()
    mine.slider(key="max_weight").set_value(45).run()
    mine.checkbox(key="pick-risk_parity").uncheck().run()
    mine.radio(key="covariance").set_value("ledoit_wolf").run()
    assert not mine.exception and len(method_columns(mine)) == 4
    shared = dict(mine.query_params)
    assert set(shared) == {"assets", "period", "rf", "cap", "methods", "cov"}

    theirs = open_at(shared)

    assert not theirs.exception and input_notices(theirs) == []
    assert controls(theirs) == controls(mine)
    assert table_markup(theirs) == table_markup(mine) != ""
    answer = [m.value for m in mine.markdown if "po-answer__text" in m.value]
    assert [m.value for m in theirs.markdown if "po-answer__text" in m.value] == answer != []
    assert dict(theirs.query_params) == shared


def test_shared_exact_dates_give_the_same_results():
    mine = run_app()
    mine.checkbox(key="exact_dates").check().run()
    mine.date_input(key="end").set_value(SAVED)
    mine.date_input(key="start").set_value(SAVED - timedelta(days=500)).run()
    assert len(method_columns(mine)) == 5

    theirs = open_at(dict(mine.query_params))

    assert table_markup(theirs) == table_markup(mine) != ""
    assert [m.value for m in theirs.markdown if "po-meta" in m.value] == [
        m.value for m in mine.markdown if "po-meta" in m.value
    ]


# Back and Forward: the browser hands the session an address it did not just write.


def test_back_and_forward_restore_the_earlier_selection():
    at = run_app()
    at.button(key="latest_button").click().run()
    at.slider(key="rf").set_value(2.0).run()
    first = dict(at.query_params)
    at.slider(key="max_weight").set_value(45).run()
    at.checkbox(key="pick-max_sharpe").uncheck().run()
    at.multiselect(key="assets").set_value(THREE).run()
    last = dict(at.query_params)
    assert first == {"rf": "2"} and set(last) == {"rf", "cap", "methods", "assets"}

    def go_to(params: dict) -> None:  # what Back or Forward does: same session, another address
        for name in list(at.query_params):
            del at.query_params[name]
        for name, value in params.items():
            at.query_params[name] = value
        at.run()

    go_to(first)
    assert not at.exception
    assert controls(at) == DEFAULTS | {"rf": 2.0}  # the cap follows the assets again
    assert dict(at.query_params) == first

    go_to({})  # back to where the visit started
    assert controls(at) == DEFAULTS
    assert dict(at.query_params) == {}
    assert at.session_state["latest"] is True  # not in the address, so kept for the visit
    assert column_names(at) == METHOD_NAMES

    go_to(last)  # forward again
    assert controls(at) == DEFAULTS | {
        "assets": THREE,
        "rf": 2.0,
        "cap": 45,
        "methods": [k for k in KEYS if k != "max_sharpe"],
    }
    assert dict(at.query_params) == last
    assert input_notices(at) == []


# The parser and the formatter on their own.


def test_parse_gives_values_the_controls_could_have_produced():
    run_app()
    found, unusable = address().parse(
        {
            "assets": "aapl,msft  ko AAPL",
            "period": "dates",
            "from": "2020-01-02",
            "to": "2024-12-31",
            "rf": "4.350",
            "cap": "25",
            "methods": "max_sharpe,equal_weight max_sharpe",
            "cov": "ledoit_wolf",
            "cloud": "1",
            "line": "1",
            "target": "015.20",
            "scale": "log",
            "tab": "METHODOLOGY",
            "latest": "1",  # not the app's: not read
        }
    )

    assert unusable == []
    assert found == {
        "assets": ["AAPL", "MSFT", "KO"],
        "period": "Exact dates",
        "from": date(2020, 1, 2),
        "to": date(2024, 12, 31),
        "rf": 4.35,
        "cap": 25,
        "methods": ["equal_weight", "max_sharpe"],
        "cov": "ledoit_wolf",
        "cloud": True,
        "line": True,
        "target": 152,  # in slider steps, as the Comparison tab keeps it
        "scale": True,
        "tab": "Methodology",
    }
    assert address().query(found) == {
        "assets": "AAPL MSFT KO",
        "period": "dates",
        "from": "2020-01-02",
        "to": "2024-12-31",
        "rf": "4.35",
        "cap": "25",
        "methods": "equal_weight max_sharpe",
        "cov": "ledoit_wolf",
        "cloud": "1",
        "line": "1",
        "target": "15.2",
        "scale": "log",
        "tab": "methodology",
    }
    assert address().parse({"target": "auto"}) == ({"target": "auto"}, [])
    assert address().query({"target": "auto"}) == {"target": "auto"}


def test_parse_reports_names_and_never_raises():
    run_app()
    hostile = ["", " ", "x", SCRIPT, "nan", "inf", "-0", "1e309", "٣", "²", "\x00", "9" * 9000]

    for param in address().PARAMS:
        for raw in hostile:
            found, unusable = address().parse({"period": "dates", param.name: raw})
            assert set(unusable) <= set(sys.modules["labels"].LINK_CONTROLS)
            assert set(found) | set(unusable) >= ({param.name} if param.name != "period" else set())
    assert address().parse({}) == ({}, [])
    assert address().parse({"assets": ""}) == ({"assets": []}, [])
    assert address().parse({"assets": " ".join(MANY)})[0]["assets"] == MANY  # the limit is put
    # Only what looks like a ticker comes out of the parser, whatever goes in.
    looks_like_ticker = sys.modules["components.sidebar"].looks_like_ticker
    for raw in [*hostile, *NOT_TICKERS, " ".join(NOT_TICKERS), "aapl " + SCRIPT + " msft"]:
        found, unusable = address().parse({"assets": raw})
        assert unusable == [] and all(looks_like_ticker(t) for t in found["assets"])
    assert address().parse({"assets": "aapl " + SCRIPT + " msft"})[0]["assets"] == ["AAPL", "MSFT"]


def test_every_value_of_the_two_sliders_round_trips_exactly():
    run_app()
    sidebar = sys.modules["components.sidebar"]
    params = {p.name: p for p in address().PARAMS}

    steps = round((sidebar.RF_MAX - sidebar.RF_MIN) / sidebar.RF_STEP)
    for step in range(steps + 1):
        value = round(sidebar.RF_MIN + step * sidebar.RF_STEP, 2)  # as the slider gives it
        written = params["rf"].show(value)
        assert params["rf"].parse(written) == value
        assert written == written.strip() and "e" not in written
    for value in range(sidebar.CAP_MIN, sidebar.CAP_MAX + 1, sidebar.CAP_STEP):
        assert params["cap"].parse(params["cap"].show(value)) == value
    for bad in ["4.33", "4.351", "0.049999999999", "10.05", "-0.05", "+1", " 1", "1 ", "1,5", "."]:
        with pytest.raises(ValueError):
            params["rf"].parse(bad)
    for bad in ["4", "101", "30.5", "3e1", "0x1E", "", "thirty"]:
        with pytest.raises(ValueError):
            params["cap"].parse(bad)


LONG_NUMBERS = {  # review C2: each was read as the step beside it, 28 digits in
    "cap": ["29." + "9" * 35, "30." + "0" * 35 + "1", "0" * 30 + "30", "30." + "0" * 30],
    "rf": ["4.15" + "0" * 32 + "1", "4.1" + "9" * 35, "0" * 30 + "4.15", "4.150000000000"],
    "target": ["12.2" + "9" * 34, "12.3" + "0" * 33 + "1", "0" * 30 + "12.3", "12.3000000000"],
}


@pytest.mark.parametrize("name", list(LONG_NUMBERS))
def test_a_number_too_long_to_be_a_slider_value_is_refused_not_rounded(name):
    run_app()
    param = {p.name: p for p in address().PARAMS}[name]

    assert address().NUMBER_MAX == 12
    for raw in LONG_NUMBERS[name]:
        assert len(raw) > address().NUMBER_MAX
        with pytest.raises(ValueError):
            param.parse(raw)
        assert address().parse({name: raw}) == ({}, [name])
    # Every form a control writes, and the same with spare zeros, is far inside the length.
    for raw in ["30", "030", "4.15", "04.150", "10", "12.3", "012.30", "1000", "1000.0"]:
        assert len(raw) <= address().NUMBER_MAX // 2
    assert param.parse({"cap": "030", "rf": "04.150", "target": "012.30"}[name]) in (30, 4.15, 123)


def test_a_long_number_in_an_address_gets_the_notice_and_the_default():
    at = open_at({"cap": "29." + "9" * 35, "rf": "4.15" + "0" * 32 + "1"})

    assert not at.exception
    shown = notices(at, LINK_TITLE)
    assert len(shown) == 1
    names = ["the risk-free rate", "the max weight per asset"]
    assert f"<p>{escape(link_sentence(*names))}</p>" in shown[0]
    assert controls(at) == DEFAULTS and dict(at.query_params) == {}


def test_every_period_estimator_and_method_has_a_code_that_round_trips():
    run_app()
    sidebar = sys.modules["components.sidebar"]
    params = {p.name: p for p in address().PARAMS}

    codes = [params["period"].show(label) for label in sidebar.PERIODS]
    assert codes == ["3y", "5y", "10y", "dates"]
    assert [params["period"].parse(code) for code in codes] == list(sidebar.PERIODS)
    for key in sidebar.COVARIANCE:
        assert params["cov"].parse(params["cov"].show(key)) == key
    for count in range(1, len(KEYS) + 1):
        chosen = KEYS[:count]
        assert params["methods"].parse(params["methods"].show(chosen)) == chosen
    assert [p.name for p in address().PARAMS] == [
        "assets",
        "period",
        "from",
        "to",
        "rf",
        "cap",
        "methods",
        "cov",
        "cloud",
        "line",
        "single",
        "target",
        "scale",
        "tab",
    ]
    scale = params["scale"]
    assert scale.parse(scale.show(True)) is True and scale.show(True) == "log"
    for raw in ["LOG", "Log", "linear", "lin", "1", "", " log", "log ", SCRIPT]:
        with pytest.raises(ValueError):
            scale.parse(raw)


def test_every_step_of_a_target_slider_round_trips_exactly():
    run_app()
    target = {p.name: p for p in address().PARAMS}["target"]

    for steps in range(0, 3001):  # 0.0% to 300.0%, far past any slider of the example
        written = target.show(steps)
        assert target.parse(written) == steps and type(target.parse(written)) is int
        assert written == f"{steps // 10}.{steps % 10}"
    assert target.parse("15") == 150 and target.parse("15.20") == 152
    assert target.parse(target.show("auto")) == "auto"
    bad = ["-3", "abc", "15.25", "15.249999999", "1000.1", "+1", "1e1", " 15", "15 ", "1,5"]
    for raw in [*bad, "nan", "inf", "", ".", "Auto", "AUTO", "9" * 5000, SCRIPT]:
        with pytest.raises(ValueError):
            target.parse(raw)
    for name in ["cloud", "line"]:
        layer = {p.name: p for p in address().PARAMS}[name]
        assert layer.parse(layer.show(True)) is True
        for raw in ["0", "yes", "true", "2", "", "11", " 1", SCRIPT]:
            with pytest.raises(ValueError):
                layer.parse(raw)


# The wording.


def test_the_notice_sentences_are_plain_single_sentences():
    run_app()
    labels = sys.modules["labels"]

    assert labels.LINK_NOTICE_TITLE == LINK_TITLE and labels.ASSETS_LIMIT_TITLE == LIMIT_TITLE
    assert labels.link_dropped(["rf"]) == link_sentence("the risk-free rate")
    assert labels.link_dropped(["period", "from", "cov"]) == link_sentence(
        "the period", "the start date", "the covariance estimator"
    )
    assert labels.link_assets_left_out(1) == one_left_out()
    assert labels.link_assets_left_out(6) == several_left_out(6)
    assert labels.link_assets_unchecked(1) == unchecked(1)
    assert labels.link_assets_unchecked(3) == unchecked(3)
    for text in [unchecked(1), unchecked(3)]:  # two short sentences: what, then what to do
        first, second = text.split(". ")
        assert one_sentence(first + ".") and second == "Check the link or try again later."
        assert "\u2014" not in text
    for sentence in [
        one_left_out(),
        several_left_out(2),
        labels.link_dropped(["rf"]),
        labels.link_dropped(["rf", "cap"]),
        LIMIT_SENTENCE,
        labels.assets_refused(1),
        labels.assets_refused(2),
    ]:
        assert one_sentence(sentence)
        assert "\u2014" not in sentence
    assert "—" not in labels.assets_limit(30, ["IBM", "KO"])  # two sentences by design
    assert "—" not in labels.link_assets_limit(30, 2)
    assert labels.ASSETS_REFUSED_TITLE == REFUSED_TITLE
    assert labels.assets_refused(1) == ONE_REFUSED
    assert labels.assets_refused(7) == several_refused(7)
    # Every parameter that can be unusable has a name for the notice (assets never are).
    assert set(labels.LINK_CONTROLS) == {p.name for p in address().PARAMS} - {"assets"}


# T02 (merge H): a click made while the previous run was still drawing travels with the
# browser's old address. A control that changed since the last run wins over that address.


def with_stale_address(at: AppTest, params: dict) -> None:
    """The next run starts with this address, the one the browser still had when the visitor
    clicked, and not the one the last run wrote."""
    for name in list(at.query_params):
        del at.query_params[name]
    for name, value in params.items():
        at.query_params[name] = value


def test_a_quick_second_click_on_the_period_wins_over_the_address_it_carried():
    at = run_app()
    buttons = lambda: next(w for w in at.button_group if w.key == "period_buttons")  # noqa: E731
    buttons().set_value("10 years").run()
    assert dict(at.query_params) == {"period": "10y"}

    with_stale_address(at, {})  # the browser had not yet received ?period=10y
    buttons().set_value("3 years").run()

    assert not at.exception
    assert buttons().value == "3 years"
    assert dict(at.query_params) == {"period": "3y"}


def test_a_second_press_on_the_period_just_chosen_does_not_undo_it():
    """C02 (fourth review): a quick second press on the option just chosen clears the control,
    and the app puts the period back. That run carries the address the browser had before the
    first press; it must not be read as navigation, or the old period comes back."""
    at = run_app()
    buttons = lambda: next(w for w in at.button_group if w.key == "period_buttons")  # noqa: E731
    buttons().set_value("10 years").run()
    assert dict(at.query_params) == {"period": "10y"}

    with_stale_address(at, {})  # the browser had not yet received ?period=10y
    buttons().set_value(None).run()  # the second press on "10 years"

    assert not at.exception
    assert buttons().value == "10 years"
    assert dict(at.query_params) == {"period": "10y"}
    assert "29 Nov 2016" in " ".join(m.value for m in at.markdown)  # ten years of the example

    with_stale_address(at, {"period": "10y"})  # and again, with the address now in step
    buttons().set_value(None).run()
    assert buttons().value == "10 years" and dict(at.query_params) == {"period": "10y"}


def test_a_quick_third_press_on_the_cap_slider_wins_over_the_address_it_carried():
    at = run_app()
    at.slider(key="max_weight").set_value(31).run()
    older = dict(at.query_params)
    at.slider(key="max_weight").set_value(32).run()
    assert older == {"cap": "31"} and dict(at.query_params) == {"cap": "32"}

    with_stale_address(at, older)
    at.slider(key="max_weight").set_value(33).run()

    assert not at.exception
    assert at.slider(key="max_weight").value == 33
    assert dict(at.query_params) == {"cap": "33"}


def test_any_control_counts_not_only_those_the_address_owns():
    at = run_app()
    at.slider(key="rf").set_value(2.0).run()
    with_stale_address(at, {})
    at.checkbox(key="exact_dates").check().run()  # a control with an address parameter of its own

    assert at.checkbox(key="exact_dates").value is True
    assert at.slider(key="rf").value == 2.0  # the stale address would have put it back to 4.15
    assert dict(at.query_params)["rf"] == "2"


def test_back_and_forward_still_apply_the_address_when_no_control_changed():
    at = run_app()
    at.slider(key="max_weight").set_value(45).run()
    at.slider(key="rf").set_value(2.0).run()
    now = dict(at.query_params)
    assert now == {"cap": "45", "rf": "2"}

    with_stale_address(at, {"cap": "45"})  # Back: another address, no widget touched
    at.run()
    assert at.slider(key="rf").value == DEFAULT_RF and at.slider(key="max_weight").value == 45
    assert dict(at.query_params) == {"cap": "45"}

    with_stale_address(at, now)  # Forward
    at.run()
    assert at.slider(key="rf").value == 2.0
    assert dict(at.query_params) == now


def test_a_first_load_by_link_applies_the_address():
    at = open_at({"period": "3y", "cap": "45"})

    assert not at.exception
    assert next(w for w in at.button_group if w.key == "period_buttons").value == "3 years"
    assert at.slider(key="max_weight").value == 45
    assert dict(at.query_params) == {"period": "3y", "cap": "45"}


def test_a_click_that_stops_the_slow_first_run_of_a_link_wins_too(monkeypatch):
    # The first run of a link is the slowest. A click that interrupts it arrives before the run
    # reached `write()`, so the session has no snapshot unless `read()` took one (T02, second
    # review). The run is stopped here by an error just before write().
    run_app()  # loads the modules, so one of them can be patched before the link opens
    sidebar = sys.modules["components.sidebar"]
    real = sidebar.remember_assets

    def stop() -> None:
        raise RuntimeError("the run was stopped before write()")

    monkeypatch.setattr(sidebar, "remember_assets", stop)
    at = AppTest.from_file(str(HOME), default_timeout=60)
    at.query_params["cap"] = "45"
    at.run()
    assert at.exception and at.slider(key="max_weight").value == 45
    assert dict(at.query_params) == {"cap": "45"}  # write() never ran

    monkeypatch.setattr(sidebar, "remember_assets", real)
    at.slider(key="max_weight").set_value(50).run()

    assert not at.exception
    assert at.slider(key="max_weight").value == 50
    assert dict(at.query_params) == {"cap": "50"}
