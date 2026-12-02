# Merge B, the browser pass · 2 Dec 2026

Level: the single browser pass of the full review of merge B (branch `wip/merge-b` at `c5b192e`, working tree clean). Code, tests and hard lines are in the other reviewer's file; the test suite was not run here.

How: my own headless Chromium (Playwright 1.63 scripts run from a scratch folder outside the repo, a new browser per script, no shared session), on one fresh copy of the app started for this review (`uv run streamlit run app/Home.py --server.port 8651 --server.headless true`). Widths 1400 and 390 px (390 with touch and a 2x screen where taps mattered). Files changed by this review: this file only. Git: read-only commands only. Screenshots are in the scratch folder (paths in the final message), not in the repo.

## Verdict

**FAIL for merging to `main`**, on one blocking finding (B1): three of the four new "Learn more" links of the Risk tab, and the hedge note's link, do not land on their Methodology heading. Everything else asked for works; the other findings are medium or low.

## Findings

| Id | Severity | Owner | Finding |
|---|---|---|---|
| B1 | blocking | app-builder | "Learn more" for Concentration, Risk contribution, Correlation and the hedge note open Methodology at the top of the page, not at the heading |
| R1 | medium | app-builder | Correlation heatmap at 390 px: the figures in the cells overlap and cannot be read, already with the 10-asset example |
| R2 | low | app-builder | Risk contribution hover box at 390 px is cut on the left: the asset's name and the method dots are clipped |
| R3 | low | app-builder | Two Plotly default greys in the new charts: the heatmap's cell figures `#444444` and the hover spike line `#444` (dotted), outside the palette |
| M2 | low | app-builder | Desktop: a typed-input notice adds 16 px of empty space under the asset box in the sidebar (the hidden phone-notice block still takes a gap) |
| M3 | low | app-builder (or accept) | Phone: after Enter, Streamlit's "No results" dropdown stays open over the new notice until the visitor taps elsewhere |
| R4 | low | app-builder | 30 assets at 390 px: the heatmap's column labels show only every other ticker (rows show all; hover names both) |

### B1. Risk "Learn more" links do not land (blocking)

What: following "Learn more" from the Concentration, Risk contribution or Correlation info bubbles, or from the hedge note under the dot plot, opens the Methodology tab with the selection kept, but the page stays at the top. Measured at 1400 px, 10 to 12 s after the click: the Methodology heading "Concentration" at 7823 px from the top of the window, "Risk contribution" at 8948 px, "Correlation" at 9482 px (at 390 px: 12795, 14458, 15376). Top 3 weight, whose anchor is unique, lands correctly: heading 60 px from the top within 1.0 s, at both widths.

Why: the Risk tab's own block headings (`<h3>` drawn through markdown) get Streamlit's automatic heading anchors, with ids `concentration`, `risk-contribution` and `correlation`, the same ids as the Methodology headings (`<h4>`). The DOM then holds two elements with each id, the Risk one first. `app/assets/anchor.js` looks the heading up with `document.getElementById(id)`, gets the Risk heading, which is in a hidden tab (no client rects, so `drawn` is false), never scrolls, and stops at its 15 s limit. The browser's own fragment jump picks the same hidden element. Measured: `document.querySelectorAll('[id="concentration"]')` returns an `H3` (not visible) and an `H4` (visible). The same will affect the "On this page" jump links and any shared link to those three sections.

Why it matters: the task requires every new "Learn more" in Risk to land on its heading; the plan makes "Learn more" the path from each definition to its explanation, and the hedge note's link is the one place a non-expert is sent when a share is negative.

Reproduce: open `/?assets=AAPL+MSFT+JPM+XOM+SH&tab=risk`, tap the "i" beside "Concentration", click "Learn more", wait: the top of the Methodology tab is shown. In the console: `document.querySelectorAll('[id="concentration"]').length` is 2.

