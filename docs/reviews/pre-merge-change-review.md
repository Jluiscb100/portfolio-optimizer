# Change review before the merge to `main` · 30 Nov 2026

Level: change review. Branch `wip/parts-5-6` at `f8d6974`. It follows the two full reviews of the same day, which judged `8530488` (app, data layer) and `53dcf53` (Part 5): `docs/reviews/part-5-full-review.md` and the last sections of `docs/reviews/part-6-app.md` and `docs/reviews/part-3-data.md`. Scope: `git diff 8530488 f8d6974` for `app/**`, `.streamlit/config.toml`, `src/optimizer/**`, `scripts/**`, `tests/**` and `docs/methodology.md` (for `narrative.py`, `git diff 53dcf53 f8d6974`).

Files this review changed: this file and one entry in `docs/STATUS.md`. Everything that changes code ran in copies outside the repo (a scratch folder of my own). Git: read-only commands only (`status`, `diff`, `log`, `show`, `ls-files`, `check-ignore`, `grep`, and `archive` to a folder outside the repo).

Sections are written as each check finishes; the verdict and the findings list are at the end.

## 1. The browser step: done

Chromium (the Playwright browser tool), on a fresh copy of the app started for this review from the tree at `f8d6974` on port 8741, and a second copy with a forced error on port 8742, one at a time, both stopped (no `streamlit run` process and no listener on ports 8730 to 8750 afterwards). Done between 08:01 and 08:08 local time, with a second short session on a new fresh copy from 08:19 to 08:20 (the empty selection and a failed method), all before the quiet window. Widths: 1500 px, 900, 800, 700, 641, 505, 450 and 390 px (real viewport widths, not a frame). Screenshots were taken at every step; they are in my scratch folder, not in the repo.

What I saw:

- **Header band, fonts, colors.** Violet to blue band (`#820AD1` to `#3A8DF2`) with the subtitle; the title in Space Grotesk, the text in Inter (the browser reports Inter 400, 500, 600 and Space Grotesk 500, 600, 700 as loaded); the dots in the table header are `#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#1F6FD4` in the fixed order, and the same beside the checkboxes; figures right-aligned in tabular digits; highlights in the light fill with bold. No console error or warning in either copy. The page language is `en`.
- **First view.** "10 assets · daily prices from 29 Nov 2021 to 27 Nov 2026 · the example's saved prices from Yahoo Finance", the educational line, the card "What this period shows", five ticked boxes, seven rows, the highlight note, the Maximum Sharpe note, the footer. Order on the page: header, data line, educational line, answer, table, method notes, footer. No "Learn more" link anywhere (0 on the page).
- **The footer sentence (item 6).** The text on the page, read from the browser: "... past performance does not guarantee future results. Figures ignore fees, taxes and trading costs, include only assets that still trade today (survivorship bias), and rest on simplified model assumptions described in the methodology." It is the owner's sentence, word for word. "methodology" is a link in the palette's text blue (`#1F6FD4`) to `https://github.com/Jluiscb100/portfolio-optimizer/blob/main/docs/methodology.md`, `target="_blank"`, `rel="noopener"`. I saw the footer with the sentence in: results, the cap warning, an empty selection, a single stock with a failed method, crypto only, stock with crypto, and the forced error.
- **Empty selection.** Header, the educational line, "Pick at least one asset", the footer with the sentence; no data line. Both heading anchors (the page title's and the empty state's) are hidden. The caption under "More options" reads 252.
- **A failed method (PFE alone, cap 100%).** The Maximum Sharpe column is seven dashes, and under the table: "Maximum Sharpe. No portfolio within the cap has an average return above the risk-free rate of 4.15%, so the Sharpe ratio cannot be maximized." ("average return", as decided). The sentence: "Equal weight, Minimum variance, Risk parity and Inverse volatility each hold 100% of PFE, which averaged -4.3% a year with swings (volatility) of about 24.7%; Maximum Sharpe has no result because that return was below cash."
- **The selection survives a state without results (A1).** Equal weight unticked (four columns, the sentence opens "Looking back at the 4 methods you selected, ..."); cap slider to 5% with the keyboard (the alert "The cap is too low for these assets", "Too low: the minimum here is 10%." in the sidebar, the educational line and the footer present, no selector and no table); cap raised again: Equal weight still unticked, four columns, the same sentence.
- **Zero methods cannot be reached (A4).** With two methods left, both clicked with no wait between them, and then both clicked in the same tick of the page (`input.click()` on both in one script call): each time one method stayed on (Inverse volatility), its box disabled, the caption "At least one method stays on." shown, the sentence in its one-method form.
- **Crypto only: BTC-USD with ETH-USD, 5 years (item 1).** Data line "2 assets · daily prices from 30 Nov 2021 to 30 Nov 2026 · Yahoo Finance"; no crypto line; under "More options" the caption reads "Returns are daily simple returns, annualized with 365 days, because every asset here is a cryptocurrency, which trades every day."; the string "252" appears nowhere on the page. The table against my own figures (section 2): identical in every cell I computed.
- **A stock with crypto.** AAPL with BTC-USD, and the ten example stocks with BTC-USD and ETH-USD: caption "Returns are daily simple returns, annualized with 252 trading days."; the quiet notice "Good to know: Crypto is measured on stock trading days; weekend moves are included in the next trading day's return."; "365" nowhere on the page.
- **Alignment by the container's own width (A3).** Characters per line counted in the browser, line by line:

  | Width | Answer card | Method note | Footer |
  |---|---|---|---|
  | 1500 px | justified, 800 px text column | justified | justified, over 130 per line |
  | 900 and 800 px, sidebar open (main column 430 to 458 px) | **left**, 35 to 43 per line | justified, 58 to 67 | justified, 69 to 75 |
  | 505 px | justified, 45 to 52 | justified, 58 to 67 | justified, 69 to 75 |
  | 450 px | left, 35 to 44 | justified, 50 to 61 | justified, 55 to 68 |
  | 390 px | left, 31 to 37 | justified, 39, 56 and 46 | justified, 49 to 59 |

  The answer card beside the open sidebar is now left-aligned (the gap the earlier review saw at 800 px is gone). A notice is justified at 800 px (30 em) and left at 390 px (22.8 em). Everything justified has about 45 characters per line or more, which is the rule in `CLAUDE.md`, with one line at the edge: at 390 px the first line of the method note holds 39 characters (the dot and the bold method name take room) and its gaps are visibly wide. On a phone the footer is justified at 49 to 59 characters per line; it reads evenly, with a few wider gaps and no hyphenated word in the lines I saw. See V1.
