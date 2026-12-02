# Merge C, the browser pass · 2 Dec 2026

Level: the single browser pass of the full review of merge C (branch `wip/merge-c` at `b9e306c`, working tree clean). Code, tests and hard lines are in the other reviewer's file; the test suite was not run here.

How: my own headless Chromium (Playwright 1.63 scripts from a scratch folder outside the repo, a new browser per script), on one fresh copy of the app started for this review (`uv run streamlit run app/Home.py --server.port 8741 --server.headless true`). For the Risk heading comparison only, a second copy of `main` exported with `git archive` into the scratch folder and run on port 8742. Both copies stopped at the end. Widths 1400 and 390 px (390 with touch, mobile emulation and a 2x screen). Files changed by this review: this file only. Git: read-only commands only. Screenshots stay in the scratch folder, not in the repo.

## Verdict

**FAIL for merging to `main`**, on one blocking finding (D1): the "Statistics for each asset" heading bubble opens underneath the row of column keys, so on a phone its "Learn more" cannot be tapped and on desktop the keys draw through its text. The fix is small (stacking order and placement in the stylesheet). Everything else asked for works; the other findings are medium or low.

## Findings

| Id | Severity | Owner | Finding |
|---|---|---|---|
| D1 | blocking | app-builder | Data heading bubble sits under the column-keys row: link not tappable at 390 px, keys show through the text at 1400 px |
| D2 | medium | app-builder | Block-heading bubbles run off the right edge at 390 px (Data, and Risk since merge B) |
| L1 | low | app-builder | Tab bar at 390 px: the fifth tab is cut ("Methodol"), reachable only by swiping the bar |
| L2 | low | app-builder | Statistics table: the "Asset" header is indented 14 px from the tickers below it |
| L3 | low | app-builder | Statistics table at 390 px: row separators stop at the sticky asset column |

### D1. The heading bubble is covered by the column keys (blocking)

What: tapping or clicking the "i" next to "Statistics for each asset" opens its bubble downwards over the row "What the columns mean". That row has `z-index: 6` (`.po-data-keys` in `app/assets/style.css`), the bubble has `z-index: 5`, so the row is drawn over the bubble. At 1400 px the keys' "i" icons and labels show through the definition ("Each asset me[i]asured on its own over th[i]e ..."). At 390 px the bubble's "Learn more" (253 to 324 px across) sits under the keys row: `document.elementFromPoint` on the link returns `.po-data-keys`, and a real tap does not reach it (Playwright's tap retried for 30 s: "`<div class="po-data-keys">` intercepts pointer events").

Why it matters: the task requires the Data bubbles to stay readable and "Learn more" from a Data bubble to land on "Statistics for each asset". This is the block's own heading, the first info control a phone visitor meets on the new tab. The column bubbles reach the same section, so the content is not lost, but a control on screen that does nothing when tapped is a broken control.

Reproduce: `/?tab=data` at 390 px, tap the "i" beside "Statistics for each asset", tap "Learn more": nothing happens. At 1400 px the same click shows the icons through the text.

Fix direction: put the heading's bubble above the keys row (or lower the row's stacking), and place it so it stays on screen (D2).

### D2. Heading bubbles leave the screen at 390 px (medium)

What: block-heading bubbles open to the right from their icon, 288 px wide. At 390 px they end past the right edge and are cut (the page does not scroll sideways, so the end of the sentence is unreadable). Measured left and right edges: Data "Statistics for each asset" 242 to 530, "Daily prices and returns" 236 to 524; Risk "Concentration" 152 to 440, "Risk contribution" 195 to 483, "Correlation" 139 to 427. The Risk ones are identical on `main` (merge B); the merge B browser pass did not catch them. Merge C reuses `page.block_heading`, with longer titles, so the cut is worse. The column-key bubbles are fine: all six open at 16 to 374 px.

Why it matters: the task requires bubbles to stay on screen at 390 px; the definition is the plain-language help for non-experts.