Fix direction (owner's call): give the Risk headings ids that cannot collide (or turn off their automatic anchors), and pin with a test that no id of a Methodology anchor appears twice in the page.

### R1. Heatmap figures overlap at 390 px (medium)

What: the heatmap prints the correlation in each cell up to 12 assets (`TEXT_UP_TO = 12`), whatever the width. At 390 px the plot is 324 px wide, so with the 10-asset example each cell is about 21 px and the figures run into each other ("1.000.530.15..."). With 5 assets (the hedge case) they fit. Reproduce: `/?tab=risk` at 390 px, scroll to Correlation. Why it matters: the example is what every phone visitor sees first. Fix direction: tie the cutoff to the cell width, not only the asset count.

### R2. Hover box clipped at 390 px (low)

What: tapping a row of the risk-contribution chart opens the unified hover box (asset name, then one line per method with Risk and Weight). At 390 px the box is 347 px wide and starts at x = 6.5 while the plot starts at x = 33, so the left 27 px are clipped by the chart frame: the asset's name and the coloured dots are cut ("/" left of the box for XOM). The figures stay readable. Reproduce: 390 px, `/?tab=risk`, tap the XOM row.

### R3. Plotly default greys (low)

What: sampled computed colours of the Risk tab. Everything is from the palette (`#1A1A24`, `#FFFFFF`, `#6B6878`, `#E4E1EC`, `#F0EEF5` and the five method colours; the heatmap scale ends at `#3A8DF2`, `#FFFFFF`, `#820AD1`) except: the heatmap's cell figures on light cells, `rgb(68, 68, 68)` (`#444444`, Plotly's automatic contrast colour; dark cells get white), and the dotted hover spike line across the hovered row, `#444`. Hard line 6 says no new colours; ink `#1A1A24` would serve both.

### M2. Extra gap under the asset box on desktop (low)

What: at 1400 px, after a typed entry that causes a notice (`ZZQXJ`, `AB..C`), the space between the bottom of the asset box and "Back to the example" is 34 px; without a notice (example, or after typing `NFLX`) it is 16 to 18 px. The phone-only notice block is `display: none` but its Streamlit wrapper still takes the column's gap. The notices themselves are right: once in the main area, none visible in the sidebar.

### M3. Dropdown over the notice on a phone (low)

What: at 390 px, after typing a 31st ticker and Enter, Streamlit's multiselect keeps its "No results" list open, covering the new notice under the box until the visitor taps elsewhere or presses Escape. After that the notice is fully visible. This is Streamlit's widget behaviour; the owner may accept it.

### R4. 30 assets, heatmap columns at 390 px (low)

What: with 30 assets at 390 px Plotly shows every second ticker under the columns (AAPL, JPM, KO, HD, GOOGL ...); every row is labelled and the hover names both assets. No sideways page scroll.

## 1. Risk tab

- **Concentration table** (1400 px, example): columns Equal weight, Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility with their colour dots; rows Effective N 10.0 / 6.6 / 4.8 / 9.7 / 9.6, Largest weight 10.0% / 22.5% / 30.0% / 12.9% / 13.7%, Top 3 weight 30.0% / 56.4% / 70.2% / 36.4% / 38.9%. Numbers right-aligned, `tabular-nums`; metric column left-aligned and sticky; each row has its "i". Same figures as the comparison table for the two shared rows.
- **Ticked methods only:** unticking Equal weight and Risk parity gave the address `?methods=min_variance+max_sharpe+inverse_volatility&tab=risk`; the table's columns became Minimum variance, Maximum Sharpe, Inverse volatility; the dot plot's traces and its legend the same three; the shares table the same. Screenshot `untick-two-1400.png`.
- **Risk contribution dot plot:** one row per asset in the selection's order, dots in the contract colours (`#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#BE8610`, white outline), a grey bar `#E4E1EC` from each row's smallest to largest share, zero line in ink `#1A1A24` 1.5 px, axis "Share of risk" in Inter. Hover over a row: one box naming the asset and, per method, "Risk x% Weight y%" (MSFT: Equal weight 11.5% / 10.0%, Minimum variance 12.1% / 12.1%, Maximum Sharpe 0.0% / 0.1%, Risk parity 10.0% / 9.1%, Inverse volatility 8.7% / 8.1%). Tap at 390 px opens it too (see R2).
- **Closed table** "The shares of risk as a table": closed by default; opened, it lists Asset and the ticked methods, the same figures as the hover, each column adding to 100%.
- **Correlation heatmap:** scale blue `#3A8DF2` at -1, white at 0, violet `#820AD1` at 1, colour bar -1 to 1; text under it "Violet means ... blue ... white ..." and "Computed from the sample covariance, the estimator chosen under More options." Switching to Ledoit-Wolf under More options: address gains `cov=ledoit_wolf`, the caption becomes "Computed from the Ledoit-Wolf covariance, the estimator chosen under More options, which pulls correlations towards zero.", and the values change (AAPL-MSFT 0.53 to 0.51). Screenshot `correlation-ledoit-wolf-1400.png`.
- **Hedge case** `AAPL, MSFT, JPM, XOM, SH` (Yahoo answered, 2 Dec 2021 to 2 Dec 2026): SH's share is negative for every method (-21.4%, -34.6%, -17.8%, -35.1%, -32.4%); the axis runs from -40% to 60% and takes in every dot and zero; the hedge note appears under the chart, "A share below zero is not an error: ... all of them together still make 100%." with "Learn more" (see B1 for where it lands). Heatmap with SH: blue cells -0.71 to -0.23. Screenshots `hedge-panel-1400.png`, `hedge-panel-390.png`.
- **30 assets** (the address with 30 large caps): all 30 rows in the dot plot, readable at both widths; heatmap without figures in the cells; page width 390 = viewport 390 (no sideways scroll); the concentration table scrolls inside its own frame (559 in 356 px), as the comparison table does. Screenshot `thirty-panel-390.png`.
- **390 px, example:** no sideways scroll (scrollWidth 390); legend wraps on three lines; dot plot readable; heatmap figures overlap (R1).
- No page errors, no Streamlit exception, in any of these runs.

