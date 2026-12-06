"""Changing a note's wording never changes how the app shows it. Offline.

Written by the reviewer at the owner's request; independent of the other test files.

Part 1 drives the real data layer through every note it can produce, on both of the paths the
app has: `optimizer.data.get_prices` (the download and the lookup of each ticker's currency and
type are replaced, nothing else; this covers the Yahoo result, the empty result and the fallback
to the saved data) and `optimizer.data.saved_prices` (the example's first view, read from a
damaged copy of the saved prices in a temporary folder). Each result is rendered through the
real app (`app/Home.py` under Streamlit's AppTest) and the test records, for each note, whether
it landed in the quiet notice or in the alert. It then replaces every wording template in
`optimizer.data` and checks that the rendering of each note is unchanged, including when the
new text carries the phrases an older version of the app used to match, and the phrases of
today's wording, placed in notes of the opposite kind. The presentation of each template is
also compared with the table the owner approved.

Part 2 scans the source of `app/` for code that looks at the text of a note or of a package
message to decide something. It is a heuristic: see `text_tests_in` for what it can catch.
"""

import ast
import importlib
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from html import escape
from pathlib import Path
from string import Formatter

import numpy as np
import pandas as pd
import pytest
import streamlit as st
import yfinance
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
HOME = APP / "Home.py"
APP_MODULES = {"cache", "components", "charts", "labels"}

# How the app marks the two presentations (app/components/page.py, `notice`).
QUIET = "po-notice--info"
ALERT = "po-notice--alert"
# Phrases the first version of the app matched in note text to choose a presentation
# ("dates left out because", "dates removed because"), then the phrases that tell the two kinds
# apart in today's wording, which a new classifier would most likely reach for.
PHRASES_ONCE_READ_AS_QUIET = [
    "dates left out because",
    "dates removed because",
    "dates left out:",
    "date left out:",
    "removed because a price was missing",
    "Crypto is measured on stock trading days",
]
PHRASES_ONCE_READ_AS_ALERT = [
    "removed:",
    "US-dollar",
    "Could not confirm",
    "saved data",
    "Data ends on",
    "No ticker",
    "Yahoo Finance",
]
# The owner's approved table: these explain how the dates were lined up and are shown quietly;
# every other note of the data layer is an alert.
QUIET_TEMPLATES = {
    "TEXT_LEFT_OUT",
    "TEXT_LEFT_OUT_CRYPTO",
    "TEXT_GAPS",
    "TEXT_CRYPTO",
    "TEXT_MOVE",  # the one-day move note: INFO, shown like the others (owner, 2 Dec)
}


def data_module():
    """The `optimizer.data` the app will import (looked up late on purpose)."""
    return importlib.import_module("optimizer.data")


def wording_templates() -> dict[str, str]:
    """Every wording constant of the data layer: REMOVED, REASON_*, REJECT_REASON, TEXT_*."""
    return {
        name: value
        for name, value in vars(data_module()).items()
        if isinstance(value, str)
        and (name == "REMOVED" or name.startswith(("REASON_", "REJECT_", "TEXT_")))
    }


def fields(template: str) -> str:
    """The template's placeholders, kept so that `.format` still works after rewording."""
    parts = []
    for _, name, spec, _ in Formatter().parse(template):
        if name is not None:
            parts.append("{" + name + (":" + spec if spec else "") + "}")
    return " ".join(parts)


def tag(name: str) -> str:
    return f"[{name}]"


# --- The scenarios: one per group of notes -------------------------------------------------


@dataclass
class Scenario:
    name: str
    tickers: list[str]
    start: date
    end: date
    download: object  # (tickers, start, end) -> DataFrame, or raises; unused on the saved path
    # (quote currency, quote type) per ticker, as optimizer.data.quote_info returns them.
    info: dict[str, tuple[str | None, str | None]] = field(default_factory=dict)
    expects: tuple[str, ...] = ()  # templates this scenario must exercise
    # False: through get_prices, as after "Use the latest prices" or any other selection.
    # True: through saved_prices, as on the example's first view.
    saved_path: bool = False


def failing_download(tickers, start, end):
    raise ConnectionError("no network in tests")


def business_days(start: date, end: date) -> pd.DatetimeIndex:
    return pd.bdate_range(start, end)


