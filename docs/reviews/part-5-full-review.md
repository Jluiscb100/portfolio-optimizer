# Review · Part 5, full: frontier, cloud, capital market line, target risk, the sentence, methodology

Date: 2026-11-30. Level: full review. Branch `wip/parts-5-6`, started at `8530488` and finished at `53dcf53` (the sentence's wording changed twice in between, and one line of the methodology with it; the sentence was judged on `53dcf53`; nothing else in scope changed after `8530488`). Base: `main` at `78cc898`.

Scope: `src/optimizer/frontier.py`, `src/optimizer/narrative.py`, the changes in `estimators.py`, `constraints.py` and `methods/solver.py`, their tests, and `docs/methodology.md`. Out of scope: `app/**`, `src/optimizer/data.py` (read only, to check the methodology against it), `tests/test_app_smoke.py`, `tests/test_note_presentation.py`, `tests/test_data.py`.

Method: every result below was recomputed with code written for this review, outside the repo. The reference solver is cvxpy with Clarabel (the package uses SciPy SLSQP); estimators were rewritten in plain numpy. Sections are written as each check finishes; the verdict and the findings list are at the end.

## A. Unchanged numbers

Preset from the saved prices, 2021-11-29 to 2026-11-27 (1,255 prices), risk-free rate 4.00%, cap 30%, sample covariance. My estimators against `build_inputs`: 0 on the average returns, 1.4e-17 on the covariance.

| Method | Reviewed figure (return / volatility) | Package now | Mine (independent) |
|---|---|---|---|
| Equal weight | 14.7606% / 13.2869% | 14.7606% / 13.2869% | 14.760639% / 13.286902% |
| Minimum variance | 16.2159% / 12.2227% | 16.2159% / 12.2227% | 16.215877% / 12.222737% |
| Maximum Sharpe | 21.7697% / 14.0477% | 21.7697% / 14.0477% | 21.769746% / 14.047695% |
| Risk parity | 15.1062% / 12.8371% | 15.1062% / 12.8371% | 15.106233% / 12.837097% |
| Inverse volatility | 14.8720% / 12.9067% | 14.8720% / 12.9067% | 14.872010% / 12.906712% |

- `solver.py` and the lazy import changed no result: the five methods' weights computed with the source of `78cc898` and with the branch are **bit-for-bit identical** in 1,374 arrays (the preset stocks at 4 end dates, 1, 3 and 5 years, 5 caps, both covariance estimators, and 150 random inputs of 2 to 24 assets). 312 of those arrays are Ledoit-Wolf results: 0 differ.
- Ledoit-Wolf covariance against scikit-learn called directly: difference 0.
- scikit-learn is absent from `sys.modules` after importing `optimizer.estimators` and `optimizer.metrics`, after `run_all` on the sample path, and after importing `optimizer.frontier` and `optimizer.narrative`; it appears only when the Ledoit-Wolf option is used. Streamlit and yfinance are absent too.

Confirmed.

## I. Annualisation: the reviewer's numbers

Real Yahoo data downloaded for this review (BTC-USD, ETH-USD, AAPL, MSFT, adjusted closes). Crypto-only uses every calendar day (366 daily returns in the one-year window, 1,096 in the three-year one); mixed uses the stock trading days (251 and 753 returns). Average return / volatility, annualised.

One year, 2025-11-26 to 2026-11-27:

| | Quant: crypto-only x252 | Mine | Quant: crypto-only x365 | Mine | Quant: mixed with AAPL, MSFT x252 | Mine |
|---|---|---|---|---|---|---|
| BTC-USD | -21.7% / 36.8% | -21.67% / 36.82% | -31.4% / 44.3% | -31.39% / 44.32% | -32.0% / 43.6% | -31.98% / 43.61% |
| ETH-USD | -28.7% / 50.4% | -28.71% / 50.36% | -41.6% / 60.6% | -41.59% / 60.60% | -42.2% / 60.2% | -42.24% / 60.19% |

**They match: all twelve figures agree at the precision the quant reported (0.1 point). No difference.** The package's own cleaning and `build_inputs` give the same crypto-only and mixed figures as my numpy code.

Three years, 2023-11-27 to 2026-11-27 (mine only):

| | Crypto-only x252 (today) | Crypto-only x365 | Mixed x252 |
|---|---|---|---|
| BTC-USD | 18.53% / 39.14% | 26.84% / 47.11% | 27.12% / 47.62% |
| ETH-USD | 10.77% / 55.71% | 15.59% / 67.05% | 15.13% / 66.34% |

Size of the effect: with 252, a crypto-only selection's volatility is understated by 16.9% of its value (a factor of 1.2035, the square root of 365/252) and its average return by 31%, whatever the window. With 365 the crypto-only figures land within 0.3 to 0.7 points of what the same coin shows inside a mixed selection, so the two views of one asset stop contradicting each other (today BTC reads 36.8% volatility alone and 43.6% next to two stocks).

**Conclusion for the owner:** the effect is large and systematic (crypto-only volatility is shown about one sixth too low and returns about a third too small in size), 365 for crypto-only selections removes it and makes crypto-only and mixed figures agree within a point, and my numbers match the quant's, so the condition for going ahead is met.

The review of the proposed shape and of every place 252 enters is in section I2 below.

## I2. Annualisation: the proposed shape, and every place 252 enters

The shape I was given to review: `Inputs.periods_per_year: int = 252`, one function `annualization_factor(asset_types)`, `build_inputs(..., asset_types=None)`, estimators taking `periods_per_year`. Note for the orchestrator: this proposal is not written in `docs/STATUS.md` (no entry contains it), so I reviewed it as worded in my brief and could not check the quant's own list of places; the list below is mine, from a search of the whole repo.

Every place the factor enters today:

| Place | What |
|---|---|
| `src/optimizer/estimators.py:8` | `TRADING_DAYS = 252`, the only definition |
| `estimators.py:38` | `expected_returns` |
| `estimators.py:43` | `sample_covariance` |
| `estimators.py:55` | `ledoit_wolf_covariance` |
| `estimators.py:77` | `check_returns`: the zero-volatility floor is an annualised volatility |
| `estimators.py:119-120` | `asset_statistics` (mean and standard deviation for the Data tab). It takes `returns`, not `Inputs`, so it is the one function a caller could annualise differently from the inputs |
| `app/components/sidebar.py:209` | on-screen caption with "252 trading days" typed in the text |
| `docs/methodology.md:143-157` | two formulas and the paragraph "Annualizing with 252", which says the same 252 is used for assets that trade every day |
| `docs/PLAN.md:72` and `:78`, `docs/CONTRACTS.md` (`Inputs`, `build_inputs`) | spec and contract |
| `tests/test_methods.py:609-610`, `tests/test_metrics.py:72-76, 95, 136, 147, 394` | tests that rebuild the inputs by hand with 252 |

Nowhere else: `metrics.py`, `frontier.py`, `narrative.py` and the methods only read `Inputs`; VaR and CVaR are one-day figures with no factor; the short-period rule counts calendar days; the PyPortfolioOpt cross-check is fed the package's own inputs. `scripts/refresh_snapshot.py:15` uses 365.25 for a date window, unrelated.

Is it the simplest shape that makes a different annualisation impossible? Close, with four things to settle in the implementation:

1. **An empty type map must not mean crypto.** `all(t == "cryptocurrency" for t in {}.values())` is `True` in Python. `PriceData.asset_types` is `{}` for the empty result, so the rule needs an explicit "and at least one asset".
2. **The default hides a forgotten argument.** With `asset_types=None` meaning 252, a caller that forgets to pass the types for a crypto-only selection gets today's figures and no error. The app builds the inputs in two places (`app/cache.py:61` and `:84`); both must pass the types, and the types must be part of the cache key. One helper in the app that builds the inputs, used by both, plus one test that a crypto-only selection reaches 365 through the app's path, closes it.
3. **`asset_statistics` and `check_returns`** take returns, not inputs. Give the estimator functions a required `periods_per_year` argument (no default inside the module, so only `build_inputs` has one), and have the Data tab pass `inputs.periods_per_year`.
4. **Text.** The sidebar caption and the methodology paragraph state 252 as a fact; both must follow the factor (the caption from `inputs.periods_per_year`, not typed).

Unknown types count as 252 and saved data is "equity", as the owner decided; both fall out of the rule with no extra code. I see no simpler shape: a factor on `Inputs` is the only way every downstream number (methods, frontier, cloud, sentence) inherits it without being touched.

## E. `default_max_weight`

Checked against exact fractions for every N from 1 to 200: the result equals the larger of 30% and 1/N plus 5 points, limited to 100%, rounded to the nearest whole percent; it is a whole percent; `check_cap` accepts it; 0 mismatches. The owner's examples: 1 asset 100%, 2 assets 55%, 3 assets 38%, 10 assets 30%. From 4 assets up it is 30%.

One detail, not a defect: rounding is to the nearest percent, so for 3 assets the default is 38%, a third of a point under the exact 38.33%. It is still 4.7 points above 1/N, so it stays feasible with room. N of 3 is the only count where rounding goes down.

## G. `short_period_note`

Every calendar day from 2018-01-01 to 2026-11-27 as the end date (3,253 dates), returns starting on the second price date, on the stock calendar of the saved prices and on an every-day calendar. Days from first to last return (lowest to highest) and how often the note shows:

| Selection | Stock calendar | Note | Daily calendar | Note |
|---|---|---|---|---|
| One calendar year | 359 to 365 | never | 364 to 365 | never |
| 365 days | 359 to 364 | never | 364 | never |
| 360 days | 353 to 359 | never | 359 | never |
| 355 days | 350 to 354 | never | 354 | never |
| 350 days | 344 to 349 | always | 349 | always |
| Eleven months | 330 to 336 | always | 333 to 336 | always |
| Six months | 177 to 183 | always | 180 to 183 | always |

A year never shows the note and eleven months always does, on both calendars. Mixed selections are now aligned to stock trading days, so they follow the stock column: same behaviour. An empty frame and a single row give the note. Confirmed.

## F. The sentence (`one_sentence_answer`, judged at `53dcf53`)

### Logic: 503,440 sentences, 0 false

Run twice: at `ff8a46b`, and again in full at `53dcf53` after the openers for failed methods changed. The counts below are the same in both runs.

511 inputs (the preset stocks in 60 windows of 1, 2 and 5 years; subsets of 1, 2, 3, 4, 6 and 10 stocks; caps of 100%, the default, 30% and exactly 1/N; risk-free rates of 0, 4.153%, 12% and 30%; random inputs of 1 to 20 assets). For each: every selection (31) crossed with every set of failed methods (each solved method removed from the results, alone and in combination, up to 32 sets), keys passed in reverse order. The facts were recomputed in my script from the results; nothing was taken from the package's own grouping or ranking.

| Check | Result |
|---|---|
| Raised, or not one sentence, or `nan`, a brace, a double space, "-0.0%", an em dash | 0 |
| A method named that is not selected | 0 |
| A method without a result named anywhere except in "has / have no result" | 0 |
| A percentage that is not the return or volatility of a method in scope, the rate, 1/N or 100%, correctly rounded | 0 |
| "the N methods you selected" with N not the selection; "the 5 methods, of which M could be computed" outside an all-five selection; "... of which M could be computed" with M not the solved count; a count of 1 ("1 methods", "of which 1 could") | 0 |
| The method (or shared portfolio) named for the best trade-off is not the one with the highest Sharpe among the methods in scope with a result | 0 of 115,976 comparisons |
| The one named steadiest is not the lowest volatility | 0 |
| The return and both volatilities printed are not those of the named portfolios | 0 |
| The named best does not show the highest Sharpe at the table's two decimals, or the named steadiest the lowest volatility at one decimal | 0 |
| "No mix of these assets within the limits averaged more than cash" when my own highest feasible return (a linear program) is above the rate, or the reverse | 0 of 536 |
| "none of them averaged more than cash" when one in scope did | 0 |
| "land on the same portfolio" when the weights differ by more than 1e-6, or a comparison between methods with the same weights | 0 of 63,644 |
| "because the cap sets the weights" against my own uncapped portfolios (minimum variance and maximum Sharpe by quadratic programs, the others in closed form): said when they would not differ, or not said when they would | 0 (said 61,520 times, not said 2,124) |
| Single asset: "every method holds" with a method missing; "below cash" when the return was not below the rate | 0 |
| Hindsight ("With hindsight" or "Looking back") stated other than exactly once in a comparison | 0; never twice in any form |
| `selected=None` differs from all five keys | 0 |

The earlier concern (N3, the wording ignored the risk-free rate) is resolved: in 168 of the sentences return divided by volatility would have named a different method, and the sentence names the one with the highest (return minus rate) divided by volatility, the same number the table's Sharpe row shows and highlights.

The sentence and the table never disagreed on a number: `format_percent` and the table's one-decimal format gave the same text for every return and volatility printed in the 115,976 comparisons. They can differ only on an exact half (0.0825 prints "8.3%" in the sentence and "8.2%" in the table), which computed values do not hit; the rate at 4.25% reads "4.3%" in the sentence and is not in the table.

The quant's example sentences (the preset, three selected, one selected, a failure inside a selection, the shared portfolio of JPM, KO, PG, XOM over 2020-05-27 to 2021-05-26 at a 30% cap, the single asset below cash) all appear among my generated forms with the structure reported, in the new wording.

Edges: an empty list or tuple gives "No method is selected."; `["sharpe"]` raises `ValueError: Unknown method key: sharpe.`; a set, a tuple, any order and repeated keys work. `cap_sets_the_weights` costs at most 52 ms at 50 assets (cap of exactly 1/N, all five methods rerun without the cap, real stocks), 26 ms at 30, 8 ms at 10; it runs only when methods coincide.

### What a reader sees (not errors; for the owner)

- **Ties on screen.** In 6,644 of the 115,976 comparisons (5.7%) another portfolio shows the same Sharpe at two decimals as the one the sentence says "earned the most", and in 5,036 (4.3%) the two portfolios in the sentence print the same volatility ("... of about 14.7%, while X was the steadiest mix, with swings of about 14.7%"). The table highlights both cells in those rows, and the method the sentence names is always one of them, so nothing contradicts; it only reads oddly.
- **Sharpe of 0.00.** In 63 sentences the best method "earned the most above cash" while its Sharpe shows as 0.00. True, and rare.

### Wording, every form read (60 distinct forms)

Plain, past tense, no em dash, no "should", "best choice", "buy", "recommend" or anything about the future. Hindsight is stated exactly once in every comparison. No pronoun follows two method names: the shared-portfolio forms say "that portfolio"; "it" survives only in "only X could be computed: it averaged" (one name) and "the risk it took" (the subject is one method or "that portfolio"). Four remarks, all low:

1. **W1. "none of them" for two methods.** "Looking back at the 2 methods you selected, Risk parity was the steadiest mix, ..., and none of them averaged more than cash." The same with "the 3 methods you selected, of which 2 could be computed". For two it should read "neither of them" (`NONE_ABOVE_CASH`, `src/optimizer/narrative.py:53-57`).
2. **W2. "With hindsight" in front of the shared-portfolio clause.** "With hindsight, Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap sets the weights; that portfolio earned ..." The opener attaches to "land on the same portfolio", which is not a matter of hindsight; it belongs with "that portfolio earned". Acceptable English, slightly off (`SHARED_PORTFOLIO_IS_BOTH`, `src/optimizer/narrative.py:43-47`).
3. **W3. Length.** The main sentence is 36 words; a selection 42; a selection with a failure 48; all five with a failure 46. The longest the templates can produce is **58 words** (59 before the last change): "Looking back at the 4 methods you selected, of which 3 could be computed, Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap sets the weights; that portfolio earned the most above cash for the risk it took and was the steadiest mix, averaging 39.0% a year with swings (volatility) of about 13.9%." It needs a selection, a failure inside it and a shared portfolio at once. Readable with effort, not unreadable. The new openers ("Looking back at the 3 methods you selected, of which 2 could be computed, ..." and "Looking back at the 5 methods, of which 4 could be computed, ...") read better than the ones they replace: both counts are computed, the count that could be computed is never 1 in these forms (a single computed method has its own sentence), and hindsight is still stated once.
4. **W4. The same-portfolio and single-asset forms carry no hindsight marker and mix tenses** ("All 5 methods land on the same portfolio here ...: 33.3% in each of the 3 assets, averaging 22.3% a year"). They compare nothing, so nothing is claimed with hindsight, and the label above the sentence anchors them in the period. No change needed; noted because a compliance reader looks for the past tense.

As a compliance reader: "earned" is said of a portfolio nobody held. "With hindsight" and "Looking back" carry that, together with the line under the sentence. I do not read any form as advice or as a forecast.

### One mismatch between code and document

**N6 (low). "Same portfolio" is looser than stated.** `same_mix` and `cap_sets_the_weights` use `np.allclose(..., atol=1e-6)`, which also applies numpy's default relative tolerance of 1e-5: two weights of 40% count as equal up to 0.0005% apart, and a 100% weight up to 0.0011%. `docs/methodology.md:280` says "to within 0.0001%". No visible effect (the numbers of such portfolios agree to five digits). Fix either side: `rtol=0` in the code, or the figure in the document.

## B. Efficient frontier

904 frontiers, each compared with my own quadratic programs (cvxpy, Clarabel): 652 on real prices (the preset at caps of 150%, 100%, 50%, 30%, 20%, 15%, 12%, 11% and exactly 10%; 20 end dates with one-year and two-year windows at six caps; subsets of 6 and 4 stocks; three-year and ten-year windows with Ledoit-Wolf; 15 pairs of two assets at four caps, one of them exactly 50%; caps of exactly 1/N for 3, 4, 5 and 8 stocks) and 252 random inputs of 2 to 50 assets (positive correlations, mixed signs, and near-singular matrices).

| Check | Real, sample (574) | Real, Ledoit-Wolf (18) | Real, two assets (60) | Random, positive (84) | Random, mixed sign (84) | Random, near-singular (84) |
|---|---|---|---|---|---|---|
| Weights off the constraints (sum, zero, cap) | 4e-16 | 3e-16 | 1e-16 | 7e-16 | 7e-16 | 7e-16 |
| Printed volatility, return, Sharpe against the weights | 1e-15 | 4e-16 | 2e-16 | 9e-16 | 4e-15 | 9e-13 |
| First point against my minimum variance (volatility) | 2e-13 | 1e-13 | 3e-14 | 4e-13 | 3e-10 | 4.8e-05 |
| Last point against the highest feasible return (linear program) | 1e-16 | 6e-17 | 6e-17 | 6e-17 | 6e-17 | 8e-17 |
| A point's volatility above the lowest possible for its return | 2.6e-11 | 1.5e-11 | 6e-15 | 2.6e-07 | 2.6e-08 | 2.2e-04 |
| Frontiers where volatility or return ever falls along the line | 0 | 0 | 0 | 0 | 0 | 28 |
| Maximum Sharpe: distance of its weights from a row of the line | 2e-16 | 0 | 6e-17 | 0 | 0 | 4.8e-04 |
| A method left of the true frontier (volatility) | 2e-13 | 7e-14 | 2e-14 | 3e-13 | 2e-12 | 5e-11 |
| `methods` not identical to the `RunResult` (keys, order, three numbers, exact equality) | 0 | 0 | 0 | 0 | 0 | 0 |
| Drawn line right of the true curve, share of the line's width (checked at three places in every segment) | 0.34% | 0.12% | 0.06% | 0.27% | 0.19% | 1.71% |
| Drawn line left of the true curve | never | never | never | never | never | never |
| Largest single segment, share of the width | 11.7% | 10.9% | 9.7% | 16.8% | 14.0% | 46.0% |
| Rows (median, largest); one-point lines | 35, 67; 16 | 39, 45; 1 | 27, 31; 20 | 35, 57; 1 | 35, 57; 2 | 33, 59; 5 |
| Interior points the solver could not find (dropped) | 0 | 0 | 0 | 0 | 0 | 0 |
| A second run that differs in any bit | 0 | 0 | 0 | 0 | 0 | 0 |

**The guarantee holds on every real input and on every well-conditioned random one.** Worst over the 652 real frontiers: 0.335% of the line's width (median 0.06%, 99th percentile 0.26%); the quant reports 0.32% over 955 windows and the stated bound is 0.5%. The earlier failing example (preset stocks, 2024-09-10 to 2025-09-12, cap 20%): 43 points, largest segment 6.7% of the width (it was 55%), furthest from the true curve 0.16% of the width, Maximum Sharpe exactly a row of the line. All four figures equal the quant's. Every one-point line is a case where only one portfolio exists (cap of exactly 1/N).

The reasoning behind the guarantee is sound: the lowest volatility for a return is a convex function of the return, so a chord's distance from the curve is concave along the segment and its largest value is at most twice its value in the middle; the code accepts a segment at half the tolerance in the middle.

**Where it does not hold: near-singular inputs (synthetic only).** Volatilities three orders of magnitude apart with pairs correlated almost perfectly, condition number around 1e8: the cheapest portfolios have a volatility of about 0.005%, the solver stops up to 0.01 points of volatility above the true minimum, the line is not monotone in 28 of 84 and the drawn line is up to 1.7% of the width off. Input: 20 assets, `numpy.random.default_rng(220)`, my generator's "ill" flavour, no cap: at a return of 18.30% the package's point has volatility 0.0077%, the true minimum is 0.0044% (Clarabel, confirmed by a second solve with SLSQP at 1e-15). This is the limit recorded in the Part 4 review for the solver on near-singular matrices (F5 of the earlier Part 5 report); no listed assets are that close to a perfect hedge. No action.

Other points of the brief:

- **Two assets:** 60 frontiers, all exact; the cap of exactly 50% gives one point.
- **Determinism:** two runs give identical frames in all 904.
- **Timing** (real stocks from Yahoo, 12 selections per size, windows of 1, 2 and 5 years, four caps, the machine busy with other jobs): 10 stocks median 64 ms (largest 99 ms); 30 stocks 179 ms (303 ms); 50 stocks 590 ms (929 ms). Random mixed-sign inputs at 50 assets reach 1 to 1.2 s. In line with the quant's figures. The app must cache it.
- **`n_points` below 2** raises `ValueError` (F3 answered).

### Findings

**B1 (low, before Part 7). A dropped point is silent and can distort the line.** `src/optimizer/frontier.py:114-118` and `:171-174`. No drop occurred in 904 frontiers (and none in the earlier review's 49,000 points), so this is about what happens if one does. Forcing the solver to fail for a band of returns on the preset (cap 30%): a band of 45% to 55% of the range leaves the line 1.2% of its width off the true curve, 30% to 70% leaves 4.4%, the top fifth leaves 12%; on the hard example the top fifth leaves 19.6%. The caller is told nothing in any of these: the line simply has fewer rows. The Maximum Sharpe marker stays on the line in every case (it is inserted without solving). Suggested: return the number of segments left unchecked (or raise when one is), so the chart can say the line is approximate. Owner: quant.

**B2 (low). Equal highest returns: 200 rows and a line that turns back.** `src/optimizer/frontier.py:153`. The last point is the greedy highest-return portfolio, which is not the lowest-volatility one when two assets tie for the highest return (F2 of the earlier report, not answered). With the refinement it now has a second effect: the end point is off the convex curve, so the splitting never settles and runs to `FRONTIER_MAX_POINTS`. Input: returns 5%, 10%, 10%, variances 0.01, 0.04, 0.09, no correlation, no cap: 200 rows, last point at volatility 20.0% where 16.6% is possible, volatility not monotone. Real assets do not have identical average returns, so I expect it never; one call to `min_volatility_weights` at the top return closes it. Owner: quant.

**B3 (low, document). "A typical line has 30 to 60 points."** `docs/methodology.md:231`. On the 652 real frontiers the count runs from 21 to 67 with a median of 35; a quarter of the lines have fewer than 30 points. "20 to 60" is what the code does. Owner: quant.

## H. `docs/methodology.md`

Read as the owner's public document, at `53dcf53`, against the code of the same commit, including `src/optimizer/data.py` (read only).

### What is right

- **Structure, as the owner asked:** five method sections first (what it does, the idea, when it works well and its weakness, the formula under its own sub-heading), then the cap, data, period, returns and inputs, one sub-section per metric, the frontier, the cloud, the line, target risk, the sentence, tolerances, limitations, disclosures.
- **Formulas:** each method's formula is the same expression as its `formula` attribute and as the problem its code solves (equal weight; minimum variance; maximum Sharpe; risk parity as the log-barrier problem with the level chosen so the weights add up to 1; inverse volatility with the cap rule). The metric formulas match `metrics.py` and `estimators.py` line for line (divisor T minus 1 for the sample covariance; scikit-learn's divisor T for Ledoit-Wolf; VaR as minus the 5% quantile; CVaR as minus the mean of the days at or below it; risk contribution; correlation; effective N).
- **LaTeX:** all 21 display formulas, all 60 inline ones and the five `formula` attributes render in KaTeX 0.16 in strict mode with 0 errors; no unpaired dollar sign.
- **The eight disclosures** of `docs/PLAN.md` section 7 are there, word for word, and the short reminder is quoted exactly.
- **The sentences the owner asked for are there:** the cap applies to the invested portion and below the maximum-Sharpe volatility the portfolio is maximum Sharpe plus cash (line 269); "cash" means the risk-free rate, by default the Treasury bill rate (line 277); the headings "Average return", "1-day VaR (95%)" and "1-day CVaR (95%)", with "On 1 day in 20, the loss was at least this much."; Yahoo's own label as a known limitation, closed-end funds and business development companies accepted, warrants, units and exchange-traded notes not verified (lines 116-117).
- **No result typed by hand:** the document holds no portfolio figure, only rules and constants. Nothing reads as advice or as a forecast; the past tense or "over the period you chose" is used wherever a method is praised.
- **Nothing shared with the local-only material:** no seven-word sequence in common with any text file under `context/`.

### Every number, against its source

| Document says | Code | |
|---|---|---|
| Full history: first price within 7 days of the start | `data.START_TOLERANCE_DAYS = 7` | ok |
| Removed above 5% missing | `data.MAX_MISSING_FRACTION = 0.05` | ok |
| At least 60 daily returns and 2 per asset | `estimators.MIN_RETURNS = 60`, `MIN_RETURNS_PER_ASSET = 2` | ok |
| Zero volatility: below 0.001% a year | `estimators.MIN_VOLATILITY = 1e-5` | ok |
| Short period: fewer than 350 days, with the note's text | `SHORT_PERIOD_DAYS = 350`, `SHORT_PERIOD_NOTE` | ok |
| 252, no compounding, square root for volatility | `TRADING_DAYS = 252` | ok (see H3) |
| Default cap 30%, or 1/N plus 5 points, whole percent, at most 100% | `DEFAULT_CAP`, `DEFAULT_CAP_MARGIN`, `default_max_weight` | ok |
| Frontier: 11 levels first, then 0.5% of the width | `FRONTIER_POINTS = 11`, `FRONTIER_TOLERANCE = 0.005` | ok |
| "A typical line has 30 to 60 points" | measured: 21 to 67, median 35 | see B3 |
| Cloud: power 1 to 32, 5,000 portfolios, fixed seed | `CLOUD_MAX_POWER = 32`, `CLOUD_PORTFOLIOS = 5000`, `CLOUD_SEED = 0` | ok |
| Solver: 1e-12, then 1e-10, then 1e-8, 1,000 iterations | `solver.FTOLS`, `MAX_ITERATIONS` | ok |
| Frontier solves: 1e-10, then 1e-8, 200 iterations | `FRONTIER_FTOLS`, `FRONTIER_MAX_ITERATIONS` | ok |
| Accepted within 1e-8; weights under 1e-8 set to zero | `FEASIBILITY_TOLERANCE`, `ZERO_TOLERANCE` | ok |
| Frontier point within 1e-7 of its return; target risk within 1e-6 | `RETURN_TOLERANCE`, `TARGET_TOLERANCE` | ok |
| Target-risk search stops after 20 solves | `TARGET_RISK_MAX_SOLVES = 20` | incomplete, see H5 |
| Risk parity: Newton, 1e-10 | `risk_parity.NEWTON_TOLERANCE = 1e-10` | ok |
| Same portfolio: weights within 0.0001% | `SAME_WEIGHTS_TOLERANCE = 1e-6` plus numpy's relative 1e-5 | see N6 |
| Percentages in the sentence to one decimal | `format_percent` | ok |

### Out of date: the data layer changed after this text was written

These statements no longer describe what the code does. All are in the "Data" section; owner of the file: quant (facts from the data-engineer).

**H1 (medium, fix before the merge). The calendar rule is the old one.** `docs/methodology.md:104`. The text says the dates used are those on which more than half of the remaining assets have a price, and that this "keeps one asset that trades on other days, such as a cryptocurrency next to stocks, from distorting the rest". The code (`data.py:134-135`, the module docstring, and the calendar comment in `docs/CONTRACTS.md`) now takes the trading days from the stocks and ETFs only (from all assets when every one is crypto; an unknown type counts as a stock); crypto is read on those dates, so its weekend move is folded into the next trading day's return; no asset is removed because the others trade on more days. None of that is in the document, and the note the app now shows for a mixed selection ("Crypto is measured on stock trading days; weekend moves are included in the next trading day's return.") is not mentioned. Rule 3 ("no price on more than 5% of those dates") is still right once "those dates" means the stock trading days.

**H2 (medium, fix before the merge). The risk-free default is described as a live download.** `docs/methodology.md:112`: "The default is the latest yield of the 13-week US Treasury bill as published by Yahoo Finance ... If it cannot be downloaded, a saved value is used". The app now uses the saved rate, shown with its date, as the slider default for every selection (`saved_risk_free`, `app/cache.py:50-54`; owner decision in the log), refreshed by hand once a month; no download happens. Line 277 ("by default is the US Treasury bill rate described under Data") stays true once line 112 is corrected.

**H3 (medium, fix before the merge). The example is described only as a fallback.** `docs/methodology.md:110` ("If Yahoo Finance does not answer, the app uses a saved copy ...") and the opening paragraph, line 5 ("The app downloads their prices"). The ready-made example now loads from the saved prices on the first view by design, with no Yahoo call, and "Use the latest prices" fetches fresh ones (`saved_prices`; `docs/PLAN.md` section 8). The document should say that the example's first view shows saved prices with their end date, that they are refreshed monthly, and that the saved copy is also the fallback when Yahoo does not answer.

**H4 (low). "The same 252 is used for every asset, including assets that trade every day of the year."** `docs/methodology.md:157`. True of the code today. For a mixed selection the sentence now needs the calendar rule beside it (crypto is measured on stock trading days, so 252 is the right count there); for a crypto-only selection it describes the understatement measured in section I. It must be rewritten in the same change that brings in the 365 rule.

Not out of date, checked against `data.py`: which assets are accepted and why an asset in another currency is removed (lines 99); the kept-with-a-warning rule when Yahoo cannot confirm the type or the currency; full history; nothing filled in; "the app tells you which one and why". The only note the document quotes word for word is the short-period note, and it matches the code.

### Other findings in the document

**H5 (low). The target-risk limit is half stated.** `docs/methodology.md:285` gives the 20 solves; the code also stops at 2,000 evaluations of the variance (`TARGET_RISK_MAX_EVALUATIONS`), which is the limit that actually protects against the slow case. One clause.

**H6 (low). "When maximum Sharpe has no answer, holding cash never helps."** `docs/methodology.md:271`. When nothing within the cap beats the risk-free rate, cash earns more than every mix, so it would help. What the code does, and what should be said: without a maximum-Sharpe portfolio there is no mix with cash to show, so the slider covers the fully invested portfolios only, from the minimum-variance volatility. The same wording is in the docstring of `target_risk_range` (`src/optimizer/frontier.py:376-377`).

**H7 (low, before Part 7). Three "Learn more" targets do not exist as headings.** `app/labels.py` links the VaR row to `var`, the CVaR row to `cvar` and the highlight note to `comparison-table`. The headings are "1-day VaR (95%)" and "1-day CVaR (95%)" (which slug to `1-day-var-95` and `1-day-cvar-95`), and there is no section on the comparison table or its highlight. The other ten keys match their headings (`equal-weight`, `minimum-variance`, `maximum-sharpe`, `risk-parity`, `inverse-volatility`, `average-return`, `volatility`, `sharpe`, `effective-n`, `largest-weight`). The links are off until Part 7, so nothing is broken today; settle the keys before they are switched on. Owners: quant (headings), app-builder (keys).

**H8 (low). "The best portfolio for it."** `docs/methodology.md:255`. "Best" is defined in the next sentence as the highest average return at that volatility; adding "over the period you chose" there would keep a hurried reader from taking it as a suggestion. Owner's call.

## C. The cloud (`random_cloud`)

302 inputs (every third of the frontier cases: 218 on real prices, 84 random), 5,000 portfolios each, 1.5 million portfolios in all.

| Check | Result |
|---|---|
| Sum of weights off 1, a negative weight, or a weight above the cap, at every cap including exactly 1/N | at most 9e-16 |
| Printed volatility, return and Sharpe against the weights | at most 6e-14 |
| Same seed, second call | identical in 302 of 302 |
| Another seed | a different cloud in every case with more than one possible portfolio |
| Cap of exactly 1/N | every row is the equal-weight portfolio |
| A dot with a higher return than the highest feasible return (linear program) | none |
| A dot less volatile than my minimum-variance portfolio | none (within 1e-13) |
| A dot left of the **true** frontier. Dots further than 1% of the width from the drawn line are right of a line that is itself right of the curve; the up to 400 nearest dots per case were each solved exactly with my quadratic program | none: the largest excess is 3e-09 in volatility, which is the solvers' precision |

**No dot is above the true frontier. Confirmed.**

Dots left of the **drawn** line (the straight segments), on the 204 real cases with more than one point:

| | Mine | Quant |
|---|---|---|
| Furthest dot, share of the line's width | 0.337% (median case 0.03%) | 0.34% |
| The same in volatility | 0.04 points at most | |
| On a 600-pixel chart, if the line's width filled the whole chart | 2.0 px | "about 2 px" |
| On a 600-pixel chart whose axis runs from the lowest volatility to the furthest dot | 1.8 px at most | |
| On a 600-pixel chart whose axis starts at zero (as it must when the capital market line is shown) | 0.9 px at most | |

Random inputs: 0.26% at most. The quant's figures hold, and the gap is not larger than claimed. A dot marker is several pixels wide and the line is drawn over the dots, so **a viewer cannot see it** at any size a browser shows; it could be found only by zooming far into the chart. The cause is as stated: with a tight cap, corner portfolios lie on the curve itself and a chord between two points of a convex curve passes to their right. It is bounded by the frontier's tolerance, and `test_no_cloud_dot_is_visibly_left_of_the_drawn_frontier` holds it there.

The owner has accepted the drawing as it is. I agree, and I have no reason to recommend tightening: a tolerance of 0.1% would buy less than two pixels for two to six times the time.

Nothing presents the cloud as a simulation of returns: `CLOUD_CAPTION`, the function's docstring and the methodology section all say it is not, in plain words.

Timing: 5,000 portfolios take about 12 ms at 10 assets, 93 ms at 30 and 200 ms at 50 on this machine while it was busy.

One note for the log, not a defect: the quant's STATUS entry for the cloud gives the preset's ranges as volatility 12.39% to 20.41%, return 6.23% to 23.34%, Sharpe 0.123 to 1.239. Today's code gives 12.46% to 20.10%, 5.48% to 23.32% and 0.087 to 1.243 for the same inputs (5 years, 4.00%, cap 30%, seed 0). The line and the three target-risk examples in the same entry match to every digit. The cloud figures in the log are from an earlier version of the draw; no test pins them, and none needs to.

## D. Capital market line and target risk

### The model, against my own formulation

The owner's model: the cap applies to the invested portion; cash is allowed; no borrowing. I wrote it as one convex program, independent of the package's two-branch construction: holdings x and an invested share y, with x at least 0, x at most the cap times y, the holdings adding up to y, y between 0 and 1, the volatility of x at most the target, maximise the return of x plus (1 minus y) times the rate. For the fully invested row: maximise return with volatility at most the target, within the cap. Both solved with Clarabel.

302 inputs (218 real, 84 random), 21 targets each from the bottom to the top of the range, including 0, the minimum-variance volatility, the tangency volatility and the floats on either side of it, and the top: 6,342 calls.

| Check | Real and well-conditioned random | Near-singular random |
|---|---|---|
| Calls that raised | 0 | 0 |
| Volatility off the target | 2.4e-12 at most (the stated tolerance is 1e-6) | 5e-12 |
| Weights plus cash off 1 | 9e-16 | 6e-16 |
| A negative weight or cash, cash above 1 | none | none |
| A weight above the cap as a share of the invested part | 4e-16 | 3e-16 |
| Rows present: `with_cash` whenever maximum Sharpe has a result, `fully_invested` from the minimum-variance volatility up | always as specified | always |
| `with_cash` return below the best my program finds | 2.7e-10 at most | 0.0054 in one input |
| `with_cash` return above what my program says is possible | 9e-11 at most | 1e-10 |
| `fully_invested` return below my best | 1.8e-04 at most, which arises at the minimum-variance volatility itself and is my solver's slack (see below) | 0.0012 |
| `fully_invested` return above the possible | 9e-11 | 7e-11 |
| A target outside the range (above, below, negative, not a number) | `ValueError` every time | same |

**The portfolio returned is the best the model allows, at the target volatility, on every real and well-conditioned input.** Two remarks on the table:

- At a target of exactly the minimum-variance volatility my reference shows a return up to 1.8e-04 higher. That is my solver, not the package: the frontier is vertical there, so the 8e-11 of volatility my solver allows itself buys that much return. One step above (a millionth of the range) the two agree to 1e-8, and from a thousandth of the range to 1e-9.
- The near-singular column is the Part 4 limit again: on the one input where the package's maximum Sharpe is far from the true one, the mix with cash inherits it.

Range, checked independently: `lowest` is 0 with a maximum-Sharpe portfolio and the minimum-variance volatility without; `fully_invested_from` equals my minimum-variance volatility within 1e-13; `tangency` equals the volatility of my own maximum-Sharpe portfolio (a quadratic program) within 8e-08; `highest` is the last frontier point.

Capital market line: three points in order; the first is (0, rate); the tangency point carries the numbers of the method's result exactly; `end` is on the line and never left of the tangency; the slope equals the method's Sharpe and my own maximum Sharpe within 2e-13; no frontier point is above the line (9e-16). With no maximum Sharpe: no rows, `slope` None, a reason in words.

Preset (5 years, 4.00%, cap 30%), the quant's figures reproduced: line (0%, 4.00%), (14.05%, 21.77%), (16.79%, 25.24%), slope 1.265; range 0 to 16.79%, fully invested from 12.22%, tangency 14.05%; target 8%: 14.12% with 43.05% cash; target 13%: 20.44% with 7.46% cash, 20.16% fully invested (mine: 20.161%); target 15%: 22.64%, no cash.

### Edge cases

| Case | Result |
|---|---|
| Target 0 | all cash, weights 0, return equal to the rate, Sharpe NaN as documented |
| Exactly the minimum-variance volatility | both rows; `fully_invested` is the first frontier point |
| Exactly the tangency volatility, and one float on either side | both rows, the same portfolio, no cash |
| The top of the range | both rows, the last frontier point |
| Half a millionth above the top, or below the minimum-variance volatility | accepted (inside the 1e-6 tolerance) and held at the end point |
| Outside the range | `ValueError` naming the range |
| No maximum Sharpe (rate of 40%) | range starts at the minimum-variance volatility; only `fully_invested`; a target of 0 is refused; no line |
| One-point frontier with a maximum Sharpe (4 stocks, cap 25%) | range 0 to that volatility; cash mixes below it; both rows at it |
| One-point frontier without one | `lowest == highest`; that one target returns the one portfolio |
| Two assets (KO and AAPL) | weights equal the closed-form solution of the quadratic to six decimals at five targets |

**D1 (low). A target a hair below zero gives negative weights.** `src/optimizer/frontier.py:477` and `:490-492`. The range check allows 1e-6 of slack, so a target of -5e-07 is accepted and returns weights down to -1.1e-06, cash of 1.0000036 and a volatility of +5e-07. A slider cannot send it; a float that has drifted below zero could. Clamp the target at zero, as the top end is clamped. Owner: quant.

### The budget and the slow case

Real stocks from Yahoo (30, 40 and 50 of them, five windows, caps of 100%, 30%, 10% and 1.3/N, both covariance estimators) and random inputs of 30 and 50 assets (positive, mixed-sign, near-singular): 192 inputs, 9 targets each, 1,728 targets per configuration.

| Configuration | Time per target: median, 95th percentile, largest | Most evaluations in one target | "Too long" |
|---|---|---|---|
| As shipped (frontier tolerances 1e-10 then 1e-8, 200 iterations) | 34 ms, 106 ms, 0.50 s | 275 | 0 |
| The methods' tolerances (1e-12 first, 1,000 iterations), budget switched off | 49 ms, 143 ms, **14.6 s** | 43,511 | 0 |
| The methods' tolerances with the shipped budget | 40 ms, 135 ms, 0.76 s | 1,948 among those that finished | 10 |

(Timed while other jobs were running on the machine; the quant's 1,260 targets gave a largest of 191 ms and 204 evaluations.)

- **The slow case reproduced:** 50 real stocks, the year to 2023-12-29, cap 2.6%, sample covariance, target volatility 12.58%: 14.6 s for one target at the methods' tolerances.
- **The root cause confirmed.** One solve of that search, traced: at 1e-12 SLSQP ends with "Iteration limit reached" after 1,000 iterations and 10,910 evaluations (2.3 s), although its objective is within 1e-11 of its best from iteration 159 on; at 1e-10 the same solve succeeds in 2 iterations and 13 evaluations, and the two answers differ by 2.4e-10 in the weights and in the tenth digit of the volatility. The search needs four such solves. So: the answer is reached, the solver cannot confirm it at 1e-12, and every solve pays the full iteration limit before falling back. The quant's description is right (its "a few iterations" is 159 here; the conclusion does not change).
- **The budget is deterministic and nothing is returned after it.** With the slow tolerances forced so that it trips, three runs of the same target each raise `OptimizationError("This took too long for these assets. Try a different target or fewer assets.")` at exactly evaluation 2,001, in 0.4 s. The counter raises inside the objective, the exception passes through SciPy's solver and root search, and neither `min_volatility_weights` nor `frontier_weights_at_volatility` catches it, so no path can return weights once it is exceeded. The step limit turns SciPy's own error into the same message.
- **Worst time I could provoke as shipped:** 0.50 s for a target that succeeds (random mixed-sign, 50 assets), and 0.4 to 0.76 s for a target that trips the budget (only reachable by forcing the slow tolerances). I found no input that trips the shipped budget.

### Can `run_all` stall the same way?

The two methods still start at 1e-12 with 1,000 iterations. On the same 232 inputs (10 to 50 assets) I timed minimum variance and maximum Sharpe separately, recording every solver call: 464 method calls, median 18 ms, 95th percentile 0.32 s, **largest 1.6 s** (maximum Sharpe, random mixed-sign, 50 assets). In 49 calls a tolerance was given up, but never by grinding: the longest single solve was 157 iterations, and the solver stops by itself with a failure well before the limit. The slowest full `run_all` was 2.2 s (near-singular random, 50 assets, tight cap). So no: I could not make the methods stall for many seconds as the target-risk search did; the worst is one to two seconds at 50 assets, on synthetic inputs. On three of those synthetic 50-asset inputs maximum Sharpe ends with no result at all three tolerances (it says so in plain words); that belongs to Part 4's known limits, not to this work.

The pattern that stalled the frontier (an equality constraint on the return, at 1e-12) is not in the methods. The risk remains in principle, since nothing bounds a method's solve except 1,000 iterations times three tolerances times two starts; `run_all` is cached by the app and is not behind a slider, so I would not change it now.

## J. Tests

**Offline, proven.** The in-scope test files import nothing that downloads (no `yfinance`, no `get_prices`, no HTTP client). Run in a copy outside the repo with every socket call replaced by an error (`connect`, `getaddrinfo`, `create_connection`): `tests/test_frontier.py`, `test_cloud.py`, `test_narrative.py`, `test_constraints.py`, `test_metrics.py`, `test_methods.py` and `test_reference.py` give 843 passed.

**Independence.** Good anchors: PyPortfolioOpt for the target-risk portfolio at three caps; a closed form for two assets; the highest-return end from a greedy rule written in the test; feasibility and printed numbers recomputed row by row; the sentence compared with f-strings built from the result fields; every selection crossed with every failure set on seven inputs. Weaker, as before: the exact "no dot above the frontier" and "no method above the frontier" checks take their reference from `min_volatility_weights`, the function under test (my section C and B do the same with an outside solver and agree); the big sweep over selections checks which names and numbers may appear, not which method is named (dedicated tests do that on single cases).

**Mutations**, 46, each in a copy outside the repo, the file restored and compared with the repo afterwards. The frontier, cloud and cap mutations ran against the tests of `8530488` (unchanged since); the sentence mutations against `ff8a46b` and again against `53dcf53`, with the same outcome.

Caught (40), including every one the brief names: the frontier ignoring the cap; the refinement removed; maximum Sharpe not inserted; the cloud ignoring the cap; the capital market line through minimum variance, and its end point off the line; target risk mixing cash with minimum variance; the evaluation budget removed, the step budget removed, both removed; cash sized against the wrong volatility; borrowing allowed above the tangency; the default cap rounded up; the sentence choosing by return; "above cash" computed without the rate; the cause stated whenever there is a cap, and never stated; a failed method counted as holding the single asset; failed methods treated as solved; the selection ignored; two decimals; truncation; steadiest by the wrong field; the below-cash cause said for any failure; hindsight said twice; the same-portfolio tolerance at 1e-2; "no mix beats cash" decided without the cap; the frontier tolerance at 5%; the target tolerance at 1e-3; the seed ignored; the frontier's solves back at 1e-12; the cloud's power fixed at 1; the line ending left of the tangency; the too-long message reworded; a target outside the range accepted; a tie going to the last method; the highest-return end dropped; a failed point repeated instead of left out; the two counts swapped in each of the new openers.

Not caught, real gaps (T1, low, owner: quant):

1. **The shipped limits are not pinned.** Changing `TARGET_RISK_MAX_SOLVES` to 2,000 and `TARGET_RISK_MAX_EVALUATIONS` to 2,000,000 passes all 256 tests: both budget tests replace the constants and none asserts the values the owner was told (20 and 2,000). `test_default_cap_constants` does exactly this for the cap; the same one-liner is missing here.
2. **The cause when the uncapped methods cannot be computed.** `cap_sets_the_weights` returning True instead of False in its `except OptimizationError` branch passes: no test reaches that branch.
3. **The same-portfolio tolerance at 1e-5** passes: no test sits between 1e-6 and 1e-5 (see N6: the code is already looser than 1e-6 for large weights).
4. **A Sharpe of exactly zero** (`<= 0` changed to `< 0`) passes: no test has the best method earning exactly the rate.

Not caught, equivalent (not gaps): the default cap rounded down (three assets is the only count with a fraction, 38.33%, and nearest and down agree); the "Looking back at the N methods you selected" count taken from the solved count (that opener is used only when the two are equal).

## K. Contract, hard lines, simplicity, lint and tests

### `docs/CONTRACTS.md` against the code

Everything in scope matches in names, signatures, defaults, field names, row labels and columns: `Frontier`, `efficient_frontier(inputs, run, n_points=11)`, `default_max_weight`, `Cloud`, `random_cloud(inputs, n_portfolios=5000, seed=0)`, `CapitalMarketLine`, `capital_market_line`, `TargetRiskRange`, `target_risk_range`, `TargetRisk`, `target_risk_portfolio`, `format_percent`, `one_sentence_answer(run, inputs, selected=None)`. Mismatches, all wording (C1, low, owner: orchestrator):

| Contract says | Code does |
|---|---|
| `efficient_frontier` "raises OptimizationError only if minimum variance itself has no answer" | Also `InfeasibleCapError` for a cap below 1/N, as `run_all` does (said for `run_all`, not here) |
| `short_period_note`: "when the period is under one year" | Under 350 days from the first to the last return; needs a date index |
| `solver.py`: "shared SLSQP call for minimum variance and maximum Sharpe" | Also every frontier and target-risk solve, with its own tolerances |
| `target_risk_portfolio`: "ValueError if the target is outside target_risk_range" | Outside by more than 1e-6; inside that margin the target is held at the end (and see D1 for the lower end) |
| `CapitalMarketLine.reason`: "plain English when there is no line" | It is the method's own failure message, which says "expected return" (below) |
| Nothing on a dropped frontier point | A point the solver cannot find is left out silently (B1) |

**K1 (low; the app shows a method's failure message under the table, `app/components/table.py:98-99`). "Expected return" survives in one message.** `src/optimizer/methods/max_sharpe.py:41-44`: "No portfolio within the cap has an expected return above the risk-free rate of 4.15%, so the Sharpe ratio cannot be maximized." The owner's decision is "Average return" everywhere on screen. The file is outside this review's scope (Part 4, already on `main`); I report it because `capital_market_line` hands the same text to the chart as its `reason`. Owner: quant.

### Hard lines

- 1: no `streamlit` import anywhere under `src/optimizer/`; importing `optimizer.frontier` and `optimizer.narrative` loads neither Streamlit, yfinance nor scikit-learn.
- 2: every number in the sentence is a computed value (section F); `docs/methodology.md` holds no result. The templates hold no digits except "100%".
- 3: nothing in scope touches data sources. My own downloads for sections D and I were Yahoo through yfinance, kept outside the repo.
- 4: `git ls-files context` lists 0 files; `git check-ignore context` confirms it is ignored; no seven-word sequence is shared between any text file under `context/` and the in-scope code, tests or methodology.
- 5 and hygiene: no private path, email address or secret in the in-scope files.
- 9: I ran only read-only git (`status`, `log`, `diff`, `ls-files`, `check-ignore`, `archive` to a folder outside the repo).

### Simplicity and readability

`frontier.py` (512 lines) holds four things in four marked sections, as the contract lays out; each function is short, and every constant carries the measurement that justifies it, which is what a reader needs. `narrative.py` keeps all wording in named constants at the top, so the copy can be reviewed without reading code. Remarks, none a request:

- `frontier.py:163-170`: the maximum-Sharpe target is recognised later by float equality (`target == tangency @ mu`). It works because both sides are the same expression; carrying a flag beside the target would not depend on that.
- `one_sentence_answer` is 125 lines and about a dozen return paths. It reads top to bottom and each branch is a case the owner decided, so I would not split it; the opener being chosen at lines 225-229 and overridden at line 270 is the one place I had to read twice.
- `same_mix` uses `np.allclose` with its default relative tolerance (N6).

### Lint and tests

At `53dcf53`: `uv run ruff check` All checks passed!; `uv run ruff format --check` 46 files already formatted. `uv run pytest`: see the closing section for the count on the final commit.

At `53dcf53`: `uv run pytest` 1033 passed, 0 failed, 0 errors (the four errors in `tests/test_note_presentation.py` reported at the start are gone; that file is another reviewer's).

## Verdict

**Calculation code (`frontier.py`, `narrative.py`, the changes in `estimators.py`, `constraints.py`, `solver.py`, and their tests): PASS.** Safe to merge to `main`. Every number was reproduced with independent code; the five methods are bit-for-bit what `main` has; the sentence said nothing false in 503,440 tries on the final wording; the frontier keeps its stated guarantee on every real input; the target-risk portfolio is the best the owner's model allows and cannot hang the page. Everything found in the code is low.

**`docs/methodology.md`: FAIL, on narrow grounds.** Three statements in its Data section describe the data layer as it was before the mixed-calendar, saved-example and saved-rate changes (H1, H2, H3). The file is public the moment it is merged, and it is the document the owner's name stands behind, so it should not go to `main` saying things the app no longer does. The fix is a few sentences in one section; a change review of that section is enough. Everything else in the document checked out: every constant, every formula, the eight disclosures, the owner's sentences, and all 86 formulas in KaTeX.

If the orchestrator prefers one merge: merge the code now and hold `docs/methodology.md` back (nothing in the app reads it until Part 7), or fix H1 to H3 first and merge both.

## Findings by severity

Owner: quant unless stated. Evidence and inputs are in the sections named.

### Medium: fix before `docs/methodology.md` goes to `main`

| | Where | What |
|---|---|---|
| H1 | `docs/methodology.md:104` | The calendar rule is the old one: no mention that trading days come from the stocks and ETFs, that crypto is read on those days with weekend moves folded into the next trading day, or that no asset is removed because others trade on more days |
| H2 | `docs/methodology.md:112` | The risk-free default is described as a live download with a saved fallback; the app uses the saved rate with its date for every selection |
| H3 | `docs/methodology.md:110` and `:5` | The example is described only as a fallback and the app as downloading prices; the example's first view loads saved prices by design |

### Low: before Part 7 builds charts and switches on "Learn more"

| | Where | What |
|---|---|---|
| B1 | `src/optimizer/frontier.py:114-118`, `:171-174` | A frontier point the solver cannot find is dropped silently; a forced failure over the top fifth of the returns leaves the line 12% to 20% of its width off the true curve with nothing told to the caller. Never seen in 904 frontiers |
| H7 | `docs/methodology.md` headings, `app/labels.py` (app-builder for the keys) | Three link targets have no matching heading: `var`, `cvar`, `comparison-table` |
| K1 | `src/optimizer/methods/max_sharpe.py:41-44` | "expected return" in the failure message the app and the chart's `reason` show; the owner's label is "Average return" |
| H5 | `docs/methodology.md:285` | The 2,000-evaluation limit is not mentioned beside the 20 solves |
| H6 | `docs/methodology.md:271`, `src/optimizer/frontier.py:376-377` | "holding cash never helps" is not true when nothing beats cash; say there is no mix with cash to show |
| B3 | `docs/methodology.md:231` | "30 to 60 points": measured 21 to 67, median 35 |

### Low: can wait

| | Where | What |
|---|---|---|
| B2 | `src/optimizer/frontier.py:153` | Two assets tied for the highest return: 200 rows and a line that turns back (synthetic input only) |
| D1 | `src/optimizer/frontier.py:477`, `:490-492` | A target of -5e-07 is accepted and returns weights of -1e-06 |
| N6 | `src/optimizer/narrative.py:120-121`, `:144`; `docs/methodology.md:280` | "Same portfolio" uses numpy's relative tolerance too: up to 0.0011% apart, not 0.0001% |
| W1 | `src/optimizer/narrative.py:53-57` | "none of them" when there are two |
| W2 | `src/optimizer/narrative.py:43-47` | "With hindsight," placed before "land on the same portfolio" |
| T1 | `tests/test_cloud.py`, `tests/test_narrative.py` | Four mutations no test catches: the shipped budget values (20 and 2,000) are not pinned; the cause when the uncapped methods cannot be computed; the same-portfolio tolerance between 1e-6 and 1e-5; a Sharpe of exactly zero |
| C1 | `docs/CONTRACTS.md` (orchestrator) | Six wording mismatches, section K |
| H4 | `docs/methodology.md:157` | The 252 paragraph must be rewritten with the annualisation change |
| H8 | `docs/methodology.md:255` | "the best portfolio for it": add "over the period you chose" |
| H9 | `docs/methodology.md:279` | "Looking back at the methods you selected" is now also the opener for all five with a failure ("Looking back at the 5 methods, of which 4 could be computed"); one clause |

Answered from the earlier report (`part-5-frontier-narrative.md`): N1 (one wording when two methods share a portfolio; ties by the fixed order), N2 (a single asset below cash names who holds it and who has no result), N3 (the gloss is "above cash", and the method named is always the highest Sharpe), N4 (one solved method has its own sentence), N5 (`format_percent` is public; the sentence and the table printed the same text in every comparison), F1 (the hard example: 0.16% of the width, maximum Sharpe a row of the line), F3 (`n_points` below 2 raises). Still open from it: F2 (B2 above), F6 (B1 above).

## What the owner should decide

1. **Annualisation: go ahead.** My independent figures equal the quant's in all twelve numbers (section I), which was the condition. Four points for the implementation are in section I2; the one that can bite is that an empty set of asset types must not count as "all crypto".
2. **`docs/methodology.md`:** merge after H1 to H3 are corrected, or hold it back while the code merges.
3. **Ties on screen (section F).** In about 1 comparison in 20 the table highlights two methods in the Sharpe or volatility row while the sentence names one of them. Nothing is false. Accept, or have the sentence say "together with" in that case; I would accept.
4. **Wording:** "neither of them" for two (W1); where "With hindsight" sits in the shared-portfolio sentence (W2); the 58-word worst case (W3), which I would accept because it needs three rare things at once.
5. **"Expected return" in the Maximum Sharpe failure message (K1):** change to "average return", as everywhere else on screen.

Already decided and confirmed here: the frontier drawing stays as it is (cloud dots at most 0.34% of the line's width, 2 pixels at the very most, left of the drawn line; none above the true frontier).

## Verified, read only, not verified

**Verified by my own computation:** sections A, B, C, D, E, F, G, I and J; in H, every constant and formula against the code, the KaTeX rendering of all 86 formulas, and the comparison with the local-only material; in K, the hard lines, lint and the test suite.

**Read only:** `src/optimizer/data.py` and `app/cache.py`, `app/labels.py`, `app/components/table.py` (to check the methodology and the table's rounding against them); the owner's local voice and red-lines notes (to judge wording; nothing quoted); the simplicity remarks.

**Not verified:**

- **The fixed browser step was not done in this review.** The sentence is on screen, and I did not start a copy of the app or look at it in a browser: `app/**` was assigned to another reviewer, and the machine had to stay free of app servers during the owner's call. The orchestrator (or the app reviewer) must look at the sentence on a fresh copy, at desktop and phone width, with a selection and with a failed method, before this goes to `main`. The longest forms (46 to 58 words) are the ones to look at in the answer card.
- How the chart will draw the line and the dots (Part 7 does not exist); the pixel figures are arithmetic on a 600-pixel plot, not a screenshot.
- The formulas inside Streamlit's own markdown renderer (checked in KaTeX 0.16 directly).
- Timings on the deployment machine. Mine were taken while other agents' jobs were running; the worst cases would be lower on an idle machine.
- The annualisation proposal as the quant wrote it: it is not in `docs/STATUS.md`, so I reviewed the shape given in my brief and built my own list of where 252 enters.
- Crypto through the live Yahoo path of the app (my crypto figures come from a direct download, run through the package's `clean` and `build_inputs`).
