# Part 4 · Methods and metrics · full review

Date: 2026-11-29. Reviewed: the uncommitted work on top of `1020200` (`src/optimizer/estimators.py`, `constraints.py`, `metrics.py`, `methods/`, `tests/test_methods.py`, `tests/test_metrics.py`, `tests/test_reference.py`, the quant entry in `docs/STATUS.md`). Nothing in the repo was changed by this review except this file and one line in `docs/STATUS.md`. All experiments ran from a folder outside the repo.

## Verdict: FAIL, on two defects. Everything on the preset is correct.

The literal success criteria of Part 4 are met: all tests pass (289) and the preset results are printed. I recomputed every number in the quant's table from the snapshot with my own code and an independent solver, and all of them match (table below). On stock-like data (all correlations positive) I could not find a single wrong answer in more than 11,000 runs.

The part still fails the math check, because two methods break the `Optimizer` contract ("sums to 1, within bounds") or return a wrong answer without an error, for inputs a user can reach once tickers are free:

1. **Q1. Risk parity is wrong or missing when an asset is negatively correlated with the others** (an inverse fund, a hedge). With a cap it can return weights that are not the solution, with a note that states something false. Without a cap it reports a failure although the answer exists.
2. **Q2. An asset with zero volatility makes inverse volatility return `NaN` weights as a normal result**, and minimum variance report a Sharpe ratio of -2.9e16.

Neither affects the preset. Both are small fixes. After Q1 and Q2 (and Q3, one line), a change review is enough to close the part.

## The preset table, recomputed

Snapshot, 2021-11-29 to 2026-11-27, 1255 prices, 1254 returns, risk-free rate 4%, cap 30%, sample covariance. "Mine": prices read with the `csv` module, returns, mean and covariance in plain numpy; minimum variance and maximum Sharpe solved as convex problems with cvxpy and Clarabel (maximum Sharpe through the usual change of variables); risk parity by Newton on the log-barrier formulation; inverse volatility by bisection on a water-filling level. `mu` and `cov` differ from the package by 1.1e-16 and 1.0e-16.

| Method | Return (quant / mine) | Volatility | Sharpe | Effective N | Largest weight | Top 3 | Largest weight difference |
|---|---|---|---|---|---|---|---|
| equal_weight | 14.76% / 14.7606% | 13.29% / 13.2869% | 0.810 / 0.8099 | 10.00 / 10.000 | 10.00% / 10.000% | 30.00% / 30.000% | 0 |
| min_variance | 16.22% / 16.2159% | 12.22% / 12.2227% | 0.999 / 0.9994 | 6.55 / 6.552 | 22.54% / 22.540% | 56.43% / 56.430% | 6.2e-08 |
| max_sharpe | 21.77% / 21.7697% | 14.05% / 14.0477% | 1.265 / 1.2650 | 4.76 / 4.764 | 30.00% / 30.000% | 70.14% / 70.137% | 5.2e-08 |
| risk_parity | 15.11% / 15.1062% | 12.84% / 12.8371% | 0.865 / 0.8652 | 9.71 / 9.714 | 12.87% / 12.874% | 36.43% / 36.435% | 1.9e-09 |
| inverse_volatility | 14.87% / 14.8720% | 12.91% / 12.9067% | 0.842 / 0.8424 | 9.57 / 9.568 | 13.73% / 13.732% | 38.93% / 38.934% | 9.7e-17 |

Weights in percent (AAPL, HD, JNJ, JPM, KO, MSFT, PG, UNH, WMT, XOM), mine, all equal to the quant's list to the two decimals shown:
- min_variance 0.00, 0.00, 22.54, 7.02, 20.44, 12.11, 11.28, 4.38, 8.77, 13.45
- max_sharpe 6.47, 0.00, 13.93, 9.72, 13.48, 0.18, 0.00, 0.00, 30.00, 26.21
- risk_parity 7.46, 8.11, 12.87, 9.08, 12.06, 9.15, 11.11, 8.64, 10.01, 11.50 (risk contributions 10.00% each)
- inverse_volatility 8.24, 9.25, 12.73, 9.46, 13.73, 8.13, 12.48, 7.09, 10.18, 8.71

