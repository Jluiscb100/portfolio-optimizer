"""AppTest tests for the Returns tab (merge D), offline.

The tab's figures are read back from what the app sends to the browser (its summary table and
the growth chart as JSON) and compared with the package's own growth and drawdown, computed here
independently from the example's saved prices. Yahoo is replaced by a failing stub, or by the
fixed random walk of test_app_smoke.fake_yahoo.
"""

import json
import re
import sys
from html import escape, unescape
from pathlib import Path

import numpy as np
import pandas as pd

from optimizer.data import get_prices
from optimizer.estimators import annualization_factor, build_inputs
from optimizer.methods import METHODS
from optimizer.metrics import (
    NO_DRAWDOWN,
    Drawdown,
    growth_of_one,
    growth_per_year,
    max_drawdown,
    run_all,
)
from test_app_inputs import TABS
from test_app_links import heading_ids
from test_app_risk import fail_max_sharpe
from test_app_smoke import (
    METHOD_NAMES,
    example_prices,
    fake_yahoo,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)
from test_app_tabs import CONTRACT_COLORS, METHOD_HEADER, NO_RESULT, PALETTE, chart, numbers

KEYS = [m.key for m in METHODS]
GROWTH_ROW = "Growth per year (compound)"
GROWTH_HELP = (
    "How fast the money actually grew each year, known as the compound annual growth rate "
    "(CAGR). It is not the same as the average return: large swings pull it lower, even below "
    "zero, and small ones can leave it slightly higher."
)
ROWS = [
    "Ending value of 1 USD",
    GROWTH_ROW,
    "Maximum drawdown",
    "Recovery time of the deepest fall in trading days",
]
CRYPTO_RECOVERY = "Recovery time of the deepest fall in days with a price"
RETURNS_LINKS = {
    "growth-of-1-usd",
    "growth-per-year-compound",
    "returns-over-the-period",
    "maximum-drawdown",
    "recovery-time-of-the-deepest-fall",
}


def returns_tab(at):
    labels = [t.label for t in at.tabs]
    return at.tabs[labels.index("Returns")]


def returns_text(at) -> list[str]:
    return [m.value for m in returns_tab(at).markdown]


def returns_markup(at) -> str:
    return "\n".join(returns_text(at))


def summary(at) -> tuple[list[str], dict[str, list[str]]]:
    """(method names of the columns, {row label: [cell text, ...]}) of the summary table."""
    found = [v for v in returns_text(at) if "po-table--returns" in v]
    assert len(found) == 1
    markup = found[0]
    names = [unescape(name) for _, name in re.findall(METHOD_HEADER, markup)]
    rows = {}
    for name, cells in re.findall(
        r'<tr><th scope="row">.*?</a></span></span>(.*?)</th>(.*?)</tr>', markup
    ):
        label = unescape(re.sub(r"<[^>]+>", "", name))  # the recovery time's unit is a span
        found = re.findall(r"<td[^>]*>(?:<span>)?([^<]*)(?:</span>)?</td>", cells)
        rows[label] = [unescape(c) for c in found]
        assert len(rows[label]) == len(names)
    return names, rows


def lines(figure: dict) -> dict[str, dict]:
    return {t["meta"]["key"]: t for t in figure["data"] if t["meta"]["kind"] == "growth"}


def legend(at) -> list[str]:
    found = [v for v in returns_text(at) if 'class="po-legend"' in v]
    assert len(found) <= 1
    return re.findall(r"</span>([^<]+)</span>", found[0]) if found else []


def package(at, prices: pd.DataFrame | None = None, asset_types=None):
    """{method key: growth of 1 USD} for the selection on screen, from the package."""
    prices = example_prices() if prices is None else prices
    rf = at.slider(key="rf").value / 100
    cap = at.slider(key="max_weight").value / 100
    run = run_all(build_inputs(prices, rf, cap, asset_types=asset_types))
    return {r.key: growth_of_one(prices, r.weights) for r in run.results}


# Written here independently of the app.
def usd(value: float) -> str:
    return f"{round(value, 2) + 0.0:.2f} USD"


def rate(value: float) -> str:  # one decimal, like the other percent rows
    return f"{round(value * 100, 1) + 0.0:.1f}%"


def fall(depth: float) -> str:
    return f"{round(-depth * 100, 1) + 0.0:.1f}%"


def recovery(drawdown: Drawdown) -> str:
    if drawdown.depth == 0:
        return "No fall"
    if not drawdown.recovered:
        return "Not yet recovered"
    return str(drawdown.duration_days)


