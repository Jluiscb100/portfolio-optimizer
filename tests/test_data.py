import ast
import importlib.util
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yfinance

from optimizer import data
from optimizer.data import MAX_MISSING_FRACTION, clean, get_prices

REAL_QUOTE_INFO = data.quote_info


def texts(notes):
    return [n.text for n in notes]


FIXTURE = Path(__file__).parent / "resources" / "prices_fixture.csv"
START, END = date(2020, 1, 2), date(2020, 3, 31)


@pytest.fixture(autouse=True)
def usd_everywhere(monkeypatch):
    """No network in tests: every ticker is quoted in US dollars unless a test says otherwise."""
    monkeypatch.setattr(
        data, "quote_info", lambda tickers: dict.fromkeys(tickers, ("USD", "EQUITY"))
    )


@pytest.fixture
def fixture_prices():
    return pd.read_csv(FIXTURE, index_col=0, parse_dates=True)


def test_data_module_does_not_import_streamlit():
    tree = ast.parse(Path(data.__file__).read_text(encoding="utf-8"))
    names = [
        n.module if isinstance(n, ast.ImportFrom) else a.name
        for n in ast.walk(tree)
        if isinstance(n, ast.Import | ast.ImportFrom)
        for a in (n.names if isinstance(n, ast.Import) else [n])
    ]
    assert not any(str(x).split(".")[0] == "streamlit" for x in names)


def test_clean_keeps_complete_data(fixture_prices):
    prices, dropped, notes = clean(fixture_prices, list(fixture_prices.columns), START)
    assert prices.shape == fixture_prices.shape
    assert dropped == [] and texts(notes) == []


def test_clean_drops_asset_without_full_history(fixture_prices):
    raw = fixture_prices.copy()
    raw.loc[raw.index[:20], "KO"] = np.nan  # starts a month late
    prices, dropped, notes = clean(raw, list(raw.columns), START)
    assert dropped == ["KO"]
    assert "KO" not in prices.columns
    assert len(prices) == len(raw)
    assert texts(notes)[0].startswith(
        "KO is left out of this period: no full history (first price on "
    )
    assert "removed" not in texts(notes)[0]
    assert texts(notes)[0].endswith("the period starts on 2 Jan 2020).")
    assert "-" not in texts(notes)[0].split("first price on ")[1]


def test_format_day_has_no_leading_zero_and_a_short_month():
    assert data.format_day(date(2026, 8, 9)) == "9 Aug 2026"
    assert data.format_day(date(2021, 12, 3)) == "3 Dec 2021"
    assert data.format_day(date(2020, 1, 31)) == "31 Jan 2020"


def test_clean_drops_asset_with_too_much_missing_data(fixture_prices):
    raw = fixture_prices.copy()
    n_missing = int(len(raw) * (MAX_MISSING_FRACTION + 0.05))
    raw.iloc[10 : 10 + n_missing, raw.columns.get_loc("JNJ")] = np.nan
    prices, dropped, notes = clean(raw, list(raw.columns), START)
    assert dropped == ["JNJ"]
    assert texts(notes)[0] == (
        "JNJ is left out of this period: no price on 9.7% of the trading days (limit 5%)."
    )


def test_clean_removes_dates_with_small_gaps_and_reports_them(fixture_prices):
    raw = fixture_prices.copy()
    raw.iloc[30, 0] = np.nan
    prices, dropped, notes = clean(raw, list(raw.columns), START)
    assert dropped == []
    assert len(prices) == len(raw) - 1
    assert "1 date removed" in texts(notes)[0] and "AAPL (1)" in texts(notes)[0]


def removed_unknown(ticker):
    """The note for an entry Yahoo has no prices for and its lookup did not confirm (owner, N02)."""
    return (
        f"{ticker} removed: no prices returned. Assets go by their ticker, a short code such as "
        "TSLA for Tesla. You can look one up on Yahoo Finance."
    )


def test_clean_unknown_ticker_is_dropped(fixture_prices):
    prices, dropped, notes = clean(fixture_prices, ["AAPL", "NOPE"], START)
    assert dropped == ["NOPE"]
    assert texts(notes) == [removed_unknown("NOPE")]


def test_clean_ticker_of_the_saved_data_without_prices_keeps_the_short_note(fixture_prices):
    prices, dropped, notes = clean(fixture_prices, ["AAPL", "NOPE"], START, from_saved=True)
    assert dropped == ["NOPE"]
    assert texts(notes) == ["NOPE removed: no prices returned."]


