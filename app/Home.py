import sys
from datetime import date
from pathlib import Path

import streamlit as st

# Make the app's modules and the package importable on Streamlit Community Cloud without
# installing it. Checked first so reruns do not add the same paths again.
APP_DIR = Path(__file__).resolve().parent
for path in (str(APP_DIR), str(APP_DIR.parent / "src")):
    if path not in sys.path:
        sys.path.insert(0, path)

import cache  # noqa: E402
import labels  # noqa: E402
from components import (  # noqa: E402
    address,
    answer,
    page,
    selection,
    sidebar,
    tab_comparison,
    table,
    tabs,
)
from optimizer.estimators import (  # noqa: E402
    TRADING_DAYS,
    InputError,
    annualization_factor,
)

st.set_page_config(page_title="Portfolio Optimizer", layout="wide")
page.apply_styles()


def input_notices(box_notes, typed: bool) -> None:
    """What a link or the asset box held that could not be taken as given, said once. Asked
    after the results are drawn: a chosen volatility can only be judged against its range.
    What typing in the asset box caused is also drawn under the box (box_notes), for phone
    widths, where the sidebar covers the page; a link's notices are in the main area only."""
    unusable, left_out = address.dropped(), sidebar.assets_left_out()
    unchecked = sidebar.assets_unchecked()
    about_link = [labels.link_dropped(unusable)] if unusable else []
    about_link += [labels.link_assets_left_out(left_out)] if left_out else []
    about_link += [labels.link_assets_unchecked(unchecked)] if unchecked else []
    if about_link:
        page.notice(labels.LINK_NOTICE_TITLE, about_link)
    refused = sidebar.assets_refused()
    if refused:
        page.notice(labels.ASSETS_REFUSED_TITLE, labels.assets_refused(refused))
        if typed:
            with box_notes:
                page.notice(labels.ASSETS_REFUSED_TITLE, labels.assets_refused(refused))
    cut_by_link = sidebar.assets_cut_by_link()
    if cut_by_link:  # only the number: a link's words past the limit are never put on the page
        page.notice(
            labels.ASSETS_LIMIT_TITLE, labels.link_assets_limit(sidebar.MAX_ASSETS, cut_by_link)
        )
    cut = sidebar.assets_cut()
    if cut:
        limit = labels.assets_limit(sidebar.MAX_ASSETS, cut)
        page.notice(labels.ASSETS_LIMIT_TITLE, limit)
        if typed:
            with box_notes:
                page.notice(labels.ASSETS_LIMIT_TITLE, limit)


def no_answer_from_yahoo(data) -> bool:
    """Whether Yahoo Finance gave nothing for the selection as a whole, by the data layer's
    own signals: the saved data stood in for it (`source`), or there are no prices at all.
    Then an asset without prices may be a good one that Yahoo did not answer for, so nothing
    is treated as dropped for being unknown. A selection made only of mistyped or unsupported
    assets looks the same and is treated the same."""
    return data.source == "snapshot" or data.prices.empty


def dropped_for_good(data, staying: frozenset | set = frozenset()) -> list[str]:
    """The assets the data layer dropped that are not a passing failure: none when Yahoo gave
    no answer for the selection as a whole, else the dropped ones without those listed in
    `unanswered` (always empty after a partial answer: an asset with no prices was retried once
    by the data layer and is gone for good). Also without the `staying` ones: the
    drops for the period (`period_dependent`) that may fit another one."""
    if no_answer_from_yahoo(data):
        return []
    passing = set(data.unanswered) | set(staying)
    return [t for t in data.dropped if t not in passing]


def prices_chosen():
    """The prices of the assets and period the controls hold, asked before they are drawn;
    None when there is nothing to ask Yahoo (no assets, dates out of order, or the example on
    its saved prices). The same call as the results', so the second one is a cache hit."""
    tickers, start, end, years = sidebar.chosen()
    if not tickers or start >= end or sidebar.is_saved_example(tickers, years):
        return None
    return cache.prices(tuple(tickers), start, end)