# The frame.


def test_the_returns_tab_sits_between_data_and_methodology():
    at = run_app()

    assert not at.exception
    assert [t.label for t in at.tabs] == TABS
    assert sys.modules["labels"].TAB_RETURNS == "Returns"
    assert sys.modules["components.tabs"].named("returns") == "Returns"


def test_the_returns_tab_opens_from_the_address():
    from streamlit.testing.v1 import AppTest

    from test_app_methodology import opening_index
    from test_app_smoke import HOME

    at = AppTest.from_file(str(HOME), default_timeout=60)
    at.query_params["tab"] = "returns"
    at.run()

    assert not at.exception
    assert opening_index(at) == TABS.index("Returns")
    assert dict(at.query_params) == {"tab": "returns"}


def test_the_tab_draws_no_heading_with_an_id_and_links_each_part():
    at = run_app()

    markup = returns_markup(at)
    assert [i for m in returns_text(at) for i in heading_ids(m)] == []
    found = re.findall(r'href="\?tab=methodology#([^"]+)"', markup)
    assert set(found) == RETURNS_LINKS
    assert len(found) == 6  # two headings and four rows
    ids = re.findall(r' id="([^"]+)"', "\n".join(m.value for m in at.main.markdown))
    assert len(ids) == len(set(ids))


def test_the_chart_says_in_sample_and_rebalanced_daily():
    at = run_app()
    labels = sys.modules["labels"]

    text = unescape(returns_markup(at))
    assert (
        "In-sample: each portfolio is measured on the same prices its weights came from. "
        "It is brought back to those weights every day, not bought once and left alone."
    ) in text
    assert "In-sample: this shows how the weights" not in text  # said once, above the chart
    assert "rebalanced daily to the same weights" in labels.GROWTH_ALT
    # Never the name of the other figure (owner's decision of 2 Dec), in any tab's own words
    # (the methodology names it once, to say this is not it).
    own = [m.value for t in at.tabs if t.label != "Methodology" for m in t.markdown]
    assert not any("drawdown duration" in v.lower() for v in own)
    words = [v for k, v in vars(labels).items() if k.isupper() and isinstance(v, str)]
    assert not any("drawdown duration" in w.lower() for w in words)


# The figures.


def test_the_lines_are_the_packages_growth_in_the_method_colors():
    at = run_app()
    growth = package(at)

    figure = chart(at, "growth")
    drawn = lines(figure)
    assert list(drawn) == KEYS
    for key, trace in drawn.items():
        assert np.allclose(numbers(trace["y"]), growth[key].to_numpy(), rtol=0, atol=1e-12)
        assert pd.DatetimeIndex(trace["x"]).equals(growth[key].index)
        assert trace["line"]["color"] == CONTRACT_COLORS[key]
        assert trace["customdata"] == [usd(v) for v in growth[key]]
    start = [t for t in figure["data"] if t["meta"]["kind"] == "start"]
    assert len(start) == 1 and start[0]["y"] == [1.0, 1.0]
    assert figure["layout"]["hovermode"] == "x unified"
    assert legend(at) == METHOD_NAMES
    assert set(re.findall(r"#[0-9A-Fa-f]{6}\b", json.dumps(figure))) <= PALETTE


def test_the_summary_is_the_packages_ending_value_and_deepest_fall():
    at = run_app()
    growth = package(at)

    names, rows = summary(at)
    assert names == METHOD_NAMES and list(rows) == ROWS
    for column, key in enumerate(KEYS):
        drawdown = max_drawdown(growth[key])
        assert rows[ROWS[0]][column] == usd(growth[key].iloc[-1])
        assert rows[ROWS[1]][column] == rate(growth_per_year(growth[key], 252))
        assert rows[ROWS[2]][column] == fall(drawdown.depth)
        assert rows[ROWS[2]][column].startswith("-")  # a fall
        assert rows[ROWS[3]][column] == recovery(drawdown)
    labels = sys.modules["labels"]
    assert labels.RECOVERY_NOTE["trading"] in unescape(returns_markup(at))


