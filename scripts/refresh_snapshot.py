"""Regenerate data/snapshots/preset_prices.csv: 10 years of the default preset.

Refuses to overwrite the file if a preset ticker is missing or has gaps.
Run: uv run python scripts/refresh_snapshot.py
"""

from datetime import date, timedelta

from optimizer.data import DEFAULT_PRESET, SNAPSHOT_PATH, download_yahoo

end = date.today()
start = end - timedelta(days=round(365.25 * 10))
prices = download_yahoo(DEFAULT_PRESET, start, end).dropna(how="all")
missing = [t for t in DEFAULT_PRESET if t not in prices.columns]
if missing or prices.isna().any().any() or len(prices) < 2400:
    raise SystemExit(f"Download incomplete (missing {missing}, shape {prices.shape}); file kept.")
prices.index = prices.index.tz_localize(None).normalize()
SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
prices.round(4).to_csv(SNAPSHOT_PATH, date_format="%Y-%m-%d")
print(f"{SNAPSHOT_PATH}: {prices.shape}, {prices.index[0].date()} to {prices.index[-1].date()}")
