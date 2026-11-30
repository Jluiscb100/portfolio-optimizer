# Review · Part 5, priority 1: efficient frontier, one-sentence answer, short-period rule

Date: 2026-11-29. Level: full review of the quant's uncommitted work on top of `78cc898`. Scope: `src/optimizer/frontier.py` (`efficient_frontier` and `min_volatility_weights` only), `src/optimizer/narrative.py`, the short-period rule in `estimators.py`, `extra_constraints` in `methods/solver.py`, the inverse-volatility note, the docstrings, and `tests/test_frontier.py`, `tests/test_narrative.py`, `tests/test_methods.py`, `tests/test_metrics.py`. Not reviewed: everything under `app/`, the data layer changes, and the cloud, target-risk and capital-market-line functions that appeared in `frontier.py` while I worked.

## Verdict: FAIL, on narrow grounds

Every number is right. The frontier reproduces to nine decimals against an independent solver, the sentence never printed a number that was not a computed value in 118,592 sentences, the short-period rule does what the owner asked on both calendars, and the solver change is bit-for-bit neutral.

It fails on three things a visitor can reach, all small to fix:

- **N2.** With a single asset whose return is below the risk-free rate (UNH, PG or HD over the year to 2025-11-25) the sentence says "every method holds 100%" while the Maximum Sharpe card says it has no result.
- **N1.** When the cap makes Minimum variance and Maximum Sharpe the same portfolio (2.7% of four-stock selections at a 30% cap), the sentence has three different wordings depending on the last bit of a float, and one of them reads "Minimum variance averaged the most return for the risk it took ... while Maximum Sharpe was the steadiest mix".
- **F1.** The 40 points are sparse exactly where the line is long. On real one-year windows the last straight segment covers up to 67% of the line's width, and the Maximum Sharpe marker then sits visibly off the drawn line (up to 39% of the width).

N2 and N1 must be fixed before the app shows the sentence. F1 must be fixed before the frontier chart is drawn. A change review of those three is enough to close.

## 1. Efficient frontier

### Preset, recomputed independently

Snapshot, 2021-11-29 to 2026-11-27 (1255 prices), cap 30%, sample covariance, risk-free rate 4%. Mine: estimators in plain numpy (difference from `build_inputs`: 0 on the returns, 1.4e-17 on the covariance); each point as a quadratic program in cvxpy with Clarabel (minimize variance subject to the target return, sum 1, 0 to the cap). The package uses scipy SLSQP.

| Point | Volatility (package / mine) | Return (package / mine) | Sharpe | Largest weight difference |
|---|---|---|---|---|
| 0 | 12.222737% / 12.222737% | 16.215877% / 16.215877% | 0.9994 | 6.2e-08 |
| 10 | 12.364881% / 12.364881% | 18.042277% / 18.042277% | 1.1357 | 5.4e-07 |
| 20 | 12.861758% / 12.861758% | 19.868678% / 19.868677% | 1.2338 | 2.7e-08 |
| 30 | 13.989204% / 13.989204% | 21.695078% / 21.695078% | 1.2649 | 2.5e-08 |
| 35 | 14.955358% / 14.955358% | 22.608278% / 22.608278% | 1.2443 | 2.6e-07 |
| 39 | 16.794914% / 16.794914% | 23.338838% / 23.338838% | 1.1515 | 2.3e-11 |

All 40 points: largest weight difference 5.4e-07, volatility within 5.6e-10, return within 2.5e-09. The quant's five printed points (12.22 / 16.22 / 0.999 and so on) match. Last point: 30% each in AAPL, WMT and XOM and 10% in JPM, which is the highest-return portfolio the cap allows.

**The geometry the quant describes is the true one.** Equal weight (14.76%), risk parity (15.11%) and inverse volatility (14.87%) have a lower return than minimum variance (16.22%) and a higher volatility (13.29%, 12.84%, 12.91% against 12.22%). They sit to the right of the line's first point and below it, in the region the efficient line does not cover. The lowest volatility any portfolio can have at their returns is 12.29%, 12.26% and 12.28% (the lower, inefficient branch), so they are not close to that branch either. A chart reader will see three markers below the start of the line: worth one line of help text in Part 7 (app-builder).

