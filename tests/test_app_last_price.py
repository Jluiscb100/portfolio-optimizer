"""The note for a last price dated today (merge H, T07): it comes with the data notes, only
when the last price is of the day the page is opened, and nothing else changes."""

import sys
from datetime import date, timedelta
from html import unescape

from test_app_smoke import (
    fake_yahoo,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)
from test_app_smoke import (
    page_text as raw_page_text,
)

NOTE = "The last price is today's and may not be a closing price yet."
CRYPTO = ["BTC-USD", "ETH-USD"]  # quoted every day, so today's price exists on any weekday


def page_text(at) -> str:
    return unescape(raw_page_text(at))


def test_the_note_is_there_when_the_last_price_is_today_and_only_then():
    page = sys.modules["components.page"] if "components.page" in sys.modules else None
    if page is None:
        run_app()
        page = sys.modules["components.page"]
    today = date(2026, 12, 4)  # a fake "today", so the test does not depend on the calendar
    note = page.last_price_notes(today, today)
    assert [(n.kind, n.text) for n in note] == [("info", NOTE)]
    assert page.last_price_notes(today - timedelta(days=1), today) == []


def test_with_the_end_date_today_the_note_shows_and_with_a_past_one_it_does_not(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    assert NOTE not in page_text(at)  # the example's saved prices end in the past

    at.multiselect(key="assets").set_value(CRYPTO).run()
    assert not at.exception
    assert page_text(at).count(NOTE) == 1
    assert page_text(at).index("Good to know") < page_text(at).index(NOTE)

    at.checkbox(key="exact_dates").check().run()
    past = date.today() - timedelta(days=10)
    at.date_input(key="end").set_value(past).run()
    at.date_input(key="start").set_value(past - timedelta(days=900)).run()
    assert not at.exception
    assert NOTE not in page_text(at)
