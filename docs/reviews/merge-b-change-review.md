# Merge B fix wave, change review · 2 Dec 2026

Level: bounded change review of the fix wave on `wip/merge-b`, `332fea6..073782b` (working tree clean). Only the changed files and what they affect: `app/assets/style.css`, `app/charts/risk.py`, `app/components/tab_risk.py`, `app/labels.py`, `docs/methodology.md`, three test files. Findings answered: browser B1, R1, R2, R3, M2 (`merge-b-browser.md`); code B1, B2 (`merge-b-code.md`). Git: read-only commands only. Files changed by this review: this file only.

## Verdict

**PASS for merging to `main`.** Every finding it answers is closed, in code and in the browser at 1400 and 390 px, with no side effect found. One low finding (L1, heatmap figure contrast in a narrow band) and two notes; none blocks.

## Findings

| Id | Severity | File | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| L1 | low | `app/charts/risk.py` (`figure_color`) | For correlations from 0.66 to 0.72 neither ink nor white reaches 4.5:1 on the cell: the best of the two gives 4.17:1 at 0.69 (4.46 at 0.66, 4.23 at 0.70, 4.41 at 0.72). The STATUS entry says "4.5:1 or more"; the test checks only 8 chosen values, none in the band. Not in the example (largest off-diagonal 0.63, KO and PG). | 12 px figures are normal text for WCAG AA (4.5:1). Inherent to the mid violet of the palette, so a better pick between ink and white cannot fix it; the owner can accept it (it is still above 4:1 and hover gives the value) or the cell text could change (for example bold, or a lighter scale end). Also correct the "4.5:1 or more" claim. | app-builder (or owner: accept) | `cd app && ../.venv/Scripts/python.exe -c` looping `v` over -1..1 in 0.01 steps, cell = SURFACE + abs(v)(end - SURFACE), contrast of `figure_color(v)` against it with `risk.luminance`: below 4.5 only for 0.66 to 0.72. |
| N1 | note | `docs/methodology.md`, Risk contribution | "lower than the sum of those figures unless all assets move perfectly together" is right for long-only weights with two or more assets held; with a single asset held (all others at zero) the two are equal too. | Edge case; the sentence reads correctly for every portfolio the app shows in practice. Optional wording: "lower than ... unless the assets held move perfectly together". | quant (optional) | Weights (1, 0, ...): sum of w_i sigma_i = sigma_p. |
| N2 | note | `tests/test_app_links.py` | The new duplicate-id test checks the default page only (example, all methods). States that draw extra markup (hedge note, failure notes, empty states) are not in it. Today none of them draws a heading: the empty states' `<h3>` titles ("Pick at least one asset", "None of these tickers could be used") cannot match a Methodology slug. | A future heading in one of those states would not be caught. No action needed now. | app-builder (optional) | Read `page.empty_state`, `tab_risk.note`. |

## Each fix against its finding

**Browser B1 (blocking), Risk headings took Methodology ids.** `tab_risk.heading` now draws `<div class="po-risk-title" role="heading" aria-level="3">` with no id; the CSS rule that hid the header action icon is gone (nothing to hide now) and the title rule moved to `.po-risk-title`.
- In the browser (1400 px, example, Risk tab): every `id` in the document is unique (0 duplicates); the three titles have no id, role `heading`, level 3; Space Grotesk, 18.4 px, 600, `#1A1A24`, same look as before. Playwright's accessibility snapshot lists them as `heading "Concentration" [level=3]`, `heading "Risk contribution" [level=3]`, `heading "Correlation" [level=3]` under the level-1 page title, so assistive technology still gets them as headings.
- The new test really guards it. I ran it on a scratch copy outside the repo with three mutations of `tab_risk.py`: (A) the title back to `<h3>`: fails (`['concentration', ..., 'correlation']` taken twice); (B) an added `st.markdown("#### Correlation")` in the Risk tab: fails (`['correlation']`); (C) an added `st.subheader("Top 3 weight", anchor=False)`: fails on the `tab.subheader` check. Unmutated: passes.

**"Learn more" from Risk and the hedge note** (`?assets=AAPL+MSFT+JPM+XOM+SH&tab=risk`, live Yahoo, a fresh browser per link, click on the "i" then on "Learn more"):

| Link | 1400 px | 390 px |
|---|---|---|
| Concentration (heading) | lands, heading 60 px from top, 3.2 s | 60 px, 2.7 s |
| Top 3 weight (row) | 60 px, 3.0 s | 60 px, 3.0 s |
| Risk contribution (heading) | 60 px, 2.9 s | 60 px, 2.9 s |
| Correlation (heading) | 60 px, 2.9 s | 60 px, 3.0 s |
| Hedge note | 60 px, 2.9 s | 60 px, 3.2 s |