Maximum Sharpe: volatility 14.047695%, and the lowest possible volatility at its return is 14.047695% (difference 2e-14). It is on the true frontier.

### 1,110 other frontiers against the same reference

| Group | Frontiers | Largest volatility above the true minimum | Method above the frontier | `methods` equal to `RunResult` |
|---|---|---|---|---|
| Preset, 17 windows (1, 2, 3, 5, 10 years), caps 100% to 10% and 150%, sample | 153 | 6.0e-10 | none | all |
| Same with Ledoit-Wolf | 153 | 6.2e-10 | none | all |
| Subsets of 2 to 9 preset stocks, caps 100%, 60%, 30%, 1.1/N, 1/N | 228 | 8.4e-11 | none | all |
| Random, positive correlations, 2 to 50 assets | 192 | 6.4e-09 (ties aside, see F2) | none | all |
| Random, mixed-sign correlations | 192 | 1.3e-08 (ties aside) | none | all |
| Random, ill-conditioned (a pair at correlation near plus or minus 1, volatilities three orders apart, condition number up to 2e13) | 192 | 7.4e-06 (ties aside) | see F5 | all |

- Feasible: every point of every frontier sums to 1 within 7e-16, no negative weight, nothing above the cap.
- Printed numbers: volatility and return of every point recomputed one by one from its weights, within 8e-14.
- Spacing: equal in return within 4e-08 outside the ill-conditioned group.
- Monotone: volatility and return rise together on every real-data frontier. Two ill-conditioned synthetic frontiers have one step where volatility falls by 1e-8 to 8e-7.
- First point equals my minimum-variance portfolio (volatility within 3e-13 on real data); last point equals the greedy highest return within 2e-16.
- 148 frontiers are a single point; all 148 are cases where only one portfolio exists (cap of exactly 1/N) or all returns are equal. None is a single point by accident.
- `methods`: identical to the `RunResult` in order, keys and all three numbers (exact equality) in all 1,110; failed methods are absent.

### Failure behaviour

- **Dropped points: never happened.** 0 of about 36,500 interior points in the 1,110 frontiers (962 with 40 points), and 0 in a further 342 frontiers built to break the solver (5 to 100 assets; correlation matrices from very few observations; volatilities three orders apart; pairs correlated to 1e-6 of plus or minus 1; returns spread over five orders or only 1e-5 apart; caps of 1.01/N). The `except OptimizationError: continue` path is reached only by the monkeypatched test. If it ever is reached, nothing tells the caller: a run of dropped points becomes one straight chord, and with equal spacing in return that chord is longest where it matters (F1). Low risk today; see F6.
- Ties for the highest return: wrong last point, see F2.
- Nothing beats the risk-free rate: 40 points, all Sharpe ratios negative, Maximum Sharpe absent from `methods`. Correct.
- One asset: one point, 100%. A cap above 1: same as a cap of 1. A cap below 1/N: `InfeasibleCapError` from the minimum-variance call (the contract does not say so, see section 6).
- All returns equal, or all zero: one point (the minimum-variance portfolio). Correct.
- `n_points=1` returns 2 points; `n_points=2` and `3` are right. Harmless.

### `solver.solve` and `extra_constraints`

