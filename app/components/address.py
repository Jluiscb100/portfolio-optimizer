"""The page address: the visitor's selection as query parameters, so a selection can be shared
by link and survives a reload.

The app owns the address (Streamlit's own binding of widgets to it is not used: it takes an
invalid value in silence and a number off the slider's steps as it comes). Each run of Home.py:

1. `read()`, before any widget: when the address is not the one this session last wrote (a
   first load with parameters, Back or Forward), every value is parsed and checked and the
   controls' session keys are set from it. An absent parameter means the default; so does one
   that cannot be used, and its name is kept for a notice (`dropped()`). Unless a control
   changed since the last run ended (T02): a click made while the previous run was still
   drawing carries the browser's old address, which is not navigation, so the control wins
   and `write()` then writes its address.
2. The widgets are drawn as always, from those keys.
3. `write()`, after the widgets: the query for the selection now on screen is written once, if
   it differs, keeping every parameter this app does not own.

One value can only be judged late: a chosen volatility, whose range is known once the prices
are loaded and the frontier is computed. `read()` takes any volatility on the slider's steps;
the Comparison tab goes back to its default when the range does not hold it, as it does for a
visitor's own choice, and `dropped()`, asked after the results are drawn, then names it too.

PARAMS is the one table. A parameter is its name, how its text is parsed, how its value is
written, and how it is read from and put into the session; adding one is adding a row. A value
at its default is left out, so the ready-made example has a clean address. The address only
selects inputs: every number on screen is still computed by the package from them.

The links to the Methodology tab ("Learn more", the footer's) are addresses too:
`methodology_links()` gives, for each section, the address of the selection on screen with that
tab open, so following one in the same browser tab loses nothing the address holds.

An address is untrusted text. A parser returns a value its control could have produced or
raises ValueError; a number must be on its slider's own steps, so the cached results are keyed
exactly as when the slider gave it. No raw value is ever shown. The assets are the one text a
visitor may also type: an entry is kept only if it looks like a ticker (`sidebar.clean_tickers`,
the same check as for typed ones); the rest are counted for a notice and never looked up or
shown. The tickers kept go on to the data layer's checks, and here a link differs from typed
input: a word with a ticker's shape is still someone else's word, so the assets of a link that
the data layer drops are taken out of the selection before anything is drawn and only counted
(Home.py, `screen_assets`), where the visitor's own is named with the reason once, on the run
that takes it out of the asset box (H07); so neither is ever written into the address or a
link. Nothing is dropped for good when Yahoo gave no answer for the selection as a whole:
every asset stays (`PriceData.unanswered`). The address keeps them; a link's are held back
from the page, still unnamed, and the visitor's own stays in the box and is named in the data
notes. After a partial answer an asset with no prices was retried once and is dropped like any
other.
"""

import copy
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from urllib.parse import urlencode

import streamlit as st

import cache
import labels
from components import selection, sidebar, tab_comparison, tab_returns, tabs
from optimizer.data import DEFAULT_PRESET
from optimizer.methods import METHODS

WRITTEN = "po-address"  # session key: this app's parameters as the session last wrote them
DROPPED = "po-address-dropped"  # session key: names of the parameters a read could not use
TARGET_READ = "po-address-target"  # session key: the chosen volatility this run's read took
ENDED = "po-address-ended"  # session key: every control's value as the last run ended with it
BOOKKEEPING = {WRITTEN, DROPPED, TARGET_READ, ENDED}
PLAIN = (str, int, float, bool, date, list, tuple, type(None))  # what a control's value is


@dataclass(frozen=True)
class Param:
    name: str  # as written in the address
    parse: Callable[[str], object]  # the value for a text, or ValueError
    show: Callable[[object], str]  # the text for a value
    get: Callable[[], object]  # the value on screen now, or None when the address leaves it out
    put: Callable[[object], None]  # set the control; None means its default


# Parsers. Each takes the raw text and gives back a value the control could have produced.


NUMBER_MAX = 12  # characters in a number: twice what any slider value needs ("1000.0")


def on_grid(raw: str, low: float, high: float, step: float) -> Decimal:
    """A number a slider with these limits and step can give, written in plain digits with at
    most one point: no sign, no exponent, no spaces, and nothing rounded on the way in. A
    longer number than NUMBER_MAX is refused before any arithmetic: Decimal keeps 28 digits,
    and beyond them a value off the steps would be rounded onto one."""
    if len(raw) > NUMBER_MAX or not (raw.isascii() and raw.replace(".", "", 1).isdigit()):
        raise ValueError
    value, low, high, step = (Decimal(str(n)) for n in (raw, low, high, step))
    if not low <= value <= high or (value - low) % step:
        raise ValueError
    return value


