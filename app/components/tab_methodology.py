"""The Methodology tab, built from docs/methodology.md each time it is drawn.

The document is the single source: this file holds no sentence of it. Layout, top to bottom:
the document's opening paragraphs; a list of jump links ("On this page") with the link to the
file on GitHub; the five methods, each in its own bordered block with its formula in a
collapsed block; every other section of the document, open, in the document's order; and the
disclosures, always open, in a block of their own at the end.

Every heading is drawn with the anchor `labels.methodology_anchor(heading)`, which is where the
jump links and the "Learn more" links land. A display formula, written `$$...$$` on one line in
the document, is passed to Streamlit on three lines, because a one-line `$$...$$` renders as
inline math.

If the document cannot be read, the tab says so in one sentence and shows the disclosures from
docs/PLAN.md section 7; if that cannot be read either, the footer's short form remains.
"""

from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import streamlit as st

from components.page import html
from labels import (
    METHOD_INFO,
    METHODOLOGY_CONTENTS,
    METHODOLOGY_DISCLOSURES,
    METHODOLOGY_FORMULA,
    METHODOLOGY_GITHUB,
    METHODOLOGY_GITHUB_URL,
    METHODOLOGY_SECTION_MISSING,
    METHODOLOGY_SECTIONS,
    METHODOLOGY_TOP,
    METHODOLOGY_TOP_ANCHOR,
    METHODOLOGY_UNAVAILABLE,
    PLAN_DISCLOSURES,
    methodology_anchor,
)
from optimizer.methods import METHODS

DOCS = Path(__file__).resolve().parents[2] / "docs"
DOC = DOCS / "methodology.md"
PLAN = DOCS / "PLAN.md"


@dataclass
class Part:
    """A `###` heading of the document and the lines under it."""

    heading: str
    rows: list[str] = field(default_factory=list)


@dataclass
class Section:
    """A `##` heading, the lines under it up to its first `###`, and its `###` parts."""

    heading: str
    rows: list[str] = field(default_factory=list)
    parts: list[Part] = field(default_factory=list)


@dataclass
class Document:
    opening: list[str]  # the lines before the first `##`, without the page's own `#` title
    sections: list[Section]

    def find(self, heading: str) -> Section | None:
        return next((s for s in self.sections if s.heading == heading), None)


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def level(row: str) -> int:
    """1, 2 or 3 for a Markdown heading of that level, else 0."""
    hashes = len(row) - len(row.lstrip("#"))
    return hashes if hashes in (1, 2, 3) and row[hashes : hashes + 1] == " " else 0


def parse(source: str) -> Document:
    doc = Document([], [])
    for row in source.splitlines():
        depth = level(row)
        if depth == 1:
            continue  # the page's title; the tab's name says it
        if depth == 2:
            doc.sections.append(Section(row[3:].strip()))
        elif depth == 3 and doc.sections:
            doc.sections[-1].parts.append(Part(row[4:].strip()))
        elif doc.sections and doc.sections[-1].parts:
            doc.sections[-1].parts[-1].rows.append(row)
        elif doc.sections:
            doc.sections[-1].rows.append(row)
        else:
            doc.opening.append(row)
    return doc


def markdown(rows: list[str]) -> str:
    """The lines as Streamlit should get them: each one-line display formula is put on three
    lines so it renders as a block."""
    out = []
    for row in rows:
        bare = row.strip()
        if len(bare) > 4 and bare[:2] == "$$" and bare[-2:] == "$$":
            out += ["$$", bare[2:-2].strip(), "$$"]
        else:
            out.append(row)
    return "\n".join(out).strip()


def show(rows: list[str]) -> None:
    content = markdown(rows)
    if content:
        st.markdown(content)


def heading(tag: str, name: str, method_key: str | None = None) -> str:
    """A heading with its anchor; a method's carries its color dot."""
    anchor = methodology_anchor(name)
    if method_key:
        return (
            f'<{tag} class="po-method--{method_key}" data-anchor="{anchor}">'
            f'<span class="po-dot"></span>{escape(name)}</{tag}>'
        )
    return f'<{tag} data-anchor="{anchor}">{escape(name)}</{tag}>'


