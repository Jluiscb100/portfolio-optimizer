"""At phone width no table loses a header or a column the others keep (merge H, T01).

The statistics table hides its Name column on phones. It once did so by position
(`th:nth-child(2)`), and the Inputs tables, which share a class with it, lost their own second
header while their cells stayed: every covariance column then sat under the wrong ticker. The
stylesheet is read as text (no browser here): the selectors that set `display: none` inside the
`max-width` media queries (the phone one and every other) must not be positional, and, for
every table the app builds, the visible header cells must equal the visible cells of every body row.
"""

import re
from html.parser import HTMLParser

from test_app_smoke import (
    STYLE_FILE,
    no_network,  # noqa: F401  (autouse: no Yahoo, fresh app modules and caches for every test)
    run_app,
)

NARROW = re.compile(r"@media[^{]*max-width")  # every max-width query, not only the phone one
POSITIONAL = re.compile(r":(nth-[\w-]+|first-child|last-child|first-of-type|last-of-type|only-)")
COMPOUND = re.compile(r"^([a-z]+)?((?:\.[\w-]+)*)$")


def rules(css: str, narrow: bool = False):
    """(selector text, declarations, inside a max-width media query) for every style rule,
    nested at-rules included. Each block is read on its own, by its braces."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found, i = [], 0
    while i < len(css):
        j = css.find("{", i)
        if j == -1:
            break
        head, depth, k = css[i:j].strip(), 1, j + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        body = css[j + 1 : k - 1]
        if head.startswith("@"):
            found += rules(body, narrow or bool(NARROW.match(head)))
        else:
            found.append((head, body, narrow))
        i = k
    return found


def hidden_selectors() -> list[str]:
    hiding = re.compile(r"display:\s*none")
    return [
        s.strip()
        for head, body, narrow in rules(STYLE_FILE.read_text(encoding="utf-8"))
        if narrow and hiding.search(body)
        for s in head.split(",")
    ]


def parse_chain(selector: str) -> list[tuple[str | None, set[str]]]:
    """A descendant chain of tag.class.class compounds, nothing else: anything more complex
    is refused loudly rather than skipped."""
    chain = []
    for part in selector.split():
        m = COMPOUND.match(part)
        assert m, f"selector too complex for this test: {selector!r}"
        chain.append((m.group(1), {c for c in m.group(2).split(".") if c}))
    return chain


class Node:
    def __init__(self, tag, classes, parent):
        self.tag, self.classes, self.parent = tag, classes, parent

    def path(self):
        node, out = self, []
        while node:
            out.append(node)
            node = node.parent
        return out[::-1]


class Tables(HTMLParser):
    """Each table as (its node, [(row kind, [cell nodes])])."""

    def __init__(self):
        super().__init__()
        self.stack, self.tables, self.row = [], [], None

    def handle_starttag(self, tag, attrs):
        classes = set(dict(attrs).get("class", "").split())
        node = Node(tag, classes, self.stack[-1] if self.stack else None)
        if tag in ("br", "img", "input"):
            return
        self.stack.append(node)
        if tag == "table":
            self.tables.append((node, []))
        elif tag == "tr":
            kind = "head" if any(n.tag == "thead" for n in node.path()) else "body"
            self.row = (kind, [])
            self.tables[-1][1].append(self.row)
        elif tag in ("th", "td") and self.row is not None:
            self.row[1].append(node)

    def handle_endtag(self, tag):
        while self.stack and self.stack[-1].tag != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()
        if tag == "tr":
            self.row = None


def matches(node: Node, chain) -> bool:
    def fits(n, compound):
        tag, classes = compound
        return (tag is None or n.tag == tag) and classes <= n.classes

    if not fits(node, chain[-1]):
        return False
    ancestors = node.path()[:-1]
    for compound in reversed(chain[:-1]):
        while ancestors and not fits(ancestors[-1], compound):
            ancestors.pop()
        if not ancestors:
            return False
        ancestors.pop()
    return True


def test_nothing_is_hidden_on_phones_by_position():
    selectors = hidden_selectors()
    assert selectors, "no display: none found in the max-width media queries: parser broken?"
    positional = [s for s in selectors if POSITIONAL.search(s)]
    assert not positional, f"hidden by position in a max-width query: {positional}"


def app_tables() -> list[str]:
    """Every table the app sends on the example page, from all the markdown it builds."""
    at = run_app()
    return [m.value for m in at.markdown if "<table" in m.value]


def test_at_phone_width_every_tables_headers_match_its_columns():
    chains = []
    for s in hidden_selectors():
        if re.search(r"\b(th|td|tr|thead|tbody)\b|po-table", s):
            assert not POSITIONAL.search(s) and not re.search(r"[:\[>+~#]", s), s
            chains.append(parse_chain(s))
    assert chains, "no table selector among the hidden ones: parser broken?"

    seen = 0
    for markup in app_tables():
        parser = Tables()
        parser.feed(markup)
        for table, rows in parser.tables:
            seen += 1
            visible = [
                (kind, sum(1 for c in cells if not any(matches(c, ch) for ch in chains)))
                for kind, cells in rows
            ]
            heads = [n for kind, n in visible if kind == "head"]
            assert len(heads) == 1 and heads[0] > 0, table.classes
            bodies = {n for kind, n in visible if kind == "body"}
            assert bodies == {heads[0]}, (sorted(table.classes), heads, bodies)
    assert seen >= 8, f"only {seen} tables found on the page"


def test_the_names_header_has_its_own_class_and_the_inputs_tables_do_not():
    markups = "\n".join(app_tables())
    assert markups.count("po-table__name-head") == 1
    assert 'class="po-table po-table--data po-table--covariance"' in markups
