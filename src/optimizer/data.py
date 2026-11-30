"""Price data: download from Yahoo Finance, clean, fall back to the snapshot.

Data quality rules (applied identically to Yahoo and snapshot data):
1. A ticker whose first price is more than START_TOLERANCE_DAYS after the requested start
   has no full history for the window and is dropped.
2. A ticker with more than MAX_MISSING_FRACTION of missing prices is dropped.
3. The missing share in rule 2 is measured on a reference calendar: the dates on which more
   than half of the tickers that passed rule 1 have a price. This keeps a ticker on another
   calendar (crypto, a foreign exchange) from making the others look incomplete.
4. Dates outside the reference calendar are left out, and reference dates where a kept ticker
   has no price are removed (nothing is filled); the notes give the counts and the tickers.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import yfinance as yf

DEFAULT_PRESET = ["AAPL", "MSFT", "JNJ", "JPM", "XOM", "PG", "KO", "WMT", "UNH", "HD"]
MAX_MISSING_FRACTION = 0.05
START_TOLERANCE_DAYS = 7  # covers weekends and holidays at the start of the window
REJECT_REASON = "only US-dollar assets in this version; other currencies are coming."
RISK_FREE_PATH = Path(__file__).resolve().parents[2] / "data" / "snapshots" / "risk_free.csv"
SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "snapshots" / "preset_prices.csv"


@dataclass
class PriceData:
    prices: pd.DataFrame  # adjusted close, index=date, columns=tickers
    source: str  # "yahoo" or "snapshot"
    start: date
    end: date
    dropped: list[str]  # tickers removed for missing data, with reason in notes
    notes: list[str]


@dataclass
class RiskFreeRate:
    rate: float  # annual, as a decimal (0.0415 means 4.15%)
    as_of: date  # date of the quote
    source: str  # "yahoo" or "snapshot"


def clean(
    raw: pd.DataFrame, tickers: list[str], start: date
) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Apply the data quality rules. Returns (prices, dropped, notes)."""
    raw = raw.reindex(columns=tickers).sort_index()
    dropped, notes, eligible = [], [], []
    for t in tickers:  # rule 1, and tickers with no prices at all
        first = raw[t].first_valid_index()
        if first is None:
            reason = "no prices returned"
        elif first.date() > start + timedelta(days=START_TOLERANCE_DAYS):
            reason = f"no full history: first price on {first.date()}, window starts {start}"
        else:
            eligible.append(t)
            continue
        dropped.append(t)
        notes.append(f"{t} removed: {reason}.")
    calendar = raw.index[raw[eligible].notna().sum(axis=1) * 2 > len(eligible)]
    for t in eligible:  # rule 2, against the reference calendar
        missing = raw[t].loc[calendar].isna().mean()
        if missing > MAX_MISSING_FRACTION:
            dropped.append(t)
            notes.append(
                f"{t} removed: no price on {missing:.1%} of the dates when most of the other "
                f"assets trade (limit {MAX_MISSING_FRACTION:.0%})."
            )
    kept = raw[[t for t in eligible if t not in dropped]]
    outside = kept.drop(index=calendar)
    outside = outside.loc[outside.notna().any(axis=1)]
    if len(outside):
        names = ", ".join(outside.columns[outside.notna().any()])
        notes.append(
            f"{len(outside)} dates left out because at least half of the selected "
            f"assets did not trade on them (prices existed for: {names})."
        )
    kept = kept.loc[calendar]
    complete = kept.dropna()
    if len(complete) < len(kept):
        gaps = kept.isna().sum()
        causes = ", ".join(f"{t} ({n})" for t, n in gaps[gaps > 0].items())
        notes.append(
            f"{len(kept) - len(complete)} dates removed because a price was missing for: {causes}."
        )
    return complete, dropped, notes


def _package(
    raw: pd.DataFrame, tickers: list[str], start: date, end: date, source: str, notes: list[str]
) -> PriceData:
    prices, dropped, clean_notes = clean(raw, tickers, start)
    notes = notes + clean_notes
    if prices.empty:
        notes.append("No ticker has usable prices for these dates.")
        return PriceData(pd.DataFrame(), source, start, end, dropped, notes)
    prices.index = pd.DatetimeIndex(prices.index).tz_localize(None).normalize().as_unit("ns")
    prices.index.name = "Date"
    prices.columns.name = None
    if prices.index[-1].date() < end - timedelta(days=START_TOLERANCE_DAYS):
        notes.append(f"Data ends on {prices.index[-1].date()}, before the requested end {end}.")
    return PriceData(
        prices, source, prices.index[0].date(), prices.index[-1].date(), dropped, notes
    )


def download_yahoo(tickers: list[str], start: date, end: date) -> pd.DataFrame:
    """Daily adjusted closes from Yahoo Finance; `end` is inclusive."""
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


def quote_currencies(tickers: list[str]) -> dict[str, str | None]:
    """Quote currency of each ticker as reported by Yahoo; None when the lookup fails."""

    def one(ticker: str) -> str | None:
        try:
            return yf.Ticker(ticker).fast_info["currency"]
        except Exception:  # a typo or a network failure: the download rules will report it
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        return dict(zip(tickers, pool.map(one, tickers), strict=True))