def method_section(key: str) -> str:
    """The document's heading for a method, from its "Learn more" key."""
    return METHODOLOGY_SECTIONS[METHOD_INFO[key].section]


def link(name: str, method_key: str | None = None) -> str:
    target = f'<a href="#{methodology_anchor(name)}">{escape(name)}</a>'
    if method_key:
        return f'<li class="po-method--{method_key}"><span class="po-dot"></span>{target}</li>'
    return f"<li>{target}</li>"


def contents(general: list[Section], disclosures: str | None) -> str:
    """The jump links: the methods in one column, the rest of the document in the other, with
    the metrics' own sections listed under theirs, then the link to the file on GitHub."""
    methods = "".join(link(method_section(m.key), m.key) for m in METHODS)
    rest = []
    for section in general:
        subs = "".join(link(p.heading) for p in section.parts)
        sub_list = f'<ul class="po-toc__sub">{subs}</ul>' if subs else ""
        anchor = methodology_anchor(section.heading)
        rest.append(f'<li><a href="#{anchor}">{escape(section.heading)}</a>{sub_list}</li>')
    if disclosures:
        rest.append(link(disclosures))
    return (
        f'<nav class="po-toc" id="{METHODOLOGY_TOP_ANCHOR}" '
        f'aria-label="{escape(METHODOLOGY_CONTENTS)}">'
        f'<span class="po-toc__label">{escape(METHODOLOGY_CONTENTS)}</span>'
        f'<div class="po-toc__columns"><ul>{methods}</ul><ul>{"".join(rest)}</ul></div>'
        f'<a class="po-toc__source" href="{escape(METHODOLOGY_GITHUB_URL)}" target="_blank" '
        f'rel="noopener">{escape(METHODOLOGY_GITHUB)}</a></nav>'
    )


def back_to_top() -> None:
    """The link at the end of a section: it lands on the list of jump links, in the same way
    the list's own links land on their headings, so the tab and the selection stay as they are."""
    html(
        f'<p class="po-back-top"><a href="#{METHODOLOGY_TOP_ANCHOR}">'
        f"{escape(METHODOLOGY_TOP)}</a></p>"
    )


def method_block(method, section: Section | None) -> None:
    with st.container(border=True, key=f"po-doc-{method.key}"):
        html(heading("h3", method_section(method.key), method.key))
        if section is None:
            st.markdown(METHODOLOGY_SECTION_MISSING)
            return
        show(section.rows)
        formula = [row for part in section.parts for row in [*part.rows, ""]]
        if formula:
            with st.expander(METHODOLOGY_FORMULA):
                show(formula)
        back_to_top()


def general_section(section: Section) -> None:
    html(heading("h3", section.heading))
    show(section.rows)
    for part in section.parts:
        html(heading("h4", part.heading))
        show(part.rows)
    back_to_top()


def plan_disclosures() -> list[str]:
    """The numbered list of docs/PLAN.md section 7, or nothing if it cannot be read."""
    source = read(PLAN)
    if source is None:
        return []
    found = parse(source).find(PLAN_DISCLOSURES)
    return [row for row in found.rows if row[:1].isdigit()] if found else []


def disclosures_block(rows: list[str]) -> None:
    with st.container(border=True, key="po-doc-disclosures"):
        html(heading("h3", METHODOLOGY_DISCLOSURES))
        show(rows)
        back_to_top()


def render(view) -> None:
    """view is a components.tabs.View; this tab does not depend on the selection."""
    with st.container(key="po-methodology"):
        source = read(DOC)
        if source is None:
            st.markdown(METHODOLOGY_UNAVAILABLE)
            rows = plan_disclosures()
            if rows:
                disclosures_block(rows)
            return

        doc = parse(source)
        method_headings = {method_section(m.key) for m in METHODS}
        general = [
            s
            for s in doc.sections
            if s.heading not in method_headings and s.heading != METHODOLOGY_DISCLOSURES
        ]
        found = doc.find(METHODOLOGY_DISCLOSURES)
        rows = found.rows if found else plan_disclosures()

        show(doc.opening)
        html(contents(general, METHODOLOGY_DISCLOSURES if rows else None))
        for method in METHODS:
            method_block(method, doc.find(method_section(method.key)))
        for section in general:
            general_section(section)
        if rows:
            disclosures_block(rows)
