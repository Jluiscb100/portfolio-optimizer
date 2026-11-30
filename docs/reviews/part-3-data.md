# Review · Part 3 (Data) · full review · 2026-11-29

Scope: the uncommitted Part 3 work by the data-engineer: `src/optimizer/data.py`, `scripts/refresh_snapshot.py`, `data/snapshots/preset_prices.csv`, `tests/resources/prices_fixture.csv`, `tests/test_data.py`, and its `docs/STATUS.md` entry. File name follows the orchestrator's request.

## Verdict

**PASS against the Part 3 success criterion.** The preset loads from Yahoo and from the snapshot with identical shape, index and column order for the 3, 5 and 10 year windows; the four checklist items exist and work for the preset; tests are offline; no hard line is crossed.

The pass is for the preset. With tickers the user types, the module gives wrong or misleading results in several reproducible cases (F1 to F4). These do not block Part 4 or Part 5, which run on the preset. **F1, F2, F3 and F4 must be fixed before the sidebar ticker input is built on this module (Part 6).** F5 to F11 can wait.

## Part 3 checklist

| Item | Result | Evidence |
|---|---|---|
| Download adjusted prices for exact dates; clean; report source and range; remove assets without full history and say why | Met | Runs below; `ARM` in a 5 year window: `ARM removed: no full history: first price on 2023-09-14, window starts 2021-11-29.` |
| Drop tickers with too much missing data and say so | Met, but the denominator is wrong for mixed calendars (F1) | `7203.T removed: 6.1% of prices missing (limit 5%).` |
| Snapshot CSV, fixture, refresh script | Met | 2513 x 10, 242,960 bytes; 62 x 4, 2,837 bytes |
| Fallback to the snapshot with a visible note | Met for the preset; misleading for other tickers (F3) | Runs below |
| Tests offline | Met | Proof below |
| Success: preset from Yahoo and snapshot with identical shape | Met | Runs below |

The boxes in `docs/PLAN.md` Part 3 are still unchecked (orchestrator).

## Verified by running

Environment: yfinance 1.8.0, pandas 3.1.1, Yahoo reachable from this machine. The outage was simulated in process by replacing `data.download_yahoo` with a function that raises `ConnectionError`; no file was changed.

**Both paths, preset, window ending 2026-11-29:**

| Window | Yahoo | Snapshot | Same shape, index, columns | Max relative price difference |
|---|---|---|---|---|
| 3 years | (752, 10), 2023-11-29 to 2026-11-27 | (752, 10), same dates | yes | 1.0e-06 |
| 5 years | (1255, 10), 2021-11-29 to 2026-11-27 | (1255, 10), same dates | yes | 1.5e-06 |
| 10 years | (2513, 10), 2016-11-29 to 2026-11-27 | (2513, 10), same dates | yes | 2.7e-06 |

Both: `dropped=[]`, float64, index named `Date`, no timezone. Yahoo notes `[]`; snapshot notes `['Yahoo Finance could not be reached (ConnectionError); using the saved snapshot.']`. Two cosmetic differences remain (F9).

**Lint and tests:** `uv run ruff check`: All checks passed. `uv run ruff format --check`: 15 files already formatted. `uv run pytest`: 14 passed.

**Tests are offline, and how I proved it.** Patching Python sockets is not enough: yfinance 1.8.0 downloads through curl_cffi (native libcurl), and a real download succeeded with `socket.socket.connect` patched to raise. So I ran pytest with three guards at once, through a pytest plugin kept outside the repo: (a) `HTTP_PROXY`, `HTTPS_PROXY` and `ALL_PROXY` pointed at a dead local port, (b) `socket.connect` and `getaddrinfo` raising for any non-loopback address, (c) a counter wrapped around `yfinance.download`. Control: with the same guards, a direct `download_yahoo(['AAPL'], ...)` returned an empty frame (`Cookie/crumb fetch failed (ConnectionError)`), so the guard does block yfinance. Result under the guards: 14 passed, 0 socket attempts, 0 calls to `yfinance.download`. Every test replaces `data.download_yahoo` or calls `clean` and `load_snapshot` directly.

Side observation from the control: when the network is down, yfinance 1.8.0 does not raise; it returns an empty frame. The real outage path is therefore the `ValueError("Yahoo returned no prices")` branch at `data.py:106`, and the note on screen will read `(ValueError)`, not `(ConnectionError)`.

**`end` is inclusive:** request 2026-11-02 to 2026-11-20 returned 15 rows, first 2026-11-02, last 2026-11-20. **Column order** follows the request: `['XOM', 'AAPL', 'KO']` in, same out. **Timezone:** index is tz-naive from both sources.

**Adjusted prices (PLAN 6b item 1), in the pinned yfinance 1.8.0:**
- KO on 2016-11-29: `auto_adjust=True` `Close` = 30.436705; `auto_adjust=False` gives `Close` = 41.150002 and `Adj Close` = 30.436705. The column used is the dividend-adjusted one.
- AAPL across the 4 for 1 split of 2020-08-31: 120.864 on 08-28, 124.963 on 08-31. No jump, so splits are adjusted.

**Hygiene and hard lines:**
- No `streamlit` import under `src/optimizer/` (grep, plus the two existing guard tests).
- `data.py` imports only dataclasses, datetime, pathlib, pandas, yfinance. No other data source.
- No email, private path, secret or `context/` reference in the new code files.
- `git check-ignore context/` matches `.gitignore:10`; `git ls-files` has 0 paths under `context/`; `git add --dry-run -A` lists exactly the 6 Part 3 paths.
- Both CSVs: header `Date,<tickers>`, every data row matches `date,number,...`, 0 missing values, no duplicate dates, sorted.
- Snapshot size 243 KB: fine for a public repo.
- `refresh_snapshot.py` format: reproduced in memory without writing. Same 2514 lines, same header, same dates and column order. Values differ in the fourth decimal on most rows (554 of 2514 lines identical), which is Yahoo's own float noise between two calls, so every refresh will produce a diff of nearly the whole file.

**App starts:** the AppTest smoke test passed in the same run. No headless server start this time; Part 3 does not touch `app/`.

## Findings, by severity

### Medium

**F1 · The missing fraction is measured against the union of all tickers' dates, so one ticker on another calendar removes the others.** Owner: data-engineer. Fix before Part 6.
- Where: `src/optimizer/data.py:47-48` (`col.isna().mean()` over the rows of the raw frame) and `:54` (`dropna`).
- Evidence (real Yahoo, 2021-11-29 to 2026-11-29):
  - `["AAPL", "MSFT", "BTC-USD"]`: result has 1 column (BTC-USD), 1826 rows. `AAPL removed: 31.3% of prices missing (limit 5%).` Same for MSFT. The two stocks have no data problem; the raw frame simply has weekend rows because of the crypto ticker.
  - `["AAPL", "MSFT", "7203.T"]`: `7203.T removed: 6.1% of prices missing`, and then `45 dates removed because at least one asset had no price.` although the ticker that caused those 45 empty rows is already gone. Those are not lost prices; they are rows where nothing left in the table traded.
  - `["AAPL", "MSFT", "SAP.DE"]`: nothing dropped, 54 dates removed for all three.
- Second effect, same rule (synthetic, on the snapshot): one ticker with 100 trailing missing prices out of 2513 (4%) is kept, and the window for all ten assets ends 2026-07-08 instead of 2026-11-27. The note says `100 dates removed because at least one asset had no price.` and does not name the ticker. A scattered 4% gap removes 101 dates the same way. So yes: one ticker under the limit can remove up to 5% of the dates for everyone, reported only as a count.
- Why it matters: the result depends on which other tickers were typed and in what company, and the message blames the wrong asset. The ticker input is free text.
- What I would ask for: measure each ticker against its own span or against the dates where most tickers traded, drop all-empty rows after removing tickers, and name the ticker behind removed dates. The owner may also prefer to reject non-US tickers in v1 (PLAN section 8 puts `.MX` in v2); that is a scope decision.

**F2 · Lower-case or duplicated tickers break the call.** Owner: data-engineer (or a logged decision that the app normalizes). Fix before Part 6.
- Where: `data.py:38` (`reindex(columns=tickers)` with the strings as typed), `:47`.
- Evidence: `get_prices(["aapl", "msft"], ...)` with Yahoo up returns shape (1255, 0), `dropped=['aapl', 'msft']`, `aapl removed: no prices returned.` Yahoo did return both, under upper-case names. `get_prices(["AAPL", "AAPL", "MSFT"], ...)` raises `ValueError: The truth value of a Series is ambiguous`.
- Why it matters: a user who types `aapl` is told Yahoo has no prices for it. Someone must own normalization (upper case, strip, dedupe); today nobody does, and no contract says who.

**F3 · The fallback reports things that did not happen.** Owner: data-engineer. Fix before Part 6.
- Where: `data.py:104-114`. The `try` covers the download, the empty check and `_package`; every exception becomes "Yahoo Finance could not be reached".
- Evidence:
  1. Typo with Yahoo up, `["ZZZZQQ"]`: `source="snapshot"`, notes `Yahoo Finance could not be reached (ValueError); using the saved snapshot.` and `ZZZZQQ removed: no prices returned.` Yahoo was reached; the ticker does not exist.
  2. Programming error: I made `clean` raise `KeyError` on its first call only. Result: `source="snapshot"`, note `Yahoo Finance could not be reached (KeyError); using the saved snapshot.`, no error anywhere. A bug that depends on the downloaded data would be served to users as an outage.
  3. Outage with tickers outside the preset, `["TSLA", "NVDA"]`: `TSLA removed: no prices returned.` The true reason is that the snapshot only holds the preset.
  4. Outage with a start before the snapshot, 2015-01-01: all ten preset tickers `removed: no full history: first price on 2016-11-29, window starts 2015-01-01.` Ten notes, none saying the saved data only starts on 2016-11-29.
