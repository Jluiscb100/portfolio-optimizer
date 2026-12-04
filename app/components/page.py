"""Page frame: styles, header, data line, notices, empty states and footer."""

from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

from charts.theme import CONFIG, METHOD_COLORS
from labels import (
    EXAMPLE_BUTTON,
    FOOTER_AUTHOR,
    FOOTER_CODE,
    FOOTER_DISCLAIMER,
    FOOTER_MADE_BY,
    GITHUB_URL,
    LAST_PRICE_TODAY,
    METHODOLOGY_GITHUB_URL,
    PANEL_CLOSE,
    PANEL_OPEN,
)
from optimizer.data import INFO, Note

ASSETS = Path(__file__).resolve().parent.parent / "assets"
STYLE = ASSETS / "style.css"
LANDING_SCRIPT = ASSETS / "anchor.js"

# The owner's LinkedIn for now (owner, 2 Dec); his own domain when his site launches.
OWNER_SITE = "https://www.linkedin.com/in/joseluiscruzbalderas/"


def html(markup: str) -> None:
    """Render trusted markup built in this app; every dynamic value is escaped by the caller."""
    st.markdown(markup, unsafe_allow_html=True)


def stylesheet() -> str:
    """The app's CSS: the file plus the method colors from charts/theme.py."""
    method_rules = "".join(
        f".po-method--{key}, .st-key-pick-{key} {{ --method: {color}; }}"
        for key, color in METHOD_COLORS.items()
    )
    return STYLE.read_text(encoding="utf-8") + method_rules


def apply_styles() -> None:
    # Style-only st.html goes through DOMPurify in the browser; it must contain no "<" besides
    # the style tags themselves, or the whole element is dropped (see stylesheet tests).
    st.html(f"<style>{stylesheet()}</style>")


def landing_script() -> None:
    """The one script of the page (assets/anchor.js): it lands a link on its Methodology
    heading. Drawn once per run, in a keyed container the stylesheet hides, so it takes no
    room. The file is this app's own text and nothing from a visitor is put into it."""
    with st.container(key="po-script"):
        st.html(
            f"<script>{LANDING_SCRIPT.read_text(encoding='utf-8')}</script>",
            unsafe_allow_javascript=True,
        )


def learn_more(href: str | None) -> str:
    """A "Learn more" link to a Methodology section, or nothing while the links are off. href
    is the section's address for the current selection (address.methodology_links); it opens
    in the same browser tab (Streamlit would open a link without a target in a new one)."""
    if not href:
        return ""
    return f' <a class="po-learn" href="{escape(href)}" target="_self">Learn more</a>'


def info_control(
    name: str, definition: str, tip_id: str, href: str | None, opens_up: bool = False
) -> str:
    """A small focusable info button with a one-line definition, for metrics and methods;
    href is its "Learn more" address, if any.

    Open and closed is the state of an empty native popover (`popover="auto"`) that the button
    targets, so the browser itself handles it with no JavaScript: a click, a tap, Enter or Space
    on the button toggles it, and Escape or a click or tap anywhere else closes it. The visible
    bubble is a sibling, positioned by the stylesheet, shown while that state is open and the
    control has focus or the pointer (see style.css), and also on hover alone. The definition
    is the button's description for assistive technology. A type="button" outside any form or
    label has no other action, so activating it changes nothing else on the page.
    """
    side = " po-info--up" if opens_up else ""
    state_id = f"{tip_id}-open"
    return (
        f'<span class="po-info{side}">'
        f'<button type="button" class="po-info__button" popovertarget="{state_id}" '
        f'aria-label="About {escape(name)}" aria-describedby="{tip_id}">'
        '<span aria-hidden="true">i</span></button>'
        f'<span class="po-info__open" id="{state_id}" popover="auto"></span>'
        f'<span class="po-info__tip" role="tooltip" id="{tip_id}">'
        f"{escape(definition)}{learn_more(href)}</span></span>"
    )


