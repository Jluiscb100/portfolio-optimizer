"""AppTest tests for the Methodology tab and the links to it, offline.

The tab is read from docs/methodology.md when it is drawn. Most tests draw the tab alone (a
small script that calls its `render`), so they do not depend on the other tabs; the tests of
the tab frame and of the links run the whole app on the saved prices, with Yahoo replaced by a
failing stub.
"""

import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import streamlit as st
import yfinance
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / "app" / "Home.py"
DOC = ROOT / "docs" / "methodology.md"
PLAN = ROOT / "docs" / "PLAN.md"
APP_MODULES = {"cache", "components", "charts", "labels"}
LAYERS = ["cloud", "line", "target"]  # the checkboxes beside the frontier chart
for path in (str(ROOT / "app"), str(ROOT / "src")):
    if path not in sys.path:
        sys.path.insert(0, path)


def offline(*args, **kwargs):
    raise ConnectionError("no network in tests")


def forget_app_modules():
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


def draw_tab():
    """The Methodology tab on its own (AppTest runs this function as the script; the app's
    folders are on sys.path, set above)."""
    from components import tab_methodology

    tab_methodology.render(None)


def tab(**module_attrs) -> AppTest:
    """Draw the tab, with any module attribute replaced first (DOC, PLAN)."""
    from components import tab_methodology

    for name, value in module_attrs.items():
        setattr(tab_methodology, name, value)
    at = AppTest.from_function(draw_tab, default_timeout=60).run()
    assert not at.exception
    return at


def text_of(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def run_app(**query) -> AppTest:
    at = AppTest.from_file(str(HOME), default_timeout=60)
    for key, value in query.items():
        at.query_params[key] = value
    return at.run()


def opening_index(at: AppTest) -> int:
    """Which tab the page opens on, as the app sent it to the browser."""
    found = [
        n.proto.tab_container.default_tab_index
        for n in at
        if type(n).__name__ == "Block" and n.proto is not None and n.proto.HasField("tab_container")
    ]
    assert len(found) == 1
    return found[0]


# The document, read here independently of the app.


def doc_sections(source: str) -> dict[str, str]:
    """Every ## and ### heading of a Markdown file with the text under it, to the next one."""
    found, current = {}, None
    for row in source.splitlines():
        match = re.match(r"(#{2,3}) (.+)", row)
        if match:
            current = match.group(2).strip()
            found[current] = ""
        elif current:
            found[current] += row + "\n"
    return found


def paragraphs(block: str) -> list[str]:
    return [p.strip() for p in block.split("\n\n") if p.strip()]


SECTIONS = doc_sections(DOC.read_text(encoding="utf-8"))
TEMPORARY = "Some sections describe charts and tabs that arrive in the next version of the app."


def as_streamlit_gets_it(block: str) -> str:
    """A paragraph as the tab passes it on: a one-line display formula on three lines."""
    return re.sub(r"^\$\$(.+)\$\$$", r"$$\n\1\n$$", block, flags=re.M)


# The frame.


def test_seven_tabs_in_order_and_no_other():
    at = run_app()

    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Comparison",
        "Weights",
        "Risk",
        "Inputs",
        "Data",
        "Returns",
        "Methodology",
    ]
    labels, tabs = sys.modules["labels"], sys.modules["components.tabs"]
    assert [name for name, _ in tabs.TABS] == [
        labels.TAB_COMPARISON,
        labels.TAB_WEIGHTS,
        labels.TAB_RISK,
        labels.TAB_INPUTS,
        labels.TAB_DATA,
        labels.TAB_RETURNS,
        labels.TAB_METHODOLOGY,
    ]
    assert opening_index(at) == 0  # Comparison first, as before


@pytest.mark.parametrize(
    ("value", "index"),
    [
        ("methodology", 6),
        ("Methodology", 6),
        ("returns", 5),
        ("data", 4),
        ("inputs", 3),
        ("risk", 2),
        ("weights", 1),
        ("comparison", 0),
        ("nothing", 0),
    ],
)
def test_the_address_names_the_tab_the_page_opens_on(value, index):
    at = run_app(tab=value)

    assert not at.exception
    assert opening_index(at) == index


# The content: the document, read when the tab is drawn.


