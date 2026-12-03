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
4. One comparison table instead of five cards (owner decision at the Part 6 gate): metrics as rows, methods as columns; the first column holds only the metric name; each method column header shows its color dot and name; numbers right-aligned with tabular figures. Rows: average return (the historical average, annualized; shown as "Average return" everywhere on screen), volatility, Sharpe, effective N, largest weight, and VaR and CVaR when shown. The best value in each row is highlighted subtly, respecting direction: lower is better for volatility, VaR, CVaR and largest weight; higher is better for average return and Sharpe; effective N gets no highlight. On phone width the metric column stays in place and the method columns scroll sideways. A small info icon before each metric name, and next to each method in the selector, shows a one-line definition on hover, on focus and on tap, closes on a tap elsewhere, is keyboard reachable and has an accessible label (this replaces a separate "What do these numbers mean?" block). Under the table, a small note: "Highlighted: the strongest value in each row among the methods shown." with a "Learn more" link to the Methodology tab. All metric and method labels and definitions live in one place, reused by the Risk and Methodology tabs.
5. Tabs (modules). A tab appears only once it is built, never as "coming soon" (owner's decision of 30 Nov); the order is Comparison, Weights, Risk, Inputs, Data, Returns, Methodology (Inputs and Returns since merge D).
   - **Comparison:** the efficient frontier with a point for each selected method (the comparison table sits above the tabs). Beside the chart, three checkboxes, all off by default, each with its info icon and "Learn more": **Random portfolios** (the Monte Carlo cloud, with a line saying it is not a simulation of returns); **Capital market line** (from the risk-free rate through Maximum Sharpe; the stretch beyond Maximum Sharpe, which would need borrowing, is dashed, with a note under the chart); **Choose a volatility**, which reveals a **target-volatility slider** (whole 0.1-point steps inside the package's range; the result is computed when the slider is released) and result cards under the chart: "Fully invested" (the frontier's portfolio at that volatility) and, below the Maximum Sharpe volatility, "Mix with cash" (Maximum Sharpe plus cash, on the capital market line, which stays on while that mix is shown); one card when the two are the same portfolio. Each card shows volatility, average return, the share in cash and the largest holdings (from the reference notebook). When selected methods share a point, a small sign beside the dot ("×2", "×3"...) marks it and a line under the chart names them; the hover is unchanged (owner's decision of 1 Dec). Under the chart, the frontier's points as a table in a collapsed block, for readers who cannot hover.
   - **Weights:** a heatmap table (owner decision): assets as rows, the selected methods as columns, the weight printed in each cell, the cell shaded on a straight scale from 0% to the max weight per asset; sticky asset column on phones; a caption says what the shade means.
   - **Risk:** risk contribution per asset per method; correlation heatmap; concentration metrics.
   - **Risk** also shows historical VaR and CVaR at 95% for each portfolio (v1 if time).
   - **Inputs:** the annualized covariance matrix (table), the correlation matrix (heatmap) and the expected return of each asset; reflects the sample or Ledoit-Wolf choice.
   - **Data:** daily prices and returns for the selected dates, and a per-asset statistics table (mean, standard deviation, minimum, maximum, coefficient of variation, Sharpe). Download as CSV. The volatility here is always the sample one, labelled so on screen, since Inputs follows the chosen estimator; the coefficient of variation shows "n/a" when the mean is zero or negative (owner's decisions of 2 Dec).
   - **Returns:** growth of 1 USD for each method over the period, labeled in-sample and "rebalanced daily to the same weights", with the ending value of each method (not a compound growth rate); per method the maximum drawdown shown as a fall ("-25.0%") and the recovery time of the deepest fall, in trading days (days with a price when every asset is crypto) or "not yet recovered"; never called "maximum drawdown duration" (owner's decisions of 2 Dec).
   - **Methodology:** drawn from `docs/methodology.md` each time it opens (the document is the single source; the tab holds none of its sentences). Top to bottom: the document's opening; an "On this page" card with jump links (the methods in one column, the other sections in the other) and a link to the document on GitHub; one block per method, with its color dot, its text (what it does, in plain words; the idea behind it; when it works well and its main weakness) and its formula in a closed "Formula" block; the general sections, open, in the document's order (the cap, data, period, returns and inputs, each metric, the frontier, the cloud, the capital market line, the target-volatility portfolio, the sentence, tolerances, limitations); the eight disclosures of section 7, in full and open, in a block of their own at the end. Each one-line definition on the page, and the footer, links to its section with "Learn more". The data source and exact dates of a selection are not repeated here: they stay above the results (owner's decision of 1 Dec). The document's temporary first sentence is never shown in the tab and is removed from the document with merge C. If the document cannot be read, the tab says so in one sentence and shows the disclosures of section 7.

**Footer:** the short form of all eight disclosures, ending with the owner's sentence of 30 Nov, "Figures ignore fees, taxes and trading costs, include only assets that still trade today (survivorship bias), and rest on simplified model assumptions described in the methodology.", where "methodology" links to its section of the Methodology tab; data source ("Prices from Yahoo Finance via yfinance, unofficial"), link back to the owner's site.

**Page address and links** (owner's decisions of 1 and 2 Dec): the selection lives in the page address: assets, period, exact dates, risk-free rate, max weight per asset, ticked methods, covariance estimator, the open tab, the two layer checkboxes and the target volatility; "Use the latest prices" stays out. So a selection can be shared by link and survives a reload, and "Learn more" and the footer's link open their Methodology section in the same browser tab with the selection kept. The address only selects inputs: every value goes through the same checks as typed input, and one that cannot be used falls back to the default with a notice that names the control, never the value. Assets differ from the other values, because they are the one text a visitor may also type and a link's words are someone else's: (1) an entry, typed or in the address, is used only if it has a ticker's shape (at most 20 plain characters: letters and digits joined by a single ".", "-" or "=", at least one letter, "^" in front only); the rest are left out before any lookup and only counted, in the notice "Check the tickers"; (2) at most 30 assets are taken, typed or from the address: the first 30 are kept, with the notice "Too many assets" (owner's decision of 2 Dec: the limit stays, and the app always says why something did not happen); (3) assets of a link that the data layer drops (unknown, no prices, not a US-dollar stock, ETF or crypto) are taken out of the selection and counted, never named, and the address is rewritten without them (owner's decision of 2 Dec); (4) an asset the visitor typed and the data layer dropped keeps the data note that names it and stays in the asset box, but is not written into the address or into the app's own links, so a reload, Back and "Learn more" carry only the assets in use and have nothing to count (owner's decision of 2 Dec); (5) when Yahoo Finance gives nothing for the selection as a whole (the saved data stands in, or there are no prices at all, which is also what a selection of only unknown assets looks like), nothing is dropped: the address keeps every asset, typed assets are named in the data notes as before, and a link's assets that cannot be confirmed are held back from the page, counted and never named, with a notice that says to try again later (owner's decision of 2 Dec); the same holds for an asset Yahoo knows but sent no prices for when it answered for the others. A value at its default is left out, so the address stays clean on the ready-made example until the visitor changes something. The address is replaced, never added to the history: one Back leaves the app, and after a "Learn more" Back returns to where the visitor was (owner's decision of 2 Dec, final). One small script keeps a link's heading in view while the page finishes drawing, then lets go, and keeps address writes out of the history; it is the only script. In a state without results, where no tabs are drawn, the footer's link opens the methodology document on GitHub in a new browser tab (orchestrator's fix after review finding I1, 2 Dec). The contract for the address is in `docs/CONTRACTS.md`.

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
| A typed asset the data layer drops keeps its note and stays in the asset box, but is not written into the address or the app's own links | v1 | Owner decision of 2 Dec: a reload, Back and "Learn more" then have nothing to count |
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
| Assets quoted in other currencies are rejected with a clear reason | v1 | Owner decision; message: "Only US-dollar assets in this version; other currencies are coming." |
| Asset types: stocks, ETFs and USD crypto only; indices, futures, currency pairs and mutual funds are rejected with a clear reason | v1 | Owner decision at the Part 6 gate; the app compares investable assets |
| Default cap follows the number of assets: the larger of 30% and 1/N plus 5 percentage points | v1 | Owner decision; a fixed 30% blocked selections of three assets or fewer |
| Self-hosted fonts (v1 loads them from Google Fonts) | v2 | Owner decision; fine for v1 |
| The example loads from the saved prices and the saved T-bill rate, with no Yahoo call on the first view; "Use the latest prices" fetches fresh ones | v1 | First load is a priority for the minimum cut |
| Saved prices and rate refreshed by hand on the first Monday of each month | v1 | Owner decision |
| Scheduled refresh job that opens a pull request (never commits to `main`) | v2 | Owner decision |
| Mixed selections aligned to stock trading days; no asset removed because others trade on more days | v1 | Owner decision: dropping a visitor's stock is a defect |
| Annualisation by asset type (365 only when every asset is crypto) | v1 | Owner decision of 29 Nov; the reviewer's numbers matched the quant's (30 Nov), so it was built |
| Mexican tickers (.MX), other currencies and Spanish | v2 | Needs currency and calendar handling |
| Beta, Treynor, systematic vs unique risk, CAPM expected return | v2 | Needs a benchmark index (e.g., S&P 500) |
| Audit report download in Excel and PDF | v2 | Owner request |
| APT, investor risk profile | out of scope for now | Changes the product's focus |
| Market-cap weighting, HRP, Black-Litterman | v2 | Method expansion; the architecture already allows it |
| Transition map, clickable frontier, EWMA, window sensitivity | v2 | Nice, not essential |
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

## Definition of done (v1)

- [x] Public URL works from a clean browser, including when Yahoo is down (snapshot)
- [x] CI green; tests offline
- [x] Calculation package has no Streamlit import
- [x] Disclosures visible; no employer data; `context/` not published
- [ ] Owner approved the look; `STATUS.md` updated; URL and screenshots handed to the site project (look approved and STATUS updated on 2 Dec; the handover waits for his GitHub rename)