- Minimum variance and maximum Sharpe weights from `HEAD` and from the working tree, 340 results (preset at four windows, five caps, both estimators; 150 random inputs of 2 to 24 assets): **identical bit for bit**.
- Preset table at a 30% cap, recomputed: identical to `docs/STATUS.md` in every printed digit, weights included.
- PyPortfolioOpt on the 24 settings: largest weight difference 5.6e-07 (minimum variance) and 5.2e-07 (maximum Sharpe), Sharpe 3.3e-09, as before. (My volatility figure this time is 5.6e-08 because I recomputed it from PyPortfolioOpt's weights instead of taking its own figure; it is not comparable with the 2.1e-10 reported earlier and is not a change.)

### Performance

`efficient_frontier` alone, this machine, median (largest):

| Assets | Real data or stock-like | Mixed-sign | Ill-conditioned |
|---|---|---|---|
| 10 (preset) | 35 ms (100 ms) | 64 ms (96 ms) | 58 ms (127 ms) |
| 20 | 115 ms (224 ms) | 165 ms (325 ms) | 140 ms (375 ms) |
| 30 | 182 ms (358 ms) | 494 ms (761 ms) | 319 ms (919 ms) |
| 50 | 672 ms (1.1 s) | 1.3 s (1.9 s) | 739 ms (3.2 s) |

The quant's 35 ms for the preset holds. At 30 to 50 assets it is the slowest call in the package: the app must cache it with `run_all` (app-builder).

## 2. The one-sentence answer

### Numbers (hard line 2)

118,592 sentences: the preset stocks in 25 windows, subsets of 1 to 10, five caps, six risk-free rates from 0 to 50%; 960 random inputs of 1 to 20 assets; a calm bond-like asset next to stocks; and for each run every subset of the solved methods treated as failed (31 variants). For each sentence I parsed the method names and every number and checked them against the `RunResult`:

- The method named for "the most return for the risk it took" has the highest Sharpe ratio among the solved methods: always.
- The method named steadiest has the lowest volatility: always.
- Every printed number equals the right field at one decimal: always, except values that are an exact half at the printed precision (see N5).
- "No mix of these assets within the limits averaged more than the risk-free rate": checked against my own highest feasible return, true every time. "None of them averaged more": true every time.
- "End at the same mix": the weights agree within 1e-6 every time.
- No exception, no `nan`, no `-0.0%`, no leftover brace, no double space, always one sentence.
- The templates hold no digits except "100%" for a single asset.

It never raised. It can only raise on inputs the app cannot produce (results for a method key that is not one of the five; an `Inputs` with no assets together with a non-empty result).

Because only one return and the lowest volatility are printed, the numbers inside one sentence cannot contradict its ranking. In 1,231 sentences the two volatilities print the same ("about 14.7% ... about 14.7%"); odd, not false.

### Words per template

| Template | Words | Example |
|---|---|---|
| Best and steadiest | 35, or 43 when some methods failed | Over this period, Maximum Sharpe averaged the most return for the risk it took, 21.8% a year with swings (volatility) of about 14.0%, while Minimum variance was the steadiest mix, with swings of about 12.2%. |
| One method is both | 32 to 40 | |
| Nothing beats the risk-free rate | 41 | |
| None of the solved methods beats it | 37 | |
| Same mix, equal weights | 27 to 31 | |
| Same mix | 24 | |
| Single asset | 26 | |
| No result | 12 | |

### Reading it as a non-expert and as a compliance reader

- Past tense throughout ("averaged", "was"), anchored by "Over this period". Nothing about the future. No "should", "best choice", "buy", "sell", "recommend". It names methods, never a security (except the single-asset template, which names the ticker the visitor typed). I do not read any template as advice.
- "swings (volatility)": a fair gloss, and it matches the card glossary ("How much the value swings in a year"). A reader could take "swings of about 14%" as the most the value moved; the glossary under the cards is the place that settles it, not the sentence.
- "averaged the most return for the risk it took": **not exact**, see N3.
- At 35 to 43 words in one sentence with three clauses it is at the upper end of what reads easily. The plan asks for one sentence, so this is the owner's call (decision 3).
- The sentence is true by construction: Maximum Sharpe is fitted to the same period it is measured on, so it will always be the one that "averaged the most return for the risk". In 5,894 real-data sentences that name a best trade-off, the best trade-off was Maximum Sharpe every time all five solved, except the 12 exact ties of N1. The footer and Methodology carry the in-sample disclosure; the sentence itself does not hint at it. Owner decision 2.

### The three variants, for the owner

- **A (built):** the safest and the shortest. Its weakness is that the names never change, only the numbers.
- **B (compare with the equal-weight baseline):** the most informative, because the gap to "just splitting equally" is the thing a non-expert can use, and it makes the in-sample point easier to add ("with hindsight"). It needs two more numbers, so it will not fit in 40 words unless the steadiest clause goes. It must stay descriptive ("against 14.8% for an equal split"), never "beat".
- **C (name the largest holdings):** I advise against it in the headline. Tickers next to "the most return" is the closest any variant comes to reading as a pick, and the weights are the least stable output of the least reliable method. The Weights tab already shows them with the method's own warning beside them.

## 3. Short-period rule

`short_period_note` measures the days from the first to the last return and gives the note under 350. Every calendar day of nine years as the end date (3,256 dates), the returns starting on the second price date of the window:

| Selection | Stock calendar: days first to last return | Note | Every-day calendar | Note |
|---|---|---|---|---|
| One calendar year | 359 to 365 | never | 364 to 365 | never |
| 365 days | 359 to 364 | never | 364 | never |
| 52 weeks (364 days) | 359 to 363 | never | 363 | never |
| 360 days | 353 to 359 | never | 359 | never |
| 355 days | 350 to 354 | never | 354 | never |
| 350 days | 344 to 349 | always | 349 | always |
| Eleven months plus a week | 336 to 343 | always | 340 to 343 | always |
| Eleven months | 330 to 336 | always | 333 to 336 | always |
| Six months | 177 to 183 | always | 180 to 183 | always |

The quant's figures hold, and S1 of the Part 4 review is answered: a one-year selection never shows the note and eleven months always does, on both calendars. The switch is between 350 and 355 days of selection, the same for both calendars, so a selection of 355 to 364 days is "under one year" and shows no note. That is a reasonable tolerance; nothing to change.

Edge cases: an empty frame, one row and two rows give the note; a time-zone-aware index works. An index that is not dates raises (`AttributeError` for integers, `TypeError` for strings), and an index in descending order gives the note. The app always passes `daily_returns(prices)` with a date index, so this is a note for the contract, not a defect.

## 4. Inverse-volatility note

"it is held at the cap" for one asset, "they are held at the cap" for several. Both forms are tested and the three mutations of the plural logic are caught.

## 5. Tests

**Offline:** the two new test files read only the snapshot CSV; no network call by reading, and nothing in them imports the data downloader.

**Independence.** Good: the first and last points are checked against `run_all` and against a greedy formula written in the test; feasibility and the printed numbers are recomputed point by point; the narrative tests compare with f-strings on the result fields, not with `percent`. Weaker:
- `test_no_method_is_above_the_frontier...` takes its reference volatility from `min_volatility_weights`, the function under test.
- `test_frontier_beats_random_portfolios` filters 20,000 random portfolios by the cap: 2,987 survive at 30%, **3 at 20%**, and none for the two-asset case at 70%. Under a tight cap the test checks almost nothing.
- `test_preset_frontier` checks shape and monotonicity only. No frontier number is pinned to an independent value; the table in section 1 could be that test.
- `numbers_in` in `tests/test_narrative.py:32` also catches digits inside tickers ("A0"); it works only because those tests never print a ticker.

**Mutations**, 68 in a copy outside the repo: 59 caught, 9 not.

Caught: interior points ignoring the cap; quadratic and square-root spacing; first point equal weight or uncapped minimum variance; a point that misses its target returned anyway; a failed point repeated or not caught; `methods` volatility, return or Sharpe recomputed instead of copied (exact equality catches a one-bit difference); last point ignoring the cap or the lowest return; frontier Sharpe without the risk-free rate; single-point rule removed; variance in the volatility column; name replaced by key; 39 points; sign of the objective; columns reversed; solver ignoring `extra_constraints`; narrative picking the highest return; both volatilities and the return from the wrong field; two decimals, no decimals, rounding down; steadiest by highest volatility or lowest return; risk-free rate printed wrong; risk-free templates never or too often used, swapped, or always "no mix"; same-mix tolerance loosened or the template never used; every scope mutation; negative-zero guard; weight and asset count from the method count; "one method is both" and single-asset templates never used; empty results; threshold 349 and 351, `<=`, counting returns, empty frame, note text, span from the second return; the three plural mutations.

Not caught, real gaps:
1. `RETURN_TOLERANCE` at 1e-3 (no test near the tolerance).
2. Best trade-off chosen by return divided by volatility, without the risk-free rate. No test has a case where the risk-free rate changes the ranking (the same blind spot as N3).
3. "No mix within the limits" decided without the cap (no test where the cap is what keeps every mix under the risk-free rate).
4. Same-mix template used with a single solved method (no test with one solved method, see N4).
5. The equal-weights check dropped: the plain "same mix" template (same mix that is not 1/N) has no test.

Not caught, equivalent (not gaps): cap above 1 not limited at the top; target return as "at least" instead of "equal" (the same portfolio on the efficient side); no warm start; first or last ticker with one asset.

## 6. Hard lines, hygiene, contract

- No `streamlit` import under `src/optimizer/`. `git ls-files context`: 0 files; `context/` is ignored.
- No six-word sequence shared between the local-only material and the changed code, tests or the quant's status entry. No emails, private paths or secrets. No em dash in the copy (the one in `tests/test_narrative.py` is the assertion that forbids it).
- Hard line 2: holds. Every number in every template comes from a field; proven on 118,592 sentences.

`docs/CONTRACTS.md` against the code:

| Contract says | Code does |
|---|---|
| `efficient_frontier` "raises OptimizationError only if minimum variance itself has no answer" | Also raises `InfeasibleCapError` for a cap below 1/N. And the first point does not go through the validity check of `portfolio_result` (F5). |
| `Frontier.points`: "one row per point" | Not said: the frontier can have fewer than `n_points` rows, and exactly one row when only one portfolio is possible. The chart must handle one point. |
| `solver.py`: "shared SLSQP call for minimum variance and maximum Sharpe" | Also the frontier. |
| `short_period_note`: "when the period is under one year" | Under 350 days from the first to the last return; needs a date index. |
| `one_sentence_answer`: "always returns one sentence, never raises on failed methods" | True. |

## 7. Simplicity and readability

Both files are short and read top to bottom. `efficient_frontier` is 45 lines with one loop; `narrative.py` keeps every word in named constants, so the copy can be reviewed without reading code. Three remarks, none a request:
- The comment at `frontier.py:15-18` is wrong about where the points are needed (F1).
- `narrative.py:99-106`: the branch that overrides `scope` after choosing the template is the hardest part of the file to follow; two lines choosing template and scope together would read better.
- `percent` rounds twice (`round(value, 3)` and then `.1%`) to avoid "-0.0%". It works, but it is why the sentence and the cards can differ on an exact half (N5).

## 8. Lint and tests

- `uv run ruff check`: All checks passed. `uv run ruff format --check`: 45 files already formatted.
- In scope: `tests/test_frontier.py` 74 passed, `tests/test_narrative.py` 31, `tests/test_methods.py` 365, `tests/test_metrics.py` 33, `tests/test_reference.py` 60 (565 with `test_package.py`).
- Full suite at the time of the run: 871 passed, 5 failed, 4 errors, all in files that are out of scope and being edited: `tests/test_app_smoke.py` (4 failed: the three default-cap tests and `test_a_cap_the_visitor_chose_is_kept`), `tests/test_cloud.py` (1 failed: `test_target_risk_range_comes_from_the_frontier[n6-seed0-cap0.167]`; an earlier run failed `test_cloud_reaches_the_corners_of_a_tight_cap` instead), `tests/test_note_presentation.py` (4 errors). `src/optimizer/constraints.py`, `data.py` and `frontier.py` changed under me during the review.

## Findings

Owner: quant unless stated.

### Medium

**N2. A single asset: "every method holds 100%" although one failed.** `src/optimizer/narrative.py:43-46` and `:81-82`. Fix before the app shows the sentence.
Input: one ticker whose average return is below the risk-free rate, cap 100%, default rate 4.153%. UNH from 2024-11-21 to 2025-11-25 (return -46.0%): Maximum Sharpe has no result and its card says so; the sentence says "With a single asset there is nothing to split: every method holds 100% of UNH, which averaged -46.0% a year with swings (volatility) of about 48.3%." Same for HD and PG over that year, JNJ and KO over 2022-11-18 to 2023-11-21, and XOM (return 0.04%). Six of the ten preset tickers have such a year among the four I tried. A false statement next to a card that contradicts it. The single-asset template ignores `run.failures`.

**N1. Minimum variance and Maximum Sharpe as one portfolio: three wordings, one of them with the roles swapped.** `src/optimizer/narrative.py:90-91` and `:107`. Fix with N2.
When the cap decides everything (four assets at 30%: three at the cap and 10% in the fourth) both methods return the same weights while the other three differ, so the same-mix template does not apply. Of 957 runs of four preset stocks at a 30% cap and the default rate, the two were identical in 26. The sentence then depends on which of two equal floats is larger in the last bit: "Minimum variance was both the steadiest mix and the one that averaged the most return ..." (fine), "Maximum Sharpe averaged ... about 18.7%, while Minimum variance was the steadiest mix, with swings of about 18.7%" (two names for one portfolio), or the swap. Input for the swap: JPM, KO, PG, XOM, 2020-05-27 to 2021-05-26, cap 30%, rate 4.153%: "Over this period, Minimum variance averaged the most return for the risk it took, 33.9% a year with swings (volatility) of about 18.7%, while Maximum Sharpe was the steadiest mix, with swings of about 18.7%." (Sharpe difference 0.0, volatility difference 6e-17.) Not false, but it reads as a mistake to anyone who knows what the two methods are for. Seen in 1 of those 26, and in 12 of 5,894 sentences of a wider real-data run (with the one-method wording counted). Expected: when the best and the steadiest have the same weights, one wording; ties decided in a fixed way, not by the last bit.

**F1. The points are sparse where the line is longest, and the Maximum Sharpe marker can sit off the drawn line.** `src/optimizer/frontier.py:15-18` and `:77`. Fix before the frontier chart is drawn.
Equal steps in return are small steps in volatility at the low-risk end and large ones at the top. On 750 real-data frontiers the last segment is the largest every time: median 12% of the line's width, over 20% in a quarter of them, up to 67%. When Maximum Sharpe falls in that segment the chord passes to its right: the marker is more than 1% of the width off the line in 9.2% of the frontiers, more than 3% in 4.8%, at most 39%.
Input: preset stocks, 2024-09-10 to 2025-09-12, cap 20%. Points 38 and 39 are at volatility 14.95% and 19.16% (55% of the width in one segment); Maximum Sharpe is at 15.13% and the drawn line at its return is at 17.40%, 2.3 points of volatility to the right. The marker floats above the line, which is the one thing the chart must never show. The preset at 5 years is fine (gap 0.001 points; last segment 15% of the width).
The comment says the curve bends most at the low-risk end and that 40 points keep the segments invisible. The first is true of the bend, the second is not true of the chart. `test_no_method_is_above...` allows 2e-4 and passes only because its cases are mild. Expected: points that are also dense in volatility (for example spacing in volatility, or adding the solved methods' own returns as targets so each marker is a vertex of the line).

**N3. "Averaged the most return for the risk it took" leaves out the risk-free rate.** `src/optimizer/narrative.py:16-24`. Owner decides the wording (decision 1).
The method named has the highest Sharpe ratio, which is return above the risk-free rate per unit of volatility. A reader who divides the two numbers on each card can find another method ahead. Input: MSFT and WMT, 2021-03-24 to 2023-03-24, no cap, risk-free rate 4.153%: the sentence names Maximum Sharpe (13.0% return, 26.5% volatility, ratio 0.49) while the Equal weight card shows 10.6% and 20.8% (ratio 0.51). 53 of 5,894 real-data sentences at risk-free rates up to 4.15%; more at higher rates. The card glossary already has the exact wording ("Return above the risk-free rate for each unit of volatility").

### Low

**F2. Ties for the highest return: the last point is not the lowest-volatility portfolio for its return.** `src/optimizer/frontier.py:73`.
Input: returns 5%, 10%, 10%, volatilities 10%, 20%, 30%, no correlation, no cap. Last point: 100% in the second asset, volatility 20.0%; the lowest volatility at a 10% return is 16.6% (69% and 31%). Point 38 is at 16.3%, so the line ends in a kink. In my random inputs with returns rounded to two decimals, 29 of 128 frontiers have it, by 1.1 points at the median and 67 at the worst. Real tickers do not have identical average returns, so I expect this never in production; the docstring's "has the lowest volatility for its expected return" is not true of the last point when there is a tie. One call to `min_volatility_weights` at the top return would close it.

**N4. One solved method.** `src/optimizer/narrative.py:50` and `:107-108`.
"Of the 1 methods that could be computed for this period, Equal weight was both the steadiest mix and the one that averaged the most return for the risk it took". Wrong number agreement and an empty comparison. Needs four failures, so very unlikely; a one-method wording would cover it.

**N5. The sentence and the cards round by different rules.** `src/optimizer/narrative.py:55-57`, `app/components/cards.py:12-13` (quant and app-builder).
`percent` rounds the value to three decimals and then formats; the cards format the raw value. They agree on 3,000,000 random values and differ only when the value is an exact half at the printed precision: 73 of the 3,001 values on a 0.01% grid from 0 to 30% (0.0825 is "8.3%" in the sentence and "8.2%" on a card). Computed returns and volatilities never land there, so the quant's case is the other one: a volatility of 14.0477% is "14.0%" in both places; the "14.05%" is the two-decimal table in the status log, and if the Comparison tab shows two decimals next to a sentence with one, "14.05%" beside "about 14.0%" is what the visitor will see. That is correct rounding of the same number. The one value a visitor does set on a half is the risk-free rate (slider in steps of 0.05%): 4.25% prints as "4.3%" in the sentence, which is the reading people expect. Cleanest: one shared formatting function for the cards and the sentence.

**F3. `n_points=1` returns two points.** `src/optimizer/frontier.py:77-82`. Harmless; say "at least the two ends" or reject values under 2.

**F4. "Tiny spread" frontiers.** With returns only 2e-7 apart the frontier is 40 points on a vertical line. Synthetic; no action.

**F5. The frontier's first point is not checked by the volatility floor.** `src/optimizer/frontier.py:72`.
On a synthetic three-asset input with a pair at correlation near -1, `run_all` refuses minimum variance (volatility under the floor) and risk parity, yet the frontier starts at that portfolio and its Sharpe column reaches 6,961. On five other ill-conditioned inputs (condition number 9e7 to 2e13) a frontier point has a higher Sharpe than the Maximum Sharpe method, and Maximum Sharpe is up to 0.05 points of volatility off the true frontier: that is the Part 4 solver on near-singular matrices, already recorded there. No listed pair of securities is that close to a perfect hedge.

**F6. Dropped points are silent.** `src/optimizer/frontier.py:80-81`. Never observed (0 in roughly 49,000 interior points). If it happens the caller cannot tell a complete line from a chord. Cheapest guard once F1 is fixed: nothing; otherwise expose the count.

**T1. Test gaps.** Section 5: the five uncaught mutations, the near-empty random-portfolio check under tight caps, no pinned frontier numbers, and no test for N1, N2 or F1.

**C1. Contract and comment wording.** Section 6 table (orchestrator) and the comment at `frontier.py:15-18` (quant).

## What the owner should decide

1. Wording of the headline gloss (N3): keep "the most return for the risk it took", or say "the most return above the risk-free rate for the risk it took" (5 more words).
2. Whether the sentence itself should signal that the result is fitted to the same period ("with hindsight" or similar), given that it will always name Maximum Sharpe. The disclosures cover it in general.
3. Variant A, B or C (section 2). My view: A now; B if the owner wants the sentence to carry information that changes; not C.
4. The label above the sentence in the app ("The short answer") next to the question the product asks: read together they are closer to "what to do" than the sentence alone. It belongs to the Part 6 gate.

## Safe to merge?

- **The calculation code (frontier, solver change, short-period rule, note wording, tests): yes.** It changes no existing number (bit-identical methods) and nothing on `main` calls the frontier yet.
- **Not while the app shows the sentence.** `app/cache.py:54` already calls `one_sentence_answer`, so merging the narrative together with the app work publishes N1 and N2. Fix them first (small), then a change review.
- **Before the frontier chart exists (Part 7):** F1.
- **Can wait:** N4, N5, F2 to F6, T1, C1.

## Verified, and not verified

- **Verified by my own computation:** everything in sections 1 to 5 and 8; the hygiene checks.
- **Read only:** the cloud, target-risk and capital-market-line code that appeared in `frontier.py` during the review (not reviewed, by instruction).
- **Not verified:** how the chart will draw the line (Part 7 does not exist; F1 is measured on straight segments between points, which is what Plotly draws by default); the sentence on a real screen and a phone; timings on the deployment machine; crypto or other every-day assets from Yahoo (the every-day calendar was built from dates, offline); the app tests, which were failing in files under edit.