def test_the_growth_per_year_row_sits_under_the_ending_value_with_its_help_and_link():
    at = run_app()
    labels = sys.modules["labels"]
    markup = returns_markup(at)

    _, rows = summary(at)
    assert list(rows)[:2] == ["Ending value of 1 USD", GROWTH_ROW]
    assert labels.SUMMARY_ROWS["growth_per_year"].definition == GROWTH_HELP
    assert unescape(markup).count(GROWTH_HELP) >= 1
    row = markup[markup.index("About Growth per year") :]
    assert 'href="?tab=methodology#growth-per-year-compound"' in row.split("</tr>")[0]
    # The anchor is a heading of the methodology the tab draws.
    anchor = labels.methodology_anchor(labels.METHODOLOGY_SECTIONS["growth-per-year-compound"])
    assert anchor == "growth-per-year-compound"
    assert "### Growth per year (compound)" in (
        Path(__file__).resolve().parent.parent / "docs" / "methodology.md"
    ).read_text(encoding="utf-8")


def test_the_tab_annualizes_like_the_inputs_of_the_selection():
    # The growth per year uses the tab's own factor; it must be the one the package built the
    # inputs with, for stocks and for a crypto-only selection.
    prices = example_prices()
    for kind, periods in (("equity", 252), ("cryptocurrency", 365)):
        types = dict.fromkeys(prices.columns, kind)
        assert annualization_factor(types) == periods
        assert build_inputs(prices, 0.04, 0.5, asset_types=types).periods_per_year == periods


def test_the_recovery_time_always_carries_its_unit():
    # Browser review of merge D, L1: the unit is stated once, on a line under the row's name,
    # which sticks to the left edge when the table scrolls, and the cells hold the bare count.
    at = run_app()
    tab = sys.modules["components.tab_returns"]
    stamp = pd.Timestamp("2024-01-02")

    markup = returns_markup(at)
    assert markup.count('<span class="po-row-unit">in trading days</span></th>') == 1
    assert 'aria-label="About Recovery time of the deepest fall in trading days"' in markup
    assert ">Recovery time of the deepest fall <span" in markup  # the owner's name, exactly
    unrecovered = Drawdown(0.2, stamp, stamp, None, False, None, None)
    assert tab.recovery(unrecovered) == "Not yet recovered"
    assert tab.recovery(NO_DRAWDOWN) == "No fall"
    one = Drawdown(0.01, stamp, stamp, stamp, True, 1, 1)
    assert tab.recovery(one) == "1"
    many = Drawdown(0.3, stamp, stamp, stamp, True, 312, 450)
    assert tab.recovery(many) == "312"


# Ticked and failed methods.


def test_only_the_ticked_methods_are_shown():
    at = run_app()
    at.checkbox(key="pick-max_sharpe").uncheck().run()

    assert not at.exception
    names, _ = summary(at)
    assert "Maximum Sharpe" not in names and len(names) == 4
    assert "max_sharpe" not in lines(chart(at, "growth"))
    assert "Maximum Sharpe" not in legend(at)