def test_n02_a_name_and_a_typo_get_the_same_note(monkeypatch):
    lookup_only(monkeypatch, set())  # "Tesla" and ZZZZQQ: the lookup answers for neither
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["TESLA", "ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert texts(result.notes)[1:] == [removed_unknown("TESLA"), removed_unknown("ZZZZQQ")]
    assert [n.ticker for n in result.notes[1:]] == ["TESLA", "ZZZZQQ"]


def test_snapshot_load_respects_dates():
    loaded = data.load_snapshot(date(2020, 2, 1), date(2020, 2, 28), FIXTURE)
    assert loaded.index.min() >= pd.Timestamp("2020-02-01")
    assert loaded.index.max() <= pd.Timestamp("2020-02-28")
    assert len(loaded) > 15


def test_fallback_to_snapshot_when_download_fails(monkeypatch):
    def boom(*args, **kwargs):
        raise ConnectionError("no network")

    monkeypatch.setattr(data, "download_yahoo", boom)
    result = get_prices(["AAPL", "MSFT"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot"
    assert list(result.prices.columns) == ["AAPL", "MSFT"]
    assert result.start == date(2020, 1, 2) and result.end == date(2020, 3, 31)
    assert result.dropped == []
    assert "saved data" in texts(result.notes)[0] and "Error" not in texts(result.notes)[0]


def test_fallback_when_yahoo_returns_nothing(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    assert get_prices(["AAPL"], START, END, snapshot_path=FIXTURE).source == "snapshot"


def test_yahoo_path_uses_download_result(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    result = get_prices(list(fixture_prices.columns), START, END)
    assert result.source == "yahoo"
    assert result.prices.shape == fixture_prices.shape
    assert texts(result.notes) == []


def test_snapshot_ticker_missing_is_dropped_with_note(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "TSLA"], START, END, snapshot_path=FIXTURE)
    assert result.dropped == ["TSLA"]
    assert "TSLA removed: the saved data only covers the example portfolio." in texts(result.notes)


CRYPTO = ("BTC-USD", "ETH-USD")


def mixed_calendar_frame():
    """Two weekday stocks and a crypto-like ticker that trades every day."""
    idx = pd.date_range("2020-01-01", "2020-03-31")
    df = pd.DataFrame(100.0, index=idx, columns=["AAPL", "MSFT", "BTC-USD"])
    df.loc[idx.day_of_week >= 5, ["AAPL", "MSFT"]] = np.nan
    return df


def test_f1_other_calendar_does_not_remove_good_tickers():
    raw = mixed_calendar_frame()
    prices, dropped, notes = clean(raw, list(raw.columns), date(2020, 1, 1), crypto=CRYPTO)
    assert dropped == []
    assert list(prices.columns) == ["AAPL", "MSFT", "BTC-USD"]
    assert (prices.index.day_of_week < 5).all()
    assert texts(notes) == [data.TEXT_CRYPTO]  # crypto weekends are not "left out" dates


def test_f1_dropped_ticker_does_not_remove_dates():
    raw = mixed_calendar_frame()
    raw["JP"] = raw["AAPL"]
    raw.iloc[::4, raw.columns.get_loc("JP")] = np.nan  # 25% missing, dropped
    prices, dropped, notes = clean(raw, list(raw.columns), date(2020, 1, 1), crypto=CRYPTO)
    assert dropped == ["JP"]
    assert (
        "JP is left out of this period" in texts(notes)[0]
        and "JP" not in texts(notes)[1]
        and len(notes) == 2
    )
    assert texts(notes)[1] == data.TEXT_CRYPTO
    assert len(prices) == int((raw.index.day_of_week < 5).sum())


def test_f1_removed_dates_name_the_ticker(fixture_prices):
    raw = fixture_prices.copy()
    raw.iloc[[5, 6, 7], raw.columns.get_loc("KO")] = np.nan  # under the limit
    prices, dropped, notes = clean(raw, list(raw.columns), START)
    assert dropped == [] and len(prices) == len(raw) - 3
    assert texts(notes) == ["3 dates removed because a price was missing for: KO (3)."]


def test_f2_tickers_are_normalized(monkeypatch, fixture_prices):
    seen = []

    def fake(tickers, *a):
        seen.append(tickers)
        return fixture_prices

    monkeypatch.setattr(data, "download_yahoo", fake)
    result = get_prices([" aapl", "AAPL", "msft "], START, END)
    assert seen == [["AAPL", "MSFT"]]
    assert list(result.prices.columns) == ["AAPL", "MSFT"]


def test_f3_programming_error_is_not_an_outage(monkeypatch, fixture_prices):
    yahoo_frame = fixture_prices.copy()
    real_clean = data.clean

    def bug_on_yahoo_data(raw, *a):
        if raw is yahoo_frame:
            raise KeyError("bug")
        return real_clean(raw, *a)

    monkeypatch.setattr(data, "download_yahoo", lambda *a: yahoo_frame)
    monkeypatch.setattr(data, "clean", bug_on_yahoo_data)
    with pytest.raises(KeyError):
        get_prices(["AAPL"], START, END, snapshot_path=FIXTURE)


def test_f3_partial_answer_is_not_an_outage(monkeypatch, fixture_prices):
    lookup_only(monkeypatch, {"AAPL"})  # ZZZZ is a typo: its lookup fails too
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL", "ZZZZ"], START, END, snapshot_path=FIXTURE)
    assert result.source == "yahoo"
    assert result.dropped == ["ZZZZ"]
    assert texts(result.notes) == [removed_unknown("ZZZZ")]


def test_f3_snapshot_start_note(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL"], date(2019, 1, 1), END, snapshot_path=FIXTURE)
    assert result.source == "snapshot" and result.prices.shape == (0, 0)
    assert "The saved data starts on 2 Jan 2020, after the requested start." in texts(result.notes)


def test_f4_empty_result_shape_when_all_dropped_but_dates_exist(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "MSFT"], date(2019, 1, 1), END, snapshot_path=FIXTURE)
    assert result.prices.shape == (0, 0)
    assert (result.start, result.end) == (date(2019, 1, 1), END)
    assert result.dropped == ["AAPL", "MSFT"]
    assert "No ticker has usable prices for these dates." in texts(result.notes)


def test_f9_f8_yahoo_and_snapshot_paths_match(monkeypatch, fixture_prices):
    tickers = ["KO", "AAPL", "JNJ"]  # not the file order
    yahoo_frame = fixture_prices.copy()
    yahoo_frame.index = yahoo_frame.index.as_unit("s")
    yahoo_frame.columns.name = "Ticker"
    monkeypatch.setattr(data, "download_yahoo", lambda *a: yahoo_frame)
    y = get_prices(tickers, START, END, snapshot_path=FIXTURE)
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    s = get_prices(tickers, START, END, snapshot_path=FIXTURE)
    assert (y.source, s.source) == ("yahoo", "snapshot")
    assert list(y.prices.columns) == tickers
    pd.testing.assert_frame_equal(y.prices, s.prices)
    assert (y.start, y.end) == (s.start, s.end)


def test_data_ends_note(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    result = get_prices(["AAPL"], START, date(2020, 4, 30))
    assert texts(result.notes) == [
        "Data ends on 31 Mar 2020, before the requested end 30 Apr 2020."
    ]


def test_download_yahoo_passes_inclusive_end(monkeypatch):
    calls = {}

    def fake_download(tickers, **kwargs):
        calls.update(kwargs)
        return pd.DataFrame({("Close", "AAPL"): [1.0]})

    monkeypatch.setattr(yfinance, "download", fake_download)
    data.download_yahoo(["AAPL"], START, END)
    assert calls["end"] == "2020-04-01" and calls["auto_adjust"] is True


def test_n1_late_starters_do_not_shorten_the_window():
    idx = pd.bdate_range("2020-01-01", periods=200)
    raw = pd.DataFrame(100.0, index=idx, columns=["AAPL", "ARM", "RDDT"])
    raw.loc[idx[:120], ["ARM", "RDDT"]] = np.nan  # two of three list late
    prices, dropped, notes = clean(raw, list(raw.columns), date(2020, 1, 1))
    assert dropped == ["ARM", "RDDT"]
    assert list(prices.columns) == ["AAPL"] and len(prices) == 200


def _three(n=100, missing=0):
    idx = pd.bdate_range("2020-01-01", periods=n)
    raw = pd.DataFrame(100.0, index=idx, columns=["A", "B", "C"])
    raw.iloc[10 : 10 + missing, 0] = np.nan
    return raw


def test_boundary_five_percent_missing():
    _, dropped, _ = clean(_three(missing=5), ["A", "B", "C"], date(2020, 1, 1))
    assert dropped == []
    _, dropped, notes = clean(_three(missing=6), ["A", "B", "C"], date(2020, 1, 1))
    assert dropped == ["A"] and "6.0%" in texts(notes)[0]


def test_boundary_seven_days_of_start_tolerance():
    raw = pd.DataFrame(100.0, index=pd.date_range("2020-01-08", periods=30), columns=["A"])
    assert clean(raw, ["A"], date(2020, 1, 1))[1] == []  # first price exactly 7 days later
    assert clean(raw, ["A"], date(2019, 12, 31))[1] == ["A"]  # 8 days later


def test_tz_aware_index_is_made_naive_midnight(monkeypatch, fixture_prices):
    aware = fixture_prices.copy()
    aware.index = aware.index.tz_localize("America/New_York") + pd.Timedelta(hours=5)
    monkeypatch.setattr(data, "download_yahoo", lambda *a: aware)
    result = get_prices(["AAPL"], START, END)
    assert result.prices.index.tz is None
    assert (result.prices.index == result.prices.index.normalize()).all()
    assert result.prices.index[0] == pd.Timestamp("2020-01-02")


def test_n2_one_stock_among_crypto_keeps_all_on_the_stock_calendar():
    raw = mixed_calendar_frame()
    raw["ETH-USD"] = 100.0
    raw = raw[["AAPL", "BTC-USD", "ETH-USD"]]
    prices, dropped, notes = clean(raw, list(raw.columns), date(2020, 1, 1), crypto=CRYPTO)
    assert dropped == [] and list(prices.columns) == ["AAPL", "BTC-USD", "ETH-USD"]
    assert (prices.index.day_of_week < 5).all()
    assert texts(notes) == [data.TEXT_CRYPTO]


def us_and_jp():
    """Two stocks with a few gaps each, under the limit on each other's dates."""
    idx = pd.bdate_range("2020-01-01", periods=50)
    raw = pd.DataFrame(100.0, index=idx, columns=["US", "JP"])
    raw.loc[idx[20:22], "JP"] = np.nan  # 2 of US's 49 dates
    raw.loc[idx[49:], "US"] = np.nan  # 1 of JP's 48 dates
    return raw


def test_n3_dates_outside_the_calendar_are_counted_and_named():
    prices, dropped, notes = clean(us_and_jp(), ["US", "JP"], date(2020, 1, 1))
    assert dropped == []
    assert len(prices) == 47
    assert texts(notes) == [
        "3 dates left out: half or more of your stocks and ETFs had no price on them "
        "(prices existed for: US, JP)."
    ]


def test_n4_nothing_requested_in_saved_data_is_not_presented_as_saved_results(monkeypatch):
    lookup_only(monkeypatch, set())  # a typo: the lookup fails too
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert result.source == "yahoo" and result.prices.shape == (0, 0)
    assert result.dropped == ["ZZZZQQ"]
    assert texts(result.notes) == [
        "Yahoo Finance returned no prices for these tickers. Check the symbols or try again later.",
        removed_unknown("ZZZZQQ"),
    ]


def test_n6_snapshot_path_orders_dropped_and_notes(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["ZZZ", "AAPL", "YYY"], START, END, snapshot_path=FIXTURE)
    assert result.dropped == ["ZZZ", "YYY"]
    assert texts(result.notes) == [
        "Yahoo Finance did not return prices, so these results come from the saved data.",
        "ZZZ removed: the saved data only covers the example portfolio.",
        "YYY removed: the saved data only covers the example portfolio.",
    ]


def test_two_voters_with_no_date_to_measure_one_against_keep_the_one_with_prices():
    idx = pd.date_range("2020-01-01", periods=28)  # four full weeks
    raw = pd.DataFrame({"A": 100.0, "B": 100.0}, index=idx)
    raw.loc[idx.day_of_week >= 5, "A"] = np.nan  # A has weekday prices only
    raw.loc[idx.day_of_week < 5, "B"] = np.nan  # B has weekend prices only
    prices, dropped, _ = clean(raw, ["A", "B"], date(2020, 1, 1))
    assert dropped == ["B"] and list(prices.columns) == ["A"] and len(prices) == 20


def test_r3_two_voters_that_each_miss_half_the_others_dates_are_both_removed(monkeypatch):
    idx = pd.bdate_range("2020-01-01", periods=40)
    raw = pd.DataFrame(100.0, index=idx, columns=["A", "B"])
    raw.iloc[::2, 0] = np.nan
    raw.iloc[1::2, 1] = np.nan
    prices, dropped, _ = clean(raw, ["A", "B"], date(2020, 1, 1))
    assert prices.empty and dropped == ["A", "B"]  # each misses half of the other's dates
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["A", "B"], date(2020, 1, 1), date(2020, 2, 25))
    assert result.prices.shape == (0, 0)
    assert (result.start, result.end) == (date(2020, 1, 1), date(2020, 2, 25))


def test_r4_window_after_the_saved_data_says_so(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL"], date(2021, 1, 1), date(2021, 6, 30), snapshot_path=FIXTURE)
    assert result.prices.shape == (0, 0)
    assert "The saved data ends on 31 Mar 2020, before the requested start." in texts(result.notes)


NOT_USD = "removed: this version only accepts assets quoted in US dollars."


def set_currencies(monkeypatch, table, types=None):
    """Replace the lookup: currency from `table` (default USD), type from `types` (EQUITY)."""
    types = types or {}
    monkeypatch.setattr(
        data,
        "quote_info",
        lambda tickers: {t: (table.get(t, "USD"), types.get(t, "EQUITY")) for t in tickers},
    )


def test_currency_non_usd_is_rejected_and_never_downloaded(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "MXN"})
    asked = []

    def fake(tickers, *a):
        asked.append(tickers)
        return fixture_prices[tickers]

    monkeypatch.setattr(data, "download_yahoo", fake)
    result = get_prices(["aapl", "ko", "msft"], START, END)
    assert asked == [["AAPL", "MSFT"]]  # normalized first, rejected one not downloaded
    assert result.dropped == ["KO"]
    assert texts(result.notes) == [f"KO {NOT_USD}"]
    assert list(result.prices.columns) == ["AAPL", "MSFT"]


def test_currency_usd_crypto_and_adr_are_kept(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"BTC-USD": "USD", "TM": "USD"})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL"], START, END)
    assert result.dropped == []
    assert data.REJECT_REASON not in " ".join(texts(result.notes))


def test_currency_lookup_failure_does_not_reject(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "quote_info", lambda tickers: dict.fromkeys(tickers, (None, None)))
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    result = get_prices(list(fixture_prices.columns), START, END)
    assert result.dropped == [] and result.prices.shape == fixture_prices.shape


def test_currency_rejected_ticker_does_not_change_the_others(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"JNJ": "JPY"})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[tickers])
    result = get_prices(["AAPL", "MSFT", "KO", "JNJ"], START, END)
    expected = pd.read_csv(FIXTURE, index_col=0, parse_dates=True)
    assert len(result.prices) == len(expected)  # the rejected asset did not vote on dates
    assert result.dropped == ["JNJ"] and len(texts(result.notes)) == 1


def test_currency_all_rejected_gives_the_empty_result(monkeypatch):
    set_currencies(monkeypatch, {"7203.T": "JPY", "SAP.DE": "EUR"})

    def no_download(*a):
        raise AssertionError("nothing should be downloaded")

    monkeypatch.setattr(data, "download_yahoo", no_download)
    result = get_prices(["7203.t", "SAP.DE"], START, END)
    assert result.prices.shape == (0, 0)
    assert (result.start, result.end) == (START, END)
    assert result.dropped == ["7203.T", "SAP.DE"]
    assert texts(result.notes) == [f"7203.T {NOT_USD}", f"SAP.DE {NOT_USD}"]  # no extra summary


def test_currency_rejection_notes_come_before_snapshot_notes(monkeypatch):
    set_currencies(monkeypatch, {"7203.T": "JPY"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "7203.T"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot" and result.dropped == ["7203.T"]
    assert texts(result.notes)[0] == f"7203.T {NOT_USD}"


def test_quote_info_reads_currency_and_type_and_failure_gives_none(monkeypatch):
    class FakeTicker:
        def __init__(self, ticker):
            if ticker == "BAD":
                raise ConnectionError("down")
            self.fast_info = {
                "currency": "JPY" if ticker == "7203.T" else "USD",
                "quoteType": "ETF" if ticker == "SPY" else "EQUITY",
            }

    monkeypatch.setattr(yfinance, "Ticker", FakeTicker)
    result = REAL_QUOTE_INFO(["AAPL", "7203.T", "SPY", "BAD"])
    assert result == {
        "AAPL": ("USD", "EQUITY"),
        "7203.T": ("JPY", "EQUITY"),
        "SPY": ("USD", "ETF"),
        "BAD": (None, None),
    }


def test_u1_unconfirmed_currency_note_only_for_kept_tickers(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"AAPL": None, "ZZZZ": None})
    monkeypatch.setattr(
        data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL", "MSFT"]]
    )
    result = get_prices(["AAPL", "MSFT", "ZZZZ"], START, END)
    assert result.dropped == ["ZZZZ"]
    assert texts(result.notes) == [
        "ZZZZ removed: no prices returned.",  # its type is known, so the short note (C03)
        "Could not confirm that AAPL is quoted in US dollars.",
    ]


def test_u1_no_note_when_lookup_works_or_on_snapshot_path(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    assert get_prices(["AAPL"], START, END).notes == []
    set_currencies(monkeypatch, {"AAPL": None})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot" and not any("confirm" in n for n in texts(result.notes))


def test_u3_blank_and_lowercase_currency(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"AAPL": "", "MSFT": " usd ", "KO": " jpy "})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[tickers])
    result = get_prices(["AAPL", "MSFT", "KO"], START, END)
    assert result.dropped == ["KO"]
    assert texts(result.notes) == [
        f"KO {NOT_USD}",
        "Could not confirm that AAPL is quoted in US dollars.",
    ]


def test_u2_dropped_is_in_request_order(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "EUR"})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL"]])
    result = get_prices(["ZZZZ", "KO", "AAPL", "YYYY"], START, END)
    assert result.dropped == ["ZZZZ", "KO", "YYYY"]


