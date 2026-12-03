# Merge D, code review · 2 Dec 2026

Level: full review, code half, of `wip/merge-d` at `f74e76a` (`git diff main...f74e76a`, 26 files). The browser pass is a separate report done in parallel (`docs/reviews/merge-d-browser.md`); this review started no app server and no browser. Git: read-only commands only. Files changed by this review: this file only. Scratch scripts lived in the session scratch folder, outside the repo; the injected regressions were made in a copy of the commit exported with `git archive` into that folder, so no file of the repo was edited.

## Verdict

**PASS for merging** (code half). Every figure on the Returns and Inputs tabs equals an independent recomputation exactly at 3, 5 and 10 years with both estimators; the move note fires on the right edges, once per asset, on both paths, in the screen's date format; the single asset never shows the cap warning for any slider or address value; `anchor.js` stays inside its contract; the hard lines hold; lint, format and the full suite are green. One medium finding (a methodology sentence that says something the code does not do) and five lows, none blocking. Merging still needs the browser report's PASS.

## Findings

| Id | Severity | File | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| M1 | medium | `docs/methodology.md:164` | "The Inputs tab shows these inputs: the expected return of each asset, the annualized covariance matrix and the correlation heatmap. They follow the estimator chosen under "More options" (sample or Ledoit-Wolf)". The average returns do not follow the estimator (`build_inputs` computes `mu` the same way for both; the tab itself says "The same with either covariance estimator."). The sentence also calls them "expected return", while the tab's heading is "Average return of each asset" (owner's rule: "Average return" on screen). | The Methodology tab shows this sentence; a reader who switches to Ledoit-Wolf and sees the average returns unchanged is told the opposite. Two names for one figure. | quant | Read the line; switch the estimator on the Inputs tab: the average-return column does not move (checked in scratch `check_math.py`, sample vs Ledoit-Wolf, 0 differences in `mu`). Suggested: "...the average return of each asset (the same with either estimator), the annualized covariance matrix and the correlation heatmap, which follow the estimator chosen...". |
| L1 | low | `tests/test_app_links.py:634-658` | The tab-bar placement in `anchor.js` is checked only by reading the source text. An injected sign flip in `anchor.js:74` (`(past > 0 ? -past : before)`, the bar slides the wrong way) passes every test. | A regression in C1 would only be seen in a browser. No JS runner in the suite, so this is a known limit; the browser pass is the guard. | app-builder (accept, or note in the hand-check list) | Mutation `bar_sign` in scratch `mutate.py`: 15 passed. |
| L2 | low | `app/assets/anchor.js:89-105` | Before merge D the timer did not start without a fragment; now it starts on every load and waits for the tab bar. In a state with no tabs (no assets, the cap warning, no usable prices) `placeTabs` returns false on every check, so the timer runs the full 15 s (150 checks) instead of stopping after one quiet second. Within the contract ("never later than 15 seconds"), harmless. | Wasted work only; a reader of the contract expects an early stop when there is nothing to do. | app-builder | Read `placeTabs` (returns false when no tab is found) and the `calm` rule. A fix is to count "no bar" as placed. |
| L3 | low | `src/optimizer/methods/max_sharpe.py:41` (pre-existing) | With one asset whose average return is below the risk-free rate, the reason under the table is "No portfolio within the cap has an average return above the risk-free rate of 4.x%...". With one asset the cap no longer applies, so "within the cap" is not the reason. | A slightly wrong reason on the single-asset page the owner just fixed. Not new in merge D. | quant | Scratch `check_one.py`: `?assets=AAPL&cap=30` with the test suite's random walk; the sentence is on the page. |
| L4 | low | `app/labels.py:726-729` (`AVERAGE_HELP`) | "The methods use it as each asset's return": only Maximum Sharpe (and the frontier) use the average return to choose weights; equal weight, minimum variance, risk parity and inverse volatility do not. | A small overstatement in a help bubble for non-experts. | app-builder | Read the label against `methods/`. Suggested: "The comparison uses it as each asset's return, and Maximum Sharpe chooses its weights with it." |
| L5 | low | `app/assets/anchor.js:3`, `app/labels.py:707-711` | Comment hygiene: line 3 of `anchor.js` is 162 characters (the comment was rewrapped by hand elsewhere); the comment above `TAB_INPUTS` breaks after "gate), the". | Readability only; ruff does not check JS or comment flow. | app-builder | `awk 'length > 100' app/assets/anchor.js`. |

