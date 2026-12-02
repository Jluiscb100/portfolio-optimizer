# Change review: the two-voter rule (data rule 3)

Date: 2 Dec 2026. Reviewer. Branch `wip/two-voters` at `26af288`, reviewed as `git diff main...wip/two-voters` (main at `7d088fa`). Files changed: `src/optimizer/data.py`, `tests/test_data.py`, `docs/methodology.md`, `docs/STATUS.md`.

**Verdict: PASS for merging to `main`.** No blocking or medium findings; four low ones below.

## What changed

With exactly two voters (stocks, ETFs or tickers of unknown type; or two crypto when the selection is all crypto), each voter is measured on the other's dates, Monday to Friday unless both are crypto. A voter over 5% missing is removed; the calendar then comes from the voters that remain (a survivor keeps its own dates; if neither remains, from the other kept tickers). Before, the calendar of two voters was their intersection, so rule 2 could never drop either of them and one with many gaps cost the other its dates.

## Evidence

All scripts are in the reviewer's scratch folder, outside the repo. The old module is `git show main:src/optimizer/data.py`, loaded side by side with the new one.

**1. Nothing changes with one voter, three or more, or a pair that both pass.** 20,000 random frames (0 to 5 stocks, 0 to 2 crypto, 0 or 1 daily ticker of unknown type; 60 to 400 calendar days; random gaps from 0 to 20%, runs of gaps, late starts, empty columns, stray weekend rows on stocks). Compared: prices (`DataFrame.equals`), `dropped`, and every note's kind and text.

| Group | Frames | Identical |
|---|---|---|
| Not exactly two voters | 15,021 | 15,021 |
| Two voters, the new rule drops no voter | 873 | 873 |
| Two voters, the new rule drops a voter (the intended change) | 3,546 | n/a |

Saved snapshot, example portfolio: 3 years (754, 10), 5 years (1255, 10), 10 years (2513, 10); no drops, no notes; prices, dates and notes identical to `main`. All 45 pairs of the example's tickers at 3, 5 and 10 years: 0 of 135 differ. `tests/test_example_figures.py` is not in the diff and passes.

**2. Properties on the changed cases.** 1,768 random two-voter frames (914 with one survivor, 506 with none, 348 with both): 0 failures of these checks: every voter removed by the rule has a "removed: no price on N% of the trading days" note; no "left out" or "removed because a price was missing" note names a removed ticker; with one survivor the result's dates are exactly the survivor's own dates on which every kept ticker has a price, and no "left out" note appears.

**3. Real Yahoo data (5 years to 30 Nov 2026), old vs new on the same download.**

| Selection | `main` | This branch |
|---|---|---|
| AAPL, 900901.SS (Shanghai B-share in USD) | (1167, 2), "131 dates left out" | (1254, 1), "900901.SS removed: no price on 6.9% of the trading days (limit 5%)." |
| AAPL, CSPX.L (London-listed USD ETF) | (1226, 2), "61 dates left out" | identical |
| AAPL, BTC-USD with the type lookup forced to fail | (1254, 2), "572 dates left out ... BTC-USD" | identical (the weekday guard at work) |
| AAPL, MSFT, 900901.SS | (1254, 2), 900901.SS removed at 6.9% | identical |

So two voters now give the same answer as three for the same troublesome ticker.

**4. Scenarios asked for in the brief** (synthetic, old vs new):

| Case | Result on this branch |
|---|---|
| Stock and ETF on different holiday calendars (3.8% and 2.5%) | identical to `main` |
| US stock and London USD ETF (2.8% and 2% own holidays) | identical to `main` |
| Two crypto only, one with 10% gaps | it is removed; the other keeps all 100 daily dates (repo test) |
| Two stocks plus crypto, one stock with gaps | it is removed; the other keeps all its dates; crypto follows them; crypto note kept (repo test) |
| Three asked, one dropped by rule 1 | the two left are measured on each other (repo test) |
| Unknown-type daily ticker next to a complete stock | both kept, weekdays only, as on `main` (repo test; also real, above) |
| Unknown-type daily ticker next to a stock with 10% gaps | stock removed; the unknown ticker keeps its daily dates (313 weekend rows), as it would alone |
| Three voters: two stocks and an unknown daily ticker | identical to `main` |
| A stock whose data stops halfway | removed at 49.9%; the other keeps all its dates (before: half the period lost) |
| Saved-data fallback, AAPL damaged (10% gaps) next to MSFT | "Yahoo Finance did not return prices ...", then "AAPL removed: no price on 10.0% ..."; MSFT on all 500 dates. With a third, unsaved ticker: it is removed as not saved (rule 1 path) and the pair rule still applies |
| Both voters over the limit on each other (two crypto, about 6% each) | both removed, nothing usable ("No ticker has usable prices for these dates.") where `main` kept both with 113 dates left out. Three crypto with the same gaps are also all removed on `main`, so this is rule 2 applied consistently, not a new hole |

