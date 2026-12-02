# Review · Merge B · code, tests, numbers, hard lines, documents

Date: 2026-12-02. Reviewer: fresh session. Level: full review, the code half. The browser pass is a separate task and a separate file; nothing in this file was looked at in a browser, and the look of the page (the Risk tab's cards, the heatmap's colours on screen, the phone-width notices under the asset box) is **not verified here**.

Scope: everything on `wip/merge-b` since `main`, `git diff main...c5b192e`, head `c5b192e`, working tree clean when I started (27 files, 1,891 lines added, 131 removed). I ran read-only git only (`rev-parse`, `diff`, `show`, `ls-files`, `check-ignore`, `status`). My own recomputation script lives in my scratch folder, outside the repo. Nothing in the repo was changed by me except this file.

## Verdict

**PASS for merging to `main`**, provided the browser pass (the other half of this review) also passes. No blocking or medium finding. Four low findings below; none changes a figure on screen or a hard line.

## Findings

| Id | Severity | File | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| B1 | low | `docs/methodology.md`, section "Risk contribution", last paragraph | "Shares of volatility instead of variance would not add up in this way." is not right as written. The Euler split of volatility, `w_i (Σw)_i / σ_p`, adds up to `σ_p`, and each term divided by `σ_p` is exactly `RC_i`: the shares of volatility and of variance are the same numbers. What does not add up is each asset's stand-alone volatility `w_i σ_i`. | The Methodology tab is read by the finance-literate visitor; a wrong aside costs credibility (red lines: V(A) reasonable basis). The formula and the figures are right; only this sentence is not. | quant | `w_i(Σw)_i/σ_p ÷ σ_p = w_i(Σw)_i/(w'Σw)`; checked numerically on the saved prices: identical to 1e-16. Suggested wording: "Each asset's own volatility, weighted, would not add up to the portfolio's, because it ignores how the assets move together." |
| B2 | low | `app/components/tab_risk.py`, `render` | When every ticked method failed (only reachable by ticking one method that fails), the risk-contribution card still shows its heading and the intro "Each dot is the share of a portfolio's risk...", then nothing: no dots and no sentence saying why. The concentration block above shows dashes, which follow the owner's rule, but the card reads as an empty state. | `docs/PLAN.md` UX criterion: no empty states. Edge case, so low. | app-builder | `tests/test_app_risk.py::test_only_a_failed_method_selected_still_draws_the_tab` builds exactly this page (`chart(at, "risk") is None`); read `risk_markup(at)`: the intro is there, no chart, no note. A one-line note from `labels` ("No method you ticked has a result here.") or hiding the intro would close it. Look in the browser pass if possible. |
| B3 | low | `docs/methodology.md`, "Risk contribution" (shown in the Methodology tab) | The methodology passage types an illustration with numbers: "an asset with 10% of the money can bring 25% of the risk". | Hard line 2 says numbers on screen come from code. This is a hypothetical, plainly framed ("can bring"), like the existing "Equal weight over N assets gives 3/N", so I do not count it as a breach; logged so the owner sees it once and decides. | orchestrator (owner's call) | `grep -n "10% of the money" docs/methodology.md` |
| B4 | low | `app/Home.py` `screen_link_assets` / `data.py` notes | Already logged as pending owner decision by the orchestrator, recorded here so it is not lost: a typed ticker Yahoo knows but sent no prices for is named with the general note "NVDA removed: no prices returned.", while it stays in the address and the links. The page says "removed" for an asset it keeps. | Wording mismatch, not a data error. | data-engineer (text in `src/optimizer/data.py`), on the owner's decision | `tests/test_app_address.py::test_a_typed_asset_yahoo_sent_no_prices_for_is_named_and_kept_in_the_address` asserts both "NVDA removed" in the text and `NVDA` in the address. |

No other finding. The rest of this file is the evidence.

## A. Lint, format, the suite

| Command | Result |
|---|---|
| `uv run ruff check` | All checks passed! |
| `uv run ruff format --check` | 62 files already formatted |
| `uv run pytest -p no:cacheprovider -q` | **1522 passed**, 0 failed, in 487 s |

## B. Hard lines

| Line | Check | Result |
|---|---|---|
| 1 | `grep -rln "import streamlit\|from streamlit" src/` | no match. The new package code (`portfolio_returns`, `growth_of_one`, `Drawdown`, `max_drawdown`, `unanswered`) imports only numpy, pandas and the package |
| 2 | Numbers only from code | Every figure in the Risk tab is a package value printed through `labels.percent`, `labels.number` or `Metric.show` (`concentration_table`, `shares_table`, the chart's `customdata`, the heatmap's `text`). `tests/test_app_risk.py` pins the dots to `result.risk_contribution` (atol 1e-12) and the printed text to the formatter. Numbers typed in the new copy: "100%" (the definition: shares sum to 100%), "−1" and "1" (the correlation's bounds), and the methodology illustration in B3. Drawing constants only in `charts/risk.py` |
| 3 | Yahoo only | No new data source or data file. `unanswered` is derived from the same `yfinance` lookup and download |
| 4 | `context/` | `git ls-files context` lists nothing; `git check-ignore -v context/` names `.gitignore:10`; the diff never quotes `context/` |
| 5 | Secrets, private paths, emails | Every tracked file searched for drive and home paths, `Desktop/projects`, email addresses, and key/secret/token/password assignments: no match. No `.env`, `secrets.toml` or credentials file tracked |
| 6 | Palette | Every colour literal the diff adds under `app/`: `#1A1A24` ink, `#6B6878` secondary, `#E4E1EC` line, `#FFFFFF` surface, and `rgba(26, 26, 36, 0.14)` (ink at 14% for the hover shadow, already used four times on `main`). `charts/risk.py` uses only theme constants: `BLUE #3A8DF2`, `VIOLET #820AD1`, `SURFACE`, `INK`, `LINE`, `LINE_LIGHT`, `SECONDARY` and `METHOD_COLORS` (the contract's map, pinned by `test_the_dots_are_the_packages_shares...`). The heatmap's scale is blue, white, violet, interpolated between palette colours, as the existing sequential scale in `theme.py` does. No new colour |
| 8 | Disclosures | `page.footer`, the disclosure block of `docs/methodology.md` and `docs/PLAN.md` section 7 are not in the diff. The disclosure tests of earlier parts pass in the suite |
| 9, 10 | Git | Read-only commands only |