def assert_one_note_per_drop(result):
    """Each dropped ticker has exactly one note carrying it; no other note has a ticker."""
    carried = [n.ticker for n in result.notes if n.ticker is not None]
    assert sorted(carried) == sorted(result.dropped)


def test_note_ticker_defaults_to_none():
    assert data.Note("info", "x").ticker is None


def test_clean_drop_notes_carry_their_ticker(fixture_prices):
    raw = fixture_prices.copy()
    raw.loc[raw.index[:20], "KO"] = np.nan  # no full history
    n_missing = int(len(raw) * (MAX_MISSING_FRACTION + 0.05))
    raw.iloc[10 : 10 + n_missing, raw.columns.get_loc("JNJ")] = np.nan  # too many gaps
    raw["NOPE"] = np.nan  # no prices
    raw.iloc[30, 0] = np.nan  # a small gap: a note about a date, not a drop
    _, dropped, notes = clean(raw, list(raw.columns), START)
    assert sorted(dropped) == ["JNJ", "KO", "NOPE"]
    by_ticker = {n.ticker: n for n in notes if n.ticker is not None}
    assert sorted(by_ticker) == sorted(dropped)
    assert len([n for n in notes if n.ticker is not None]) == len(dropped)
    assert all(n.ticker is None for n in notes if n.ticker not in dropped)
    assert any(n.ticker is None for n in notes)  # the gaps note


def test_get_prices_drop_notes_carry_their_ticker(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "EUR"}, {"^GSPC": "INDEX"})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL"]])
    result = get_prices(["ZZZZ", "KO", "AAPL", "^GSPC"], START, END)
    assert result.dropped == ["ZZZZ", "KO", "^GSPC"]
    assert_one_note_per_drop(result)


def test_get_prices_removed_for_no_prices_note_carries_its_ticker(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {})  # Yahoo's lookup knows every symbol
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL", "KO"], START, END)
    assert result.dropped == ["KO"]
    assert_one_note_per_drop(result)


def test_snapshot_path_drop_notes_carry_their_ticker(monkeypatch):
    def fail(*a):
        raise OSError("down")

    monkeypatch.setattr(data, "download_yahoo", fail)
    monkeypatch.setattr(data, "quote_info", lambda tickers: {t: (None, None) for t in tickers})
    result = get_prices(["AAPL", "ZZZZ"], START, END)
    assert result.source == "snapshot" and result.dropped == ["ZZZZ"]
    assert_one_note_per_drop(result)
    assert result.notes[0].ticker is None  # the fallback note is not about one ticker
    nothing = get_prices(["ZZZZ", "YYYY"], START, END)
    assert nothing.dropped == ["ZZZZ", "YYYY"]
    assert_one_note_per_drop(nothing)


def irx_frame(values):
    idx = pd.bdate_range("2026-11-16", periods=len(values))
    cols = pd.MultiIndex.from_tuples([("Close", "^IRX")])
    return pd.DataFrame(values, index=idx, columns=cols)


@pytest.fixture
def rf_file(tmp_path):
    path = tmp_path / "risk_free.csv"
    path.write_text("date,rate\n2026-01-02,0.04000\n")
    return path


def test_rf_yahoo_percent_converted_to_decimal(monkeypatch, rf_file):
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: irx_frame([4.1, 4.153]))
    rf = data.risk_free_default(rf_file)
    assert rf.rate == pytest.approx(0.04153)
    assert rf.as_of == date(2026, 11, 17) and rf.source == "yahoo"


def test_rf_nan_last_row_uses_previous_value(monkeypatch, rf_file):
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: irx_frame([4.1, np.nan]))
    rf = data.risk_free_default(rf_file)
    assert rf.rate == pytest.approx(0.041) and rf.as_of == date(2026, 11, 16)


@pytest.mark.parametrize("frame", [pd.DataFrame(), irx_frame([np.nan, np.nan]), irx_frame([-50.0])])
def test_rf_unusable_download_falls_back_to_saved_value(monkeypatch, rf_file, frame):
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: frame)
    rf = data.risk_free_default(rf_file)
    assert (rf.rate, rf.as_of, rf.source) == (0.04, date(2026, 1, 2), "snapshot")


def test_rf_download_error_falls_back(monkeypatch, rf_file):
    def boom(*a, **k):
        raise ConnectionError("down")

    monkeypatch.setattr(yfinance, "download", boom)
    assert data.risk_free_default(rf_file).source == "snapshot"


def test_rf_committed_snapshot_is_plausible():
    row = pd.read_csv(data.RISK_FREE_PATH).iloc[0]
    assert 0 <= row["rate"] < 0.25 and date.fromisoformat(row["date"]).year >= 2026


def load_script(name):
    path = Path(__file__).parents[1] / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def scripts_in_tmp(monkeypatch, tmp_path):
    """Load both scripts with their default paths pointing into a temp dir, never data/snapshots.

    Also checks at the end that the repo's real data files are byte-for-byte unchanged.
    """
    real = [data.SNAPSHOT_PATH, data.RISK_FREE_PATH, data.SNAPSHOT_PATH.with_name(data.NAMES_FILE)]
    before = [p.read_bytes() for p in real]
    defaults = tmp_path / "defaults"
    explicit = tmp_path / "explicit"
    for d in (defaults, explicit):
        d.mkdir()
    monkeypatch.setattr(data, "SNAPSHOT_PATH", defaults / "preset_prices.csv")
    monkeypatch.setattr(data, "RISK_FREE_PATH", defaults / "risk_free.csv")
    scripts = load_script("refresh_snapshot"), load_script("refresh_risk_free")
    yield scripts, defaults, explicit
    assert [p.read_bytes() for p in real] == before


def test_refresh_scripts_write_only_their_own_file(monkeypatch, scripts_in_tmp):
    (prices_script, rate_script), defaults, explicit = scripts_in_tmp
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: irx_frame([4.1, 4.153]))
    rate_script.refresh(explicit / "risk_free.csv")
    assert (explicit / "risk_free.csv").read_text() == "date,rate\n2026-11-17,0.04153\n"
    assert sorted(p.name for p in explicit.iterdir()) == ["risk_free.csv"]
    assert list(defaults.iterdir()) == []  # no write at any default path

    (explicit / "risk_free.csv").unlink()
    idx = pd.bdate_range("2016-12-01", periods=2500)
    frame = pd.DataFrame(100.0, index=idx, columns=data.DEFAULT_PRESET)
    monkeypatch.setattr(prices_script, "download_yahoo", lambda *a: frame)
    prices_script.refresh(explicit / "preset_prices.csv")
    assert sorted(p.name for p in explicit.iterdir()) == ["preset_prices.csv"]
    assert list(defaults.iterdir()) == []


def test_refresh_scripts_keep_the_file_on_bad_data(monkeypatch, scripts_in_tmp):
    (prices_script, rate_script), _, tmp_path = scripts_in_tmp
    rate_file, prices_file = tmp_path / "risk_free.csv", tmp_path / "preset_prices.csv"
    rate_file.write_text("old")
    prices_file.write_text("old")
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.DataFrame())
    with pytest.raises(KeyError):
        rate_script.refresh(rate_file)
    monkeypatch.setattr(prices_script, "download_yahoo", lambda *a: pd.DataFrame())
    with pytest.raises(SystemExit):
        prices_script.refresh(prices_file)
    assert rate_file.read_text() == "old" and prices_file.read_text() == "old"


@pytest.mark.parametrize(
    "today, cut",
    [
        (date(2026, 12, 7), date(2026, 11, 30)),
        (date(2026, 12, 1), date(2026, 11, 30)),
        (date(2026, 12, 31), date(2026, 11, 30)),
        (date(2027, 1, 5), date(2026, 12, 31)),
        (date(2028, 3, 5), date(2028, 2, 29)),
    ],
)
def test_month_end_cut_is_the_last_day_of_the_previous_month(today, cut):
    assert data.month_end_cut(today) == cut


def test_refresh_scripts_stop_at_the_month_end_cut(monkeypatch, scripts_in_tmp):
    """Run on 7 Dec 2026 with Yahoo sending days past the cut: both files end on 30 Nov 2026,
    the last trading day of November, and each script asked Yahoo for nothing later."""
    (prices_script, rate_script), _, tmp_path = scripts_in_tmp
    today = date(2026, 12, 7)

    asked = {}
    idx = pd.bdate_range(end="2026-12-07", periods=2600)  # runs past the cut, to today
    frame = pd.DataFrame(100.0, index=idx, columns=data.DEFAULT_PRESET)
    frame.iloc[-1, 0] = np.nan  # a partial row after the cut is dropped, not a reason to refuse

    def fake_prices(tickers, start, end):
        asked["prices"] = end
        return frame

    monkeypatch.setattr(prices_script, "download_yahoo", fake_prices)
    prices_script.refresh(tmp_path / "preset_prices.csv", today)
    saved = pd.read_csv(tmp_path / "preset_prices.csv", index_col=0, parse_dates=True)
    assert asked["prices"] == date(2026, 11, 30)
    assert saved.index[-1] == pd.Timestamp("2026-11-30")

    irx_idx = pd.bdate_range("2026-11-24", "2026-12-07")
    irx = pd.DataFrame(
        [4.0 + i / 100 for i in range(len(irx_idx))],
        index=irx_idx,
        columns=pd.MultiIndex.from_tuples([("Close", "^IRX")]),
    )

    def fake_irx(*a, **k):
        asked["rate"] = k["end"]
        return irx

    monkeypatch.setattr(yfinance, "download", fake_irx)
    rate_script.refresh(tmp_path / "risk_free.csv", today)
    assert asked["rate"] == date(2026, 12, 1)  # yfinance's end is exclusive
    assert (tmp_path / "risk_free.csv").read_text() == "date,rate\n2026-11-30,0.04040\n"


