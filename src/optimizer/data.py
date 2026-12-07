"""Price data: download from Yahoo Finance, clean, fall back to the snapshot.

Data quality rules (applied identically to Yahoo and snapshot data):
1. A ticker whose first price is more than START_TOLERANCE_DAYS after the requested start
   has no full history for the window and is dropped.
2. A ticker with more than MAX_MISSING_FRACTION of missing prices is dropped.
3. The missing share in rule 2 is measured on a reference calendar: the dates on which more
   than half of the voters have a price. The voters are the tickers that passed rule 1 and are
   not crypto; if all of them are crypto, they all vote (a daily calendar). Crypto therefore
   never sets the dates: its weekend prices are not used, and the weekend move folds into the
   next common date's price-to-price return. An unknown quote type counts as not crypto.
   With exactly two voters a majority means both, so one with many gaps would cost the other
   its dates and never be dropped: instead each voter is measured on the other's dates (Monday
   to Friday only, unless both are crypto, so that a ticker of unknown type that trades every
   day does not make a stock's weekends count as gaps), and the calendar then comes from the
   voters that remain (a survivor keeps its own dates; if neither remains, from the other
   kept tickers, if any). The other tickers are measured on that calendar. With one voter, or
   three or more, nothing of this applies.
4. Dates outside the reference calendar are left out, and reference dates where a kept ticker
   has no price are removed (nothing is filled); the notes give the counts and the tickers.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

DEFAULT_PRESET = ["AAPL", "MSFT", "JNJ", "JPM", "XOM", "PG", "KO", "WMT", "UNH", "HD"]
MAX_MISSING_FRACTION = 0.05
START_TOLERANCE_DAYS = 7  # covers weekends and holidays at the start of the window
MOVE_UP, MOVE_DOWN = 1.0, -0.5  # a one-day simple return this large (or larger) gets a note
INFO = "info"  # explains how the data was lined up; no action needed
WARNING = "warning"  # changes what the user asked for, or how far to trust it

# Wording of every note. The kind of a note comes from the reason it is created for, never from
# these strings.
REMOVED = "{ticker} removed: {reason}"
REASON_NO_PRICES = "no prices returned."
# Yahoo had no prices and its lookup did not confirm the symbol: it may be a name or a typo
REASON_NO_PRICES_UNKNOWN = (
    "no prices returned. Assets go by their ticker, a short code such as TSLA for Tesla. "
    "You can look one up on Yahoo Finance."
)
# The two drops that depend on the period chosen (clean rules 1 and 2): their chip may stay in
# the box, so these notes do not say "removed".
TEXT_LEFT_OUT_NO_HISTORY = (
    "{ticker} is left out of this period: "
    "no full history (first price on {first}, the period starts on {start})."
)
TEXT_LEFT_OUT_MISSING = (
    "{ticker} is left out of this period: "
    "no price on {missing:.1%} of the trading days (limit {limit:.0%})."
)
REASON_NOT_SAVED = "the saved data only covers the example portfolio."
# A ticker Yahoo knows (its lookup answered) but whose price download had nothing in it
TEXT_NO_ANSWER = "{ticker}: Yahoo Finance sent no prices this time. Try again later."
REJECT_REASON = "this version only accepts assets quoted in US dollars."
REJECT_TYPE_REASON = (
    "only stocks, ETFs and crypto quoted in US dollars in this version; indices, futures, "
    "currency pairs and mutual funds are not supported."
)
ACCEPTED_TYPES = ("EQUITY", "ETF", "CRYPTOCURRENCY")  # Yahoo's quote types
TEXT_LEFT_OUT = (
    "{dates} left out: half or more of your stocks and ETFs had no price on {them} "
    "(prices existed for: {names})."
)
# Same note when every voter is crypto (a crypto-only selection has no stocks to name)
TEXT_LEFT_OUT_CRYPTO = (
    "{dates} left out: half or more of your assets had no price on {them} "
    "(prices existed for: {names})."
)
TEXT_CRYPTO = (
    "Crypto is measured on stock trading days; weekend moves are included in the next "
    "trading day's return."
)
TEXT_GAPS = "{dates} removed because a price was missing for: {causes}."
TEXT_NO_USABLE = "No ticker has usable prices for these dates."
TEXT_ENDS = "Data ends on {last}, before the requested end {end}."
TEXT_MOVE = (
    "{ticker} moved {move:+.1%} on {day}. A single day this large weighs heavily on its average "
    "return and volatility, and on every portfolio that holds it."
)
TEXT_UNCONFIRMED = "Could not confirm that {ticker} is quoted in US dollars."
TEXT_UNCONFIRMED_TYPE = "Could not confirm that {ticker} is a stock, an ETF or crypto."
TEXT_UNCONFIRMED_BOTH = (
    "Could not confirm that {ticker} is a stock, an ETF or crypto quoted in US dollars."
)
TEXT_NO_TICKERS = "No tickers were given."
TEXT_YAHOO_NONE = (
    "Yahoo Finance returned no prices for these tickers. Check the symbols or try again later."
)
TEXT_FALLBACK = "Yahoo Finance did not return prices, so these results come from the saved data."
TEXT_SAVED_STARTS = "The saved data starts on {first}, after the requested start."
TEXT_SAVED_ENDS = "The saved data ends on {last}, before the requested start."
RISK_FREE_PATH = Path(__file__).resolve().parents[2] / "data" / "snapshots" / "risk_free.csv"
SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "snapshots" / "preset_prices.csv"
NAMES_FILE = "preset_names.csv"  # ticker,name of the example; sits next to the saved prices


def format_day(d: date) -> str:
    """A date as the screen writes it: "9 Aug 2026" (no leading zero, so not `%-d`)."""
    return f"{d.day} {d:%b} {d.year}"


@dataclass
class Note:
    kind: str  # INFO or WARNING; the app decides how to show a note by kind only
    text: str  # the sentence shown on screen
    # The one ticker this note says was removed or dropped; None for every other note. Every
    # ticker in `PriceData.dropped` has exactly one note carrying it.
    ticker: str | None = None


@dataclass
class PriceData:
    prices: pd.DataFrame  # adjusted close, index=date, columns=tickers
    source: str  # "yahoo" or "snapshot"
    start: date
    end: date
    dropped: list[
        str
    ]  # tickers removed (no prices, no full history, too much missing data, or not a
    # US-dollar stock, ETF or crypto); the reason is in notes
    notes: list[Note]
    # Yahoo's quote type, lower-cased, of each kept ticker in column order: "equity", "etf",
    # "cryptocurrency" or "unknown" (lookup failed). {} for the empty result.
    asset_types: dict[str, str] = field(default_factory=dict)
    # The tickers in `dropped` whose lack of prices may be passing: Yahoo gave nothing at all for
    # the whole selection although it knows the symbol (its lookup answered with a currency or a
    # type). When Yahoo sent prices for other tickers, a ticker without any gets one retry on its
    # own and, if that fails too, is removed for good and is NOT listed here. A ticker whose
    # lookup also failed cannot be told from a typo and is not listed. Request order. Only from
    # `get_prices` (the saved-data path makes no lookup).
    unanswered: list[str] = field(default_factory=list)
    # Company or fund name of each kept ticker the saved names file holds (the example's tickers),
    # in column order. Yahoo's per-ticker lookup used here carries no name, so a ticker the file
    # does not hold has no entry: the name or nothing, never a guess. {} for the empty result.
    names: dict[str, str] = field(default_factory=dict)
    # The tickers in `dropped` that `clean` rule 1 (no full history for the window) or rule 2 (too
    # much missing data) removed: they depend on the period chosen, so another period may keep
    # them. Every other drop (unknown, no prices, other currency, unsupported type, not in the
    # saved data) is period-independent. A subset of `dropped`, in its order.
    period_dependent: list[str] = field(default_factory=list)


@dataclass
class RiskFreeRate:
    rate: float  # annual, as a decimal (0.0415 means 4.15%)
    as_of: date  # date of the quote
    source: str  # "yahoo" or "snapshot"


def _dates(n: int) -> str:
    return f"{n} date" if n == 1 else f"{n} dates"


def _removed(ticker: str, reason: str) -> Note:
    return Note(WARNING, REMOVED.format(ticker=ticker, reason=reason), ticker)


def _no_prices(ticker: str, looked_up: tuple[str, ...], short: bool = False) -> Note:
    """The ticker has no prices because Yahoo gave nothing for the whole selection. If Yahoo's
    lookup answered, the note says to try again later; when the download itself failed (`short`:
    a failed lookup then proves nothing) the symbol may be real, so the short removal note. Only
    otherwise can it be a name or a typo, so only then the note explains what a ticker is."""
    if ticker in looked_up:
        return Note(WARNING, TEXT_NO_ANSWER.format(ticker=ticker), ticker)
    return _removed(ticker, REASON_NO_PRICES if short else REASON_NO_PRICES_UNKNOWN)


def _missing(prices: pd.Series, dates: pd.Index) -> float:
    """Share of `dates` without a price; nothing to measure against counts as none missing."""
    return prices.loc[dates].isna().mean() if len(dates) else 0.0


def clean(
    raw: pd.DataFrame,
    tickers: list[str],
    start: date,
    unsaved: tuple[str, ...] = (),
    crypto: tuple[str, ...] = (),
    unknown: tuple[str, ...] = (),
    looked_up: tuple[str, ...] = (),
    period_dependent: list[str] | None = None,
    from_saved: bool = False,
) -> tuple[pd.DataFrame, list[str], list[Note]]:
    """Apply the data quality rules. Returns (prices, dropped, notes).

    `unsaved` lists tickers that are absent from the saved data, so their lack of prices has
    that reason instead of "no prices returned". `crypto` lists the crypto tickers, which do
    not set the calendar unless every ticker is crypto. `unknown` lists tickers whose type could
    not be looked up: they vote like stocks, but do not by themselves justify saying that crypto
    was read on the stock calendar. `looked_up` lists tickers Yahoo's lookup answered for, on
    Yahoo data only: one of them with no prices is a real symbol, so it gets the short "no
    prices returned" note, not the one that explains what a ticker is. If a list is
    given as `period_dependent`, the tickers dropped by rule 1 (no full history) or rule 2 (too
    much missing data) are appended to it, in the order of the returned `dropped`.
    `from_saved`: the prices are the saved data, whose tickers are real, so a ticker with no
    prices in the window gets the short note.
    """
    raw = raw.reindex(columns=tickers).sort_index()
    dropped, notes, eligible = [], [], []
    period = period_dependent if period_dependent is not None else []
    for t in tickers:  # rule 1, and tickers with no prices at all
        first = raw[t].first_valid_index()
        if first is None:
            if t in unsaved:
                note = _removed(t, REASON_NOT_SAVED)
            else:
                short = from_saved or t in looked_up
                note = _removed(t, REASON_NO_PRICES if short else REASON_NO_PRICES_UNKNOWN)
        elif first.date() > start + timedelta(days=START_TOLERANCE_DAYS):
            text = TEXT_LEFT_OUT_NO_HISTORY.format(
                ticker=t, first=format_day(first.date()), start=format_day(start)
            )
            note = Note(WARNING, text, t)
            period.append(t)
        else:
            eligible.append(t)
            continue
        dropped.append(t)
        notes.append(note)
    voters = [t for t in eligible if t not in crypto] or eligible
    reference = {}  # rule 3 with two voters: each is measured on the other's dates
    if len(voters) == 2:
        a, b = voters
        # weekdays only unless both are crypto: a weekend price says nothing of a stock's gaps
        days = True if all(t in crypto for t in voters) else raw.index.day_of_week < 5
        reference = {a: raw.index[raw[b].notna() & days], b: raw.index[raw[a].notna() & days]}
        survivors = [t for t in voters if _missing(raw[t], reference[t]) <= MAX_MISSING_FRACTION]
        voters = survivors or [t for t in eligible if t not in voters]
    calendar = raw.index[raw[voters].notna().sum(axis=1) * 2 > len(voters)]
    for t in eligible:  # rule 2, against the reference calendar
        missing = _missing(raw[t], reference.get(t, calendar))
        if missing > MAX_MISSING_FRACTION:
            dropped.append(t)
            period.append(t)
            text = TEXT_LEFT_OUT_MISSING.format(
                ticker=t, missing=missing, limit=MAX_MISSING_FRACTION
            )
            notes.append(Note(WARNING, text, t))
    kept = raw[[t for t in eligible if t not in dropped]]
    outside = kept[[t for t in kept.columns if t in voters]].drop(index=calendar)
    outside = outside.loc[outside.notna().any(axis=1)]
    if len(outside):
        names = ", ".join(outside.columns[outside.notna().any()])
        them = "it" if len(outside) == 1 else "them"
        template = TEXT_LEFT_OUT_CRYPTO if all(t in crypto for t in voters) else TEXT_LEFT_OUT
        text = template.format(dates=_dates(len(outside)), them=them, names=names)
        notes.append(Note(INFO, text))
    kept = kept.loc[calendar]
    complete = kept.dropna()
    if len(complete) < len(kept):
        gaps = kept.isna().sum()
        causes = ", ".join(f"{t} ({n})" for t, n in gaps[gaps > 0].items())
        dates = _dates(len(kept) - len(complete))
        notes.append(Note(INFO, TEXT_GAPS.format(dates=dates, causes=causes)))
    kept_crypto = sum(t in crypto for t in complete.columns)
    confirmed = [t for t in voters if t not in crypto and t not in unknown]
    if 0 < kept_crypto < len(complete.columns) and confirmed:  # the stock calendar is real
        notes.append(Note(INFO, TEXT_CRYPTO))
    return complete, dropped, notes


def _package(
    raw: pd.DataFrame,
    tickers: list[str],
    start: date,
    end: date,
    source: str,
    notes: list[Note],
    unsaved: tuple[str, ...] = (),
    types: dict[str, str] | None = None,
    looked_up: tuple[str, ...] = (),
) -> PriceData:
    types = types or {}
    crypto = tuple(t for t, q in types.items() if q == "cryptocurrency")
    unknown = tuple(t for t in tickers if not types.get(t))
    period_dependent: list[str] = []
    prices, dropped, clean_notes = clean(
        raw,
        tickers,
        start,
        unsaved,
        crypto,
        unknown,
        looked_up,
        period_dependent,
        source == "snapshot",
    )
    notes = notes + clean_notes
    if prices.empty:
        notes.append(Note(WARNING, TEXT_NO_USABLE))
        return PriceData(
            pd.DataFrame(), source, start, end, dropped, notes, period_dependent=period_dependent
        )
    prices.index = pd.DatetimeIndex(prices.index).tz_localize(None).normalize().as_unit("ns")
    prices.index.name = "Date"
    prices.columns.name = None
    if prices.index[-1].date() < end - timedelta(days=START_TOLERANCE_DAYS):
        text = TEXT_ENDS.format(last=format_day(prices.index[-1].date()), end=format_day(end))
        notes.append(Note(WARNING, text))
    unlooked = "equity" if source == "snapshot" else "unknown"  # saved tickers are stocks
    asset_types = {t: types.get(t) or unlooked for t in prices.columns}
    return PriceData(
        prices,
        source,
        prices.index[0].date(),
        prices.index[-1].date(),
        dropped,
        notes,
        asset_types,
        period_dependent=period_dependent,
    )


def download_yahoo(tickers: list[str], start: date, end: date) -> pd.DataFrame:
    """Daily adjusted closes from Yahoo Finance; `end` is inclusive."""
    import yfinance as yf  # here, not at the top: the saved-data paths never load it (slow)

    raw = yf.download(
        tickers,
        start=start.isoformat(),
        end=(end + timedelta(days=1)).isoformat(),  # yfinance treats end as exclusive
        auto_adjust=True,
        progress=False,
    )
    if raw.empty:  # yfinance returns an empty frame, not an error, when it cannot connect
        return pd.DataFrame()
    return raw["Close"]


def quote_info(tickers: list[str]) -> dict[str, tuple[str | None, str | None]]:
    """(quote currency, quote type) of each ticker as reported by Yahoo; None when unknown."""

    import yfinance as yf

    def one(ticker: str) -> tuple[str | None, str | None]:
        try:
            info = yf.Ticker(ticker).fast_info
            return info["currency"], info["quoteType"]
        except Exception:  # a typo or a network failure: the download rules will report it
            return None, None

    with ThreadPoolExecutor(max_workers=10) as pool:
        return dict(zip(tickers, pool.map(one, tickers), strict=True))


def download_names(tickers: list[str]) -> dict[str, str]:
    """Long name of each ticker from Yahoo's full lookup (one request each); used only by the
    snapshot refresh script, never while the app runs."""
    import yfinance as yf

    return {t: (yf.Ticker(t).info.get("longName") or "").strip() for t in tickers}


def _saved_names(columns, prices_path: Path) -> dict[str, str]:
    """Names of `columns` that the names file next to `prices_path` holds, in column order."""
    path = prices_path.with_name(NAMES_FILE)
    if not path.exists():
        return {}
    saved = pd.read_csv(path, index_col=0)["name"].dropna()
    return {t: saved[t] for t in columns if t in saved.index and saved[t].strip()}


def _normalise(tickers: list[str]) -> list[str]:
    return list(dict.fromkeys(t.strip().upper() for t in tickers if t.strip()))


def load_snapshot(start: date, end: date, path: Path = SNAPSHOT_PATH) -> pd.DataFrame:
    raw = pd.read_csv(path, index_col=0, parse_dates=True)
    return raw.loc[pd.Timestamp(start) : pd.Timestamp(end)]


def saved_prices(tickers: list[str], years: int, path: Path = SNAPSHOT_PATH) -> PriceData:
    """The last `years` years of the saved prices, with no Yahoo call of any kind.

    This is the planned path for the ready-made example, not a fallback, so it carries no
    "Yahoo did not return prices" note. The window ends on the saved file's last date and starts
    `years` calendar years earlier (`end - pd.DateOffset(years=years)`, the rule the app uses
    for its quick periods). The cleaning and packaging are those of the snapshot path of
    `get_prices`: tickers are stripped, upper-cased and de-duplicated, columns follow the request,
    `start` and `end` are the actual data dates, and `source` is "snapshot".

    Raises ValueError, never a partial result, if no ticker is given, a ticker is not in the saved
    data, or the saved data starts more than START_TOLERANCE_DAYS after the window start.
    """
    tickers = _normalise(tickers)
    if not tickers:
        raise ValueError(TEXT_NO_TICKERS)
    raw = pd.read_csv(path, index_col=0, parse_dates=True)
    absent = [t for t in tickers if t not in raw.columns]
    if absent:
        raise ValueError(f"Not in the saved data: {', '.join(absent)}.")
    end = raw.index[-1].date()
    start = (pd.Timestamp(end) - pd.DateOffset(years=years)).date()
    if raw.index[0].date() > start + timedelta(days=START_TOLERANCE_DAYS):
        raise ValueError(
            f"The saved data starts on {format_day(raw.index[0].date())}, "
            f"so it does not cover {years} years."
        )
    window = raw.loc[pd.Timestamp(start) : pd.Timestamp(end)]
    result = _package(window, tickers, start, end, "snapshot", [])  # no lookup: all "equity"
    result.notes += _move_notes(result.prices)
    result.names = _saved_names(result.prices.columns, path)
    return result


def _move_notes(prices: pd.DataFrame) -> list[Note]:
    """One INFO note per asset whose cleaned prices move +100% or more, or -50% or less, in a
    day, for its largest such move; nothing is removed."""
    returns = prices.pct_change()
    big = returns.where((returns >= MOVE_UP) | (returns <= MOVE_DOWN))
    notes = []
    for t in big.columns[big.notna().any()]:
        day = big[t].abs().idxmax()
        text = TEXT_MOVE.format(ticker=t, move=big.at[day, t], day=format_day(day.date()))
        notes.append(Note(INFO, text))
    return notes


def get_prices(
    tickers: list[str], start: date, end: date, snapshot_path: Path = SNAPSHOT_PATH
) -> PriceData:
    """Prices for the tickers and the exact window, with the source and the dates used.

    Tickers are stripped, upper-cased and de-duplicated (first-seen order kept). If Yahoo fails
    or has nothing for any ticker, the saved snapshot is used and `source` is "snapshot", but
    only if at least one requested ticker is in the saved data; otherwise the result is empty
    with `source` "yahoo".

    Only stocks (including ADRs and REITs), ETFs and US-dollar crypto are accepted. A ticker
    whose Yahoo quote type is known and is not equity, ETF or cryptocurrency (index, future,
    currency pair, mutual fund and so on), or whose quote currency is known and is not USD, is
    dropped with one note (the type reason wins if both apply) and never downloaded. If the
    lookup fails for a ticker, it is not rejected on that basis and a warning says so.

    When no ticker survives, `prices` is an empty frame of shape (0, 0), `start` and `end` are
    the requested dates, and `dropped` and `notes` say why. Test `prices.empty`.
    """
    tickers = _normalise(tickers)
    if not tickers:
        return PriceData(pd.DataFrame(), "yahoo", start, end, [], [Note(WARNING, TEXT_NO_TICKERS)])
    requested = tickers
    clean_info = {
        t: ((c or "").strip().upper(), (q or "").strip().upper())
        for t, (c, q) in quote_info(tickers).items()
    }
    rejected, reject_notes = [], []
    for t in tickers:
        currency, quote_type = clean_info[t]
        if quote_type and quote_type not in ACCEPTED_TYPES:  # the type is checked first
            reason = REJECT_TYPE_REASON
        elif currency and currency != "USD":
            reason = REJECT_REASON
        else:
            continue
        rejected.append(t)
        reject_notes.append(_removed(t, reason))
    tickers = [t for t in tickers if t not in rejected]
    if not tickers:
        return PriceData(pd.DataFrame(), "yahoo", start, end, rejected, reject_notes)
    types = {t: q.lower() for t, (_, q) in clean_info.items() if q}
    looked_up = tuple(t for t in tickers if any(clean_info[t]))  # Yahoo knows the symbol
    result = _prices_for(tickers, start, end, snapshot_path, types, looked_up)
    removed = set(rejected + result.dropped)
    result.dropped = [t for t in requested if t in removed]
    result.period_dependent = [t for t in result.dropped if t in result.period_dependent]
    no_answer = set(result.unanswered)  # _prices_for lists them only when Yahoo gave nothing at all
    result.unanswered = [
        t for t in result.dropped if t in no_answer and any(clean_info[t])
    ]  # the lookup answered: Yahoo knows the symbol
    result.notes = reject_notes + result.notes
    if result.source == "yahoo":  # the saved data is all USD stocks, so no doubt arises there
        for t in result.prices.columns:
            currency, quote_type = clean_info[t]
            if not currency and not quote_type:
                result.notes.append(Note(WARNING, TEXT_UNCONFIRMED_BOTH.format(ticker=t)))
            elif not currency:
                result.notes.append(Note(WARNING, TEXT_UNCONFIRMED.format(ticker=t)))
            elif not quote_type:
                result.notes.append(Note(WARNING, TEXT_UNCONFIRMED_TYPE.format(ticker=t)))
    result.notes += _move_notes(result.prices)
    result.names = _saved_names(result.prices.columns, snapshot_path)
    return result


def _prices_for(
    tickers: list[str],
    start: date,
    end: date,
    snapshot_path: Path = SNAPSHOT_PATH,
    types: dict[str, str] | None = None,
    looked_up: tuple[str, ...] = (),
) -> PriceData:
    failed = False
    try:
        raw = download_yahoo(tickers, start, end)
    except Exception:  # any download failure means "use the snapshot"
        raw, failed = pd.DataFrame(), True
    if not raw.dropna(how="all").empty:
        # Yahoo answered for others, so a ticker without prices gets one retry on its own; if it
        # still has none it is removed for good (nothing here is a passing failure).
        for t in tickers:
            if t in raw.columns and raw[t].notna().any():
                continue
            try:
                again = download_yahoo([t], start, end)
                if t in again.columns and again[t].notna().any():
                    raw = raw.drop(columns=t, errors="ignore").join(again[t], how="outer")
            except Exception:  # no prices, as the first time
                continue
        return _package(raw, tickers, start, end, "yahoo", [], types=types, looked_up=looked_up)

    saved = load_snapshot(start, end, snapshot_path)
    known = [t for t in tickers if t in saved.columns]
    if not known:  # nothing to fall back on: a typo or a ticker outside the example portfolio
        notes = [Note(WARNING, TEXT_YAHOO_NONE)]
        # A download that raised and a lookup that answered for nothing: Yahoo is not answering,
        # so a failed lookup proves nothing about the symbol (it may be a real ticker).
        outage = failed and not looked_up
        notes += [_no_prices(t, looked_up, short=outage) for t in tickers]
        return PriceData(pd.DataFrame(), "yahoo", start, end, tickers, notes, unanswered=tickers)

    notes = [Note(WARNING, TEXT_FALLBACK)]
    if not saved.empty and saved.index[0].date() > start + timedelta(days=START_TOLERANCE_DAYS):
        first = saved.index[0].date()
        notes.append(Note(WARNING, TEXT_SAVED_STARTS.format(first=format_day(first))))
    if saved.empty:
        last = pd.read_csv(snapshot_path, index_col=0, parse_dates=True).index[-1].date()
        if last < start:
            notes.append(Note(WARNING, TEXT_SAVED_ENDS.format(last=format_day(last))))
    unsaved = tuple(t for t in tickers if t not in known)
    result = _package(saved, tickers, start, end, "snapshot", notes, unsaved, types)
    result.unanswered = tickers  # Yahoo gave nothing for any of them
    return result


def _check_rate(rate: float) -> float:
    if not 0 <= rate < 0.25:
        raise ValueError(f"implausible risk-free rate {rate}")
    return rate


def month_end_cut(today: date) -> date:
    """The last day of the month before `today`. The saved data never runs past it (owner,
    7 Dec 2026): its last date is the last trading day up to this day, whenever the refresh runs."""
    return today.replace(day=1) - timedelta(days=1)


def download_risk_free(end: date | None = None) -> RiskFreeRate:
    """Latest close of Yahoo's 13-week Treasury bill yield index (^IRX, quoted in percent).

    With `end`, the last close on or before that day (inclusive), for the saved rate."""
    import yfinance as yf

    if end is None:
        raw = yf.download("^IRX", period="1mo", auto_adjust=True, progress=False)
    else:
        start, stop = end - timedelta(days=31), end + timedelta(days=1)  # yfinance: end exclusive
        raw = yf.download("^IRX", start=start, end=stop, auto_adjust=True, progress=False)
    close = raw["Close"]["^IRX"].dropna()
    if end is not None:
        close = close[close.index.date <= end]
    return RiskFreeRate(
        _check_rate(round(float(close.iloc[-1]) / 100, 5)), close.index[-1].date(), "yahoo"
    )


def saved_risk_free(path: Path = RISK_FREE_PATH) -> RiskFreeRate:
    """The saved risk-free rate (range-checked, `source` "snapshot"), with no Yahoo call."""
    row = pd.read_csv(path).iloc[0]
    return RiskFreeRate(
        _check_rate(float(row["rate"])), date.fromisoformat(row["date"]), "snapshot"
    )


def risk_free_default(path: Path = RISK_FREE_PATH) -> RiskFreeRate:
    """Default risk-free rate with its date: Yahoo's 3-month T-bill yield, else the saved value."""
    try:
        return download_risk_free()
    except Exception:  # any failure means "use the saved value"
        return saved_risk_free(path)
