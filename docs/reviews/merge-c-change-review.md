# Merge C, change review of the fix wave · 2 Dec 2026

Scope: `git diff c77cc47 361c3da` on `wip/merge-c` (`app/assets/style.css`, `app/components/tab_data.py`, `app/labels.py`, `tests/test_app_data.py`, `tests/test_metrics.py`, `docs/STATUS.md`) and what it affects. Findings checked against `docs/reviews/merge-c-browser.md` and `docs/reviews/merge-c-code.md`.

## Verdict

**PASS for merging to `main`.** The blocking D1 and the medium D2 are closed, measured in a real browser at 390 and 1400 px; every low finding and both notes are closed or answered; no regression found in the other bubbles, the comparison table, the method selector, the Comparison layers or the Risk tab's cards. Two low notes below, neither blocking.

## Findings

| # | Level | Owner | What |
|---|---|---|---|
| C1 | low (note) | app-builder | At 390 px, when the page opens on a tab hidden past the edge (`?tab=methodology`), the bar starts at the left: the selected tab is cut and its underline fades out under the new right-edge fade. One tap on any tab scrolls it into view (measured), so nothing is unreachable. Same cut as before the fix; the fade only softens it. Optional: scroll the selected tab into view on load, with merge D's seven tabs. |
| C2 | low (note) | app-builder | `STATS_LEDOIT_WOLF` now names "the volatility and Sharpe columns"; the coefficient of variation also uses the sample volatility. True as written (and the note above it says the volatility is always the sample one), just not exhaustive. Optional, together with merge D's Inputs-tab edit of the same sentence. |

## Each finding of the full review

| Finding | State | Evidence |
|---|---|---|
| D1 (blocking): heading bubble under the keys row; "Learn more" untappable at 390 | **Closed** | 390 px, `?tab=data`: "Statistics for each asset" bubble at x 16 to 374, y 440 to 492; at five sample points inside it and at the centre of "Learn more", `elementFromPoint` returns the bubble (the link itself). A real tap (agent-browser click, not script) on the "i" then on "Learn more" lands on `?tab=methodology` with Methodology selected. 1400 px: real hover, screenshot shows the bubble fully over the keys row, no key text through it. Screenshots: scratch `data-head-bubble-390.png`, `data-head-hover-1400.png`. |
| D2 (medium): heading bubbles off screen at 390 (Data and Risk) | **Closed** | 390 px: Data headings 16 to 374 (both); Risk "Concentration", "Risk contribution" and "Correlation" headings 16 to 374, 33 to 357, 33 to 357. Viewport 390, so all inside with 16 px margin. |
| Browser L1: tab bar at 390 | **Closed** (see C1) | 390 px: bar 16 to 374, content 33 px wider. Computed mask: at scroll 0 right edge fades (`linear-gradient(to right, black calc(100% - 40px), transparent)`), at 15 both edges, at 33 (end) left edge only; animation `po-tabs-edge` on `scroll(self inline)`. At the end, Methodology's text and violet underline are fully visible. 1400 px: bar 380 to 1320, no overflow, computed `mask-image: none` at every scroll position: nothing changes on desktop. Tab clicks at 390 (Methodology, Comparison, Data, Risk) each select the tab and set the address (`?tab=methodology`, none for Comparison, `?tab=data`, `?tab=risk`); clicking Methodology scrolls the bar to its end. Streamlit's own small scroll chevron is still drawn at the hidden edge; the fade does not hide it. |
| Browser L2: "Asset" header indent | **Closed** | Text start of "Asset" and of the first ticker: 392 and 392 at 1400 px, 25 and 25 at 390 px. Comparison table header padding unchanged (25.6 px at 1400, 22.4 px at 390); the rule targets `.po-table--data` only. |
| Browser L3: row lines stop at the sticky column | Not reproduced (agreeing with the fix wave) | 390 px screenshot: row lines run through the sticky asset column. |
| Code L1: `annualization_factor` instead of building the inputs | **Closed** | `tab_data.py:151` uses `annualization_factor(dict(view.types))`; `cache` import gone. `PriceData.asset_types` is keyed by exactly the price columns (`data.py:214`), so `build_inputs`'s "described" guard always holds and both give the same number. Checked: crypto-only 365/365, crypto plus stock 252/252, equity 252/252, ETF 252/252, under sample and Ledoit-Wolf. Same call as `Home.py:135`. Docstrings in `tab_data.py` and `labels.py` updated. |
| Code L2: six-decimal price format untested | **Closed** | `test_a_price_below_one_shows_six_decimals_in_the_grid`: MSFT scaled below 1 gets `%.6f`, AAPL `%.2f`, returns `%.2f%%`. |
| Code L3: CV at a mean of exactly zero | **Closed** | `test_asset_statistics_cv_nan_when_mean_is_exactly_zero`: mean exactly 0.0 asserted, CV NaN, std and Sharpe finite. Would fail under `mean >= 0`. |
| N1: Ledoit-Wolf wording | **Closed** (see C2) | "You chose Ledoit-Wolf under More options: the portfolios and the Risk tab's correlation use it, while the volatility and Sharpe columns here keep the sample volatility." True: `asset_statistics` computes Sharpe from the sample `std`. No em dash. |
| N2: grid's own export | **Conclusion confirmed** | 1400 px, both grids expanded and hovered: toolbar buttons are "Show/hide columns" and "Fullscreen" only, no download. The CSV buttons are the one export. |

## Regressions looked for

Every visible `.po-info` bubble opened (click plus focus) and probed at five points and at its "Learn more", on Comparison, Risk and Data, at 390 and 1400 px: 15, 18 and 20 bubbles (method selector, comparison table, Comparison layers, Risk headings, Risk cards and share table, Risk charts, Data headings and keys). **None covered at any point, every link on top, every bubble inside the screen at 390** (left 16 to 33, right 313 to 374). The heading row's new `z-index: 7` does not cover the Risk cards' bubbles that open downward. The sidebar has no `.po-info` (Streamlit's own help icons). The new CSS adds no colour.

## Commands

- `uv run ruff check`: All checks passed.
- `uv run ruff format --check`: 64 files already formatted.
- `uv run pytest`: 1556 passed, 0 failed, 0 skipped, in 599.6 s (the six new tests among them; 1550 before the wave).

## Browser step

Done: one fresh copy (`streamlit run app/Home.py --server.port 8761 --server.headless true`, port checked free first), my own headless agent-browser session (the shared Playwright browser was in use by another session, so it was not touched). Widths 390 x 844 and 1400 x 900. Copy and session stopped at the end (port 8761 free). Screenshots in the reviewer's scratch folder, not committed: `data-head-bubble-390.png`, `data-head-hover-1400.png`, `tabbar-meth-start-390.png`, `tabbar-meth-end-390.png`.