- **No sideways scroll of the page** at any width; at 390 px the sidebar collapses and the table scrolls inside its frame under the fixed metric column.
- **A forced error** (`raise RuntimeError(...)` with a made-up path and token in its message, inside `cache.results`, in a copy): the header, the data line, the educational line, the footer with the new sentence, and then Streamlit's own box "This app has encountered an error. The original error message is redacted to prevent data leaks. ..." after the footer. Nothing of the message, no path, no traceback on the page; the full error is in the server log. The box is Streamlit's own pink, with its "Copy", "Ask Google" and "Ask ChatGPT" links (they carry only the redacted text). Same at 390 px.
- **Keyboard.** From the last sidebar control, Tab goes to the scrolling main region itself (Chromium makes a scrollable region a tab stop; it is not the old "Link to heading" anchor, which is hidden and no longer a stop), and the next Tab is the Equal weight checkbox, then "About Equal weight", then Minimum variance, and so on. On "About Equal weight": focus alone shows nothing; Space opened the definition ("Equal weight: the same share in every asset."), Escape closed it, Enter opened it, Enter closed it, Tab moved on; the five boxes stayed ticked throughout; the focus ring is violet. See V2 for the extra stop.

Not seen in the browser: a period under one year, exact dates (so the "wrong dates" state), Ledoit-Wolf, a ticker that is rejected, a real phone, a browser other than Chromium, the deployed page.

## 2. Numbers