Each target id exists once (an `H4`), the address keeps the selection (`?assets=AAPL+MSFT+JPM+XOM+SH&tab=methodology#...`). Times include the full page load the link causes.

**"On this page"** (Methodology tab of the example, same page, one click each): concentration, top-3-weight, risk-contribution, correlation all at 60 px from the top within about 1 s, at both widths; one element per id.

**Code B2, empty risk card.** With every ticked method failing the card shows its title, "No method you ticked has a result here." and the method's own reason, as under the comparison table. Seen in the browser at both widths with `?assets=INTC+VZ+PFE+BA&methods=max_sharpe&rf=10&tab=risk`: "Maximum Sharpe. No portfolio within the cap has an average return above the risk-free rate of 10.00%, so the Sharpe ratio cannot be maximized." No chart, no legend, no intro about dots. Copy: plain, short, no em dash, matches the existing "has no result here" phrasing (`TARGET_NO_CASH_MIX`), no repeated word next to the note that follows, nothing near the red lines. The second new test checks the intro stays and the new line is absent when one method is drawn.

**R1, heatmap figures at 390 px.** `.st-key-po-chart-correlation g.heatmap-label { display: none; }` inside `@media (max-width: 640px)` only. Plotly draws each cell figure as a `g.heatmap-label`; the key class is the heatmap's own container, so no other chart is touched (the risk chart has no `heatmap-label`). Measured: 100 labels in the example; shown 100 at 1400 px, 0 at 390 px. Screenshots: at 1400 the 10 x 10 grid with readable figures; at 390 a clean grid with no figures, ticker labels on both axes, colour bar intact. Hover still gives each value (unchanged code).

**R2, hover box at 390 px.** Name on its own line, then the two figures. Tapping the XOM row at 390 px: the hover layer spans x 74 to 341, inside the chart frame (33 to 357); asset name, five method dots and figures all visible (XOM: Equal weight 7.7% / 10.0%, ..., Maximum Sharpe 32.9% / 26.3%). At 1400 px it reads the same.

**R3, colours.** Cell figures now `#1A1A24` or `#FFFFFF` only (computed fills in the example: 190 ink, 10 white, the 10 white being the diagonal 1.00 cells); `textfont.color` is ink, so Plotly's `#444` no longer appears. The hover spike line is `#6B6878` over a `#FFFFFF` backing line, both palette. Contrast: see L1.

**M2, gap under the asset box on desktop.** `[data-testid="stLayoutWrapper"]:has(> .st-key-po-phone-notes)` hides the wrapper whose direct child is the keyed container (key unique in the app); shown again as `flex` under 640 px. At 1400 px after typing `AB..C` and Enter: gap from the asset box to the "Ready-made example" line 16 px, the same as before typing (16 px); exactly one hidden wrapper in the sidebar; the notice once in the main area. At 390 px with the sidebar open: the wrapper is `flex`, the notice "Check the tickers ... such as AAPL or BTC-USD." visible under the box (259 x 138 px), and also in the main area.

**Code B1, methodology sentence.** Correct. The Euler volatility contribution is `w_i (Σw)_i / σ_p`; its share of `σ_p` is `w_i (Σw)_i / σ_p²`, exactly `RC_i` as `metrics.risk_contribution` computes it. For long-only weights `Σ w_i σ_i ≥ σ_p`, equal only when the assets held are perfectly correlated (or one asset is held, N1). Plain English, no em dash.

## Hard lines touched

- `context/` not tracked: `git ls-files context` lists nothing (0 lines).
- No Streamlit import added outside `app/`; no numbers typed (the cell colour is computed from the scale); palette only (R3); no em dash in any added line of `app/` or `docs/methodology.md` (0).

## Evidence

- `uv run ruff check`: All checks passed. `uv run ruff format --check`: 62 files already formatted.
- `uv run pytest -p no:cacheprovider`: 1528 passed in 786 s, 0 failed. New tests in the wave: 1 in `test_app_links.py`, 1 in `test_app_phone_notices.py`, 4 in `test_app_risk.py` (one existing test extended, one assertion updated).
- Browser: a fresh copy on port 8671 (`uv run streamlit run app/Home.py --server.port 8671 --server.headless true`), headless Chromium 153 through Playwright 1.63 run with `uv run --no-project --with playwright==1.63.0` from a scratch folder outside the repo, a new browser per script (1400 x 900; 390 x 844 with touch, mobile and a 2x screen). No page errors. Server stopped and port 8671 free at the end; every browser closed.
- Screenshots (scratch, not in the repo): `heatmap-1400.png`, `heatmap-390.png`, `risk-hover-390.png`, `risk-hover-1400.png`, `sidebar-notice-1400.png`, `sidebar-notice-390.png`, `b2-card-1400.png`, `b2-card-390.png`, `land-concentration-*.png`, `land-hedge-*.png`.
