"""Regenerate data/snapshots/risk_free.csv: the latest 3-month T-bill yield (^IRX) and its date.

Writes only the rate file. Refuses to overwrite it if Yahoo has nothing usable.
Run: uv run python scripts/refresh_risk_free.py
"""

from pathlib import Path

from optimizer.data import RISK_FREE_PATH, download_risk_free


def refresh(path: Path = RISK_FREE_PATH) -> None:
    rf = (
        download_risk_free()
    )  # raises, and the file is kept, if the quote is missing or implausible
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"date,rate\n{rf.as_of.isoformat()},{rf.rate:.5f}\n")
    print(f"{path}: {rf.rate:.5f} as of {rf.as_of}")


if __name__ == "__main__":
    refresh()