def parse_rf(raw: str) -> float:
    return float(on_grid(raw, sidebar.RF_MIN, sidebar.RF_MAX, sidebar.RF_STEP))


def parse_cap(raw: str) -> int:
    return int(on_grid(raw, sidebar.CAP_MIN, sidebar.CAP_MAX, sidebar.CAP_STEP))


PERIOD_CODES = {
    label: f"{years}y" if years else "dates" for label, years in sidebar.PERIODS.items()
}


def parse_period(raw: str) -> str:
    """The period's label on screen for its code in the address ("3y", "dates")."""
    periods = [label for label, code in PERIOD_CODES.items() if code == raw]
    if not periods:
        raise ValueError
    return periods[0]


def parse_date(raw: str) -> date:
    day = date.fromisoformat(raw)  # ValueError for anything that is not a date
    if (
        not sidebar.EARLIEST <= day <= sidebar.last_price_day(date.today())
    ):  # the date boxes' own limits
        raise ValueError
    return day


def parse_methods(raw: str) -> list[str]:
    """The ticked methods, in the order of METHODS: every key known, and at least one."""
    known = [m.key for m in METHODS]
    asked = set(raw.replace(",", " ").split())
    if not asked or not asked <= set(known):
        raise ValueError
    return [key for key in known if key in asked]


def parse_covariance(raw: str) -> str:
    if raw not in sidebar.COVARIANCE:
        raise ValueError
    return raw


def parse_on(raw: str) -> bool:
    """A layer's checkbox, ticked: the only value written for it."""
    if raw != "1":
        raise ValueError
    return True


AUTO = "auto"  # the chosen volatility while its slider follows the default
# No volatility slider reaches this many percent. The real limits depend on the assets and are
# checked when the slider is drawn; this one only keeps the text a number of ordinary size.
TARGET_CEILING = 1000


def parse_target(raw: str) -> str | int:
    """AUTO, or a volatility in slider steps for a percent on the slider's steps."""
    if raw == AUTO:
        return AUTO
    percent = on_grid(raw, 0, TARGET_CEILING, 1 / tab_comparison.STEPS_PER_POINT)
    return int(percent * tab_comparison.STEPS_PER_POINT)


def show_target(value: str | int) -> str:
    """A percent with the decimals volatility is printed with ("15.2"), or AUTO."""
    if value == AUTO:
        return AUTO
    return f"{value / tab_comparison.STEPS_PER_POINT:.{tab_comparison.DECIMALS}f}"


# The controls' session keys: what is on screen now, and how a value from the address is set.


def keyed(key: str, default: Callable[[], object]):
    """get and put for a control whose session key holds its value and whose default is fixed
    for the visit."""

    def get():
        value = st.session_state[key]
        return None if value == default() else value

    def put(value) -> None:
        st.session_state[key] = default() if value is None else value

    return get, put


def get_assets():
    """The assets in the box. An asset the data layer dropped for good was taken out of the box
    before it was drawn (Home.py, `screen_assets`), so a reload, Back and the app's own links
    carry only what is used."""
    tickers = st.session_state["assets"]
    return None if tickers == DEFAULT_PRESET else list(tickers)


def put_assets(tickers) -> None:
    sidebar.hold_assets(list(DEFAULT_PRESET) if tickers is None else tickers)


def get_period():
    """The period in the address's one parameter: the quick period, or exact dates (a checkbox
    on screen); None for the default."""
    if st.session_state[sidebar.EXACT_KEY]:
        return sidebar.EXACT_DATES
    period = st.session_state["period"]
    return None if period == sidebar.DEFAULT_PERIOD else period


def put_period(value) -> None:
    exact = value == sidebar.EXACT_DATES
    st.session_state[sidebar.EXACT_KEY] = exact
    if not exact:
        st.session_state["period"] = sidebar.DEFAULT_PERIOD if value is None else value


def dated(key: str):
    """get and put for a date box, which exists only on exact dates. With nothing put, the box
    opens on its own default; its date is always written, so a link means the same days
    whenever it is opened."""

    def get():
        return st.session_state[key] if st.session_state[sidebar.EXACT_KEY] else None

    def put(day) -> None:
        if day is None:
            st.session_state.pop(key, None)
        else:
            st.session_state[key] = day

    return get, put


