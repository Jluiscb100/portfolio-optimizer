# Merge D, the browser pass · 2 Dec 2026

Level: the single browser pass of the full review of merge D (branch `wip/merge-d` at `f74e76a`). Code, tests and hard lines are in the other reviewer's file (`docs/reviews/merge-d-code.md`); the test suite was not run here.

How: my own headless Chromium (Playwright 1.63 scripts from a scratch folder outside the repo, a new browser per script), on one fresh copy of the app started for this review (`uv run streamlit run app/Home.py --server.port 8756 --server.headless true`). For one timing comparison only, a copy of `main` exported with `git archive` into the scratch folder and run on port 8757. Both copies stopped at the end; no other process touched. Widths 1400 and 390 px (390 with touch, mobile emulation and a 2x screen). Files changed by this review: this file only. Git: read-only commands only. Screenshots stay in the scratch folder, not in the repo.

## Verdict

**PASS.** Everything asked for works at both widths. No blocking or medium finding; four low ones and two notes below. Merge C's D1 (the Data heading bubble under the keys row) is also gone: its "Learn more" now lands at 390 px.

## Findings

| Id | Severity | Owner | Finding |
|---|---|---|---|
| L1 | low | app-builder | Returns summary at 1400 px: two method headers and the row labels wrap onto two lines |
| L2 | low | app-builder | C2 sentence says the Data volatility is the sample one twice in a row |
| L3 | low | owner (design) | Growth of 1 USD on long periods: one strong method flattens the other four lines |
| L4 | low | data-engineer / owner | A link asset with too short a history is reported as "had no usable prices" |

### L1. Returns summary wraps at 1400 px (low)

At 1400 px the summary table's headers "Minimum variance" and "Maximum Sharpe" break onto two lines while the other three stay on one, and "Ending value of 1 USD", "Maximum drawdown" and "Recovery time of the deepest fall" wrap with the second line starting under the "i" icon. The cause is the width of the recovery cells ("150 trading days"). Readable, but the comparison table above it, with the same five columns, stays on one line. Reproduce: `/?tab=returns` at 1400 px.

### L2. The C2 sentence repeats itself (low)

With Ledoit-Wolf chosen, the Data note reads: "... The volatility here is always the sample one. You chose Ledoit-Wolf under More options: the portfolios use it, and the Inputs tab shows it. The volatility, coefficient of variation and Sharpe columns here keep the sample figures." The first and last sentences both say the volatility is the sample one. Dropping the first sentence when Ledoit-Wolf is chosen would read better. Copy only; the content is right. Reproduce: `/?tab=data&cov=ledoit_wolf`.

### L3. One strong line flattens the others (low, design question)

With 30 assets over 10 years, Maximum Sharpe ends at 23.69 USD and the other four between 4.55 and 6.49 USD. On the linear axis (0 to 25.7) those four sit in the bottom fifth of the chart and are hard to tell apart, more so at 390 px. The y range covers every value (checked: range up to 25.71, maximum 24.31), so nothing is cut. A log axis would show all five, but it is harder to read for non-experts. This is the owner's call, for merge E.

### L4. "No usable prices" for an asset that is only too young (low, known)

`/?assets=MRNA+AAPL+CRCL&period=3y` shows "1 asset in this link had no usable prices and was left out." CRCL has prices; it is left out because its history starts on 5 Jun 2025, after the window starts. Typed in the asset box instead, the note is exact: "CRCL removed: no full history: first price on 5 Jun 2025, window starts 2 Dec 2023." This is the link rule already pending with the owner (link assets are counted, not named), not something merge D introduced.

### Notes (not findings)

- A failed method's cells show "–" (U+2013, an en dash, `NO_VALUE` in `app/components/table.py`). It is not an em dash, it was there before merge D, and it only appears when a method fails. No em or en dash anywhere else on the seven tabs.
- Info bubbles do not open on keyboard focus alone; Enter opens them, Tab then reaches "Learn more" and Escape closes them. That is the same design as every other bubble since merge A (the 2 px violet focus ring shows on focus).

## What was checked, and what was seen

