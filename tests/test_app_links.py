"""The links to the Methodology tab and the page's one script (task 3c), offline.

Every "Learn more" link and the footer's "methodology" link are built from the selection on
screen (app/components/address.py, `methodology_links`) and open in the same browser tab.
Following one reloads the page, which starts a new session: here, a new AppTest opened on the
link's address. The script (app/assets/anchor.js) cannot run in AppTest; what is held here is
that the page carries it exactly once, as the file is, and what the file may contain.
"""

import re
import sys
from datetime import timedelta
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pytest
import streamlit
from streamlit.testing.v1 import AppTest

import optimizer.frontier
import optimizer.metrics
from optimizer.data import DEFAULT_PRESET
from optimizer.methods import OptimizationError
from test_app_address import (
    HELD,
    LINK_TITLE,
    OFF,
    click_tab,
    controls,
    input_notices,
    layers,
    notices,
    open_at,
    target,
)
from test_app_methodology import every_key, opening_index
from test_app_smoke import (
    HOME,
    SAVED,
    exact_dates,
    footer,
    method_columns,
    methodology_on_github,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    page_text,
    run_app,
    ticked,
)
from test_app_tabs import TARGETS, cards, tick

ASSETS = HOME.parent / "assets"
SCRIPT_FILE = ASSETS / "anchor.js"
THREE = ["AAPL", "MSFT", "KO"]


# Reading the links off the page.


def learn_more_tags(at: AppTest) -> list[str]:
    """Every "Learn more" link on the page, as its whole opening tag."""
    return re.findall(r'<a class="po-learn"[^>]*>(?=Learn more</a>)', page_text(at))


def href(tag: str) -> str:
    return unescape(re.search(r'href="([^"]*)"', tag).group(1))


def footer_tag(at: AppTest) -> str:
    found = re.findall(r"<a [^>]*>(?=methodology</a>)", footer(at))
    assert len(found) == 1
    return found[0]


def parts(address: str) -> tuple[dict[str, str], str]:
    """An address as its parameters and its fragment."""
    split = urlsplit(address)
    assert address.startswith("?") and not split.netloc and not split.path  # this page
    return dict(parse_qsl(split.query, keep_blank_values=True, strict_parsing=True)), split.fragment


def anchors() -> dict[str, str]:
    """The heading each link must land on, by its owner ("metric sharpe", "footer"...)."""
    labels = sys.modules["labels"]
    return {
        owner: labels.methodology_anchor(labels.METHODOLOGY_SECTIONS[key])
        for owner, key in every_key().items()
    }


def check_links(at: AppTest) -> dict[str, str]:
    """Every link on a page with results opens in the same browser tab on the selection the
    address holds, with the Methodology tab open, at its own heading. Returns the parameters."""
    expected = dict(at.query_params) | {"tab": "methodology"}
    wanted = anchors()
    assert len(at.tabs) > 0
    params, fragment = parts(href(footer_tag(at)))
    assert footer_tag(at).endswith(' target="_self">') and "rel=" not in footer_tag(at)
    assert (params, fragment) == (expected, wanted["footer"])

    tags = learn_more_tags(at)
    assert page_text(at).count("Learn more") == len(tags)
    found = sorted(parts(href(tag))[1] for tag in tags)
    # Effective N and Largest weight have a bubble in the comparison table and another in the
    # Risk tab's concentration block, with the same link; the Data tab's statistics block has
    # seven with one link, its heading's and its six columns'. The Inputs tab's two headings
    # link where the Data tab's series heading does; the Returns tab's chart heading and its
    # ending-value row share one.
    assert sorted(set(found)) == sorted({a for owner, a in wanted.items() if owner != "footer"})
    # The Risk tab adds a note with the risk-contribution link when a share is below zero (with
    # no cap, a method can hold a little of an asset that moved against the others).
    hedge = sys.modules["labels"].CONTRIBUTION_HEDGE in page_text(at)
    assert sorted(a for a in set(found) if found.count(a) > 1) == sorted(
        [
            "effective-n",
            "growth-of-1-usd",
            "largest-weight",
            "returns-and-inputs",
            "statistics-for-each-asset",
        ]
        + ["risk-contribution"] * hedge
    )
    # metrics, methods, layers, the highlight note, the Risk tab's three headings and three
    # rows, the Data tab's two headings and six columns, the Inputs tab's two headings, the
    # Returns tab's two headings and four rows (merge H, T13: growth per year)
    assert len(tags) == 7 + 5 + 4 + 1 + 3 + 3 + 2 + 6 + 2 + 6 + hedge
    for tag in tags:
        assert tag.endswith(' target="_self">') and "rel=" not in tag and "_blank" not in tag
        assert parts(href(tag))[0] == expected, tag
    return params