def test_each_method_block_shows_its_document_text_and_its_formula_collapsed():
    from optimizer.methods import METHODS

    at = tab()

    expanders = list(at.expander)
    assert [e.label for e in expanders] == ["Formula"] * 5
    assert not any(e.proto.expanded for e in expanders)  # closed until the reader opens one
    for method, expander in zip(METHODS, expanders, strict=True):
        heading = [m for m in at.markdown if f'data-anchor="{slug(method.name)}"' in m.value]
        assert len(heading) == 1 and method.name in heading[0].value
        formula = SECTIONS[f"{method.name}: formula"]
        shown = text_of(at)
        for paragraph in paragraphs(SECTIONS[method.name]):
            assert paragraph in shown, (method.name, paragraph[:60])
        inside = "\n".join(m.value for m in expander.markdown)
        for paragraph in paragraphs(formula):
            assert as_streamlit_gets_it(paragraph) in inside, (method.name, paragraph[:60])
        # The formula is only inside its block, not repeated outside it.
        assert (
            sum(as_streamlit_gets_it(paragraphs(formula)[1]) in m.value for m in at.markdown) == 1
        )


def slug(heading: str) -> str:
    return "-".join(re.sub(r"[^0-9a-z]+", " ", heading.lower()).split())


def test_every_section_of_the_document_is_drawn_with_its_anchor_in_order():
    at = tab()

    anchors = re.findall(r'data-anchor="([^"]+)"', text_of(at))
    expected = [slug(h) for h in SECTIONS if not h.endswith(": formula")]
    assert anchors == expected
    assert len(set(anchors)) == len(anchors)  # every anchor lands on one heading only
    shown = text_of(at)
    for heading, block in SECTIONS.items():
        for paragraph in paragraphs(block):
            if heading.endswith(": formula"):
                continue  # inside the collapsed blocks, checked above
            assert as_streamlit_gets_it(paragraph) in shown, (heading, paragraph[:60])


def test_every_section_ends_with_a_back_to_the_top_link_to_the_contents_list():
    shown = text_of(tab())

    sections = len(re.findall(r"^## ", DOC.read_text(encoding="utf-8"), flags=re.M))
    links = re.findall(r'<p class="po-back-top"><a href="#([^"]+)">([^<]+)</a></p>', shown)
    assert links == [("po-methodology-top", "Back to the top")] * sections
    assert shown.count('id="po-methodology-top"') == 1  # the target, drawn once, on the list
    assert 'id="po-methodology-top" aria-label="On this page"' in shown
    assert "po-methodology-top" not in {slug(h) for h in SECTIONS}  # no heading's anchor
    # The link ends its section: the next heading comes after it, never before.
    parts = re.split(r'<p class="po-back-top">', shown)
    assert all("data-anchor" not in part.split("</p>")[0] for part in parts[1:])


def test_every_display_formula_reaches_streamlit_as_a_block_and_every_formula_is_shown():
    at = tab()

    source = DOC.read_text(encoding="utf-8")
    one_line = re.findall(r"^\$\$(.+)\$\$$", source, flags=re.M)
    inline = re.findall(
        r"(?<!\$)\$([^$\n]+)\$(?!\$)", re.sub(r"^\$\$.+\$\$$", "", source, flags=re.M)
    )
    assert one_line and inline  # 21 and 64 today (85 formulas); counted, not pinned

    shown = text_of(at)
    blocks = re.findall(r"^\$\$\n(.+)\n\$\$$", shown, flags=re.M)
    assert sorted(blocks) == sorted(one_line)
    assert not re.search(r"\$\$[^\n]", shown.replace("$$\n", ""))  # no one-line $$...$$ left
    assert sorted(re.findall(r"(?<!\$)\$([^$\n]+)\$(?!\$)", shown)) == sorted(inline)


# Disclosures (hard line 8): all eight, in full, drawn open at the end of the tab.

# docs/PLAN.md section 7, one entry per disclosure: phrases that carry its meaning. Each
# disclosure must be one numbered item that holds all of its phrases.
DISCLOSURE_MEANINGS = [
    [
        "educational",
        "not investment advice",
        "recommendation to buy or sell",
        # The owner's approved wording of 2 Dec, in his own words.
        "it does not consider your particular situation",
        "any securities named are used only to illustrate the method",
    ],
    ["accepts no responsibility", "decisions made with it"],
    ["past performance does not guarantee future results"],
    ["hypothetical", "in-sample", "not a forecast"],
    ["third party", "yahoo finance", "unofficial", "errors or delays"],
    ["no fees, taxes or transaction costs"],
    ["survivorship bias", "listed today"],
    ["historical means and covariances", "sensitive to the period"],
]


