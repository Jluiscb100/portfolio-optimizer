# Plan · Portfolio Optimizer v1

Part A is the spec. Part B is the delivery plan. Inputs: `context/product-notes.md` (owner decisions), `context/comparables.md` (benchmark), `context/reference-notebook.ipynb` and `context/university-project.xlsx` (owner's earlier work).

# Part A · Spec

## 1. The question it answers

"Given these stocks, how should I split my money, and how do the main methods compare?" The app answers in one sentence first, then lets the user explore why.

## 2. What makes it different (from the benchmark)

1. The answer first, in one sentence computed from the results.
2. The formula next to the parameter it uses.
3. Concentration as a first-class metric: effective number of names, largest weight, top 3.
4. A clear warning when a weight cap is infeasible (cap below 1/N).
5. Survivorship bias and in-sample results stated openly.
6. All five methods compared side by side, with risk contribution per asset.
7. Visible engineering: tests, cross-checks, CI.

## 3. Screen layout

**Sidebar: the control panel** (always visible, everything editable at any time, results recompute immediately; at most 4 or 5 controls visible):
- Assets: ticker input, or a ready-made example (e.g., "Diversified US large caps"). Default: a preset loaded, so the screen is never empty.
- Period: quick buttons 3, 5 or 10 years ending at the latest close, plus exact start and end dates (date pickers). Exact dates let the user compare two periods.
- Risk-free rate: slider (default from a recent 3-month T-bill value, stated with its date).
- Max weight per asset: slider, with the 1/N feasibility warning.
- "More options" (collapsed): covariance estimator radio (sample or Ledoit-Wolf), return frequency details.
Each control has a "?" help with a plain-language explanation.

**Main area: the workspace**
1. The one-sentence answer.
2. One visible line just above the results: "Educational tool. Not investment advice. Past performance does not guarantee future results." With it, above the results, the data line: the number of assets, the exact dates of the prices used and their source. The data source and exact dates stay here, not in the Methodology tab (owner's decision of 1 Dec).
3. A method selector: a compact row of checkboxes, all five on by default, at least one always on. The selection filters the whole page (comparison table, frontier, weights, risk), so adding methods later does not crowd the layout.
4. One comparison table instead of five cards (owner decision at the Part 6 gate): metrics as rows, methods as columns; the first column holds only the metric name; each method column header shows its color dot and name; numbers right-aligned with tabular figures. Rows: average return (the historical average, annualized; shown as "Average return" everywhere on screen), volatility, Sharpe, largest weight, effective N, and VaR and CVaR when shown (this order: owner, 2 Dec, H12). The best value in each row is highlighted subtly, respecting direction: lower is better for volatility, VaR, CVaR and largest weight; higher is better for average return and Sharpe; effective N gets no highlight. On phone width the metric column stays in place and the method columns scroll sideways. A small info icon before each metric name, and next to each method in the selector, shows a one-line definition on hover, on focus and on tap, closes on a tap elsewhere, is keyboard reachable and has an accessible label (this replaces a separate "What do these numbers mean?" block). Under the table, a small note: "Highlighted: the strongest value in each row among the methods shown." with a "Learn more" link to the Methodology tab. All metric and method labels and definitions live in one place, reused by the Risk and Methodology tabs.
5. Tabs (modules). A tab appears only once it is built, never as "coming soon" (owner's decision of 30 Nov); the order is Comparison, Weights, Risk, Inputs, Data, Returns, Methodology (Inputs and Returns since merge D).
   - **Comparison:** the efficient frontier with a point for each selected method (the comparison table sits above the tabs). Beside the chart, three checkboxes, all off by default, each with its info icon and "Learn more": **Random portfolios** (the Monte Carlo cloud, with a line saying it is not a simulation of returns); **Capital market line** (from the risk-free rate through Maximum Sharpe; the stretch beyond Maximum Sharpe, which would need borrowing, is dashed, with a note under the chart); **Choose a volatility**, which reveals a **target-volatility slider** (whole 0.1-point steps inside the package's range; the result is computed when the slider is released) and result cards under the chart: "Fully invested" (the frontier's portfolio at that volatility) and, below the Maximum Sharpe volatility, "Mix with cash" (Maximum Sharpe plus cash, on the capital market line, which stays on while that mix is shown); one card when the two are the same portfolio. Each card shows volatility, average return, the share in cash and the largest holdings (from the reference notebook). When selected methods share a point, a small sign beside the dot ("×2", "×3"...) marks it and a line under the chart names them; the hover is unchanged (owner's decision of 1 Dec). Under the chart, the frontier's points as a table in a collapsed block, for readers who cannot hover.
   - **Weights:** a heatmap table (owner decision): assets as rows, the selected methods as columns, the weight printed in each cell, the cell shaded on one straight scale for the whole table, from 0% to the largest weight shown (owner, 5 Dec 2026; before, to the max weight per asset); sticky asset column on phones; a caption says what the shade means.
   - **Risk:** risk contribution per asset per method; correlation heatmap; concentration metrics.
   - **Risk** also shows historical VaR and CVaR at 95% for each portfolio (v1 if time).
   - **Inputs:** the annualized covariance matrix (table) and the expected return of each asset; reflects the sample or Ledoit-Wolf choice. The correlation heatmap is in Risk only, with a line here that links to it (owner, 2 Dec, H15).
   - **Data:** daily prices and returns for the selected dates, and a per-asset statistics table (mean, standard deviation, minimum, maximum, coefficient of variation, Sharpe). Download as CSV. The volatility here is always the sample one, labelled so on screen, since Inputs follows the chosen estimator; the coefficient of variation shows "n/a" when the mean is zero or negative (owner's decisions of 2 Dec).
   - **Returns:** growth of 1 USD for each method over the period, labeled in-sample and "rebalanced daily to the same weights", with the ending value of each method (not a compound growth rate); per method the maximum drawdown shown as a fall ("-25.0%") and the recovery time of the deepest fall, in trading days (days with a price when every asset is crypto) or "not yet recovered"; never called "maximum drawdown duration" (owner's decisions of 2 Dec).
   - **Methodology:** drawn from `docs/methodology.md` each time it opens (the document is the single source; the tab holds none of its sentences). Top to bottom: the document's opening; an "On this page" card with jump links (the methods in one column, the other sections in the other) and a link to the document on GitHub; one block per method, with its color dot, its text (what it does, in plain words; the idea behind it; when it works well and its main weakness) and its formula in a closed "Formula" block; the general sections, open, in the document's order (the cap, data, period, returns and inputs, each metric, the frontier, the cloud, the capital market line, the target-volatility portfolio, the sentence, tolerances, limitations); the eight disclosures of section 7, in full and open, in a block of their own at the end. Each one-line definition on the page, and the footer, links to its section with "Learn more". The data source and exact dates of a selection are not repeated here: they stay above the results (owner's decision of 1 Dec). The document's temporary first sentence is never shown in the tab and is removed from the document with merge C. If the document cannot be read, the tab says so in one sentence and shows the disclosures of section 7.

**Footer:** the short form of all eight disclosures, ending with the owner's sentence of 30 Nov, "Figures ignore fees, taxes and trading costs, include only assets that still trade today (survivorship bias), and rest on simplified model assumptions described in the methodology.", where "methodology" links to its section of the Methodology tab; data source ("Prices from Yahoo Finance via yfinance, unofficial"), link back to the owner's site; from merge F the line "Made by Luis Cruz, CFA. Source code and tests on GitHub." (owner, 2 Dec, H22).

**Page address and links** (owner's decisions of 1 and 2 Dec): the selection lives in the page address: assets, period, exact dates, risk-free rate, max weight per asset, ticked methods, covariance estimator, the open tab, the three layer checkboxes and the target volatility; "Use the latest prices" stays out. So a selection can be shared by link and survives a reload, and "Learn more" and the footer's link open their Methodology section in the same browser tab with the selection kept. The address only selects inputs: every value goes through the same checks as typed input, and one that cannot be used falls back to the default with a notice that names the control, never the value. Assets differ from the other values, because they are the one text a visitor may also type and a link's words are someone else's: (1) an entry, typed or in the address, is used only if it has a ticker's shape (at most 20 plain characters: letters and digits joined by a single ".", "-" or "=", at least one letter, "^" in front only); the rest are left out before any lookup and only counted, in the notice "Check the tickers"; (2) at most 30 assets are taken, typed or from the address: the first 30 are kept, with the notice "Too many assets" (owner's decision of 2 Dec: the limit stays, and the app always says why something did not happen); (3) assets of a link that the data layer drops (unknown, no prices, not a US-dollar stock, ETF or crypto) are taken out of the selection and counted, never named, and the address is rewritten without them (owner's decision of 2 Dec); (4) an asset of the visitor's own that the data layer drops for good (unknown or no prices, not quoted in US dollars, not a stock, ETF or crypto, no full history, too many gaps) is taken out of the asset box on the run that shows the data note naming it, so the note is shown once, as its tag disappears, and the header count matches the tags; it is never written into the address or into the app's own links, so a reload, Back and "Learn more" carry only the assets in use and have nothing to count (owner's decision of 2 Dec, H07, replacing his earlier rule that it stays in the box); an asset Yahoo did not answer for is not dropped for good and stays (rule 5); on a run where the visitor did not type in the asset box (a period or date change, "Use the latest prices", a tab click), an asset dropped for a reason that depends on the period (no full history, too many gaps: `PriceData.period_dependent`) also stays in the box with the data layer's note, so returning to the earlier period brings it back (merge F, F1); over the limit, the 31st and later are taken out of the box by rule 2; (5) when Yahoo Finance gives nothing for the selection as a whole (the saved data stands in, or there are no prices at all, which is also what a selection of only unknown assets looks like), nothing is dropped: the address keeps every asset, typed assets are named in the data notes as before, and a link's assets that cannot be confirmed are held back from the page, counted and never named, with a notice that says to try again later (owner's decision of 2 Dec); the same holds for an asset Yahoo knows but sent no prices for when it answered for the others. A value at its default is left out, so the address stays clean on the ready-made example until the visitor changes something. The address is replaced, never added to the history: one Back leaves the app, and after a "Learn more" Back returns to where the visitor was (owner's decision of 2 Dec, final). One small script keeps a link's heading in view while the page finishes drawing, then lets go, keeps address writes out of the history, and works the two panel buttons below 1024 px (H01); it is the only script. In a state without results, where no tabs are drawn, the footer's link opens the methodology document on GitHub in a new browser tab (orchestrator's fix after review finding I1, 2 Dec). The contract for the address is in `docs/CONTRACTS.md`.

## 4. Control types (owner's rule: useful but not cluttered)

| Control | Used for |
|---|---|
| Slider | Continuous values: target volatility, max weight, risk-free rate |
| Checkbox | Show or hide layers on a chart (and the target-volatility slider); placed next to the chart it affects |
| Radio | One choice among options that cannot go together: period, covariance estimator |

## 5. Methods (v1)

All long-only and fully invested (weights at least 0, sum 1), with the per-asset cap.

| Method | Rule |
|---|---|
| Equal weight | 1/N; the baseline |
| Minimum variance | Minimize w'Σw |
| Maximum Sharpe | Maximize (w'μ − rf) / sqrt(w'Σw). Show a note: it depends on historical expected returns, the least reliable input |
| Risk parity (ERC) | Equal risk contribution w_i(Σw)_i. With an active cap it cannot be exact: solve with bounds and report the deviation from equal contributions. As built: assets held at the cap contribute less, and the assets the cap leaves free contribute equally among themselves |
| Inverse volatility | w_i proportional to 1/σ_i, then capped and renormalized |

Also computed: the efficient frontier under the same caps, the Monte Carlo cloud (random long-only portfolios), the target-volatility portfolio and the CML.

## 6. Metrics

Annualized expected return and volatility (252 trading days), Sharpe, effective N = 1/Σw², largest weight, top-3 weight, risk contribution per asset (share of variance), correlation matrix.

## 6b. How the numbers are built

1. Prices: daily adjusted closes from Yahoo Finance (dividends and splits included), for the exact dates chosen. All assets share the same dates. An asset without full history for the window is removed and the user is told which and why.
2. Daily **simple** returns (the portfolio return is exactly the weighted sum of simple returns; the owner's earlier work used log returns, so explain the choice in Methodology).
3. Inputs: expected returns μ = historical mean, annualized ×252; covariance Σ = **sample** covariance (n−1), annualized ×252, or Ledoit-Wolf shrinkage.
4. Each method takes μ, Σ, the risk-free rate and the constraints and returns weights.
5. Metrics, the frontier, the random-portfolio cloud and the CML all use the same μ and Σ.
6. The random-portfolio cloud is **not** a simulation of returns: it evaluates random weights with the same historical inputs. Say so in the app.
7. Historical VaR and CVaR come from the portfolio's daily return series over the window (historical method, 95%).

Framework note for Methodology: the inputs are historical; the optimization is mean-variance (parametric: it summarizes assets by mean, variance and covariance); return simulation (Monte Carlo, resampling) is not used in v1.

## 7. Disclosures

Visible in a short form in the footer, in full in Methodology:
1. For educational and informational purposes only. It is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method.
2. The author accepts no responsibility for the use of this tool or for decisions made with it.
3. Past performance does not guarantee future results.
4. Results are hypothetical and in-sample; they are not a forecast.
5. Data comes from a third party (Yahoo Finance through an unofficial library) and may contain errors or delays.
6. No fees, taxes or transaction costs are included.
7. Survivorship bias: only companies listed today are included.
8. The model assumes historical means and covariances represent the future, and results are sensitive to the period chosen.

## 8. State matrix

| Feature | State | Reason |
|---|---|---|
| Five methods with caps | v1 | Core |
| 1/N cap warning | v1 | Cheap differentiator |
| Comparison table with method selector (replaces the cards), one-sentence answer | v1 | Core UX |
| Comparison tab with frontier, MC cloud, CML, target-volatility slider with result cards, the shared-point sign and the frontier's points as a table | v1 | From the owner's notebook; visual |
| Theory stretch of the capital market line drawn dashed | v1 | Owner decision of 2 Dec |
| The selection in the page address (assets, period, dates, rate, cap, methods, estimator, open tab, layers, target); shared by link; "Use the latest prices" stays out | v1 | Owner decisions of 1 Dec; contract in `docs/CONTRACTS.md` |
| "Learn more" and the footer link open the Methodology section in the same browser tab, as a plain link that reloads the page | v1 | Owner decision of 2 Dec: accepted, to revisit with the Cloud timing; the alternative is a 22-line script that opens the tab in place |
| The address is replaced, never added to the history: one Back leaves the app, a link still shares the selection, and after a "Learn more" Back returns to where the visitor was; done by the one script | v1 | Owner decision of 2 Dec, final, replacing "Back undoes one change at a time", which did not hold on the Cloud (its wrapper adds a second history entry per change); hand-check after each deploy |
| One script allowed, for the landing position of the links (`app/assets/anchor.js`) | v1 | Owner decision of 1 Dec: a small tested script that scrolls to the heading, if Streamlit supports it reliably; the proof landed 40 of 40 loads |
| One rerun per tab click | v1 | Owner decision of 2 Dec: accepted; the price of having the open tab in the address, which he asked for |
| Limit of 30 assets per selection, typed or from the address; the first 30 are kept, with a notice that does not name what was left out; a typed 31st asset gives the notice too | v1 | Owner decision of 2 Dec: the limit stays, and the app always says why something did not happen; an address makes large selections scriptable; reviews tested up to 30 |
| An asset, typed or from the address, must have a ticker's shape before it is looked up or shown; the rest are counted, never repeated | v1 | Review finding C1 (2 Dec): a page address is text from anyone |
| Link assets the data layer drops are taken out of the selection and counted, never named; link notices are shown once | v1 | Owner decision of 2 Dec; a word with a ticker's shape is still someone else's word |
| An asset of the visitor's own that the data layer drops for good is named in its note once and taken out of the asset box on that run; it is never written into the address or the app's own links. An asset Yahoo did not answer for stays, since it is retried | v1 | Owner decision of 2 Dec (H07), replacing his earlier rule that it stays in the box: the header count then matches the tags; a reload, Back and "Learn more" have nothing to count |
| When Yahoo Finance gives nothing for the selection as a whole, nothing is dropped: the address keeps every asset; a link's unconfirmed assets are held back from the page, counted, never named, with a notice to try again later | v1 | Owner decision of 2 Dec (review finding Y1): a good link must not lose its selection during an outage, and a link's words are still never named. Extended to a partial answer (2 Dec): an asset Yahoo knows but sent no prices for in this download (`PriceData.unanswered`) is held back and counted the same way, never dropped; only a good asset whose lookup also failed is still counted as dropped, since it cannot be told from a typo |
| Nothing is said when following a link drops "Use the latest prices" | v1 | Owner decision of 2 Dec |
| Every cache (prices and results) has a maximum number of entries | v1 | Owner decision of 2 Dec; the app runs in about 1 GB on Streamlit Community Cloud |
| Four data-specific test windows frozen in `tests/resources/frozen_windows.csv`, cut by code from the saved snapshot; the frontier's sweep of real windows is relative to the snapshot's last date | v1 | Orchestrator's decision of 1 Dec, logged 2 Dec, owner told: each of the four exists for what its data shows and cannot move; the owner's aim is tests that never expire |
| Weights, Risk, Returns (in-sample), Methodology tabs | v1 | Core |
| Presets and help icons | v1 | Non-expert users |
| Cache and offline snapshot | v1 | Protects the public demo |
| Exact start and end dates | v1 | Compare two periods |
| Inputs tab (covariance, correlation, expected returns) | v1, right after the minimum cut | Owner request; cheap |
| Data tab (prices, returns, per-asset statistics, CSV download) | v1, right after the minimum cut | Owner request; auditability |
| Historical VaR and CVaR (95%) | v1 if time | From the owner's earlier work |
| Full disclosures (section 7) | v1 | Hard line |
| Ledoit-Wolf option | v1 if time, else v2 | One line with scikit-learn |
| Tests, cross-checks, CI | v1 | Engineering signal |
| Theme with brand palette and fonts | v1 | Identity |
| Walk-forward backtest with costs | deferred (v1 only if time and done right) | Must avoid look-ahead |
| US-dollar assets only, including USD-quoted crypto (e.g., BTC-USD) with a calendar note | v1 | Mixing currencies without conversion gives wrong returns and covariances |
| Assets quoted in other currencies are rejected with a clear reason | v1 | Owner decision; message (owner, 2 Dec, H27): "WALMEX.MX removed: this version only accepts assets quoted in US dollars." |
| Asset types: stocks, ETFs and USD crypto only; indices, futures, currency pairs and mutual funds are rejected with a clear reason | v1 | Owner decision at the Part 6 gate; the app compares investable assets |
| The max weight per asset starts at 100% (no cap) for every selection; lowering it stays available | v1 | Owner decision, 5 Dec 2026. It replaces his 29 Nov rule (the larger of 30% and 1/N plus 5 percentage points): a visitor expects to see Markowitz without the restriction first, and may not notice a cap changing the result |
| Self-hosted fonts (v1 loads them from Google Fonts) | v2 | Owner decision; fine for v1 |
| The example loads from the saved prices and the saved T-bill rate, with no Yahoo call on the first view; "Use the latest prices" fetches fresh ones | v1 | First load is a priority for the minimum cut |
| Saved prices and rate refreshed by hand on the 5th of each month (or the next day the owner is available), ending on the last trading day of the previous month | v1 | Owner decision (7 Dec 2026; was the first Monday) |
| Scheduled refresh job that opens a pull request (never commits to `main`) | v2 | Owner decision |
| Mixed selections aligned to stock trading days; no asset removed because others trade on more days | v1 | Owner decision: dropping a visitor's stock is a defect |
| Annualisation by asset type (365 only when every asset is crypto) | v1 | Owner decision of 29 Nov; the reviewer's numbers matched the quant's (30 Nov), so it was built |
| Mexican tickers (.MX), other currencies and Spanish | v2 | Needs currency and calendar handling |
| Beta, Treynor, systematic vs unique risk, CAPM expected return | v2 | Needs a benchmark index (e.g., S&P 500) |
| Audit report download in Excel and PDF | v2 | Owner request |
| APT, investor risk profile | out of scope for now | Changes the product's focus |
| Market-cap weighting, HRP, Black-Litterman | v2 | Method expansion; the architecture already allows it |
| Transition map, clickable frontier, EWMA, window sensitivity | v2 | Nice, not essential |
| Single assets layer: axes that follow the portfolios, with assets beyond them drawn at the edge | v2 | Owner decision of 3 Dec (H17): in v1 the dots set the axes, so one very volatile asset bunches the methods |
| User accounts and saved portfolios (FastAPI and Next.js) | v2 | Needs a backend and a database |
| Shorts, leverage, CVaR, discrete allocation, factor models | out of scope | Dilutes focus |

## 9. Minimum cut for 30 Nov

If time is short, ship: data with snapshot, the five methods with caps and tests, the comparison table with its method selector, one-sentence answer, Comparison tab (frontier with method points) and Weights tab, disclosures, deployed. Everything else follows in the next days.

Shipped: the minimum cut went live on 1 Dec (merge `4356fc0`).

# Part B · Delivery plan

**Gates:** Part 1 and Part 6 (visual direction). **Who:** Part 2 devops · Part 3 data-engineer · Parts 4 and 5 quant · Parts 6 and 7 app-builder · Part 8 devops with app-builder. Reviewer after every part. The orchestrator may adjust this (see `CLAUDE.md`).

## Part 1 · Plan
- [x] Owner reviews `CLAUDE.md`, this plan and `CONTRACTS.md`, and approves
Success: explicit approval.

## Part 2 · Scaffolding
- [x] `uv` project, layout per `CONTRACTS.md`, ruff, pytest
- [x] Minimal Streamlit app that imports the package and shows a placeholder
- [x] `.streamlit/config.toml` theme with the brand palette
- [x] CI: ruff and pytest on push
- [x] GitHub repo created (owner logs in), app deployed on Streamlit Community Cloud
- [x] Fill the Commands section of `CLAUDE.md`
Success: the placeholder app is live at its public URL; CI green.

## Part 3 · Data
- [x] `data.py`: download adjusted prices for a ticker list and exact start and end dates; clean; report source and date range; remove assets without full history and say why
- [x] Data quality rules: drop tickers with too much missing data and say so
- [x] Snapshot CSV for the default preset and the test fixture; `scripts/refresh_snapshot.py`
- [x] Fallback to the snapshot when the download fails, with a visible note
Tests: offline tests on the fixture; no network in tests.
Success: the preset loads from Yahoo and from the snapshot with identical shape.

## Part 4 · Methods and metrics
- [x] `estimators.py`: simple daily returns, annualized mean, sample covariance with n−1 (Ledoit-Wolf if time), per-asset statistics for the Data tab
- [x] `methods/`: base class and the five methods
- [x] `constraints.py`: caps and the 1/N feasibility check
- [x] `metrics.py`: all metrics in section 6, plus historical VaR and CVaR at 95% if time
Tests: weights sum to 1 and respect caps; min variance has the lowest volatility among methods; ERC contributions equal when no cap binds; inverse-volatility formula; cross-check min variance and max Sharpe against PyPortfolioOpt within tolerance.
Success: all tests pass; results printed for the preset.

## Part 5 · Frontier, cloud, target volatility, narrative
- [x] `frontier.py`: frontier under caps, Monte Carlo cloud, target-volatility portfolio, CML
- [x] `narrative.py`: the one-sentence answer from templates
- [x] `docs/methodology.md`
Tests: frontier points are feasible and monotone; the target-volatility portfolio's volatility equals the target within tolerance; narrative uses only computed numbers.

## Part 6 · App: control panel, answer, comparison table
- [x] Sidebar per section 3, help icons, preset loaded by default
- [x] One-sentence answer and the comparison table with its method selector (replaces the five cards)
- [x] Plotly theme in `app/charts/theme.py`
Tests: Streamlit AppTest smoke test (app runs with the preset, changing a control recomputes).
Success: owner approves the look and the flow. Gate.

## Part 7 · Tabs
The 2 Dec target is dropped (owner's decision of 1 Dec): the goal is the complete app, done well, as soon as reasonably possible, with no temporary pieces that get redone later; reviews and the merge rules are unchanged. The work goes to `main` in merges, in the owner's order of 1 Dec; each merge has its full review, then the reboot on Streamlit Community Cloud and the deployed check.
- [x] Part 7a and 7b: Comparison tab (frontier with method points) and Weights tab; merged 1 Dec (`4356fc0`), the minimum cut
- [x] Merge A (Part 7c): the Comparison layers (random portfolios, capital market line, "Choose a volatility"), the Methodology tab, the selection in the page address, same-tab links with the landing script, cache limits, the methodology fix
- [x] Merge B: Risk tab (with VaR and CVaR if time)
- [x] Merge C: Data tab (with CSV download); also removes the temporary first sentence of `docs/methodology.md`; merged 2 Dec (`7d088fa`), deployed check passed
- [x] Merge D: Inputs and Returns tabs, the one-day move note, the single-asset fixes; merged 2 Dec
Success: every chart uses the method colors and shows hover details; no empty tab.

## Part 8 · Polish and release (merge E)
- [x] Disclosures and footer; README with screenshots and how to run. Short but complete (owner, 2 Dec: the repo is public and his profile points to it): what the app is, screenshots of it, a link to the methodology, and its limits stated plainly
- [x] Final deploy; check the public URL from a clean browser (2 Dec, `e73bdca`)
- [x] Reviewer confirms `context/` is not in git (merge E review, 2 Dec; checked again before the push to `main`)

## Part 9 · Corrections from the user and design review (merge F)

Source: an independent user and design review of the public app on 2 Dec (findings H01 to H39) and the owner's correction plan of 2 Dec, which carries his decision on each finding. Both documents live outside the repo; this part copies what the build needs. Branch `wip/corrections`. Order: small checkpointed tasks in waves; H37, H38 and H01 are brought to the owner for approval before they are built; H17 is the last wave, so a usage cut leaves everything else done. Each item lists what to build, the on-screen text (exact) and how to check it.

### 9.1 The panel and its controls
- [x] **H01** Below 1024 px, a visible button with text under the header opens the asset panel; at the bottom of the panel, at those widths, a button closes it and shows the results. At 768 px, open the panel by default if the platform allows it. First proved on a throwaway page outside the app; the owner approves the proof before it is built. Text: `Choose your assets` · `See the results`. Check: at 390 and 768 px a newcomer opens the panel, changes an asset and gets back to the results without touching the ">>" icon.
- [x] **H04** "Use the latest prices" and "Back to the example (...)" look like buttons: a border like "More options". No text change. Check: both read as buttons at every width.
- [x] **H25** In the empty state, a button inside the message brings the example back. Text: `Use the ready-made example`. Check: with no asset selected, at 390 px with the panel closed, one tap restores the example.
- [x] **H06** The period selector fits on one row: "3 years", "5 years", "10 years" stay as the three options; "Exact dates" becomes a separate checkbox below them. No abbreviations. Text: `Exact dates` (checkbox). Check: one row at 1440, 1280 and 390 px; the address parameter for the period keeps working, old links included.
- [x] **H07** A ticker rejected for good (unknown, not quoted in US dollars, too many gaps, over the limit of 30) is removed from the asset box when its note is shown; the note already names it and says why. Exception: assets Yahoo did not answer for stay in the box, because they are retried. This replaces the owner's rule of 2 Dec that a typed asset the data layer drops stays in the box. No text change. Check: type ZZZZQQ: the note shows and the chip is gone; the header count matches the chips; during a Yahoo outage the held-back assets stay.
- [x] **H28** The asset box gets a maximum height with its own scroll. Check: with 30 assets the Period control is reachable without scrolling the whole panel at 1280 px.
- [x] **H32** At phone width the method checkboxes sit in two fixed columns. Check: at 390 px every row holds the same number of checkboxes, except the last.
- [x] **H34** At phone width the touch area of the "i" and "?" controls, the checkboxes and the chips' remove mark is at least 24 px, with invisible padding; the drawing does not change. Check: measured touch areas of 24 px or more at 390 px; nothing looks different; the owner confirms on a real phone.
- [x] **H36** Asset box placeholder: `Type a ticker, press Enter`. Check: fully visible at 1280 px with the box empty.
- [x] **H39** Remove "Select all" from the asset menu if the component allows it; if not, say so and leave it. Check: the menu no longer offers it.
- [x] **O1** The title "Your portfolio" sits close to the top of the panel, level with the collapse button or just below it. Check: at 1440, 1280 and 390 px nothing overlaps the collapse button.

### 9.2 Tables and texts
- [x] **H05** Returns tab, "Over the whole period": the method headers may wrap onto two lines, as in the comparison table; the figures keep "USD". Check: at 1280 px all five columns fully visible, no sideways scroll inside the frame.
- [x] **H19** The sentence shows the risk-free rate with the same two decimals as the slider, in every form that quotes it: `4.15% a year`. Check: with NVDA, SPY and GLD from 1 May to 20 Nov 2026 the sentence and the slider show the same figure.
- [x] **H26** With a single asset, hide the Maximum Sharpe note under the table. Check: gone with one asset, back with two or more.
- [x] **H12** Comparison table rows in this order: Average return, Volatility, Sharpe, Largest weight, Effective N, 1-day VaR (95%), 1-day CVaR (95%). No row removed; highlight rule unchanged.
- [x] **H02** A small right margin on the tables, so Streamlit's badge and avatar do not cover figures in the last column. Check: on the public URL at 1280 and 390 px the last column is readable with the page scrolled to the table.
- [x] **In-sample once on Returns.** Keep the sentence above the growth chart (it also explains the daily rebalancing) and remove the one below it. The methodology and the footer are unchanged.

### 9.3 Help for someone new
- [x] **H10** An expander right under the answer sentence, closed by default, built like "The efficient frontier's points as a table". Title `New to this? Start here`. Three parts, text below. The framing is factual: it says which inputs each method takes from the history, as `docs/methodology.md` does. It never says a method "trusts" or "bets on" anything, never ranks the methods and never reads as a backtest. The "i" of each method stays a one-sentence definition. One short paragraph with the same list goes into the methodology for the owner's review. Check: closed on first load at every width; opens and closes with mouse, keyboard and touch; the answer sentence stays the first thing read; every statement in the list matches the method's formula.
  - Part 1: `Putting all your money in one stock means its bad days are your bad days. Spreading it across several softens the swings, because they rarely all fall at once. That is called diversification. This page takes a set of stocks and shows five different ways to split the money between them, and how each one would have done over the period you choose.`
  - Part 2, heading `What each method takes from the history`, then: `Equal weight: nothing. Every asset gets the same share.` · `Inverse volatility: how much each asset moves on its own.` · `Risk parity: how much each asset moves and how they move together, to give each one the same share of the risk.` · `Minimum variance: the same information, to find the calmest mix.` · `Maximum Sharpe: all of that, plus each asset's average return.` Closing line: `The more a method takes from the history, the more its result depends on the future looking like the past.`
  - Part 3: `How to read this page. Each of the five methods follows a different criterion. The answer above describes how two of them behaved over this period: the one built for the most return per unit of risk, and the one built to be the steadiest. The table compares all five side by side. The tabs further down show the detail: the weights, the risk, the data behind them and the methodology.`
  - Why (owner, 2 Dec): inside the period, Maximum Sharpe has the highest Sharpe and Minimum variance the lowest volatility by construction, so "which method did best" is not a finding. The page describes what each criterion would have built and how it behaved; it must not read as a backtest or a ranking to invest by.
- [x] **H13** Under the comparison table, visible to everyone, above the tab bar: `More below: weights, risk, inputs, data, returns and the methodology.`
- [x] **H08** At phone width, under each table that scrolls sideways, shown only when the table is wider than its frame: `Swipe the table to see the other methods.`
- [x] **H38** The "i" of Maximum Sharpe: `The mix that earned the most above cash for each unit of swings (volatility) it went through.` The Sharpe "i" has the same problem; its wording goes to the owner before it is built. Check: the definition uses no term the page has not explained.
- [x] **H11** Company or fund names: in the help text of each chip and in a `Name` column in the Data tab's statistics table, only if the name comes from the lookup the app already makes for each asset; if it would need an extra request per asset, the ready-made example only, from a fixed list, and the owner is told. Check: the example shows names with no extra network call; a typed ticker shows its name or nothing, never a wrong one.

### 9.4 The answer sentence and other texts
- [x] **H31** The answer sentence is left-aligned at every width. Check: at 1440 px no gaps between words.
- [x] **H37** The answer becomes two sentences: the method that earned the most above cash for its risk, then the steadiest mix, in every form (ties, selected methods only, a failed method, none above cash, single asset where it applies). All forms go to the owner before they are built; the pinned sentences in the tests are updated. Example: `With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Minimum variance was the steadiest mix, with swings of about 12.2%.` Check: no form runs past about 25 words per sentence; every figure still comes from code.
- [x] **H27** Currency note: `WALMEX.MX removed: this version only accepts assets quoted in US dollars.`
- [x] **H22** Footer: `Made by Luis Cruz, CFA. Source code and tests on GitHub.` "Luis Cruz" keeps opening LinkedIn; "GitHub" opens the public repository, built from the one constant that holds the GitHub user, so the pending rename changes one place. Check: both links open in a new tab at 1400 and 390 px; the footer disclaimer stays easy to read on a phone.

### 9.5 Charts, tables and details
- [x] **H15** The correlation heatmap stays in the Risk tab only. In the Inputs tab, next to the covariance table, one line with a link that opens Risk on the heatmap: `The correlation heatmap is on the Risk tab.` Update the methodology and the README where they say Inputs shows it. This closes the owner's "revisit when the app is complete" item of 2 Dec.
- [x] **H14** On the frontier chart, when a frontier point coincides with Minimum variance or Maximum Sharpe, the hover box is titled with the method's name; all five methods show "Largest holdings" in their hover box. Reopens the hover quirk accepted on 30 Nov. Check: hovering the centre of each of the five points shows its name and its largest holdings.

### 9.6 Single assets on the frontier chart (H17, last wave)
- [x] A fourth checkbox beside the chart, off by default, kept in the page address like the other layers. Each asset a grey dot at its own volatility and average return, with the chart's estimator; the ticker in the hover box; a rule for drawn labels so 30 assets do not overlap. Legend entry, info bubble, alt text, copy document and tests like the other layers. Say how the axes behave when one asset is far more volatile than the mixes, and bring the option to the owner if the methods end up bunched. Checkbox `Single assets`; info bubble `Shows each asset on its own as a dot, so you can compare holding one asset with the mixes.`; under the chart while ticked (wording to confirm with the owner): `Each grey dot is one asset held on its own. The max weight per asset keeps the methods from holding a single asset, so some dots can sit beyond the line. Move it to 100% and the line reaches them.` Check: on the example ten dots, none above and left of the line; with the max weight at 100% the line reaches the asset with the highest average return.

### 9.7 Checked, not built
- **H30** (pasting a list of tickers): checked on the public app on 3 Dec; it already works. `aapl msft nvda`, typed, pasted or with commas, and one Enter add all three in about 2.3 s and the address carries them. Nothing on screen says so; see the Decisions log.
- **Not doing in v1** (owner, 2 Dec): H35 (the subtitle over the light end of the header gradient), H21 ("Use the latest prices" in the address), H03 ("Fork", from the platform), H09 (tab bar on a phone; the owner checks it by hand), H16 (zoom on the methods), H20, H29, H33 (decided earlier). Ideas for later versions are kept in the owner's plan.

Success: every item above checked as written; lint and tests green; a full review and one browser pass on the final version; the owner approves before `main`.

## Part 10 · Corrections from the second user and design review (merge G)

Source: a second independent user and design review of the public app on 3 Dec (findings N01 to N24) and the owner's second correction plan of 3 Dec, which carries his decision on each finding. Both live outside the repo; this part copies what the build needs. Branch `wip/corrections-2`. Order: "Fix now" first (N01 and N03 came in with merge F), then the rest in small checkpointed tasks. Three texts go to the owner before they are built: every affected form of the answer under N06, the new sentence of the Assets "?" (N02) and the methodology's date line (N17). Browser checks press every control with a real click or tap, never only by its position.

### 10.1 Fix now
- [x] **N01** The "?" of "Exact dates" shows its help and never ticks the box or recalculates: move it outside the checkbox's label. Help unchanged: `Choose the first and last day yourself, for example to compare two periods.` Check: a real tap at 390 and 768 px and a real click at 1280 px show the help; the box stays as it was; no recalculation.
- [x] **N03** Data tab, "Statistics for each asset": narrower number columns so the whole table fits at 1280 px. At phone width only Asset stays frozen, and the name goes in small type under the ticker in the same cell. No text change. Check: at 1280 px every column, Sharpe included, visible with no sideways scroll; at 390 px at least two data columns beside the frozen Asset column.
- [x] **N02** A typed entry with no prices: `TESLA removed: no prices returned. Assets go by their ticker, a short code such as TSLA for Tesla. You can look one up on Yahoo Finance.` The Assets "?" adds one sentence with the same idea (wording to the owner first). Check: "Tesla" gives that note exactly; ZZZZQQ gets the same note.
- [x] **N04** No right margin on the tables below 640 px; unchanged on desktop. Check: at 390 px the tables use the full column width; at 1280 and 1440 px the margin is unchanged.

### 10.2 First view and texts
- [x] **N05** "New to this? Start here" spans the full column like the answer card and the tables; its text keeps its 50rem reading width. Check: at 1280 and 1440 px the answer card, the expander and the table end on the same right edge, within a few pixels.
- [x] **N06** When Maximum Sharpe is among the methods tied at two decimals for the best Sharpe and the tied portfolios do not have the same weights, name Maximum Sharpe alone and say the others came close. A true tie (same weights) keeps today's wording. Every affected form goes to the owner before it is built; the pinned sentences in the tests are updated. Model: `With hindsight, Maximum Sharpe earned the most above cash for the risk it took. Risk parity and Inverse volatility came within 0.01 of its Sharpe.` Check: with MSFT, KO, BTC-USD and SPY over 10 years (cap 40%), no "tied" for portfolios whose weights differ.
- [x] **N23** Returns: `In-sample: each portfolio is measured on the same prices its weights came from. It is brought back to those weights every day, not bought once and left alone.`
- [x] **N24** Main table: Effective N highlighted like the other rows, highest is best; the methodology no longer says it is not highlighted. Check: on the example one highlighted cell (or several when equal at the displayed precision).
- [x] **N19** Last line of "New to this? Start here": `The page address keeps your selection, so you can share it.`

### 10.3 Tablet and phone
- [x] **N08, N14** The panel's state on load depends on the window width only: closed below 1024 px (tablet included, which reverses the H01 choice for 768 px), open from 1024 px. "Choose your assets" opens it and "See the results" closes it. Check: at 768 px the first load shows the full results column; a desktop window at 390 px without touch opens with the panel closed.
- [x] **N09** Below 1024 px the "<<" that closes the panel is always visible, not only on hover. Check: with touch emulation at 768 px the arrow shows and a real tap closes the panel.
- [x] **N10** At phone width every "i" in "Methods to compare" sits at the end of its cell, one line or two. Check: at 390 px the five line up.
- [x] **N22** The method "i" and the panel "?" get at least 24 px of touch area at 390 px (they measured 22 high). The owner confirms on a real phone.
- [x] **N11** Only if Streamlit allows it cleanly: the asset list closes after Enter so it does not cover the note. If it needs a fragile workaround, leave it and say so. Check: at 390 px, after a ticker and Enter, the note is visible.

### 10.4 Data, methodology and details
- [x] **N18** Weights tab: `Download the weights (CSV)`, one row per asset, one column per ticked method, dates and settings in the file name like the other CSV files. Check: weights add up to 100% per method; the page does not reload.
- [x] **N17** Methodology: the date of its last review near the top (wording to the owner first) and a `Back to the top` link at the end of each section. No "Sources" section in v1. Check: every section ends with a working link to the top, also at 390 px.
- [x] **N07** Weights tab: the company or fund name in small type under the ticker where the app has it (the ready-made example). Not in the Assets "?". Check: on the example each name shows under its ticker at every width.
- [x] **N16** `Too many assets. This app compares up to 30 assets at a time, so only the first 30 are used. Left out: IBM.` (the real tickers, comma-separated). Check: a 31st and a 32nd asset are both named.
- [x] **N12** "To" can go no later than the last date with prices; no Streamlit "Date set outside allowed range" error. No help line.
- [x] **N15** Returns, "Over the whole period": a wider first column. Check: at 1280 px "Ending value of 1 USD" and "Maximum drawdown" take one line.

### 10.5 Not doing (owner, 3 Dec)
- N17 "Sources" section (next version, from public material and well-known papers); N13 reset buttons ("Back to the example" already resets); N20 folding the chart notes (each note sits by what it explains); N12's help line about when dates apply; the ten names in the Assets "?" (N07); N21 (decided 2 Dec). Ideas for later versions stay in the owner's plan.

Success: every item above checked as written; lint and tests green; a full review and one browser pass on the final version with real clicks and taps; the owner approves before `main`.

## Part 11 · Corrections from the third user and design review (merge H)

Source: a third independent user and design review of the public app on 4 Dec (findings T01 to T16) and the owner's third correction plan of 4 Dec, which carries his decision on each finding. Both live outside the repo; this part copies what the build needs. Branch `wip/corrections-3`. Order: T01 first (a regression of N03, merge G), then T02 investigated before anything changes, then the rest in small checkpointed tasks. Before building, to the owner: the cause and options of T02, and every affected form of the answer under T03 and T06. The T13 texts are approved. Browser checks press every control with a real click or tap, never only by its position.

### 11.1 Fix now
- [x] **T01** At phone width the rule that hides the Name column of the Data tab's statistics table (`.po-table--data thead th:nth-child(2)`) also hides the first asset header of the Inputs covariance matrix and the value header of the average-return table, so every covariance column sits under the wrong ticker. Limit it to the statistics table with a class of its own, not `nth-child`. A test checks, at phone width, that every table's visible headers match its visible cells, so a rule like this cannot shift another table. No text change. Check: at 390 px in Inputs every covariance column sits under its own ticker and the average-return table shows its header; Data keeps the name under the ticker.
- [x] **T02** Investigate first. Two quick clicks on Period (under a second apart) leave the control on a period nobody chose, different from the address; with the keyboard the sliders lose key presses. Find the cause with a reproduction and bring it to the owner with the options and their cost before changing anything. If it comes from Streamlit and has no clean fix, it is logged as a known limit.
- [x] **T03** When the method named as best ended the period below what cash would have given, one more sentence follows its figures: `Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests.` The ending value comes from code. Every affected form goes to the owner before it is built. Check: BTC-USD, ETH-USD, SOL-USD over 5 years (4 Dec 2021 to 4 Dec 2026), rate 4.15%, cap 38%, gives "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%."; on the ready-made example the sentence does not appear.
- [x] **T04** The sideways-scroll hint shows whenever a table is wider than its frame, at any width, not only below 1024 px. Desktop: `Scroll the table sideways to see the other methods.` Phone, unchanged: `Swipe the table to see the other methods.` Check: between 993 and 1100 px with the panel open the hint shows under the comparison table and under Concentration; it does not show when the table fits.

### 11.2 Add in this version
- [x] **T05** `A cap of 8% cannot be met with 10 assets: the weights would add up to 80% at most.` (rest of the note unchanged). Check: reads so at 8%, 11% and 18%.
- [x] **T06** When every compared method ties as the steadiest: `All 5 methods were about equally steady, with swings of about 24.7%.` (the count follows the ticked methods). Forms to the owner with T03. Check: with AAPL and MSFT the answer no longer lists five methods as "the steadiest mixes".
- [x] **T07** When the last price date is today: `The last price is today's and may not be a closing price yet.` with the other data notes. Nothing removed, no figure changes. Check: with the end date today the note shows; with a past end date it does not.
- [x] **T12** Two decimals in the Volatility column of "The efficient frontier's points as a table". Check: the first rows no longer repeat the same volatility.
- [x] **T16** A small bottom margin under "Back to the top" in the methodology cards. Check: the link does not touch the card's edge at 1440 px.
- [x] **T13** Returns, "Over the whole period": a new row `Growth per year (compound)` under "Ending value of 1 USD", computed in the package from the ending value and the length of the period. Its "i": `How fast the money actually grew each year, known as the compound annual growth rate (CAGR). It can be lower than the average return, and even negative, when the swings are large.` Methodology, "Returns over the period", replaces "It is not a compound annual growth rate" with the new figure and adds: `Average return and growth are not the same number. If a portfolio gains 50% one year and loses 50% the next, its average return is 0%, but 1 USD became 1.50 USD and then 0.75 USD. The larger the swings, the wider that gap. That is why a portfolio can show a positive average return and still end the period with less money than it started with.` The row's "Learn more" lands there. Not in "New to this? Start here". Check: on the example the row sits under "Ending value of 1 USD"; in the T03 case it is negative while the average return is positive; the reviewer recomputes it independently.

### 11.3 Verified on the public app (not reached by the review)
- [x] **H36** The empty asset box's placeholder `Type a ticker, press Enter` is fully visible at 1280 px.
- [x] **N06** A tie at two decimals with different weights names Maximum Sharpe alone and says the others came close.
- [ ] **N12** "To" cannot be set after the last date with prices, and "Date set outside allowed range" does not show. (4 Dec: the calendar holds; a typed later date still shows the error, the merge G limit pending the owner.)

### 11.4 Not doing (owner, 4 Dec)
- T08 (names for any ticker; goes with "search by company name"), T09, T10, T11 (decided 1 to 3 Dec), T15 (Streamlit's date component: changed only if it accepts the format). T14 (settings inside the CSV files) and a "Cash" line and column on Returns, with the market reference (T03 question 3, owner 4 Dec), are ideas for a later version. Everything the first two plans list as "Not doing" still holds.

Success: every item above checked as written; lint and tests green; a full review and one browser pass on the final version with real clicks and taps; nothing under `.playwright-mcp/` tracked; the owner approves before `main`.

## Definition of done (v1)

- [x] Public URL works from a clean browser, including when Yahoo is down (snapshot)
- [x] CI green; tests offline
- [x] Calculation package has no Streamlit import
- [x] Disclosures visible; no employer data; `context/` not published
- [ ] Owner approved the look; `STATUS.md` updated; URL and screenshots handed to the site project (look approved and STATUS updated on 2 Dec; the handover waits for his GitHub rename)