def block_heading(
    title: str, definition: str, tip_id: str, href: str | None, anchor: str | None = None
) -> str:
    """A tab block's heading with its info control: the one-line definition and "Learn more".

    Not an h3: Streamlit gives every markdown heading an id from its text, and these titles
    are also Methodology headings, so a link to that section would find this one first, in its
    hidden tab. A heading role keeps it a heading for assistive technology, with no id of the
    title's. `anchor`, when given, is the id of the whole row, for a link that lands on this
    block (labels.HEATMAP_ANCHOR); it must not be the anchor of any Methodology heading."""
    info = info_control(title, definition, tip_id, href)
    ident = f' id="{escape(anchor)}"' if anchor else ""
    return (
        f'<div class="po-block-head"{ident}>'
        f'<div class="po-block-title" role="heading" aria-level="3">'
        f"{escape(title)}</div>{info}</div>"
    )


def header() -> None:
    html(
        '<div class="po-header"><h1>Portfolio Optimizer</h1>'
        '<p class="po-lead">Pick a few assets and compare five ways to split money between '
        "them, side by side, on the same history.</p>"
        f'<button type="button" class="po-panel-open">{PANEL_OPEN}</button></div>'
    )


def panel_close_button() -> None:
    """The button at the end of the control panel that closes it (assets/anchor.js presses the
    panel's own close control). The stylesheet shows it only below 1024 px."""
    html(f'<button type="button" class="po-panel-close">{PANEL_CLOSE}</button>')


def day(d: date) -> str:
    return f"{d.day} {d:%b %Y}"


SOURCES = {
    "yahoo": "Yahoo Finance",
    "example": "the example's saved prices from Yahoo Finance",  # by design, for a fast start
    "snapshot": "saved data (Yahoo Finance was unavailable)",
}


def data_line(n_assets: int, start: date, end: date, source: str) -> None:
    """source is PriceData.source, or "example" for the example on its saved prices."""
    where = SOURCES[source]
    assets = "1 asset" if n_assets == 1 else f"{n_assets} assets"
    html(
        f'<p class="po-meta"><strong>{assets}</strong> · daily prices from '
        f"<strong>{day(start)}</strong> to <strong>{day(end)}</strong> · {where}</p>"
    )


EDUCATIONAL = (
    "Educational tool. Not investment advice. Past performance does not guarantee future results."
)


def educational_line() -> None:
    """The short disclosure, just above where the results go (docs/PLAN.md section 3)."""
    html(f'<p class="po-edu"><span class="po-edu__mark"></span>{EDUCATIONAL}</p>')


def notice(title: str, body: str | list[str] = "", kind: str = "alert", detail: str = "") -> None:
    """A calm inline message. kind is "alert" (needs attention) or "info" (good to know)."""
    if isinstance(body, list) and len(body) > 1:
        text = "<ul>" + "".join(f"<li>{escape(line)}</li>" for line in body) + "</ul>"
    else:
        line = body[0] if isinstance(body, list) else body
        text = f"<p>{escape(line)}</p>" if line else ""
    if detail:
        text += f'<p class="po-notice__detail">{escape(detail)}</p>'
    html(
        f'<div class="po-notice po-notice--{kind}">'
        f'<span class="po-notice__title">{escape(title)}</span>{text}</div>'
    )


def last_price_notes(last: date, today: date) -> list[Note]:
    """The note for a last price dated today (T07): the day's price may be a live quote, not
    yet the close. The decision is the page's, from the dates alone; no figure changes."""
    return [Note(INFO, LAST_PRICE_TODAY)] if last == today else []


def data_notes(notes) -> None:
    """The data layer's notes, shown by their kind only, never by their wording.

    "info" notes go in one quiet notice, "warning" notes in one alert; any other kind is
    treated as a warning.
    """
    info = [n.text for n in notes if n.kind == "info"]
    warnings = [n.text for n in notes if n.kind != "info"]
    if warnings:
        notice("A note on the data", warnings)
    if info:
        notice("Good to know", info, kind="info")


