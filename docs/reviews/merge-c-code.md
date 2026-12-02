# Merge C, code review · 2 Dec 2026

Level: full review, code half, of `wip/merge-c` at `b9e306c` (`git diff main...wip/merge-c`, 21 files, working tree clean). The browser pass is a separate report done in parallel; this review started no app server and no browser. Git: read-only commands only. Files changed by this review: this file only. Scratch scripts lived in the session scratch folder, outside the repo.

## Verdict

**PASS for merging** (code half). The Data tab's figures equal an independent recomputation exactly; the owner's decisions are in place; the new data note fires in the right cases and leaves `dropped`, `unanswered` and the link handling unchanged; the methodology matches the code; the hard lines hold; lint, format and the full suite are green. Three low findings and two notes, none blocking. Merging still needs the browser report's PASS.

## Findings

| Id | Severity | File | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| L1 | low | `app/components/tab_data.py:151` | The tab builds the full `Inputs` (uncached `cache.inputs_for`, which estimates the covariance) only to read `periods_per_year`. At 30 assets over 10 years this costs 47 ms per run with Ledoit-Wolf (2 ms with sample), on every rerun of the page, since every tab is drawn on each run. `annualization_factor(dict(view.types))`, the very rule `build_inputs` applies (`estimators.py:153`) and that `Home.py:135` already calls, gives the same number at no cost. | Small cost, but it is paid on every slider move, and adding to the Risk tab's own call. Simpler too (coding standard 1). The docstring in `labels.py:1-5` would change with it. | app-builder | Scratch `perf.py`: random 30 x 2515 prices; `build_inputs(px, 0.04, 0.1, "ledoit_wolf")` 47.0 ms, `"sample"` 2.0 ms; everything else the tab computes is under 4 ms. |
| L2 | low | `tests/test_app_data.py:257-277` | The prices grid's six-decimal format for an asset priced below 1 (`tab_data.py:125`) is never exercised: the test only sees the example, all priced above 1, and asserts `{"%.2f"}`. | A regression in that branch (for example a cheap crypto shown as 0.00) would go unnoticed. | app-builder | Read `grid.number_format`; no test passes a price below 1. |
| L3 | low | `tests/test_metrics.py:152-161`, `tests/test_app_data.py:151` | "n/a when the mean is zero" is tested only for a negative mean; the exact-zero boundary has no test. It works: I checked by hand that a series with mean exactly 0.0 gives `cv` NaN and the cell `<td class="po-table__none">n/a</td>`. | The owner's rule says "zero or negative"; a change from `mean > 0` to `mean >= 0` would pass every test. | quant | Scratch `check_stats.py`, last block: `asset_statistics(pd.DataFrame({"Z": [0.01, -0.01, 0.01, -0.01]}), 0, 252)` gives mean 0.0, cv NaN. |
| N1 | note | `app/labels.py:655-658` (`STATS_LEDOIT_WOLF`) | "this column stays the sample volatility": the Sharpe column also uses the sample volatility under Ledoit-Wolf. The methodology says it implicitly (the formula uses σ). Merge D must add the Inputs tab to this sentence (already logged in STATUS). | Wording precision only. | app-builder (optional, with merge D) | Read the label; `asset_statistics` uses `std` in `sharpe`. |
| N2 | note | `app/components/tab_data.py:129` | The returns grid holds the returns times 100 so the printf format shows "%". Streamlit's own grid toolbar (data export is not disabled in `.streamlit/config.toml`) may then export percent units without the sign, unlike the "Download the returns (CSV)" file in fractions. Not checked: it needs a browser. | Two exports of the same table could disagree on units. | browser reviewer to check; app-builder if confirmed | Open the Data tab, expand "Daily returns", use the grid's download icon. |

## 1. Numbers, recomputed independently

Script `check_stats.py` in the scratch folder: reads `data/snapshots/preset_prices.csv` directly, slices the window (last date minus N years), computes simple returns, mean x A, sample standard deviation x sqrt(A) with divisor T - 1, min, max, CV with NaN for mean <= 0, Sharpe, with plain numpy; and formats each cell with its own rule (`f"{v*100:.1f}%"` and so on).

| Period | Rows (package vs raw slice) | Max abs difference, package vs mine (rf = 4.153% saved, 0, 4.25%, 8%) | CSV equal to the package, every column, full precision | `risk_free_rate` column equal to the rf | Screen cells differing from my formatting |
|---|---|---|---|---|---|
| 3 years (2023-11-27 to 2026-11-27) | 754 / 754 | 0.0 | yes | yes | 0 of 60, each rf |
| 5 years (2021-11-29 to 2026-11-27) | 1255 / 1255 | 0.0 | yes | yes | 0 of 60, each rf |
| 10 years (2016-11-29 to 2026-11-27) | 2513 / 2513 | 0.0 | yes | yes | 0 of 60, each rf |

- A real "n/a" case in the saved data: UNH over 3 years has a mean of -5.0% and CV NaN, printed "n/a".
- Crypto only: calendar-day prices labelled `cryptocurrency` give `periods_per_year` 365 and the package's statistics equal mine with A = 365 (difference 0.0); one crypto and one equity give 252.
- Ledoit-Wolf: `asset_statistics` with the Ledoit-Wolf inputs' factor is identical to the sample one (`DataFrame.equals`), so the volatility does not move; the app test `test_the_volatility_is_the_sample_one_and_says_so_whatever_the_estimator` also checks the rendered table is unchanged after switching.
- Formatting: percent with 1 decimal (average return, volatility) and 2 (worst and best day), CV 2 decimals, Sharpe `SHARPE_DECIMALS` (2), the same as the comparison table. Negative zero is avoided by `+ 0.0`.
- CSV: missing CV is an empty field (test `test_a_missing_statistic_is_an_empty_field_in_the_file`); prices and returns files equal the package's frames exactly, dates as `YYYY-MM-DD`.

