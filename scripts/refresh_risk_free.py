"""Regenerate data/snapshots/risk_free.csv: the 3-month T-bill yield (^IRX) and its date.

The rate is the last close on or before the last day of the previous month, the same cut as the
saved prices (`month_end_cut`; owner, 7 Dec 2026).

Writes only the rate file. Refuses to overwrite it if Yahoo has nothing usable.
Run: uv run python scripts/refresh_risk_free.py
"""

from datetime import date
from pathlib import Path

from optimizer.data import RISK_FREE_PATH, download_risk_free, month_end_cut


def refresh(path: Path = RISK_FREE_PATH, today: date | None = None) -> None:
    # raises, and the file is kept, if the quote is missing or implausible
    rf = download_risk_free(month_end_cut(today or date.today()))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"date,rate\n{rf.as_of.isoformat()},{rf.rate:.5f}\n")
    print(f"{path}: {rf.rate:.5f} as of {rf.as_of}")


if __name__ == "__main__":
    refresh()
