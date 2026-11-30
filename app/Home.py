import sys
from pathlib import Path

import streamlit as st

# Make the app's modules and the package importable on Streamlit Community Cloud without
# installing it. Checked first so reruns do not add the same paths again.
APP_DIR = Path(__file__).resolve().parent
for path in (str(APP_DIR), str(APP_DIR.parent / "src")):
    if path not in sys.path:
        sys.path.insert(0, path)

import cache  # noqa: E402
from components import answer, page, selection, sidebar, table  # noqa: E402
from optimizer.estimators import InputError  # noqa: E402

st.set_page_config(page_title="Portfolio Optimizer", layout="wide")
page.apply_styles()
page.header()


def show_results() -> None:
    choice = sidebar.data_controls(cache.risk_free())
    dates_ok = choice.start < choice.end
    if choice.saved_example:
        data = cache.saved_example(choice.tickers, choice.years)
    elif choice.tickers and dates_ok:
        data = cache.prices(choice.tickers, choice.start, choice.end)
    else:
        data = None
    has_prices = data is not None and not data.prices.empty
    model = sidebar.model_controls(data.prices.shape[1] if has_prices else None)

    # The data line, then the short disclosure, read before anything else in every state.
    if has_prices:
        where = "example" if choice.saved_example else data.source
        page.data_line(data.prices.shape[1], data.start, data.end, where)
    page.educational_line()

    if not choice.tickers:
        page.no_assets()
        return
    if not dates_ok:
        page.notice("Check the dates", "The start date must be before the end date.")
        return
    if not has_prices:
        page.nothing_usable(data.notes)
        return

    page.data_notes(data.notes)

    if not model.cap.feasible:
        page.notice(
            "The cap is too low for these assets",
            model.cap.message,
            detail="Raise the max weight per asset to see the five portfolios.",
        )
        return

    try:
        run, short_period, tail = cache.results(
            data.prices, choice.rf, model.max_weight, model.covariance
        )
    except InputError as error:
        page.notice("These prices cannot be used yet", str(error))
        return

    selected = selection.selected_methods()  # the ticked methods; the selector is drawn below
    sentence = cache.answer(
        data.prices, choice.rf, model.max_weight, model.covariance, tuple(selected)
    )
    answer.render(sentence, short_period)
    table.render(run, tail, selection.render())


show_results()
page.footer()
