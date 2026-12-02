"""The limits of the app's caches (app/cache.py), read off the cached functions themselves."""

import inspect
import sys

from test_app_smoke import (
    no_network,  # noqa: F401  (autouse: fresh app modules and caches for every test)
    run_app,
)

# The most entries each cache keeps. Changing one is a decision about memory: see the note at
# the top of app/cache.py for the measured size of an entry.
MAX_ENTRIES = {
    "recent_prices": 16,
    "yahoo_prices": 32,
    "saved_example": 8,
    "risk_free": 1,
    "results": 500,
    "answer": 1000,
    "frontier": 500,
    "cloud": 32,
    "market_line": 500,
    "target_risk": 2000,
}
# Only downloaded prices go out of date; nothing else has a time limit.
TIME_LIMITS = {"recent_prices": "2m", "yahoo_prices": "1h"}


def cached_functions(module) -> dict:
    return {name: f for name, f in vars(module).items() if hasattr(f, "clear") and callable(f)}


def test_every_cache_declares_its_limit():
    run_app()
    cache = sys.modules["cache"]

    found = cached_functions(cache)
    assert set(found) == set(MAX_ENTRIES)  # a new cache must come with a limit
    assert {name: f._info.max_entries for name, f in found.items()} == MAX_ENTRIES
    assert {name: f._info.ttl for name, f in found.items() if f._info.ttl} == TIME_LIMITS
    # And none is declared any other way: every st.cache_data in the file names max_entries.
    source = inspect.getsource(cache)
    assert source.count("@st.cache_data(") == source.count("max_entries=") == len(MAX_ENTRIES)
    assert "st.cache_resource" not in source


def test_the_example_stays_on_its_saved_prices_and_the_latest_prices_are_asked_for_once():
    # The limits change nothing a visitor sees: the example opens with no request at all, and
    # "Use the latest prices" still asks Yahoo (which fails here, so the saved data is shown).
    from test_app_smoke import NETWORK_CALLS, latest_prices, page_text

    at = run_app()
    assert NETWORK_CALLS == [] and "the example's saved prices" in page_text(at)
    at.run()
    assert NETWORK_CALLS == []

    latest_prices(at)
    asked = len(NETWORK_CALLS)
    assert asked > 0 and "Yahoo Finance was unavailable" in page_text(at)
    at.run()  # the failed download is kept for two minutes: a rerun does not ask again
    assert len(NETWORK_CALLS) == asked
