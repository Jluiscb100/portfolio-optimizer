"""Notices caused by typing in the asset box are also drawn in the sidebar, under the box,
for phone widths (review M1 of Part 7c): there the sidebar covers the page, so a notice only
in the main area is behind what the visitor is looking at. The stylesheet shows that copy
below 640 px and hides it above, so desktop is as before. A link's notices stay in the main
area only."""

from html import escape

from optimizer.data import DEFAULT_PRESET
from test_app_address import (
    LIMIT_TITLE,
    MANY,
    REFUSED_TITLE,
    open_at,
    yahoo_that_knows,
)
from test_app_phone_tables import rules as css_rules
from test_app_smoke import (
    STYLE_FILE,
    latest_prices,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)


def in_sidebar(at, title: str) -> list[str]:
    return [
        m.value for m in at.sidebar.markdown if "po-notice" in m.value and escape(title) in m.value
    ]


def in_main(at, title: str) -> list[str]:
    return [
        m.value for m in at.main.markdown if "po-notice" in m.value and escape(title) in m.value
    ]


def test_typed_assets_over_the_limit_are_said_in_the_sidebar_too():
    at = run_app()

    at.multiselect(key="assets").set_value(MANY[:31]).run()

    assert not at.exception
    assert len(in_main(at, LIMIT_TITLE)) == 1
    assert in_sidebar(at, LIMIT_TITLE) == in_main(at, LIMIT_TITLE)

    at.run()
    assert in_sidebar(at, LIMIT_TITLE) == []  # said once, like the main one


def test_typed_entries_that_are_not_tickers_are_said_in_the_sidebar_too():
    at = run_app()

    at.multiselect(key="assets").set_value(["AAPL", "a!b"]).run()

    assert len(in_main(at, REFUSED_TITLE)) == 1
    assert in_sidebar(at, REFUSED_TITLE) == in_main(at, REFUSED_TITLE)


def test_the_data_notes_of_a_typed_asset_are_said_in_the_sidebar_too():
    at = run_app()

    at.multiselect(key="assets").set_value(["ZZZZ"]).run()  # unknown to the tests' Yahoo

    main = [
        m.value for m in at.main.markdown if "po-notice" in m.value and "note" in m.value.lower()
    ]
    side = [m.value for m in at.sidebar.markdown if "po-notice" in m.value]
    assert main and side
    assert all(note in main for note in side)
    assert "ZZZZ" in "".join(side)


def test_the_note_of_a_ticker_taken_out_of_the_box_is_said_under_it_once(monkeypatch):
    # H07: the chip goes, and the note that says why is under the box on that run only.
    yahoo_that_knows(monkeypatch)
    at = run_app()

    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "ZZZZQQ"]).run()

    assert at.multiselect(key="assets").value == ["AAPL", "MSFT"]
    side = [m.value for m in at.sidebar.markdown if "po-notice" in m.value]
    assert "ZZZZQQ removed" in "".join(side)

    at.run()
    assert [m.value for m in at.sidebar.markdown if "po-notice" in m.value] == []


def test_a_ticker_taken_out_without_typing_is_said_under_the_box_too(monkeypatch):
    # "Use the latest prices" on a day one asset of the example has no prices: its chip goes,
    # and the panel says why, though nothing was typed.
    yahoo_that_knows(monkeypatch, known=[t for t in DEFAULT_PRESET if t != "XOM"])
    at = latest_prices(run_app())

    side = [m.value for m in at.sidebar.markdown if "po-notice" in m.value]
    assert "XOM removed" in "".join(side)
    assert "XOM" not in at.multiselect(key="assets").value


def test_a_links_notices_stay_in_the_main_area_only():
    at = open_at({"assets": " ".join(MANY)})

    assert len(in_main(at, LIMIT_TITLE)) == 1
    assert [m.value for m in at.sidebar.markdown if "po-notice" in m.value] == []


def test_the_example_has_no_notice_in_the_sidebar():
    at = run_app()

    assert [m.value for m in at.sidebar.markdown if "po-notice" in m.value] == []


def test_the_sidebar_copy_shows_on_phones_only():
    found = css_rules(STYLE_FILE.read_text(encoding="utf-8"))
    notes = [(body, narrow) for sel, body, narrow in found if sel == ".st-key-po-phone-notes"]
    assert "display: none" in notes[0][0] and not notes[0][1]  # hidden by default
    assert any("display: block" in body and narrow for body, narrow in notes)  # shown on phones


WRAPPER = '[data-testid="stLayoutWrapper"]:has(> .st-key-po-phone-notes)'


def test_on_desktop_the_hidden_copy_leaves_no_gap_under_the_box():
    # Streamlit wraps the keyed container in a layout wrapper, a flex item of the sidebar's
    # column: hidden inside, it still took the column's 16px gap (merge B review, M2). The
    # wrapper is hidden above 640 px and shown again below.
    wrapper = [
        (body, narrow)
        for sel, body, narrow in css_rules(STYLE_FILE.read_text(encoding="utf-8"))
        if sel == WRAPPER
    ]
    assert len(wrapper) == 2
    assert "display: none" in wrapper[0][0] and not wrapper[0][1]
    assert "display: flex" in wrapper[1][0] and wrapper[1][1]
