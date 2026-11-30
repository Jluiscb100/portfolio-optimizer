"""Regenerate data/snapshots/preset_prices.csv: 10 years of the default preset.

Writes only the price file. Refuses to overwrite it if a preset ticker is missing or has gaps.
Run: uv run python scripts/refresh_snapshot.py
"""

from datetime import date, timedelta
from pathlib import Path

from optimizer.data import DEFAULT_PRESET, SNAPSHOT_PATH, download_yahoo


def refresh(path: Path = SNAPSHOT_PATH) -> None:
    end = date.today()
    start = end - timedelta(days=round(365.25 * 10))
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
