"""Regenerate data/snapshots/preset_prices.csv: 10 years of the default preset.

Writes only the price file. Refuses to overwrite it if a preset ticker is missing or has gaps.
Run: uv run python scripts/refresh_snapshot.py
"""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from optimizer.data import DEFAULT_PRESET, SNAPSHOT_PATH, download_yahoo

MARGIN_DAYS = 14


def refresh(path: Path = SNAPSHOT_PATH) -> None:
    end = date.today()
    # Ten years counted as `saved_prices` counts them, plus a margin, so the file covers a 10-year
    # window even when the last close is a few days old and the first day is a weekend
    start = (pd.Timestamp(end) - pd.DateOffset(years=10)).date() - timedelta(days=MARGIN_DAYS)
    prices = download_yahoo(DEFAULT_PRESET, start, end).dropna(how="all")
    missing = [t for t in DEFAULT_PRESET if t not in prices.columns]
    if missing or prices.isna().any().any() or len(prices) < 2400:
        raise SystemExit(
            f"Download incomplete (missing {missing}, shape {prices.shape}); file kept."
        )
    prices.index = prices.index.tz_localize(None).normalize()
    path.parent.mkdir(parents=True, exist_ok=True)
    prices.round(4).to_csv(path, date_format="%Y-%m-%d")
    print(f"{path}: {prices.shape}, {prices.index[0].date()} to {prices.index[-1].date()}")


if __name__ == "__main__":
    refresh()