1. **Tabs.** Seven tabs in order: Comparison, Weights, Risk, Inputs, Data, Returns, Methodology. `/?tab=inputs` and `/?tab=returns` open them at both widths. Clicking writes the address: `/?tab=inputs`, `/?tab=returns`, and with unticked methods `/?methods=equal_weight+min_variance+max_sharpe&tab=returns`.
2. **Inputs.** Average return table (one column, narrow frame), the covariance matrix with the diagonal shaded `#F0EEF5` and semi-bold, and the correlation heatmap. Captions: "The same with either covariance estimator." under the averages; "The sample covariance, the estimator chosen under More options." under the matrix; "Computed from the sample covariance, ..." under the heatmap. Switched to "Ledoit-Wolf (shrinkage)" under More options (1400 and 390): the address gets `cov=ledoit_wolf`, the Inputs tab stays selected, the first row changes from `0.0790 0.0422 0.0075 ...` to `0.0783 0.0406 0.0072 ...`, and both captions name Ledoit-Wolf ("... which pulls the sample covariance towards a simpler one to reduce noise." and "... which pulls correlations towards zero."). The averages caption stays the same, as it should. At 390 px: page `scrollWidth` 390; the covariance frame scrolls inside itself (880 wide in a 356 frame) and after scrolling 200 px the asset column stays at the left edge (sticky, white background); the heatmap's cell figures are hidden, with ticker labels and the colour scale kept. At 1400 px the figures show in each cell. 30 assets over 10 years: the 30x30 heatmap draws cleanly with no figures.
3. **Returns.** Growth of 1 USD in the fixed colours, read from the chart's own data: Equal weight `#6B6878`, Minimum variance `#3A8DF2`, Maximum Sharpe `#820AD1`, Risk parity `#0BA376`, Inverse volatility `#BE8610`; the 1 USD reference line is a grey dash. Hover at 1400 and tap at 390 at the left edge, the middle and the right edge: one box with the date ("26 Jan 2022", "7 Oct 2026") and five values in USD, always inside the chart and the screen (at 390 px it moves left of the line near the right edge). The caption "In-sample and rebalanced daily to the same weights: ..." is above the chart, and "In-sample: this shows how the weights would have done ..." below it. Summary for the example: ending value 1.99 / 2.16 / 2.81 / 2.04 / 2.01 USD; maximum drawdown -14.0% / -12.3% / -13.7% / -13.3% / -13.7% (shown as a fall); recovery time 150 / 150 / 93 / 150 / 151 trading days, with the note "Recovery time counts trading days, the dates with a price. ...". Unticking Risk parity and Inverse volatility removes their lines, legend entries and columns at both widths. `/?assets=BTC-USD+ETH-USD&tab=returns`: "823 days with a price" in every column and the note "Every asset here is crypto, which has a price every day, so recovery time counts days with a price. ...". "Not yet recovered" shows where a fall has not recovered (`/?assets=INTC+NKE+BA+EL&period=3y`). A real failure: `/?assets=NKE+LULU+ENPH+BA&period=3y` (every average return negative) makes Maximum Sharpe fail: its column shows dashes in all three rows and it has no line; with only that method ticked the chart says "No method you ticked has a result here." with the reason. The summary frame scrolls inside itself at 390 px with the label column sticky.
4. **Info bubbles (3 on Inputs, 5 on Returns).** Open on hover (1400) and on tap (390), close on a tap elsewhere, open on Enter from the keyboard. At 390 px all stay on screen (left and right edges between 16 and 374). `document.elementFromPoint` on every "Learn more" returns the link itself, and on the bubble's centre the bubble, so they are on top. Ids are unique (`po-def-inputs-*`, `po-def-returns-*`), with no duplicate id anywhere on the page, including the Methodology page after landing. Every "Learn more" lands on the right heading, 60 px from the top, Methodology selected, one element with that id:

   | From | Lands on |
   |---|---|
   | Average return, Covariance matrix | "Returns and inputs" (`h3`) |
   | Correlation (Inputs) | "Correlation" (`h4`) |
   | Growth of 1 USD, Ending value | "Growth of 1 USD" (`h4`) |
   | Over the whole period | "Returns over the period" (`h3`) |
   | Maximum drawdown | "Maximum drawdown" (`h4`) |
   | Recovery time | "Recovery time of the deepest fall" (`h4`) |

   Click to heading on screen and at rest (no movement for 0.6 s), from the Recovery time bubble: 1400 px 2.6 to 2.9 s on screen, 3.5 to 4.3 s at rest; 390 px 2.7 to 3.1 s on screen, 3.6 to 4.4 s at rest. From the Growth bubble: 2.3 to 3.2 s on screen, 2.8 to 3.6 s at rest. These times were noisy on this machine (the code review ran in parallel): the same Data-tab link measured 2.4 to 2.9 s on one run and 1.0 s on another, and `main` run side by side gave 0.6 to 2.4 s for it. I could not separate a merge D slowdown from machine load; the owner's measurement on the Cloud after the merge is the one to compare.