- Also: the exception class name (`ValueError`, `ConnectionError`) is in a note meant for the screen. That is not plain English for the non-expert user (CLAUDE.md content rules).
- What I would ask for: keep only the download and the empty check inside the `try`, so `_package` errors surface (coding standard 3); when on the snapshot, give snapshot-specific reasons ("not in the saved data", "saved data starts on ..."); when Yahoo answers but has nothing for these tickers, do not claim an outage.

**F4 · The empty result has no single shape, and nothing tells the app that no asset survived.** Owner: data-engineer; app-builder needs it for the empty state in Part 6.
- Where: `data.py:53-54`, `:75-76`.
- Evidence: all tickers dropped gives `prices.shape` (1255, 0) or (2513, 0) when the window overlaps the snapshot, and (0, 0) when it does not; `len(prices)` is 1255 in the first case. `start` and `end` then silently switch meaning to the requested dates (elsewhere they are the actual data dates), and `end` can be a day with no trading.
- Why it matters: `len(prices) == 0` is not a safe test for "nothing loaded"; `prices.empty` is. The app must show a message here, never an empty chart. Smallest fix: return a (0, 0) frame in that case and state the rule in `docs/CONTRACTS.md`.

### Low

**F5 · `PriceData.start` and `end` are the actual first and last data dates, and the contract does not say so.** Owner: orchestrator (`docs/CONTRACTS.md`), data-engineer.
- `docs/CONTRACTS.md:47-48` only says `start: date`, `end: date`. Fields and order in `data.py:24-31` match the contract exactly.
- My judgment: actual dates are the right choice. Methodology must show the exact dates used (PLAN section 3), and the app already knows what it asked for. Add one comment to the contract ("first and last date in `prices`; the requested dates if empty") so Part 6 does not guess.

**F6 · Snapshot staleness: works, with one case to know.** Owner: data-engineer; app-builder for the message.
- Worked out by running the snapshot path with later "today" dates (snapshot covers 2016-11-29 to 2026-11-27):

| Yahoo down, app opened on | 3 years | 5 years | 10 years |
|---|---|---|---|
| 2026-12-06 (9 days stale) | (747, 10) | (1250, 10) | (2508, 10) |
| 2027-01-15 | (721, 10) | (1221, 10) | (2481, 10) |
| 2027-06-01 | (625, 10) | (1128, 10) | (2387, 10) |
| 2029-12-01 | (0, 0), all dropped | (499, 10) | (1757, 10) |

- For the quick buttons no ticker is lost while the snapshot is younger than the window. The window start moves forward with today, so it never falls before the snapshot start. Every row above carries `Data ends on 2026-11-27, before the requested end ...`. The window is shorter than its label (the "10 years" button gives 9.5 years after six months) and the note does not say that.
- All tickers are lost only when: (a) the snapshot is older than the whole window (3 years or more, message `no prices returned` for each ticker), or (b) the user picks an exact start more than 7 days before 2016-11-29, see F3 item 4. Start 2016-11-22 keeps everything; 2016-11-21 drops all ten.
- The end note only appears when the gap exceeds 7 days (`data.py:68`). A snapshot 1 to 7 days stale shows only the outage note; the dates in `start` and `end` are still right.
- Nothing to fix now beyond the F3 wording. A refresh before each release keeps it comfortable; consider a scheduled refresh later.

**F7 · `refresh_snapshot.py` overwrites the snapshot without checking what it downloaded.** Owner: data-engineer.
- Where: `scripts/refresh_snapshot.py:12-15`.
- Scenario: Yahoo answers for 8 of 10 tickers, or with a short history (rate limit). The script writes it over the good file; only whole empty rows are removed. The app's safety net is then degraded, and the error shows up only during the next outage. A check that the frame has all preset columns, no missing values and about ten years, before writing, would close it.
- `end.replace(year=end.year - 10)` at line 11 raises `ValueError` on 29 February. The app will need the same "N years back" arithmetic in Part 6; worth one shared, tested helper.
- Line endings: the file was written on Windows with CRLF and there is no `.gitattributes`; a refresh on Linux writes LF. With `core.autocrlf=true` here this is harmless.

**F8 · Test gaps.** Owner: data-engineer.
What the 11 tests exercise: `clean` (complete data, late start, over the limit, single gap, unknown ticker), `load_snapshot` date slicing, and `get_prices` routing with `download_yahoo` replaced. Rules and code with no test:
- `download_yahoo` itself (`data.py:82-91`): the `end + 1 day`, `auto_adjust=True` and `["Close"]` are never executed by any test. A test that replaces `yf.download` and checks its arguments would cover the inclusive end offline.
- The `Data ends on ...` note (`data.py:68-71`).
- Index normalization and timezone removal (`data.py:66`): no test feeds a tz-aware or non-midnight index.
- The empty result and the `start`/`end` fallback (`data.py:75-76`).
- Column order: `test_fallback_to_snapshot_when_download_fails` asks for `["AAPL", "MSFT"]`, which is already the file order, so the reorder is not tested.
- Boundaries: exactly 7 days of tolerance, exactly 5% missing.
- The cases in F1 and F2 (mixed calendars, case, duplicates).
- The success criterion itself: no single test loads both paths and compares them.
- `test_yahoo_path_uses_download_result` calls `get_prices` without `snapshot_path`; if it ever failed into the fallback it would read the real 10 year snapshot. Harmless and still offline.

**F9 · Small differences between the two sources.** Owner: data-engineer.
- `prices.columns.name` is `'Ticker'` from Yahoo and `None` from the snapshot; index dtype is `datetime64[s]` from Yahoo and `datetime64[us]` from the snapshot. Values, shape and labels are equal, so the success criterion holds, but `pd.testing.assert_frame_equal` between the two fails on defaults and the name can leak into chart legends or CSV headers.

**F10 · Unused parameter.** Owner: data-engineer.
- `load_snapshot(tickers, ...)` at `data.py:94` never uses `tickers` and has no return annotation. I found no other over-engineering: the module is 115 lines, and the only `try` is in the fallback, where the standards allow it.

**F11 · `SNAPSHOT_PATH` depends on the source layout.** Owner: data-engineer, for v2.
- `data.py:21` walks up from `__file__` to the repo root. It works with the editable install and with the `sys.path` insert used for Streamlit Cloud. It would not work if the package were installed as a wheel (the FastAPI backend in v2). No action for v1.

## Read only, not run

- Every drop goes to both `dropped` and `notes`: `data.py:51-52` appends to both in the same branch; there is no other place that drops a ticker.
- Nothing is ever filled: no `ffill`, `bfill`, `fillna` or `interpolate` in the module.
- Rule order: the no-full-history test comes before the missing-fraction test, so a late starter is reported as "no full history" even when it also exceeds 5%.
- If the snapshot file is missing during an outage, `FileNotFoundError` surfaces from the fallback. Correct under coding standard 3.

## Could not verify

- **Intraday bar.** With `end` = today while the US market is open, Yahoo may return today's row with the live price as `Close`, which is not "the latest close" of PLAN section 3, and `st.cache_data` would hold it. Today is a Sunday, so I could not observe it. Owner of the check: data-engineer, on a trading day, before Part 6.
- **Partial Yahoo failure** (rate limit that returns some tickers and not others): by reading, the missing tickers are dropped as `no prices returned` with `source="yahoo"` and no fallback. I could not provoke it.
- Yahoo from Streamlit Community Cloud (shared addresses are often rate limited): only checkable after deploy. Hand-check for Part 8.
- That the fixture values are an unedited Yahoo extract: format and plausibility checked only.

## Orchestrator decisions

No new decision was logged for Part 3. The preset tickers are correctly listed under Pending owner input. Not logged: which model built Part 3 (only needed if not the obvious one).

## Routing

| Finding | Owner | When |
|---|---|---|
| F1, F2, F3, F4 | data-engineer | Before Part 6 builds on the module; change review after |
| F5 | orchestrator, data-engineer | With F4 |
| F6, F7, F8, F9, F10 | data-engineer | Can wait; F8 tests best added with the F1 to F4 fixes |
| F11 | data-engineer | v2 |
| Intraday bar check | data-engineer | A trading day, before Part 6 |

---

# Change review · data-engineer fixes · 2026-11-29

Scope: the uncommitted changes to `src/optimizer/data.py`, `tests/test_data.py` and `scripts/refresh_snapshot.py` made in answer to F1 to F10 above. Method: reread the code, reran my original failing scenarios against real Yahoo (yfinance 1.8.0, reachable), reran the tests in a copy of the project outside the repo, and ran the tests against deliberately broken copies of `data.py` kept outside the repo.

## Verdict

**Part 3 can be closed and this change set is safe to commit and push.** The preset criterion still holds, every original failing scenario now behaves correctly or honestly, lint and the 25 tests pass, and the tests are still offline.