Note: `docs/STATUS.md` shows as modified in the working tree during this review (not by this review); everything above is read from the commit `f74e76a`.

## 1. Hard lines

- `src/optimizer/` imports no Streamlit: `grep -rn streamlit src/optimizer` finds nothing.
- Numbers only from code: every figure on the two new tabs comes from `metrics.growth_of_one`, `metrics.max_drawdown`, `cache.inputs_for` and `metrics.correlation`, printed by `labels.percent`, `number` and `usd`. The only figures typed in copy are rule constants (the move thresholds +100% and -50% in the methodology, equal to `MOVE_UP, MOVE_DOWN = 1.0, -0.5`), not results. `tests/test_example_figures.py` is untouched and still the only file pinning example figures (grep for USD amounts, percentages and day counts in other test files finds only a synthetic `Drawdown` in `test_app_returns.py:214`). `test_saved_example_has_no_move_note` reads the saved data, but pins a property (no move note), not a figure.
- `context/`: `git ls-files context` gives 0 files; `git check-ignore -v context/` gives `.gitignore:10:context/`.
- No secrets, private paths or emails in the added lines (grep for user paths, email patterns, key, token, secret, password: none).
- Colors: the only color added is `#F0EEF5` (the palette's light line), for the covariance diagonal. Growth lines use `METHOD_COLORS`.
- Disclosures: `docs/PLAN.md` section 7 and the methodology's Disclosures untouched; their tests pass.
- Em dashes: none in `app/`, `src/` or `docs/methodology.md`; the one in the diff is a test asserting its absence.

## 2. The math, recomputed independently

Scratch `check_math.py` runs the real app with AppTest (Yahoo replaced by a failing stub, so the example opens on the saved prices) at 3, 5 and 10 years, each with sample and Ledoit-Wolf, and compares the summary table and the growth chart with plain Python: growth as a day-by-day loop of `1 + sum(w_i r_i)`, drawdown as a loop over a running peak, the peak as the last date at that peak before the trough, recovery as the first later date at or above it, formatted with my own rules. Weights are the package's (`run_all`), since the weights are not under review here. The Inputs tab is compared with `numpy.cov` (ddof 1) times 252 and `sklearn.covariance.LedoitWolf` times 252, and mean times 252.

| Period | Rows | Summary cells differing (15 per run) | Growth chart, max abs difference | Inputs cells differing (average + covariance) |
|---|---|---|---|---|
| 3 years, sample / LW | 754 | 0 / 0 | 1.8e-15 / 2.0e-15 | 0 / 0 |
| 5 years, sample / LW | 1255 | 0 / 0 | 2.9e-15 / 4.0e-15 | 0 / 0 |
| 10 years, sample / LW | 2513 | 0 / 0 | 6.2e-15 / 6.2e-15 | 0 / 0 |

Examples (sample): 5 years, equal weight 1.99 USD, -14.0%, 150 trading days (peak 2022-04-20, trough 2022-06-17, back 2022-11-22); 10 years, Maximum Sharpe 9.08 USD, -23.4%, 77 trading days (2020-02-14 to 2020-06-05). The recovery time is in price dates (`duration_days`), not calendar days (216 calendar days for the 150 trading days above), as the label says.

- Crypto only (BTC-USD, ETH-USD on the suite's random walk): "1219 days with a price" and so on, and the note "Every asset here is crypto, which has a price every day, so recovery time counts days with a price...".
- "No fall": a fake Yahoo with only rising prices gives "0.0%" and "No fall" for all five methods (no "-0.0%").
- "Not yet recovered" does not occur in the saved example; it is covered by `test_app_returns.py` (synthetic and fake data) and by `max_drawdown`'s brute-force tests.

## 3. The one-day move note

- Edges (scratch probe of `_move_notes`): exact doubling (3.3 to 6.6) gives "+100.0%", exact halving (7.77 to 3.885) "-50.0%"; +99.9% and -49.995% give nothing. Doubling and halving are exact in binary floating point, so the edges are not at the mercy of rounding.
- One note per asset, its largest move by absolute size (-60% then +125% gives the +125% day); empty prices give no note; INFO kind; computed on the final cleaned prices, appended last, on the Yahoo path, the saved-data fallback (`get_prices`) and `saved_prices`.
- The saved example at 3, 5 and 10 years gives no move note.
- Wording: "UP moved +100.0% on 2 Jan 2024. A single day this large weighs heavily on its average return and volatility, and on every portfolio that holds it." Date through `format_day` ("9 Aug 2026", "25 Dec 2026": no leading zero, short month), as are the other four data notes and the saved-data error. The contract line and the methodology sentence (`methodology.md:110`) match the code: threshold, cleaned prices, nothing removed. One detail the methodology leaves out (one note per asset, for its largest move) is harmless.
- Methodology "Returns over the period" matches `growth_of_one` (W_0 = 1 on the first price date, daily rebalanced, ending value not a compound rate) and `max_drawdown` (D_t against the running peak; peak the last date at the highest value before the fall; recovery the first date at or above it; counted in dates with a price; "not yet recovered"). It names "maximum drawdown duration" only to say this figure is not it; no label on screen uses the phrase.
- A choice for the owner, not a defect: "largest" is by absolute simple return, so a +100% day outranks a -60% day although halving is the larger move in log terms.

## 4. Single asset

Scratch `check_one.py` (suite's fake Yahoo): `?assets=AAPL&cap=N` for N in 5, 10, 29, 30, 50, 99, 100, and the invalid 3, abc, 250; then the slider moved to 5, 17, 64, 100 with AAPL alone.

- Every case: no exception, seven tabs, no "too low", "lowest cap" or cap notice, every weight 100.0%. The slider and `cap=` keep the visitor's value (5 to 99); invalid values fall back to 100 as before.
- The caption "With one asset the cap does not apply." shows exactly when the slider is below 100.
- AAPL plus MSFT at 20%: the cap warning returns and the tabs are not drawn, as expected.
- The frontier text is the owner's sentence; no other sentence gives a cap reason, except L3 (pre-existing). The Weights caption reads "Shade: darker means closer to the max weight per asset (100%)", consistent with the cap not applying.

## 5. `anchor.js`

- Still the only script (`app/assets/` holds `anchor.js` and `style.css`; `components/page.py` loads only `anchor.js`), no less-than sign, one instance per document.
- Within "The one script" in `docs/CONTRACTS.md`: it moves only `bar.scrollLeft` (the one assignment in the file), reads only the bar's and the selected tab's rectangles and `aria-selected`; no network, storage, text or input values; it stops on the first wheel, touch, key or mouse-button event, after ten calm checks, or at 15 s.
- No regression to the landing: with a fragment, `landed` requires the heading drawn and still, as before; the decode failure now means "no heading" instead of returning, which still lands nothing. The history rule is unchanged and its verbatim test passes. See L1 and L2.

## 6. Tests

- `uv run ruff check`: All checks passed. `uv run ruff format --check`: 70 files already formatted.
- Full suite (`uv run pytest -q`): 1650 passed, 0 failed, in 24 min 49 s (run in parallel with the scratch checks).
- Injected regressions, each in the scratch copy, the given tests run, the file restored and compared byte for byte:

| Mutation | File | Tests run | Result |
|---|---|---|---|
| `>= MOVE_UP` to `> MOVE_UP` | `src/optimizer/data.py` | `test_data.py -k move` | caught |
| no move notes on the Yahoo path | `src/optimizer/data.py` | `test_data.py -k move` | caught |
| recovery in calendar days | `app/components/tab_returns.py` | `test_app_returns.py` | caught |
| crypto unit always "trading" | `app/components/tab_returns.py` | `test_app_returns.py` | caught |
| one asset gets the visitor's cap | `app/components/sidebar.py` | `test_app_one_asset.py` | caught |
| Inputs always sample | `app/components/tab_inputs.py` | `test_app_inputs.py` | caught |
| one-asset frontier text off | `app/components/tab_comparison.py` | `test_app_one_asset.py` | caught |
| tab bar slides the wrong way | `app/assets/anchor.js` | `test_app_links.py -k script` | missed (L1) |

The baseline of those files in the copy passed before the mutations (53 and 15 passed). No file of the repo was edited, so `git diff f74e76a` for these files is empty.

## 7. Simplicity and standards

The new tabs are small, read top to bottom, and reuse the Risk tab's table look, heading and correlation chart; nothing is computed in the app beyond formatting and the chart's axis range. `_move_notes` is ten lines. The single-asset rule is one line in `model_controls` plus a caption. Growth is not cached (five series of up to 2,500 points, negligible). The tuple-or-string cells in `tab_inputs.table` are a small cleverness, acceptable. Comments are thorough; see L5 for two cosmetic slips.