def test_t3_corrupted_saved_rate_raises(monkeypatch, tmp_path):
    path = tmp_path / "risk_free.csv"
    path.write_text("date,rate" + chr(10) + "2026-01-02,4.15" + chr(10))
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.DataFrame())
    with pytest.raises(ValueError):
        data.risk_free_default(path)


def test_singular_and_plural_in_date_counts():
    assert data._dates(1) == "1 date" and data._dates(2) == "2 dates"
    idx = pd.bdate_range("2020-01-01", periods=50)
    raw = pd.DataFrame(100.0, index=idx, columns=["A", "B"])
    raw.iloc[3, 0] = np.nan  # 2% of B's dates: kept
    _, _, notes = clean(raw, ["A", "B"], date(2020, 1, 1))
    assert texts(notes) == [
        "1 date left out: half or more of your stocks and ETFs had no price on it "
        "(prices existed for: B)."
    ]


def every_note(monkeypatch, fixture_prices):
    """Notes produced by every path of the data layer, in a fixed order, as (case, [Note])."""
    cases = []

    def run(case, tickers, start=START, end=END, **kw):
        cases.append((case, get_prices(tickers, start, end, snapshot_path=FIXTURE, **kw).notes))

    outage = lambda *a: pd.DataFrame()  # noqa: E731
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    run("ends early", ["AAPL"], end=date(2020, 4, 30))
    run("no tickers", [])
    set_currencies(monkeypatch, {"AAPL": None, "KO": "EUR"})
    run("currency", ["AAPL", "KO", "ZZZZ"])
    set_currencies(monkeypatch, {}, {"KO": "INDEX"})
    run("type", ["AAPL", "KO"])
    both = {"AAPL": (None, None), "KO": ("USD", None), "MSFT": (None, "ETF")}
    monkeypatch.setattr(data, "quote_info", lambda ts: {t: both[t] for t in ts})
    run("unconfirmed type", ["AAPL", "KO", "MSFT"])
    set_currencies(monkeypatch, {})
    monkeypatch.setattr(data, "download_yahoo", outage)
    run("outage, unknown ticker, saved starts late", ["AAPL", "TSLA"], start=date(2019, 12, 1))
    run("outage, window after saved", ["AAPL"], start=date(2021, 1, 1), end=date(2021, 6, 30))
    run("nothing in saved data", ["ZZZZ"])
    set_currencies(monkeypatch, {"KO": "EUR"})
    run("all rejected", ["KO"])
    raw = mixed_calendar_frame()
    raw["ETH-USD"] = 100.0
    raw["KO"] = raw["AAPL"]  # a third stock, so the gap in AAPL is a real gap
    raw.iloc[30, 0] = np.nan
    cases.append(("clean", clean(raw, list(raw.columns), date(2020, 1, 1), crypto=CRYPTO)[2]))
    cases.append(("clean, missing", clean(_three(missing=6), ["A", "B", "C"], date(2020, 1, 1))[2]))
    cases.append(("clean, late", clean(us_and_jp(), ["US", "JP"], date(2020, 1, 1))[2]))
    return cases


def test_every_note_has_an_allowed_kind_and_text(monkeypatch, fixture_prices):
    cases = every_note(monkeypatch, fixture_prices)
    kinds = set()
    for case, notes in cases:
        assert notes, case
        for note in notes:
            assert note.kind in (data.INFO, data.WARNING), (case, note)
            assert note.text.strip(), case
            kinds.add(note.kind)
    assert kinds == {"info", "warning"}


def test_kind_comes_from_the_reason_not_the_wording(monkeypatch, fixture_prices):
    baseline = [
        (c, [n.kind for n in notes]) for c, notes in every_note(monkeypatch, fixture_prices)
    ]
    names = [
        n
        for n, v in vars(data).items()
        if isinstance(v, str)
        and (
            n.startswith(("TEXT_", "REASON_"))
            or n in ("REMOVED", "REJECT_REASON", "REJECT_TYPE_REASON")
        )
    ]
    assert len(names) >= 15
    for n in names:
        monkeypatch.setattr(data, n, "REWORDED " + getattr(data, n))
    reworded = every_note(monkeypatch, fixture_prices)
    assert [(c, [n.kind for n in notes]) for c, notes in reworded] == baseline
    assert all(
        n.text.startswith("REWORDED") or "REWORDED" in n.text for _, ns in reworded for n in ns
    )
    saved_case = dict(reworded)["outage, unknown ticker, saved starts late"]
    assert any(
        "TSLA removed" in n.text and "REWORDED the saved data only" in n.text for n in saved_case
    )


def test_kinds_by_meaning(monkeypatch, fixture_prices):
    cases = dict(every_note(monkeypatch, fixture_prices))
    kind = lambda case, fragment: [  # noqa: E731
        n.kind for n in cases[case] if fragment in n.text
    ]
    assert kind("clean", "removed because") == ["info"]
    assert kind("clean", data.TEXT_CRYPTO) == ["info"]
    assert kind("clean, late", "left out") == ["info"]
    assert set(kind("clean, missing", "left out of this period: ")) == {"warning"}
    assert kind("ends early", "Data ends") == ["warning"]
    assert kind("currency", "Could not confirm") == ["warning"]
    assert kind("type", "removed") == ["warning"]
    assert kind("unconfirmed type", "Could not confirm") == ["warning"] * 3
    assert kind("no tickers", "No tickers") == ["warning"]
    assert kind("nothing in saved data", "returned no prices") == ["warning"]


NOT_ASSET = "removed: " + data.REJECT_TYPE_REASON


def prices_stub(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[tickers])


@pytest.mark.parametrize("quote_type", ["INDEX", "FUTURE", "CURRENCY", "MUTUALFUND", "OPTION"])
def test_type_rejected_types(monkeypatch, fixture_prices, quote_type):
    set_currencies(monkeypatch, {}, {"KO": quote_type})
    prices_stub(monkeypatch, fixture_prices)
    result = get_prices(["AAPL", "KO"], START, END)
    assert result.dropped == ["KO"] and texts(result.notes) == [f"KO {NOT_ASSET}"]
    assert result.notes[0].kind == data.WARNING
    assert list(result.prices.columns) == ["AAPL"]


@pytest.mark.parametrize("quote_type", ["EQUITY", "ETF", "CRYPTOCURRENCY", " etf "])
def test_type_accepted_types(monkeypatch, fixture_prices, quote_type):
    set_currencies(monkeypatch, {}, {"KO": quote_type})
    prices_stub(monkeypatch, fixture_prices)
    result = get_prices(["AAPL", "KO"], START, END)
    assert result.dropped == []
    assert texts(result.notes) == ([data.TEXT_CRYPTO] if "CRYPTO" in quote_type else [])


def test_type_unknown_is_kept_with_a_note(monkeypatch, fixture_prices):
    info = {"AAPL": (None, "ETF"), "KO": ("USD", None), "JNJ": (None, None)}
    monkeypatch.setattr(data, "quote_info", lambda tickers: {t: info[t] for t in tickers})
    prices_stub(monkeypatch, fixture_prices)
    result = get_prices(["AAPL", "KO", "JNJ"], START, END)
    assert result.dropped == []
    assert texts(result.notes) == [
        "Could not confirm that AAPL is quoted in US dollars.",
        "Could not confirm that KO is a stock, an ETF or crypto.",
        "Could not confirm that JNJ is a stock, an ETF or crypto quoted in US dollars.",
    ]
    assert all(n.kind == data.WARNING for n in result.notes)


def test_type_and_currency_both_failing_gives_one_note(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "JPY"}, {"KO": "INDEX"})
    prices_stub(monkeypatch, fixture_prices)
    result = get_prices(["AAPL", "KO"], START, END)
    assert texts(result.notes) == [f"KO {NOT_ASSET}"]


def test_type_rejected_does_not_change_the_others_or_download(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {}, {"JNJ": "FUTURE"})
    asked = []

    def fake(tickers, *a):
        asked.append(tickers)
        return fixture_prices[tickers]

    monkeypatch.setattr(data, "download_yahoo", fake)
    result = get_prices(["AAPL", "MSFT", "JNJ"], START, END)
    assert asked == [["AAPL", "MSFT"]] and len(result.prices) == len(fixture_prices)


def test_type_all_rejected_gives_the_empty_result(monkeypatch):
    set_currencies(monkeypatch, {}, {"^GSPC": "INDEX", "GC=F": "FUTURE"})

    def no_download(*a):
        raise AssertionError("nothing should be downloaded")

    monkeypatch.setattr(data, "download_yahoo", no_download)
    result = get_prices(["^gspc", "GC=F"], START, END)
    assert result.prices.shape == (0, 0) and (result.start, result.end) == (START, END)
    assert result.dropped == ["^GSPC", "GC=F"]
    assert texts(result.notes) == [f"^GSPC {NOT_ASSET}", f"GC=F {NOT_ASSET}"]


def test_type_unconfirmed_note_not_on_snapshot_path(monkeypatch):
    monkeypatch.setattr(data, "quote_info", lambda tickers: dict.fromkeys(tickers, (None, None)))
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot" and not any("confirm" in n for n in texts(result.notes))


# saved_prices and saved_risk_free: the saved example, never a Yahoo call

EXAMPLE = data.DEFAULT_PRESET


def no_yahoo(monkeypatch):
    """Count every use of yfinance's download and Ticker; the count must stay at zero."""
    calls = []
    for name in ("download", "Ticker"):
        monkeypatch.setattr(yfinance, name, lambda *a, _n=name, **k: calls.append(_n))
    return calls


@pytest.mark.parametrize("years", [3, 5, 10])
def test_saved_prices_equal_the_snapshot_path_of_get_prices(monkeypatch, years):
    calls = no_yahoo(monkeypatch)
    saved = data.saved_prices(EXAMPLE, years)
    end = saved.end
    start = (pd.Timestamp(end) - pd.DateOffset(years=years)).date()
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    via_get = get_prices(EXAMPLE, start, end)
    pd.testing.assert_frame_equal(saved.prices, via_get.prices)
    assert saved.source == via_get.source == "snapshot"
    assert (saved.start, saved.end) == (via_get.start, via_get.end)
    assert saved.dropped == [] and saved.notes == []
    assert texts(via_get.notes) == [data.TEXT_FALLBACK]  # the one thing saved_prices leaves out
    assert calls == []
    assert saved.start >= start and (saved.start - start).days <= data.START_TOLERANCE_DAYS


def test_currency_note_reads_as_the_owner_wrote_it(monkeypatch):
    monkeypatch.setattr(data, "quote_info", lambda t: dict.fromkeys(t, ("MXN", "EQUITY")))
    result = get_prices(["WALMEX.MX"], START, END)
    assert texts(result.notes) == [
        "WALMEX.MX removed: this version only accepts assets quoted in US dollars."
    ]


def test_every_example_ticker_has_a_saved_name():
    names = pd.read_csv(data.SNAPSHOT_PATH.with_name(data.NAMES_FILE), index_col=0)["name"]
    assert list(names.index) == data.DEFAULT_PRESET
    assert all(isinstance(n, str) and n.strip() for n in names)