One new defect came in with the F1 rule (N1) and one case of F1 remains (N2). Both concern tickers the user types, so they do not affect the preset or Parts 4 and 5. **N1 must be fixed before the ticker input is built in Part 6**; N2 to N5 should go with it.

## Checks rerun

- Preset, Yahoo versus simulated outage, window ending 2026-11-29: 3 years (752, 10), 5 years (1255, 10), 10 years (2513, 10) on both paths, same dates as before. `pd.testing.assert_frame_equal(yahoo, snapshot, rtol=1e-4)` now passes for all three (index `datetime64[ns]` and `columns.name` `None` on both).
- `ruff check`: All checks passed. `ruff format --check`: 15 files already formatted. `pytest`: 25 passed.
- Offline proof, same method as before (dead proxy in the three proxy variables, non-loopback sockets blocked, counter on `yfinance.download`): 25 passed, 0 socket attempts, 0 `yfinance.download` calls. Control under the same guards: `download_yahoo` returned an empty frame and `get_prices(["AAPL"], ...)` came back with `source="snapshot"` and the saved-data note, so the real outage path works end to end.
- Hygiene: no email, private path or secret in the three files; still no streamlit import.

## Status of each finding

| Finding | Status | Evidence |
|---|---|---|
| F1 calendar denominator | **PARTLY** | See the table below, N1 and N2 |
| F2 normalization | FIXED | `["aapl", " msft "]` and `["AAPL", "AAPL", "MSFT"]` both give (1255, 2), nothing dropped. `[]` and `["  "]` give an empty result with `No tickers were given.` |
| F3 fallback | FIXED, wording note N4 | Forced `KeyError` in `clean` with Yahoo up now raises `KeyError`. `["AAPL", "ZZZZQQ"]`: `source="yahoo"`, `ZZZZQQ removed: no prices returned.` Outage with `["TSLA", "NVDA"]`: `TSLA removed: the saved data only covers the example portfolio.` Outage with start 2015-01-01: `The saved data starts on 2016-11-29, after the requested start.` No exception class name in any note |
| F4 empty shape | FIXED | Every all-dropped case now returns shape (0, 0) with the requested `start` and `end` and the note `No ticker has usable prices for these dates.`; documented in the `get_prices` docstring. Test gap, see N5 |
| F5 contract wording | NOT DONE (orchestrator) | `docs/CONTRACTS.md` is unchanged; the rule is only in the `get_prices` docstring |
| F7 refresh script | FIXED (read only) | `scripts/refresh_snapshot.py:14-16` refuses to write when a preset ticker is missing, any price is missing or there are fewer than 2400 rows; the start is now a day count, so 29 February no longer raises. I did not run the script because it writes the snapshot |
| F8 tests | PARTLY | 11 new tests; two of them do not test what their name says (N5); boundaries and a tz-aware index are still untested |
| F9 source differences | FIXED | `assert_frame_equal` passes on the real preset, see above |
| F10 unused parameter | FIXED | `load_snapshot(start, end, path)` |
| F6, F11 | Unchanged, as agreed | Staleness table still holds; 2016-11-22 keeps everything, 2016-11-21 drops all, now with the saved-data note |

**F1 in detail (real Yahoo, 2021-11-29 to 2026-11-29):**

| Input | Result | Judgment |
|---|---|---|
| AAPL, MSFT, BTC-USD | (1255, 3), nothing dropped, no notes | Fixed |
| AAPL, MSFT, 7203.T | (1255, 2), `7203.T removed: 6.3% of prices missing (limit 5%).`, no dates removed | Fixed. The reason is a calendar mismatch, not missing data, but the outcome is right |
| AAPL, MSFT, SAP.DE | (1238, 3), `17 dates removed because a price was missing for: SAP.DE (17).` | Fixed; ticker named |
| AAPL alone, BTC-USD alone, 7203.T alone | 1255, 1826 and 1221 rows, no notes | Correct: a single ticker is its own calendar |
| AAPL, BTC-USD (two calendars) | (1255, 2), no notes | Correct: with two tickers the calendar is the dates both have |
| AAPL, 7203.T | (1176, 2), no notes | Works, but 79 US trading days disappear with no note (N3) |
| AAPL, MSFT, 7203.T, 6758.T (even split) | (1176, 4), no notes | Same as above (N3) |
| AAPL, MSFT, KO, 7203.T, 6758.T | (1255, 3), both Japanese tickers removed at 6.3% | Consistent with the rule: the majority calendar wins |
| AAPL, MSFT, BTC-USD, ETH-USD | (1255, 4), no notes | Correct |
| AAPL, BTC-USD, ETH-USD | (1826, 2), `AAPL removed: 31.3% of prices missing (limit 5%).` | Not fixed (N2) |
| AAPL, ARM, RDDT | (805, 1), starts 2023-09-14 | New defect (N1) |

## Would the new tests fail on the old behaviour?

I broke each fix in a copy of `data.py` outside the repo and ran `tests/test_data.py` against it (22 tests; I confirmed the broken copy was the module loaded).

| Fix broken | Tests that fail |
|---|---|
| F1: calendar = all dates | `test_f1_other_calendar_does_not_remove_good_tickers`, `test_f1_dropped_ticker_does_not_remove_dates` |
| F1: note without ticker names | `test_clean_removes_dates_with_small_gaps_and_reports_them`, `test_f1_removed_dates_name_the_ticker` |
| F2: no normalization | `test_f2_tickers_are_normalized` |
| F3: `_package` back inside the `try` | **none** (N5) |
| F3: old snapshot wording, no saved-data start note | `test_snapshot_ticker_missing_is_dropped_with_note`, `test_f3_snapshot_start_note` |
| F3: exception name in the note | `test_fallback_to_snapshot_when_download_fails` |
| F4: empty result keeps the cleaned frame | **none** (N5) |
| F9: no unit or column-name normalization | `test_f9_f8_yahoo_and_snapshot_paths_match` |
| Inclusive end: `end` passed unchanged | `test_download_yahoo_passes_inclusive_end` |

## New findings

### Medium

**N1 · Tickers that are about to be dropped still vote on the reference calendar, and can cut the window of the tickers that are kept, with no note.** Owner: data-engineer. Fix before Part 6.
- Where: `src/optimizer/data.py:42-43` (`returned` includes every ticker with any price) and `:59` (`raw.loc[calendar]`).
- Evidence (real Yahoo, 5 year window from 2021-11-29): `["AAPL", "ARM", "RDDT"]` returns AAPL with 805 rows starting 2023-09-14. `["AAPL", "MSFT", "ARM", "RDDT"]` does the same for both stocks. The notes only say that ARM and RDDT were removed for no full history; nothing says the window of the survivors lost 22 months. With three good tickers and the same two (`AAPL, MSFT, KO, ARM, RDDT`) the result is correct, 1255 rows.
- Cause: before the first listing date only 1 of 3 (or 2 of 4) returned tickers has a price, which is not more than half, so those dates are not on the calendar.
- Why it matters: this is a regression (the first version returned 1255 rows for AAPL here) and a common input: a few recent listings next to older names in a 5 or 10 year window. The figures would be computed on a shorter period than the one chosen. `PriceData.start` does report the real first date, but there is no "data starts later" note to match the "Data ends on" one.
- What I would ask for: build the calendar only from tickers that pass rule 1, and add a test with a majority of late starters.

### Low

**N2 · One stock among a majority of crypto tickers is still removed for "missing prices".** Owner: data-engineer.
- Evidence: `["AAPL", "BTC-USD", "ETH-USD"]` gives `AAPL removed: 31.3% of prices missing (limit 5%).` AAPL has no missing prices; it does not trade at weekends. This is the original F1 case with the majority reversed, and the note does not tell the truth about the cause.
- Smallest fix: when a ticker fails rule 2 because of the calendar, say so ("trades on a different calendar from most of the others"), here and for the 7203.T case. Keeping such a ticker by using the dates common to all is a design choice; excluding non-US tickers and crypto in v1 would be a scope decision for the owner.

**N3 · Dates outside the reference calendar are removed without a note.** Owner: data-engineer.
- Evidence: `["AAPL", "7203.T"]` returns 1176 rows and empty notes; AAPL alone has 1255. Rule 4 in the module docstring promises that removed dates are named and counted, which only holds for dates on the calendar.
- A single count ("79 dates left out because not all assets trade on them") would close it.

**N4 · Wording when Yahoo is up and every ticker is mistyped.** Owner: data-engineer for the text, app-builder for how it is shown.
- Evidence: `["ZZZZQQ"]` with Yahoo up gives `source="snapshot"` and three notes in this order: `Yahoo Finance did not return prices, so these results come from the saved data.`, `No ticker has usable prices for these dates.`, `ZZZZQQ removed: the saved data only covers the example portfolio.`
- Judgment: nothing here is false, and it no longer claims Yahoo was unreachable, so it does not block the commit. It is not good enough for the screen as it stands: there are no results, so "these results come from the saved data" reads oddly, and the last note suggests the ticker would work on another day. The data layer cannot tell a typo from an outage, so the text should cover both when nothing in the request is in the saved data, for example "Yahoo Finance returned no prices for these tickers. Check the symbols or try again later." Change it before the ticker input ships in Part 6. A single mistyped ticker next to valid ones is already handled well (`source="yahoo"`, `no prices returned`).