Reproduce: `/?tab=data` or `/?tab=risk` at 390 px, tap the "i" beside a block heading.

### L1. The fifth tab is cut at 390 px (low)

The tab bar needs 391 px and has 358 (`scrollWidth` 391, `clientWidth` 358): "Methodology" shows as "Methodol". The bar scrolls sideways within itself and the page does not, so it is reachable, but nothing hints that there is more. It fitted with four tabs. Accept as Streamlit behaviour, or tighten the tab spacing at phone width.

### L2. "Asset" header out of line with the tickers (low)

The statistics table's first header has `padding-left` 25.6 px (22.4 px on a phone) while the ticker cells have 11.2 px (8 px), so "Asset" starts 14 px to the right of "AAPL". The padding comes from the comparison table, whose row labels start with an "i" icon; here the rows have none.

### L3. Row lines stop at the sticky column on a phone (low)

At 390 px the horizontal lines between rows do not cross the sticky asset column (its white background covers them); at 1400 px they run the full width. Cosmetic.

## What was checked, and what was seen

1. **Tab bar.** Five tabs in order: Comparison, Weights, Risk, Data, Methodology. `/?tab=data` opens Data at both widths. Clicking tabs works and the address follows: `...&tab=risk`, `...&tab=data`, `...&tab=methodology` (30 assets, 10 years). Tab selected 0.11 to 0.28 s after the click, no running indicator afterwards.
2. **Data tab.** Statistics table readable at both widths; asset column sticky on a phone (after scrolling the table 300 px its left edge stays at 17 px, white background). Figures: average return and volatility one decimal, worst and best day two decimals, CV and Sharpe two decimals, all right-aligned in Space Grotesk with tabular figures. "Volatility (sample)" header and the note "Average return and volatility are annualized; ... The volatility here is always the sample one." With `cov=ledoit_wolf` the note adds "You chose Ledoit-Wolf under More options: the portfolios and the Risk tab's correlation use it, while this column stays the sample volatility." Negative mean: `/?assets=MRNA+NKE+EL+PFE+INTC+TGT+BA&period=3y&tab=data` shows NKE (average return -29.8%) and BA (-4.0%) with "n/a" for the coefficient of variation, in the secondary grey `#6B6878`, right-aligned. Bubbles: all eight open on tap at 390 px and close on a tap elsewhere; hover opens and closes them at 1400 px; every info button is reachable with Tab in order (heading, its link, the six keys, the table region, the download, the second heading, the two expanders, the two downloads), with the violet 2 px focus ring, and Enter opens the bubble. The six column bubbles stay on screen at 390 px; the two heading bubbles do not (D1, D2). "Learn more" landing, click to heading at rest, heading 60 px from the top, Methodology tab selected, exactly one element with the id:

   | From | Width | Lands on | On screen | At rest |
   |---|---|---|---|---|
   | Coefficient of variation key | 1400 | "Statistics for each asset" (`h4`) | 1.51 s | 2.36 s |
   | "Daily prices and returns" heading | 1400 | "Returns and inputs" (`h3`) | 1.64 s | 1.84 s |
   | "Statistics for each asset" heading | 1400 | "Statistics for each asset" | 1.56 s | 2.37 s |
   | Coefficient of variation key | 390 | "Statistics for each asset" | 1.47 s | 1.66 s |
   | "Daily prices and returns" heading | 390 | "Returns and inputs" | 1.42 s | 1.64 s |
   | "Statistics for each asset" heading | 390 | not tappable (D1) | | |

   No duplicate ids anywhere on the Methodology page after landing.