## C. Math, recomputed independently

Script of my own on `data/snapshots/preset_prices.csv` (2,513 dates, 10 tickers, 2016-11-29 to 2026-11-27), five random Dirichlet weight vectors, seed 7. Largest absolute difference against the package:

| Quantity | My method | Largest difference |
|---|---|---|
| Growth of 1 USD | explicit loop, `v_t = v_{t-1} (1 + r_t · w)` from 1.0 | 7.1e-15 |
| Maximum drawdown depth | running maximum, scan of every date | 2.2e-16 |
| Peak, trough, recovery dates and duration in price dates | same scan, first date at or above the peak after the trough | identical in all five (e.g. peak 2020-02-19, trough 2020-03-23, recovery 2020-06-05, 75 price dates) |
| Risk contribution shares | `w_i Σ_j S_ij w_j / w'Sw` by explicit sums | 1.1e-16; every vector sums to 1 within 1e-12 |
| Correlation, sample | `np.corrcoef` of the daily returns | 2.2e-16; diagonal 1 within 2e-16 |
| Correlation, Ledoit-Wolf | `sklearn.covariance.LedoitWolf` fit directly, then `Σ/σσ'` | 2.2e-16 |

Ledoit-Wolf "pulls correlations towards zero" (the caption and the methodology): true in general, not only on this data. scikit-learn shrinks towards `μI` (μ the mean variance): off-diagonals scale by `(1-δ)` and each variance becomes `(1-δ)σ_i² + δμ > (1-δ)σ_i²`, so every `|ρ_ij|` shrinks. On the saved prices the mean `|ρ|` off the diagonal goes from 0.352 to 0.343.

