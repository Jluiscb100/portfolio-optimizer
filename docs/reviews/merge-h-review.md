# Merge H so far: change review (Part 11)

Reviewer, 4 Dec 2026. Branch `wip/corrections-3`, commits `d375ad8..3e975a4`. Bounded change review: only what changed and what it affects. No browser pass (it runs once on the final version, after the owner's decisions).

## Verdict: FAIL

One blocking finding: a test is red at `3e975a4`. Everything built checks out against Part 11, and the T13 recomputation agrees with the package to every digit shown. Once finding 1 is fixed, the rest are low-ranked and none of them blocks a PASS.

## Findings, ranked

1. **Blocking. `tests/test_app_tabs.py::test_the_empty_state_message_is_centered_at_every_width` fails at `3e975a4`** (74 passed, 1 failed). Cause: commit `3e975a4` moved the T04 block (`.po-swipe__narrow` and its `@media (max-width: 640px)`) from near the end of `app/assets/style.css` to line 731, ahead of the `.po-empty p` rule. The test finds "the phone block" with the greedy pattern `@media \(max-width: 640px\) \{(.*)\n\}\n`, which now runs from that early media query to the file's last `}` and takes in the desktop `.po-empty p` rule. The stylesheet itself is right: parsed rule by rule, no `.po-empty p` selector sits inside a 640 px media query (only `.po-empty, .st-key-po-empty-assets`, as before). At `117ae95` and `5a8e470` the same pattern gives False; at `3e975a4` it gives True. So this is a brittle test, not a styling regression, but `main` needs green tests. Owner: app-builder (fix the test so it reads each phone block on its own, for example with the `rules()` parser of `tests/test_app_phone_tables.py`). The STATUS entry "test_app_tabs.py 75 passed" was written at `5a8e470`, before the move, so it no longer holds at HEAD. Reproduce: `uv run pytest tests/test_app_tabs.py::test_the_empty_state_message_is_centered_at_every_width`.
2. **Low. The T01 position rule only checks media queries written exactly as `max-width: 640px`.** `test_nothing_is_hidden_on_phones_by_position` catches the old rule and a positional rule on any other table at 640 px (both checked by mutation). A positional `display: none` under another breakpoint (tried: `max-width: 600px`) passes unseen. The table test (`test_at_phone_width_every_tables_headers_match_its_columns`) does catch a hidden header that no position selects (tried: `.po-table--covariance thead th` hidden at 640 px; the test fails). It covers the tables on the example page only (at least 8). That is adequate for T01 as written. Widening `PHONE` to any `max-width` media query would close the gap. Owner: app-builder.
3. **Low. Two points in `docs/answer-forms-t03-t06.md` change the owner's words but are not among its numbered questions.** (a) The tie template "Tied, all below 1 USD" drops "the" ("money grows less", where the owner wrote "the money grows less") even below 1 USD, where the proposal otherwise keeps his words. (b) T06 counts "the ticked ones with a result" ("All 4 methods" after "4 could be computed"), where Part 11 says "the count follows the ticked methods". The proposal's reading is the sounder one, but it should go to the owner as a question. Owner: quant.
4. **Low. The docstring of `test_growth_per_year_on_the_example` says the compound rate is above the average return "for some methods".** On the example it is above for all five (see T13 below). Owner: quant.
5. **Low. `test_the_methodology_says_the_figures_of_its_average_and_growth_example` reads `docs/methodology.md` with `read_text()` and no encoding.** It passes here and on Linux CI, but every other reader in the suite passes `encoding="utf-8"`. Owner: quant.
6. **For the owner (already logged as pending): the quant's own methodology paragraph** ("So a year is counted as P daily returns ... it can also come out slightly higher ...") is text beyond the approved T13 wording. It is accurate (verified below) and has no em dashes.

## Built items

- **T01.** The Name header now carries the class `po-table__name-head`, and both rules (desktop alignment and the phone hide) target that class. `nth-child` is gone from them. New `tests/test_app_phone_tables.py`: 3 passed. Mutation checks: with the old `th:nth-child(2)` put back, the position test fails. A positional rule on the Returns table at 640 px also fails it. A non-positional header hide on the covariance table fails the table test. Limit: finding 2. `test_app_data.py`: 21 passed.
- **T04.** `swipe_hint()` sends both wordings, `po-swipe__wide` "Scroll the table sideways to see the other methods." and `po-swipe__narrow` "Swipe the table to see the other methods.", word for word as Part 11. The scroll-timeline rule now sits only in `@supports (animation-timeline: scroll())`, with no width query. The frame's `scroll-timeline-name: --po-table` was already declared at any width, so the hint opens only while a frame overflows. Without scroll timelines the hint stays hidden, as before. Both wordings are pinned in `test_app_smoke.py` and `test_app_tabs.py`. The look (993 to 1100 px with the panel open) is for the browser pass.
- **T05.** The message now begins `A cap of {x} cannot be met with {n} assets: the weights would add up to {y} at most.` and the rest is unchanged. It is pinned at 8%, 11% and 18% (`test_methods.py`: 366 passed). No other copy of the old wording is left in `app/` or `src/`.
- **T07.** `page.last_price_notes(data.end, date.today())` adds `The last price is today's and may not be a closing price yet.` to the page's data notes only, not under the asset box. `data.end` is the last price date (`_package` sets it from the cleaned index, made timezone-naive and normalized), not the requested end. `test_app_last_price.py`: 2 passed. **Server date against exchange date.** The Cloud's `date.today()` is the UTC date:
  - US stocks while the market is open (13:30 to 21:00 UTC): Yahoo dates the live bar with the New York date, the same as the UTC date. The note shows, correctly.
  - After the close until UTC midnight (about 20:00 to 24:00 UTC): the note shows although the price is now a close. It says "may", so it is over-cautious, not wrong.
  - From UTC midnight to New York midnight: UTC is a day ahead, so a close is not called today's. Correct.
  - Crypto: Yahoo's daily crypto bar is the UTC day, so the note shows exactly while that bar is open. Correct.
  - A US-listed stock never has a bar dated after the UTC date. So the note cannot miss a live intraday price on this app's assets (US-dollar stocks, ETFs and crypto). Only a non-US exchange opening before UTC midnight could make it miss, and the app does not serve those.
  - The cache key carries the end date, so a new UTC day fetches again.
  - The note never shows on the saved example (it ends on 27 Nov). It would show on the day of a snapshot refresh only if the refresh ran during trading, which the refresh routine should avoid anyway.

  Nothing here matters enough to change.
- **T12.** The frontier points table prints volatility with two decimals (`VOLATILITY_DECIMALS = 2`), while the hover box keeps one. On the example frontier (41 points), one decimal repeated a value 6 times (`12.2, 12.2, 12.2, 12.3, 12.3, ...`). With two decimals nothing repeats (`12.22, 12.23, 12.24, 12.27, ...`).
- **T16.** `.po-back-top` margin becomes `0.4rem 0 0.5rem`. CSS only; for the browser pass at 1440 px.
- **T13, package.** `metrics.growth_per_year(growth, periods_per_year)` = `(W_T / W_0) ** (P / T) - 1`, with `T = len(growth) - 1` and `P` the inputs' periods per year. It is in `docs/CONTRACTS.md`, and it is not a Streamlit import.
- **T13, Returns row.** "Growth per year (compound)" sits under "Ending value of 1 USD" (pinned in `test_app_returns.py`: 25 passed). Its "i" matches Part 11 word for word: "How fast the money actually grew each year, known as the compound annual growth rate (CAGR). It can be lower than the average return, and even negative, when the swings are large." Its Learn more goes to `?tab=methodology#growth-per-year-compound`, and the methodology has the heading `### Growth per year (compound)`. The tab takes `P` from `annualization_factor(view.types)`. That is the same factor the inputs were built with (pinned for 252 and for 365). The row has no highlight. Desktop first column: `min-width` and `max-width` are both 16rem now (for the browser pass).
- **T13, methodology.** "It is not a compound annual growth rate." is removed. The new subsection has the formula and the quant's paragraph (finding 6). The owner's paragraph is there word for word: "Average return and growth are not the same number. If a portfolio gains 50% one year and loses 50% the next, its average return is 0%, but 1 USD became 1.50 USD and then 0.75 USD. The larger the swings, the wider that gap. That is why a portfolio can show a positive average return and still end the period with less money than it started with."
- **T13, independent recomputation.** Own code (`pandas.read_csv` of `data/snapshots/preset_prices.csv`, the ten tickers, the window from the last date (27 Nov 2026) minus 5 years with `DateOffset`, so 29 Nov 2021 to 27 Nov 2026 with 1,255 prices, identical to `saved_prices(DEFAULT_PRESET, 5)`). Simple daily returns, the package's weights at the saved rate (4.153%) and cap 30%. CAGR = `prod(1 + r_p) ** (252 / 1254) - 1`; average = `mean(r_p) * 252`.

  | Method | Average (mine = package) | CAGR (mine = package) | Shown |
  |---|---|---|---|
  | Equal weight | 14.761% | 14.884% | 14.9% vs 14.8% |
  | Minimum variance | 16.216% | 16.725% | 16.7% vs 16.2% |
  | Maximum Sharpe | 21.795% | 23.118% | 23.1% vs 21.8% |
  | Risk parity | 15.106% | 15.349% | 15.3% vs 15.1% |
  | Inverse volatility | 14.872% | 15.069% | 15.1% vs 14.9% |

  The claim holds: the compound rate is above the average return for every method on the example. The reason is that the average is the daily mean times 252 without compounding, and at swings of 12 to 14% a year of compounding adds more than the swings take away. This agrees with the quant's paragraph ("with small swings it can also come out slightly higher"). Opposite case, S1 (JNJ, JPM, KO, XOM, 27 Nov 2019 to 27 Nov 2020, 4.15%, 30%): Maximum Sharpe averages 5.2% but its CAGR is -1.2% (ending 0.988 USD). Every other method there is negative too. The "negative while the average is positive" check holds on saved data; the crypto case needs live prices (browser pass).
- **Hard line 2, the 50% example.** The test builds prices 100, 150, 75 and computes the gain, the loss, the plain mean of the two returns, and the growth of 1 USD with the package. It formats them and checks that this exact sentence is in the methodology, and also pins it against the literal text. It covers every figure in the paragraph: 50%, 50%, 0%, 1.50 and 0.75. The rest is qualitative. Adequate, apart from the encoding nit (finding 5).

## Not built: T02 (investigation)

The scripts (`t02_repro.py`, `t02_cap.py` in the orchestrator's scratchpad) need the repo path as an absolute argument. Run once at HEAD:

- Period: "start: 5 years", then 10 years gives `{'period': '10y'}`, then "3 years" with the stale (empty) address gives **5 years**.
- Cap: 30, then 31 and 32 are written, then 33 arrives with the address of 31, and the slider ends on **31**.

**The cause is right**, and it explains the exact symptom observed in the browser (address `?period=10y`, control on "5 years"):
1. The stale run's `read()` sees `{}`, different from `WRITTEN = {period: 10y}`, and puts the default back.
2. `write()` then finds `mine == owned() == {}` and writes nothing.
3. So the browser keeps the `?period=10y` that the earlier run sent, while the control shows 5 years.

The AppTest scripts simulate the stale address rather than prove that the browser sends one. The 3-of-3 real-click reproduction at 300 ms, against correct behaviour at 1.5 s, is what supports that part.

**The option "skip `read()` when a control changed since the last run" is sound.**
- A rerun caused by a widget is never navigation. Skipping the read lets the click stand.
- `write()` then sees the stale `owned()` differ from `mine` and writes the click's address, so address and controls converge. Messages keep their order on the socket, so the last one written wins.
- Back and Forward change no widget, so `read()` still runs for them.
- Links (Methodology, `tab_link`, a shared URL) are page loads into a new session, with no widget change and an empty `WRITTEN`, so `read()` runs for them too.
- A rerun the app itself starts (`st.rerun`) keeps the server's own query parameters, so it carries no stale address.

Points for whoever builds it:
- (a) Detect "changed" with `on_change` callbacks, or with a comparison against the values the last run ended with. Detecting it from session keys that `read()` itself sets would be circular.
- (b) Any widget counts, not only the address-owned ones.
- (c) A click that does not change a value (pressing the selected period again) triggers no change, so it is not protected. That is harmless, because the control already holds the value.
- (d) The remaining race is Back or Forward pressed within the same instant as a control change. It is negligible.
- A test with the two AppTest sequences above, kept in the suite, would pin the fix.

## Not built: T03 and T06 (proposal)

Four "current" texts reprinted with the package at HEAD (`one_sentence_answer` on the saved prices, sample covariance). All four are identical, word for word, to the document:
- S1 ("... 5.2% a year on average, with swings (volatility) of about 35.8%. Minimum variance was the steadiest mix, with swings of about 35.0%."). Its side figures also match: Maximum Sharpe 0.988 USD, cash 1.0424, the others 0.911 to 0.948.
- S2 ("... 4.2% ... 12.9% ... 11.3%.").
- Q1 ("... 17.0% ... 24.7%. Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 24.7%.").
- Q7/B4 ("Looking back at the 2 methods you selected, none of them averaged more than cash (10.00% a year). Minimum variance and Inverse volatility were the steadiest mixes, with swings (volatility) of about 11.0% a year.").

No proposed rule contradicts an owner decision in Part 11. Every departure from his words is put to him as a question: 1 (at or above 1 USD), 6 ("Both"), 7 and 9. The exceptions are the two in finding 3. Question 3 (a "Cash" line and column on Returns) is a scope addition and has to be approved as such. One detail for the T03 check: the document notes that the plan's dates (from 4 Dec 2021) give 13.5% and 0.67 USD, and only a window starting 5 Dec 2021 gives 13.6% and 0.68 USD. The browser check should use the app's own window and expect live prices to move these figures.

## Other checks

- `git ls-files context .playwright-mcp`: empty.
- Added lines in the diff: no em dashes, no private paths, no emails. The STATUS entry names "scratchpad scripts" but gives no path.
- `ruff check`: all checks passed. `ruff format --check`: 72 files already formatted.
- Tests, one file at a time: phone_tables 3, last_price 2, metrics 90, methods 366, app_returns 25, app_data 21, app_smoke 119 passed; app_tabs 74 passed, 1 failed (finding 1).
- `src/optimizer/` changes (`metrics.py`, `constraints.py`) import no Streamlit.

## Browser pass

None is urgent beyond the planned final pass. That pass should include:
- the T04 hint at 993 to 1100 px with the panel open, and its absence when the table fits;
- T16 at 1440 px;
- the Returns first column, now fixed at 16rem, on desktop;
- T01 at 390 px in Inputs;
- T07 on a trading day.

---

# Second change review: T02, T03, T06, T13 "i" (4 Dec 2026)

Reviewer, 4 Dec 2026. Commits `64424e2..2d3462f` on `wip/corrections-3`. Code only. The browser pass comes after this, on the final version, and is **not done here**.

## Verdict: FAIL

There is one medium finding (1). T02 leaves one path open: a click made during a session's first run still loses to the address. That first run is the slowest one, because it downloads the prices. Everything else checks out:
- T03 and T06 match the approved document word for word, and I recomputed their figures independently.
- The T13 texts are the owner's, word for word.
- Lint, format and the touched tests are green.
- `context/` is clean.

## Findings, ranked

1. **Medium. T02 does not protect a click made during the first run of a session opened by a link.** Owner: app-builder (`app/components/address.py`).
   - **What happens.** `control_changed()` returns False whenever `ENDED` is absent. `ENDED` and `WRITTEN` are only set by `write()`, at the end of a run. Suppose the visitor clicks a control while the first run of a link (for example `?cap=45`) is still drawing. Streamlit stops that run before `write()`. The next run then sees an address that differs from `WRITTEN` (`{}`) and no snapshot to compare with. So `read()` applies the link again and puts the clicked control back.
   - **Why it matters.** The first run is the slowest of a session (Yahoo download, optimisation, every tab), so it is the run most likely to be interrupted. The sidebar's controls are on screen and usable while the results are still drawing.
   - **Reproduce (AppTest simulation of the interrupted run).** Open `?cap=45`. Delete `po-address` and `po-address-ended` from the session, as if the run had stopped before `write()`. Set the cap slider to 50 and run. The slider shows **45**, not 50. Script: `test_t02_firstload.py` in my scratchpad.
   - **Limits.** AppTest cannot interrupt a real run, so this simulates the state the interruption leaves. Whether a real click lands in that window is for the browser pass, with quick clicks on a fresh link.
   - **Is it new?** No. The same thing happened before T02. But it falls inside the owner's decision ("a control changed since the last run wins over the address the click carried").
   - **A possible fix, for the builder to judge.** At the end of a `read()` that applied the address, also store `ENDED = controls()`. The next run then compares against what the address set.
2. **Low. A run that stops before `write()` leaves `ENDED` stale.** This covers an interrupted run, or an unexpected error in the results, where `write()` is never reached (`Home.py` calls it last, outside any `try`).
   - **Effect.** Until a run completes, any key that changed since the last complete run counts as "a control changed". So an address-only change is ignored in that window.
   - **Why it is low.** In practice, an address change on an open session does not happen: Back leaves the app, and links and pasted addresses load a new session. The next complete run resolves it.
   - **Related fragility.** `controls()` snapshots every plain session value, buttons included. Today the two keyed buttons (`latest_button`, `example_button`) disappear after their click, so this is harmless. But a keyed button that stays on screen would be `True` in `ENDED` and `False` on the next run. That would read as a change on every following run.

   Worth a one-line comment in `address.py`. Owner: app-builder.
3. **Low. `docs/CONTRACTS.md` line 36 still says `answer.py  the answer (two to four sentences)`.** The other mentions now say two to five. Owner: whoever keeps `CONTRACTS.md` (orchestrator or quant).

## T02 (check 1)

### (a) No key changes after `write()`, and address-only changes are applied

After `address.write()`, `Home.py` only redraws the footer. That code calls `methodology_links()` and `page.footer()`, and both only read. Every session write in `app/` happens either in callbacks (before the run) or before `write()`. There is no `st.rerun` anywhere in `app/`.

**Proof by AppTest** (`test_t02_probe.py` in my scratchpad: 1 passed, 56 checks). One session went through many runs. After each step below, I changed only the address (the cap, 40 or 41, with the other parameters kept) and ran with no control touched. Every time the address was applied. It also held on a plain rerun after it. The steps:
- the rf slider;
- each of the 7 tabs, opened as its `on_change` opens it (`po-tab`), twice each;
- the four layer checkboxes;
- the target slider;
- log scale;
- unticking a method;
- covariance;
- the period buttons;
- exact dates on, then off;
- **"Use the latest prices"**;
- removing an asset.

### (b) Values that do not compare well

The snapshot only keeps `str, int, float, bool, date, list, tuple, None`, deep-copied:
- `date` compares by value.
- `np.float64` is a `float` and compares by value.
- `np.int64` and arrays are skipped (missed, never a false change).
- Dicts are skipped.
- A NaN would read as "changed" on every run. No session value can be NaN: rf comes from the saved rate via `round`, and the target from integer steps.
- A key that disappears is ignored (`key in now`). A key that appears is not compared.

Safe as built, apart from the button point in finding 2.

### (c) The "3 new tests failed once"

I disabled the fix (`control_changed` forced to False) and ran the five new tests. Exactly three fail:
- `quick_second_click_on_the_period`;
- `quick_third_press_on_the_cap_slider`;
- `any_control_counts`.

The other two (`back_and_forward_still_apply`, `first_load_by_link`) pass. Those three are the T02 reproductions, so a single red run of exactly them is what a test-first run before the fix looks like.

I found no shared state or ordering cause:
- each test starts with the autouse `no_network` (fresh modules and caches);
- the tests use no clock beyond the date boxes' own defaults;
- with the fix in place, the five pass 3 times out of 3 when run on their own;
- the whole file passes: `test_app_address.py` **206 passed** (137 s), run alone.

### (d) Back leaves the app

This is not new. The owner chose option (A) on 2 Dec (Decisions log): "The address is replaced, never added to the history: one Back leaves the app". It is in `CONTRACTS.md` and the post-deploy hand-check. T02 does not touch `anchor.js` or history.

## T03 and T06 (check 2)

I printed six forms myself (my own script, `build_inputs` and `run_all` on the frozen and saved prices, my own word split). All six match `docs/answer-forms-t03-t06.md` word for word, including the sentence word counts:
- **R1 (the review's crypto case, from `tests/resources/frozen_crypto.csv`):** "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%." (25, 24, 11)
- **Q1 (AAPL and MSFT):** "... 17.0% a year on average, with swings (volatility) of about 24.7%. All 5 methods were about equally steady, with swings near 24.7%." (25, 11). Volatilities: 24.723%, 24.720%, 24.739%, 24.722%, 24.722%.
- **S3:** "... Even so, 1 USD in it ended the period at 1.34 USD (1.35 USD in cash): with swings, money grows less than the average suggests. It was also the steadiest mix." (21, 22, 25, 6)
- **Q7/B2:** "... Looking back at the 2 methods you selected, both were about equally steady, with swings (volatility) near 22.0% a year." (23, 20)
- **R6 (tie):** "... 1 USD in each ended the period at 0.67 USD or less: ..." (24, 15, 25, 12)
- **R4 (five sentences):** (10, 19, 22, 25, 6)

The templates in `narrative.py` match the document's table. The T06 form "near" is as the owner changed question 9.

### Independent figures

- **Cash, R1:** `(1 + 0.0415/365) ** 1825` = **1.230583**, printed 1.23 USD. Here P = 365 (all crypto) and T = 1,826 prices − 1.
- **Cash, S3:** `(1 + 0.10/252) ** 756` = **1.349778**, printed 1.35 USD.
- **Ending values,** as the product of (1 + the portfolio's daily return) over the period:
  - R1, Maximum Sharpe: **0.675555**, printed 0.68 USD (a buy-and-hold would give 0.6030, so the package rebalances daily, as `growth_of_one` and the Returns tab do);
  - R6: Risk parity 0.6671 and Inverse volatility 0.6665, so the highest is 0.67, "or less";
  - S3: 1.3399, printed 1.34 USD.

  All of these agree with the package.

### Hard line 2

Each figure in the new sentences comes from code:
- `{ending}` comes from `growth_of_one(prices, weights).iloc[-1]`;
- `{cash_ending}` comes from `growth_of_cash(prices, inputs.rf, inputs.periods_per_year).iloc[-1]`;
- `{steadiest_volatility}` is the existing computed value;
- the counts are computed.

`format_usd` rounds to two decimals, and the comparison is made on those rounded values. `app/cache.py` passes the same `price_frame` that the inputs are built from. `src/optimizer/` imports no Streamlit.

### Hard line 3 and the frozen files

- **`frozen_crypto.csv`:** I downloaded BTC-USD, ETH-USD and SOL-USD from Yahoo Finance via `yfinance` today for 5 to 7 Dec 2021 and for 1 to 2 Jun 2026. Every close is identical to the file, to the last digit shown.
- **Its header is honest:** source Yahoo through `optimizer.data.get_prices`, downloaded 4 Dec 2026, cut to start 5 Dec 2021, never refreshed. The file has 1,826 rows and no gaps.
- **`frozen_cash_steady.csv`:** it equals the saved prices in all 20,120 cells (max difference 0.0).

## T13 "i" and the methodology (check 3)

- **`labels.SUMMARY_ROWS["growth_per_year"]`:** word for word the owner's text (4 Dec decision, item 4).
- **The methodology paragraph:** word for word item 5, with P written as `$P$`.
- **The new "answer" bullets in `docs/methodology.md` match the code:**
  - the sentence comes after the best's figures (`told()`, `FIGURES`);
  - for ties, every tied portfolio must have ended below cash, and the highest ending value is shown with "or less";
  - the comparison uses the printed two decimals;
  - it is never added when no best is named;
  - cash is `(1 + r_f/P)^T` on the same days, today's rate held over the whole period;
  - the T06 count is of the methods compared;
  - "two to five" sentences.
- **One small omission:** the bullet does not mention the "both were" form after the "you selected" opener (Q7). This is not a finding.
- No old wording ("even negative, when the swings") is left in `app/` or `src/`.

## Other checks (check 4)

- `git ls-files context .playwright-mcp`: empty. `git status`: clean, and nothing written to the repo but this section.
- Diff: no em dashes in added copy (the only hit is a test asserting their absence), no private paths, no emails.
- `ruff check`: all checks passed. `ruff format --check`: 72 files already formatted.
- Tests, one file at a time:
  - `test_app_address.py`: 206 passed;
  - `test_narrative.py`: 132 passed;
  - `test_metrics.py`: 91 passed;
  - `test_example_figures.py`: 15 passed;
  - `test_app_returns.py`: 25 passed.

## For the browser pass

- **T02:** quick double clicks on the period and arrow keys on the sliders. Also a click made while a link's first page is still drawing (finding 1).
- **T03:** the crypto case on the app's own window. Expect live prices to move the figures from 0.68, 13.6% and so on.
- **T06:** AAPL and MSFT.
- **T13:** the "i" text.

---

# Browser pass on the final version (4 Dec 2026)

`wip/corrections-3` at `8d6d0af`. Reviewer Opus 5.5. A fresh copy on port 8631 (started and stopped by me), Chromium through Playwright; 390 px in a separate touch context (`hasTouch`, `isMobile`). Every control was pressed by a real mouse click or touch tap at its centre, after `elementFromPoint` confirmed the control was on top. Screenshots are in the scratchpad only. The browser tool wrote no new file in `.playwright-mcp/`. It did append to an existing log, `console-2026-12-04T18-51-13-597Z.log`, which is ignored and untracked. Nothing in the repo was written except this section.

## Verdict: PASS

There are no findings. Every item behaves as Part 11 and the owner's 4 Dec decisions say.

| Item | Width | What I did | What I saw | Result |
|---|---|---|---|---|
| T01 | 390 touch | Inputs, Data | Each covariance column starts at the same x as its ticker header (80 px columns, every header and first-row cell align). The average-return table header "Asset / Average return (annualized)" is shown. On Data, the company name sits under each ticker ("AAPL / Apple Inc."). | Pass |
| T01 | 1280 | Inputs | Every covariance header (Asset, AAPL ... HD) is Space Grotesk 600, 14.72 px, ink, 33 px high. All are right-aligned except "Asset", and header x equals cell x for each column. | Pass |
| T02 period | 1280 | "10 years" then "3 years" at 300 ms, 3 times; then 3y to 5y and 5y to 10y | Each time the checked button and the address agree: `period=3y` (dates 27 Nov 2023 to 27 Nov 2026) three times, then no parameter (5 years) and `period=10y`. | Pass |
| T02 sliders | 1280 | Focused each thumb by click, then 6 right arrows at 150 ms and at 400 ms | Risk-free 4.15 to 4.45 to 4.75; cap 30 to 36 to 42. All 24 presses counted. Control and address agree (`rf=4.75&cap=42`). | Pass |
| T02 link | 1280 | Opened `?assets=AAPL+MSFT+NVDA&period=10y&cap=45`, clicked "3 years" as soon as it showed | Ended with `period=3y`, 3 years checked, dates 4 Dec 2023 to 4 Dec 2026, AAPL/MSFT/NVDA kept, cap 45. | Pass |
| T02 Back/Forward | 1280 | Back, then Forward | Back went to the previous page load (5 years). Forward restored the link with 3 years. This is unchanged from merge G (note only). | Note |
| T03 | 1280 | `?assets=BTC-USD+ETH-USD+SOL-USD&cap=38`, 5 years, live (4 Dec 2021 to 4 Dec 2026) | The extra sentence shows with 0.66 USD. Returns shows Maximum Sharpe "Ending value of 1 USD" 0.66 USD (the others: 0.63, 0.66, 0.66, 0.66). The ready-made example has no such sentence. | Pass |
| T06 | 1280 | `?assets=AAPL+MSFT`, all 5 ticked | The form does not fire, as the rule says. Live, Maximum Sharpe prints 24.8% and the others print 24.7%, so not every portfolio prints the lowest. The screen gives the four-way steadiest list. With only Equal weight and Minimum variance ticked (real clicks), the "Both" form fires. | Pass |
| T04 | 1000, panel opened by a real click | Comparison, Risk | "Scroll the table sideways to see the other methods." shows under the comparison table (590 px in a 489 px frame) and under Concentration (559 px in 489). | Pass |
| T04 | 1280, 1440; 768 panel closed | Comparison, Risk, Returns | No hint is shown (max-height 0, opacity 0). The tables fit (769/769, 929/929, 684/684). At 1024 it shows, correctly, because the tables overflow (590 px in 513). | Pass |
| T04 | 390 touch | Comparison, Returns | "Swipe the table to see the other methods." | Pass |
| T05 | 1280 | `?cap=8`, example | "A cap of 8% cannot be met with 10 assets: the weights would add up to 80% at most. The lowest cap that works is 10% (1 divided by the number of assets)." | Pass |
| T07 | 1280 | Example; then a real click on "Use the latest prices" | No note on the saved example. After the click (last date 4 Dec 2026, today) a "Good to know" box reads "The last price is today's and may not be a closing price yet." | Pass |
| T12 | 1280 | Frontier table expander (click) | Volatility has two decimals: 12.22%, 12.23%, 12.24% and so on. | Pass |
| T13 | 1280 | Returns | "Growth per year (compound)" is under the ending value, on one line (45 px row). | Pass |
| T13 | 390 touch | Returns | Under the ending value, wrapped in the narrow first column. Example: 14.9%, 16.7%, 23.x% (matches the quant's 14.88 and 16.72). | Pass |
| T13 "i" | 1280 | Clicked "i" | The text is word for word the owner's item 4. | Pass |
| T13 "Learn more" | 1280 | Clicked | Landed on `tab=methodology#growth-per-year-compound`, with the heading 60 px from the top. The quant's paragraph is word for word item 5, followed by the owner's 50% paragraph. | Pass |
| T13 crypto | 1280 | Returns | Growth per year -8.7%, -8.1%, -7.9%, -8.0%, -8.0%. Average return is positive for all five (12.1%, 11.0%, 13.2%, 11.5%, 11.4%). | Pass |
| T16 | 1440 | Methodology | Every "Back to the top" inside a card ends about 11 px above the card's bottom edge. Clear of the edge (seen on the disclosures card). | Pass |
| Page width | 390 (all 7 tabs), 768, 1024, 1280, 1440 (Risk, Inputs, Data, Returns, Methodology, Weights) | | `scrollWidth` equals the window width everywhere. There is no sideways scroll at page level. | Pass |

## Sentences as read on screen

- **T03 (crypto, live):** "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.2% a year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.66 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%."
- **T06 (`?assets=AAPL+MSFT`, all five, live):** "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 15.7% a year on average, with swings (volatility) of about 24.8%. Equal weight, Minimum variance, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 24.7%." The form does not fire because live data moved Maximum Sharpe to 24.8%.
- **T06 (same, two ticked):** "Looking back at the 2 methods you selected, Minimum variance earned the most above cash for the risk it took. It averaged 15.4% a year, with swings (volatility) of about 24.7%. Both methods were about equally steady, with swings near 24.7%."

## Not done

- A real phone (owner's hand check).
- The deployed app.