def test_saved_prices_carry_names_with_no_yahoo_call(monkeypatch):
    calls = no_yahoo(monkeypatch)
    result = data.saved_prices(["KO", "AAPL"], 3)
    assert list(result.names) == ["KO", "AAPL"]  # column order
    assert result.names["AAPL"] == "Apple Inc."
    assert calls == []


def test_names_only_for_tickers_the_saved_file_holds(monkeypatch, tmp_path):
    prices = pd.read_csv(FIXTURE, index_col=0, parse_dates=True)
    path = tmp_path / "preset_prices.csv"
    prices.to_csv(path)
    pd.DataFrame({"name": {"AAPL": "Apple Inc.", "KO": " "}}).rename_axis("ticker").to_csv(
        path.with_name(data.NAMES_FILE)
    )
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "KO", "JNJ"], START, END, path)
    assert result.source == "snapshot"
    assert result.names == {"AAPL": "Apple Inc."}  # blank name and absent ticker: nothing
    (tmp_path / "other").mkdir()
    prices.to_csv(tmp_path / "other" / "preset_prices.csv")
    bare = get_prices(["AAPL"], START, END, tmp_path / "other" / "preset_prices.csv")
    assert bare.names == {}  # no names file next to the prices


def test_names_are_empty_when_no_ticker_survives():
    assert get_prices([], START, END).names == {}


def test_yahoo_path_names_come_from_the_saved_list_only(monkeypatch, fixture_prices):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices)
    result = get_prices(list(fixture_prices.columns), START, END)
    assert result.source == "yahoo"
    assert set(result.names) <= set(result.prices.columns)
    assert all(result.names[t] for t in result.names)


def test_refresh_names_writes_fetched_names_and_keeps_the_file_on_an_empty_one(
    monkeypatch, scripts_in_tmp
):
    (prices_script, _), _, explicit = scripts_in_tmp
    target = explicit / data.NAMES_FILE
    monkeypatch.setattr(prices_script, "download_names", lambda t: {k: f"{k} Inc." for k in t})
    prices_script.refresh_names(target)
    saved = pd.read_csv(target, index_col=0)["name"]
    assert list(saved.index) == data.DEFAULT_PRESET and saved["KO"] == "KO Inc."
    monkeypatch.setattr(prices_script, "download_names", lambda t: dict.fromkeys(t, ""))
    with pytest.raises(SystemExit):
        prices_script.refresh_names(target)
    assert pd.read_csv(target, index_col=0)["name"]["KO"] == "KO Inc."


def test_saved_prices_ends_on_the_last_saved_date_and_follows_request_order(monkeypatch):
    calls = no_yahoo(monkeypatch)
    last = pd.read_csv(data.SNAPSHOT_PATH, index_col=0, parse_dates=True).index[-1].date()
    result = data.saved_prices(["ko", " aapl", "KO", "JNJ", ""], 3)
    assert list(result.prices.columns) == ["KO", "AAPL", "JNJ"]
    assert result.end == last and result.prices.index[-1].date() == last
    assert calls == []


def test_saved_prices_ticker_outside_the_saved_data_raises():
    with pytest.raises(ValueError, match="Not in the saved data: TSLA"):
        data.saved_prices(["AAPL", "tsla"], 3)
    with pytest.raises(ValueError, match="No tickers"):
        data.saved_prices([" "], 3)


def test_saved_prices_with_too_little_history_raises():
    with pytest.raises(ValueError, match="starts on 2 Jan 2020, so it does not cover 1 years"):
        data.saved_prices(["AAPL"], 1, FIXTURE)
    assert data.saved_prices(["AAPL"], 0, FIXTURE).source == "snapshot"  # a window it does cover


def test_saved_risk_free_equals_the_fallback_and_is_checked(monkeypatch, rf_file, tmp_path):
    calls = no_yahoo(monkeypatch)
    saved = data.saved_risk_free(rf_file)
    assert (saved.rate, saved.as_of, saved.source) == (0.04, date(2026, 1, 2), "snapshot")
    monkeypatch.setattr(yfinance, "download", lambda *a, **k: pd.DataFrame())
    assert data.risk_free_default(rf_file) == saved
    assert calls == []
    assert data.saved_risk_free().source == "snapshot"  # the committed file
    bad = tmp_path / "bad.csv"
    bad.write_text("date,rate\n2026-01-02,4.15\n")
    with pytest.raises(ValueError):
        data.saved_risk_free(bad)