Drawdown edge cases, each run directly: flat series, rising series and a single date give `NO_DRAWDOWN`; a fall never regained gives `recovered=False` and both durations `None`; a recovery exactly at the peak value counts as recovered; a plateau at the peak takes its last date as the peak; two equal depths take the earliest trough; a fall from the first date works. All match the docstring and `docs/CONTRACTS.md`. An empty series would raise in `np.argmax`; `growth_of_one` always has at least one date, so it cannot happen from the app.

`asset_statistics`: periods now required (no caller in `app/` yet; `labels.py` notes it for the Data tab); cv is NaN for a negative mean (checked); std is the sample one whatever the estimator. `portfolio_returns` matches weights by label (shuffled weights give the same series). `historical_var_cvar` now uses it: same arithmetic, and the VaR and CVaR tests and pinned example figures still pass.

`top3_weight` with fewer than three assets is the sum of all weights (100%), which the methodology now says.

## D. The Risk tab against the owner's decisions of 2 Dec

| Decision | Where | Evidence |
|---|---|---|
| Ticked methods only | `render`: `methods = [m for m in METHODS if m.key in view.selected]` | `test_unticking_a_method_removes_it_from_every_risk_block` |
| Failed ones as dashes | `no_value()` in both tables; no dots for them | `test_a_failed_method_has_dashes_and_no_dots`; the edge case in B2 |
| VaR and CVaR not repeated | not in `CONCENTRATION_ROWS` or anywhere in `tab_risk.py` | `test_the_risk_tab_does_not_repeat_var_and_cvar` |
| Concentration block with top 3 | `CONCENTRATION_ROWS = ["effective_n", "max_weight", "top3_weight"]`, each with its bubble and "Learn more"; `Top 3 weight` methodology section restored | `test_the_concentration_block_is_the_packages_figures`, `test_each_concentration_row_and_block_has_a_definition...` |
| Heatmap follows the estimator, with a caption | `cache.inputs_for(..., view.covariance, ...)` then `metrics.correlation(inputs.cov)`; caption `CORRELATION_SOURCE[view.covariance]` | `test_the_heatmap_follows_the_chosen_estimator_and_says_which`; C above |
| Shares sum to 100%; negatives and above 100% honest | dots unclipped; `share_range` always takes in zero and every share; hedge note only when a drawn share prints below 0.0% | `test_a_negative_share_and_one_above_100_are_drawn_unclipped_and_explained` (-30% and 125%), `test_the_hedge_line_shows_only_when_a_drawn_share_is_below_zero` |

The heatmap's `z` is clipped to [-1, 1] for the colour only; the printed figure is the unclipped value. Hover and table read the same formatter. Asset names are escaped (`test_asset_names_are_escaped_in_the_risk_tab`).

## E. The test-expectation changes in five app test files

I read every changed line. None loosens a check that still applies:

- **Tab index 2 to 3 for Methodology, and a `risk` case added** (`test_app_tabs`, `test_app_methodology`, `test_app_links`, `test_app_address`): follows from the new tab order in the contract. The parametrised tab tests gained a `("risk", 2)` row, so coverage grew.
- **Link and bubble counts** (`test_app_links`, `test_app_methodology`, `test_app_smoke`): the counts went up by exactly what the Risk tab adds (three headings and three rows: `7 + 5 + 3 + 1 + 3 + 3`). The old `len(found) == len(set(found))` became an exact statement: the only duplicates allowed are `effective-n` and `largest-weight`, and `len(found) == len(set(found)) + 2`. The id-uniqueness assertion in `test_app_smoke` is kept, with the six new controls named one by one in `RISK_CONTROLS`, and the native-popover test now compares lists, not sets, which is stricter.
- **`frontier_charts` helper** (`test_app_tabs`): filters `plotly_chart` elements whose id ends with `-frontier`. It is used in three alt-text assertions that compare to a one-element list, so a missing or doubled frontier still fails, and if the id scheme changed the list would be empty and the assertions would fail, not pass. The one test that counts every chart now pins all three by id in order (`["frontier", "risk", "correlation"]`) and still checks theme and mode bar on each, so it covers more than before.
- **`test_app_address`**: `notices()` now reads the main area only, because a typed entry's notices are also drawn in the sidebar; the sidebar copies are tested in `tests/test_app_phone_notices.py` (6 tests, including that a link's notices never go to the sidebar). `everything_shown(..., box_copies=False)` removes only sidebar `po-notice` elements, and only in the link-versus-typed equality comparisons; every "never named" check (`whole_page`, `page_and_box`, `everything_shown` by default) still reads the sidebar in full. In `test_a_note_about_a_kept_asset_of_a_link...` the link side is read in full and the typed side without box copies, which also asserts the link page has no box copies. The old pinned test of the partial-answer gap was replaced by four tests of the new behaviour (held back, unknown still left out, lookup-also-failed still dropped, typed kept and named), as the owner's decision requires.