# The default view: the plain address of the tab.


def test_on_the_example_every_link_is_the_tab_and_the_anchor_alone():
    at = run_app()

    assert check_links(at) == {"tab": "methodology"}
    assert {href(tag) for tag in learn_more_tags(at)} == {
        f"?tab=methodology#{anchor}" for owner, anchor in anchors().items() if owner != "footer"
    }
    assert footer_tag(at) == '<a href="?tab=methodology#limitations" target="_self">'
    labels = sys.modules["labels"]
    assert href(footer_tag(at)) == f"{labels.METHODOLOGY_URL}#limitations"
    # The link of each bubble is its own section's.
    sharpe = next(m.value for m in at.markdown if 'id="po-def-sharpe"' in m.value)
    tip = sharpe[sharpe.index('id="po-def-sharpe"') :]
    assert '<a class="po-learn" href="?tab=methodology#sharpe" target="_self">' in tip[:400]


# After a change to each control, in the run of that change.


def test_every_link_carries_the_selection_after_each_change():
    at = run_app()

    at.multiselect(key="assets").set_value(THREE).run()
    assert check_links(at) == {"assets": "AAPL MSFT KO", "tab": "methodology"}
    assert "?assets=AAPL+MSFT+KO&amp;tab=methodology#limitations" in footer(at)  # as written

    at.button_group[0].set_value("3 years").run()
    assert check_links(at)["period"] == "3y"
    at.slider(key="rf").set_value(2.35).run()
    assert check_links(at)["rf"] == "2.35"
    at.slider(key="max_weight").set_value(45).run()
    assert check_links(at)["cap"] == "45"
    at.checkbox(key="pick-risk_parity").uncheck().run()
    assert check_links(at)["methods"] == "equal_weight min_variance max_sharpe inverse_volatility"
    at.radio(key="covariance").set_value("ledoit_wolf").run()
    assert check_links(at)["cov"] == "ledoit_wolf"
    tick(at, "cloud")
    assert check_links(at)["cloud"] == "1"
    tick(at, "line")
    assert check_links(at)["line"] == "1"
    tick(at, "single")
    assert check_links(at)["single"] == "1"
    tick(at, "target")
    assert check_links(at)["target"] == "auto"
    slider = at.slider(key="target")
    chosen = round(slider.max - 1.0, 1)
    slider.set_value(chosen).run()
    assert check_links(at)["target"] == f"{chosen:.1f}"
    click_tab(at, "Weights")  # the open tab is not carried: a link opens Methodology
    assert dict(at.query_params)["tab"] == "weights"
    assert list(check_links(at)) == [
        "assets",
        "period",
        "rf",
        "cap",
        "methods",
        "cov",
        "cloud",
        "line",
        "single",
        "target",
        "tab",
    ]
    assert not at.exception

    at.multiselect(key="assets").set_value(list(DEFAULT_PRESET)).run()  # back to a default
    assert "assets" not in check_links(at)


def test_exact_dates_are_carried_with_both_days():
    at = exact_dates(run_app(), 500)

    params = check_links(at)
    assert params == {
        "period": "dates",
        "from": str(SAVED - timedelta(days=500)),
        "to": str(SAVED),
        "tab": "methodology",
    }


def test_parameters_the_app_does_not_own_are_not_put_in_a_link():
    at = open_at({"utm_source": "newsletter", "rf": "2.5"})

    assert dict(at.query_params) == {"utm_source": "newsletter", "rf": "2.5"}
    assert parts(href(footer_tag(at)))[0] == {"rf": "2.5", "tab": "methodology"}
    assert {parts(href(tag))[0]["rf"] for tag in learn_more_tags(at)} == {"2.5"}
    assert "newsletter" not in "".join(learn_more_tags(at))


# A value the results change in the same run.