def test_a_failed_method_has_dashes_and_no_line(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()

    assert not at.exception
    names, rows = summary(at)
    assert names == METHOD_NAMES
    for cells in rows.values():
        assert cells[2] == NO_RESULT[0]
        assert all(text != NO_RESULT[0] for text in cells[:2] + cells[3:])
    assert list(lines(chart(at, "growth"))) == [k for k in KEYS if k != "max_sharpe"]


def test_only_a_failed_method_selected_says_why(monkeypatch):
    fail_max_sharpe(monkeypatch)
    at = run_app()
    for key in [k for k in KEYS if k != "max_sharpe"]:
        at.checkbox(key=f"pick-{key}").uncheck().run()

    assert not at.exception
    assert chart(at, "growth") is None and legend(at) == []
    text = unescape(returns_markup(at))
    assert sys.modules["labels"].GROWTH_NONE in text
    assert "Test reason." in text
    _, rows = summary(at)
    assert all(cells == [NO_RESULT[0]] for cells in rows.values())


# Other selections.


def test_a_crypto_only_selection_counts_days_with_a_price(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["BTC-USD", "ETH-USD"]).run()

    assert not at.exception
    labels = sys.modules["labels"]
    _, rows = summary(at)
    assert list(rows) == ROWS[:3] + [CRYPTO_RECOVERY]
    assert all(c.isdigit() or c in ("Not yet recovered", "No fall") for c in rows[CRYPTO_RECOVERY])
    text = unescape(returns_markup(at))
    assert labels.RECOVERY_NOTE["crypto"] in text and "trading day" not in text


def test_a_mixed_selection_counts_trading_days(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["BTC-USD", "AAPL"]).run()

    assert not at.exception
    labels = sys.modules["labels"]
    text = unescape(returns_markup(at))
    assert labels.RECOVERY_NOTE["trading"] in text
    assert labels.RECOVERY_NOTE["crypto"] not in text
    _, rows = summary(at)
    assert list(rows) == ROWS


def test_one_asset_every_method_holds_it_whole(monkeypatch):
    fake_yahoo(monkeypatch)
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL"]).run()

    assert not at.exception
    sidebar = sys.modules["components.sidebar"]
    from datetime import date

    today = date.today()
    prices = get_prices(["AAPL"], sidebar.years_back(today, 5), today).prices
    whole = prices["AAPL"] / prices["AAPL"].iloc[0]
    # Maximum Sharpe may have no result (this random walk averages below the risk-free rate);
    # every method that has one holds the asset whole, so its line is the asset's own.
    drawn = lines(chart(at, "growth"))
    assert len(drawn) >= 4 and set(drawn) <= set(KEYS)
    for trace in drawn.values():
        assert np.allclose(numbers(trace["y"]), whole.to_numpy(), rtol=1e-12)
    _, rows = summary(at)
    for cells in rows.values():  # the same in every column with a result
        assert len({c for c in cells if c != NO_RESULT[0]}) == 1


def test_date_ticks_follow_the_length_of_the_period():
    """Under 2 years Plotly picks at most 4 labels; to 6 years one label each January; past 6
    years every other January (labels that fit side by side on a phone)."""
    from charts.returns import date_ticks

    def span(years: float) -> pd.DatetimeIndex:
        return pd.DatetimeIndex(
            [
                pd.Timestamp("2020-01-01"),
                pd.Timestamp("2020-01-01") + pd.Timedelta(days=round(years * 365.25)),
            ]
        )

    assert date_ticks(span(1.5)) == {"nticks": 4}
    year = {"tick0": "2000-01-01", "dtick": "M12", "tickformat": "%Y"}
    assert date_ticks(span(2.1)) == year
    assert date_ticks(span(5)) == year
    assert date_ticks(span(5.9)) == year
    assert date_ticks(span(6.1)) == {**year, "dtick": "M24"}


# The log scale (merge E).

LOG = "Log scale"


def value_axis(figure: dict) -> dict:
    return figure["layout"]["yaxis"]


def drawn_values(figure: dict) -> np.ndarray:
    return np.concatenate([numbers(t["y"]) for t in lines(figure).values()])


def test_the_log_scale_is_off_by_default_and_the_linear_axis_is_unchanged():
    at = run_app()

    box = at.checkbox(key="growth-log")
    assert box.label == LOG and box.value is False
    axis = value_axis(chart(at, "growth"))
    assert "type" not in axis or axis["type"] == "linear"
    assert axis["tickformat"] == ".2f" and axis["nticks"] == 6
    values = drawn_values(chart(at, "growth"))
    low, high = axis["range"]
    assert low < min(values.min(), 1.0) and high > max(values.max(), 1.0)
    markup = returns_markup(at)
    assert 'aria-label="About Log scale"' in markup
    assert escape(sys.modules["labels"].GROWTH_LOG_HELP) in markup


def test_ticking_log_scale_changes_the_chart_and_the_address():
    at = run_app()
    linear = chart(at, "growth")
    at.checkbox(key="growth-log").check().run()

    assert not at.exception
    assert dict(at.query_params) == {"scale": "log"}
    figure = chart(at, "growth")
    axis = value_axis(figure)
    assert axis["type"] == "log"
    values = drawn_values(figure)
    low, high = axis["range"]  # powers of ten
    assert 10**low < min(values.min(), 1.0) and 10**high > max(values.max(), 1.0)
    assert all(10**low <= v <= 10**high for v in axis["tickvals"])
    assert 3 <= len(axis["tickvals"]) <= 6 and 1.0 in axis["tickvals"]
    assert axis["ticktext"][axis["tickvals"].index(1.0)] == "1.00"
    start = [t for t in figure["data"] if t["meta"]["kind"] == "start"]
    assert len(start) == 1 and start[0]["y"] == [1.0, 1.0]
    # The lines and the hover are the same on both scales.
    for key, trace in lines(figure).items():
        before = lines(linear)[key]
        assert trace["customdata"] == before["customdata"]
        assert trace["hovertemplate"] == before["hovertemplate"]
        assert np.array_equal(numbers(trace["y"]), numbers(before["y"]))
    assert figure["layout"]["hovermode"] == "x unified"

    at.checkbox(key="growth-log").uncheck().run()
    assert dict(at.query_params) == {}
    assert value_axis(chart(at, "growth")).get("type", "linear") == "linear"


def test_scale_log_in_the_address_ticks_the_box_and_is_carried_in_the_links():
    from test_app_address import notices, open_at

    at = open_at({"scale": "log", "tab": "returns"})

    assert not at.exception
    assert at.checkbox(key="growth-log").value is True
    assert value_axis(chart(at, "growth"))["type"] == "log"
    assert dict(at.query_params) == {"scale": "log", "tab": "returns"}
    assert notices(at, "A note on this link") == []
    links = re.findall(r'href="(\?[^"#]*)', returns_markup(at))
    assert links and all("scale=log" in link for link in links)


def test_an_unusable_scale_is_linear_with_the_notice():
    from test_app_address import link_sentence, notices, open_at

    for raw in ["LOG", "linear", "1", "", "log "]:
        at = open_at({"scale": raw})
        assert not at.exception
        assert at.checkbox(key="growth-log").value is False
        shown = notices(at, "A note on this link")
        assert len(shown) == 1
        assert escape(link_sentence("the scale of the growth chart")) in shown[0]
        assert dict(at.query_params) == {}


def test_the_log_scale_survives_a_state_without_results():
    at = run_app()
    at.checkbox(key="growth-log").check().run()
    at.multiselect(key="assets").set_value([]).run()  # no results: the tabs are not drawn

    assert not at.exception and dict(at.query_params).get("scale") == "log"
    at.multiselect(key="assets").set_value(["AAPL", "MSFT"]).run()
    assert at.checkbox(key="growth-log").value is True


def test_log_ticks_are_few_inside_the_range_and_read_as_usd():
    from charts.returns import log_range, log_ticks

    cases = [
        [0.4, 1.0, 3.0],  # a fall and a rise
        [1.0, 18.0],  # the thirty-asset decade
        [0.9, 1.0, 1.15],  # a narrow range: Plotly picks
        [0.002, 1.0],  # a near-total loss
        [1.0, 1e9],  # many powers of ten
    ]
    for values in cases:
        low, high = log_range(pd.DataFrame({"a": values}))
        assert 10**low < min(values) and 10**high > max(values)
        ticks = log_ticks(low, high)
        if "tickvals" not in ticks:
            assert ticks == {"tickformat": ".2f", "nticks": 7}
            continue
        shown = ticks["tickvals"]
        assert 3 <= len(shown) <= 7
        assert all(low <= np.log10(v) <= high for v in shown)
        assert all(text and "e" not in text for text in ticks["ticktext"])
    assert log_ticks(*log_range(pd.DataFrame({"a": [1.0, 18.0]})))["ticktext"] == [
        "1.00",
        "2.00",
        "5.00",
        "10.00",
        "20.00",  # 18 with its margin reaches past 20
    ]


def test_log_ticks_label_the_top_of_the_range():
    from charts.returns import log_range, log_ticks

    low, high = log_range(pd.DataFrame({"a": [0.95, 2.78]}))  # two crypto assets over 3 years
    shown = log_ticks(low, high)["tickvals"]
    top_fifth = high - (high - low) / 5
    assert np.log10(max(shown)) >= top_fifth and len(shown) <= 7


def test_not_yet_recovered_is_one_narrow_span_in_every_column():
    run_app()
    tab = sys.modules["components.tab_returns"]
    assert tab.cell("Not yet recovered", True) == (
        '<td class="po-table__words"><span>Not yet recovered</span></td>'
    )
    assert tab.cell("117") == "<td>117</td>"
    css = (sys.modules["components.page"].STYLE).read_text(encoding="utf-8")
    assert ".po-table--returns td.po-table__words span {" in css


def test_the_first_column_is_wide_enough_for_the_long_row_names():
    # N15, T13: "Ending value of 1 USD", "Growth per year (compound)" and "Maximum drawdown"
    # take one line at 1280 px (measured in the browser: 16rem leaves the longest, the growth
    # row, 45 px high); the pin is the stylesheet's minimum width.
    run_app()
    css = (sys.modules["components.page"].STYLE).read_text(encoding="utf-8")
    desktop = css[css.index("@media (min-width: 641px) {\n  .po-table--returns tbody th {") :]
    assert "min-width: 16rem;" in desktop[: desktop.index("}")]