**Defaults are bit for bit what they were at `53dcf53`.** The package source of `53dcf53` and of `f8d6974` were extracted outside the repo and run in separate processes on the same grid: the saved prices, 1, 3, 5 and 10 years, six selections of 1 to 10 assets, caps of 10, 20, 30, 55 and 100%, rates of 0, 4, 4.15 and 25%, both covariance estimators; 206 inputs. Compared as raw bytes: average returns and covariance (206), 1,000 method results (weights, return, volatility, Sharpe, effective N, largest weight, top-3 weight, risk contributions, note), VaR and CVaR, per-asset statistics, the short-period note, 206 frontiers (points and weights), 206 clouds, the capital market line, the target-risk ranges, 824 target-risk portfolios and 1,648 sentences (552 distinct, eight selections each). **Everything is identical**, with one intended difference: in the 30 inputs where Maximum Sharpe has no result, its message now says "average return" (and the capital market line's `reason`, which is that message). With `asset_types` given as all "equity", the inputs are the same bytes as without.

The preset, 5 years to 27 Nov 2026, rate 4.00%, cap 30%, sample covariance, from both versions:

| Method | Expected in the brief | `53dcf53` | `f8d6974` |
|---|---|---|---|
| Equal weight | 14.7606% / 13.2869% | 14.7606% / 13.2869% | 14.7606% / 13.2869% |
| Minimum variance | 16.2159% / 12.2227% | 16.2159% / 12.2227% | 16.2159% / 12.2227% |
| Maximum Sharpe | 21.7697% / 14.0477% | 21.7697% / 14.0477% | 21.7697% / 14.0477% |
| Risk parity | 15.1062% / 12.8371% | 15.1062% / 12.8371% | 15.1062% / 12.8371% |
| Inverse volatility | 14.8720% / 12.9067% | 14.8720% / 12.9067% | 14.8720% / 12.9067% |

**Crypto only, recomputed by me.** BTC-USD and ETH-USD downloaded with my own script right after the page was read (1,827 daily prices, 30 Nov 2021 to 30 Nov 2026, 1,826 returns), plain numpy, no import of the package:

| | Mine at 365 | On the page | Mine at 252 (not on the page) |
|---|---|---|---|
| Equal weight: return / volatility / Sharpe | 7.954% / 57.154% / 0.067 | 8.0% / 57.2% / 0.07 | 5.49% / 47.49% / 0.03 |
| BTC only (minimum variance and maximum Sharpe at a 100% cap) | 13.490% / 50.618% / 0.185 | 13.5% / 50.6% / 0.18 | 9.31% / 42.06% / 0.12 |
| Inverse volatility (57.43% BTC) | 8.777% / 55.839% / 0.083 | 8.8% / 55.8% / 0.08, largest weight 57.4% | 6.06% / 46.40% |
| 1-day VaR / CVaR, equal weight | 4.652% / 6.957% | 4.65% / 6.96% | same (no factor) |
| 1-day VaR / CVaR, BTC only | 3.964% / 6.104% | 3.96% / 6.10% | same (no factor) |

The sentence on the page: "... averaging 13.5% a year with swings (volatility) of about 50.6%." Table, sentence and caption all say 365; nothing on the page is at 252.

**The rule, through the package** (same prices, `build_inputs`, both estimators; the inputs equal my numpy figures times the factor to 1e-13):

| `asset_types` | Factor |
|---|---|
| both "cryptocurrency" | 365 |
| `None`; `{}`; one "unknown"; one "equity"; one "etf"; one empty or `None` value; upper-case "CRYPTOCURRENCY" | 252 |
| a column with no type (only BTC-USD typed) | 252 |
| both crypto plus an extra crypto ticker that is not a column | 365 |
| both crypto plus an extra "equity" ticker that is not a column | 252 |

At 365 everything downstream follows the inputs: the Ledoit-Wolf covariance is 365/252 times the 252 one (to twelve decimals); the frontier and 2,000 cloud points equal `sqrt(w' cov w)` and `w' mu` with my 365 figures; the capital market line's slope is the 365 Sharpe ratio (0.1845); the target-risk portfolio at half the range is half cash; `asset_statistics(returns, rf, inputs.periods_per_year)` gives 50.62% and 68.29% (ratio to the 252 figures 1.2035, the square root of 365/252). 1-day VaR and CVaR are the same numbers whatever the factor.

**No other 252 or 365.** A search of `src/`, `app/` and `scripts/` at `f8d6974` finds the two numbers only in `src/optimizer/estimators.py:11-12` (the two constants) and in comments and docstrings. `TRADING_DAYS`, `CALENDAR_DAYS`, `annualization_factor` and `annualization_note` are used outside `estimators.py` only in `app/Home.py:16-18, 38` (the caption's factor, through the package's function) and `app/components/sidebar.py:19, 215` (the caption's text, the package's). `metrics.py`, `frontier.py`, `narrative.py` and the methods read `Inputs` only. The app builds inputs in one place (`app/cache.py:66-70`), used by both the table and the sentence.

**When the type map and the columns disagree.** The quant's choice: 365 needs every column typed and every type given to be crypto, so an extra crypto ticker that is not a column still gives 365 and an extra stock gives 252. In the app this cannot matter: `PriceData.asset_types` is built from the kept columns themselves (`src/optimizer/data.py:196`, and `{}` for the empty result), `Home.py:35` takes the types from the same `PriceData` as the prices, and both go together into `cache.results` and `cache.answer`. I found no path where the map and the columns differ. One thing to know (not a defect today): `Home.py:38` computes the caption's factor with `annualization_factor(types)` alone, while `build_inputs` also checks that every column has a type; the two agree because of `data.py:196`, and `tests/test_app_smoke.py::test_the_annualization_follows_the_asset_types` holds caption and figures together for the cases it runs.

**One case where 365 meets a stock calendar (N1, low, synthetic only).** The factor is decided from the assets that were kept; the trading days are decided by the assets that passed the full-history rule, before the missing-data rule removes any. If every stock is then removed for missing data, the crypto assets that remain are measured on the stock trading days and annualized with 365, with no crypto line. Reproduced with `data._package` on made-up prices: three stocks that each miss a third of the trading days in turn, and two crypto assets, give 523 rows, none on a weekend, `asset_types` all "cryptocurrency", factor 365; returns would read 45% too large and volatility 20% too high. It needs at least three stocks that are all removed for gaps while most of them have a price on each day, which I could not produce with real tickers (one or two stocks can never be removed that way). Owners: data-engineer with the quant. It can wait.

## 3. `docs/methodology.md`

Read whole, as the document that becomes public with this merge and that the footer links to, against the code at `f8d6974`.

**The three passages the full review failed are now true of the code.**

| | Now says | Code | |
|---|---|---|---|
| H1, the calendar (lines 104 to 110) | The dates are the trading days of the stocks and ETFs, the dates on which more than half of them have a price; every calendar day when every asset is a cryptocurrency; an unconfirmed type counts with the stocks; crypto next to stocks is measured on stock trading days and the weekend move is in the next trading day's return; no asset is removed because others trade on more days | `data.py:140-141` (voters and the more-than-half rule), `:164-167`, the module docstring | true |
| H2, the rate (line 114) | The slider starts at a saved 3-month Treasury bill yield, shown with its date, whatever you select; not downloaded when the app opens; refreshed by hand on the first Monday of each month | `app/cache.py:50-54` (`saved_risk_free`), `sidebar.py:159-162` | true |
| H3, the example (lines 5 and 112) | The example opens on a saved copy by design, nothing is downloaded for the first view, its period ends on the saved file's last date; "Use the latest prices" fetches fresh ones; any other selection and the example on exact dates are downloaded; the saved copy is also the fallback and covers only the example's assets | `sidebar.py:133` (`saved_example`), `cache.py:44-47`, `data.py:243-270`, `:345-361` | true |

**The rest of what was asked.**

- **Annualisation paragraph and formulas (lines 146 to 160).** The average and the covariance carry the factor `A`, "252 or 365"; 365 only when every selected asset is a cryptocurrency; a mixed selection and one with an unconfirmed type use 252; volatility by the square root; no compounding; one-day figures not annualized; scikit-learn's divisor `T` for Ledoit-Wolf. All as `estimators.py:52-62, 70-93, 133-162` does it and as I measured in section 2.
- **Notes it quotes, against the templates in `data.py`.** "Crypto is measured on stock trading days; weekend moves are included in the next trading day's return." is `TEXT_CRYPTO` word for word. "no price on N% of the trading days (limit 5%)" and "N dates left out: half or more of your stocks and ETFs had no price on them" are `REASON_MISSING` and `TEXT_LEFT_OUT` with N for the number (the second without its closing parenthesis, as "notes such as"). "Could not confirm ..." opens all three `TEXT_UNCONFIRMED` templates. "Short period: results are less reliable." is `SHORT_PERIOD_NOTE`. "Educational tool. Not investment advice. Past performance does not guarantee future results." is the app's line. "Use the latest prices" is the button's label.
- **The sentence section (lines 278 to 285), against `narrative.py`.** "Earned the most above cash for the risk it took" is `GLOSS`; "With hindsight" for all five, "Looking back at the 3 methods you selected" for some, and "Looking back at the 5 methods, of which 4 could be computed" when a method has no result are the four openers at `narrative.py:91-96`. Produced by the package on the example with one method forced to fail: "Looking back at the 5 methods, of which 4 could be computed, Maximum Sharpe earned ..." and "Looking back at the 3 methods you selected, of which 2 could be computed, Maximum Sharpe earned ...", the owner's wording exactly. Same portfolio within 0.0001 percentage points: `SAME_WEIGHTS_TOLERANCE = 1e-6`, now with no relative tolerance. The cap named as the reason only when the methods would differ without it: `cap_sets_the_weights`.
- **Numbers.** 7 days, 5%, 60 returns and 2 per asset, 0.001%, 350 days, 30% or 1/N plus 5 points, 11 levels and 0.5%, powers 1 to 32, 5,000 portfolios, the solver tolerances and iteration limits, 1e-7 and 1e-6: unchanged from the table in the full review, constants unchanged in the diff. New or changed: "usually between 20 and 70" points (measured there: 21 to 67; the example gives 41); "20 steps and 2,000 evaluations" (`TARGET_RISK_MAX_SOLVES = 20`, `TARGET_RISK_MAX_EVALUATIONS = 2000`, `frontier.py:361-362`); "0.0001 percentage points". No portfolio figure is typed anywhere in the document.
- **Target-risk limits (lines 272 to 274) and the earlier low findings.** H5 (both limits stated), H6 ("there is no mix with cash to show", also in the docstring of `target_risk_range`), H8 ("that had the highest average return at that volatility over the period you chose"), H9 (the opener for a failed method), B3 (20 to 70) and the unchecked part of the line ("the calculation reports that this part of the line could not be checked", `Frontier.unchecked_segments`) are all in.
- **The known limitation on an unconfirmed type (line 120)** says what the code does: counted as a stock or ETF for the trading days, a "Could not confirm ..." note, no guessing from the ticker. Line 160 adds that such a selection is annualized with 252.
- **Limitations (lines 293 to 299).** No fees, taxes or trading costs, with the direction ("A real portfolio would have earned less"); survivorship bias, with the direction; simplified model assumptions (mean-variance, historical inputs treated as if they described the future, no return simulation); sensitivity to the period (in-sample, "easier than choosing well in advance"). They say what the footer's new sentence points to, under the same three names.
- **The eight disclosures (lines 305 to 312)** are those of `docs/PLAN.md` section 7, word for word, in the same order.
- **Advice, forecasts, dashes.** Nothing reads as advice or as a forecast; praise of a method is tied to "over the period you chose" or stated as a property of the rule. No em dash, no en dash, no character outside plain ASCII in the file. Checked against the owner's local red lines and style notes (read, not quoted): results carry their conditions and the direction of each bias.

**Formulas.** 21 display formulas and 64 inline ones. None contains a backslash followed by anything but a letter. Mathematically they are what the code does (unchanged in meaning from the full review; the only change is the factor `A` in the two annualized inputs). Rendered two ways for this review:

- **Streamlit's own renderer (KaTeX), which Part 7 will use:** the whole file through `st.markdown` in a scratch page: 85 formulas rendered, 0 errors, no dollar sign or raw command left in the text. The five `formula` attributes through `st.latex`: 0 errors. (A direct KaTeX run in strict mode, as in the full review, was not repeated.) One thing for Part 7: written on one line, as now, the `$$...$$` formulas come out in Streamlit as inline math (small, left-aligned, limits beside the operator), not as centered display formulas. See M3.
- **GitHub itself:** the file as pushed on the branch (`f8d6974` is on `origin/wip/parts-5-6`), opened in the browser. 82 of the 85 formulas render. **Three do not (M1):** in the bullet at line 262 the two asterisks of `\sigma^{*}` are taken as emphasis, so the reader sees "hold a share $y = \sigma^{} / \sigma_T$ *in the maximum-Sharpe portfolio and $1 - y$ in cash. This is the point of the capital market line at your target, with average return $r_f + S_{\max} \times \sigma^{}$*." with the dollar signs and commands as text and the middle in italics. Every other paragraph with several underscores (lines 63, 67, 83, 156, 194, 272) renders correctly, as do the single `\mu^{*}` at line 234, `\sigma^{*}` at line 260 and the two display formulas that contain an asterisk. The risk parity formula with its less-than sign renders correctly. Fix: write the star as `\ast` (`\sigma^{\ast}`, `\mu^{\ast}`), which has no asterisk for Markdown to pair; I rendered that form in Streamlit's KaTeX without error. Worth doing for all five places so a later edit cannot pair two of them.

**Findings in the document.**

- **M1 (medium, quant; fix before the merge, one line).** `docs/methodology.md:262`: three formulas shown as raw text with stray italics on GitHub, in the bullet that explains the mix with cash. Seen on the pushed branch; evidence above.
- **M2 (low to medium; the owner decides).** The document describes screens the app does not have yet: the frontier chart and its markers (lines 228 to 236), the cloud (238 to 244), the capital market line (246 to 254), "The slider in the Comparison tab" (258), "The Data tab shows each asset on its own" (224). The package computes all of them and the text is true of the package, but from this merge the footer sends visitors to this page, and until Part 7 they will read about charts, tabs and a slider that are not on the page they came from. Options: accept it for the days until Part 7; or add one sentence near the top saying which parts arrive with the next version of the app. The owner's own style notes have a rule on naming things before they can be seen, which is why I raise it.
- **M3 (low, for Part 7; app-builder with the quant).** When the Methodology tab renders this file, put each `$$` on its own line (and look at GitHub again after that change) or the formulas will not be displayed as formulas. Also still open from the full review, H7: the "Learn more" keys `var`, `cvar` and `comparison-table` have no matching heading (the headings slug to `1-day-var-95` and `1-day-cvar-95` on GitHub, seen in the page).
- **M4 (low, quant).** Line 104 says the trading days are those "of the stocks and ETFs in your selection". Precisely, they are those of the stocks and ETFs that pass the full-history rule: when the only stock is removed for a late first price, the crypto assets keep every calendar day (reproduced: 731 rows, factor 365, which is consistent). One clause, or leave it.
- **M5 (note).** Line 204 keeps the earlier wording for CVaR ("The average loss on those worst days, the worst 1 in 20 of the period."), which reads correctly there because it follows the VaR section; the app's bubble now says "On the worst 1 day in 20, the loss averaged this much." Two wordings of one definition; Part 7 takes the tab's text from `app/labels.py`, so settle it then.
- **Not verifiable from the code:** "Yahoo Finance's daily closing price for a cryptocurrency is taken at the end of the day in UTC" (line 110) is a statement about Yahoo. I did not verify it and have no reason to doubt it. "Refreshed by hand on the first Monday of each month" is the owner's decision, a promise about a process, not something the code enforces.

## 4. Part 5 small fixes and the data layer

**Part 5 (item 3).** Each fix is in and does what the full review asked:

| Finding | Now | Evidence |
|---|---|---|
| K1 "expected return" in the Maximum Sharpe message | "No portfolio within the cap has an average return above the risk-free rate of 4.15%, so the Sharpe ratio cannot be maximized." (`methods/max_sharpe.py:41`) | seen in the browser under the table; the only difference from `53dcf53` in 206 inputs |
| B1 a dropped frontier point told to nobody | `Frontier.unchecked_segments` (`frontier.py:48`), counted in `refined` for a middle the solver cannot find and for the segments left when the splitting stops | 0 on the example (41 points); two tests force each case |
| D1 a target a hair outside the range | held at the end, at both ends (`frontier.py:497`) | -5e-07 gives target 0.0, all cash, no negative weight; the top plus 5e-07 gives the top; 2e-06 outside raises `ValueError` |
| N6 the relative tolerance in "same portfolio" | `same_weights` with `rtol=0` (`narrative.py:120-122`), used in all three places | read; see T2 for the test |
| T1 the budget not pinned | `test_the_shipped_work_limits_are_the_ones_documented` | fails when 20 becomes 25 |
| The lazy scikit-learn import | unchanged since the full review | a test fails when the import moves to the top of the module |
| The openers | `narrative.py:91-96` | section 3 |

**Data layer (item 4).**

- **The crypto line** (`data.py:164-167`) is added only when a kept crypto asset sits beside other kept assets and at least one voter on the calendar is a confirmed stock or ETF. Synthetic cases through `_package`: a confirmed stock with crypto shows it (523 trading days, no weekend row); crypto with one unknown type does not (731 rows, 208 on weekends; this was D2); an unknown stock with crypto does not, although crypto is then read on that asset's days (the "Could not confirm ..." warning is there instead); crypto only does not.
- **`asset_types` lists only kept tickers** (`data.py:196`): a typo, a late listing and a stock removed for gaps are in `dropped` and not in `asset_types`; keys equal columns in every case I ran, on both sources.
- **The dates note.** "1 date left out: half or more of your stocks and ETFs had no price on it (prices existed for: S3)." and, when every voter is crypto, "1 date left out: half or more of your assets had no price on it (prices existed for: C1)." Both produced here; plural forms are in the tests.
- **The refresh script** (`scripts/refresh_snapshot.py:14-21`) asks for ten years counted as `saved_prices` counts them, plus 14 days. It has not been run: `data/snapshots/preset_prices.csv` and `data/snapshots/risk_free.csv` are byte-identical to `78cc898` (same SHA-256, from the commit and in the working tree; `git diff --stat 78cc898 f8d6974 -- data` is empty). The committed file passes the new test with 5 days to spare. The second half of D3 (the script checking its own output with `saved_prices` before it writes) was not done; the new test on the committed file catches a bad refresh at the next test run instead, which is enough.
- **D5** (the comment on `PriceData.dropped`) is fixed. **D1** stays as the owner decided (known item, stated in the methodology). **D4** (the saved 10-year window starts one row later than Yahoo's) goes away at the next refresh.

## 5. App fixes (item 5)

| Finding | Now | Evidence |
|---|---|---|
| A1 the selection forgotten after a state without results | A plain session key, `po-methods`, written only in the checkboxes' callback; the boxes are set from it before they are drawn (`selection.py:24-50, 62-65`) | browser: unticked, cap warning, back, still unticked. Four tests (cap warning, empty selection, wrong dates, too little history) |
| A4 zero methods reachable | The callback refuses the untick that would leave none, and an empty stored selection goes back to all five | browser: two clicks in one tick leave one method on, disabled, with the caption |
| A3 the answer card justified in a narrow column | Container queries at 23em on the answer card, notices, method notes and footer (`style.css:35-52`); the 640 px switch for body text is gone | section 1, the table of characters per line |
| A6 no footer on an unexpected error | Header, educational line and footer are drawn first, the results into a container between them (`Home.py:86-92`) | browser, forced error: both present, redacted box after the footer |
| A7 "252" typed in the app | The caption is the package's sentence (`sidebar.py:215`) | browser: 365 for crypto only, 252 otherwise; a test fails if "252" or "365" appears in `sidebar.py` |
| A8 the Period help | "How much price history to learn from, up to the most recent prices the app has; the exact dates are shown above the results. Pick exact dates to compare two different periods." | read; true for the saved example and for live prices |
| A9 the CVaR bubble | "On the worst 1 day in 20, the loss averaged this much." | accurate for the historical method at 95%: the code averages the days at or below the 5% quantile (`metrics.py:142-144`), which are the worst 1 in 20 days of the period |
| A9 the stray tab stop | The heading anchors are hidden with `display: none` (`style.css:55-58`) | browser: not a tab stop any more; see V2 |
| A5 a negative zero in a cell | `labels.percent` and `labels.number` (`labels.py:30-35`), used by every table cell and the rate caption | my own run of 406,020 values, including every tie I could build: 0 negative zeros with one or two decimals; `percent(v, 1)` equals `narrative.format_percent(v)` for all of them (it is the same expression) |

One by-product, not a defect: with two decimals the new formatter rounds exact ties correctly where the old `"{:.2%}"` multiplied by 100 first (-0.29995 printed "-30.00%" before and prints "-29.99%" now). Real figures are never exact ties; no figure of the example changed (4,340 cells were compared in the earlier review, and the app tests compare every cell with the package).

**The alignment rule, judged (V1, for the owner's eye, not a defect).** The rule in `CLAUDE.md` is: justified, except left "in cards and other narrow columns (roughly under 45 characters per line)". The build follows it by measuring each block in its own font size, so on a phone the footer (13 px type, 49 to 59 characters per line) and the method notes (14 px type, about 46 to 56) are justified, and the answer (larger type, 31 to 37) is left. That is the rule as written. What the owner should look at on his own phone is the method note: its first line starts with the dot and the bold method name, holds 39 characters at 390 px and shows wide gaps. If he prefers a phone with nothing justified, raising the threshold for the notes and the footer (for example to 30em) does it in one line; no hyphenation was visible in the lines I saw, so the gaps are closed only by spacing.

**V2 (note).** In Chromium the first Tab out of the sidebar lands on the scrolling main region (the browser makes a scrollable region focusable when nothing in it has focus), and the second on the first checkbox. In the empty state the stops are the region, then the two footer links. The stop is the browser's and nothing in this change creates it (the stylesheet change only hides the anchors); the "Link to heading" stop the earlier review reported is gone. Nothing to fix now; worth one look in the owner's own browser.

**Still open from the earlier review, not part of this round:** A2 (once the cap slider is touched, a smaller selection opens on the cap warning; I met it again here: two crypto assets after a cap of 45%), A10 (the out-of-date screenshot), A11 (no size limit on the caches).

## 6. The footer sentence and hard line 8 (item 6)

The sentence is on the page exactly as the owner wrote it, with "methodology" linking to `https://github.com/Jluiscb100/portfolio-optimizer/blob/main/docs/methodology.md` in a new tab, in every state I saw and in every state the tests run (results, cap warning, empty selection, wrong dates, too little history, no usable ticker, an unexpected error). `METHODOLOGY_URL` is `None` (`labels.py:17`), and no "Learn more" link is on the page.

Against the eight disclosures of `docs/PLAN.md` section 7, the footer now reads:

| | Disclosure | In the footer |
|---|---|---|
| 1 | Education only; not advice or a recommendation | "For education only. This is not investment advice or a recommendation to buy or sell any security, and the example stocks only illustrate the methods." |
| 2 | No responsibility | "The author accepts no responsibility for how this tool is used or for decisions made with it." |
| 3 | Past performance | "past performance does not guarantee future results" |
| 4 | Hypothetical and in-sample; not a forecast | "Results are hypothetical and computed on past data" ("not a forecast" is in the Average return definition and in the linked document) |
| 5 | Third-party data, errors or delays | "Prices from Yahoo Finance via yfinance (unofficial), which may contain errors or delays." |
| 6 | No fees, taxes or transaction costs | "Figures ignore fees, taxes and trading costs" |
| 7 | Survivorship bias | "include only assets that still trade today (survivorship bias)" |
| 8 | The model assumes the past represents the future; sensitive to the period | "rest on simplified model assumptions described in the methodology" (by reference: the linked document spells out both halves under "Simplified model assumptions" and "Sensitivity to the period", and lists all eight in full) |

**My reading: yes, hard line 8 and section 7 are met from this merge on.** All eight are in the footer in short form, which is what the hard line asks of the footer, and the full text is one click away in the document the footer names, which is where the owner decided it lives until the Methodology tab exists. Two things follow from that arrangement:

- The link points at `main`. Until the merge is pushed it answers 404 (the file is only on the work branch today). The orchestrator should open the link from the deployed page right after the merge.
- The full text is on GitHub, not in the app, until Part 7. That is the owner's decision of 30 Nov, and it is his hard line; I flag it only so the Part 7 review checks that the tab takes over and `FOOTER_METHODOLOGY_HREF` is switched.

## 7. Hard lines and repo hygiene

- **1.** No `streamlit` import under `src/optimizer/` (the word appears once, in the package docstring). After running estimators, metrics, frontier and narrative from the extracted source in a clean process, `streamlit` is not in `sys.modules`.
- **2.** No figure is typed on screen: the annualisation caption is the package's sentence filled from the factor, and a test fails if "252" or "365" appears in `app/components/sidebar.py`. The only arithmetic added in `app/` is formatting (`labels.percent`, `labels.number`).
- **3.** No new data source. My own download for section 2 was Yahoo through `yfinance`, kept outside the repo.
- **4.** `git ls-files context` lists 0 files; `git check-ignore context` confirms the folder is ignored. No seven-word sequence is shared between any text file under `context/` and the changed code, tests or `docs/methodology.md`; `docs/CONTRACTS.md` shares two, both the list of file names in the package layout, already on `main`.
- **5 and hygiene.** No email address, private path, key or token in the 29 changed text files (the words "secret" and "token" appear only as prose in the reviews and as Python's `tokenize` in a test).
- **6.** Every color literal in `app/` and `.streamlit/config.toml` is in the palette; the two `rgba(26, 26, 36, ...)` shadows are the ink color with transparency and `rgba(0,0,0,0)` in the chart theme is transparent. No less-than sign in `app/assets/style.css`. The two `@media (max-width: 640px)` blocks that remain hold no text alignment.
- **8.** Section 6.
- **9.** I ran read-only git only.
- **G1 (low, orchestrator; before the merge). A browser tool's by-product is tracked on the branch.** `.playwright-mcp/page-2026-11-30T13-50-43-816Z.yml` was added in checkpoint `b3705ae` and would go to `main` with the merge (it shows as a folder in the repo on GitHub). It holds a seven-line page outline, nothing private, but it is not part of the showcase and the folder fills with more of the same on every browser check: my own session left its snapshots there, which I moved out to my scratch folder, so the tree is as I found it. Take the file out of the tree and add `.playwright-mcp/` to `.gitignore` (the orchestrator's git, not mine).

## 8. `docs/CONTRACTS.md` against the code, for what changed

Matches: `Inputs.periods_per_year: int = 252` with its comment; `build_inputs(prices, rf, max_weight, covariance="sample", asset_types=None)`; `annualization_factor(asset_types) -> int` with the rule as coded; `annualization_note(periods_per_year) -> str`; `PriceData.asset_types` (kept tickers in column order, saved data "equity", `{}` for the empty result); the calendar paragraph; `Frontier.unchecked_segments` and its meaning; `target_risk_portfolio` (held at the end within 1e-6, 20 steps or 2,000 evaluations); `saved_prices` raising when no ticker is given; `format_percent`; `one_sentence_answer`.

Mismatches, all wording (C2, low, orchestrator):

| Contract says | Code |
|---|---|
| `Frontier` lists `unchecked_segments` before `methods` | It is the last field, with a default of 0 (`frontier.py:44-49`); matters only to someone building a `Frontier` by position |
| Nothing on `asset_statistics`, `check_returns`, `expected_returns` and the two covariance functions | Each now takes `periods_per_year` with a default of 252 (`estimators.py:70-99, 165-167`). The instruction that the Data tab must pass `inputs.periods_per_year` is in the module docstring of `app/labels.py:3-5`, an odd place for it; the contract is where the app-builder will look. See T3 |
| `build_inputs`: "asset_types: PriceData.asset_types" | Also: 365 needs every column typed; a column without a type gives 252 (in the docstring only) |
| `annualization_note` | Raises `KeyError` for a factor other than 252 or 365 |
| `app/components/`: "sidebar, cards, tabs" | `answer`, `page`, `selection`, `sidebar`, `table`; `app/cache.py`, `app/labels.py` and `app/assets/style.css` are not in the layout |
| `PriceData.dropped`: "(missing data, no full history, not US-dollar)" | Also tickers of a type that is not accepted |
| Still open from the full review (C1): `short_period_note` "under one year"; `solver.py` "for minimum variance and maximum Sharpe"; `efficient_frontier` "raises OptimizationError only if ..." | 350 days from the first to the last return; also every frontier and target-risk solve; also `InfeasibleCapError` |

## 9. Tests

**What I ran** (all in a copy outside the repo, with the repo's own environment; all before the quiet window):

| Check | Result |
|---|---|
| The whole suite with the test files in reverse order, every socket connection and name lookup that is not loopback refused and logged | 1111 passed in 68 s; 0 attempts logged. The same count as in the normal order, so no test depends on another |
| `test_app_smoke`, `test_data`, `test_note_presentation`, `test_package`, `test_metrics` again with, in addition, every proxy variable pointed at a counted dead listener (libcurl, which `yfinance` uses through `curl_cffi`, does not go through Python's sockets) and a log of network libraries being imported | 285 passed; 0 connections, 0 lookups, 0 proxy hits. `curl_cffi`, `requests` and `urllib3` are imported once, when a test module imports `yfinance` to replace its functions; nothing is sent |
| `ruff check` and `ruff format --check` on the copy | "All checks passed!", every file already formatted |
| 51 single changes that break one thing each, each followed by the test files that should notice | below |

The block was checked first: with it loaded, a connection to an outside address and a lookup of an outside name both raise.

**Caught** (failing tests in brackets; the test named is the one that fails alone or first).

- *Annualisation.* The app drops the asset types in `cache.inputs_for` (1) or passes none from `Home.py` (1): `test_the_annualization_follows_the_asset_types[365]`. 365 for a mixed selection, `any` instead of `all` (8, in `test_metrics.py` and the app's mixed case). An empty map counted as crypto (2). An unknown type counted as crypto (3). A column without a type still given the rule (1). The caption typed again (2) or always fed 252 (1). `asset_statistics` (1), Ledoit-Wolf (1), the average (2), the sample covariance (2) or the volatility floor (1) ignoring the factor. `Inputs.periods_per_year` not recorded (5). The 365 caption reworded (1).
- *Footer and frame.* The owner's sentence removed (8) or reworded (7); the link opening in the same tab (8), losing `rel="noopener"` (8) or pointing elsewhere (8): `test_the_educational_line_and_the_footer_show_in_every_state` in its six states (results, cap warning, empty selection, wrong dates, too little history, no usable ticker) plus `test_the_frame_stays_after_an_unexpected_error`. The footer drawn after the results, so missing on an error (1). The educational line drawn after the results (4). A `METHODOLOGY_URL` set, so "Learn more" appears (5).
- *Selection.* Read from the widgets again, so reset after a state without results (6); the boxes not set from the stored selection (5); the callback no longer refusing the last untick (1); that and no fallback, so zero methods can show (2).
- *Formatting.* `percent` printing a negative zero (3), `number` (1), the table cells formatting by themselves (1).
- *Data.* The crypto line back in a crypto-only selection with an unknown type (1), unknown voters counted as confirmed (1): `test_crypto_line_not_shown_when_only_unknown_types_set_the_calendar`. `asset_types` listing dropped tickers (1). The refresh script without its margin (1). The dates note always in the stocks wording (3).
- *Part 5.* A target a hair outside no longer held (11); the Maximum Sharpe message back to "expected return" (1); `unchecked_segments` always 0 (3) or not counting the segments left at the stop (1); the opener for a failed method reworded (4); the budget changed from 20 to 25 (1); scikit-learn imported at the top of the module (1).
- *Styling and copy.* The 640 px switch put back in place of the container query (1); the heading anchors shown again (1); the CVaR definition back to the old wording (1).

**Not caught by any test.**

| | Change | Why it matters | Owner |
|---|---|---|---|
| T1 | The asset types left out of the key of `cache.results` or of `cache.answer` (the parameter renamed with a leading underscore, which Streamlit does not hash) | The brief asked for the types in both keys, and they are; nothing holds them there. It bites only if the same prices arrive with different types in one process, for example a crypto pair whose type lookup failed once and worked after the price cache expired with no new price: the page would keep the 252 figures under a 365 caption, or the reverse | app-builder |
| T2 | `same_weights` back to numpy's default relative tolerance | `test_same_portfolio_means_every_weight_within_the_stated_tolerance` moves weight from a large holding to a small one, and the small one fails the comparison with or without the relative part, so the test passes either way. Moving it between two large holdings would bite | quant |
| T4 | The sentence's inputs built without the types in `cache.answer` (the results still with them) | The sentence takes its figures from the results, so the wording is the same in the cases the tests run; it could differ only in the rare "nothing beats cash" and "because the cap sets the weights" branches. By design both calls go through `inputs_for`, which is what protects it | app-builder |
| | The footer hidden by a style rule in one state | The tests read the page's markup, not its pixels; only the browser step sees this | (limit of the method) |
| | The rate caption formatting the rate by itself instead of through `labels.percent` | No visible difference: the saved rate cannot be negative | none |

**T3 (for Part 7, app-builder with the quant).** `asset_statistics(returns, rf)` without the third argument silently uses 252, also for a crypto-only selection (I ran it: 42.06% where the methods use 50.62%). Nothing calls it from `app/` yet. The full review suggested making the argument required; it has a default instead, and the reminder is a docstring in `app/labels.py`. When the Data tab is built, either make the argument required or add a test that the tab's figures equal the table's for a crypto-only selection.

Also true of the tests as they are: the app's crypto test compares the page with the package itself, so a wrong factor inside the package is caught by `tests/test_metrics.py`, not by the app tests (as it should be), and `test_no_other_252_or_365_in_the_package` tokenizes the package for stray constants.

## Verdict: PASS for merging `wip/parts-5-6` at `f8d6974` to `main`, with two small things to do in the merge itself

**The code, the app and the data layer pass as they are.** Every owner decision in the log is built as decided. With defaults every result is bit for bit what the full review judged; a crypto-only selection is annualized with 365 in the table, the sentence and the caption and nowhere with 252, and my own figures equal the page's; mixed, unknown and empty stay at 252. The footer carries the owner's sentence in every state, also after an unexpected error. The selection survives, zero methods cannot be reached, narrow text aligns by its own width. Nothing I tried produced a wrong number, a traceback or anything private on the page. Lint is clean, 1111 tests pass in reverse order with the network refused, and 45 of 51 deliberate breakages are caught; the six that are not are listed, and none hides a defect that exists today.

**`docs/methodology.md` passes on content:** the three passages the full review failed are now true of the code, as are the annualisation paragraph, every quoted note, every number, the sentence section, the limitations and the eight disclosures. **One bullet renders wrongly on GitHub (M1)**, which is where the footer sends the reader. It is a one-line change to the document and needs no new review round: the orchestrator can confirm it by opening the file on the branch on GitHub. Merging `f8d6974` byte for byte would publish nothing false, only that bullet with its formulas as raw text; I recommend fixing it in the same push.

### To do before or in the merge

| | Where | What | Owner |
|---|---|---|---|
| M1 (medium) | `docs/methodology.md:262` | On GitHub the two asterisks of `\sigma^{*}` pair up as emphasis: three formulas show as raw text and half the bullet is in italics. Write the star as `\ast` (in all five places: lines 232, 234, 260, 262, 268) and look at the branch page again | quant |
| G1 (low) | `.playwright-mcp/page-2026-11-30T13-50-43-816Z.yml` | A browser tool's by-product is tracked and would go to `main`; remove it from the tree and ignore the folder | orchestrator |
| | after the push | Open the footer's "methodology" link from the deployed page (it answers 404 until the file is on `main`); the owner reboots the app on Streamlit Community Cloud as decided, since a running app keeps the old package and the new `app/` imports names the old package does not have | orchestrator, owner |

### Can wait for Part 7

| | Where | What | Owner |
|---|---|---|---|
| M3 | `docs/methodology.md`, Part 7's tab | In Streamlit the one-line `$$...$$` formulas render as inline math, not as display formulas; H7 (three "Learn more" keys without a heading) is still open | app-builder, quant |
| T3 | `src/optimizer/estimators.py:165-167`, `app/labels.py:3-5` | `asset_statistics` defaults to 252; the Data tab must pass `inputs.periods_per_year`, and nothing enforces it | app-builder, quant |
| T1 | `app/cache.py:73-76, 92-100` | No test fails when the types leave a cache key | app-builder |
| T2 | `tests/test_narrative.py:365-386` | The same-weights test does not notice the relative tolerance coming back | quant |
| T4 | `app/cache.py:102-103` | No test fails when the sentence's inputs are built without the types | app-builder |
| N1 | `src/optimizer/data.py:140-148, 196`, `estimators.py:52-62` | Crypto left alone after every stock was removed for gaps is annualized with 365 on stock trading days (synthetic input only) | data-engineer, quant |
| M4, M5 | `docs/methodology.md:104`, `:204` | "the stocks and ETFs in your selection" (those that pass the full-history rule); two wordings of the CVaR definition | quant |
| C2 | `docs/CONTRACTS.md` | Seven wording mismatches, section 8 | orchestrator |
| V2 | the browser | The scrolling main region is one tab stop between the sidebar and the first checkbox in Chromium | app-builder, a look only |
| | earlier reviews | A2, A10, A11 and D4 are unchanged | as listed there |

## What the owner should decide

1. **M2: the methodology describes screens the app does not have yet** (the frontier chart, the cloud, the capital market line, the target-risk slider "in the Comparison tab", "the Data tab"). From this merge the footer links to it. Accept that until Part 7, or add one sentence near the top saying which parts arrive with the next version.
2. **V1: justified text on a phone.** The footer and the method notes are justified at 390 px because their lines hold about 45 characters or more, which is the rule as written; the first line of a method note (39 characters, after the dot and the bold name) shows wide gaps. Keep, or left-align those two blocks on phones (one line of CSS).
3. **Hard line 8.** My reading is that the footer's short form of all eight disclosures plus the linked document meets it until the Methodology tab exists (section 6). It is his line to read.
4. **Still open from the earlier review: A2.** After the cap slider is touched, a smaller selection opens on the cap warning (two crypto assets after a 45% cap, seen again here). Accept, or raise a chosen cap that became infeasible to the minimum and say so.

## Verified, read only, not verified

**Verified by running:** the browser step (section 1); every default result against `53dcf53` in separate processes, as bytes (section 2); the crypto-only figures with my own download and numpy; the annualisation rule on twelve type maps, both estimators; the downstream figures at 365; the data-layer cases through `_package` on made-up prices; the formatters on 406,020 values; the methodology rendered by GitHub and by Streamlit; the suite in reverse order and the app and data tests under a network block; 51 breakages; lint; the hard-line searches and the comparison with the local-only material.

**Read only:** the test files themselves (I ran them and broke the code under them; I did not review each new test line by line); `docs/CONTRACTS.md`; the owner's local red lines, style and voice notes (to judge wording; nothing quoted or copied).

**Not verified:**

- A real phone, a browser other than Chromium, the deployed page, Yahoo's lookups from Streamlit Community Cloud (how often a type comes back unknown there decides how often a crypto-only selection falls back to 252).
- In the browser: exact dates and the "wrong dates" state, a period under one year, the Ledoit-Wolf option, a rejected ticker. The app tests and the note tests run all four.
- The formulas in KaTeX's strict mode directly (the full review did that on the earlier text; here they were rendered by Streamlit's KaTeX with no error). The browser tool refused to load KaTeX from a CDN into a blank page, so I used the installed Streamlit instead.
- The footer's link target on `main` (it does not exist until the merge).
- The statement about Yahoo's crypto closing time in UTC (`docs/methodology.md:110`).
- The refresh script against real Yahoo (it was not run; the saved files must stay as they are until the owner's monthly refresh).

---

# Follow-up change review · 30 Nov 2026 · `675daa6`

Level: change review. Scope: `git diff f8d6974 675daa6` on `wip/parts-5-6` (HEAD and `origin/wip/parts-5-6` are both `675daa6`; GitHub shows the same commit with its check green). It answers M1, G1, M2 and V1 of the review above. Files this review changed: this section and one entry in `docs/STATUS.md`. Code was only changed in a copy in my own scratch folder. Git: read-only commands only (`status`, `diff`, `log`, `show`, `ls-files`, `ls-tree`, `check-ignore`, `rev-parse`, `hash-object`, and `archive` to a folder outside the repo).

## Verdict: PASS for merging `675daa6` to `main`

Nothing to do before the merge. One low item for the owner's eye (P1) and two notes.

## A. `docs/methodology.md`

**On GitHub** (Chromium, the branch page at `675daa6`, read top to bottom). 85 formulas in the source (21 display, 64 inline) and 85 rendered on the page (21 as display formulas), 0 render errors. Outside the formulas the page text holds no dollar sign and no backslash, so nothing shows as raw text. No italics anywhere (0 emphasis elements); 32 bold spans against 32 in the source, all intended lead-ins; 35 headings against 35; lists of 4, 4, 2, 3, 6 and 8 items against 15 bullets and 12 numbered lines in the source; no heading or list marker left as text. The six stars (source lines 234, 236, 262, 264 twice, 270) all show as a raised star: the frontier formula and its sentence, "your target", the "Below" bullet (both formulas, upright text between them, which is where M1 was) and the fully invested formula. **M1 is fixed.**

**Bytes.** 27,816 bytes, every one of them a line feed or printable ASCII (32 to 126): no bell character, no other control character, no carriage return in the committed file. Each star is a real backslash followed by `ast`. No asterisk inside any formula. No backslash followed by anything but a letter. The working file equals the committed one (same SHA-256).

**In Streamlit's KaTeX.** The file through `st.markdown` in a scratch page on the installed Streamlit (port 8742, stopped): 85 formulas, 0 KaTeX errors, no dollar sign or backslash left in the text, six formulas show the star.

**The new sentence.** Line 3, exact: "Some sections describe charts and tabs that arrive in the next version of the app." It is the first paragraph under the title, on GitHub and in Streamlit. It reads naturally; it comes one paragraph before the page says what it is, which is fine for a notice. **M2 is answered as the owner decided.**

## B. The phone rule in the browser

Chromium, a fresh copy of the app from the tree at `675daa6` on port 8741 (stopped; no listener on 8730 to 8750 afterwards). Real viewport widths. Computed alignment and hyphenation read from every paragraph of the main column, with screenshots at 1400, 800 and 390 px (top, bottom, empty state, cap warning, an open info bubble).

| Width | Answer | Method note | Footer (both paragraphs) | Notice (cap warning) | Data line, educational line |
|---|---|---|---|---|---|
| 1400 px, sidebar open | justified, 800 px | justified | justified | | left |
| 1200 px, sidebar open | justified, 681 px | justified | justified | justified (48.7 em) | left |
| 800 px, sidebar open (main column 458 px) | **left**, about 36 per line | justified, about 48 | justified, 54 to 66 | | left |
| 641 px | justified, about 43 per line | justified | justified | | left |
| 640 px | **left** | **left** | **left** | | left |
| 390 px | left, about 31 per line | left | left | left | left |

- **At 390 px** every paragraph is left-aligned with hyphenation off (`hyphens: manual`, as the owner confirmed): header subtitle, data line, educational line, answer, highlight note, method note, both footer paragraphs including the disclosures sentence, and the cap warning with its detail line. No wide gaps anywhere (seen in the screenshots). The page does not scroll sideways (page width equals the viewport at every width); the table scrolls inside its frame.
- **Across 640 px** the footer, the method note and the answer flip: justified with hyphenation on at 641, left with hyphenation off at 640.
- **The sidebar** is left-aligned at every width, including its own cap notice; the phone rule does not reach it.
- **Hyphenation.** Forcing `hyphens: auto` at 390 px changes no line break in this Chromium (it did not hyphenate in the earlier review either), so the visible effect of `manual` on a real phone browser is not something I could see; the computed value is what the rule says.
- **The rest of the page** is as the last review saw it: the violet to blue band, Space Grotesk and Inter loaded, page language `en`, the five dots in the fixed colors, right-aligned figures, the light-fill highlights, the selector, an info bubble opening on a click at 390 px, no console error or warning. One thing moved, P1.

## C. The stylesheet and its tests

- No less-than sign in `app/assets/style.css`.
- The phone rule (`style.css:648-652`) has the same selector as the justified default (`:15-19`) and comes after it and after the container rule, inside the existing 640 px block, so it wins at equal specificity; measured, not only read (table above). Its selector starts at `.stMainBlockContainer`, so the sidebar is outside it. Inside the main column it also reaches the widget labels ("Methods to compare", the checkbox labels), which the default rule already reached; they are single lines, so nothing shows.
- In a copy, each of these makes a test fail: the phone rule removed, the phone rule set to justify, its `hyphens: manual` removed, the block's threshold changed to 480 px, a justifying rule added after the block, a more specific justifying rule for the footer added (all `test_body_paragraphs_are_justified_on_desktop_only`); the container rule removed (`test_narrow_text_aligns_left_by_its_own_width_not_the_screens`). 7 of 7 caught.

## D. Checks

`uv run ruff check`: all checks passed. `uv run ruff format --check`: 46 files already formatted. `uv run pytest`: 1112 passed. `git ls-files context`: empty. `git ls-files .playwright-mcp`: empty, and the folder is ignored (`.gitignore:12`): **G1 is fixed.** No private path and no email address in the eight changed files. `data/snapshots/preset_prices.csv` and `risk_free.csv` are the same blobs at `78cc898`, at `675daa6` and in the working tree (`git diff --stat 78cc898 675daa6 -- data` is empty). The working tree is clean apart from this review's two files; my browser by-products were moved out of `.playwright-mcp/` to my scratch folder (the one older local file there is not mine and is ignored).

## E. Merge readiness

`git diff 78cc898 675daa6 --stat`: 58 files, all under `.claude/agents/`, `.streamlit/`, `app/`, `docs/`, `scripts/`, `src/optimizer/`, `tests/`, plus `.gitignore` and `CLAUDE.md`. The only binaries are the 13 screenshots in `docs/screenshots/` (3.1 MB together, kebab-case names). No scratch file, no log, no browser by-product, nothing under `context/` or any private path. **Nothing on the branch should be held back from `main`.**

## Findings

| | Where | What | Owner |
|---|---|---|---|
| P1 (low; the owner's eye, not a blocker) | `app/assets/style.css:648-652` over `:587-592` | On a phone the empty state ("Pick at least one asset") now has its heading centered and its sentence left-aligned; before this change both were centered. The phone rule has the same specificity as `.stMainBlockContainer .po-empty p` and comes later. It follows "everything aligns left" for the paragraph, but the heading above it stays centered. Reproduce: clear all assets, 390 px. Either left-align the heading there too, or keep the sentence centered on phones | app-builder, after the owner's word |
| P2 (note) | `tests/test_app_smoke.py:1268-1269` | The order check finds the phone rule by its body text, which is the same text as the container rule's body (`style.css:47-49`), so it compares against line 47, not line 649. The effect is a stricter check than its comment says (any justifying rule after the container rule fails), and all seven breakages were caught | app-builder, when next in the file |
| P3 (note; not from this change) | the comparison table, desktop | At 1400 px with the sidebar open the table is 945 px in a 929 px frame, so the fifth column is cut at the right edge and the table scrolls 16 px inside its frame. The stylesheet outside the 640 px block is unchanged, so this was already so | app-builder, a look |

## Not verified

A real phone and any browser other than Chromium (Safari and Android Chrome hyphenate and justify differently); the deployed page; the footer's link target on `main` (it exists only after the merge). The items the review above lists as open for Part 7 were not looked at again.