def test_a_target_that_left_its_range_is_already_auto_in_every_link_of_that_run():
    at = tick(run_app(), "target")
    at.slider(key="max_weight").set_value(100).run()  # a longer line
    top = at.slider(key="target").max
    at.slider(key="target").set_value(top).run()
    assert check_links(at)["target"] == f"{top:.1f}"

    at.slider(key="max_weight").set_value(12).run()  # a shorter line: that target is gone

    assert at.slider(key="target").max < top
    params = check_links(at)  # the links above the tabs too, drawn before the slider
    assert params == {"cap": "12", "target": "auto", "tab": "methodology"}

    landed = open_at(params)
    assert input_notices(landed) == [] and target(landed) == target(at)


def test_a_link_with_a_target_outside_the_range_gives_links_that_say_auto():
    at = open_at({"target": "99"})

    assert len(notices(at, LINK_TITLE)) == 1  # said once, on the page the link opened
    assert check_links(at) == {"target": "auto", "tab": "methodology"}


# Following a link: a new session on the link's address.


def follow(at: AppTest, anchor: str) -> AppTest:
    """Open the "Learn more" link that lands on this anchor, or the footer's link."""
    found = [href(tag) for tag in [*learn_more_tags(at), footer_tag(at)]]
    address = next(a for a in found if parts(a)[1] == anchor)
    return open_at(parts(address)[0])


@pytest.mark.parametrize("anchor", ["sharpe", "limitations"], ids=["learn more", "footer"])
def test_a_session_opened_on_a_link_shows_the_same_selection_with_methodology_open(anchor):
    at = run_app()
    at.multiselect(key="assets").set_value(["AAPL", "MSFT", "KO", "JPM", "XOM"]).run()
    at.button_group[0].set_value("3 years").run()
    at.slider(key="rf").set_value(2.35).run()
    at.slider(key="max_weight").set_value(45).run()
    at.checkbox(key="pick-risk_parity").uncheck().run()
    at.radio(key="covariance").set_value("ledoit_wolf").run()
    tick(at, "cloud", "line", "target")
    slider = at.slider(key="target")
    chosen = round(slider.max - 1.0, 1)
    slider.set_value(chosen).run()
    mine = dict(at.query_params)

    landed = follow(at, anchor)

    assert not landed.exception and not landed.warning and input_notices(landed) == []
    assert controls(landed) == controls(at)
    assert (
        layers(landed)
        == layers(at)
        == OFF
        | {
            "cloud": (True, False),
            "line": HELD,
            "target": (True, False),
        }
    )
    assert target(landed) == target(at) == chosen
    assert ticked(landed) == ticked(at) and "risk_parity" not in ticked(landed)
    assert cards(landed) == cards(at) and len(method_columns(landed)) == 4
    assert opening_index(landed) == 6 and opening_index(at) == 0
    assert f'data-anchor="{anchor}"' in page_text(landed)
    assert dict(landed.query_params) == mine | {"tab": "methodology"}
    # And from there the links still carry it.
    assert check_links(landed) == mine | {"tab": "methodology"}


# Every heading Streamlit draws from markdown gets an id: its `data-anchor`, or else one made
# from its text (also with anchor=False, which only hides the link icon). A heading elsewhere
# with the id of a Methodology heading comes first in the page, so a link to that section lands
# on it, hidden in its own tab, and not on the Methodology heading (merge B review, B1).
HEADING_TAG = re.compile(r"<h([1-6])\b([^>]*)>(.*?)</h\1>", re.S)
HEADING_LINE = re.compile(r"^#{1,6} +(.+)$", re.M)


def heading_ids(markup: str) -> list[str]:
    """The id Streamlit gives each heading in this markdown."""
    slug = sys.modules["labels"].methodology_anchor
    ids = [slug(text) for text in HEADING_LINE.findall(markup)]
    for _, attrs, inner in HEADING_TAG.findall(markup):
        given = re.search(r'data-anchor="([^"]+)"', attrs)
        ids.append(given.group(1) if given else slug(unescape(re.sub(r"<[^>]+>", "", inner))))
    return ids


