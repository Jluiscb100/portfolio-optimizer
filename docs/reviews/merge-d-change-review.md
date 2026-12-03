# Merge D, change review of the fix wave · 2 Dec 2026

Level: change review of `wip/merge-d` at `f64ef1c` against `f74e76a` (the commit the full review passed: `docs/reviews/merge-d-code.md`, `docs/reviews/merge-d-browser.md`). Only what changed and what it affects. Git: read-only commands only. Files changed by this review: this file only. Scratch scripts and screenshots live in the session scratch folder, outside the repo.

## Verdict

**FAIL for merging to `main`**, on one blocking finding: the full suite is red (1 failed, 1650 passed). The new `cell()` in `app/components/tab_returns.py` chooses its CSS class by testing the text it shows, which the project's own rule test forbids. Otherwise the fix wave is good: every finding sent to it is closed (code M1, L3, L4, L5; browser L1, L2), the wording is true to the code and follows the owner's decisions of 2 Dec, the hard lines hold, lint and format are clean, and the browser step on a fresh copy found no problem beyond two lows. After CB1 is fixed, a change review of that one function plus the full suite is enough; the browser result below still holds if the markup stays the same.

## Findings

| Id | Severity | Owner | File | What | Why it matters | How to reproduce |
|---|---|---|---|---|---|---|
| CB1 | **blocking** | app-builder | `app/components/tab_returns.py:62-65` (`cell`) | `words = ' class="po-table__words"' if text in (NOT_YET_RECOVERED, NO_FALL) else ""` decides by the text of a message. `tests/test_note_presentation.py::test_no_file_in_app_decides_by_the_text_of_a_message` fails: `{'app\\components\\tab_returns.py': ['line 64: looks inside a message: text in (NOT_YET_RECOVERED, NO_FALL)']}`. The fix wave's log says only the touched app test files were run (85, 120, 13), so this was not seen. | `main` only takes a green suite (hard line 10). The rule exists so that a change of wording can never change behaviour. | `uv run pytest -q tests/test_note_presentation.py -k decides_by_the_text` (fails in 3 s). Suggested fix: decide from the drawdown, not the string, for example let `summary_table` pass `words=falls[key].depth == 0 or not falls[key].recovered` for the recovery row, or have `recovery()` return the text and the flag together. |
| CR1 | low | app-builder | `app/charts/returns.py:31` (`date_ticks`) | The new date-tick rule has no test: no test reads `tick0`, `dtick`, `tickformat` or `nticks` of the growth chart (`grep -n "date_ticks\|nticks" tests` finds only other charts' `dtick`). | The overlap it fixes is only visible in a browser; a change of the thresholds (2 and 6 years) or the format would pass the suite. A three-line test (under 2 years, 2 to 6, over 6) would pin it. | `grep -rn "date_ticks\|nticks\|M24" tests` |
| CR2 | low | app-builder (cosmetic, accept or merge E) | `app/assets/style.css` (`.po-table--returns td.po-table__words`) | At 1400 px when every recovery cell reads "Not yet recovered" (`?assets=BTC-USD+ETH-USD&period=3y&tab=returns`), the cells wrap to two lines in four columns and stay on one line in the widest one (Minimum variance), and the first two row names also wrap ("Ending value / of 1 USD", "Maximum / drawdown"). Headers stay on one line. | Readable, nothing overlaps or is cut; the uneven wrap is a small visual unevenness only in that case. | Open the address above at 1400 px. |

## 1. Each finding answered

| Finding | Fix in `f64ef1c` | Checked | Closed |
|---|---|---|---|
| Code M1 (methodology says the averages follow the estimator; "expected return") | `docs/methodology.md:164`: "the average return of each asset (the same with either estimator) ... The covariance matrix and the heatmap follow the estimator chosen under "More options"" | Matches `build_inputs` (`mu` the same for both estimators, as the code review recomputed) and the tab's own caption; "Average return" as the owner ruled | yes |
| Code L3 (one-asset Maximum Sharpe names the cap) | `src/optimizer/methods/max_sharpe.py:40-48`: with `n == 1` "The asset's average return is not above the risk-free rate of X%, so the Sharpe ratio cannot be maximized."; the multi-asset sentence unchanged; new test pins the whole message | On screen: `?assets=NKE&period=3y&cap=30` shows "Maximum Sharpe. The asset's average return is not above the risk-free rate of 4.15%, ..." at 1400 and 390; `?assets=NKE+EL&period=3y` still shows "No portfolio within the cap ...". `n` is `len(inputs.mu)`, defined above. | yes |
| Code L4 (`AVERAGE_HELP` overstates) | "... It sets each portfolio's return in the comparison, and Maximum Sharpe and the efficient frontier use it to choose weights. It describes the past, not a forecast." | True to the code: portfolio return is `w @ mu` for every method; only Maximum Sharpe and the frontier optimize on it. Bubble seen at 1400 (380 to 764 px) and 390 (16 to 374 px), on screen | yes |
| Code L5 (comment slips) | `anchor.js` header rewrapped; `labels.py` comment above `TAB_INPUTS` rewrapped | No line over 100 characters in `anchor.js`, `labels.py`, `charts/returns.py`, `tab_returns.py`; comment-only change in `anchor.js` (the diff touches lines 3 to 7, all `//`) | yes |
| Browser L1 (Returns headers wrap at 1400) | Unit on its own small line under the row name, bare counts in the cells, headers `nowrap` above 640 px, hanging indent for long row names | All five method headers on one line at 1400 px for the example, NKE EL INTC, BTC ETH and 30 assets over 10 years. The row name stays the owner's "Recovery time of the deepest fall", with "in trading days" / "in days with a price" under it (12.8 px, secondary grey, visible) | yes |
| Browser L2 (Data note repeats itself) | `STATS_SAMPLE` with the sample estimator, the owner's C2 sentence with Ledoit-Wolf | Sample: "... single-day returns. The volatility here is always the sample one." Ledoit-Wolf: "... single-day returns. You chose Ledoit-Wolf under More options: the portfolios use it, and the Inputs tab shows it. The volatility, coefficient of variation and Sharpe columns here keep the sample figures." Said once in each case, both widths | yes |

Not regressed: the recovery counts equal the full review's (example 150 / 150 / 93 / 150 / 151; ending values and drawdowns unchanged), "Not yet recovered" and the crypto unit still appear where they did, the note under the table is unchanged, the info control of the recovery row opens (upwards) on hover and tap with "Learn more" on top, and its accessible name now carries the unit ("About Recovery time of the deepest fall in trading days").

## 2. Wording against the owner's decisions

- Drawdown row label "Recovery time of the deepest fall": kept exactly (test `>Recovery time of the deepest fall <span`); the unit is an added line, not a rename.
- The slider caption "With one asset the cap does not apply." and the shorter C2 sentence: unchanged, seen on screen.
- One date format: no date wording changed in this wave; the chart's hover still uses `%-d %b %Y`; tick labels are years ("2024") only.
- The new Maximum Sharpe sentence says "average return", as the owner's Part 6 rule requires.

## 3. Hard lines

- `grep -rn streamlit src/optimizer`: nothing.
- `git ls-files context`: 0 files; `git check-ignore -v context/`: `.gitignore:10:context/`.
- No em dash in the diff's `app/`, `src/` or `docs/methodology.md` lines, nor on the Returns tab at any address checked (`document.body.innerText` has no U+2014).
- No color added: the diff adds no hex color; the unit line uses the secondary grey `#6B6878` (`rgb(107, 104, 120)`).
- Numbers from code: the cells are `str(fall.duration_days)`, `usd(...)`, `percent(...)`; the only figure in the new sentence is the computed `inputs.rf`.
- No secrets, private paths or emails in the diff.

## 4. Lint and tests

- `uv run ruff check`: All checks passed. `uv run ruff format --check`: 70 files already formatted.
- Full suite `uv run pytest -q`: **1 failed, 1650 passed** in 9 min 29 s (the full review had 1650 passed; this wave adds one test, in `test_methods.py`). The failure is CB1. Reproduced alone: `uv run pytest -q tests/test_note_presentation.py -k decides_by_the_text`: 1 failed.

## 5. Browser step

One fresh copy started for this review (`uv run streamlit run app/Home.py --server.port 8766 --server.headless true`; no app was listening on that port before), own headless Chromium (Playwright from the scratch folder), a new browser per script, 1400 px and 390 px (390 with touch, mobile emulation and a 2x screen). Stopped at the end (port free, process gone); no other process touched.

| Address (Returns tab) | Width | Headers | Unit | Date ticks | Table frame |
|---|---|---|---|---|---|
| example (5 years) | 1400 | one line each | under the name | 2022 to 2026, yearly, flat, no overlap | fits (938 in 938) |
| example | 390 | wrap (phone, as designed) | under the name, at the left edge | 2022 to 2026, flat, no overlap | scrolls inside (561 in 356), row names sticky after 200 px, page 390 wide |
| `?assets=NKE+EL+INTC&period=3y` | 1400 / 390 | one line / wrap | yes | 2024, 2025, 2026 | fits / scrolls inside (765 in 356) |
| `?assets=BTC-USD+ETH-USD&period=3y` | 1400 / 390 | one line / one line | "in days with a price" | 2024, 2025, 2026 | fits / scrolls inside (898 in 356); see CR2 |
| 30 assets, 10 years | 1400 / 390 | one line / wrap | yes | 2018, 2020, 2022, 2024, 2026 (every other year), no overlap | fits / scrolls inside (563 in 356) |

No tick label carries a rotation (each `transform` is a plain `translate`). Also seen: the Data tab note with sample and with Ledoit-Wolf (section 1); the Inputs average-return bubble with the new text, on screen at both widths; `?assets=AAPL&cap=30`: no cap warning, the caption under the slider, every method 100% AAPL, Maximum Sharpe has a result (AAPL's average return is above 4.15%), so the new sentence was checked with NKE alone (section 1).