5. **C1.** At 390 px, opened directly: `?tab=returns` shows Returns at 273 to 334 px inside a bar from 16 to 374 (bar scrolled 95 px); `?tab=methodology` shows Methodology at 270 to 374 (bar at its end, 175 px); the page stays at the top (scroll 0) in both. On `main` the same Methodology tab sits at 302 to 407, cut. After a "Learn more" landing the bar shows Methodology in full (270 to 374) and the heading lands at 60 px. Scrolling the bar by hand to 0 or dragging it with touch to the end: it stays where it was left for the next 3 s, so the bar does not fight a swipe. A tap on Weights afterwards selects it and writes `?tab=weights`.
6. **C2.** `/?tab=data&cov=ledoit_wolf` at both widths: "... You chose Ledoit-Wolf under More options: the portfolios use it, and the Inputs tab shows it. The volatility, coefficient of variation and Sharpe columns here keep the sample figures." (see L2). Without `cov` only the first two sentences show.
7. **Single asset.** `/?assets=AAPL&cap=30` at both widths: no notice and no cap warning; under the slider, still at 30%, "With one asset the cap does not apply."; the frontier text "With one asset there is only one portfolio, so the chart has a single point." above a chart with one point marked x5; the comparison table shows 100.0% largest weight, effective N 1.0 and the same figures in every column. All seven tabs open with no error box and no sideways scroll. Typing MSFT in the asset box: the address becomes `?assets=AAPL+MSFT&cap=30`, the slider shows "Too low: the minimum here is 50%." and the notice "The cap is too low for these assets ... A 30% cap cannot be met with 2 assets ...": the cap applies again.
8. **One-day move note.** Yahoo answered. `/?assets=MRNA+AAPL&period=3y`: a "Good to know" box (white, info style) with "MRNA moved +177.0% on 19 Aug 2026. A single day this large weighs heavily on its average return and volatility, and on every portfolio that holds it." Justified at 1400 px, left-aligned at 390 px. With CRCL typed in, the other data note uses the same date format: "first price on 5 Jun 2025, window starts 2 Dec 2023." The risk-free caption also reads "27 Nov 2026".
9. **Design rules.** Colours on Inputs and Returns (computed styles of every element, and every SVG fill and stroke): ink, secondary, white, `#E4E1EC`, `#F0EEF5`, the five method colours, and the heatmap's violet to white to blue scale; nothing new (a Plotly colour-bar outline in `#444` has a stroke width of 0 and is invisible). Headings and figures in Space Grotesk with tabular figures, text in Inter. Tab intros justified with `hyphens: auto` at 1400 px (page language `en`), left-aligned at 390 px; captions and chart notes left-aligned at both widths. The footer disclaimer ("For education only. ...") is on all seven tabs, justified on desktop and left-aligned on a phone. No em dash on any tab.
10. **Back.** From a start page, opening the app on Returns, choosing 3 years and unticking Risk parity, then one Back goes back to the start page, at both widths (history length 3). After a "Learn more" (Recovery time, Growth), Back returns to `?tab=returns` with Returns selected, at both widths.
11. **Tab-click timing** (click to tab selected / to content drawn, with no running indicator afterwards):

    | Selection | Width | Inputs | Returns |
    |---|---|---|---|
    | Example | 1400 | 0.21 to 0.55 s / 0.33 to 0.75 s | 0.14 to 0.63 s / 0.21 to 0.88 s |
    | Example | 390 | 0.29 to 0.34 s / 0.40 to 0.56 s | 0.34 s / 0.56 to 0.57 s |
    | 30 assets, 10 years | 1400 | 0.55 s / 0.75 s | 0.30 to 0.50 s / 0.53 to 0.68 s |
    | 30 assets, 10 years | 390 | 0.54 s / 0.75 s | 0.20 to 0.53 s / 0.34 to 0.80 s |

    A click in the first second or two after the page loads waits for the page to finish its start (1.8 to 2.1 s to selected); after that the times above hold. First load of the 30-asset selection (Yahoo fetch): 10.7 s; cached: 2.4 s.

## Hand-checks for the owner

- On a real phone: Returns tab, tap the chart near the right edge and read the box; tap the "i" beside "Recovery time of the deepest fall" and its "Learn more".
- On the Cloud after the merge: time "Learn more" from a Returns bubble against merge C's figures, since the local times were noisy.