def test_no_heading_outside_the_methodology_tab_takes_the_id_of_a_methodology_heading():
    at = run_app()
    tabs = {t.label: t for t in at.tabs}

    ours = [i for m in tabs["Methodology"].markdown for i in heading_ids(m.value)]
    assert "concentration" in ours and len(ours) == len(set(ours))
    everywhere = [i for m in at.main.markdown for i in heading_ids(m.value)]
    assert [i for i in ours if everywhere.count(i) != 1] == []
    # The other tabs draw no heading at all, so none can ever take one of these ids.
    for label in ["Comparison", "Weights", "Risk", "Inputs", "Data", "Returns"]:
        tab = tabs[label]
        assert [i for m in tab.markdown for i in heading_ids(m.value)] == [], label
        assert not (tab.title or tab.header or tab.subheader), label


def test_use_the_latest_prices_is_the_one_thing_a_link_does_not_carry():
    at = run_app()
    at.button(key="latest_button").click().run()
    assert at.session_state["latest"] is True
    assert check_links(at) == {"tab": "methodology"}

    landed = follow(at, "limitations")

    assert "latest" not in landed.session_state
    assert "the example's saved prices" in page_text(landed)


# The states without results: no tabs are drawn, so the footer's link cannot open the
# Methodology tab. It opens the public document instead, in a new browser tab, so the full
# disclosures can be reached from every state (reviews I1 and B6).


def public_document() -> str:
    return f'<a href="{methodology_on_github()}" target="_blank" rel="noopener">'


def too_low_a_cap(at):
    return at.slider(key="max_weight").set_value(5).run()


def no_assets(at):
    return at.multiselect(key="assets").set_value([]).run()


def wrong_dates(at):
    return exact_dates(at, 0)


def too_few_prices(at):
    return exact_dates(at, 30)


def unusable(at):
    return at.multiselect(key="assets").set_value(["NOTATICKER"]).run()


def not_tickers(at):
    return at.multiselect(key="assets").set_value(['x&y"<b>', "call:now!"]).run()


WITHOUT_TABS = {
    "cap warning": (too_low_a_cap, {"cap": "5"}),
    "empty selection": (no_assets, {"assets": ""}),
    "wrong dates": (wrong_dates, {"period": "dates", "from": str(SAVED), "to": str(SAVED)}),
    "input error": (
        too_few_prices,
        {"period": "dates", "from": str(SAVED - timedelta(days=30)), "to": str(SAVED)},
    ),
    "unusable": (unusable, {"assets": "NOTATICKER"}),
    "not tickers": (not_tickers, {"assets": ""}),
}


@pytest.mark.parametrize("name", list(WITHOUT_TABS))
def test_without_the_tabs_the_footer_link_opens_the_public_document_in_a_new_tab(name):
    state, written = WITHOUT_TABS[name]
    at = tick(run_app(), "cloud", "target")
    at.slider(key="target").set_value(TARGETS.two[0]).run()  # from the package's range
    mine = {"cloud": "1", "target": f"{TARGETS.two[0]:.1f}"}
    assert check_links(at) == mine | {"tab": "methodology"}  # with the tabs: this browser tab

    at = state(at)

    assert not at.exception and len(at.tabs) == 0 and method_columns(at) == []
    assert footer_tag(at) == public_document()
    # and the owner's site and the repository
    assert footer(at).count("<a ") == 3 and "_self" not in footer(at)
    assert "tab=methodology" not in page_text(at) and learn_more_tags(at) == []
    assert dict(at.query_params) == written | mine  # the selection stays in the address

    # The same state opened by its address, as a shared link or a reload gives it. Dates out
    # of order are the exception: a link's are not taken, so that page has results.
    landed = open_at(dict(at.query_params))
    assert not landed.exception
    if name == "wrong dates":
        assert len(notices(landed, LINK_TITLE)) == 1 and len(landed.tabs) > 0
        return
    assert len(landed.tabs) == 0 and footer_tag(landed) == public_document()


@pytest.mark.parametrize("name", list(WITHOUT_TABS))
def test_the_footer_link_opens_the_tab_again_once_the_tabs_are_back(name):
    state, _ = WITHOUT_TABS[name]
    at = state(run_app())
    assert len(at.tabs) == 0 and footer_tag(at) == public_document()

    at.multiselect(key="assets").set_value(THREE).run()
    at.button_group[0].set_value("3 years").run()
    at.slider(key="max_weight").set_value(40).run()

    assert not at.exception and len(at.tabs) > 0
    params = check_links(at)
    assert params == {"assets": "AAPL MSFT KO", "period": "3y", "cap": "40", "tab": "methodology"}