## 2. The owner's decisions

- Sample volatility always, labelled: column "Volatility (sample)", its definition, the note under the table, and an extra sentence only while Ledoit-Wolf is chosen. Matches the package (`ddof=1`).
- CV "n/a" when the mean is zero or negative: package `(std / mean).where(mean > 0)`; screen `NOT_AVAILABLE`.
- Note wording: `TEXT_NO_ANSWER = "{ticker}: Yahoo Finance sent no prices this time. Try again later."` gives exactly "NVDA: Yahoo Finance sent no prices this time. Try again later." (asserted verbatim in `tests/test_data.py`), kind warning.
- Cases (`src/optimizer/data.py`): used when the ticker's lookup answered (currency or type) and the download had nothing for it, on the Yahoo path (partial answer, missing or all-empty column) and when Yahoo sent nothing and nothing is saved. Not used for a ticker whose lookup also failed (keeps "removed: no prices returned.", may be a typo), nor when the saved data stands in (keeps "the saved data only covers the example portfolio." or "no prices returned." for a window outside the file). These are the cases the contract describes and they are consistent with `unanswered`'s own rule. The note's criterion (`looked_up`, `any(clean_info[t])`) is the same as `unanswered`'s.
- `dropped` and `unanswered` are computed as before (lines 334-338 unchanged in logic); the new tests assert both lists. No file of the app's link handling changed (`Home.py`, `address.py`, `sidebar.py`, `cache.py` untouched), and the app never parses a note's wording (no match for `removed:`, `REASON_` or `Try again` under `app/`). A link's held-back assets are re-fetched out of the selection before the notes are drawn, so their names still never appear; the Data tab only shows the kept columns of `view.prices`.
- Pending owner decisions (`risk_free_rate` column, "Best day" label, the two-voter case) are logged in STATUS with the conservative option in place.

## 3. Methodology

- The temporary first sentence is gone from `docs/methodology.md`, with `labels.METHODOLOGY_NOT_SHOWN` and its filter; the test now asserts the document and the tab both lack it and the page opens on "This page explains how every number in the app is built."
- "Statistics for each asset" matches the code: A as elsewhere, sample divisor T - 1, worst and best day simple and not annualized, CV = σ/μ only for μ > 0 and "n/a" on screen, Sharpe with the same r_f, the three downloads. Labels on screen use the same names.
- No sentence names a tab that does not exist: no mention of an Inputs or Returns tab, "next version" or "coming"; the tabs named are Comparison, Risk and Data.
- Headings identical to `main` (`diff` of every `#` line: none), so every anchor is unchanged. Disclosures section untouched by the diff (all eight items present).

## 4. Ids, links, address

- The two block titles are `div role="heading"` via the shared `page.block_heading`, no id; the tab draws no `st.title/header/subheader`; expander labels are not Methodology headings; every id in the tab starts with `po-def-data-` (test `test_nothing_in_the_tab_takes_the_id_of_a_methodology_heading`).
- "Learn more": the heading and the six column keys go to `#statistics-for-each-asset`; the series block to `#returns-and-inputs` (the section defining daily simple returns). Both keys added to `METHODOLOGY_SECTIONS`; the existing test checks every key names a heading.
- `?tab=data` opens index 3 with no warning and the address stays `{"tab": "data"}`; Methodology moved to index 4 and its links still open it. No change to `address.py`.
- No leftover `po-risk-` class anywhere in `app/` or `tests/`.

## 5. Hard lines and standards

- No Streamlit under `src/optimizer/` (grep: none).
- `context/` ignored (`.gitignore:10`), nothing tracked (`git ls-files context`: empty).
- No private paths, emails or names in the diff (grep for drive paths, `/Users/`, email patterns: none).
- Colors in the new CSS: `#1A1A24` and `#6B6878` only, both in the palette.
- No em dash in any new on-screen string (the only two in the diff are inside test assertions); the tab's code holds no sentence of its own (test).
- Simplicity: one small module, clear helpers, no defensive code beyond the NaN check the rule requires. One simplification available (L1).

## 6. Performance

- 30 assets x 10 years (2515 rows): returns 0.4 ms, statistics 2.7 ms, table HTML 3.3 ms (4 KB), Arrow of the returns 2.3 ms; the inputs call is the only notable cost (L1).
- The grids use `lazy=True` (Streamlit 1.67: rows sent as viewed), in closed expanders.
- Downloads: `data` is a function (built on click; the returns file is 1.6 MB and takes 133 ms to build, paid only on click), `on_click="ignore"` (no rerun), served deferred (test checks `ignore_rerun` and `deferred_file_id`).
- Cache: the prices come from the existing cached loaders; the tab adds no cache of its own, which is fine at these costs.

## 7. Tests and commands

- `uv run ruff check`: All checks passed. `uv run ruff format --check`: 64 files already formatted.
- `uv run pytest` (full, once): **1550 passed** in 431 s, 0 failed, 0 skipped.
- Meaningful: the app tests read the figures back from what is sent to the browser and compare with the package exactly (a change in annualization, estimator, rounding or precision fails them); the crypto test fails if 252 is used; the download test fails without `on_click="ignore"` or with an eager file; the data tests pin the exact wording and both lists in each case. Gaps: L2, L3.