**N5 · Two new tests cannot fail for the reason they are named after, and some rules are still untested.** Owner: data-engineer.
- `test_f3_programming_error_is_not_an_outage` (`tests/test_data.py:159-167`): `clean` is patched to raise on every call, so with the old try/except the snapshot path calls it again and raises the same `KeyError`. Make it fail on the first call only, or assert that `load_snapshot` is never called.
- `test_f4_empty_result_shape` (`tests/test_data.py:185-190`): a ticker absent from the snapshot gives (0, 0) even without the fix. The case that needed the fix is "every ticker dropped while dates exist"; `test_f3_snapshot_start_note` reaches it but only asserts `prices.empty`. Assert `shape == (0, 0)` there.
- Still untested: the 7 day and 5% boundaries, a tz-aware or non-midnight index, the refresh script guard, and N1.

**N6 · Order of `dropped` and of the notes on the snapshot path.** Owner: data-engineer.
- `data.py:137-140`: tickers absent from the saved data are put first in `dropped` whatever their position in the request, and their notes come after `No ticker has usable prices for these dates.` Cosmetic; matters only if the app lists the notes as given.

## Not verified

- `scripts/refresh_snapshot.py` was read, not run (it overwrites the snapshot).
- Intraday bar when `end` is today during market hours, and a partial Yahoo failure: unchanged from the first review (today is a Sunday).
- Yahoo from Streamlit Community Cloud: only after this code is pushed and used by the app.

---

# Change review · fixes to N1 to N6 · 2026-11-29 (second round)

Scope: the uncommitted changes to `src/optimizer/data.py` and `tests/test_data.py` answering N1 to N6 above. Method as before: code reread as a whole, scenarios rerun against real Yahoo (yfinance 1.8.0, reachable), tests run in a copy of the project outside the repo, and against broken copies of `data.py` kept outside the repo.

## Verdict

**PASS. Part 3 is safe to commit and push, and nothing remains that must be fixed before Part 6.** N1, N2, N3, N4 and N6 are fixed; N5 is fixed except for one test. What is left is four low items (R1 to R4), mostly wording, that can be handled when the app-builder decides how the notes are shown.

## Checks rerun

- Preset, Yahoo versus simulated outage, window ending 2026-11-29: 3 years (752, 10), 5 years (1255, 10), 10 years (2513, 10) on both paths; `assert_frame_equal(rtol=1e-4)` passes for all three.
- `ruff check`: All checks passed. `ruff format --check`: 15 files already formatted. `pytest`: 33 passed.
- Offline proof (dead proxy, non-loopback sockets blocked, counter on `yfinance.download`): 33 passed, 0 socket attempts, 0 download calls.
- Real outage path under the same guards, not simulated: `["AAPL", "KO"]` gives `source="snapshot"`, (19, 2) and the saved-data note; `["TSLA", "AAPL"]` gives `source="snapshot"`, (19, 1), `TSLA removed: the saved data only covers the example portfolio.`; `["TSLA"]` gives an empty result with `source="yahoo"` and the "Check the symbols or try again later." note.
- Original F1 to F4 scenarios: lower case and duplicates give (1255, 2); `["AAPL", "ZZZZQQ"]` stays on Yahoo with `ZZZZQQ removed: no prices returned.`; a `KeyError` raised by `clean` on its first call only now surfaces as `KeyError`; every all-dropped case returns (0, 0) with the requested dates.

## Status of each finding

| Finding | Status | Evidence (real Yahoo, 2021-11-29 to 2026-11-29 unless stated) |
|---|---|---|
| N1 dropped tickers vote on the calendar | FIXED | `["AAPL", "ARM", "RDDT"]`: (1255, 1) from 2021-11-29. `["AAPL", "MSFT", "ARM", "RDDT"]`: (1255, 2). Every ticker failing rule 1 (`["ARM", "RDDT"]`): (0, 0), both named, `No ticker has usable prices for these dates.` |
| N2 wording for a calendar mismatch | FIXED, see R1 | `7203.T removed: no price on 6.3% of the dates when most of the selected assets trade (limit 5%).` Same form for AAPL among two crypto tickers (31.3%) |
| N3 dates outside the calendar | FIXED, see R1 | `["AAPL", "7203.T"]`: `124 dates left out ... (prices existed for: AAPL, 7203.T).` The raw frame has 1300 dates, 1176 with both prices, 79 with only AAPL and 45 with only 7203.T: 79 + 45 = 124. `["AAPL", "MSFT", "BTC-USD"]`: `571 dates left out ... (prices existed for: BTC-USD).`; the raw frame has exactly 571 dates without an AAPL price |
| N4 mistyped-only request | FIXED | `["ZZZZQQ"]` with Yahoo up: empty, `source="yahoo"`, notes `Yahoo Finance returned no prices for these tickers. Check the symbols or try again later.` and `ZZZZQQ removed: no prices returned.` Same result for tickers outside the saved data during an outage |
| N5 tests that could not fail | PARTLY | The F3 test now fails when the fix is removed; the F4 test still does not (R3) |
| N6 order on the snapshot path | FIXED | Outage with `["TSLA", "AAPL", "NVDA", "KO"]`: `dropped=['TSLA', 'NVDA']` in request order; notes are the saved-data note, then the two removals. When nothing survives, `No ticker has usable prices for these dates.` is now last |