def test_an_address_with_the_methodology_tab_on_a_state_without_tabs_opens_the_document():
    # What the footer's link used to be in these states: it reloaded a page with no tabs.
    at = open_at({"cap": "5", "tab": "methodology"})
    assert len(at.tabs) == 0 and footer_tag(at) == public_document()

    at.slider(key="max_weight").set_value(30).run()

    assert opening_index(at) == 6 and len(method_columns(at)) == 5
    assert check_links(at) == {"cap": "30", "tab": "methodology"}


def test_after_an_unexpected_error_the_footer_link_opens_the_public_document(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("an unexpected failure")

    monkeypatch.setattr(optimizer.metrics, "historical_var_cvar", broken)
    at = open_at({"rf": "2.5"})

    assert len(at.exception) == 1 and len(at.tabs) == 0
    # The run stopped before the tabs: the full disclosures are still one click away.
    assert footer_tag(at) == public_document()
    assert learn_more_tags(at) == []


def test_the_footer_goes_by_whether_the_tabs_were_drawn_not_by_what_they_show(monkeypatch):
    # A chart that cannot be drawn is not a state without tabs: the Methodology tab is there,
    # so the link opens it in this browser tab.
    def fail(inputs, run, n_points=11):
        raise OptimizationError("Plain reason.")

    monkeypatch.setattr(optimizer.frontier, "efficient_frontier", fail)
    at = open_at({"rf": "2.5"})

    assert not at.exception and len(at.tabs) > 0
    assert "The chart could not be drawn" in page_text(at)
    assert footer_tag(at) == '<a href="?rf=2.5&amp;tab=methodology#limitations" target="_self">'


# The switch.


def test_with_the_links_off_the_footer_opens_the_document_on_github_in_a_new_tab():
    at = run_app()
    sys.modules["labels"].METHODOLOGY_URL = None

    at.slider(key="rf").set_value(2.0).run()

    assert not at.exception
    assert learn_more_tags(at) == [] and "Learn more" not in page_text(at)
    assert footer_tag(at) == public_document()
    assert sys.modules["components.address"].methodology_links({}) == {}


def test_the_link_builder_gives_one_address_per_section():
    run_app()
    address, labels = sys.modules["components.address"], sys.modules["labels"]

    example = address.methodology_links({})
    assert set(example) == set(labels.METHODOLOGY_SECTIONS)
    assert example["sharpe"] == "?tab=methodology#sharpe"
    assert example["var"] == "?tab=methodology#1-day-var-95"
    found = address.methodology_links(
        {"assets": ["BRK-B", "^GSPC", "A&B"], "rf": 2.5, "tab": "Weights"}
    )
    assert found["limitations"] == "?assets=BRK-B+%5EGSPC+A%26B&rf=2.5&tab=methodology#limitations"
    params, fragment = parts(found["limitations"])
    assert params == {"assets": "BRK-B ^GSPC A&B", "rf": "2.5", "tab": "methodology"}
    # Read back, only what looks like a ticker is taken (the builder itself is given the
    # selection on screen, which never holds anything else).
    assert address.parse(params)[0]["assets"] == ["BRK-B", "^GSPC"]


def test_an_address_is_escaped_where_it_is_written_into_a_link():
    # Review G2. Today nothing a visitor controls reaches a link unencoded (the builder
    # percent-encodes the query); the escaping is the second lock, and this holds it.
    at = run_app()
    page, address = sys.modules["components.page"], sys.modules["components.address"]
    hostile = "?x=\"><b onmouseover=alert(1)>&y='#z"

    written = page.learn_more(hostile)
    assert written == (
        ' <a class="po-learn" href="?x=&quot;&gt;&lt;b onmouseover=alert(1)&gt;&amp;y=&#x27;#z"'
        ' target="_self">Learn more</a>'
    )
    assert written.count("<") == 2 and written.count('"') == 6  # one tag, three attributes
    assert page.learn_more(None) == "" and page.learn_more("") == ""

    # On the page: every link the app draws from an address, the footer's too.
    sections = sys.modules["labels"].METHODOLOGY_SECTIONS
    address.methodology_links = lambda *given: dict.fromkeys(sections, hostile)
    at.run()

    assert not at.exception
    tags = [*learn_more_tags(at), footer_tag(at)]
    # The Data tab's eight, the Inputs tab's two, the Returns tab's six, the footer.
    assert len(tags) == 7 + 5 + 4 + 1 + 3 + 3 + 2 + 6 + 2 + 6 + 1  # Returns: four rows (T13)
    for tag in tags:
        assert 'href="?x=&quot;&gt;&lt;b onmouseover=alert(1)&gt;&amp;y=&#x27;#z"' in tag
        assert href(tag) == hostile
    assert "<b onmouseover" not in page_text(at)


# The page's one script.

FORBIDDEN = ["fetch", "XMLHttpRequest", "localStorage", "cookie", "import"]


def script_elements(at: AppTest) -> list:
    return [e for e in at.get("html") if e.proto.unsafe_allow_javascript]


def check_script(at: AppTest) -> None:
    """One element that may run a script, holding the file as it is and nothing else; no
    other script anywhere on the page; in a container of its own, the last of the page."""
    source = SCRIPT_FILE.read_text(encoding="utf-8")
    found = script_elements(at)
    assert len(found) == 1
    assert found[0].proto.body == f"<script>{source}</script>"
    others = [e.proto.body for e in at.get("html") if not e.proto.unsafe_allow_javascript]
    sent = "\n".join([*others, page_text(at), *(m.value for m in at.sidebar.markdown)])
    assert "<script" not in sent.lower() and "javascript:" not in sent.lower()
    # The end of the page; only Streamlit's own error box, when there is one, comes after it.
    page = [n for n in at.main.children.values() if type(n).__name__ != "Exception"]
    last = page[-1]
    assert type(last).__name__ == "Block" and last.proto.id.endswith("-po-script")
    assert [e.proto.body for e in last.get("html")] == [found[0].proto.body]
    assert len(last.children) == 1  # nothing else in it: the stylesheet hides it whole


@pytest.mark.parametrize(
    "state",
    [lambda at: at, too_low_a_cap, no_assets, wrong_dates, too_few_prices, unusable],
    ids=["results", "cap warning", "empty selection", "wrong dates", "input error", "unusable"],
)
def test_the_script_is_on_the_page_exactly_once_in_every_state(state):
    at = state(run_app())

    assert not at.exception
    check_script(at)
    at.run()  # and a rerun does not add another
    check_script(at)


def test_the_script_is_on_a_page_opened_by_a_link():
    step = f"{TARGETS.two[0]:.1f}"  # a step of the example's slider, from the package's range
    check_script(open_at({"tab": "methodology", "rf": "2.5", "target": step}))


def test_the_script_is_on_the_page_after_an_unexpected_error(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("an unexpected failure")

    monkeypatch.setattr(optimizer.metrics, "historical_var_cvar", broken)
    at = run_app()

    assert len(at.exception) == 1
    check_script(at)


def test_nothing_from_the_address_reaches_the_script():
    hostile = "</script><script>alert(1)</script>"
    at = open_at({"assets": hostile, "tab": hostile, "target": hostile, "x": hostile})

    assert not at.exception
    check_script(at)  # the file, byte for byte


def test_the_script_takes_no_room():
    at = run_app()

    css = sys.modules["components.page"].stylesheet()
    plain = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules = dict(re.findall(r"([^{}]+)\{([^{}]*)\}", plain))
    hidden = {s.strip(): body.split() for s, body in rules.items() if "po-script" in s}
    assert hidden == {".st-key-po-script": ["display:", "none;"]}
    # The footer is still the last thing a reader sees.
    assert "po-footer" in at.main.markdown[-1].value


def test_the_script_file_reads_and_sends_nothing():
    source = SCRIPT_FILE.read_text(encoding="utf-8")

    for word in FORBIDDEN:
        assert word.lower() not in source.lower(), word
    for word in ["sessionStorage", "indexedDB", "WebSocket", "sendBeacon", "postMessage", "eval("]:
        assert word.lower() not in source.lower(), word
    for word in ["http:", "https:", "src=", "innerHTML", "createElement", "document.write"]:
        assert word not in source, word
    # Nothing a sanitizer or the browser could read as markup, and no way out of its element.
    assert "<" not in source
    # It says what it is in its first comment.
    first = source[: source.index("if (window.poAnchor)")]
    assert "The only script this app adds to the page" in first
    assert "It sends nothing and keeps nothing" in first
    # What it reads: the address fragment and the place of one element; what it does: scroll.
    assert source.count("location.") == 1 and "location.hash" in source
    assert "scrollIntoView" in source


def test_the_script_is_one_instance_lets_go_on_input_and_has_a_time_limit():
    source = SCRIPT_FILE.read_text(encoding="utf-8")

    assert "if (window.poAnchor) return;" in source and "window.poAnchor = true;" in source
    assert 'const INPUT = ["wheel", "touchstart", "keydown", "mousedown"];' in source
    assert "INPUT.forEach((name) => addEventListener(name, stop, " in source
    assert "const LIMIT = 15000;" in source
    assert "if (performance.now() - began > LIMIT) return stop();" in source
    assert source.count("timer = setInterval(") == 1 and source.count("clearInterval(timer)") == 1
    # The panel buttons add two short waits of their own, each bounded (2 and 5 seconds).
    assert source.count("setInterval(") == 3 and source.count("performance.now() - began > ") == 3


def test_the_script_brings_the_selected_tab_into_the_bar_sideways_only():
    # Review merge C, C1: at phone width a page opened on a tab past the bar's right edge
    # (?tab=methodology) showed the bar from its start, the selected tab cut off. The script
    # slides the bar, never the page: it moves the tab bar's scrollLeft and nothing else.
    source = SCRIPT_FILE.read_text(encoding="utf-8")
    first = source[: source.index("if (window.poAnchor)")]
    assert "the selected tab" in first and "the tab bar" in first

    code = source[source.index("if (window.poAnchor)") :]
    assert "'.st-key-po-tabs [role=\"tablist\"]'" in code
    assert '[role="tab"][aria-selected="true"]' in code
    # The one move: sideways, inside the bar, once per check at most.
    assert code.count("scrollLeft = ") == 1 and "bar.scrollLeft = " in code
    # Nothing that could move the page: the one scrollIntoView is the heading's own.
    assert code.count("scrollIntoView") == 1 and "heading.scrollIntoView" in code
    for word in ["scrollTo", "scrollBy", "scrollTop", "window.scroll"]:
        assert word not in code, word
    # The bar is placed by the same timed check as the heading, so it lets go on the visitor's
    # first input (a tap or a click on a tab, a swipe of the bar) and at the time limit.
    assert code.count("placeTabs()") == 1
    tick = code[code.index("timer = setInterval(") :]
    assert "placeTabs()" in tick
    # It runs on every load, with or without a heading to land on, and only a page with
    # neither the bar nor a heading still waiting lets it stop early.
    assert "if (!id) return;" not in code


def test_the_script_makes_every_address_write_replace_the_current_history_entry():
    # Streamlit writes the address with history.pushState and, on the Cloud, the outer page
    # pushes an entry of its own; the script turns both into replaceState, once per document,
    # so Back leaves the app (owner's decision, merge B).
    source = SCRIPT_FILE.read_text(encoding="utf-8")
    first = source[: source.index("if (window.poAnchor)")]
    assert "from adding history entries" in first and "Back leaves the app" in first

    # The swap itself, verbatim, right after the one-instance guard: this page, and the outer
    # page only when there is one and the browser lets the frame reach it.
    swap = """  window.poAnchor = true;
  // Every address write replaces the current history entry; nothing else of the history changes.
  const replaceOnly = (h) => {
    h.pushState = function (s, t, u) {
      return h.replaceState(s, t, u);
    };
  };
  replaceOnly(window.history);
  try {
    if (window.parent !== window) replaceOnly(window.parent.history);
  } catch {
"""
    assert source.count(swap) == 1
    code = source[source.index("if (window.poAnchor)") :]  # past the header comment
    assert code.count("pushState") == 1 and code.count("replaceState") == 1
    assert code.count("window.parent") == 2 and code.count("replaceOnly") == 3
    # Nothing else of the history: no navigation, no reading of past entries.
    for word in ["history.back", "history.go", "history.forward", "history.length", ".state"]:
        assert word not in source, word


def test_the_script_depends_on_one_attribute_of_streamlit_and_streamlit_still_has_it():
    # The script stops early once the app is idle, which it reads from this attribute of the
    # app's root element. If Streamlit renames it, this test says so (the script would then
    # only stop at its time limit or on the visitor's first input).
    source = SCRIPT_FILE.read_text(encoding="utf-8")
    assert "document.querySelector('[data-testid=\"stApp\"]')" in source
    assert 'app.getAttribute("data-test-script-state") !== "notRunning"' in source

    bundles = (Path(streamlit.__file__).parent / "static" / "static" / "js").glob("*.js")
    front = [text for b in bundles if "data-test-script-state" in (text := b.read_text("utf-8"))]
    assert front, "Streamlit's front end no longer writes data-test-script-state"
    assert any('"notRunning"' in text or "notRunning" in text for text in front)
    assert any("stApp" in text for text in front)


def test_the_panel_buttons_press_streamlits_own_controls_and_those_names_still_exist():
    # H01 (merge F): below 1024 px "Choose your assets" and "See the results" press the sidebar's
    # own expand and collapse controls, found by their test ids, and the opening on load reads
    # the sidebar's data-collapsed. If Streamlit renames any of them, this test says so.
    source = SCRIPT_FILE.read_text(encoding="utf-8")
    for name in [
        "'[data-testid=\"stExpandSidebarButton\"]'",
        "'[data-testid=\"stSidebarCollapseButton\"] button'",
        "'[data-testid=\"stSidebar\"]'",
        '"data-collapsed"',
        ".po-panel-open, .po-panel-close",
    ]:
        assert name in source, name
    # It presses and focuses; it writes nothing into the page and reads no input.
    assert source.count(".click()") == 1 and source.count(".focus()") == 1
    # The one focus() is inside the click listener, and the two waits stay bounded.
    listener = source[
        source.index('addEventListener("click"') : source.index("const closed = 1024 > innerWidth")
    ]
    assert listener.count(".focus()") == 1
    assert "performance.now() - began > 2000) clearInterval(back)" in source
    assert "performance.now() - began > 5000) clearInterval(once)" in source
    # N08, N14 (merge G): on load the state follows the width alone, closed below 1024 px and
    # open from there; the old rule that opened the panel between 768 and 1023 px is gone.
    assert "const closed = 1024 > innerWidth;" in source
    assert '(bar.getAttribute("data-collapsed") === "true") !== closed' in source
    assert "innerWidth >= 768" not in source
    # N11 (merge G): on a phone Enter in the asset box blurs it a moment later, in the capture
    # phase; the key is read, never the text, and above phone width the focus stays.
    assert 'e.key !== "Enter" || innerWidth > 640' in source
    assert "setTimeout(() => {" in source and "}, true);" in source
    assert "closest('[data-testid=\"stMultiSelect\"]')" in source
    assert "e.target.value" not in source

    front = "".join(
        b.read_text("utf-8")
        for b in (Path(streamlit.__file__).parent / "static" / "static" / "js").glob("*.js")
    )
    for name in ["stExpandSidebarButton", "stSidebarCollapseButton", "stSidebar", "data-collapsed"]:
        assert name in front, f"Streamlit's front end no longer has {name}"


def test_both_panel_buttons_are_drawn_and_only_the_stylesheet_hides_them():
    at = run_app()
    open_button = '<button type="button" class="po-panel-open">Choose your assets</button>'
    close_button = '<button type="button" class="po-panel-close">See the results</button>'
    assert any(open_button in m.value for m in at.main.markdown)
    assert any(close_button in m.value for m in at.sidebar.markdown)
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    assert "@media (min-width: 1024px) {\n  .po-panel-open,\n  .po-panel-close {" in css
    assert 'stSidebar"][data-collapsed="false"]) .po-panel-open' in css


def test_the_script_drops_the_second_click_of_a_double_click_on_period():
    """C02 (fourth review): the script names the Period control by its role and its label, and
    acts on the browser's click count alone. The label is the one the panel gives the control."""
    source = SCRIPT_FILE.read_text(encoding="utf-8")

    assert """e.target.closest('[role="radiogroup"][aria-label="Period"]')""" in source
    assert 'e.detail > 1 && e.pointerType === "mouse"' in source  # a finger is left alone
    assert "e.stopImmediatePropagation();" in source
    at = run_app()
    assert [group.label for group in at.button_group] == ["Period"]