def numbered(block: str) -> list[str]:
    return [m.strip() for m in re.findall(r"^\d+\. (.+)$", block, flags=re.M)]


def test_the_plan_and_the_document_list_the_same_eight_disclosures():
    plan = doc_sections(PLAN.read_text(encoding="utf-8"))["7. Disclosures"]
    assert len(numbered(plan)) == len(DISCLOSURE_MEANINGS) == 8
    for items in (numbered(plan), numbered(SECTIONS["Disclosures"])):
        for item, phrases in zip(items, DISCLOSURE_MEANINGS, strict=True):
            assert all(p in item.lower() for p in phrases), item


def check_disclosures(at: AppTest) -> None:
    """All eight in full, outside any collapsed block, in the last block of the tab."""
    blocks = [m.value for m in at.markdown if "po-back-top" not in m.value]  # its link ends it
    inside_expanders = {m.value for e in at.expander for m in e.markdown}
    last = blocks[-1]
    assert last not in inside_expanders
    items = numbered(last)
    assert len(items) == 8
    for item, phrases in zip(items, DISCLOSURE_MEANINGS, strict=True):
        assert all(p in item.lower() for p in phrases), item
    assert set(numbered(SECTIONS["Disclosures"])) <= set(items)  # the document's, word for word
    assert 'data-anchor="disclosures"' in blocks[-2]


def test_the_eight_disclosures_are_drawn_in_full_and_open():
    check_disclosures(tab())


def test_the_temporary_sentence_is_gone_and_the_page_opens_on_what_it_explains():
    # Merge C took the sentence out of the document, and the tab's filter for it with it.
    assert TEMPORARY not in DOC.read_text(encoding="utf-8")
    at = tab()
    assert TEMPORARY not in text_of(at)
    assert "next version" not in text_of(at)
    # The date of the last review comes first (merge G, N17), then the page's opening.
    assert at.markdown[0].value.startswith(
        "Last reviewed on 7 Dec 2026.\n\nThis page explains how every number in the app is built."
    )
    assert not hasattr(sys.modules["labels"], "METHODOLOGY_NOT_SHOWN")


def test_the_text_comes_from_the_file(tmp_path):
    copy = tmp_path / "methodology.md"
    source = DOC.read_text(encoding="utf-8")
    copy.write_text(
        source.replace(
            "puts the same share in every asset", "puts an identical share in each"
        ).replace("survivorship bias", "survivorship-checked bias"),
        encoding="utf-8",
    )

    at = tab(DOC=copy)

    assert "Equal weight puts an identical share in each." in text_of(at)
    assert "puts the same share in every asset" not in text_of(at)
    assert "survivorship-checked bias" in text_of(at)


def test_no_sentence_of_the_document_is_written_in_the_tabs_code():
    # The tab's module and its block of labels.py. (Elsewhere in labels.py some one-line
    # definitions, such as Volatility's and VaR's, share a sentence with the document: they are
    # the table's own words, written before the document.)
    labels = (ROOT / "app" / "labels.py").read_text(encoding="utf-8")
    app = (ROOT / "app" / "components" / "tab_methodology.py").read_text(encoding="utf-8")
    app += labels[labels.index("# Methodology tab, Part 7c") :]
    long_doc_sentences = [
        s.strip()
        for block in SECTIONS.values()
        for s in re.split(r"(?<=\.) ", block)
        if len(s.strip()) > 40 and "$" not in s
    ]
    assert long_doc_sentences
    copied = [s for s in long_doc_sentences if s in app]
    assert not copied


def test_a_missing_document_says_so_and_still_shows_the_disclosures(tmp_path):
    import labels

    at = tab(DOC=tmp_path / "missing.md")

    assert at.markdown[0].value == labels.METHODOLOGY_UNAVAILABLE
    check_disclosures(at)  # from docs/PLAN.md section 7
    assert len(at.expander) == 0


def test_without_either_document_the_tab_says_so_in_one_sentence(tmp_path):
    import labels

    at = tab(DOC=tmp_path / "missing.md", PLAN=tmp_path / "missing-plan.md")

    assert [m.value for m in at.markdown] == [labels.METHODOLOGY_UNAVAILABLE]