## 2. "Learn more" from Risk

| Link | Lands | Time to heading at rest |
|---|---|---|
| Concentration (heading bubble) | no: top of Methodology (B1) | never (heading 7823 px below at 1400, 12795 at 390) |
| Effective N, Largest weight (row bubbles) | not re-measured: existing anchors, unique ids | |
| Top 3 weight (row bubble) | yes, 60 px from the top | 1.0 s at both widths |
| Risk contribution (heading bubble) | no (B1) | never |
| Hedge note | no (B1) | never |
| Correlation (heading bubble) | no (B1) | never |

The links keep the selection (`?assets=AAPL+MSFT+JPM+XOM+SH&tab=methodology#...`). The methodology text at each section reads well: Concentration explains the three numbers and to read them together; Top 3 weight gives 3/N for equal weight and the case with fewer than three assets; Risk contribution has the plain explanation of a negative share ("Imagine one asset that tends to go up when the others go down ... Neither is an error."); Correlation says the heatmap follows the chosen estimator and that Ledoit-Wolf pulls correlations towards zero. The Correlation section is followed by "Statistics for each asset", which describes the Data tab, not built yet (the document's temporary first sentence covers this until merge C).

## 3. M1, notices from typed input

390 px, sidebar open, Enter after each:

- 30-asset link, then `NFLX` typed: "Too many assets. This app compares up to 30 assets at a time, so only the first 30 are used." under the asset box in the sidebar (top 626 px, inside the 300 px sidebar), and the same notice in the main area. Screenshots `m1-too-many-390.png` (dropdown still open, M3), `m1-too-many-390-closed.png`.
- `AB..C` typed: "Check the tickers. 1 entry was left out because it does not look like a ticker symbol such as AAPL or BTC-USD." under the box.
- `ZZQXJ` typed: "A note on the data. ZZQXJ removed: no prices returned." under the box; the chip stays in the box; the address stays `/`.

1400 px, same three: each notice once in the main area (count 1), the sidebar copy is `display: none`, no sidebar notice text; see M2 for a 16 px gap. Screenshot `m1-unknown-1400-closed.png`.

## 4. Back and Forward

Same at 1400 and 390 px (`back.py`):

| Step | Address | history.length |
|---|---|---|
| another page (`/_stcore/health`) | | 2 |
| app opened | `/` | 3 |
| period 10 years | `/?period=10y` | 3 |
| Weights tab | `/?period=10y&tab=weights` | 3 |
| one Back | `/_stcore/health` (left the app) | 3 |
| Forward | `/?period=10y&tab=weights`, Weights open, 10 years | 3 |
| Risk tab | `/?period=10y&tab=risk` | 3 |
| "Learn more" (Top 3 weight) | `/?period=10y&tab=methodology#top-3-weight` | 4 |
| Back | `/?period=10y&tab=risk`, Risk open, 10 years | 4 |
| Back | `/_stcore/health` | 4 |

Back leaves the app in one press, Forward restores the selection, and after a "Learn more" Back returns to the tab the visitor was on. (Local run only; the Cloud check stays on the owner's hand-check list.)

## 5. Design rules

- Colours: see R3; otherwise palette only, method colours as in the contract.
- Fonts: Risk headings Space Grotesk; text, tables and chart text Inter; table figures `tabular-nums`.
- Alignment: 1400 px, the Risk intro paragraph is justified with `hyphens: auto` (page `lang="en"`); the chart notes and the dot plot's intro are left-aligned, as the Comparison tab's chart notes already are. 390 px: every paragraph on every tab left-aligned, footer included. Headings left.
- No em or en dash in the main area of any tab or in the sidebar (counted on the rendered text).
- Footer at 390 px: the full disclaimer, 13.1 px, `#6B6878`, left-aligned, ending with the "methodology" link, then the Yahoo Finance line and "Made by"; readable. Screenshot `footer-390.png`.
- Tab bar at 390 px: Comparison, Weights, Risk, Methodology all fit (358 of 358 px).

## 6. Existing tabs

Comparison (with random portfolios, line and target on), Weights and Methodology render at both widths with no exception, no page error, no console error and no sideways scroll.