def screen_link_assets(data) -> None:
    """When this run's assets were read from the address, the ones the data layer cannot use
    (unknown, no full history, any reason) are taken out of the selection and only counted.
    A link's words are not the visitor's, so they are never put on the page, as a tag in the
    asset box or in a note; the notes then come from the prices of the assets kept.

    When Yahoo gave no answer at all, nothing is taken out for good: every asset the saved
    data cannot confirm is held back from the page, counted and still unnamed, and the address
    keeps them. After a partial answer an asset with no prices is taken out like any other
    (the data layer retried it once)."""
    tickers = list(sidebar.chosen()[0])
    if no_answer_from_yahoo(data):
        sidebar.hold_back(list(data.prices.columns))
        return
    gone = dropped_for_good(data)
    if gone:
        sidebar.leave_out(gone)
    if data.unanswered:
        sidebar.hold_back([t for t in tickers if t not in data.unanswered])


def notes_about(data, tickers: list[str]) -> list:
    """The data layer's notes about these tickers, by the ticker each note is about
    (`Note.ticker`), never by its wording."""
    return [note for note in data.notes if note.ticker in tickers]


def in_box(tickers: list[str]) -> list[str]:
    """Those of these tickers that are in the asset box now."""
    return [t for t in tickers if t in sidebar.chosen()[0]]


def take_out_own_assets(data, typed: bool, added: list[str]) -> list:
    """The visitor's own assets that the data layer dropped for good (unknown, not quoted in US
    dollars, not a stock, ETF or crypto, no full history, too many gaps) are taken out of the
    asset box, and the notes that name them are returned, to be shown on this run, the one
    where their tags disappear (owner, 2 Dec, H07). An asset Yahoo did not answer for stays
    (`dropped_for_good`). Asked again without them until nothing more leaves the box: a
    smaller selection is lined up on its own calendar. Only assets in the box count, so the
    loop ends even if an answer names one that was not asked for.

    The drops that depend on the period (`PriceData.period_dependent`) stay in the box with
    their note, going back to the earlier period brings the asset back into use, unless they
    are among the tickers just typed on this run (`added`): typing another ticker does not
    take out one that stayed for that reason."""
    said = []
    while data is not None:
        staying = set(data.period_dependent) - (set(added) if typed else set())
        if not (gone := in_box(dropped_for_good(data, staying))):
            break
        said += notes_about(data, gone)
        sidebar.take_out(gone)
        data = prices_chosen()
    return said


def screen_assets(typed: bool, added: list[str]) -> list:
    """Before the controls are drawn, so the asset box opens without what was dropped for good:
    Streamlit allows no change to a widget's value once it is drawn in a run. A link's assets
    are left out unnamed; the visitor's own are taken out with the notes that name them, which
    are returned for this run."""
    by_link = sidebar.assets_by_link()  # asked on every run, so it is forgotten after this one
    data = prices_chosen()
    if data is None or not data.dropped:
        return []
    if by_link:
        screen_link_assets(data)
        return []
    return take_out_own_assets(data, typed, added)