Historical one-day VaR and CVaR at 95% (not in the quant's table; package and my recomputation agree to all digits shown): equal weight 1.263% and 1.841%; minimum variance 1.132% and 1.641%; maximum Sharpe 1.322% and 1.903%; risk parity 1.197% and 1.763%; inverse volatility 1.194% and 1.758%.

The other claims in the quant's entry also reproduce: largest difference against PyPortfolioOpt 5.6e-07 (minimum variance weights), 5.2e-07 (maximum Sharpe weights), 2.1e-10 (volatility), 3.3e-09 (Sharpe); 289 passed; 28 files formatted.

## Findings, by severity

### High: fix before the part can pass

**Q1. Risk parity fails, or is silently wrong, with negative correlations.** Owner: quant. `src/optimizer/methods/risk_parity.py:35-49` (the problem that is solved) and `:52-57` (the rule that accepts the answer).

The method minimizes the squared distance of the risk shares from 1/N. That problem is not convex. With negative correlations it has extra stationary points where one asset sits at weight 0 (or at the cap) with a risk share of 0 or below, and SLSQP started from inverse volatility stops there with `success=True` at the tightest tolerance.

- Without a cap the check at `:52-57` catches it and raises, so nothing wrong is shown, but risk parity has no result although the equal-contribution portfolio exists and is unique. Smallest input found, three assets:
  `cov = [[0.1372, -0.0646, -0.0906], [-0.0646, 0.0526, 0.0353], [-0.0906, 0.0353, 0.0985]]` (volatilities 37%, 23%, 31%; correlations -0.76, -0.78, +0.49). Package: `The solver stopped before the risk contributions were equal (largest gap 33.33%).` Exact answer (Newton): weights 0.3741, 0.3548, 0.2711, shares 1/3 each.
- With real data: three preset stocks (AAPL, MSFT, JPM) plus one asset whose daily return is minus the average return of the ten preset stocks (what an inverse fund does; correlation with the stocks -0.54 to -0.66), no cap: same failure. The exact answer is 13.8%, 11.3%, 16.6%, 58.2%. With the ten stocks plus a noisier hedge (correlation -0.19 to -0.28) it fails too. Of 15 such combinations, 6 fail; all 6 with correlation at or above -0.15 work.
- With a cap the check is skipped whenever any weight touches the cap (`and not capped_tickers(...)`), so a wrong stationary point is returned as the answer:
  - `cov = [[0.1094, 0.0313, -0.0181, -0.0351, 0.0250], [0.0313, 0.0178, -0.0318, 0.0093, 0.0168], [-0.0181, -0.0318, 0.1879, -0.1181, -0.1001], [-0.0351, 0.0093, -0.1181, 0.1843, 0.0869], [0.0250, 0.0168, -0.1001, 0.0869, 0.1255]]`, cap 0.41. Package: weights 0.2348, 0.41, 0, 0.1878, 0.1674, with the note `The 41.0% cap binds on A1, so risk contributions cannot be equal: they range from -0.0% to 25.6% instead of 20.0% each (largest gap 20.0 percentage points).` The exact equal-contribution portfolio is 0.1029, 0.3386, 0.2676, 0.1633, 0.1277: its largest weight is 33.9%, under the cap. The note is false and the weights are wrong.
  - Real data: AAPL, MSFT, JPM plus a hedge (correlation -0.36 to -0.47), cap 30%. Package: 0.2128, 0.2162, 0.2711, 0.30, objective 2.324. The feasible portfolio 0.30, 0.30, 0.30, 0.10 has objective 2.008. So the reported portfolio is not the solution of the stated problem.
- How often, on random covariances with correlations of both signs (three factors, two volatility ranges), 600 inputs per size, no cap: 0 failures with 3 assets, 66 with 5, 375 with 10, 557 with 20, 578 with 30, 584 with 50. The same generator with positive correlations only: 0 failures in 3,600. With a cap and mixed signs (270 inputs): 17 answers worse than a multistart by more than 1e-4 in the objective (worst 5.94 against 0.097), 7 false "cannot be equal" notes, 19 errors.
- Why no test sees it: `make_inputs` in `tests/test_methods.py:26-38` builds every matrix with a common positive factor or one equal correlation, and the preset stocks are all positively correlated.

What a fix needs to achieve (the design is the quant's): without a binding cap the equal-contribution portfolio always exists, so solve it with a formulation that cannot stall (the convex log-barrier one already written as `spinu_risk_parity` in the tests converges on all the inputs above), and use the least-squares problem only when that answer breaks the cap; with a cap, do not accept a result just because a weight touches the cap. Add tests with negative correlations, with and without a cap.

**Q2. A zero-volatility asset gives `NaN` weights with no error.** Owner: quant; the orchestrator decides whether the data layer should also drop constant-price tickers with a note. `src/optimizer/methods/inverse_volatility.py:21-22`, `src/optimizer/metrics.py:43` and `:58`, `src/optimizer/estimators.py:74-75`.

Input: AAPL, MSFT, KO from the snapshot plus a column with a constant price (a money-market fund quoted at 1.00, a halted ticker).
- Inverse volatility returns `[0, 0, 0, nan]`, sum not 1, only a numpy warning. `run_all` returns it as a result with volatility and Sharpe `nan`.
- Minimum variance with no cap returns 100% in that asset: volatility 0, Sharpe -2.94e16.
- Risk parity fails with `The solver did not converge (Singular matrix C in LSQ subproblem).`
- `correlation` has `NaN` in that row and column; `asset_statistics` gives `cv = nan` and `sharpe = -inf`.

A nearly constant asset (daily volatility 0.01%) works in all five methods and gives what the definitions say (97% to 100% in that asset without a cap), so only the exact zero needs handling: one clear, plain-English refusal before any method runs.

### Medium

**Q3. `portfolio_result` and `risk_contribution` ignore the labels of the weights.** Owner: quant. Fix before Part 5, which will call `portfolio_result` for the frontier and the target-risk portfolio. `src/optimizer/metrics.py:35-37` and `:50-52`.
The preset maximum Sharpe weights sorted by size and passed with the same `inputs`: return 14.20%, volatility 16.92%, Sharpe 0.603, instead of 21.77%, 14.05%, 1.265, with no error. `historical_var_cvar` does align by label (`returns[weights.index]`) and gives the same numbers in any order. A subset of the tickers does raise (shape mismatch). One line (reindex to `inputs.mu.index`, or refuse a different index) closes it.

**Q4. No minimum number of observations.** Owner: the orchestrator assigns it (quant in `build_inputs`, or the date control in the app). Fix before Part 6. `src/optimizer/estimators.py:47-57`; the data layer has no rule either.
Exact dates are a v1 feature, so a very short window is reachable. Last rows of the snapshot, ten assets:
- 5 returns (covariance rank 4): all five methods return; Sharpe ratios 16 to 54.
- 3 returns (rank 2): minimum variance Sharpe 218; maximum Sharpe and risk parity fail.
- 1 or 2 price rows: `mu` or `cov` are `NaN`; equal weight and inverse volatility come back with `NaN` metrics; the other three fail with `Inequality constraints incompatible` or `Rank-deficient equality constraint subproblem HFTI`.
With fewer returns than assets the covariance is singular and the output is noise presented as a result. Related: for random matrices with a condition number of 1e8 minimum variance returned up to 21% more variance than the true minimum with `success=True` (23 times at 1e10; within 0.02% up to 1e6; two near-identical share classes at correlation 0.999999 are solved exactly). Real windows with many more returns than assets are far from that: the preset has a condition number of 17.

**Q5. Text that reaches the screen.** Owner: quant. Fix before Part 6.
- `src/optimizer/methods/solver.py:42` puts scipy's own message into the reason: `The solver did not converge (Positive directional derivative for linesearch).`, also `Singular matrix C in LSQ subproblem`, `Iteration limit reached`. `RunResult.failures` is documented as a plain-English reason; this is not plain English for the non-expert user.
- `src/optimizer/methods/risk_parity.py:54-57`: `largest gap 33.33%` is a difference between shares, so percentage points, as the note in the same file says.
- `src/optimizer/methods/risk_parity.py:68-70`: the note can print `-0.0%` and negative shares (`they range from -8.0% to 37.2%`). A negative risk share is correct for a hedge, but the sentence needs to survive it, and `-0.0%` should not appear.
- `src/optimizer/constraints.py:28-32`: `with 1 assets`; and when the cap is within 0.05 points of 1/N the message contradicts itself: `check_cap(7, 0.1428)` gives `A 14.3% cap cannot be met with 7 assets: the weights would add up to 100.0% at most. The lowest cap that works is 14.3%`. Harmless if the cap slider moves in whole percents; the app-builder should know.
- The maximum Sharpe refusal (`No portfolio within the cap has an expected return above the risk-free rate of 4.00%, so the Sharpe ratio cannot be maximized.`), the cap message in the normal case and the three notes are plain, have no exception names, no em dashes, and every number in them is computed. I recomputed the risk parity note on the preset at caps 12.5%, 12%, 11.5%, 11%, 10.5%, 10.1% and 10%: tickers at the cap, range and gap all correct (for example cap 12%: JNJ and KO at the cap, 9.1% to 10.2%, gap 0.9 points).

**Q6. Tiny positive weights instead of exact zeros.** Owner: quant, or the app-builder if it is handled on screen. Before Part 6.
Preset minimum variance: HD is 9.3e-19, AAPL exactly 0. Preset at a 15% cap: HD 3.9e-16 and UNH 2.3e-17 in maximum Sharpe. On real subsets up to 6 such weights in one portfolio; 26 of 50 in a synthetic case. They change no metric (they round to 0.00%), but anything that counts holdings with `weights > 0` will count them. The `np.clip` in `solver.py:52` does not remove them.

### Low: can wait

**Q7. The tolerance ladder is silent, and its last step is 100 times less accurate.** `src/optimizer/methods/solver.py:11` and `:29-42`. Owner: quant.
Forcing each tolerance on 102 real cases, largest weight error against a run at 1e-14: 8.1e-07 at 1e-12, 6.8e-06 at 1e-10, 1.2e-04 at 1e-8 (0.012 percentage points, above the 1e-4 the cross-check states). Nothing tells the caller which step was used. How often it matters: on 1,452 real cases minimum variance and risk parity always converged at 1e-12, and maximum Sharpe needed 1e-10 in 4 of 2,770 runs and never 1e-8. On synthetic inputs risk parity used 1e-10 in 66 and 1e-8 in 23 of 711. So on real data the claim holds; in the worst case the weights are right to about 0.01 points, which is the display precision. Acceptable as it is; say so in the methodology. Also: at 1e-8 SLSQP's own accuracy on the sum is about 1e-8, the same as `FEASIBILITY_TOLERANCE`, so some of those runs are rejected with `The solver returned weights that break the constraints.` when the weights were usable.

**Q8. Clip without renormalizing.** `src/optimizer/methods/solver.py:44-52`. A result with the sum off by up to 1e-8 and negatives down to -1e-8 passes the check and is clipped, so the worst case that can be returned is a sum of 1 + (number of negative weights + 1) x 1e-8: 7.9e-08 for 10 assets, 2.8e-07 for 30, 4.8e-07 for 50 (forced with a stubbed solver). With the real solver I never saw a weight outside the bounds: largest deviation of the sum 2.8e-10 on real data and 9.7e-09 on synthetic inputs; cap violations and negative weights 0 in 37,734 portfolios. Removing the clip changes no test result. Acceptable.

**Q9. No path returns weights after a reported solver failure.** Checked by reading and by mutation (removing the `raise` fails four tests; skipping the feasibility check fails twelve). The one way to return a non-solution with `success=True` is Q1.

**Q10. Test gaps.** Owner: quant. Of 62 one-line mutations run in a copy outside the repo, 55 were caught. The eight asked for (n instead of n-1, 365 instead of 252, log returns, cap dropped from each of the four capped methods, wrong sign in Sharpe in the metric and in the optimizer, risk contributions not normalized, feasibility check skipped, weights returned on solver failure) are all caught. Not caught by any test:
1. Maximum Sharpe with the equal-weight start only (the second start is never shown to be needed; in 1,048 synthetic cases each start alone reached the same optimum).
2. CVaR with `<` instead of `<=` (differs only when a day equals the interpolated quantile).
3. The cap check removed from `run_all` only (every method repeats it, so behavior is the same).
4. `check_cap` without its tolerance (no test uses an N where N x (1/N) is below 1 in floating point, for example 49).
5. The solver without the clip.
6. The risk parity note with a wrong "instead of X% each".
7. `AT_CAP_TOLERANCE` set to 1e-2.
Missing input classes, more important than the seven above: negative correlations (Q1), a zero-volatility asset (Q2), weights in another order (Q3), fewer returns than assets (Q4). The hand-made VaR example in `tests/test_metrics.py:188-200` has a negative VaR (the 5% quantile is +0.9%), which is a confusing example to check by hand, though the assertions are right. I found no hardcoded result that could hide a wrong answer: the by-hand constants (variance 0.036, the 60/40 portfolio, CVaR 0.03) are correct, and the reference tests compare two solvers on the same inputs.

**Q11. Formulas.** `inverse_volatility.py:15` shows only the uncapped rule; with a binding cap the code does more (the note explains it when it happens). The other four state the problem the code solves (risk parity scales the same objective by N squared, which does not move the solution). All five have balanced braces and use only standard commands (`\frac`, `\sqrt`, `\sum`, `\min`, `\max`, `\text`, `\top`, `\le`, `\left`, `\right`, `\quad`). Not rendered in a browser: that is for Part 6.

**Q12. The reference test reads the live snapshot** (`tests/test_reference.py:25-27`). Acceptable. It compares two solvers on whatever the snapshot holds, so there is no stale constant. The cost: a snapshot refresh changes the inputs of 60 tests, so CI can go red on a data change (for example `run.failures == {}` at line 66 depends on the data: on real subsets maximum Sharpe had no answer in 266 of 7,600 cases, 4 of them on five-year windows). If that ever happens, freeze a copy under `tests/resources/`.

**Q13. Simplicity.** No change requested. 171 tests in one file are 31 functions with parameters and read well. `methods/solver.py` removes real duplication. Things I noticed and would leave: `require_feasible` is called six times per `run_all`; `capped_tickers` lives in `solver.py` but is about the cap (it belongs with `constraints.py`); the two starts in maximum Sharpe (see Q10.1).

## The four places beyond the contract: my judgment

- **(a) `Optimizer.note(weights, inputs)`, not abstract.** Accept. It keeps each method's sentence next to its math and lets `run_all` fill `PortfolioResult.note`. Add it to `docs/CONTRACTS.md`.
- **(b) `OptimizationError` and `run_all(inputs) -> RunResult(results, failures)`.** Accept. The app needs it: maximum Sharpe legitimately has no answer whenever nothing within the cap beats the risk-free rate (200 of 1,900 one-month cases on real subsets), and one missing method must not blank the other four. Simplest form is what is there. One suggestion, not a requirement: the tests and the app look results up by key, so a dict keyed by method would save a line at every use.
- **(c) `Inputs` in `estimators.py`, `PortfolioResult` in `metrics.py`, no `PortfolioMetrics`.** Accept. The contract fixes the shapes, not their module, and there is no import cycle (`metrics` imports `methods`, `methods` import `estimators`). Fix the layout line in `docs/CONTRACTS.md` (`metrics.py: PortfolioResult, run_all, risk_contribution, correlation, historical_var_cvar`).
- **(d) VaR and CVaR as a separate function.** Accept. They need the daily returns, which `Inputs` does not carry, and they are "v1 if time". Document the convention in the contract: one-day, positive numbers are losses, 95%, linear-interpolated quantile.
- **`CapCheck`.** Accept: it is what the 1/N warning in the app needs (feasible, lowest cap, message).
- **`methods/solver.py`.** Accept: a helper, not a method; `METHODS` in `methods/__init__.py` is the registry.

Field by field, `Inputs`, `Optimizer` (`name`, `key`, `formula`, abstract `weights`) and `PortfolioResult` (ten fields, same names and types) match `docs/CONTRACTS.md`; keys and order are the five in the contract. "Sums to 1" holds within 1e-8, not exactly (Q8). Owner of the contract update: orchestrator.

## Check by check

1. **Lint, format, tests.** `uv run ruff check`: All checks passed. `uv run ruff format --check`: 28 files already formatted. `uv run pytest`: 289 passed in 6.98s (methods 171, metrics 12, reference 60, data 43, package 2, smoke 1). Offline: the three Part 4 test files run with sockets blocked, a dead proxy and counters on `yfinance.download` and `yfinance.Ticker`: 243 passed, 0 network attempts.
2. **Mathematics, independently.**
   - Estimators: simple returns, mean x 252, covariance with n-1 x 252 recomputed from the snapshot, equal to 1e-16. Ledoit-Wolf recomputed from the 2004 formula (shrinkage 0.0360 on the preset): equal to 2e-16 relative; the docstring correctly says scikit-learn uses divisor n. `asset_statistics` recomputed by hand for KO: equal.
   - Closed forms: two assets (minimum variance 0.75, maximum Sharpe 0.557143, risk parity 0.60, all equal to the formulas and to a grid of two million points; with caps 0.55 and 0.70 as well); uncorrelated assets (inverse variance, excess return over variance, inverse volatility; differences 4e-07, 2e-08, 0); four identical assets (equal weights; maximum Sharpe puts 100% in one of them, which is one of the tied optima); three assets on a grid of step 0.0005 at caps 100%, 50%, 40%, 34%: the package is never worse than the best grid point.
   - Real data: 7,600 inputs (subsets of 2 to 10 preset tickers; windows of five years, one year, three months, one month; five cap settings), 37,734 portfolios. Solver failures 0. Minimum variance and maximum Sharpe: first-order optimality gap (the most any feasible portfolio can gain along the gradient) at most 5.5e-06 and 1.8e-06 relative. Risk parity without a binding cap: contributions equal within 1.8e-07 and weights within 1.7e-07 of Newton (5,411 cases); with a binding cap, against a 32-start multistart on 313 cases: no better objective beyond 2.4e-10, weights within 9.5e-08. So on stock-like data the single start is enough; it is not enough with negative correlations (Q1).
   - Synthetic: 840 inputs (factor model with mixed signs, correlation 0.999 and 0.99999, ill-conditioned, fewer observations than assets, two identical assets, daily units; 2 to 50 assets; caps down to 1/N). Outside the ill-conditioned kind, minimum variance is within 3.4e-12 of the cvxpy variance and maximum Sharpe within 2.1e-12 relative of the cvxpy Sharpe; inverse volatility equals the bisection answer within 2.4e-16 in all 840 (every weight at or under the cap, sum 1, proportional among the uncapped).
   - KKT at the bounds, preset at four settings: assets at zero have a gradient on the losing side, assets at the cap on the winning side, interior assets share one multiplier.
   - Maximum Sharpe with no portfolio above the risk-free rate: refuses with a clear message; never returned an answer in that case. With the best excess return barely positive (1e-2 down to 1e-15 and exactly 0 on the preset at 30%): returns the highest-return portfolio, which is right, since it is the only one with a positive excess.
   - Metrics: every one recomputed (table above); risk contributions sum to 1; correlation from the covariance; VaR and CVaR: weighted sum of simple returns, weights aligned by label, 5% quantile by linear interpolation (numpy default), losses positive, CVaR the mean of the days at or below the cutoff (63 of 1,254 on the preset).
3. **Constraints.** Cap exactly 1/N (N = 2, 3, 4): every method returns equal weights; risk parity adds a note listing every asset, which is true. Cap below 1/N, zero, negative: `InfeasibleCapError` from every method and from `run_all`, with the message. Cap above 1: treated as 1, no notes. N = 1: weight 1 with cap 1; cap 0.5 is refused. N = 2 at cap 0.6: all four non-trivial methods return 40/60 when the free answer is beyond the cap. A cap 1e-10 under 1/N is accepted by the tolerance and the sum is short by 4e-10.
4. **Solver failure.** See Q7, Q8, Q9.
5. **The quant's own list.** Zero volatility: real, fix (Q2). Order of weights: real, fix before Part 5 (Q3). Tiny weights: real, handle before Part 6 (Q6). Reference test on the live snapshot: acceptable (Q12).
6. **Mutations.** Q10.
7. **Contract.** Section above.
8. **Hard lines.** No `streamlit` import under `src/optimizer/` (grep and the AST test). Numbers come from code; no typed results in the source or the tests. `context/` is ignored and has 0 tracked files. Against the local reference material: no code line in common with the new files beyond a standard import, no shared six-word sequence in the code, comments, tests or the quant's entry, no long numeric literal in common. No private paths, no emails, no secrets, no em dashes in the new files.
9. **Copy.** Q5 and Q11. Method names are the five in `docs/PLAN.md` section 5.
10. **Simplicity.** Q13.

Speed, for Part 6: `run_all` on the preset takes 28 ms and `build_inputs` 6 ms.

## What is verified, read, and not verified

- **Verified by my own computation:** estimators; the whole preset table; the five methods on closed forms, on 7,600 real-data inputs and on 840 synthetic inputs (risk parity on about 8,000 more), each against a different solver or formulation; metrics; VaR and CVaR; cap handling; solver failure paths; the ladder's accuracy; the clip bound; the note arithmetic; the claims in the quant's entry; the 62 mutations; offline tests.
- **Read only:** LaTeX formulas (syntax checked, not rendered); the wording of messages; `docs/CONTRACTS.md` conformance; coding standards.
- **Not verified:** formulas rendered in the browser (Part 6); behavior with a real negatively correlated ticker from Yahoo (I built the hedge asset from the snapshot returns because tests and review stay offline); Ledoit-Wolf beyond the preset window; anything in Part 5.

## What to fix, and when

| When | Finding | Owner |
|---|---|---|
| Before this part passes | Q1 risk parity with negative correlations; Q2 zero-volatility asset | quant |
| Before Part 5 builds on it | Q3 weights aligned by label | quant |
| Before Part 6 | Q4 minimum observations; Q5 messages; Q6 tiny weights | orchestrator assigns Q4; quant; quant or app-builder |
| Can wait | Q7, Q8, Q10, Q11, Q12, Q13; contract update | quant; orchestrator for `docs/CONTRACTS.md` |

---

# Change review of the fixes · 2026-11-29

Reviewed: the quant's uncommitted fixes for Q1 to Q6, Q11 and part of Q10, and the orchestrator's update of `docs/CONTRACTS.md` (HEAD still `1020200`). Experiments ran outside the repo; nothing in the repo was changed except this section and one line in `docs/STATUS.md`.

## Verdict: PASS to close Part 4, with one fix required before Part 6

The two defects that failed the part are gone, no wrong number reaches a result on any input I tried, and the preset is unchanged in every digit. The new risk parity is a sound definition and its implementation matches my own solution. One new finding must be fixed before free tickers go live (N1: risk parity with a cap has no answer when one asset is very calm, such as a Treasury-bill fund next to stocks). It is a missing result with a clear message, not a wrong one, so it does not block closing the part or starting Part 5.

`uv run ruff check`: All checks passed. `uv run ruff format --check`: 28 files already formatted. `uv run pytest`: 453 passed (methods 329, metrics 18, reference 60, data 43, package 2, smoke 1). The three Part 4 test files with the network blocked: 407 passed, 0 network attempts.

## Earlier findings

| Finding | Status | Evidence |
|---|---|---|
| Q1 risk parity with negative correlations | FIXED (new finding N1 on a different input) | The three-asset matrix returns 0.3741, 0.3549, 0.2710 with shares 1/3 each. The five-asset matrix at a 41% cap returns the exact equal-contribution portfolio and no note. Real stocks plus a hedge: 54 cases, no wrong answer, the only refusals are the exactly singular ones (below). Sweeps: about 1,300 inputs, see point 3 below |
| Q2 zero volatility | FIXED | `build_inputs` refuses a constant price and names the ticker. `run_all` with hand-made inputs (zero variance, `NaN` or infinity in `mu`, `cov` or the risk-free rate, zero or negative-definite covariance): no non-finite number in any result; the method goes to `failures` |
| Q3 labels | FIXED | Weights in another order give the same result (21.77%, 14.05%, 1.265), returned in the order of the inputs. A subset, an extra asset, a renamed or duplicated label raise `ValueError` |
| Q4 observations | FIXED | 59 returns refused, 60 accepted (10 assets); 79 refused, 80 accepted (40 assets). Rule judged below |
| Q5 messages | FIXED | Section "Messages" |
| Q6 tiny weights | FIXED | 432 real cases: no weight between 0 and 1e-8, largest deviation of the sum 3.3e-16, nothing above the cap. Preset: AAPL and HD exactly 0 in minimum variance |
| Q8 clip without renormalizing | FIXED as a side effect | The sum is now exact |
| Q10 test gaps | PARTLY | The four missing input classes are covered; `check_cap` tolerance and the "instead of X% each" figure are now caught. Survivors below |
| Q11 formulas | FIXED | Inverse volatility mentions the cap step; risk parity states the new problem |
| Q7, Q12, Q13 | open, as agreed | Risk parity now has its own tolerance ladder (1e-14, 1e-12, 1e-10) |

## Q1: the new risk parity, judged on its merits

The method: for a level lambda, minimize 0.5 w'Sigma w - lambda sum(ln w_i) with 0 < w_i <= cap; choose lambda so the weights sum to 1.

**1. Is it well defined, and what does its solution look like?**

- For a fixed lambda the problem is strictly convex on the box (the logarithm is strictly concave, Sigma is positive semi-definite), so it has exactly one solution w(lambda).
- Optimality: (Sigma w)_i - lambda / w_i + nu_i = 0 with nu_i >= 0 and nu_i = 0 unless w_i is at the cap. Multiply by w_i: w_i (Sigma w)_i = lambda - nu_i w_i. So every asset under the cap has the same contribution lambda, which is positive, and every asset at the cap has lambda - nu_i x cap, which is less or equal and can be negative. "Free assets contribute equally, capped assets contribute less" is therefore a property of the solution, with any sign of correlation. A capped hedge with a negative contribution is one case of it.
- Without the cap the solution scales as sqrt(lambda) times a fixed vector, so normalizing gives exactly the equal-contribution portfolio. If that portfolio fits under the cap, it is a solution of the capped problem too, and it is what the code returns.
- A lambda that makes the weights sum to 1 always exists when N x cap > 1: the sum is continuous in lambda, goes to 0 as lambda goes to 0 and to N x cap as lambda grows. The case N x cap = 1 is handled apart (equal weights).
- **Uniqueness of lambda, the point the quant was unsure about.** With w = sqrt(lambda) z, the derivative of the sum of weights has the sign of q = z_F' (D Sigma_FF D + I)^-1 1, where F are the free assets and D = diag(z_F).
  - *When all covariances are zero or positive, the sum is increasing and the solution is unique.* Proof: let A = D Sigma_FF D. Optimality on the free assets gives A1 = 1 - c with c_i = z_i x cap x (sum of covariances of asset i with the capped assets) >= 0. A has non-negative entries and row sums at most 1, so (I + A)^-1 1 = (I - A^2)^-1 (I - A) 1 = sum over k of A^(2k) c, which is non-negative; hence q >= 0, and q > 0 as soon as a free asset has a positive covariance with a capped one (with no capped asset q is half the sum). This covers every stock-only portfolio.
  - *With negative covariances it is not always monotone.* Counterexample: volatilities 10.7%, 81.1%, 8.9%; correlations 0.863, -0.971, -0.747 (covariance `[[0.011449, 0.074889, -0.009247], [0.074889, 0.657721, -0.053918], [-0.009247, -0.053918, 0.007921]]`). At caps of 58.3% and 58.6% the stated problem has three solutions, each satisfying the optimality conditions to 1e-14: at 58.3% they are (0.4068, 0.0126, 0.5806), (0.4028, 0.0142, 0.583) and (0.389, 0.028, 0.583).
  - *What happens then.* In this example the extra solutions exist only for caps above 58.06%, which is the largest weight of the equal-contribution portfolio; there the code returns the equal-contribution portfolio, the right choice. Below 58.06% the solution is unique. I searched 33,000 random matrices (11,000 with positive correlations only, 22,000 with mixed signs, half of those near-singular with volatilities from 3% to 90%): the sum fails to be monotone in 13, none with positive correlations, and in none of the 13 are there several solutions while the cap really binds. So I found no input where the bisection can land on one of several answers, and I cannot prove there is none. If it happened, the result would still be a valid portfolio with the stated property, but not the only one.
  - One consequence that is real in the example: as the cap goes from 58.1% to 58.0% the shares jump from one third each to 76%, 76% and -52%. That belongs to the definition on such an extreme matrix (two assets correlated -0.97), not to the code.

**2. Is it a defensible definition of risk parity with a cap? Yes, and I prefer it to least squares.**

- It keeps what risk parity means for every asset the cap leaves free, and reduces to the exact definition when the cap does not bind. Least squares on the shares spreads the deviation over all assets and has no such reading.
- It is one convex problem per level, so the answer can be certified from the optimality conditions. The least-squares problem is not convex; that is what produced Q1.
- On a hedge it does the sensible thing. AAPL, MSFT, JPM and a hedge at a 30% cap: the uncapped answer wants 46.5% in the hedge; the new method holds it at 30% (weights 21.9%, 21.1%, 27.1%, 30.0%; shares 36.0%, 36.0%, 36.0%, -8.0%); the best least-squares point is 30%, 30%, 30%, 10%, which cuts the hedge to a third of what the cap allows. I confirm the quant's numbers.
- It is the formulation used in the literature on risk budgeting with constraints (logarithmic barrier, lambda set by the budget).
- It does not minimize the reported deviation. On the preset the price of that is nil:

| Cap | New weights (%) | Least-squares weights (%) | Largest weight difference | Largest gap, new / least squares | Volatility, new / least squares |
|---|---|---|---|---|---|
| 12% | 7.54, 8.21, 12.00, 9.19, 12.00, 9.22, 11.30, 8.76, 10.14, 11.63 | 7.52, 8.20, 12.00, 9.18, 12.00, 9.19, 11.37, 8.75, 10.15, 11.64 | 0.07 points | 0.88 / 0.87 points | 12.871% / 12.868% |
| 11% | 7.96, 8.70, 11.00, 9.71, 11.00, 9.60, 11.00, 9.25, 10.79, 11.00 | 7.88, 8.69, 11.00, 9.75, 11.00, 9.49, 11.00, 9.25, 10.95, 11.00 | 0.17 points | 1.99 / 1.97 points | 13.001% / 12.996% |
| 10.5% | 8.37, 9.20, 10.50, 10.22, 10.50, 9.99, 10.50, 9.72, 10.50, 10.50 | 8.29, 9.28, 10.50, 10.33, 10.50, 9.84, 10.50, 9.75, 10.50, 10.50 | 0.15 points | 2.59 / 2.58 points | 13.114% / 13.113% |

  (columns AAPL, HD, JNJ, JPM, KO, MSFT, PG, UNH, WMT, XOM; least squares from a 40-start multistart of my own). The same assets end at the cap in both.
- `docs/PLAN.md` section 5 says "solve with bounds and report the deviation from equal contributions". The new method solves with bounds and the note reports the range and the largest gap, so the sentence is still met. It never said the deviation had to be minimal.
- **Does the owner need to decide?** Not to proceed: on stock-only portfolios the two definitions differ by at most 0.17 points of weight in the cases above, and the new one is the better founded. He should be told, because the methodology page will describe it and it is his name on the tool: one line under "Decisions for you" is enough.

**3. Implementation against my own solution.** Mine is a coordinate-wise solver (each weight from its own quadratic, or the cap), a scan of lambda over twelve orders of magnitude for every root, and a check of the optimality conditions on the returned weights; no code shared with the package.

- Preset at caps 12.5%, 12%, 11.5%, 11%, 10.5%, 10.1%: one solution each; largest weight difference from mine 1.6e-09; free contributions equal within 2.4e-08 relative.
- Real data, 684 capped cases (3 to 10 preset tickers; five years, one year, three months; cap at 97%, 90% and 80% of the largest uncapped weight): free contributions equal within 9.7e-08, no capped asset above the level, sum exact, nothing above the cap; on the 114 solved with my own solver, one solution each, weights within 8.2e-09.
- Synthetic, positive and mixed-sign, 3 to 50 assets, caps from 1.2 down to 0.7 times the largest uncapped weight and 1.02/N: 336 capped and 224 uncapped cases, 0 errors, 0 missing or unwanted notes. Uncapped: within 1.6e-11 of my Newton. Capped: weights within 8.8e-09 of mine where I solved both (108 cases, one solution each).
- 30 and 50 assets with caps of 1.02/N, 1.1/N and 1.5/N (48 cases, up to 45 of 50 assets at the cap): all solved; weights within 6.7e-08 of mine on the 12 I solved.
- Precision claimed, "about 1e-6 relative on free contributions": holds on real data and with positive correlations (worst 8.7e-07). With mixed signs at 50 assets the worst was 1.8e-05; the weights are still right to 1e-7.
- Caps just above 1/N (1.01/N down to (1 + 1e-8)/N; N = 2, 4, 10): all solved.
- Time with a binding cap, on this machine: 6 ms at 3 assets, about 15 ms on the preset, 0.3 to 0.9 s at 30 assets, 1.0 to 2.9 s at 50. The quant's 0.9 s at 50 is at the low end of what I saw. Without a binding cap it is under 1 ms.

**4. Note and formula.** I recomputed the note on the preset at seven caps and on the hedge cases: the weight "would need" (12.874% shown as 12.88%, rounded up; the cap is rounded down, so "above the cap" is true whatever the decimals), the ticker, the range, the "instead of" and the gap are right every time (cap 12%: 9.1% to 10.1%, gap 0.9 points). "They cannot be equal" is always true when the note appears, because the equal-contribution portfolio is unique and it breaks the cap. The sentence on negative contributions appears exactly when the smallest share rounds below zero, and is a fair one-line reading. The formula states the problem that is solved; it is long for one line and uses `\tfrac`, `\ln` and `\Rightarrow`, all standard. Not rendered in a browser.

## New findings

**N1. Risk parity with a binding cap fails when one asset is much calmer than the rest. Medium, fix before Part 6. Owner: quant.** `src/optimizer/methods/risk_parity.py:67-105`.
Preset stocks plus one asset with a daily volatility of 0.02% (0.3% a year: a Treasury-bill fund, a stablecoin), cap 30%: `Risk parity could not be solved for these assets and settings.` (detail: `SLSQP: Inequality constraints incompatible`). The answer exists and is simple: the calm asset at 30%, the stocks at 5.2%, 5.7%, 9.0%, 6.4%, 8.4%, 6.4%, 7.8%, 6.0%, 7.0%, 8.1%, equal contributions among them. Of 105 cases (3, 6 or 10 stocks plus the calm asset, daily volatility 0.2% down to 0.001%, caps 25% to 75%) 44 fail: none of 30 at 0.1% a day or more, 1 of 15 at 0.05% (0.8% a year), 5 at 0.02%, 10 at 0.01%, 14 of 15 at each lower level. The first build solved this case. Without a cap it works. My solver and the coordinate-descent function already in `tests/test_methods.py` solve all of them, so the weak point is SLSQP on a badly scaled start, not the definition. The other four methods are not affected. No test has a low-volatility asset with a cap.

**N2. The docstring claims more than is true. Low. Owner: quant.** `src/optimizer/methods/risk_parity.py:3-4` ("the same convex problem, so the answer is unique whatever the signs of the correlations") and `:70-71` ("a larger lambda gives larger weights"). Each fixed-lambda problem is convex; the pair "problem plus choice of lambda" is not one convex problem, and the sum is not always monotone (point 1 above). Say what holds: unique when covariances are not negative; otherwise the equal-contribution portfolio is returned whenever it fits, and no case with several capped answers has been found. `docs/methodology.md` in Part 5 must not promise uniqueness for any correlations.

**N3. `portfolio_result` called directly still returns `inf` and `NaN`. Low, relevant to Part 5. Owner: quant.** `src/optimizer/metrics.py:185-186`. With zero-variance weights: volatility 0, Sharpe `inf`, risk contributions `NaN`, by design (the validity check is in `run_all` only). The frontier, the target-risk portfolio and the random cloud will call it directly, so they need the same check or inputs that came through `build_inputs`. Related: a portfolio volatility that is almost zero passes as valid with an absurd Sharpe. Ten stocks plus an exact inverse of their average, no cap: minimum variance is returned with volatility 0.0000 and Sharpe -897,305; an asset with a daily volatility of 1e-7 gives -25,396. Both need inputs no real ticker has; a floor on portfolio volatility in `is_valid` would close it.

**N4. The contract misses what the app needs. Low, before Part 6. Owner: orchestrator.** `docs/CONTRACTS.md`: it does not mention `InputError` from `build_inputs` (too few returns, zero volatility), which the app must catch and show; nor `OptimizationError.detail`. Line 16 says `solver.py` is "the one shared SLSQP call", but `risk_parity.py` now has its own. The rest of the update matches the code (`note`, `RunResult`, `run_all`, `CapCheck`, `check_cap`, module placement, VaR convention).

**N5. Speed with many assets. Low, for Part 6. Owner: app-builder.** Risk parity with a binding cap takes about half a second at 30 assets and one to three seconds at 50. Fine for the preset (15 ms); the app should cache `run_all`.

**N6. Tests. Low. Owner: quant.** 82 mutations on the changed code in a copy outside the repo: 65 caught, 17 not. Caught, among others: wrong lambda target, cap ignored in the bounded problem, capped problem never solved, loose tolerances, weights returned on solver failure, every figure of the note (ticker, needed weight, range ends, gap, 1/N), note shown or hidden wrongly, zeroing removed or set to 1e-3, the validity check removed from `run_all`, each observation rule (60 to 2, 59 or 61; 2 per asset to 1 or 3; `<` to `<=`; rules not called), both alignment functions, and the eight from the first review. Not caught:
1. Newton without damping.
2. The capped result not passed through `cap_and_renormalize`.
3. `SMALLEST_WEIGHT` at 1e-3.
4. `-0.0%` allowed in the note (no test produces a share that rounds to minus zero).
5. `ZERO_TOLERANCE` at 1e-5.
6. The solver without the clip.
7. `AT_CAP_TOLERANCE` at 1e-2.
8. `percent_down` rounding to nearest.
9 to 14. Each single condition of `is_valid` removed (finite numbers, finite weights, finite contributions, sum, lower bound, cap): they overlap, and no test gives `run_all` a method whose weights break the sum or the cap.
15. CVaR with `<`. 16. The cap check removed from `run_all` only. 17. Maximum Sharpe with one start. (The last three are from the first review.)
The independent checks in the tests are what the quant says: `equal_contribution_by_coordinate_descent` and `capped_by_coordinate_descent` use neither Newton nor scipy, and `assert_capped_risk_parity` checks the optimality conditions on the weights themselves. The capped reference shares one assumption with the code (a higher level gives a larger sum), which is fine given point 1.

**N7. Simplicity. No change requested.** `risk_parity.py` is 151 lines: one Newton loop, one bounded solve inside a root search, the note. It reads top to bottom and the docstrings say why each piece is there. If N1 is fixed by replacing SLSQP-inside-Brent with a direct solver for the bounded problem, the file gets shorter and loses its tolerance ladder; I would welcome that, not require it. The `try` around `np.linalg.solve` and the finiteness check turn a numerical breakdown into the plain message, so they earn their place.

## Q2 to Q6 in detail

- **Q2.** Threshold: a daily volatility below 1e-8 is refused. A constant price, a single change of 1e-7 and noise of 1e-9 are refused; 1e-7 and above pass. Can a `NaN` or `inf` still reach a `PortfolioResult`? Not through `run_all`, with any inputs I built by hand. Through `portfolio_result` directly, yes (N3). Exactly singular covariances: an asset and its exact inverse, minimum variance and risk parity go to `failures`, the others answer; the same asset twice, all five answer.
- **Q4. The rule is sound.** max(60, 2 x assets) returns. For up to 30 assets the floor of 60 decides; above that, two per asset. Evidence on the condition number of the sample covariance:

| Returns per asset | Preset tickers, 40 windows: median (largest) | Synthetic 3-factor model: 30, 40, 50 assets, median against the true value |
|---|---|---|
| 1.1 | 7,477 (3,270,977) | 21,399, 40,350, 72,319 against 532, 1,097, 1,898 |
| 1.5 | 208 (1,775) | 3,204, 4,220, 7,534 |
| 2 | 69 (589) | 1,529, 2,578, 4,134 |
| 3 | 45 (425) | 968, 2,001, 2,925 |
| 5 or 6 | 24 (105) | 771, 1,448, 2,391 |

  "Strictly more returns than assets" would admit the first row; two per asset keeps the estimate within about three times the true condition number. What the rule does not buy is reliability of the result: on the preset the minimum-variance portfolio of a 60-day window shows 65% of the volatility the same weights have over five years (81% for a one-year window). That is in-sample optimism, already in the disclosures, and no threshold removes it. The owner confirms the two numbers; note that 60 returns rules out any period shorter than about three months.
- **No guard against ill-conditioning in v1: I agree.** The solver was exact up to a condition number of 1e6 (first review); the rule keeps real inputs in the hundreds or thousands; two near-identical share classes are solved exactly; an exactly singular case ends in `failures` or in the absurd-Sharpe corner of N3.
- **Q5.** Read as a non-expert: the cap message (`A 14.28% cap cannot be met with 7 assets: the weights would add up to 99.96% at most. The lowest cap that works is 14.29% (1 divided by the number of assets).`, `with 1 asset`), the two input messages (`This period has 5 daily returns, and at least 60 daily returns are needed for 10 assets. Choose a longer period.`; `No day-to-day price variation for CASH in this period: an asset with zero volatility cannot be used. Remove it or choose another period.`), the four method messages (`The calculation did not settle on an answer for these assets and settings.`, `The calculation returned weights outside the allowed limits, so they are not shown.`, `Risk parity could not be solved for these assets and settings.`, the undefined-result one) and the maximum Sharpe refusal are plain, true, with no solver words and no em dashes. Small: the inverse-volatility note says "they are held at the cap" for a single ticker, and "binds" is the one word a newcomer may not know.
- **Q6.** `cap_and_renormalize` keeps the cap exact and the sum exact (checked on the cases above and on edge inputs such as two assets at the cap with noise on the rest). Zeroing weights under 1e-8 moves no weight by more than that.

## Regression

The preset table recomputed again with my own estimators and solvers equals the quant's in every printed digit, weights included:

| Method | Return (quant / mine) | Volatility | Sharpe | Effective N | Largest weight | Top 3 | Largest weight difference |
|---|---|---|---|---|---|---|---|
| equal_weight | 14.76% / 14.7606% | 13.29% / 13.2869% | 0.810 / 0.8099 | 10.00 / 10.000 | 10.00% / 10.000% | 30.00% / 30.000% | 0 |
| min_variance | 16.22% / 16.2159% | 12.22% / 12.2227% | 0.999 / 0.9994 | 6.55 / 6.552 | 22.54% / 22.540% | 56.43% / 56.430% | 6.2e-08 |
| max_sharpe | 21.77% / 21.7697% | 14.05% / 14.0477% | 1.265 / 1.2650 | 4.76 / 4.764 | 30.00% / 30.000% | 70.14% / 70.137% | 5.2e-08 |
| risk_parity | 15.11% / 15.1062% | 12.84% / 12.8371% | 0.865 / 0.8652 | 9.71 / 9.714 | 12.87% / 12.874% | 36.43% / 36.435% | 8.3e-17 |
| inverse_volatility | 14.87% / 14.8720% | 12.91% / 12.9067% | 0.842 / 0.8424 | 9.57 / 9.568 | 13.73% / 13.732% | 38.93% / 38.934% | 9.7e-17 |

PyPortfolioOpt on the same 24 settings: 5.6e-07, 5.2e-07, 2.1e-10, 3.3e-09, unchanged. `run_all` on the preset: 6 ms.

## What to fix, what to decide, what is not verified

| When | Item | Owner |
|---|---|---|
| Before Part 5 builds on it | Nothing blocking. Keep N3 in mind when `frontier.py` calls `portfolio_result`; write N2 correctly in `docs/methodology.md` | quant |
| Before Part 6 | N1 risk parity with a calm asset and a cap, with a test; N4 contract (`InputError`) | quant; orchestrator |
| Can wait | N2 docstring, N5, N6, N7, Q7, Q12, Q13 | quant; app-builder for N5 |

For the owner: (1) be told that risk parity under a binding cap is now "equal contributions among the assets the cap leaves free", with the preset differences above; (2) confirm 60 returns and two per asset.

Not verified: uniqueness of the capped answer with negative covariances when the cap binds (no counterexample in 33,000 matrices, no proof); formulas rendered in a browser; a real Treasury-bill or inverse fund from Yahoo (the calm asset and the hedge were built from the snapshot to stay offline); timings on the deployment machine.

---

# Change review of N1, N2, N3 and the short-period note · 2026-11-29

Reviewed: the quant's uncommitted changes on top of `c1bbdb8` (`src/optimizer/methods/risk_parity.py`, `metrics.py`, `estimators.py`, `tests/test_methods.py`, `tests/test_metrics.py`). Experiments ran from a folder outside the repo, mutations in a copy there; git was used read-only. Nothing in the repo was changed except this section, a section in `docs/reviews/part-3-data.md` and one entry in `docs/STATUS.md`.

## Verdict: PASS. Safe to commit and push. Nothing blocks Part 5.

N1 is fixed: risk parity has one solver, it gives the right answer on every calm-asset case, and it matches my own solution everywhere I tried except matrices that are singular for practical purposes, where it stops with the plain message. N2 and N3 are fixed. The preset is unchanged in every digit. Six low findings, one of them (S1, the short-period rule counts returns, not time) to settle before the owner's gate.

`uv run ruff check`: All checks passed. `uv run ruff format --check`: 37 files already formatted. `uv run pytest`: 516 passed (methods 364, metrics 27, reference 60, data 52, package 2, app smoke 11; no failure in the app files, which are outside this review). The five non-app files with sockets blocked, a dead proxy and counters on the real `yfinance.download`, `yfinance.Ticker` and the curl session: 505 passed, 0 network attempts.

## 1. N1: the new solver against my own

Mine: cyclic coordinate minimization (each weight from its own quadratic, or the cap) for a fixed level, a scan of the level over twelve orders of magnitude to find every root, then bisection; prices read with the `csv` module; no code shared with the package or its tests. Separately, the optimality conditions are checked on the returned weights themselves: sum, bounds, equal contributions among the assets under the cap, no capped asset above that level.

| Input | Cases | Errors | Largest weight difference from mine | Free contributions equal within (relative) | Roots found by my scan |
|---|---|---|---|---|---|
| Preset at caps 12%, 11%, 10.5% | 3 | 0 | 3.4e-13 | 9.6e-13 | 1 each |
| Preset at 30% (cap does not bind) | 1 | 0 | 3.6e-12 | | |
| 3, 6 or 10 preset stocks plus a calm asset, daily volatility 0.2% down to 0.00001% (the lowest level is under the floor of `build_inputs` and was passed as hand-made inputs), caps 26% to 75% | 135 (132 with a binding cap) | 0 | 4.3e-12 | 6.7e-13 | 1 each |
| Synthetic, positive correlations, 3 to 50 assets, caps from 1.5 to 0.5 times the largest uncapped weight and from 1.5/N to (1 + 1e-8)/N | 480 (388 binding) | 0 | 8.3e-12 (274 solved by both) | 1.7e-11 | 1 each |
| Same, mixed-sign correlations | 480 (391 binding) | 0 | 1.5e-11 (277 solved by both) | 4.0e-10 | 1 each |
| Cap equal to the largest uncapped weight, and that plus or minus 1e-16 to 1e-7 (3, 10, 30 assets) | 66 | 0 | 3.7e-08 at the switch between the two branches | | |

- Ten preset stocks plus an asset with 0.02% daily volatility at a 30% cap: 30.00% in the calm asset and 5.22, 5.68, 9.02, 6.36, 8.44, 6.40, 7.78, 6.05, 7.00, 8.05 in the stocks. The figures of the earlier review. Before: `Risk parity could not be solved`.
- Up to 49 of 50 assets at the cap: solved; sum exact to 4e-16; nothing above the cap.
- Preset weights against the quant's four decimals (AAPL, HD, JNJ, JPM, KO, MSFT, PG, UNH, WMT, XOM), package, mine and the quant's entry all identical:
  - cap 12%: 7.5426, 8.2121, 12.0000, 9.1899, 12.0000, 9.2197, 11.3029, 8.7561, 10.1426, 11.6341
  - cap 11%: 7.9554, 8.6962, 11.0000, 9.7111, 11.0000, 9.6020, 11.0000, 9.2477, 10.7877, 11.0000
  - cap 10.5%: 8.3710, 9.1960, 10.5000, 10.2198, 10.5000, 9.9920, 10.5000, 9.7212, 10.5000, 10.5000
  - cap 30%: 7.4623, 8.1092, 12.8744, 9.0839, 12.0559, 9.1482, 11.1093, 8.6442, 10.0084, 11.5041
- The three-solution matrix of the earlier review: for caps of 58.07% and above the equal-contribution portfolio is returned (0.4068, 0.0126, 0.5806), as the quant says; at 57%, 58%, 58.05% and 58.06% the code and my scan agree on the single capped answer.

**Trying to break `bounded_minimum`.** Called directly, 20,000 runs: 4,000 matrices (2 to 30 assets; positive or mixed-sign; one in four nearly singular with a pair correlated at plus or minus (1 - 1e-4 to 1e-12); one in four with volatilities four orders of magnitude apart; level over eight orders of magnitude; cap from 0.001 to 3 or none), each from five starts (all at 1e-12, all at the cap or at 1e6, random over twelve orders of magnitude, a random half exactly at the cap, the standard start).
- Wrong answers: 0. Every returned vector meets the fixed-level conditions within 2.7e-09.
- Errors: 41, all on 9 of the nearly singular matrices (condition number 1e10 to 1e13 on the four I examined, each with a pair correlated at about -1). The previous Newton and my own solver fail on those four as well.
- Iterations: median 18, 99th percentile 50, largest 63 of the 500 allowed. No cycling seen.
- The whole method on 1,800 hard inputs (3 to 40 assets, near-singular pairs, volatilities far apart, caps at 0.95 and 0.6 of the largest uncapped weight and 1.03/N): 1,797 valid, 3 errors (one matrix with condition number 8e12), 0 wrong.

**Limits.** `NEWTON_MAX_ITERATIONS` at 1, 2, 3, 5, 8; `MAX_HALVINGS` at 0, 1, 2, 4; `MAX_BRACKET_STEPS` at 0, 1, 2, on 24 inputs each: every outcome is either `OptimizationError` with the plain message or weights that meet the optimality conditions (worst deviation 1.6e-10). Never weights after a limit, and no other exception. By reading: the two `break`s and the exhausted loops all end in the one `raise`; `brentq` gets a bracket with a sign change by construction; an error inside the root search propagates as `OptimizationError`.

**Runtime.** Binding cap, median (largest) of 12 inputs, whole `RiskParity().weights` call: 10 assets 4.6 to 5.9 (7.8) ms; 30 assets 4.3 to 6.2 (8.5) ms; 50 assets 5.3 to 6.6 (10.3) ms. The claim holds; finding N5 of the previous review is obsolete. On this machine one `numpy.linalg.solve` jumps from 0.06 ms at 80 assets to 40 ms at 100 (a threading effect of the linear algebra library, the same for any solver), so 100 assets take about 0.5 s; only relevant if the app allows that many.

## 2. Preset at a 30% cap, recomputed

Snapshot 2021-11-29 to 2026-11-27, 1255 prices, risk-free rate 4%, sample covariance. Mine: plain numpy estimators; minimum variance and maximum Sharpe with cvxpy and Clarabel; risk parity by my coordinate solver; inverse volatility in closed form. Unchanged in every digit from the two earlier reviews.

| Method | Return (quant / mine) | Volatility | Sharpe | Effective N | Largest weight | Top 3 | Largest weight difference |
|---|---|---|---|---|---|---|---|
| equal_weight | 14.76% / 14.7606% | 13.29% / 13.2869% | 0.810 / 0.8099 | 10.00 / 10.000 | 10.00% / 10.000% | 30.00% / 30.000% | 0 |
| min_variance | 16.22% / 16.2159% | 12.22% / 12.2227% | 0.999 / 0.9994 | 6.55 / 6.552 | 22.54% / 22.540% | 56.43% / 56.430% | 6.2e-08 |
| max_sharpe | 21.77% / 21.7697% | 14.05% / 14.0477% | 1.265 / 1.2650 | 4.76 / 4.764 | 30.00% / 30.000% | 70.14% / 70.137% | 5.2e-08 |
| risk_parity | 15.11% / 15.1062% | 12.84% / 12.8371% | 0.865 / 0.8652 | 9.71 / 9.714 | 12.87% / 12.874% | 36.43% / 36.435% | 3.6e-12 |
| inverse_volatility | 14.87% / 14.8720% | 12.91% / 12.9067% | 0.842 / 0.8424 | 9.57 / 9.568 | 13.73% / 13.732% | 38.93% / 38.934% | 0 |

Weights to two decimals, exact zeros (AAPL and HD in minimum variance; HD, PG, UNH in maximum Sharpe), risk contributions of 10.00% each and VaR and CVaR (1.263/1.841, 1.132/1.641, 1.322/1.903, 1.197/1.763, 1.194/1.758) are the same as before. PyPortfolioOpt on the 24 settings, recomputed: 5.6e-07, 5.2e-07, 2.1e-10, 3.3e-09. Unchanged.

## 3. N2: the docstring, sentence by sentence

`src/optimizer/methods/risk_parity.py:1-20`. Every sentence is true.
- "For a given lambda this problem is convex and has one solution": strictly convex on the box; a minimum exists with a cap, and without one for a positive-definite covariance.
- "every asset under the cap has the same risk contribution ... an asset held at the cap has less": from the optimality conditions (strictly, "no more").
- "Without the cap ... exists and is unique for any positive-definite covariance. If that portfolio respects the cap, it is what is returned": true, and checked on the three-solution matrix.
- "With a binding cap and no negative covariance, the sum of the weights grows with lambda": the proof is in the previous section of this file.
- "With a binding cap and negative covariances ... uniqueness is not proven ... no input with several such answers under a binding cap is known": still the state of knowledge; nothing in today's 1,900 inputs contradicts it.
One sentence elsewhere says more than is shown, see S4.

## 4. N3: `portfolio_result` validates every result

- 40,000 hostile calls (NaN, plus or minus infinity, 1e308, denormals and zeros placed in the covariance, the returns, the risk-free rate, the weights or the cap; a zero covariance): 28,978 refused with `OptimizationError`, 11,022 results built, none with a non-finite number or a volatility below the floor, no other exception. NaN or inf cannot reach a result.
- **One constant for assets and portfolios: sensible.** Both are annualized volatilities, and an asset is a portfolio with one weight. 1e-5 is 0.001% a year.
- **Can a legitimate input be refused? I found none.** A Treasury-bill fund moves 0.2% to 0.3% a year, more than 200 times the floor. Two assets of 20% volatility hedging each other at a correlation of -0.99999, plus a third asset: minimum variance has a volatility of 0.045% and is accepted. To fall under the floor that pair needs a correlation beyond about -0.999999995, and by then the Sharpe ratio is in the hundreds or thousands anyway. A constant price (a money-market fund quoted at 1.00) is still refused by `build_inputs`, which is right.
- **What the floor does not do:** see S3.

## 5. `short_period_note`

Returns exactly `Short period: results are less reliable.` under 240 daily returns, else `None` (text and both sides of the threshold checked; an empty frame gives the note).

Every calendar day of the last nine years of the snapshot as the end date (3,256 dates, not only trading days):

| Selection | Daily returns | Note shown |
|---|---|---|
| One year back (calendar year, 365 days, 364 days or 52 weeks) | 248 to 254 | never |
| 360 days | 245 to 251 | never |
| 350 days | 238 to 243 | on 15.6% of the end dates |
| 345 days | 234 to 240 | on 98.2% |
| Eleven months | 227 to 234 | always |

So the claim holds for stocks: never on a year, always on eleven months or less; the switch is between 345 and 350 days. (The comment in `estimators.py:12` says 249 to 254; the minimum is 248 when the end date falls on a holiday. No effect.) It does not hold for other calendars, see S1.

## 6. Tests

**Independence.** The references in the tests do not use the new solver: `capped_by_coordinate_descent` and `equal_contribution_by_coordinate_descent` are coordinate methods, `assert_capped_risk_parity` checks the conditions on the weights, the calm-asset test pins the figures of the earlier review to 0.06 points and then checks the conditions. `test_risk_parity_survives_a_far_start...` calls `bounded_minimum` directly and checks the fixed-level conditions. The limits are tested through the two constants.

**Mutations**, 44 in a copy outside the repo: 30 caught, 14 not.

Caught: no halving (full step only); cap ignored in the Newton step; capped assets always moving, or never moving back; level target 0.9 or 1.001; bracket walked the wrong way; bracket start inverted; root tolerance 1e-4; Newton tolerance 1e-3; capped problem never solved; weights returned after non-convergence; the sum check, the cap check, the whole weights check and the volatility floor removed from `portfolio_result`; floor "above zero" only; threshold 239, 241, 235, 249; `<=`; note text; counting columns; floor 1e-6, 1e-4, 2e-5, 0.9e-5; asset floor on the daily figure; asset floor not applied.

Not caught:
1. Any trial accepted in the halving loop (no decrease test). The suite never needs the decrease test; my 20,000 runs do: without it 61 errors instead of 41, 26 of them on matrices that are not near-singular (none with the test in place).
2. The decrease test without its sufficient-decrease term.
3. The final solve at the root skipped (`brentq` usually ends on it).
4. The capped result not passed through `cap_and_renormalize` (carried over).
5. The bracket loop running out returns weights instead of raising (no test sets `MAX_BRACKET_STEPS`).
6. `w.min() >= -VALIDITY_TOLERANCE` removed: the "negative" case (1.2, -0.2) also breaks the cap.
7. Finite expected return removed. 8. Finite Sharpe removed. 9. Finite risk contributions removed. 10. The whole last check removed. No test gives `portfolio_result` a NaN or infinite risk-free rate or return.
11. `VALIDITY_TOLERANCE` at 1e-3.
12 to 14, equivalent, not gaps: the warm start dropped (same answers, slower); `np.isfinite(w).all()` removed (a NaN or infinite weight already fails the sum check, so the condition is redundant); the cap not limited to 1 (the sum and the lower bound already imply it).

## Findings

All low. Owner: quant unless stated.

**S1. The short-period rule counts returns, not time.** `src/optimizer/estimators.py:12-15` and `:82-84`. Fix or decide before the owner's gate; the orchestrator decides with the app-builder, since the app knows the dates.
The owner's rule is "when the period is under one year". 240 returns is a year only on the stock calendar. An asset that trades every day (crypto in dollars is accepted in v1) has 245 returns in eight months and 335 in eleven: a crypto-only selection of eight to eleven months shows no note. The other way round, a one-year stock selection that loses dates in the data layer (up to 5% may be removed) has 236 to 241 returns and can show the note on a full year. Simplest rule that matches the owner's words on every calendar: compare the first and last date of the prices (under about 360 days). Mixed stock and crypto selections follow the stock calendar and are fine.

**S2. Risk parity without a cap now gives up earlier on a near-perfect hedge.** `src/optimizer/methods/risk_parity.py:77-86`. Can wait.
Two assets, volatilities 20% and 30%, correlation -(1 - eps); the answer is 60/40 whatever the correlation. New code: solved down to eps 3e-6; between 1e-6 and 1e-7 (condition number 2e6 to 2e7) it fails or succeeds depending on the last bit of the input; from 1e-8 it always fails. The previous damped Newton: solved to 1e-8. With real returns (AAPL, a noisy inverse of AAPL, JPM): the new code fails at a correlation of -0.9999995 and from -0.999999995 on, the old one from -0.99999999995. Under a binding cap it is the reverse: the new code solves all of these, the old one failed from eps 1e-5. The outcome is the plain message after 0.3 s, never weights. No listed pair is that close (an inverse fund against its index is around -0.99 to -0.999, far inside what works), so this is a note for the methodology's limits, not a defect to chase. Cause, by replay: near the flat valley the decrease in the objective falls under the `rounding` allowance, steps of size 2^-38 are accepted and the iteration stalls until the 500 limit.

**S3. `portfolio_result` in Part 5.** `src/optimizer/metrics.py:66-105`. For the quant before `frontier.py` is written.
- It takes 0.35 ms a call: 5,000 random portfolios cost 1.8 s through it against 3 ms computed in one numpy expression. Use it for the named portfolios (methods, target risk), not for the cloud or the frontier line.
- It refuses anything that is not fully invested within the cap. Of 5,000 Dirichlet portfolios on the preset, 11 break the 30% cap and are refused; a point on the capital market line (part in cash) is refused; a frontier drawn without the cap would be refused. All with "This method returned weights that do not add up to 100% within the allowed limits, so they are not shown.", which is the wrong sentence for something that is not a method. Generate the cloud inside the cap, and do not send capital-market-line points through it.
- The docstring ends "never holds NaN, inf or an absurd Sharpe" (`:75`). The first two are true. The third is not: at a volatility of 0.00101% with a return half a point over the risk-free rate the Sharpe ratio is 495; minimum variance on a stock and its hedge at correlation -(1 - 1e-8) is returned with volatility 0.0014% and Sharpe 707. Inputs no real ticker gives; drop the three words or say "no division by a volatility of zero".

**S4. "Which is what makes the iteration converge from any start".** `src/optimizer/methods/risk_parity.py:54-55`. Wording.
Not proven, and S2 shows a start it does not converge from. The textbook guarantee for projected Newton needs a small band around the bounds when choosing which assets move; this version uses the exact bound. Evidence instead of proof: 0 failures in 20,000 runs outside near-singular matrices. Say "in practice" or cite the evidence. The module docstring is right (section 3).

**S5. Test gaps.** Section 6, items 1 to 11. The ones worth a test: an input where the decrease test is needed (1, 2), the bracket limit (5), a negative weight under the cap (6), a NaN risk-free rate straight into `portfolio_result` (7 to 10).

**S6. Readability of `risk_parity.py`: good, three small things. No change requested.**
177 lines, one solver instead of two and no tolerance ladder; it reads top to bottom and is shorter in logic than before. What I would touch if the file is opened again: `left_over` changes `w` through `nonlocal` and line 130 calls it once more only for that side effect (clearer: take the level from `brentq`, then one explicit `bounded_minimum`); the two numbers of the line search (1e-4 and 1e-12) are inline while the other limits are named; `note` solves the uncapped problem a second time (2 ms). The `try` around the linear solve and the finiteness check still earn their place.

## `docs/CONTRACTS.md`: what the orchestrator must update for this change set

- Add `portfolio_result(key, weights, inputs, note=None) -> PortfolioResult`: it is the function Part 5 builds on and it is not in the contract. Say: weights matched by label (`ValueError` if the assets differ); `OptimizationError` if the weights are not fully invested within 0 and the cap or a metric is undefined; a `PortfolioResult` never holds NaN or inf.
- Add `short_period_note(returns) -> str | None` (or the dates-based form if S1 changes it) and its exact text.
- `InputError` comment (line 74-75): "an asset with zero volatility" is now "an asset with annualized volatility below `MIN_VOLATILITY` = 1e-5".
- Nothing to remove: `is_valid` and `MIN_DAILY_VOLATILITY` were never in the contract. The `solver.py` line is still right; `risk_parity.py` no longer calls scipy `minimize` (it uses `brentq` only).

## Hard lines

No `streamlit` import under `src/optimizer/`. `git ls-files context`: 0 files; `context/` is ignored. No six-word sequence shared between the changed files and the local-only material. No emails, private paths, secrets or em dashes in the changed files. No typed result: the calm-asset test pins weights that both reviews computed, to 0.06 points, and then checks the conditions.

## What is verified, and what is not

- **Verified by my own computation:** everything in sections 1, 2, 4 and 5; the mutations; the offline run.
- **Read only:** the wording of the two messages; the formula string (unchanged).
- **Not verified:** convergence of the iteration in general (evidence, no proof); uniqueness under a binding cap with negative covariances (as before); a real Treasury-bill or inverse fund from Yahoo (built from the snapshot to stay offline); timings on the deployment machine; anything in Part 5.

| When | Item | Owner |
|---|---|---|
| Before Part 5 builds on it | Nothing blocking. Read S3 before writing `frontier.py` | quant |
| Before the owner's gate | S1 short-period rule by dates or by returns | orchestrator decides; quant or app-builder |
| Can wait | S2, S4, S5, S6; contract update | quant; orchestrator |