def test_the_saved_paths_never_import_yfinance():
    code = (
        "import sys\n"
        "from optimizer import data\n"
        f"data.saved_prices({EXAMPLE!r}, 5)\n"
        "data.saved_risk_free()\n"
        "assert 'yfinance' not in sys.modules, 'yfinance was imported'\n"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


# Mixed calendars: crypto does not set the dates


def with_types(monkeypatch, types):
    monkeypatch.setattr(
        data, "quote_info", lambda ts: {t: ("USD", types.get(t, "EQUITY")) for t in ts}
    )


def mixed_download(monkeypatch, columns, **edits):
    raw = mixed_calendar_frame()
    raw["ETH-USD"] = 100.0
    raw = raw[columns].copy()
    for column, (rows, value) in edits.items():
        raw.iloc[rows, raw.columns.get_loc(column.replace("_", "-"))] = value
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    return raw


CRYPTO_TYPES = {"BTC-USD": "CRYPTOCURRENCY", "ETH-USD": "CRYPTOCURRENCY"}
WINDOW = (date(2020, 1, 1), date(2020, 3, 31))


def test_crypto_only_selection_keeps_its_daily_calendar_with_no_note(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    raw = mixed_download(monkeypatch, ["BTC-USD", "ETH-USD"])
    result = get_prices(["BTC-USD", "ETH-USD"], *WINDOW)
    assert len(result.prices) == len(raw) and result.notes == []
    assert result.asset_types == {"BTC-USD": "cryptocurrency", "ETH-USD": "cryptocurrency"}


def test_two_crypto_and_one_stock_keep_all_three_on_the_stock_calendar(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    raw = mixed_download(monkeypatch, ["AAPL", "BTC-USD", "ETH-USD"])
    result = get_prices(["AAPL", "BTC-USD", "ETH-USD"], *WINDOW)
    assert result.dropped == [] and list(result.prices.columns) == ["AAPL", "BTC-USD", "ETH-USD"]
    assert len(result.prices) == int((raw.index.day_of_week < 5).sum())
    assert texts(result.notes) == [data.TEXT_CRYPTO]
    assert [n.kind for n in result.notes] == [data.INFO]
    assert result.asset_types["AAPL"] == "equity"
    assert result.asset_types["ETH-USD"] == "cryptocurrency"


def test_stock_plus_one_crypto_reads_crypto_on_the_stock_dates(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    raw = mixed_download(monkeypatch, ["AAPL", "BTC-USD"])
    raw["BTC-USD"] = np.arange(len(raw), dtype=float) + 100
    result = get_prices(["AAPL", "BTC-USD"], *WINDOW)
    assert (result.prices.index.day_of_week < 5).all()
    monday = result.prices.index[result.prices.index.day_of_week == 0][1]
    friday = result.prices.index[result.prices.index < monday][-1]
    assert (monday - friday).days == 3  # the weekend move is inside this price-to-price return
    assert result.prices.loc[monday, "BTC-USD"] == raw.loc[monday, "BTC-USD"]
    assert texts(result.notes) == [data.TEXT_CRYPTO]


def test_unknown_type_votes_as_a_stock_and_keeps_its_warning(monkeypatch):
    def lookup(ts):
        return {t: ((None, None) if t == "AAPL" else ("USD", CRYPTO_TYPES[t])) for t in ts}

    monkeypatch.setattr(data, "quote_info", lookup)
    mixed_download(monkeypatch, ["AAPL", "BTC-USD"])
    result = get_prices(["AAPL", "BTC-USD"], *WINDOW)
    assert (result.prices.index.day_of_week < 5).all()
    assert (
        "Could not confirm that AAPL is a stock, an ETF or crypto quoted in US dollars."
        in texts(result.notes)
    )
    assert result.asset_types == {"AAPL": "unknown", "BTC-USD": "cryptocurrency"}


def test_crypto_with_real_gaps_on_trading_days_is_dropped(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    mixed_download(monkeypatch, ["AAPL", "MSFT", "BTC-USD"], BTC_USD=(slice(10, 40), np.nan))
    result = get_prices(["AAPL", "MSFT", "BTC-USD"], *WINDOW)
    assert result.dropped == ["BTC-USD"] and list(result.prices.columns) == ["AAPL", "MSFT"]
    assert texts(result.notes)[0].startswith("BTC-USD is left out of this period: no price on ")
    assert "of the trading days (limit 5%)." in texts(result.notes)[0]
    assert data.TEXT_CRYPTO not in texts(result.notes)  # no crypto asset left


def test_crypto_note_only_when_crypto_and_non_crypto_are_both_kept(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    for columns, expected in [
        (["AAPL", "MSFT"], False),
        (["BTC-USD", "ETH-USD"], False),
        (["AAPL", "BTC-USD"], True),
    ]:
        mixed_download(monkeypatch, columns)
        notes = texts(get_prices(columns, *WINDOW).notes)
        assert (data.TEXT_CRYPTO in notes) is expected, columns


def test_asset_types_on_the_snapshot_path_saved_prices_and_the_empty_result(monkeypatch):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    snap = get_prices(["AAPL", "MSFT"], START, END, snapshot_path=FIXTURE)
    assert snap.asset_types == {"AAPL": "equity", "MSFT": "equity"}
    monkeypatch.setattr(data, "quote_info", lambda ts: dict.fromkeys(ts, (None, None)))
    failed = get_prices(["AAPL"], START, END, snapshot_path=FIXTURE)
    assert failed.asset_types == {"AAPL": "equity"}
    assert data.saved_prices(["AAPL", "KO"], 3).asset_types == {"AAPL": "equity", "KO": "equity"}
    assert get_prices(["ZZZZ"], START, END, snapshot_path=FIXTURE).asset_types == {}
    assert get_prices([], START, END).asset_types == {}


def test_asset_types_on_the_yahoo_path(monkeypatch, fixture_prices):
    with_types(monkeypatch, {"KO": "ETF"})
    monkeypatch.setattr(data, "download_yahoo", lambda t, *a: fixture_prices[t])
    assert get_prices(["AAPL", "KO"], START, END).asset_types == {"AAPL": "equity", "KO": "etf"}


def test_stocks_only_frames_do_not_depend_on_the_crypto_rule(fixture_prices):
    raw = fixture_prices.copy()
    raw.iloc[30, 0] = np.nan
    plain = clean(raw, list(raw.columns), START)
    with_empty = clean(raw, list(raw.columns), START, crypto=())
    pd.testing.assert_frame_equal(plain[0], with_empty[0], check_exact=True)
    assert texts(plain[2]) == texts(with_empty[2])


def test_left_out_note_in_a_crypto_only_selection_does_not_say_stocks():
    idx = pd.date_range("2020-01-01", periods=50)
    raw = pd.DataFrame(100.0, index=idx, columns=["BTC-USD", "ETH-USD"])
    raw.loc[idx[20], "ETH-USD"] = np.nan  # two voters: one gap puts the date outside
    _, _, notes = clean(raw, list(raw.columns), date(2020, 1, 1), crypto=CRYPTO)
    assert texts(notes) == [
        "1 date left out: half or more of your assets had no price on it "
        "(prices existed for: BTC-USD)."
    ]
    assert notes[0].kind == data.INFO


# Review items D2 to D4 and the mutation gaps


def test_crypto_line_not_shown_when_only_unknown_types_set_the_calendar(monkeypatch):
    # one confirmed crypto, one unknown: the unknown one sets a daily calendar
    monkeypatch.setattr(
        data,
        "quote_info",
        lambda ts: {t: ("USD", "CRYPTOCURRENCY") if t == "BTC-USD" else (None, None) for t in ts},
    )
    mixed_download(monkeypatch, ["BTC-USD", "ETH-USD"])
    result = get_prices(["BTC-USD", "ETH-USD"], *WINDOW)
    assert len(result.prices) == len(mixed_calendar_frame())  # daily
    assert data.TEXT_CRYPTO not in texts(result.notes)
    # a confirmed stock next to an unknown one: the stock calendar is real, so the line stays
    monkeypatch.setattr(
        data,
        "quote_info",
        lambda ts: {
            t: {"BTC-USD": ("USD", "CRYPTOCURRENCY"), "ETH-USD": (None, None)}.get(
                t, ("USD", "EQUITY")
            )
            for t in ts
        },
    )
    mixed_download(monkeypatch, ["AAPL", "BTC-USD", "ETH-USD"])
    result = get_prices(["AAPL", "BTC-USD", "ETH-USD"], *WINDOW)
    assert data.TEXT_CRYPTO in texts(result.notes)


def test_asset_types_lists_only_kept_tickers(monkeypatch, fixture_prices):
    raw = fixture_prices[["AAPL", "MSFT", "KO"]].copy()
    raw.loc[raw.index[:20], "KO"] = np.nan  # no full history: dropped
    set_currencies(monkeypatch, {"JNJ": "EUR"})  # rejected: never downloaded
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["AAPL", "MSFT", "KO", "JNJ"], START, END)
    assert result.dropped == ["KO", "JNJ"]
    assert list(result.asset_types) == list(result.prices.columns) == ["AAPL", "MSFT"]


def test_note_kinds_do_not_come_from_the_text(monkeypatch):
    """Replace every date and crypto template by text that says nothing about its meaning."""
    for name in ("TEXT_LEFT_OUT", "TEXT_LEFT_OUT_CRYPTO"):
        monkeypatch.setattr(data, name, "Q {dates} {them} {names}")
    monkeypatch.setattr(data, "TEXT_GAPS", "Q {dates} {causes}")
    monkeypatch.setattr(data, "TEXT_CRYPTO", "Q")
    _, _, left_out = clean(us_and_jp(), ["US", "JP"], date(2020, 1, 1))
    assert [n.text[:2] for n in left_out] == ["Q "] and left_out[0].kind == data.INFO
    daily = pd.DataFrame(100.0, index=pd.date_range("2020-01-01", periods=50), columns=CRYPTO)
    daily.loc[daily.index[20], "ETH-USD"] = np.nan
    _, _, crypto_only = clean(daily, list(CRYPTO), date(2020, 1, 1), crypto=CRYPTO)
    assert crypto_only[0].text.startswith("Q ") and crypto_only[0].kind == data.INFO
    mixed = mixed_calendar_frame()
    mixed["KO"] = mixed["AAPL"]
    mixed.iloc[30, 0] = np.nan
    _, _, notes = clean(mixed, list(mixed.columns), date(2020, 1, 1), crypto=("BTC-USD",))
    assert [n.kind for n in notes] == [data.INFO, data.INFO]
    assert all(n.text.startswith("Q") for n in notes)


def test_committed_snapshot_covers_3_5_and_10_years_with_days_to_spare():
    raw = pd.read_csv(data.SNAPSHOT_PATH, index_col=0, parse_dates=True)
    end = raw.index[-1]
    for years in (3, 5, 10):
        start = pd.Timestamp(end) - pd.DateOffset(years=years)
        spare = data.START_TOLERANCE_DAYS - (raw.index[0] - start).days
        assert spare >= 3, (years, raw.index[0].date(), start.date())
        data.saved_prices(data.DEFAULT_PRESET, years)  # does not raise


def test_refresh_asks_for_ten_years_by_the_rule_of_saved_prices_plus_a_margin(
    monkeypatch, scripts_in_tmp
):
    (prices_script, _), _, explicit = scripts_in_tmp
    asked = []
    idx = pd.bdate_range("2016-12-01", periods=2500)
    frame = pd.DataFrame(100.0, index=idx, columns=data.DEFAULT_PRESET)
    monkeypatch.setattr(
        prices_script, "download_yahoo", lambda t, start, end: asked.append((start, end)) or frame
    )
    prices_script.refresh(explicit / "preset_prices.csv")
    start, end = asked[0]
    ten_years = (pd.Timestamp(end) - pd.DateOffset(years=10)).date()
    assert (ten_years - start).days == prices_script.MARGIN_DAYS >= 10
    # worst case in saved_prices: last close 4 days old, first trading day 3 days after the start
    assert 4 + 3 <= data.START_TOLERANCE_DAYS + prices_script.MARGIN_DAYS - 3


# --- tickers Yahoo did not answer for (a known symbol with no prices in this download) ---


def lookup_only(monkeypatch, known):
    """The lookup answers for `known` and returns (None, None) for the rest, like a typo."""
    monkeypatch.setattr(
        data,
        "quote_info",
        lambda tickers: {t: ("USD", "EQUITY") if t in known else (None, None) for t in tickers},
    )


def test_unanswered_known_symbol_without_prices_is_told_from_a_typo(monkeypatch, fixture_prices):
    """C03: after a partial answer both are removed for good and `unanswered` is empty; the
    known symbol gets the short note, the typo the one that explains what a ticker is."""
    lookup_only(monkeypatch, {"AAPL", "MSFT"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL", "MSFT", "ZZZZQQ"], START, END)
    assert result.dropped == ["MSFT", "ZZZZQQ"]
    assert result.unanswered == []
    assert texts(result.notes) == ["MSFT removed: no prices returned.", removed_unknown("ZZZZQQ")]


def test_empty_column_counts_like_a_missing_one(monkeypatch, fixture_prices):
    frame = fixture_prices[["AAPL", "MSFT"]].copy()
    frame["MSFT"] = np.nan
    monkeypatch.setattr(data, "download_yahoo", lambda *a: frame)
    result = get_prices(["AAPL", "MSFT"], START, END)
    assert result.dropped == ["MSFT"]  # C03: removed for good, so not "unanswered"
    assert result.unanswered == []


def test_unanswered_is_empty_when_everything_answers_or_data_is_just_poor(
    monkeypatch, fixture_prices
):
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices[["AAPL", "MSFT"]])
    assert get_prices(["AAPL", "MSFT"], START, END).unanswered == []
    late = fixture_prices[["AAPL", "MSFT"]].copy()
    late.loc[late.index[:10], "MSFT"] = np.nan  # prices came, but no full history
    monkeypatch.setattr(data, "download_yahoo", lambda *a: late)
    result = get_prices(["AAPL", "MSFT"], START, END)
    assert result.dropped == ["MSFT"]
    assert result.unanswered == []


def test_unanswered_a_wrong_type_or_currency_is_not_unanswered(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "EUR"}, {"^GSPC": "INDEX"})
    monkeypatch.setattr(data, "download_yahoo", lambda tickers, *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL", "KO", "^GSPC"], START, END)
    assert result.dropped == ["KO", "^GSPC"]
    assert result.unanswered == []


def test_unanswered_when_both_lookup_and_prices_fail_cannot_be_told_from_a_typo(
    monkeypatch, fixture_prices
):
    lookup_only(monkeypatch, set())
    monkeypatch.setattr(data, "download_yahoo", lambda *a: fixture_prices[["AAPL"]])
    result = get_prices(["AAPL", "MSFT"], START, END)
    assert result.dropped == ["MSFT"]
    assert result.unanswered == []


def test_unanswered_when_the_whole_download_fails(monkeypatch):
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    # snapshot fallback: AAPL is saved and shown, NVDA is not saved and Yahoo gave nothing
    result = get_prices(["AAPL", "NVDA", "ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot"
    assert result.dropped == ["NVDA", "ZZZZQQ"]
    assert result.unanswered == ["NVDA"]
    # nothing to fall back on: empty result, the known symbol is still listed
    result = get_prices(["NVDA", "ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert result.prices.empty
    assert result.unanswered == ["NVDA"]


def test_saved_prices_has_no_unanswered():
    from optimizer.data import saved_prices

    assert saved_prices(["AAPL"], 1).unanswered == []


# --- period_dependent: drops by rule 1 (no full history) or rule 2 (too much missing data) ---


def _poor(fixture_prices):
    """KO has no full history (rule 1), JNJ too many gaps (rule 2); AAPL, MSFT are fine."""
    frame = fixture_prices[["AAPL", "KO", "JNJ", "MSFT"]].copy()
    frame.loc[frame.index[:20], "KO"] = np.nan
    frame.iloc[10 : 10 + int(len(frame) * 0.1), frame.columns.get_loc("JNJ")] = np.nan
    return frame


def test_period_dependent_rule_1_and_rule_2_only_in_dropped_order(monkeypatch, fixture_prices):
    frame = _poor(fixture_prices)
    period = []
    _, dropped, _ = clean(frame, list(frame.columns), START, period_dependent=period)
    assert dropped == ["KO", "JNJ"] and period == ["KO", "JNJ"]
    monkeypatch.setattr(data, "download_yahoo", lambda *a: frame)
    result = get_prices(["JNJ", "AAPL", "KO", "MSFT"], START, END)
    assert result.source == "yahoo"
    assert result.dropped == ["JNJ", "KO"]
    assert result.period_dependent == ["JNJ", "KO"]  # same order as dropped


def test_period_dependent_leaves_out_the_other_drops(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"EURX": "EUR"}, {"^GSPC": "INDEX"})
    frame = _poor(fixture_prices)  # no column for ZZZZQQ or EURX
    monkeypatch.setattr(data, "download_yahoo", lambda *a: frame)
    result = get_prices(["AAPL", "KO", "ZZZZQQ", "EURX", "^GSPC", "JNJ"], START, END)
    assert result.dropped == ["KO", "ZZZZQQ", "EURX", "^GSPC", "JNJ"]
    assert result.period_dependent == ["KO", "JNJ"]
    assert set(result.period_dependent) <= set(result.dropped)


def test_period_dependent_on_the_saved_data_and_the_fallback(monkeypatch, fixture_prices, tmp_path):
    from optimizer.data import saved_prices

    assert saved_prices(["AAPL"], 1).period_dependent == []
    path = tmp_path / "poor_prices.csv"
    _poor(fixture_prices).to_csv(path)
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "KO", "TSLA", "JNJ"], START, END, snapshot_path=path)
    assert result.source == "snapshot"
    assert result.dropped == ["KO", "TSLA", "JNJ"]
    assert result.period_dependent == ["KO", "JNJ"]  # TSLA: not in the saved data


def test_period_dependent_is_empty_for_the_empty_results(monkeypatch):
    assert get_prices([], START, END).period_dependent == []
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert result.prices.empty and result.period_dependent == []


def test_period_dependent_when_nothing_is_usable(monkeypatch, fixture_prices):
    frame = fixture_prices[["AAPL"]].copy()
    frame.loc[frame.index[:20], "AAPL"] = np.nan
    monkeypatch.setattr(data, "download_yahoo", lambda *a: frame)
    result = get_prices(["AAPL"], START, END)
    assert result.prices.empty
    assert result.dropped == ["AAPL"] and result.period_dependent == ["AAPL"]


# --- the note for a ticker Yahoo knows but sent no prices for (owner, 2 Dec) ---

NO_ANSWER_NVDA = "NVDA: Yahoo Finance sent no prices this time. Try again later."


REMOVED_NVDA = "NVDA removed: no prices returned."


def retrying(monkeypatch, first, again=None):
    """`download_yahoo` answers `first` for the whole selection and `again` (a frame, or an
    exception to raise) for a retry of one ticker; returns the list of calls made."""
    calls = []

    def fake(tickers, start, end):
        calls.append((list(tickers), start, end))
        if len(calls) == 1:
            return first
        if isinstance(again, Exception):
            raise again
        return first if again is None else again

    monkeypatch.setattr(data, "download_yahoo", fake)
    return calls


def test_partial_answer_retries_once_and_removes_a_ticker_still_without_prices(
    monkeypatch, fixture_prices
):
    """C03 (owner, 5 Dec): Yahoo sent prices for AAPL, none for NVDA. NVDA is asked once more on
    its own; still nothing, so it is removed for good, not held back as a passing failure."""
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    calls = retrying(monkeypatch, fixture_prices[["AAPL"]], pd.DataFrame())
    result = get_prices(["AAPL", "NVDA"], START, END)
    assert calls == [(["AAPL", "NVDA"], START, END), (["NVDA"], START, END)]
    assert result.source == "yahoo" and list(result.prices.columns) == ["AAPL"]
    assert result.dropped == ["NVDA"] and result.unanswered == []
    assert texts(result.notes) == [REMOVED_NVDA]
    assert result.notes[0].kind == data.WARNING and result.notes[0].ticker == "NVDA"


def test_partial_answer_retry_that_brings_prices_keeps_the_ticker(monkeypatch, fixture_prices):
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    late = fixture_prices[["MSFT"]].rename(columns={"MSFT": "NVDA"}).iloc[1:]  # other dates
    calls = retrying(monkeypatch, fixture_prices[["AAPL"]], late)
    result = get_prices(["AAPL", "NVDA"], START, END)
    assert len(calls) == 2 and calls[1][0] == ["NVDA"]
    assert result.dropped == [] and result.unanswered == []
    assert list(result.prices.columns) == ["AAPL", "NVDA"]
    assert not any("NVDA" in n for n in texts(result.notes))


def test_partial_answer_retry_with_a_date_of_its_own_keeps_the_first_calendar(
    monkeypatch, fixture_prices
):
    """The retry's prices are joined on dates: a day only the retried ticker has is no trading
    day of the others, so it is left out like any day outside the calendar."""
    lookup_only(monkeypatch, {"AAPL", "MSFT", "NVDA"})
    late = fixture_prices[["JNJ"]].rename(columns={"JNJ": "NVDA"})
    extra = next(
        day
        for day in pd.date_range(late.index[0], late.index[-1])
        if day not in fixture_prices.index
    )
    late.loc[extra] = 1.0
    retrying(monkeypatch, fixture_prices[["AAPL", "MSFT"]], late.sort_index())
    result = get_prices(["AAPL", "MSFT", "NVDA"], START, END)
    assert list(result.prices.columns) == ["AAPL", "MSFT", "NVDA"] and result.dropped == []
    assert extra not in result.prices.index
    assert len(result.prices) == len(fixture_prices.loc[result.prices.index[0] :])


def test_partial_answer_retry_that_raises_counts_as_no_prices(monkeypatch, fixture_prices):
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    calls = retrying(monkeypatch, fixture_prices[["AAPL"]], OSError("down"))
    result = get_prices(["AAPL", "NVDA"], START, END)
    assert len(calls) == 2
    assert result.dropped == ["NVDA"] and result.unanswered == []
    assert texts(result.notes) == [REMOVED_NVDA]


def test_partial_answer_retries_each_empty_ticker_once_and_only_those(monkeypatch, fixture_prices):
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    frame = fixture_prices[["AAPL"]].copy()
    frame["NVDA"] = np.nan  # an empty column counts like a missing one
    calls = retrying(monkeypatch, frame, pd.DataFrame())
    get_prices(["AAPL", "NVDA", "ZZZZQQ"], START, END)
    assert [c[0] for c in calls] == [["AAPL", "NVDA", "ZZZZQQ"], ["NVDA"], ["ZZZZQQ"]]


def test_partial_answer_retry_does_not_touch_tickers_rejected_for_type(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"KO": "EUR"}, {"^GSPC": "INDEX"})
    calls = retrying(monkeypatch, fixture_prices[["AAPL"]], pd.DataFrame())
    get_prices(["AAPL", "KO", "^GSPC"], START, END)
    assert [c[0] for c in calls] == [["AAPL"]]


def test_partial_answer_unknown_ticker_still_without_prices_keeps_the_long_note(
    monkeypatch, fixture_prices
):
    lookup_only(monkeypatch, {"AAPL"})  # the lookup does not know ZZZZQQ: a name or a typo
    calls = retrying(monkeypatch, fixture_prices[["AAPL"]], pd.DataFrame())
    result = get_prices(["AAPL", "ZZZZQQ"], START, END)
    assert [c[0] for c in calls] == [["AAPL", "ZZZZQQ"], ["ZZZZQQ"]]
    assert result.dropped == ["ZZZZQQ"] and result.unanswered == []
    assert texts(result.notes) == [removed_unknown("ZZZZQQ")]


def test_whole_selection_failure_is_not_retried_and_keeps_the_try_again_note(monkeypatch):
    """C03: when Yahoo gave nothing for the whole selection nothing changes: the lookup-known
    ticker is a passing failure (`unanswered`, "try again later") and no retry is made."""
    lookup_only(monkeypatch, {"NVDA"})
    for first in (pd.DataFrame(), OSError("down")):
        calls = []

        def fake(tickers, start, end, first=first, calls=calls):
            calls.append(list(tickers))
            if isinstance(first, Exception):
                raise first
            return first

        monkeypatch.setattr(data, "download_yahoo", fake)
        result = get_prices(["NVDA"], START, END, snapshot_path=FIXTURE)
        assert calls == [["NVDA"]]
        assert result.unanswered == ["NVDA"]
        assert texts(result.notes) == [data.TEXT_YAHOO_NONE, NO_ANSWER_NVDA]


def test_no_answer_note_for_a_type_only_lookup_after_a_partial_answer(monkeypatch, fixture_prices):
    set_currencies(monkeypatch, {"NVDA": None})  # the lookup gave the type, not the currency
    frame = fixture_prices[["AAPL"]].copy()
    frame["NVDA"] = np.nan
    monkeypatch.setattr(data, "download_yahoo", lambda *a: frame)
    result = get_prices(["AAPL", "NVDA"], START, END)
    assert texts(result.notes) == [REMOVED_NVDA]  # C03: the short note, not "try again later"
    assert result.notes[0].kind == data.WARNING


def test_no_answer_note_when_yahoo_sends_nothing_and_nothing_is_saved(monkeypatch):
    lookup_only(monkeypatch, {"NVDA"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["NVDA", "ZZZZQQ"], START, END, snapshot_path=FIXTURE)
    assert result.prices.empty and result.source == "yahoo"
    assert result.dropped == ["NVDA", "ZZZZQQ"] and result.unanswered == ["NVDA"]
    assert texts(result.notes) == [
        data.TEXT_YAHOO_NONE,
        NO_ANSWER_NVDA,
        removed_unknown("ZZZZQQ"),
    ]
    assert {n.kind for n in result.notes} == {data.WARNING}


def test_g1_outage_does_not_tell_a_real_ticker_what_a_ticker_is(monkeypatch):
    # The download raises and the lookup fails too (an outage): NVDA is real, so it gets the
    # short note, not "Assets go by their ticker".
    def boom(*args, **kwargs):
        raise ConnectionError("no network")

    lookup_only(monkeypatch, set())
    monkeypatch.setattr(data, "download_yahoo", boom)
    result = get_prices(["NVDA"], START, END, snapshot_path=FIXTURE)
    assert result.prices.empty and result.dropped == ["NVDA"]
    assert texts(result.notes) == [data.TEXT_YAHOO_NONE, "NVDA removed: no prices returned."]


def test_g1_a_failed_download_with_a_working_lookup_still_explains_a_name(monkeypatch):
    # Yahoo's lookup answers for NVDA, so it is up: "Tesla" is then a name or a typo.
    def boom(*args, **kwargs):
        raise ConnectionError("no network")

    lookup_only(monkeypatch, {"NVDA"})
    monkeypatch.setattr(data, "download_yahoo", boom)
    result = get_prices(["NVDA", "TESLA"], START, END, snapshot_path=FIXTURE)
    assert texts(result.notes)[2] == removed_unknown("TESLA")


def test_saved_data_stands_in_keeps_the_not_saved_reason(monkeypatch):
    # The shown prices come from the saved data, so the reason NVDA is absent is that file.
    lookup_only(monkeypatch, {"AAPL", "NVDA"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL", "NVDA"], START, END, snapshot_path=FIXTURE)
    assert result.source == "snapshot" and result.unanswered == ["NVDA"]
    assert texts(result.notes) == [
        data.TEXT_FALLBACK,
        "NVDA removed: the saved data only covers the example portfolio.",
    ]


def test_saved_data_with_no_prices_in_the_window_keeps_no_prices_returned(monkeypatch):
    lookup_only(monkeypatch, {"AAPL"})
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    result = get_prices(["AAPL"], date(2021, 1, 1), date(2021, 6, 30), snapshot_path=FIXTURE)
    assert "AAPL removed: no prices returned." in texts(result.notes)
    assert not any("Try again later" in t for t in texts(result.notes))


# Two voters: each is measured on the other's dates (rule 3)


def removed_for_missing(ticker, share):
    return (
        f"{ticker} is left out of this period: "
        f"no price on {share:.1%} of the trading days (limit 5%)."
    )


def two_stocks(n=100):
    return pd.DataFrame(100.0, index=pd.bdate_range("2020-01-01", periods=n), columns=["A", "B"])


def test_two_voters_a_stock_with_many_gaps_no_longer_costs_the_other_its_dates():
    raw = two_stocks()
    raw.iloc[10:20, 0] = np.nan  # 10% of B's dates
    prices, dropped, notes = clean(raw, ["A", "B"], date(2020, 1, 1))
    assert dropped == ["A"]
    assert texts(notes) == [removed_for_missing("A", 0.1)]  # no "left out" note
    assert notes[0].kind == data.WARNING
    assert list(prices.columns) == ["B"] and len(prices) == 100


def test_two_voters_small_gaps_are_handled_as_before():
    raw = two_stocks()
    raw.iloc[10:13, 0] = np.nan  # 3% of B's dates
    prices, dropped, notes = clean(raw, ["A", "B"], date(2020, 1, 1))
    assert dropped == [] and list(prices.columns) == ["A", "B"] and len(prices) == 97
    assert texts(notes) == [
        "3 dates left out: half or more of your stocks and ETFs had no price on them "
        "(prices existed for: B)."
    ]
    expected = today_rule(raw, ["A", "B"], date(2020, 1, 1))
    assert (dropped, list(prices.index), list(prices.columns)) == expected


def test_two_voters_both_with_many_gaps_leave_nothing_usable(monkeypatch):
    raw = two_stocks()
    raw.iloc[10:20, 0] = np.nan
    raw.iloc[50:60, 1] = np.nan  # each misses 10 of the other's 90 dates
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["A", "B"], date(2020, 1, 1), date(2020, 5, 19))
    assert result.dropped == ["A", "B"] and result.prices.shape == (0, 0)
    assert texts(result.notes) == [
        removed_for_missing("A", 10 / 90),
        removed_for_missing("B", 10 / 90),
        data.TEXT_NO_USABLE,
    ]


def test_two_stocks_plus_crypto_the_survivor_keeps_its_dates_and_crypto_follows(monkeypatch):
    with_types(monkeypatch, CRYPTO_TYPES)
    weekdays = np.flatnonzero(mixed_calendar_frame().index.day_of_week < 5)  # 65 dates
    raw = mixed_download(monkeypatch, ["AAPL", "MSFT", "BTC-USD"], AAPL=(weekdays[10:17], np.nan))
    result = get_prices(["AAPL", "MSFT", "BTC-USD"], *WINDOW)
    assert result.dropped == ["AAPL"]
    assert list(result.prices.columns) == ["MSFT", "BTC-USD"]
    assert list(result.prices.index) == list(raw.index[weekdays])  # all of MSFT's dates
    assert texts(result.notes) == [removed_for_missing("AAPL", 7 / 65), data.TEXT_CRYPTO]


def test_two_crypto_only_the_survivor_keeps_its_daily_dates():
    daily = pd.DataFrame(100.0, index=pd.date_range("2020-01-01", periods=100), columns=CRYPTO)
    daily.iloc[30:40, 1] = np.nan
    prices, dropped, notes = clean(daily, list(CRYPTO), date(2020, 1, 1), crypto=CRYPTO)
    assert dropped == ["ETH-USD"] and list(prices.columns) == ["BTC-USD"]
    assert len(prices) == 100
    assert texts(notes) == [removed_for_missing("ETH-USD", 0.1)]


def test_three_asked_two_left_by_the_start_rule_are_measured_on_each_other():
    raw = two_stocks()
    raw["LATE"] = 100.0
    raw.iloc[:50, 2] = np.nan  # no full history
    raw.iloc[10:20, 0] = np.nan
    prices, dropped, notes = clean(raw, ["A", "B", "LATE"], date(2020, 1, 1))
    assert dropped == ["LATE", "A"] and list(prices.columns) == ["B"] and len(prices) == 100
    assert texts(notes)[1] == removed_for_missing("A", 0.1)


def today_rule(raw, tickers, start, crypto=()):
    """Rules 1 to 4 as they were before the two-voter rule (2 Dec 2026), without the notes:
    (dropped, sorted; kept rows; kept columns)."""
    raw = raw.reindex(columns=tickers).sort_index()
    limit = pd.Timestamp(start) + pd.Timedelta(days=data.START_TOLERANCE_DAYS)
    eligible = [t for t in tickers if raw[t].notna().any() and raw[t].first_valid_index() <= limit]
    voters = [t for t in eligible if t not in crypto] or eligible
    calendar = raw.index[raw[voters].notna().sum(axis=1) * 2 > len(voters)]
    kept = [t for t in eligible if not raw[t].loc[calendar].isna().mean() > MAX_MISSING_FRACTION]
    rows = raw.loc[calendar, kept].dropna().index
    return sorted(t for t in tickers if t not in kept), list(rows), kept


@pytest.mark.parametrize("seed", range(40))
def test_three_or_more_voters_and_one_voter_are_unchanged(seed):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2020-01-01", periods=120)
    n_stocks = int(rng.integers(3, 6)) if seed % 4 else 1
    names = [f"S{i}" for i in range(n_stocks)] + ["BTC-USD"] * (seed % 3 == 0)
    raw = pd.DataFrame(100.0, index=idx, columns=names)
    late = names[: max(0, n_stocks - 3)]  # at least three stocks keep a full history
    for t in names:  # random gaps, from none to about 15%, some in runs, some late starts
        raw.loc[rng.random(len(idx)) < rng.choice([0, 0.02, 0.05, 0.15]), t] = np.nan
        if rng.random() < 0.3:
            run = slice(int(rng.integers(30, 60)), int(rng.integers(60, 90)))
            raw.iloc[run, raw.columns.get_loc(t)] = np.nan
        if t in late and rng.random() < 0.5:
            raw.iloc[:20, raw.columns.get_loc(t)] = np.nan
    crypto = ("BTC-USD",)
    prices, dropped, _ = clean(raw, names, date(2020, 1, 1), crypto=crypto)
    assert (sorted(dropped), list(prices.index), list(prices.columns)) == today_rule(
        raw, names, date(2020, 1, 1), crypto
    )


def test_two_voters_a_complete_stock_next_to_a_daily_ticker_of_unknown_type_is_kept(monkeypatch):
    # the whole type lookup failed: BTC-USD votes like a stock, but its weekends are not gaps
    monkeypatch.setattr(data, "quote_info", lambda ts: dict.fromkeys(ts, (None, None)))
    raw = mixed_download(monkeypatch, ["AAPL", "BTC-USD"])
    result = get_prices(["AAPL", "BTC-USD"], *WINDOW)
    assert result.dropped == [] and list(result.prices.columns) == ["AAPL", "BTC-USD"]
    assert list(result.prices.index) == today_rule(raw, ["AAPL", "BTC-USD"], WINDOW[0])[1]
    assert (result.prices.index.day_of_week < 5).all()


# Unusually large one-day moves: an INFO note per asset, on the cleaned prices, nothing removed


def moving(**paths):
    """Business-day prices from 2020-01-02 for each ticker; a path is a list of prices."""
    n = len(next(iter(paths.values())))
    index = pd.bdate_range("2020-01-02", periods=n)
    return pd.DataFrame(paths, index=index, dtype=float)


def move_notes(notes):
    return [n for n in notes if "A single day this large" in n.text]


@pytest.mark.parametrize(
    ("after", "fires"), [(200.0, True), (199.9, False), (50.0, True), (50.1, False)]
)
def test_move_threshold_edges(monkeypatch, after, fires):
    raw = moving(AAA=[100.0] * 5 + [after] * 5, BBB=[10.0] * 10)
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["AAA", "BBB"], date(2020, 1, 2), date(2020, 1, 15))
    assert len(move_notes(result.notes)) == int(fires)
    assert result.prices.shape == (10, 2)  # nothing removed


def test_move_note_wording_kind_and_one_per_asset_with_its_largest_move(monkeypatch):
    raw = moving(
        AAA=[10.0, 30.0, 30.0, 12.0, 12.0, 4.0, 4.0, 4.0],  # +200%, -60%, -66.7%
        BBB=[5.0] * 8,
        CCC=[8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 3.0, 3.0],  # -62.5%
    )
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["CCC", "BBB", "AAA"], date(2020, 1, 2), date(2020, 1, 13))
    moves = move_notes(result.notes)
    assert texts(moves) == [
        "CCC moved -62.5% on 10 Jan 2020. A single day this large weighs heavily on its average "
        "return and volatility, and on every portfolio that holds it.",
        "AAA moved +200.0% on 3 Jan 2020. A single day this large weighs heavily on its average "
        "return and volatility, and on every portfolio that holds it.",
    ]
    assert all(n.kind == data.INFO for n in moves)
    assert result.notes[-2:] == moves  # after the other notes


def test_move_note_is_measured_on_the_cleaned_prices(monkeypatch):
    # In the raw prices AAA falls 40% on 2020-01-06 and 33% on 2020-01-07, neither past the
    # threshold; 2020-01-06 is left out (BBB has no price), so on the prices the app uses AAA
    # falls 60% on 2020-01-07
    raw = moving(AAA=[100.0, 100.0, 60.0] + [40.0] * 43, BBB=[10.0] * 46)
    raw.loc["2020-01-06", "BBB"] = np.nan
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["AAA", "BBB"], date(2020, 1, 2), raw.index[-1].date())
    assert pd.Timestamp("2020-01-06") not in result.prices.index
    assert texts(move_notes(result.notes)) == [
        "AAA moved -60.0% on 7 Jan 2020. A single day this large weighs heavily on its average "
        "return and volatility, and on every portfolio that holds it."
    ]


def test_move_note_never_for_a_dropped_asset(monkeypatch):
    path = [100.0, 300.0] + [300.0] * 38
    raw = moving(AAA=path, BBB=[10.0] * 40, CCC=[20.0] * 40)
    raw.iloc[5:15, 0] = np.nan  # AAA misses 25% of the days: dropped
    monkeypatch.setattr(data, "download_yahoo", lambda *a: raw)
    result = get_prices(["AAA", "BBB", "CCC"], date(2020, 1, 2), raw.index[-1].date())
    assert result.dropped == ["AAA"]
    assert move_notes(result.notes) == []


def test_move_note_on_the_snapshot_paths(monkeypatch, tmp_path):
    raw = moving(AAPL=[100.0] * 200 + [40.0] * 70, KO=[50.0] * 270)  # to 2021-01-13
    path = tmp_path / "saved.csv"
    raw.to_csv(path)
    expected = (
        "AAPL moved -60.0% on 8 Oct 2020. A single day this large weighs heavily on its average "
        "return and volatility, and on every portfolio that holds it."
    )
    saved = data.saved_prices(["AAPL", "KO"], 1, path)
    assert texts(saved.notes) == [expected]
    monkeypatch.setattr(data, "download_yahoo", lambda *a: pd.DataFrame())
    fallback = get_prices(["AAPL", "KO"], date(2020, 1, 2), date(2021, 1, 13), snapshot_path=path)
    assert fallback.source == "snapshot"
    assert texts(fallback.notes) == [data.TEXT_FALLBACK, expected]


@pytest.mark.parametrize("years", [3, 5, 10])
def test_saved_example_has_no_move_note(years):
    assert move_notes(data.saved_prices(EXAMPLE, years).notes) == []