def test_the_footer_stays_when_the_document_is_missing(monkeypatch, tmp_path):
    at = AppTest.from_file(str(HOME), default_timeout=60)
    at.run()
    sys.modules["components.tab_methodology"].DOC = tmp_path / "missing.md"
    at.run()

    assert not at.exception
    labels = sys.modules["labels"]
    methodology = [t.label for t in at.tabs].index(labels.TAB_METHODOLOGY)
    assert labels.METHODOLOGY_UNAVAILABLE in [m.value for m in at.tabs[methodology].markdown]
    assert "po-footer" in at.main.markdown[-1].value


def test_a_missing_method_section_says_so_and_the_rest_stays(tmp_path):
    import labels

    copy = tmp_path / "methodology.md"
    copy.write_text(
        DOC.read_text(encoding="utf-8").replace("## Risk parity\n", "## Something else\n"),
        encoding="utf-8",
    )

    at = tab(DOC=copy)

    values = [m.value for m in at.markdown]
    heading = next(i for i, v in enumerate(values) if 'data-anchor="risk-parity"' in v)
    assert values[heading + 1] == labels.METHODOLOGY_SECTION_MISSING
    assert len(at.expander) == 4
    check_disclosures(at)


def test_the_tab_links_to_the_document_on_github():
    at = tab()
    labels = sys.modules["labels"]

    contents = next(m.value for m in at.markdown if 'class="po-toc"' in m.value)
    assert (
        f'<a class="po-toc__source" href="{labels.METHODOLOGY_GITHUB_URL}" target="_blank" '
        f'rel="noopener">{labels.METHODOLOGY_GITHUB}</a>'
    ) in contents
    assert labels.METHODOLOGY_GITHUB_URL.endswith("/blob/main/docs/methodology.md")
    # The jump links: one per section the tab draws, the methods first.
    jumps = re.findall(r'<a href="#([^"]+)">', contents)
    assert jumps == re.findall(r'data-anchor="([^"]+)"', text_of(at))


# "Learn more": every key resolves to a section, and every link carries its address.


def every_key() -> dict[str, str]:
    import labels

    keys = {f"metric {k}": m.section for k, m in labels.METRICS.items()}
    keys |= {f"method {k}": m.section for k, m in labels.METHOD_INFO.items()}
    keys |= {"highlight note": labels.HIGHLIGHT_SECTION, "footer": labels.FOOTER_SECTION}
    # The Comparison tab's layer controls (Part 7c) use the same table.
    keys |= {f"layer {k}": s for k, s in getattr(labels, "LAYER_SECTIONS", {}).items()}
    # The Risk tab's block headings (merge B); its concentration rows are metrics above.
    keys |= {f"risk {k}": s for k, s in getattr(labels, "RISK_SECTIONS", {}).items()}
    # The Data tab's block headings (merge C); its six column keys link to its statistics block.
    keys |= {f"data {k}": s for k, s in getattr(labels, "DATA_SECTIONS", {}).items()}
    # The Inputs and Returns tabs' headings and summary rows (merge D).
    keys |= {f"inputs {k}": s for k, s in getattr(labels, "INPUTS_SECTIONS", {}).items()}
    keys |= {f"returns {k}": s for k, s in getattr(labels, "RETURNS_SECTIONS", {}).items()}
    return keys


def test_every_section_key_resolves_to_a_heading_the_tab_draws():
    import labels

    anchors = re.findall(r'data-anchor="([^"]+)"', text_of(tab()))

    keys = every_key()
    assert len(keys) >= 7 + 5 + 2
    for owner, key in keys.items():
        heading = labels.METHODOLOGY_SECTIONS[key]
        assert heading in SECTIONS, owner
        assert labels.methodology_anchor(heading) in anchors, owner
    assert {"var", "cvar", "comparison-table"} <= set(keys.values())  # review finding H7
    assert set(labels.METHODOLOGY_SECTIONS) == set(keys.values())  # no key left unused


def test_the_slider_and_its_methodology_section_say_target_volatility():
    # The owner's wording of 2 Dec: "target volatility" on the control and in the document.
    # The section key and the package's names (target_risk_portfolio) keep theirs: contracts.
    import labels

    shown = text_of(tab())
    heading = labels.METHODOLOGY_SECTIONS[labels.LAYER_SECTIONS["target"]]
    assert heading == "The target-volatility portfolio" and heading in SECTIONS
    assert labels.methodology_anchor(heading) == "the-target-volatility-portfolio"
    assert 'data-anchor="the-target-volatility-portfolio"' in shown
    assert 'href="#the-target-volatility-portfolio"' in shown  # in the "On this page" card
    assert labels.TARGET_SLIDER == "Target volatility"
    assert labels.LINK_CONTROLS["target"] == "the target volatility"
    on_screen = [shown, DOC.read_text(encoding="utf-8"), *labels.METHODOLOGY_SECTIONS.values()]
    on_screen += [value for value in vars(labels).values() if isinstance(value, str)]
    for text in on_screen:
        assert "target risk" not in text.lower() and "target-risk" not in text.lower()