def load_snapshot(start: date, end: date, path: Path = SNAPSHOT_PATH) -> pd.DataFrame:
    raw = pd.read_csv(path, index_col=0, parse_dates=True)
    return raw.loc[pd.Timestamp(start) : pd.Timestamp(end)]


def get_prices(
    tickers: list[str], start: date, end: date, snapshot_path: Path = SNAPSHOT_PATH
) -> PriceData:
    """Prices for the tickers and the exact window, with the source and the dates used.

    Tickers are stripped, upper-cased and de-duplicated (first-seen order kept). If Yahoo fails
    or has nothing for any ticker, the saved snapshot is used and `source` is "snapshot", but
    only if at least one requested ticker is in the saved data; otherwise the result is empty
    with `source` "yahoo".

    Only US-dollar assets are accepted: a ticker whose Yahoo quote currency is known and is not
    USD is dropped with a note and never downloaded. If the currency lookup fails for a ticker,
    it is not rejected on that basis.

    When no ticker survives, `prices` is an empty frame of shape (0, 0), `start` and `end` are
    the requested dates, and `dropped` and `notes` say why. Test `prices.empty`.
    """
    tickers = list(dict.fromkeys(t.strip().upper() for t in tickers if t.strip()))
    if not tickers:
        return PriceData(pd.DataFrame(), "yahoo", start, end, [], ["No tickers were given."])
    requested = tickers
    currencies = {t: (c or "").strip().upper() for t, c in quote_currencies(tickers).items()}
    rejected = [t for t in tickers if currencies.get(t) not in (None, "", "USD")]
    reject_notes = [f"{t} removed: {REJECT_REASON}" for t in rejected]
    tickers = [t for t in tickers if t not in rejected]
    if not tickers:
        return PriceData(pd.DataFrame(), "yahoo", start, end, rejected, reject_notes)
    result = _prices_for(tickers, start, end, snapshot_path)
    removed = set(rejected + result.dropped)
    result.dropped = [t for t in requested if t in removed]
    result.notes = reject_notes + result.notes
    if result.source == "yahoo":  # the saved data is all USD, so no doubt arises on that path
        result.notes += [
            f"Could not confirm that {t} is quoted in US dollars."
            for t in result.prices.columns
            if not currencies.get(t)
        ]
    return result


def _prices_for(
    tickers: list[str], start: date, end: date, snapshot_path: Path = SNAPSHOT_PATH
) -> PriceData:
    try:
        raw = download_yahoo(tickers, start, end)
    except Exception:  # any download failure means "use the snapshot"
        raw = pd.DataFrame()
    if not raw.dropna(how="all").empty:
        return _package(raw, tickers, start, end, "yahoo", [])

    saved = load_snapshot(start, end, snapshot_path)
    known = [t for t in tickers if t in saved.columns]
    if not known:  # nothing to fall back on: a typo or a ticker outside the example portfolio
        notes = [
            "Yahoo Finance returned no prices for these tickers. "
            "Check the symbols or try again later."
        ]
        notes += [f"{t} removed: no prices returned." for t in tickers]
        return PriceData(pd.DataFrame(), "yahoo", start, end, tickers, notes)

    notes = ["Yahoo Finance did not return prices, so these results come from the saved data."]
    if not saved.empty and saved.index[0].date() > start + timedelta(days=START_TOLERANCE_DAYS):
        notes.append(
            f"The saved data starts on {saved.index[0].date()}, after the requested start."
        )
    if saved.empty:
        last = pd.read_csv(snapshot_path, index_col=0, parse_dates=True).index[-1].date()
        if last < start:
            notes.append(f"The saved data ends on {last}, before the requested start.")
    result = _package(saved, tickers, start, end, "snapshot", notes)
    result.notes = [
        n.replace(
            "removed: no prices returned.",
            "removed: the saved data only covers the example portfolio.",
        )
        if n.split(" ")[0] not in known
        else n
        for n in result.notes
    ]
    return result


def download_risk_free() -> RiskFreeRate:
    """Latest close of Yahoo's 13-week Treasury bill yield index (^IRX, quoted in percent)."""
    close = yf.download("^IRX", period="1mo", auto_adjust=True, progress=False)["Close"]["^IRX"]
    close = close.dropna()
    rate = round(float(close.iloc[-1]) / 100, 5)
    if not 0 <= rate < 0.25:
        raise ValueError(f"implausible risk-free rate {rate}")
    return RiskFreeRate(rate, close.index[-1].date(), "yahoo")


def risk_free_default(path: Path = RISK_FREE_PATH) -> RiskFreeRate:
    """Default risk-free rate with its date: Yahoo's 3-month T-bill yield, else the saved value."""
    try:
        return download_risk_free()
    except Exception:  # any failure means "use the saved value"
        row = pd.read_csv(path).iloc[0]
        return RiskFreeRate(float(row["rate"]), date.fromisoformat(row["date"]), "snapshot")