**5. The tests would catch a regression.** Run against `main`'s `data.py`: 6 of the selected tests fail (the five new two-voter tests that expect a drop, and the edited `test_r3`). Run against a copy without the weekday guard: `test_two_voters_a_complete_stock_next_to_a_daily_ticker_of_unknown_type_is_kept` fails. Run against a copy where the rule leaks to three or more voters (`len(voters) >= 2`): 30 of the 40 seeded cases of `test_three_or_more_voters_and_one_voter_are_unchanged` fail. The edited old tests (`test_n3`, `test_singular_and_plural_in_date_counts`, the two `us_and_jp` uses) still exercise the "left out" note with its names, singular and plural, now with gaps under the limit; `tests/test_note_presentation.py` is unchanged and still asserts that its scenarios cover every wording template (its only two-voter scenario, AAPL and MSFT from the saved data, is complete and unchanged).

**6. Notes.** No template, wording or kind changed (`git diff` touches no constant). A removed voter is reported with the existing `REASON_MISSING` warning. Checked by property above: no date note blames a removed ticker.

**7. Hard lines.** No Streamlit import in `src/optimizer/` (grep empty). `context/` not tracked (`git ls-files context` empty; ignored by `.gitignore:10`). The diff has no private paths, emails or em dashes.

**8. Checks.** `uv run ruff check`: All checks passed. `uv run ruff format --check`: 64 files already formatted. `uv run pytest` (full suite, once): 1603 passed, 0 failed, 0 skipped, in 485 s.

## Browser step (the methodology sentence is on screen)

A fresh copy of the app on port 8617, driven with agent-browser, at 1400 px and 390 px; stopped afterwards.

- Typing 900901.SS next to AAPL in the sidebar: "A note on the data: 900901.SS removed: no price on 6.9% of the trading days (limit 5%)." then the single-asset sentence ("With a single asset there is nothing to split: every method holds 100% of AAPL ..."), the table with 100% in every column. Header band, Space Grotesk and Inter, method colors in the table headers and checkboxes, the right-aligned table figures and the alert colors look as before.
- Methodology tab, "How the data is cleaned", rule 3 shows the new sentence in full at both widths, in Inter, left-aligned like the other three rules of the list (list items were left-aligned before this change), with no overflow at 390 px.
- Opening a link `?assets=AAPL+900901.SS`: the page shows "A note on this link: 1 asset in this link had no usable prices and was left out." and the address becomes `?assets=AAPL`; 900901.SS is not named. This is the link notice approved in Part 7c (N2 there) and happens identically on `main` with three assets (`?assets=AAPL+MSFT+900901.SS`); it is not caused by this change, but the two-asset case now reaches it.

## Findings

| # | Level | Where | What and why | Owner | Reproduce |
|---|---|---|---|---|---|
| L1 | low | `src/optimizer/data.py`, the weekday guard | The guard removes weekends but not exchange holidays. Next to a daily ticker of unknown type (a crypto whose type lookup failed), a stock is measured with its own exchange holidays counted as gaps: 3.7% to 3.95% for a US stock over the saved 3, 5 and 10 years, so about 1% of real gaps is enough to remove it, and a stock on a 6% holiday calendar is removed (synthetic: "SS removed: no price on 5.5% ..."), after which the result moves to the unknown ticker's daily calendar. On `main` both were kept; with three voters the holidays are never counted. Real AAPL beside a lookup-failed BTC-USD is unaffected. Accept and log, or decide otherwise | data-engineer (decision: orchestrator) the saved AAPL, last 5 years, with 1.5% of its prices blanked at random (seed 3), next to a complete daily column `U` passed as `unknown=("U",)`: "AAPL removed: no price on 5.1% of the trading days (limit 5%).", result (1825, 1) on every calendar day |
| L2 | low | `src/optimizer/data.py`, `_missing` | On an empty reference `_missing` returns NaN; the survivor test (`<=`) treats NaN as failing while the rule 2 loop (`>`) treats it as passing, so the ticker stays kept, unnamed, with no prices. Only when the other voter has no weekday price at all (contrived; `main` also returned NaN there) | data-engineer | voter A on weekdays, voter B with weekend prices only: `dropped == ['B']`, prices `(0, 1)` |
| L3 | low | `tests/test_data.py`, `test_r3_kept_tickers_with_no_common_date_give_the_empty_result` | The test now asserts both tickers are removed, so the name no longer says what it checks | data-engineer | read the test |
| L4 | low | `docs/methodology.md`, Data, rule 3 | "With exactly two stocks or ETFs" leaves out the other case the rule covers, a selection of exactly two cryptocurrencies (tested in `test_two_crypto_only_the_survivor_keeps_its_daily_dates`). Otherwise true and plain; "no majority" is a fair simplification of "a majority means both" | orchestrator | read the sentence |

Not findings: the both-removed outcome (scenario table) matches what three or more voters already do; the link notice that does not name the asset is the Part 7c wording (N2 there, owner's).
