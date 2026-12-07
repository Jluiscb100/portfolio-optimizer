"""Regenerate data/snapshots/preset_prices.csv: 10 years of the default preset.

The file ends on the last trading day of the previous month, never later, whatever the day or
time the script runs (`month_end_cut`; owner, 7 Dec 2026).

Also writes preset_names.csv (the example's company names, fetched from Yahoo). Writes only those
two files. Refuses to overwrite the prices if a preset ticker is missing or has gaps, and the names
if any name comes back empty.
Run: uv run python scripts/refresh_snapshot.py
"""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from optimizer.data import (
    DEFAULT_PRESET,
    NAMES_FILE,
    SNAPSHOT_PATH,
    download_names,
    download_yahoo,
    month_end_cut,
)

MARGIN_DAYS = 14
NAMES_PATH = SNAPSHOT_PATH.with_name(NAMES_FILE)


def refresh(path: Path = SNAPSHOT_PATH, today: date | None = None) -> None:
    end = month_end_cut(today or date.today())
    # Ten years counted as `saved_prices` counts them, plus a margin, so the file covers a 10-year
    # window even when the last close is a few days old and the first day is a weekend
    start = (pd.Timestamp(end) - pd.DateOffset(years=10)).date() - timedelta(days=MARGIN_DAYS)
    prices = download_yahoo(DEFAULT_PRESET, start, end).dropna(how="all")
    if not prices.empty:  # nothing after the cut, if Yahoo sent it, before the checks below
        prices.index = prices.index.tz_localize(None).normalize()
        prices = prices[prices.index <= pd.Timestamp(end)]
    missing = [t for t in DEFAULT_PRESET if t not in prices.columns]
    if missing or prices.isna().any().any() or len(prices) < 2400:
        raise SystemExit(
            f"Download incomplete (missing {missing}, shape {prices.shape}); file kept."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    prices.round(4).to_csv(path, date_format="%Y-%m-%d")
    print(f"{path}: {prices.shape}, {prices.index[0].date()} to {prices.index[-1].date()}")


def refresh_names(path: Path = NAMES_PATH) -> None:
    """Fetch each preset ticker's name from Yahoo; keeps the file if any name is empty."""
    names = download_names(DEFAULT_PRESET)
    empty = [t for t, n in names.items() if not n]
    if empty:
        raise SystemExit(f"No name returned for {empty}; file kept.")
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.Series(names, name="name").rename_axis("ticker").to_csv(path)
    print(f"{path}: {len(names)} names")


if __name__ == "__main__":
    refresh()
    refresh_names()