def link_targets(markup: str) -> list[str]:
    return [unescape(h) for h in re.findall(r'<a class="po-learn" href="([^"]+)"', markup)]


def test_every_bubble_the_note_and_the_footer_link_to_their_section_in_the_same_tab():
    # On the ready-made example; tests/test_app_links.py holds the links for every selection.
    at = run_app()
    labels = sys.modules["labels"]
    markup = "\n".join(m.value for m in at.main.markdown)

    expected = {
        f"?tab=methodology#{labels.methodology_anchor(labels.METHODOLOGY_SECTIONS[key])}"
        for owner, key in every_key().items()
        if owner != "footer"
    }
    found = link_targets(markup)
    assert len(set(found)) >= 7 + 5 + 1  # seven metrics, five methods, the note
    # Only the two metrics that both the comparison table and the Risk tab's concentration
    # block show have two bubbles, each with the same link; and the Data tab's statistics block
    # has seven, its heading's and one for each of its six columns. The Inputs tab adds two more
    # to the returns and inputs; the Returns tab's growth heading and ending-value row share one.
    twice = sorted(h.split("#")[1] for h in set(found) if found.count(h) > 1)
    assert twice == [
        "effective-n",
        "growth-of-1-usd",
        "largest-weight",
        "returns-and-inputs",
        "statistics-for-each-asset",
    ]
    assert len(found) == len(set(found)) + 2 + 6 + 2 + 1
    assert set(found) == expected
    assert markup.count('class="po-learn"') == markup.count(
        'class="po-learn" href="?tab=methodology#'
    )
    # The same browser tab, said outright: Streamlit opens a link without a target in a new one.
    assert all(
        tag.endswith('" target="_self">')
        for tag in re.findall(r'<a class="po-learn"[^>]*>', markup)
    )
    footer = at.main.markdown[-1].value
    assert '<a href="?tab=methodology#limitations" target="_self">methodology</a>' in footer


def test_following_a_link_opens_the_methodology_tab_and_leaves_the_selection_as_it_was():
    from optimizer.methods import METHODS

    def selection(at):
        return {
            "methods": [at.checkbox(key=f"pick-{m.key}").value for m in METHODS],
            "cap": at.slider(key="max_weight").value,
            "rf": at.slider(key="rf").value,
            "layers": [at.checkbox(key=f"layer-{name}").value for name in LAYERS],
            "target": at.slider(key="target").value,
        }

    at = run_app()
    at.slider(key="max_weight").set_value(40).run()
    at.checkbox(key="pick-equal_weight").uncheck().run()
    at.checkbox(key="layer-cloud").check().run()
    at.checkbox(key="layer-target").check().run()
    # A step of the slider other than where it opens, taken from the slider's own range for
    # this selection (the example's figures change with every refresh of the saved prices).
    slider = at.slider(key="target")
    moved = round((slider.value + slider.max) / 2, 1)
    assert slider.value < moved <= slider.max
    at.slider(key="target").set_value(moved).run()
    before = selection(at)
    sharpe = next(h for h in link_targets(text_of(at)) if h.endswith("#sharpe"))

    # Following the link loads its address in the same browser tab: the page starts again as a
    # new session, here a new AppTest, and the address is all it has of the visit before.
    address = urlsplit(sharpe)
    opened = run_app(**{k: v[0] for k, v in parse_qs(address.query).items()})

    assert not opened.exception
    assert opening_index(opened) == 6 and opening_index(at) == 0
    assert f'data-anchor="{address.fragment}"' in text_of(opened)
    assert selection(opened) == before
    assert before == {
        "methods": [False, True, True, True, True],
        "cap": 40,
        "rf": before["rf"],
        "layers": [True, True, True],  # the line is held on beside the mix with cash
        "target": moved,
    }


def test_the_links_turn_off_together():
    at = run_app()
    labels = sys.modules["labels"]
    labels.METHODOLOGY_URL = None

    at.run()

    assert "Learn more" not in text_of(at)
    assert sys.modules["components.address"].methodology_links() == {}