3. **Prices and returns grids.** Both expanders closed on arrival. Dates `2021-11-29` form; prices two decimals; returns as `3.16%`, `-0.32%`; with the browser in German (`de-DE`) the returns still print `3.16%`, not `3,16 %`. Vertical and sideways scrolling inside the grids works with the Date column pinned; the page itself never scrolls sideways (`scrollWidth` equals the width at 1400 and 390 on every tab). The grids' toolbar has only "Show/hide columns" and "Fullscreen", so there is no second download that would carry the shown (times 100) values. 30 assets over 10 years (`/?assets=AAPL+...+BA&period=10y&tab=data`, 30 rows):

   | Measure | 1400 px | 390 px |
   |---|---|---|
   | Load to statistics table on screen, first load (Yahoo fetch) | 3.8 s | 1.6 s (cached by then) |
   | Same, second load | 1.7 s | 1.8 s |
   | Tab click to tab selected (Risk, Data, Methodology, Data) | 0.11 to 0.23 s | 0.11 to 0.28 s |
   | Open the prices block / the returns block | 0.08 s / 0.96 s | 0.09 s / 0.98 s |
   | Ten wheel scrolls in the returns grid | 0.74 s | 0.72 s |

   The tab stays responsive.
4. **Downloads** (example, 1400 px). Each click served one CSV from `/media/...csv`, with no rerun (no running indicator), the address unchanged (`/?tab=data`), the Data tab still open, and a page marker set before the click still there (no reload). Files: `asset-statistics-2021-11-29-to-2026-11-27.csv` (11 lines: `asset,average_return_annualized,volatility_sample_annualized,worst_day,best_day,coefficient_of_variation,sharpe,risk_free_rate`; values to 16 or 17 significant digits, e.g. AAPL `0.2060582365004283`, which the table shows as 20.6%; rate `0.0415`); `daily-prices-2021-11-29-to-2026-11-27.csv` (1256 lines, `date,AAPL,...,HD`, prices as stored, e.g. `156.4027`); `daily-returns-2021-11-29-to-2026-11-27.csv` (1255 lines, starting `2021-11-30`, fractions at full precision, e.g. `0.031577459979910794`).
5. **Methodology.** The sentence "Some sections describe charts and tabs that arrive in the next version of the app." is gone (no "next version" anywhere on the page). "Statistics for each asset" renders as an `h4` with its paragraphs and two KaTeX displays (mean and sample volatility; CV with "(μ > 0)" and Sharpe); 100 KaTeX elements on the page, 0 KaTeX errors. Justified with hyphenation at 1400 px, left-aligned at 390 px; the volatility formula fits the 390 px column.
6. **Regressions.** Comparison (frontier chart), Weights and Risk (two charts, concentration table) draw at both widths with no error box. Risk headings after the class rename: computed font, size, weight, colour, line height, margins, gap and positions identical to `main` at both widths; at 390 px the heading screenshots are byte-identical to `main`'s, at 1400 px they differ only in sub-pixel anti-aliasing of the same glyphs. Footer disclaimer ("For education only. ...") present on every tab. No sideways page scroll at 390 px on any of the five tabs.
7. **A ticker Yahoo knows but sends no prices for.** Not produced live. Typing `WBA` (delisted) gives the general note "WBA removed: no prices returned.", the case where Yahoo has nothing at all, not the new "sent no prices this time" case. Not checked in the browser.
8. **Design rules.** Colours used in the Data tab: ink `#1A1A24`, secondary `#6B6878`, white, lines `#E4E1EC` and `#F0EEF5`, violet focus ring `#820AD1`, plus the Streamlit theme's own expander and grid tints already used elsewhere; nothing new. Headings and figures in Space Grotesk, text in Inter, tabular figures. The intro paragraph is justified with `hyphens: auto` at 1400 px (page language `en`) and left-aligned at 390 px; the block intro, notes and key row are left-aligned. No em dash and no en dash on any tab.

## Note for the data-engineer (not a merge C finding)

With MRNA over 3 years the Data tab shows a best day of 176.97%. Yahoo's own series has it: adjusted close 62.96 on 2026-08-18, 174.38 on 2026-08-19, 133.32 the next day. The app shows what Yahoo sends; whether such a jump should be flagged is a data-quality question for later.
