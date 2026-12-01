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
2. One visible line just above the results: "Educational tool. Not investment advice. Past performance does not guarantee future results."
3. A method selector: a compact row of checkboxes, all five on by default, at least one always on. The selection filters the whole page (comparison table, frontier, weights, risk), so adding methods later does not crowd the layout.
4. One comparison table instead of five cards (owner decision at the Part 6 gate): metrics as rows, methods as columns; the first column holds only the metric name; each method column header shows its color dot and name; numbers right-aligned with tabular figures. Rows: average return (the historical average, annualized; shown as "Average return" everywhere on screen), volatility, Sharpe, effective N, largest weight, and VaR and CVaR when shown. The best value in each row is highlighted subtly, respecting direction: lower is better for volatility, VaR, CVaR and largest weight; higher is better for average return and Sharpe; effective N gets no highlight. On phone width the metric column stays in place and the method columns scroll sideways. A small info icon before each metric name, and next to each method in the selector, shows a one-line definition on hover, on focus and on tap, closes on a tap elsewhere, is keyboard reachable and has an accessible label (this replaces a separate "What do these numbers mean?" block). Under the table, a small note: "Highlighted: the strongest value in each row among the methods shown." with a "Learn more" link to the Methodology tab. All metric and method labels and definitions live in one place, reused by the Risk and Methodology tabs.
5. Tabs (modules):
   - **Comparison:** summary table; efficient frontier with the five method points, the Monte Carlo cloud and the capital market line (checkboxes next to the chart toggle each layer); **target-risk slider** that places the best portfolio for a chosen volatility and its mix with the risk-free asset on the CML (from the reference notebook).
   - **Weights:** a heatmap table (owner decision): assets as rows, the selected methods as columns, the weight printed in each cell, the cell shaded on a straight scale from 0% to the max weight per asset; sticky asset column on phones; a caption says what the shade means.
   - **Risk:** risk contribution per asset per method; correlation heatmap; concentration metrics.
   - **Risk** also shows historical VaR and CVaR at 95% for each portfolio (v1 if time).
   - **Inputs:** the annualized covariance matrix (table), the correlation matrix (heatmap) and the expected return of each asset; reflects the sample or Ledoit-Wolf choice.
   - **Data:** daily prices and returns for the selected dates, and a per-asset statistics table (mean, standard deviation, minimum, maximum, coefficient of variation, Sharpe). Download as CSV.
   - **Returns:** growth of 1 USD for each method over the period, labeled in-sample.
   - **Methodology:** one section per method (what it does, in plain words; the idea behind it; when it works well and its main weakness; the formula, inside a collapsed block), then the general methodology built from `docs/methodology.md` (data, period, how each number is built per section 6b, limitations, data source and exact dates) and the full disclosures (section 7). Each one-line definition on the page links to its section with "Learn more". For the minimum cut the one-line definitions are enough; the full tab follows in Part 7.

**Footer:** educational disclaimer, data source ("Prices from Yahoo Finance via yfinance, unofficial"), link back to the owner's site.

## 4. Control types (owner's rule: useful but not cluttered)

| Control | Used for |
|---|---|
| Slider | Continuous values: target risk, max weight, risk-free rate |
| Checkbox | Show or hide layers on a chart; placed next to the chart it affects |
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

Also computed: the efficient frontier under the same caps, the Monte Carlo cloud (random long-only portfolios), the target-risk portfolio and the CML.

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
1. For educational and informational purposes only; not investment advice or a recommendation to buy or sell any security.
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
| Comparison tab with frontier, MC cloud, CML, target-risk slider | v1 | From the owner's notebook; visual |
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
| Annualisation by asset type (365 only when every asset is crypto) | on hold | Waiting for the reviewer's numbers |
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

## Part 5 · Frontier, cloud, target risk, narrative
- [ ] `frontier.py`: frontier under caps, Monte Carlo cloud, target-risk portfolio, CML
- [ ] `narrative.py`: the one-sentence answer from templates
- [ ] `docs/methodology.md`
Tests: frontier points are feasible and monotone; target-risk portfolio volatility equals the target within tolerance; narrative uses only computed numbers.

## Part 6 · App: control panel, answer, cards
- [ ] Sidebar per section 3, help icons, preset loaded by default
- [ ] One-sentence answer and the comparison table with its method selector (replaces the five cards)
- [ ] Plotly theme in `app/charts/theme.py`
Tests: Streamlit AppTest smoke test (app runs with the preset, changing a control recomputes).
Success: owner approves the look and the flow. Gate.

## Part 7 · Tabs
- [ ] Comparison (with layer checkboxes and target-risk slider), Weights, Risk (with VaR and CVaR if time), Inputs, Data (with CSV download), Returns, Methodology
Success: every chart uses the method colors and shows hover details; no empty tab.

## Part 8 · Polish and release
- [ ] Disclosures and footer; README with screenshots and how to run
- [ ] Final deploy; check the public URL from a clean browser
- [ ] Reviewer confirms `context/` is not in git

## Definition of done (v1)

- [ ] Public URL works from a clean browser, including when Yahoo is down (snapshot)
- [ ] CI green; tests offline
- [ ] Calculation package has no Streamlit import
- [ ] Disclosures visible; no employer data; `context/` not published
- [ ] Owner approved the look; `STATUS.md` updated; URL and screenshots handed to the site project