def get_cap():
    """The cap only once the visitor has chosen one; until then it follows the number of
    assets (sidebar.model_controls)."""
    return st.session_state["max_weight"] if st.session_state.get("cap_chosen") else None


def put_cap(percent) -> None:
    st.session_state["cap_chosen"] = percent is not None
    if percent is not None:
        st.session_state["max_weight"] = percent


def get_methods():
    chosen = selection.selected_methods()
    return None if len(chosen) == len(METHODS) else chosen


def layer(name: str):
    """get and put for a layer's checkbox: the visitor's own choice, so the capital market
    line held on beside a mix with cash is not written as theirs."""

    def get():
        return True if tab_comparison.layer_chosen(name) else None

    def put(on) -> None:
        tab_comparison.choose_layer(name, on is not None)

    return get, put


def get_target():
    """Left out while "Choose a volatility" is off; AUTO until the visitor moves the slider,
    and again when the Comparison tab has put a choice outside the range back to the default."""
    if not tab_comparison.layer_chosen("target"):
        return None
    steps = tab_comparison.target_chosen()
    return AUTO if steps is None else steps


def put_target(value) -> None:
    tab_comparison.choose_layer("target", value is not None)
    tab_comparison.choose_target(None if value in (None, AUTO) else value)


LOG = "log"  # the growth chart's scale while "Log scale" is ticked; linear is left out


def parse_scale(raw: str) -> bool:
    if raw != LOG:
        raise ValueError
    return True


def get_scale():
    return True if tab_returns.log_chosen() else None


def put_scale(on) -> None:
    tab_returns.choose_log(on is not None)


def get_tab():
    name = tabs.open_tab()
    return None if name == tabs.FIRST_TAB else name


DATES = ("from", "to")  # read only on exact dates

PARAMS = [
    Param("assets", lambda raw: sidebar.clean_tickers([raw]), " ".join, get_assets, put_assets),
    Param("period", parse_period, PERIOD_CODES.get, get_period, put_period),
    Param("from", parse_date, date.isoformat, *dated("start")),
    Param("to", parse_date, date.isoformat, *dated("end")),
    Param(
        "rf",
        parse_rf,
        "{:g}".format,
        *keyed("rf", lambda: sidebar.default_rf(cache.risk_free())),
    ),
    Param("cap", parse_cap, str, get_cap, put_cap),
    Param("methods", parse_methods, " ".join, get_methods, selection.choose),
    Param(
        "cov", parse_covariance, str, *keyed("covariance", lambda: next(iter(sidebar.COVARIANCE)))
    ),
    Param("cloud", parse_on, lambda on: "1", *layer("cloud")),
    Param("line", parse_on, lambda on: "1", *layer("line")),
    Param("single", parse_on, lambda on: "1", *layer("single")),
    Param("target", parse_target, show_target, get_target, put_target),
    Param("scale", parse_scale, lambda on: LOG, get_scale, put_scale),
    Param("tab", tabs.named, str.lower, get_tab, tabs.open_on),
]


def parse(params: Mapping[str, str]) -> tuple[dict[str, object], list[str]]:
    """The usable values by parameter name, and the names of those that could not be used.

    The dates are read only on exact dates, and must be in order by the app's own rule (start
    before end); a date left out counts as the date box's default.
    """
    found, unusable = {}, []

    def exact() -> bool:
        return found.get("period") == sidebar.EXACT_DATES

    for param in PARAMS:  # the period comes before the dates
        if param.name not in params or (param.name in DATES and not exact()):
            continue
        try:
            found[param.name] = param.parse(params[param.name])
        except ValueError:
            unusable.append(param.name)
    if exact():
        today = date.today()
        if found.get("from", sidebar.default_start(today)) >= found.get(
            "to", sidebar.last_price_day(today)
        ):
            unusable += [name for name in DATES if found.pop(name, None)]
    return found, unusable


def query(selection_now: dict[str, object]) -> dict[str, str]:
    """The address's parameters for a selection, in the table's order."""
    return {p.name: p.show(selection_now[p.name]) for p in PARAMS if p.name in selection_now}


def owned() -> dict[str, list[str]]:
    """This app's parameters as the address has them now."""
    return {p.name: st.query_params.get_all(p.name) for p in PARAMS if p.name in st.query_params}


def controls() -> dict[str, object]:
    """Every control's value in the session now: any key with a plain value, the app's own
    bookkeeping apart. Not only the controls the address owns: any change is the visitor's.
    Keyed buttons are in it too (their value is True on the run their click starts): a keyed
    button that stayed on screen with a True value would read as a change on every run. The
    count of presses on the period already selected (sidebar.PERIOD_PRESSES) is in it on
    purpose: it is what makes such a press a change (C02)."""
    return {
        key: copy.deepcopy(value)
        for key, value in st.session_state.items()
        if key not in BOOKKEEPING and isinstance(value, PLAIN)
    }