**N1, the late starter inside the 7 day tolerance** (ARM's first price is 2023-09-14):
- Start 2023-09-08, `["AAPL", "ARM"]`: (805, 2) from 2023-09-14, note `4 dates left out because most of the selected assets did not trade on them (prices existed for: AAPL).`
- Start 2023-09-08, `["AAPL", "MSFT", "ARM"]`: (805, 3), note `4 dates removed because a price was missing for: ARM (4).`
- Start 2023-09-06 (8 days): ARM removed for no full history, AAPL keeps 811 rows.

All three are correct and reported. I found no new way for the split to go wrong.

**N4, `source="yahoo"` on an empty result.** Consistent with `docs/CONTRACTS.md` as updated: `source` is one of the two allowed values, `prices` is (0, 0), `start` and `end` are the requested dates. Nothing came from either source, so the field carries no information in this case and the app should branch on `prices.empty` first. It is the better of the two values, since `"snapshot"` would trigger a "saved data" message with nothing to show.

## Would the tests fail without the fix?

Broken copies of `data.py` outside the repo, `tests/test_data.py` run against each (30 tests).

| Fix broken | Tests that fail |
|---|---|
| F3: `_package` back inside the `try` | `test_f3_programming_error_is_not_an_outage` |
| F4: empty result keeps the cleaned frame | **none** (R3) |
| N1: all returned tickers vote | `test_n1_late_starters_do_not_shorten_the_window` |
| N2: old "prices missing" wording | `test_clean_drops_asset_with_too_much_missing_data`, `test_n2_one_stock_among_crypto_gets_a_truthful_note` |
| N3: no left-out note | `test_f1_other_calendar_does_not_remove_good_tickers`, `test_f1_dropped_ticker_does_not_remove_dates`, `test_n3_dates_outside_the_calendar_are_counted_and_named` |
| N4: no early return | `test_n4_nothing_requested_in_saved_data_is_not_presented_as_saved_results` |
| 5% boundary: `>=` instead of `>` | `test_boundary_five_percent_missing` |
| 7 day boundary: `>=` instead of `>`, and tolerance set to 6 | `test_boundary_seven_days_of_start_tolerance` (both) |
| Index not normalized to midnight | `test_tz_aware_index_is_made_naive_midnight` |

## Simplicity (coding standards 1 and 3)

Read as a whole, `clean` is still readable: two short loops (rule 1, then rule 2 against the calendar), then the two date notes. It has no branch I would ask to remove, and the only `try` in the module is around the download. The one construction I looked at twice is the rewrite of note text in `get_prices` (`data.py:157-165`), which finds notes by their first word and replaces a phrase produced by `clean`. It is covered by `test_n6_snapshot_path_orders_dropped_and_notes` and I could not make it misfire, so I am not asking for a change; if the wording in `clean` is edited later, that test will catch it.

## Remaining findings, all low

**R1 · Two phrases are loose in some inputs.** Owner: data-engineer for the text, app-builder for presentation.
- "most of the selected assets did not trade on them" (`data.py:69-70`). With an even split it is half, not most: `["AAPL", "7203.T"]` and two US plus two Japanese tickers both print it for 124 dates on which exactly half traded; the same for the 4 dates before ARM's listing. "at least half of the selected assets did not trade on them" is true in every case.
- "when most of the selected assets trade" (`data.py:60-61`). The calendar is built from the tickers that passed rule 1, not from everything selected. `["AAPL", "BTC-USD", "ETH-USD", "ARM", "RDDT"]` removes AAPL with this sentence although three of the five selected are stocks. "most of the other assets" would hold.
- The crypto note is accurate (571 is the real number of weekend and holiday dates). Whether to show it every time, shorten it or fold it into a detail view is a presentation choice for the app-builder.

**R2 · The `get_prices` docstring no longer matches the code.** Owner: data-engineer.
- `data.py:125-126` says that if Yahoo has nothing the snapshot is used and `source` is "snapshot". Since N4 that is only so when at least one requested ticker is in the saved data. One sentence.

**R3 · `test_f4_empty_result_shape_when_all_dropped_but_dates_exist` still passes with the fix removed.** Owner: data-engineer.
- `tests/test_data.py:194-200`. Since the N1 change, `clean` itself returns (0, 0) when every ticker fails rule 1, so the line in `_package` (`data.py:90`) is not what this test exercises. That line still matters when tickers are kept but share no date, for example two tickers with disjoint dates, where `clean` returns (0, 2). A test with that input would cover it.

**R4 · A window entirely after the saved data, during an outage, is explained as "no prices returned".** Owner: data-engineer.
- Evidence: outage, preset tickers, 2026-11-28 to 2026-12-15: `AAPL removed: no prices returned.` for each ticker after the saved-data note. There is a note when the saved data starts late (`data.py:152-155`) and none when it ends before the window. Rare: it needs custom dates later than the last snapshot refresh, or a snapshot older than the whole window (F6).

## Not verified

- Intraday bar when `end` is today during market hours, and a partial Yahoo failure (today is a Sunday; unchanged from the first review).
- `scripts/refresh_snapshot.py` not run (unchanged in this round).
- Yahoo reachable from Streamlit Community Cloud, and CI on GitHub with these files: only after the push.

---

# Change review · US-dollar-only rule · 2026-11-29

Scope: the uncommitted change to `src/optimizer/data.py` and `tests/test_data.py` against commit `db4a66a`: `quote_currencies`, the rejection step in `get_prices`, the split into `_prices_for`, and 7 new tests. Requirement: `docs/PLAN.md` state matrix (US-dollar assets only in v1, USD-quoted crypto included, other currencies rejected with the owner's message). Method as before: real Yahoo (yfinance 1.8.0, reachable), a copy of the project outside the repo, broken copies of `data.py` outside the repo.

## Verdict

**PASS. Safe to commit and push.** Accept and reject decisions are right for every asset type I tried, the decision uses the currency Yahoo reports, rejected tickers are not downloaded and do not vote on the calendar, and the tests are offline.

**One item to fix before the ticker input goes live in Part 6 (U1):** when the currency lookup fails and the download works, a non-USD asset enters the results with no trace. It needs a note. Everything else is low.

## Checks rerun

- Preset, Yahoo versus simulated download outage, window ending 2026-11-29: 3 years (752, 10), 5 years (1255, 10), 10 years (2513, 10) on both paths; `assert_frame_equal(rtol=1e-4)` passes for all three; notes unchanged.
- `ruff check`: All checks passed. `ruff format --check`: 15 files already formatted. `pytest tests/test_data.py tests/test_package.py tests/test_app_smoke.py`: 42 passed. No quant test files were present in the tree when I ran, so there is nothing to list separately.
- Offline proof: same guards as before, now also counting real `yfinance.Ticker` constructions. 42 passed, 0 socket attempts, 0 real `yfinance.download` or `yfinance.Ticker` calls. The autouse fixture `usd_everywhere` replaces `quote_currencies` in every test; the one test of the real function replaces `yf.Ticker`.
- Real outage under the same guards (lookup and download both blocked): the lookup returns `None` for every ticker in 0.1 s; the preset comes from the snapshot, (19, 10), with the saved-data note; `["AAPL", "7203.T", "KO"]` gives the two preset tickers from the snapshot and `7203.T removed: the saved data only covers the example portfolio.`

## 1. Accept and reject decisions (real lookup)

| Ticker | Currency reported | Outcome |
|---|---|---|
| AAPL, BRK-B (US stocks), SPY (ETF) | `USD` | accepted |
| BTC-USD, ETH-USD | `USD` | accepted, with the calendar note when mixed with stocks |
| TM, TSM, SAP (USD-quoted ADRs) | `USD` | accepted |
| WALMEX.MX, AAPL.MX | `MXN` | rejected |
| 7203.T | `JPY` | rejected |
| SAP.DE | `EUR` | rejected |
| HSBA.L, VOD.L | `GBp` (pence) | rejected |
| CSPX.L, VUSD.L (USD share classes on London) | `USD` | accepted |
| RY.TO | `CAD` | rejected |
| DLR-U.TO, XUS-U.TO (USD units on Toronto) | `USD` | accepted |
| NESN.SW, 0700.HK | `CHF`, `HKD` | rejected |
| ^GSPC (index), GC=F (gold future), VFIAX (mutual fund) | `USD` | accepted |
| ^MXX | `MXN` | rejected |
| EURUSD=X | `USD` | accepted |
| MXN=X, USDMXN=X | `MXN` | rejected |
| ZZZZQQ (typo) | lookup raises `KeyError('currency')`, so `None` | not rejected here; then `ZZZZQQ removed: no prices returned.` |

All outcomes follow the rule as written, and the suffix plays no part: London and Toronto listings are split correctly by currency. Two consequences worth knowing, not defects: an index, a future and a currency pair quoted in dollars are accepted (they are US-dollar series, though not assets one can simply buy), and the rule says nothing about them.

Currency codes came back clean and upper case for all 28 real tickers. The comparison is exact (`data.py:156`), so a value such as `usd`, ` USD` or an empty string would be rejected with the currency message; I forced those values to confirm. That errs on the strict side and I saw no such value from Yahoo.

## 2. The fail-open choice

Forced by replacing `quote_currencies` with one that returns `None` for every ticker, download real:
- `["AAPL", "MSFT", "KO", "7203.T", "WALMEX.MX"]`: result (1218, 4) with WALMEX.MX in it, priced in pesos. Notes mention only calendars and gaps.
- `["AAPL", "MSFT", "SAP.DE"]`: result (1238, 3) with SAP.DE in euros.

So yes, there is a path where a non-USD asset reaches the results silently: the lookup fails for that ticker and the price download succeeds. I could not provoke it with real traffic. The two calls go to the same host, so a full outage takes both down and nothing leaks (verified above). The realistic cases are a rate limit that hits some of the lookups (the lookups are 10 parallel requests fired just before the download, from an address shared with other apps on the Cloud), and a change in yfinance that makes `fast_info["currency"]` fail for every ticker, which would switch the rule off with no symptom because a typo already produces the same `KeyError`. See U1.

## 3. Notes, order, empty result

- Text: `7203.T removed: only US-dollar assets in this version; other currencies are coming.` The owner's sentence with a lower-case first word after the ticker prefix.
- Order: rejection notes first, then everything else. Example with Yahoo up, `["AAPL", "walmex.mx", "MSFT", "7203.T", "BTC-USD", "TM"]`: (1255, 4), the two rejection notes, then the 571 dates calendar note.
- All rejected, `["7203.T", "SAP.DE", "HSBA.L"]`: (0, 0), `source="yahoo"`, requested `start` and `end`, `dropped` lists all three, notes are the three rejections then `No ticker has usable prices for these dates.` Matches `docs/CONTRACTS.md`. Nothing is downloaded.
- Download outage with the lookup working, `["TSLA", "AAPL", "7203.T", "KO"]`: `source="snapshot"`, (1255, 2), notes in this order: 7203.T rejected, the saved-data note, `TSLA removed: the saved data only covers the example portfolio.`
- Typo plus non-USD only, `["ZZZZQQ", "7203.T"]`: empty, 7203.T rejected, then the "Check the symbols or try again later." note and `ZZZZQQ removed: no prices returned.`

## 4. Cost and the thread pool

| Call | Time here |
|---|---|
| Lookup, preset (10 tickers) | 0.41 s |
| Lookup, 1 ticker | 0.23 s |
| Lookup, preset plus a typo | 0.66 s |
| Lookup, 29 mixed tickers | 2.0 s |
| Download alone, preset, 5 years | 0.80 s |
| `get_prices`, preset, 3, 5 and 10 years | 1.2 s each |
| `get_prices`, preset plus a typo | 1.1 s |

The rule adds about half again to the preset load. Acceptable, given that the app caches the result.

Thread pool (`data.py:126-127`): no shared state of ours; each task builds its own `yf.Ticker` and returns one value; `pool.map` keeps the order and `zip(..., strict=True)` guards the pairing. `one` catches `Exception`, so nothing escapes the pool. One ticker works (0.23 s); an empty list never reaches the pool (`data.py:153-154`). More than 10 tickers queue.

## 5. The new broad `except`

`data.py:121-124` wraps a single expression that is entirely yfinance (`yf.Ticker(ticker).fast_info["currency"]`). None of our own logic runs inside it, so it cannot hide a programming error of ours the way F3 did. What it can hide is a yfinance failure or interface change, which is the U1 case.

## 6. Tests against broken copies

| Rule broken | Tests that fail |
|---|---|
| Never reject | `test_currency_non_usd_is_rejected_and_never_downloaded`, `test_currency_rejected_ticker_does_not_change_the_others`, `test_currency_all_rejected_gives_the_empty_result`, `test_currency_rejection_notes_come_before_snapshot_notes` |
| Reject when the lookup returns `None` | `test_currency_lookup_failure_does_not_reject` |
| Rejected ticker still downloaded, then removed | `test_currency_non_usd_is_rejected_and_never_downloaded` |
| Rejection notes after the others | `test_currency_rejection_notes_come_before_snapshot_notes` |
| Lookup exception not caught | `test_quote_currencies_reads_currency_and_failure_gives_none` |
| Wrong `fast_info` key | `test_quote_currencies_reads_currency_and_failure_gives_none` |
| All rejected does not return early | `test_currency_all_rejected_gives_the_empty_result` |

Seven of seven caught.

## 7. Readability

`get_prices` now reads as normalize, check currencies, delegate, prepend the rejections; `_prices_for` is the previous body unchanged. Clear, and I am not asking for a change. `_prices_for` is defined after its caller and repeats a default for `snapshot_path` that is never used; neither is worth an edit.

## Findings

### Medium

**U1 · A non-USD asset can enter the results silently when its currency lookup fails.** Owner: data-engineer. Fix before the ticker input goes live in Part 6; does not block this commit.
- Where: `src/optimizer/data.py:120-124` (failure becomes `None`) and `:156` (`None` is accepted, no note).
- Evidence: section 2 above. With the lookup failing, WALMEX.MX and SAP.DE are returned next to US stocks with no mention of currency.
- Why it matters: this is the exact outcome the owner's rule exists to prevent (returns and covariances mixing currencies), and nobody would know it happened. Failing open is the right choice for the preset and for outages; the missing piece is saying so.
- What I would ask for: for each ticker that is kept and whose currency is `None`, one note, for example "Could not confirm that X is quoted in US dollars." It costs nothing when the lookup works, it does not appear for typos (they are dropped anyway), and it would also expose a yfinance change that disables the rule.

### Low

**U2 · Rejected tickers come first in `dropped`, whatever the request order.** Owner: data-engineer.
- `data.py:163`. `["ZZZZQQ", "7203.T", "AAPL"]` gives `dropped=['7203.T', 'ZZZZQQ']`. The notes are grouped the same way, which reads well; only the list order differs from the request order restored in N6. Cosmetic.

**U3 · The comparison with `"USD"` is exact.** Owner: data-engineer.
- `data.py:156`. An empty string from Yahoo would be rejected with the currency message instead of being treated as unknown. Not observed in 28 real lookups. Treating a falsy value as `None` would be enough.

**U4 · `docs/CONTRACTS.md` still describes `dropped` as "tickers removed for missing data".** Owner: orchestrator.
- It now also holds tickers rejected for currency. One word.

**U5 · The all-rejected result ends with `No ticker has usable prices for these dates.`** Owner: data-engineer, app-builder for presentation.
- `data.py:160`. True, but the cause is the currency, not the dates. Wording only.

## Unverifiable

- A real partial rate limit (some lookups failing while the download works): reasoned and forced in process, not observed.
- Lookup time when Yahoo hangs instead of refusing: my blocked runs fail in 0.1 s; a slow timeout could add a wait before the fallback. Only observable in a real incident or from the Cloud.
- Lookup and download from Streamlit Community Cloud addresses, and CI on GitHub: after the push.
- Carried over: intraday bar on a trading day; `scripts/refresh_snapshot.py` not run.

---

# Change review · risk-free default and the two refresh scripts · 2026-11-29

Reviewed: the data-engineer's uncommitted changes on top of `c1bbdb8`: `risk_free_default`, `download_risk_free` and `RiskFreeRate` in `src/optimizer/data.py`, `data/snapshots/risk_free.csv`, `scripts/refresh_snapshot.py` (prices only again), the new `scripts/refresh_risk_free.py`, and the new tests in `tests/test_data.py`. Also, at the owner's request, the new git rule in `CLAUDE.md` and the five agent files. Both scripts were run only against a copy outside the repo; git was used read-only. Nothing in the repo was changed except this section, a section in `docs/reviews/part-4-methods.md` and one entry in `docs/STATUS.md`.

## Verdict: PASS. Safe to commit and push, with `data/snapshots/risk_free.csv` and `scripts/refresh_risk_free.py` added to the commit.

The rate is right in unit, date and size; every failure of Yahoo ends in the saved value; the saved value is what the script produces from a real download; the two scripts are separate in the code as it stands; the data layer is unchanged. One finding to fix soon (T1): the test that is meant to prove the separation does not prove the case that caused the incident, and if a script regresses the test itself overwrites the real data file.

`uv run ruff check`: All checks passed. `uv run ruff format --check`: 37 files already formatted. `uv run pytest`: 516 passed (`tests/test_data.py` 52). With sockets blocked, a dead proxy and counters on the real `yfinance.download`, `yfinance.Ticker` and the curl session: 505 passed without the app tests, 0 network attempts.

## 1. Against real Yahoo

`yf.download("^IRX", period="1mo", auto_adjust=True)` today (a Sunday): columns `("Close", "^IRX")` and the other four fields, index without timezone; last closes 4.147 (19 Nov), 4.122, 4.147, 4.168, 4.155, 4.153 (27 Nov). Yahoo names the series "13 WEEK TREASURY BILL", type index.

- `download_risk_free()` and `risk_free_default()`: `RiskFreeRate(rate=0.04153, as_of=2026-11-27, source="yahoo")`.
- **Unit:** the quote is in percent a year; 4.153 becomes 0.04153. Right.
- **Date:** the date of the last quote (Friday 27 November), not today. Right. `Ticker.history` gives the same close on the same date.
- **Size:** 4.15% is a plausible three-month Treasury bill yield.
- **Discount basis.** `^IRX` is a bank-discount yield; the same bill quoted as a bond-equivalent yield is 4.26%, 0.10 points more. For a default the user can move, in an educational tool, that changes a Sharpe ratio of the preset by less than 0.01 and does not matter. The label should say what the number is ("3-month US Treasury bill yield, Yahoo Finance, date"), not "the risk-free rate"; one line in Methodology can add that Yahoo quotes it on a discount basis.

## 2. Fallback

With `yfinance.download` replaced:

| Yahoo gives | Result |
|---|---|
| an exception; `None`; an empty frame; all NaN | saved value, `source="snapshot"` |
| last close -0.05; 25.0; 430; infinity; text | saved value, `source="snapshot"` |
| columns without the ticker level | saved value, `source="snapshot"` |
| a valid close followed by NaN | the valid close with its own date, `source="yahoo"` |
| 0.0; 24.999 | accepted (0.0 and 0.24999), `source="yahoo"` |

- **Was the saved value produced by the script from a real download? Yes.** `scripts/refresh_risk_free.py` run against the copy with real Yahoo wrote a file with the same hash as the one in the repo (`2026-11-27,0.04153`); Yahoo's close for that date is 4.1529998779.
- **The broad `except`** (`src/optimizer/data.py:237-241`): see T2.
- When the saved file itself is unusable the error surfaces (missing file `FileNotFoundError`, empty file, header only, text in the rate), which is the project's rule; see T3 for the two things to know.

## 3. The two scripts (owner requirement: the rate has its own script, which never touches the price snapshot)

**Holds in the code as it stands.**
- `scripts/refresh_snapshot.py` imports `DEFAULT_PRESET`, `SNAPSHOT_PATH`, `download_yahoo` and writes once, to its `path` (default `SNAPSHOT_PATH`). `scripts/refresh_risk_free.py` imports `RISK_FREE_PATH`, `download_risk_free` and writes once, to its `path` (default `RISK_FREE_PATH`). Neither imports the other or the other's constant.
- Shared helpers: `download_yahoo` and `download_risk_free` write nothing; there is no write call anywhere in `src/optimizer/`.
- Both now run only under `if __name__ == "__main__"`, so importing them (as the tests do) downloads and writes nothing.
- Run against the copy with real Yahoo: the rate script left `preset_prices.csv` byte-identical and rewrote `risk_free.csv` identically; the price script rewrote the prices ((2513, 10), 2016-11-29 to 2026-11-27, differences up to 5e-06 from today's Yahoo adjustments) and left `risk_free.csv` byte-identical.
- Bad data: an empty download leaves the rate file as it was (`KeyError`, nothing written); an incomplete price download leaves the price file (`SystemExit`). A value outside 0% to 25% is refused before writing. What can still be saved: a quote taken during market hours on a trading day (already on the owner's hand-check list for prices).
- **The repo files are unchanged by all of this.** `git diff --stat -- data`: nothing. `preset_prices.csv` has the same blob hash as `HEAD` (`24a9a7f`; the working copy has CRLF line ends, which git normalizes). `risk_free.csv` reads `2026-11-27,0.04153`, same hash before and after my runs. It is untracked: add it.

**The test does not fully prove it: T1.**

## 4. Tests and mutations

Offline: proven above. 21 mutations in the copy:

| Mutation | Caught |
|---|---|
| No division by 100; first row instead of last; date is today; last row taken even if NaN; fallback never used; fallback ignores its path; `source` always "yahoo"; whole plausibility range removed; lower bound removed; default path pointing at the price file | yes, 10 of 10 |
| Upper bound of the plausibility range removed | no (no test with 25% or more) |
| No rounding to five decimals | no |
| Price script writes with an incomplete download; rate script writes the saved value when the download fails | yes |
| Either script also writes the other kind of file next to its own target | yes |
| Either script ignoring its `path` argument | yes, but the failing test run overwrote the data file of the copy |
| Price script also writes the default rate file (`RISK_FREE_PATH`), from a download or a constant | **no: 52 passed, and the run overwrote `risk_free.csv` in the copy** |
| Rate script also rewrites the default price snapshot (`SNAPSHOT_PATH`) | **no: 52 passed, and the run overwrote `preset_prices.csv` in the copy** |

## 5. Regression of the data layer

Preset from real Yahoo and from the snapshot (download made to fail), windows ending 2026-11-29: 3 years (752, 10), 5 years (1255, 10), 10 years (2513, 10); same index, `assert_frame_equal` at rtol 1e-4 passes, largest relative difference 1.1e-06, 1.3e-06, 2.8e-06. `tests/test_data.py`: 52 passed.

## Findings

**T1. The separation test misses the incident it was written for, and can itself overwrite the real files. Medium. Owner: data-engineer. Fix before anyone touches either script again.** `tests/test_data.py:523-537` (`test_refresh_scripts_write_only_their_own_file`).
The test passes a temporary `path` to each `refresh` and checks that the other file does not appear in the temporary folder. A script that writes the other file at its default location, which is what the old `refresh_snapshot.py` did, is not seen: three such mutations pass all 52 tests. Worse, in that case, and also when a script ignores its `path`, the test run writes its fake data (a rate dated 2026-11-17, or 2,500 rows of 100.0) over the real file under `data/snapshots/`. What the test needs: point `SNAPSHOT_PATH` and `RISK_FREE_PATH` at the temporary folder in `optimizer.data` before loading the scripts (they copy the constants at import), and assert that the two real files have the same bytes before and after.

**T2. The broad `except` also covers the parsing. Low. Owner: data-engineer.** `src/optimizer/data.py:237-241`.
"Any failure means the saved value" is a fair design for a slider default, and the result says `source="snapshot"` with its date, so it is not silent the way F3 was. The cost: the `try` wraps `download_risk_free`, which also selects the column, converts and checks. If a yfinance update changes the frame layout, every call falls back and the default goes stale with no error anywhere (forced above: columns without the ticker level). The test frames match what Yahoo returns today (checked). Cheap guard: the app shows the date and the source next to the default, which it needs anyway.

**T3. The saved file. Low. Owner: orchestrator (commit), data-engineer.**
- `data/snapshots/risk_free.csv` is untracked. Without it the fallback raises `FileNotFoundError` on the Cloud the first time Yahoo fails. `scripts/refresh_risk_free.py` is untracked too.
- The saved value is not range-checked on reading (a file saying 4.153 is returned as 415%). The script cannot write that, so only a hand edit could.
- No age limit: a fallback from months ago is returned as is. The date is in the result; show it.

**T4. Small. Low. Owner: data-engineer.**
- Negative bill yields (seen briefly in 2020) are treated as implausible and replaced by the saved value. Acceptable; say so in the docstring.
- `scripts/refresh_risk_free.py:13-15`: `rf = (download_risk_free())` wrapped over three lines by the formatter because of the trailing comment; move the comment above the line.
- Test gaps: the upper bound and the rounding (section 4).
- `data.py:36`: the comment on `PriceData.dropped` still says "for missing data" (carried over; the contract was corrected).

**For the app-builder (not reviewed here):** call `risk_free_default` through the cache (one network call, about 0.3 s); show the date and the source.

## `docs/CONTRACTS.md`: what the orchestrator must update for this change set

- Add `RiskFreeRate(rate, as_of, source)` and `risk_free_default(path=RISK_FREE_PATH) -> RiskFreeRate` (latest `^IRX` close divided by 100, rounded to five decimals, accepted in [0, 0.25); saved value when Yahoo fails; raises only if the saved file is unusable). `download_risk_free()` is the helper the script uses.
- Layout: `data/snapshots/` now holds `preset_prices.csv` and `risk_free.csv`; `scripts/` has `refresh_snapshot.py` (prices only) and `refresh_risk_free.py` (rate only); the `data.py` line should mention the risk-free default.
- `CLAUDE.md`: the Commands section could list the two scripts; "Technical decisions, Data" mentions only the price snapshot.

## The git rule (owner request)

**Present and identical in all six files.** `CLAUDE.md:43` ("Git belongs to the orchestrator", in the agent team section) and a last paragraph "Git: read only." in `.claude/agents/app-builder.md`, `data-engineer.md`, `devops.md`, `quant.md` and `reviewer.md`, word for word the same. `devops.md:11` was also changed from "verify before every push" to "verify and report; the orchestrator does the push", so no agent file still tells an agent to push. It is consistent with the standing permission in the decisions log (the orchestrator commits and pushes) and with `CLAUDE.md:112` (destructive operations need the owner).

**Is it clear? Yes for the case that happened; three gaps in the wording.**
1. The rule is "never run a git command that changes anything", followed by eight examples. The general sentence covers everything, but an agent reading the list as the definition could think the rest is allowed. Not named: `rm`, `mv`, `apply`, `am`, `switch`, `merge`, `rebase`, `pull`, `fetch`, `cherry-pick`, `revert`, `branch`, `tag`, `worktree`, `config` (setting), `update-index`. `git checkout -- file`, `git stash` and `git clean` are covered by name. Say "for example" before the list and add `rm`, `mv`, `apply`, `switch`, `merge`, `rebase`, `pull`.
2. The allowed list (`status`, `diff`, `log`, `ls-files`, `check-ignore`) reads as complete, and it leaves out read-only commands a review needs: `show`, `rev-parse`, `hash-object` (without `-w`), `cat-file`, `blame`, `config --get`. In this review I used `git show HEAD:path` (to a file outside the repo), `git rev-parse`, `git hash-object` and `git config core.autocrlf` (reading), besides the five listed. Either add them or say "any command that only reads".
3. Restoring without git: `git show HEAD:file > file`, or copying an old version back by hand, changes nothing through git and still undoes work. The sentence "If a file needs restoring or undoing, the agent stops and tells the orchestrator" closes this, and it is the sentence that matters most; keep it. The `gh` command (pull requests, releases) is not git and is not mentioned.

**Where it lives.** The owner asked for it, and it sits in the section the document itself calls adjustable by the orchestrator and the agents. If the owner means it as fixed, it belongs in the hard lines; that is his call. The read-only exception is the orchestrator's reading, already flagged to him in the decisions log.

## Unverifiable

- Yahoo from the Cloud, and what `^IRX` returns during market hours on a trading day (today is a Sunday).
- A real Yahoo failure for this one symbol while prices work: forced in process, not observed.
- CI on GitHub: after the push.


---

# Data layer for the Part 6 gate build · review of 30 Nov 2026

Reviewed: `src/optimizer/data.py` and `tests/test_data.py` on branch `wip/parts-5-6` (started at `8530488`, finished at `ff8a46b`; `data.py` is the same in both), against `main` at `78cc898`. Started from the code; no earlier notes were used. Nothing in the repo was changed by this part of the review except this section. Experiments that change code ran in a copy outside the repo.

## Verdict: PASS for merging to `main`

The owner's rules hold on every path I could reach: note kinds come from the reason, never from the wording; stocks, ETFs and US-dollar crypto are accepted and everything else is rejected with one note; a mixed selection keeps every asset on the stock calendar; stocks-only results are exactly what `main` gives; the saved-data entry points make no Yahoo call. Four findings, none blocking: D1 is a consequence of the rule as the owner wrote it and is his to decide, D2 is a false sentence in a rare case, D3 and D4 are about the saved file.

## What I ran

| Check | Result |
|---|---|
| `uv run ruff check`, `uv run ruff format --check` | clean |
| `tests/test_data.py`, `tests/test_package.py`, `tests/test_app_smoke.py`, `tests/test_note_presentation.py` with every way out of the machine refused and counted (socket connects other than loopback, DNS, `curl_cffi` and `requests` sessions) | 190 passed, 0 outbound attempts |
| Real Yahoo, new module against the module on `main` (`git show 78cc898:src/optimizer/data.py` in the scratch folder) | below |
| Synthetic frames through `_package` for the cases real tickers do not offer | below |
| `git diff --stat 78cc898 -- data scripts` | empty: both data files and both scripts are byte-identical to `main`; `git status` clean after every test run |

## 1. Note kinds

Every note is created as `Note(kind, text)` with a constant kind at the place where the reason is known (`data.py:105, 150, 157, 161, 180, 187, 287, 316-320, 341, 345, 348, 352`). Nothing in `data.py` reads the text of a note. Against the owner's table: removals of every reason, the three "Could not confirm" notes, "Data ends on", the three saved-data notes, "Yahoo Finance returned no prices", "No ticker has usable prices" and "No tickers were given" are warnings; "left out" (both wordings), "removed because a price was missing" and the crypto line are info. The rewritten `tests/test_note_presentation.py` checks this table on the rendered page for every template (see the app report of the same date).

## 2. Asset types, against real Yahoo

One lookup of twelve tickers (2.3 s cold, including the import of `yfinance`; the ten example tickers 0.96 s and 0.98 s warm):

| Ticker | Yahoo says | Result |
|---|---|---|
| AAPL, TSM (ADR) | USD, EQUITY | kept, `equity` |
| SPY, TLT (bond), SH (inverse) | USD, ETF | kept, `etf` |
| BTC-USD | USD, CRYPTOCURRENCY | kept, `cryptocurrency` |
| ^GSPC | USD, INDEX | removed, type reason |
| GC=F | USD, FUTURE | removed, type reason |
| EURUSD=X | USD, CURRENCY | removed, type reason |
| VFIAX | USD, MUTUALFUND | removed, type reason |
| WALMEX.MX | MXN, EQUITY | removed, currency reason |
| ZZZZQQ (typo) | nothing | "ZZZZQQ removed: no prices returned.", no "Could not confirm" note |

One request with all twelve gave (1255, 6), one note per removed ticker in request order, then the crypto line. `asset_types` held the six kept tickers in column order. `risk_free_default` still reads `^IRX` (`data.py:367`), which the type rule never sees.

## 3. Mixed calendar, against real Yahoo (five years to 27 Nov 2026)

| Selection | New module | Module on `main` | Frames |
|---|---|---|---|
| AAPL, MSFT, BTC-USD | (1255, 3), crypto line | (1255, 3), "572 dates left out" | identical |
| AAPL, BTC-USD, ETH-USD | (1255, 3), all kept, crypto line | (1827, 2), AAPL removed | differ, as the owner wanted |
| BTC-USD, ETH-USD | (1827, 2), no note | (1827, 2) | identical |
| AAPL, MSFT, KO | (1255, 3) | (1255, 3) | identical |
| AAPL, MSFT, ARM (late listing) | (1255, 2), ARM removed | same | identical |
| AAPL, MSFT, SUI20947-USD (crypto listed in 2023) | (1255, 2), crypto removed for no full history | same | identical |
| KO and five crypto assets | (1255, 6), all kept | (1827, 5), KO removed | differ, as the owner wanted |
| AAPL, MSFT, TM, BTC-USD | (1255, 4) | (1255, 4) | identical |
| The example, 3, 5 and 10 years, from Yahoo | (754, 10), (1255, 10), (2514, 10) | same | exactly equal (`assert_frame_equal(check_exact=True)`) |
| The example, 3, 5 and 10 years, snapshot path (download forced empty) | (754, 10), (1255, 10), (2513, 10) | same | exactly equal |

For AAPL, BTC-USD, ETH-USD the index of the frame equals the index of AAPL alone, with no weekend row. The fold is exactly price to price: the first three Monday returns of BTC-USD on the frame equal Monday's close over Friday's close from the raw daily series to the last digit (for example -0.05626342862927458 on 6 Dec 2021), and the growth over the whole period is the same on the frame and on the raw series (1.0356327112 both). On a synthetic series the Monday return equals Saturday, Sunday and Monday compounded. Nothing is lost.

Synthetic cases (two years of daily prices, stocks with no weekend prices):

| Case | Result |
|---|---|
| One stock, four crypto | all five kept on 523 trading days, crypto line |
| Crypto with 3 gaps on trading days | kept; "3 dates removed because a price was missing for: C1 (3)." (info) and the crypto line |
| Crypto with 60 gaps on trading days | "C1 removed: no price on 11.5% of the trading days (limit 5%)."; no crypto line |
| The only stock is a late listing | stock removed for no full history; the crypto assets keep their daily calendar (731 rows) |
| Crypto listed after the window starts | crypto removed for no full history; the stock keeps its calendar |
| Crypto only, both types unknown | daily calendar, no crypto line |
| Stocks with one extra Saturday for one of them | "1 date left out: half or more of your stocks and ETFs had no price on it (prices existed for: S3)." |
| Crypto only with dates left out | the "your assets" wording (also in the tests) |
| Empty request | `asset_types` is `{}`, one warning |

## 4. `saved_prices` and `saved_risk_free`

- No Yahoo call: with `yfinance.download` and `yfinance.Ticker` replaced by counters, three calls of `saved_prices` and one of `saved_risk_free` counted 0; in a fresh interpreter neither `yfinance` nor `sklearn` is in `sys.modules` afterwards.
- Frames exactly equal to the snapshot path of `get_prices` for 3, 5 and 10 years; `source` "snapshot"; no notes (the snapshot path of `get_prices` carries the fallback warning, `saved_prices` does not); `asset_types` all "equity" in column order.
- Errors: "Not in the saved data: NVDA."; "No tickers were given."; "The saved data starts on 2016-11-29, so it does not cover 11 years.". Lower case and duplicates are normalised.
- The window rule is the app's (`pd.DateOffset(years=...)` back from the last saved date).
- The lazy import: no caller or test refers to `data.yf` any more; the full suite passes.

## 5. Scripts and data files

Both scripts and both data files are byte-identical to `main`. Tests cannot write to `data/snapshots/`: the working tree was clean after every run, including the rewritten note test, which writes its damaged copy of the prices to a temporary folder.

## 6. Findings

**D1 (medium-low; data-engineer; the owner decides). When Yahoo's type lookup fails for crypto assets, a visitor's stock can still be removed.** `data.py:134`, with `:176`. An unknown type votes on the calendar as non-crypto, which is the owner's rule as written. Consequence: one stock and two crypto assets whose lookup returned nothing (or a lookup that failed for all three) gives a daily calendar and "S1 removed: no price on 28.5% of the trading days (limit 5%).", the outcome the owner called a defect. It needs the lookup to fail while the download works, so it is rare, and the page also shows "Could not confirm that C1 is a stock, an ETF or crypto ..." for each. Reproduce offline: `data._package(frame, ["S1", "C1", "C2"], start, end, "yahoo", [], types={"S1": "equity"})` with S1 priced on weekdays only. Options for the owner: accept it for v1; or treat a ticker of unknown type that has weekend prices as crypto for the calendar only.

**D2 (low; data-engineer). The crypto line can appear in a crypto-only selection and is then false.** `data.py:158-161`. The note is added when some but not all kept tickers are known crypto. Two crypto assets, one with an unknown type: the unknown one sets a daily calendar (731 rows, 208 on weekends) and the page still says "Crypto is measured on stock trading days; weekend moves are included in the next trading day's return." Reproduce: `_package(frame, ["C1", "C2"], ..., types={"C2": "cryptocurrency"})` with both priced every day. No test covers a mix of known crypto and unknown types.

**D3 (low; data-engineer). The saved file's first date and the tolerance of `saved_prices` are tied only by luck.** `scripts/refresh_snapshot.py:14-15` starts the file ten years before the day the script runs; `saved_prices(..., 10)` starts ten years before the file's last close and raises `ValueError` if the file starts more than 7 days later (`data.py:258`). The distance is the days since the last close (up to 4) plus the days to the first trading day after the start (up to 3): 7 at worst, exactly the tolerance. One unusual market closure and the example's "10 years" view raises an uncaught error on the public page. No test runs `saved_prices(DEFAULT_PRESET, 10)` on what the script would write. Suggested: start the file two weeks earlier, and let the script check its own output with `saved_prices` for 3, 5 and 10 years before it writes.

**D4 (low; same cause as D3).** The saved 10-year window has 2513 rows from 29 Nov 2016; Yahoo gives 2514 from 28 Nov 2016 for the same request. On "10 years", pressing "Use the latest prices" therefore changes the first date and the figures slightly even when no price has changed. The data line shows the true dates in both cases.

**D5 (note; data-engineer).** `data.py:86`: the comment on `PriceData.dropped` still says "for missing data"; `docs/CONTRACTS.md` has the full list.

## 7. `docs/CONTRACTS.md` against the code

`Note`, `PriceData` with `asset_types` and the calendar paragraph, `RiskFreeRate`, `risk_free_default`, `saved_risk_free` and `saved_prices` match the code. Two small gaps for the orchestrator: `saved_prices` also raises `ValueError` when no ticker is given; and the package layout still lists `components/` as "sidebar, cards, tabs" although the cards are gone.

## 8. Not verified

- Yahoo's lookup and download from Streamlit Community Cloud (D1 matters more if the lookup is often refused there).
- Warrants, units and ETNs (already logged as not verified).
- A real partial failure of the lookup: forced in process, not observed.

## 9. Mutations (data)

Each change was made in a copy outside the repo and `tests/test_data.py`, `tests/test_note_presentation.py` and `tests/test_app_smoke.py` were run against it.

Caught: a rejection downgraded to info (6 in the data tests, 1 in the note test); the type checked after the currency (1); an unknown type rejected (6, and 26 in the other two files); crypto voting on the calendar (5); the crypto line shown for a crypto-only selection (3) or when the crypto asset was dropped (1); `saved_prices` calling the lookup (1, and 7 app tests); the fallback warning attached to `saved_prices` (3, and 4 app tests); an unknown type counted as crypto (1); "Data ends on" downgraded to info (1, and 1); the crypto line made a warning (2, and 1); a "Could not confirm" note downgraded to info (2, and 1); saved data typed "unknown" (1); the crypto-only wording never used (1, and 2); mutual funds accepted (1); ETFs rejected (5); the `saved_prices` window off by a year (4, and 9 app tests); a partial result for a ticker that is not saved (1); `yfinance` imported at the top of the module (1); another symbol for the risk-free rate (2); the singular form dropped (2).

Two gaps:

| Change | Result | Owner |
|---|---|---|
| The kind of the "left out" note taken from its text (`Note(INFO if "left out" in text else WARNING, text)`) | `tests/test_data.py` passes; only `tests/test_note_presentation.py` fails (2 tests). The data tests' own rewording check keeps the phrase or does not reach this note | data-engineer |
| `asset_types` also listing dropped tickers | no test fails; `docs/CONTRACTS.md` says kept tickers only | data-engineer |

Also not covered by a test: D1 and D2 above (a mix of known crypto and unknown types).