def walks(index: pd.DatetimeIndex, tickers: list[str]) -> pd.DataFrame:
    """A different, fixed price path per ticker, so the methods have something to solve."""
    steps = np.random.default_rng(7).normal(0.0005, 0.01, (len(index), len(tickers)))
    return pd.DataFrame(100 * np.cumprod(1 + steps, axis=0), index=index, columns=tickers)


def removals_download(tickers, start, end):
    """Good prices for most; two tickers empty (one Yahoo knows, one a typo), one late, one with
    gaps; data ends early."""
    index = business_days(start, end - timedelta(days=40))
    frame = walks(index, tickers)
    frame["NOPRICE"] = float("nan")
    frame["TYPO"] = float("nan")
    frame.loc[index[: len(index) // 2], "LATE"] = float("nan")
    frame.loc[index[5::5], "GAPPY"] = float("nan")
    return frame


def calendar_download(extra_days: int, gaps: int):
    """The last ticker trades on `extra_days` Saturdays the others do not; the first misses
    `gaps` weekdays."""

    def download(tickers, start, end):
        index = business_days(start, end)
        saturdays = pd.date_range(start, end, freq="W-SAT")[:extra_days]
        frame = walks(index.union(saturdays), tickers)
        frame.loc[saturdays, tickers[:-1]] = float("nan")
        frame.loc[index[10 : 10 + gaps], tickers[0]] = float("nan")
        return frame

    return download


def every_day_download(tickers, start, end):
    """Prices on every calendar day for the last ticker, on weekdays only for the others."""
    days = pd.date_range(start, end)
    frame = walks(days, tickers)
    frame.loc[days[days.day_of_week >= 5], tickers[:-1]] = float("nan")
    return frame


def big_move_download(tickers, start, end):
    """The second ticker doubles in one day and the third halves in another."""
    index = business_days(start, end)
    frame = walks(index, tickers)
    frame.loc[index[100:], tickers[1]] *= 2.0
    frame.loc[index[200:], tickers[2]] *= 0.5
    return frame


def damaged_saved_prices(path: Path) -> None:
    """A copy of the saved prices where HD misses one day in ten, KO two days, and WMT the
    last ten: saved_prices then removes HD, leaves dates out and ends early."""
    frame = pd.read_csv(data_module().SNAPSHOT_PATH, index_col=0, parse_dates=True)
    frame.loc[frame.index[::10], "HD"] = float("nan")
    frame.loc[frame.index[[-300, -200]], "KO"] = float("nan")
    frame.loc[frame.index[-10:], "WMT"] = float("nan")
    frame.to_csv(path)


def scenarios() -> list[Scenario]:
    data = data_module()
    saved = pd.read_csv(data.SNAPSHOT_PATH, index_col=0, parse_dates=True).index
    first, last = saved[0].date(), saved[-1].date()
    start, end = date(2024, 1, 1), date(2025, 12, 31)
    year = timedelta(days=365)
    return [
        Scenario(
            "removals on the Yahoo path",
            [
                "GOOD",
                "UNSURE",
                "NOTYPE",
                "UNKNOWN",
                "NOPRICE",
                "TYPO",
                "LATE",
                "GAPPY",
                "PESO",
                "INDEX",
            ],
            start,
            end,
            removals_download,
            {
                "PESO": ("MXN", "EQUITY"),
                "INDEX": ("USD", "INDEX"),
                "UNSURE": (None, "EQUITY"),
                "NOTYPE": ("USD", None),
                "UNKNOWN": (None, None),
                "TYPO": (None, None),
            },
            (
                "REMOVED",
                "REASON_NO_PRICES_UNKNOWN",
                "REASON_NO_PRICES",  # a symbol Yahoo knows, no prices after the retry (C03)
                "TEXT_LEFT_OUT_NO_HISTORY",
                "TEXT_LEFT_OUT_MISSING",
                "REJECT_REASON",
                "REJECT_TYPE_REASON",
                "TEXT_UNCONFIRMED",
                "TEXT_UNCONFIRMED_TYPE",
                "TEXT_UNCONFIRMED_BOTH",
                "TEXT_ENDS",
            ),
        ),
        Scenario(
            "calendar notes, plural, beside a warning",
            ["AAA", "BBB", "ODD"],
            start,
            end,
            calendar_download(extra_days=3, gaps=2),
            {"BBB": (None, "EQUITY")},
            ("TEXT_LEFT_OUT", "TEXT_GAPS", "TEXT_UNCONFIRMED"),
        ),
        Scenario(
            "calendar notes, singular",
            ["AAA", "BBB", "ODD"],
            start,
            end,
            calendar_download(extra_days=1, gaps=1),
            {},
            ("TEXT_LEFT_OUT", "TEXT_GAPS"),
        ),
        Scenario(
            "saved data, with a ticker it does not cover",
            ["AAPL", "MSFT", "NOTSAVED"],
            last - 2 * year,
            last,
            failing_download,
            {},
            ("TEXT_FALLBACK", "REMOVED", "REASON_NOT_SAVED"),
        ),
        Scenario(
            "saved data starts after the requested start",
            ["AAPL"],
            first - year,
            first + year,
            failing_download,
            {},
            ("TEXT_FALLBACK", "TEXT_SAVED_STARTS", "TEXT_LEFT_OUT_NO_HISTORY", "TEXT_NO_USABLE"),
        ),
        Scenario(
            "saved data ends before the requested start",
            ["AAPL"],
            last + timedelta(days=30),
            last + year,
            failing_download,
            {},
            ("TEXT_FALLBACK", "TEXT_SAVED_ENDS", "REASON_NO_PRICES", "TEXT_NO_USABLE"),
        ),
        Scenario(
            "no prices for these tickers anywhere",
            ["NOTSAVED", "ALSONOT"],
            start,
            end,
            failing_download,
            {"ALSONOT": (None, None)},  # NOTSAVED is a symbol Yahoo knows; ALSONOT a typo
            ("TEXT_YAHOO_NONE", "TEXT_NO_ANSWER", "REMOVED", "REASON_NO_PRICES_UNKNOWN"),
        ),
        Scenario(
            "every ticker rejected, for its currency or its type",
            ["PESO", "INDEX"],
            start,
            end,
            failing_download,
            {"PESO": ("MXN", "EQUITY"), "INDEX": ("USD", "INDEX")},
            ("REMOVED", "REJECT_REASON", "REJECT_TYPE_REASON"),
        ),
        Scenario(
            "no tickers given", [" ", ""], start, end, failing_download, {}, ("TEXT_NO_TICKERS",)
        ),
        Scenario(
            "stocks and crypto together",
            ["AAA", "BBB", "COIN"],
            start,
            end,
            every_day_download,
            {"COIN": ("USD", "CRYPTOCURRENCY")},
            ("TEXT_CRYPTO",),
        ),
        Scenario(
            "crypto only, with dates left out",
            ["COINA", "COINB", "COINC"],
            start,
            end,
            calendar_download(extra_days=3, gaps=2),
            {t: ("USD", "CRYPTOCURRENCY") for t in ("COINA", "COINB", "COINC")},
            ("TEXT_LEFT_OUT_CRYPTO", "TEXT_GAPS"),
        ),
        Scenario(
            "one ticker doubles in a day and another halves",
            ["AAA", "JUMP", "DROP"],
            start,
            end,
            big_move_download,
            {},
            ("TEXT_MOVE",),
        ),
        Scenario(
            "the example's first view on damaged saved prices",
            list(data.DEFAULT_PRESET),
            first,
            last,
            failing_download,
            {},
            ("TEXT_LEFT_OUT_MISSING", "TEXT_GAPS", "TEXT_ENDS"),
            saved_path=True,
        ),
    ]


# --- Rendering one scenario through the real app -------------------------------------------

Shown = list[tuple[str, str, str]]  # (kind, text, presentation) per note, in the data's order


def forget_app_modules() -> None:
    """The app's modules bind names from the package at import; make them import again."""
    for name in [m for m in sys.modules if m.split(".")[0] in APP_MODULES]:
        del sys.modules[name]


def no_network(*args, **kwargs):
    raise ConnectionError("no network in tests")


def rendered(scenario: Scenario) -> Shown:
    """Each note of the scenario with the presentation the real app gave it.

    The notes come from the real `get_prices` or `saved_prices` with the wording currently in
    `optimizer.data`; the presentation is read from the page the real app draws for that same
    result. The app is put on the path under test (the example with or without "Use the latest
    prices") and whatever it asks for is answered with the scenario's request.
    """
    data = data_module()
    real_get_prices, real_saved_prices = data.get_prices, data.saved_prices
    calls = []

    with pytest.MonkeyPatch.context() as patch, tempfile.TemporaryDirectory() as folder:
        saved_file = Path(folder) / "prices.csv"
        if scenario.saved_path:
            damaged_saved_prices(saved_file)

        def from_yahoo(*args, **kwargs):
            calls.append("get_prices")
            return real_get_prices(scenario.tickers, scenario.start, scenario.end)

        def from_saved(tickers, years, *args, **kwargs):
            calls.append("saved_prices")
            return real_saved_prices(scenario.tickers, years, saved_file)

        patch.setattr(yfinance, "download", no_network)
        patch.setattr(yfinance, "Ticker", no_network)
        patch.setattr(data, "download_yahoo", scenario.download)
        patch.setattr(
            data,
            "quote_info",
            lambda tickers: {t: scenario.info.get(t, ("USD", "EQUITY")) for t in tickers},
        )
        patch.setattr(data, "get_prices", from_yahoo)
        patch.setattr(data, "saved_prices", from_saved)
        forget_app_modules()
        st.cache_data.clear()
        try:
            page = AppTest.from_file(str(HOME), default_timeout=60)
            if not scenario.saved_path:
                page.session_state["latest"] = True  # as after "Use the latest prices"
            page.run()
        finally:
            forget_app_modules()
            st.cache_data.clear()
        used = "saved_prices" if scenario.saved_path else "get_prices"
        assert calls == [used], f"{scenario.name}: the app called {calls}, not {used} once"
        calls.clear()
        notes = (from_saved(None, 5) if scenario.saved_path else from_yahoo()).notes
    assert not page.exception, scenario.name
    assert notes, f"{scenario.name}: the data layer produced no note"
    notices = [m.value for m in page.markdown if "po-notice" in m.value]
    result = []
    for note in notes:
        holders = [n for n in notices if escape(note.text) in n]
        assert len(holders) == 1, f"{scenario.name}: {note.text!r} is in {len(holders)} notices"
        styles = [s for s in (QUIET, ALERT) if s in holders[0]]
        assert len(styles) == 1, f"{scenario.name}: {note.text!r} has no single presentation"
        result.append((note.kind, note.text, styles[0]))
    return result


def render_all(extra=None) -> dict[str, Shown]:
    """Every scenario; with `extra`, each template is first replaced by its tag, its
    placeholders and `extra(name)`, so nothing of the original wording is left."""
    with pytest.MonkeyPatch.context() as patch:
        if extra is not None:
            data = data_module()
            for name, template in wording_templates().items():
                patch.setattr(data, name, f"{tag(name)} {extra(name)} {fields(template)}".strip())
        return {scenario.name: rendered(scenario) for scenario in scenarios()}


def presentations(shown: dict[str, Shown]) -> dict[str, list[str]]:
    return {name: [style for _, _, style in notes] for name, notes in shown.items()}


@pytest.fixture(scope="module")
def original() -> dict[str, Shown]:
    """The wording as it is in optimizer.data today."""
    return render_all()


@pytest.fixture(scope="module")
def tagged() -> dict[str, Shown]:
    """Every template reduced to its tag and its values."""
    return render_all(lambda name: "")


def templates_in(text: str) -> set[str]:
    return {name for name in wording_templates() if tag(name) in text}


def test_scenarios_cover_every_wording_template(tagged):
    """A new template in optimizer.data fails here until a scenario produces it."""
    seen = set()
    for scenario in scenarios():
        produced = templates_in(" ".join(text for _, text, _ in tagged[scenario.name]))
        missing = set(scenario.expects) - produced
        assert not missing, f"{scenario.name} no longer produces {sorted(missing)}"
        seen |= produced
    assert seen == set(wording_templates())


def test_singular_and_plural_calendar_notes_are_both_exercised(original):
    many = [text for _, text, _ in original["calendar notes, plural, beside a warning"]]
    one = [text for _, text, _ in original["calendar notes, singular"]]
    assert any("3 dates" in t for t in many) and any("2 dates" in t for t in many)
    assert sum("1 date " in t for t in one) == 2


def test_both_paths_of_the_app_are_exercised(original):
    """The example's first view (saved_prices) and every other request (get_prices) each
    show at least one quiet note and one alert."""
    for saved_path in (True, False):
        names = [s.name for s in scenarios() if s.saved_path is saved_path]
        styles = {style for name in names for _, _, style in original[name]}
        assert styles == {QUIET, ALERT}, f"saved path {saved_path}: {styles}"


def test_each_template_is_shown_as_the_owner_approved(tagged):
    """Date notes and the crypto line are quiet; every other note is an alert."""
    for notes in tagged.values():
        for _, text, style in notes:
            for name in templates_in(text):
                assert style == (QUIET if name in QUIET_TEMPLATES else ALERT), (name, text)
    assert QUIET_TEMPLATES <= set(wording_templates())


def test_presentation_follows_the_kind(original):
    """Original wording: "info" is quiet, anything else is an alert, and both occur."""
    shown = [note for notes in original.values() for note in notes]
    for kind, text, style in shown:
        assert style == (QUIET if kind == "info" else ALERT), text
    assert {kind for kind, _, _ in shown} == {"info", "warning"}
    assert {style for _, _, style in shown} == {QUIET, ALERT}


def test_rewording_every_note_never_changes_how_it_is_shown(original, tagged):
    # Which presentation each template's notes have today, to aim the misleading phrases.
    shown_as = {}
    for notes in tagged.values():
        for _, text, style in notes:
            for name in templates_in(text):
                shown_as.setdefault(name, set()).add(style)
    assert all(len(styles) == 1 for styles in shown_as.values()), shown_as

    def opposite(name):  # the phrases that used to send a note to the other presentation
        quiet_today = shown_as[name] == {QUIET}
        return " ".join(PHRASES_ONCE_READ_AS_ALERT if quiet_today else PHRASES_ONCE_READ_AS_QUIET)

    def every_phrase(name):
        return " ".join(PHRASES_ONCE_READ_AS_QUIET + PHRASES_ONCE_READ_AS_ALERT)

    wordings = {
        "only tags and values": tagged,
        "every old phrase in every note": render_all(every_phrase),
        "the old phrases of the opposite kind": render_all(opposite),
    }
    for label, reworded in wordings.items():
        for name, notes in reworded.items():
            texts = [text for _, text, _ in notes]
            assert texts != [text for _, text, _ in original[name]], "the wording did not change"
        assert presentations(reworded) == presentations(original), label


# --- The source of app/ ---------------------------------------------------------------------

# Names that hold one message, and names that hold a collection of them.
ONE_MESSAGE = {
    "note",
    "text",
    "message",
    "msg",
    "reason",
    "failure",
    "error",
    "sentence",
    "detail",
    "body",
    "line",
    "title",
    "warning",
    "short_period",
    "tip",
}
MANY_MESSAGES = {"notes", "failures", "warnings", "info", "texts", "messages", "others"}
STRING_TESTS = {
    "startswith",
    "endswith",
    "find",
    "rfind",
    "index",
    "rindex",
    "count",
    "split",
    "rsplit",
    "partition",
    "rpartition",
    "lower",
    "upper",
    "casefold",
    "removeprefix",
    "removesuffix",
    "splitlines",
}
PATTERN_MODULES = {"re", "fnmatch", "difflib", "regex"}


def package_wording() -> set[str]:
    """Names of the package's upper-case string constants that hold wording (contain a space)."""
    names = set()
    for path in (ROOT / "src" / "optimizer").rglob("*.py"):
        parts = path.relative_to(ROOT / "src").with_suffix("").parts
        module = importlib.import_module(".".join(p for p in parts if p != "__init__"))
        names |= {
            name
            for name, value in vars(module).items()
            if name.isupper() and isinstance(value, str) and " " in value
        }
    return names


def leaf(node) -> str | None:
    """`note` for the name `note`, `text` for `n.text`, `text` for `notes[0].text`."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return leaf(node.value)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "str":
        return leaf(node.args[0]) if node.args else None
    return None


def is_text(node) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def text_tests_in(source: str, wording: set[str]) -> list[str]:
    """Places where the code looks at the text of a note or message. Empty when clean.

    Catches, in one file: importing or reading a wording constant of the package; importing a
    pattern module (re, fnmatch, difflib); a string test (`startswith`, `split`, `find`, ...)
    on something named like a message; `==`, `!=`, `in` or `not in` between a message and
    anything, or between a literal string and a collection of messages; `match` on a message.
    A name counts as a message if it is in ONE_MESSAGE, is a loop variable over a collection
    in MANY_MESSAGES, or was assigned from either.

    Cannot catch: a message passed under an unrelated name through a function parameter
    (`def f(x): return "removed" in x`), text matching moved into a helper outside `app/`,
    `getattr` or `operator.contains`, or a decision taken in CSS or JavaScript. The rendering
    tests above are the real guard; this check is there to stop the obvious reintroduction.
    """
    tree = ast.parse(source)
    one, found = set(ONE_MESSAGE), []

    def message(node) -> bool:
        return leaf(node) in one

    def messages(node) -> bool:
        return leaf(node) in MANY_MESSAGES

    for _ in range(3):  # names that receive a message become messages too
        for node in ast.walk(tree):
            if isinstance(node, ast.comprehension | ast.For) and messages(node.iter):
                one |= {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
            if isinstance(node, ast.Assign) and (message(node.value) or messages(node.value)):
                names = {n.id for t in node.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
                one |= names - MANY_MESSAGES

    def report(node, what):
        found.append(f"line {node.lineno}: {what}: {ast.unparse(node)[:90]}")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            modules = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
            if {m.split(".")[0] for m in modules} & PATTERN_MODULES:
                report(node, "pattern module")
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("optimizer"):
                if {a.name for a in node.names} & wording:
                    report(node, "imports package wording")
        elif isinstance(node, ast.Attribute) and node.attr in wording:
            report(node, "reads package wording")
        elif isinstance(node, ast.Name) and node.id in wording:
            report(node, "reads package wording")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in STRING_TESTS and message(node.func.value):
                report(node, "string test on a message")
        elif isinstance(node, ast.Match) and (message(node.subject) or messages(node.subject)):
            report(node, "match on a message")
        elif isinstance(node, ast.Compare):
            sides = [node.left, *node.comparators]
            for op, left, right in zip(node.ops, sides, sides[1:], strict=False):
                if isinstance(op, ast.Eq | ast.NotEq) and (message(left) or message(right)):
                    report(node, "compares a message")
                if isinstance(op, ast.In | ast.NotIn) and (
                    message(left) or message(right) or (is_text(left) and messages(right))
                ):
                    report(node, "looks inside a message")
    return found


def test_no_file_in_app_decides_by_the_text_of_a_message():
    wording = package_wording()
    assert {"REMOVED", "TEXT_LEFT_OUT", "SHORT_PERIOD_NOTE"} <= wording
    problems = {
        str(path.relative_to(ROOT)): found
        for path in sorted(APP.rglob("*.py"))
        if (found := text_tests_in(path.read_text(encoding="utf-8"), wording))
    }
    assert not problems, problems


@pytest.mark.parametrize(
    "code",
    [
        'calendar = [n for n in notes if any(m in n.text for m in ("left out", "removed"))]',
        'for note in notes:\n    if "removed:" in note.text:\n        pass',
        'quiet = [n for n in notes if n.text.startswith("1 date")]',
        'kind = "info" if note.text.split(" ")[0].isdigit() else "alert"',
        "from optimizer.data import REJECT_REASON",
        "import optimizer.data\nx = optimizer.data.TEXT_LEFT_OUT",
        "import re",
        'if short_period == "Short period: results are less reliable.":\n    pass',
        'first = notes[0]\nif first.text != "x":\n    pass',
        'if "US-dollar" in notes:\n    pass',
        'if str(error).endswith("period."):\n    pass',
        'for reason in run.failures.values():\n    if "solved" in reason:\n        pass',
    ],
)
def test_the_source_check_catches_text_matching(code):
    assert text_tests_in(code, package_wording())


@pytest.mark.parametrize(
    "code",
    [
        'info = [n.text for n in notes if n.kind == "info"]',
        "if method.key in run.failures:\n    pass",
        "if short_period:\n    notice(short_period)",
        'text = f"<p>{escape(line)}</p>" if line else ""',
        'where = "Yahoo Finance" if source == "yahoo" else "saved data"',
        "if sorted(tickers) == sorted(DEFAULT_PRESET):\n    pass",
    ],
)
def test_the_source_check_leaves_honest_code_alone(code):
    assert not text_tests_in(code, package_wording())