def show_results(data_line_slot, box_slot: dict, typed: bool, added: list[str]) -> bool:
    """Draws the results, or says why there are none. Returns whether the tabs were drawn.
    The asset box's container goes into box_slot for the notices asked for afterwards."""
    taken_out = screen_assets(typed, added)  # the notes of the assets just taken out of the box
    choice = sidebar.data_controls(cache.risk_free())
    box_slot["notes"] = choice.box_notes

    def data_notes(notes, page_only=()) -> None:
        notes = taken_out + notes
        page.data_notes(notes + list(page_only))
        if typed:  # the notes about what was just typed are also drawn under the box
            with choice.box_notes:
                page.data_notes(notes)
        elif taken_out:  # a tag that left the box says why there, typed or not
            with choice.box_notes:
                page.data_notes(taken_out)

    dates_ok = choice.start < choice.end
    if choice.saved_example:
        data = cache.saved_example(choice.tickers, choice.years)
    elif choice.tickers and dates_ok:
        # An asset Yahoo did not answer for is named in the notes and stays in the box, the
        # address and the links: it is retried. What Yahoo dropped for good is out already.
        data = cache.prices(choice.tickers, choice.start, choice.end)
    else:
        data = None
    has_prices = data is not None and not data.prices.empty
    types = cache.types_key(data.asset_types) if has_prices else ()
    # The package's rule for the selection (365 for crypto only, else 252), for the caption;
    # the inputs below apply the same rule to the same types.
    periods = annualization_factor(dict(types)) if has_prices else TRADING_DAYS
    model = sidebar.model_controls(data.prices.shape[1] if has_prices else None, periods)

    if has_prices:
        where = "example" if choice.saved_example else data.source
        with data_line_slot:
            page.data_line(data.prices.shape[1], data.start, data.end, where)

    if not choice.tickers:
        page.no_assets(sidebar.back_to_example)
        return False
    if not dates_ok:
        page.notice("Check the dates", "The start date must be before the end date.")
        return False
    if not has_prices:
        page.nothing_usable(data.notes, data_notes)
        return False

    data_notes(data.notes, page.last_price_notes(data.end, date.today()))

    if not model.cap.feasible:
        page.notice(
            "The cap is too low for these assets",
            model.cap.message,
            detail="Raise the max weight per asset to see the five portfolios.",
        )
        return False

    key = (data.prices, choice.rf, model.max_weight, model.covariance, types)
    try:
        run, short_period, tail = cache.results(*key)
    except InputError as error:
        page.notice("These prices cannot be used yet", str(error))
        return False

    # Every "Learn more" link carries the selection as it stands in this run, so the one value
    # the results can still change, a chosen volatility outside its range, is settled first.
    tab_comparison.settle_target(*key)
    links = address.methodology_links()
    selected = selection.selected_methods()  # the ticked methods; the selector is drawn below
    sentence = cache.answer(*key, tuple(selected))
    answer.render(sentence, short_period)
    answer.start_here()
    # The table stays above the tabs: it is what the selector filters first, and both tabs
    # are read against it.
    table.render(run, tail, selection.render(links), links)
    heatmap = address.tab_link(labels.TAB_RISK, labels.HEATMAP_ANCHOR)
    tabs.render(tabs.View(*key, run, selected, links, heatmap, data.names))
    return True


# The frame is drawn before the results, so the short disclosure and the footer are on the page
# in every state, also when the results stop on an unexpected error (Streamlit then adds its
# own redacted error box at the end of the page). The data line is filled in above the
# disclosure once the prices are known.
#
# The selection also lives in the page address (components/address.py): it is read into the
# session before any widget is drawn, and written back after the last one.
#
# The footer's "methodology" link leads to the full disclosures, so it must reach them in every
# state. The footer is first drawn with the link to the public document, in a new browser tab:
# that is what stays when the tabs are not drawn in this run (no assets, the cap warning, wrong
# dates, prices that cannot be used, an unexpected error), where a link to the Methodology tab
# would reload a page without it. Once the tabs are drawn, the footer is drawn again in its
# place with the link that opens that tab in the same browser tab, on the selection on screen.
address.read()
typed_now = sidebar.assets_typed_now()
added_now = sidebar.assets_added_now()
page.header()
data_line_slot = st.container()
page.educational_line()
results_area = st.container()
footer_slot = st.empty()
with footer_slot:
    page.footer(None)
page.landing_script()
with results_area:
    notices_slot = st.container()  # above the results, filled in after them
    box_slot: dict = {}
    tabs_drawn = show_results(data_line_slot, box_slot, typed_now, added_now)
    with notices_slot:
        input_notices(box_slot["notes"], typed_now)
sidebar.remember_assets()
address.write()
if tabs_drawn:
    with footer_slot:
        page.footer(address.methodology_links().get(labels.FOOTER_SECTION))