## F. The partial answer and the cache

- `get_prices` lists in `unanswered` only tickers in `dropped` with no prices in this download and a lookup that answered (`any(clean_info[t])`); type or currency rejections and poor-data drops are not listed (7 tests in `test_data.py`).
- `Home.dropped_for_good`: nothing on a full outage, else `dropped` minus `unanswered`. Traced a mixed link `AAPL NVDA ZZZZQQ TSLA` with NVDA unanswered by hand through `leave_out` then `hold_back`: `tickers` still holds the original list (`leave_out` assigns a new one), so the confirmed list is `AAPL ZZZZQQ TSLA`, the box shows `AAPL TSLA`, one left out and one unchecked are counted, and the address keeps `AAPL NVDA TSLA`. That is what `test_an_unknown_asset_in_a_partial_answer_is_still_left_out` asserts.
- Typed path: `assets_dropped(dropped_for_good(data))` replaces the earlier `if not no_answer` guard, so a no-answer run now clears the unused list (A1).
- `cache.yahoo_prices` raises `NotFromYahoo` for a result with `unanswered`, so a partial answer sits only in the two-minute `recent_prices` cache and is never kept for an hour. `test_a_price_answer_without_one_good_asset_of_a_link_holds_it_back` clears the two-minute cache and shows the reloaded link brings all three back.

## G. The one script: Back leaves the app

`app/assets/anchor.js`:
- no less-than sign (`grep -c "<"` gives 0);
- no `fetch`, `XMLHttpRequest`, `sendBeacon`, `WebSocket`, storage or cookie;
- `pushState` is replaced by a function calling `replaceState` on `window.history` and, inside `try`, on `window.parent.history` only when `window.parent !== window`. On a cross-origin parent, reading `window.parent.history` throws a `SecurityError` (History is not on the cross-origin allow list), which the empty `catch` swallows, so the app's own half still applies and nothing breaks. A sandboxed frame also throws and is caught;
- re-running in a new frame document (after a "Learn more" page load) wraps the parent again, but the wrapper calls `replaceState`, which is never wrapped, so there is no recursion;
- `test_the_script_makes_every_address_write_replace_the_current_history_entry` pins the swap word for word and forbids `history.back`, `go`, `forward`, `length` and `.state`.
The outer-page half can only be seen on the Cloud; the hand-check after each deploy is in "Resume here".

## H. Copy

New on-screen copy (`labels.py` Risk block, methodology passages): plain English, one or two sentences behind each "?", descriptive and never a recommendation (`context/red-lines.md`). No em dash in any added line (the only `—` in the diff is inside a test that asserts its absence). `GAP` in `charts/risk.py` is ` `, an em space, not a dash. "−1" uses the minus sign U+2212.

## For the browser pass and the orchestrator

- Not done here, by design: the look. Worth a glance in the browser pass: the risk card when only a failed method is ticked (B2); the heatmap's cell text contrast on dark violet and blue cells; the sidebar notices at 390 px.
- Pending owner decisions already logged by the orchestrator and consistent with the hard lines: no highlight in the concentration block; generic hedge note; "MSFT and MSFT" on the diagonal hover; correlation computed per redraw; figures in cells up to 12 assets; sidebar copy said once; drawdown shown as a fall; deepest drawdown's duration; the "removed" note (B4).
