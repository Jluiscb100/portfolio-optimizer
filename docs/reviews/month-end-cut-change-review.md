# Change review: month-end cut for the saved data (7 Dec 2026)

Scope: commit `5add2a4` on `wip/month-end-cut`, diff `main...wip/month-end-cut` (11 files). Change review, not a full review. Browser pass not done here, by instruction: the only on-screen change is Methodology text; the orchestrator looks at it in the browser before `main`.

## Commands run

- `uv run pytest tests/test_data.py tests/test_app_methodology.py -q`: 229 passed (48 s).
- `uv run ruff check`: all checks passed. `uv run ruff format --check`: 72 files already formatted.
- Full suite not run (memory limit, by instruction), so `tests/test_example_figures.py` was not exercised. Refresh scripts not run.

## Checks

1. **The cut across month, year and leap years.** `month_end_cut` is `today.replace(day=1) - timedelta(days=1)`: correct for every day of every month by construction (1st, 31st, January to December 31, March to 28 or 29 Feb). The parametrized test covers 1st, 7th and 31st of December, a year end and a leap February (2028). OK.
2. **Nothing after the cut can be saved.**
   - Prices: `download_yahoo` already sends `end + 1 day` as yfinance's exclusive end; the script then normalises the index (`tz_localize(None)`, which also handles a tz-aware index) and filters `index <= end`. OK.
   - Rate: the request is `start=end-31d, end=end+1d` (exclusive), then `close.index.date <= end` (works for naive and tz-aware indexes). I checked yfinance's `_parse_user_dt` in the installed version: plain `date` objects are accepted and read in the exchange's time zone, so passing `date` rather than ISO strings is fine. OK.
   - The cut is always before the run date, so no mid-session quote can be inside the window at any hour. OK.
3. **Rate date and price end agree on a normal month.** Both are "the last trading day on or before the cut". The working-tree refresh shows both on 2026-11-30. See finding 4 for a calendar edge case.
4. **10-year span with the earlier end.** File start = cut - 10 years - 14 days; `saved_prices(..., 10)` starts at (last date in file) - 10 years, and the last date is on or before the cut, so the file start is always at least 14 days before the window start. The working-tree file (2016-11-16 to 2026-11-30) fits. OK.
5. **App's live `risk_free_default` path unchanged.** `risk_free_default` calls `download_risk_free()` with no argument; that branch is the same `period="1mo"` call, then `["Close"]["^IRX"].dropna()`, as on `main`. OK.
6. **New tests fail on main's scripts.** On `main`, `refresh(path, today)` raises TypeError (no `today` parameter) and `data.month_end_cut` does not exist. Removing only the new filters would also fail: the fake Yahoo data runs to 7 Dec for both files and the test pins the last saved date (30 Nov) and the rate line. OK.
7. **Hard lines.** No streamlit import in `src/optimizer/`; `context/` ignored and not tracked (`git ls-files context` empty, `git check-ignore context` matches); no secrets, private paths or emails in the diff. OK.
8. **Wording.** Methodology paragraphs: plain English, no em dash in the diff, no fixed day named ("refreshed early each month"). "Last reviewed on 7 Dec 2026" and the test updated together. CLAUDE.md, PLAN, CONTRACTS, the figures docstring and the STATUS decision entry are consistent with the owner's decision. See finding 3 on one phrase.

## Findings

1. **Medium (process, orchestrator).** The commit alone makes the Methodology text false: the committed data files still end on 2026-11-27 (`data/snapshots/preset_prices.csv` last row, `data/snapshots/risk_free.csv` `2026-11-27,0.04153`), while 30 Nov 2026 was a trading day and the page now says the data ends on the last trading day of the previous month. The working tree holds uncommitted refreshed files ending 2026-11-30 (`git status`: both modified, 5035 lines changed in the prices file). Fix: before `main`, commit the refreshed data files together with the updated pinned figures in `tests/test_example_figures.py` and run the full suite once (the figures test was not run in this review, and it will fail on the new data until updated). Reproduce: `git show HEAD:data/snapshots/risk_free.csv`; `git status --short`.
2. **Low (data-engineer / orchestrator), `scripts/refresh_snapshot.py:35-40`.** The completeness check (`isna().any().any()`, row count) runs before the cut filter. If Yahoo ever sent a partial row after the cut, the script would refuse and keep the old file rather than drop that row. Safe (nothing wrong is saved), only a false refusal, and unlikely because the requested end is already before today. Fix suggested: move the `<= end` filter (with the index normalisation) above the check.
3. **Low (app-builder, copy), `docs/methodology.md:118` and `:120`.** "the last trading day of the previous month" is relative to the refresh, not to the reader's date: between the 1st and the refresh (the 5th or later) the file ends two months back, so the sentence is briefly untrue for a visitor. Fix suggested: "the last trading day of a month, the one before each refresh" or "the last trading day of the month before the latest refresh". Owner's wording call.
4. **Info (no fix needed now), `src/optimizer/data.py:553-569`.** The two dates agree only when the stock market and ^IRX share the month's last trading day. On a month-end that is a stock holiday with a ^IRX quote (for example Good Friday, 30 Mar 2029) the rate could be one day later than the prices, contradicting "the same day the example's prices end". Rare; worth a look at that refresh.
5. **Info, `src/optimizer/data.py:563-567`.** If no ^IRX close falls in the 31 days before `end`, `close.iloc[-1]` raises IndexError rather than a plain message. The file is kept, which is the required behaviour; only the message is raw.

## Verdict

PASS for the code change, with finding 1 as a condition before `main`: the refreshed data files and the updated pinned figures must go in with this change (and the full suite run once), or the Methodology text is wrong on the live app. Findings 2 to 5 are optional.
