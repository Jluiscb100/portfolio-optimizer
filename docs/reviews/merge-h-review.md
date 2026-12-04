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