def control_changed() -> bool:
    """Whether a control holds a value other than the one the last run ended with: the visitor
    changed it, and this run was started by that change. Compared with what the last run ended
    with (`write()` keeps it), never with what `read()` sets. False on a session's first run."""
    ended = st.session_state.get(ENDED)
    if ended is None:
        return False
    # A key the snapshot lacks is a control drawn since (a run stopped early took the snapshot
    # before the widgets existed): a value there is the visitor's.
    return any(key not in ended or ended[key] != value for key, value in controls().items())


def read() -> None:
    """Step 1, before any widget. A clean address on a first load needs no reading, and a run
    started by a control's change takes nothing from the address: Streamlit sends the address
    the browser had when the control was clicked, which can be one run behind (T02)."""
    incoming = owned()
    if incoming == st.session_state.get(WRITTEN, {}) or control_changed():
        return
    latest = {name: values[-1] for name, values in incoming.items()}
    found, unusable = parse(latest)
    for param in PARAMS:
        param.put(found.get(param.name))
    if "assets" in latest:  # the same path as typed assets, which also counts what is refused
        sidebar.take_assets([latest["assets"]])
    sidebar.assets_arrived_by_link("assets" in latest)
    st.session_state[DROPPED] = unusable
    st.session_state[TARGET_READ] = found.get("target")
    # The snapshot and the written address as of now, so that a run stopped by a click before
    # `write()` (the slow first run of a link) still has them: the click then wins.
    st.session_state[WRITTEN] = {name: values for name, values in incoming.items()}
    st.session_state[ENDED] = controls()


def dropped() -> list[str]:
    """Names of the parameters the read of this run could not use, in the table's order; asked
    once, after the results are drawn, then forgotten. A chosen volatility that was read and
    is back on the default by now was outside this selection's range."""
    unusable = st.session_state.pop(DROPPED, [])
    asked = st.session_state.pop(TARGET_READ, None)
    if asked not in (None, AUTO) and get_target() == AUTO:
        unusable.append("target")
    return [p.name for p in PARAMS if p.name in unusable]


def on_screen() -> dict[str, object]:
    """The selection the controls hold now, by parameter name, without the defaults. Asked
    after the controls are drawn."""
    return {p.name: value for p in PARAMS if (value := p.get()) is not None}


def methodology_links(selection_now: dict[str, object] | None = None) -> dict[str, str]:
    """The address of each Methodology section, by section key, for the selection on screen
    (or the one given; an empty one is the ready-made example): that selection with the
    Methodology tab open, and the section's heading as the fragment. Asked after the sidebar's
    controls are drawn. Empty while the links are off (labels.METHODOLOGY_URL)."""
    if not labels.METHODOLOGY_URL:
        return {}
    if selection_now is None:
        selection_now = on_screen()
    opened = urlencode(query(selection_now | {"tab": labels.TAB_METHODOLOGY}))
    return {
        key: f"?{opened}#{labels.methodology_anchor(heading)}"
        for key, heading in labels.METHODOLOGY_SECTIONS.items()
    }


def tab_link(tab: str, anchor: str) -> str:
    """The address of a place on one of the tabs, for a link inside the app (the Inputs tab's
    line about the heatmap): the selection on screen with that tab open and the element with
    this id as the fragment. It is followed in the same browser tab like the Methodology
    links, and the landing script (assets/anchor.js) brings the element into view. Asked after
    the sidebar's controls are drawn."""
    return f"?{urlencode(query(on_screen() | {'tab': tab}))}#{anchor}"


def write() -> None:
    """Step 3, after the widgets: one message to the browser, and only when something changed.
    While Yahoo gave no answer for a link's assets, the address keeps the link's whole
    selection (sidebar.hold_back); the links built on the page carry the assets shown."""
    selection_now = on_screen()
    held_back = sidebar.assets_held_back()
    if held_back:
        selection_now["assets"] = held_back
    mine = {name: [shown] for name, shown in query(selection_now).items()}
    if mine != owned():
        names = {p.name for p in PARAMS}
        foreign = {k: st.query_params.get_all(k) for k in st.query_params if k not in names}
        st.query_params.from_dict(foreign | mine)
    st.session_state[WRITTEN] = mine
    st.session_state[ENDED] = controls()