def legend(
    methods: list[tuple[str, str]],
    first: list[tuple[str, str]] = (),
    last: list[tuple[str, str]] = (),
) -> None:
    """A chart's legend, drawn by the page so it wraps on a phone and matches the table's
    headers: one colored dot per (method key, name), between the entries for what is not a
    method. Those are (mark, name), the mark being the stylesheet's drawing of the entry:
    `line`, `ring`, `cloud`, `cml`, `asset`, `cash`, `invested` (.po-legend__(mark))."""

    def entry(mark: str, name: str) -> str:
        return (
            f'<span class="po-legend__item"><span class="po-legend__{mark}"></span>'
            f"{escape(name)}</span>"
        )

    items = [entry(mark, name) for mark, name in first]
    items += [
        f'<span class="po-legend__item po-method--{key}"><span class="po-dot"></span>'
        f"{escape(name)}</span>"
        for key, name in methods
    ]
    items += [entry(mark, name) for mark, name in last]
    html(f'<div class="po-legend">{"".join(items)}</div>')


def chart(fig, key: str, alt: str) -> None:
    """A Plotly figure in the brand theme (theme=None keeps Streamlit's own theme off it)."""
    st.plotly_chart(fig, theme=None, config=CONFIG, key=key, alt=alt)


def chart_note(text: str) -> None:
    """A quiet line under a chart."""
    html(f'<p class="po-chart-note">{escape(text)}</p>')


def empty_state(title: str, text: str) -> None:
    html(f'<div class="po-empty"><h3>{escape(title)}</h3><p>{escape(text)}</p></div>')


def no_assets(back_to_example) -> None:
    """The empty state, with a button inside the message that brings the example back: in the
    main area, so one tap does it on a phone with the panel closed (H25). The keyed container
    is the card (stylesheet, .st-key-po-empty-assets)."""
    with st.container(key="po-empty-assets"):
        empty_state(
            "Pick at least one asset",
            "Type a ticker in the asset panel, or use the ready-made example.",
        )
        st.button(EXAMPLE_BUTTON, key="example_button", type="primary", on_click=back_to_example)


def nothing_usable(notes, say_notes=None) -> None:
    """Empty state when tickers were chosen but none survived; the notes say why. say_notes
    draws them (data_notes unless the page wants them also drawn elsewhere)."""
    empty_state(
        "None of these tickers could be used",
        "The notes below say why for each one. Change the selection or the dates, or go back "
        "to the ready-made example.",
    )
    (say_notes or data_notes)(notes)


def footer(methodology_href: str | None) -> None:
    """Short form of the disclosures (docs/PLAN.md section 7). The full text is in the
    Methodology tab: "methodology" opens it at Limitations in the same browser tab, at the
    address given (address.methodology_links). Without one (the tabs are not drawn in this
    run, or the links are off) it opens the public document, which holds the same full text,
    in a new browser tab."""
    if methodology_href:
        methodology = f'<a href="{escape(methodology_href)}" target="_self">'
    else:
        methodology = f'<a href="{METHODOLOGY_GITHUB_URL}" target="_blank" rel="noopener">'
    made_by = escape(FOOTER_MADE_BY)
    for text, address in [(FOOTER_AUTHOR, OWNER_SITE), (FOOTER_CODE, GITHUB_URL)]:
        link = f'<a href="{address}" target="_blank" rel="noopener">{text}</a>'
        made_by = made_by.replace(text, link, 1)
    html(
        '<div class="po-footer">'
        f"<p>{FOOTER_DISCLAIMER} The author "
        "accepts no responsibility for how this tool is used or for decisions made with it. "
        "Results are hypothetical and computed on past data; past performance does not "
        "guarantee future results. Figures ignore fees, taxes and trading costs, include only "
        "assets that still trade today (survivorship bias), and rest on simplified model "
        "assumptions described in the "
        f"{methodology}methodology</a>.</p>"
        "<p>Prices from Yahoo Finance via yfinance (unofficial), which may contain errors or "
        "delays.</p>"
        f"<p>{made_by}</p>"
        "</div>"
    )
