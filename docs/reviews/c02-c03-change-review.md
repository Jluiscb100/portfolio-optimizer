# Change review: C02 and C03 (branch `wip/c02-c03`)

## C02

Reviewer, 5 Dec 2026. Change review of commit `6cd2078` (`app/assets/anchor.js`, `app/components/sidebar.py`, two tests, `docs/STATUS.md`). Bounded by the orchestrator's brief: the commit only (uncommitted C03 work ignored), no pytest run and no server started (another agent was running tests), so no new browser pass by the reviewer. The orchestrator's browser trials (30 of 30, mouse and touch) are taken as logged evidence, not repeated.

**Verdict: PASS.** Both fixes are root-cause fixes, small, and fail safe. Findings below are low or informational; none blocks.

### What was checked

(a) The script's click rule.
- No PointerEvent (older browsers fire `click` as a plain MouseEvent): `pointerType` is `undefined`, the guard is false, nothing is dropped. The result is the behaviour before the fix, never worse. Same for a pen (`"pen"`) and for an empty `pointerType`.
- Keyboard (`detail` 0) and screen readers' synthetic clicks (`detail` 0 or 1) never pass `detail > 1`.
- A deliberate second click: within the system's double-click time and on the same spot it is dropped (the selection stays, which is what the callback would have done anyway); a slower one passes and the callback puts the period back. Either way the option stays pressed. Nothing a visitor can want is lost: the control cannot be cleared by design.
- Two quick clicks on two different options: different spots, so `detail` is 1 each and both pass.
- Selector width: the only `st.segmented_control`/button group in `app/` is "Period" (`sidebar.py:356`); the one `st.radio` (covariance) has its own label. The new test pins that "Period" is the only button group. Not too wide, not too narrow.
- Press state: only `click` is stopped; `pointerdown`/`pointerup`/`mousedown`/`mouseup` still reach the control, so no press state can be left half-way. The listener sits on the window in the capture phase, ahead of React's root listener, the same pattern as the existing Enter rule.
- Script rules: no `<` in the new code (only `>`), no network, storage or reading of typed text; `FORBIDDEN` words absent.

(b) The press counter.
- `controls()` picks up `period_presses` (an int, not in `BOOKKEEPING`); `write()` stores it in `ENDED`, so the next run without a press compares equal: it does not make every later run a change.
- It never reaches the address, a link or a download name: `on_screen()`/`query()` go only through `PARAMS`; the only iteration over the whole session is `controls()` (`address.py:371`).
- Counted only in the second branch (control cleared, exact dates off). The first branch (a new option, or leaving exact dates) already changes `period` or the exact-dates box. The third (exact dates on, control empty) cannot come from a press. "Back to the example" and a link with `?period=` do not touch the counter; `read()` then sets `period` and the control is redrawn from it.
- Back/Forward with no press: no counter change, `control_changed()` false, navigation applied as before.

Tests: `test_a_second_press_on_the_period_just_chosen_does_not_undo_it` is real (logged as failing before the fix, 5 years instead of 10; it checks control, address and the ten-year start date, then the in-step case). `test_the_script_drops_the_second_click_of_a_double_click_on_period` is a text pin plus the label check: it guards against renames, not behaviour.

Hard lines: `git ls-files context` empty; no private paths or emails in the commit (author line is the GitHub noreply address).

### Findings

1. **Low, `docs/STATUS.md` (5 Dec entry), orchestrator.** The entry does not say plainly that the click rule's behaviour has no automated test (AppTest cannot run the script; the new test only pins its text) and rests on the browser trials, which were in one browser engine. Add that sentence, and add to the owner's hand-check list: a mouse double click on a new Period option in Safari and Firefox on the public app (where `click` may not carry `pointerType`, the fix is then inactive and the old symptom of (a) would remain).
2. **Low, `app/assets/anchor.js:2-15`, app-builder.** The header says "It does four things" and then lists seven (tab bar, landing, history, panel buttons, Enter in the asset box, the Period double click, the panel by width). Pre-existing miscount, made worse by this commit. Also a broken line at 13 ("On load it also sets the panel by the window" ends short). Reword to "several things" or the true count.
3. **Low, `app/components/address.py:364-368`, app-builder.** `controls()` says it holds "every control's value"; it now also carries a counter that a callback writes to mark a press that leaves the control unchanged (`sidebar.PERIOD_PRESSES`). One clause there would keep the next reader from removing it as noise.
4. **Info, `app/components/sidebar.py:307`.** The counter extends the existing T02 rule (a control's change wins over the address the run carries) to one more case. If a visitor presses Back and, before that run ends, a second time on the selected period, the press wins and Back is undone. This is the same trade-off every control already has; no action.
5. **Info, docs.** `docs/CONTRACTS.md` and `docs/PLAN.md` list no session keys or script rules at this level; nothing to add there.

### Not done in this review

- The fixed browser step: not run by the reviewer (no server, by the brief). The orchestrator's logged trials cover this change; the final browser pass of the branch (planned in STATUS before `main`) must include a mouse double click on a new Period option.
- Lint and tests: not run, by the brief. The orchestrator's full-suite run before `main` covers them.

## C03

Change review of `ccb567f` (C03: one retry for an asset with no prices, then removed), 5 Dec 2026. Reviewer, read-only git.

**Verdict: PASS** (no blocking finding; four low clean-ups for the app-builder and one test gap for the data-engineer, none changes what a visitor sees).

C02 notes from the review above: both fixed (`app/assets/anchor.js` header now "several things" and "A mouse double click"; `controls()` docstring names `sidebar.PERIOD_PRESSES`). The broken line at `anchor.js:13` remains, cosmetic.

### What was checked

- **Rule** (`src/optimizer/data.py:503-515`): matches the owner's words. Retry only in the partial-answer branch (`raw` has at least one price), one `download_yahoo([t])` per ticker with no prices, never in the whole-selection branch (test `test_whole_selection_failure_is_not_retried...` records one call for an empty answer and for a raise). Tickers rejected for type or currency leave `get_prices` before `_prices_for` (pinned). A retry that raises counts as no prices. A typo (lookup failed) is retried too, which the owner's wording allows.
- **Join**, probed with fakes: an empty retry frame or one without the ticker's column is skipped; a ticker absent from `raw.columns` is fine (`errors="ignore"`); column order is restored by `clean`'s `reindex(columns=tickers)`; dates only the retried ticker has (weekends) pass through `clean`'s calendar rule like any combined download ("310 dates left out ... prices existed for: NVDA"), so the retried ticker goes through the same quality rules. A tz-aware retry index against a naive first frame raises `TypeError`, uncaught (finding 5).
- **Notes**: partial answer, lookup answered: "NVDA removed: no prices returned."; lookup failed: the long `REASON_NO_PRICES_UNKNOWN` note; retry brought prices: no note about it. Whole selection failed: `TEXT_YAHOO_NONE` then `TEXT_NO_ANSWER` ("Try again later"), unchanged; saved-data fallback unchanged ("not in the saved data" for `unsaved`, short note otherwise). `TEXT_NO_ANSWER` is now reachable only from `_no_prices`, called only in the no-saved-data branch, so "Try again later" cannot show for a ticker in a partial answer.
- **App**: `unanswered` is non-empty only when `no_answer_from_yahoo` is true, so `dropped_for_good` returns the ticker; typed: `take_out_own_assets` shows its note once and takes it out of the box and address; link: `leave_out` counts it, the notes come from the re-download without it (`notes_about` filters by `Note.ticker`), address rewritten (pinned in `test_a_price_answer_without_one_good_asset_of_a_link_leaves_it_out`, both `PARTIAL` shapes, `"NVDA" not in whole_page`). Cache: such a result is now whole and from Yahoo, so it is kept for an hour; right under the owner's "removed for good". Retyping the ticker within the hour with the same selection and dates hits the cache: the same removal note, chip taken out again. Consistent.
- **Tests**: `retrying()` records each call, so the retry count and its argument are pinned (`[["AAPL","NVDA"]], [["NVDA"]]`); typed and link cases pinned in `tests/test_app_address.py` through the real `download_yahoo` (yfinance faked below it). Whole-selection coverage kept (new test plus the earlier app tests). `uv run pytest tests/test_data.py`: 193 passed; `uv run ruff check`: clean.
- **Docs**: `docs/CONTRACTS.md` `unanswered` and `assets` row match the code; dropping "a partial answer is cached for two minutes" was right (it is now cached for an hour). `docs/methodology.md` says nothing about partial answers; nothing became untrue.
- **Hard lines**: no Streamlit import in `src/optimizer/`; Yahoo via yfinance only; `git ls-files context` empty; no private paths or emails in the commit.

### Findings

1. **Low, `app/cache.py:39-41` and `:58`, app-builder.** `NotFromYahoo` still says a partial answer is not kept long "(Yahoo sent no prices for a symbol it knows)", and `or data.unanswered` in `yahoo_prices` can no longer be true for a Yahoo result with prices. Stale text and a dead condition; update the docstring (the condition can stay as a guard or go).
2. **Low, `app/Home.py:116-117`, app-builder.** `if data.unanswered: sidebar.hold_back(...)` in `screen_link_assets` is unreachable after the early return for `no_answer_from_yahoo`. Dead code; remove.
3. **Low, `app/Home.py:191-192`, app-builder.** Comment "An asset Yahoo did not answer for is named in the notes and stays in the box, the address and the links: it is retried." is now true only when Yahoo gave nothing for the whole selection. Say so.
4. **Low, `tests/test_data.py` `test_partial_answer_retry_that_brings_prices_keeps_the_ticker`, data-engineer.** Its comment says "other dates" but `iloc[1:]` is a subset of the first frame's dates; no test pins a retry that brings dates the first frame lacks (the outer join's new rows). Reproduce with a retry frame on `pd.date_range` (weekends): today it works (780 rows kept, one "dates left out" note), so pin it.
5. **Low, `src/optimizer/data.py:513`, data-engineer.** The join sits outside the `try`; if the two downloads ever came back with different index time zones, `join` raises `TypeError` and the page errors. Both calls go through the same `yf.download` settings (daily, tz dropped by yfinance), so unlikely; note only, or normalise `again.index` as `_package` does.
6. **Info.** A selection of many mistyped tickers beside one good asset now costs one extra download per typo (up to 29 in a row). Acceptable under the 30-asset cap; worth knowing if the page feels slow.

### Not done in this review

- The fixed browser step: not run (no server, by the brief). C03 changes what the screen shows for a partial answer (chip removed, removal note), so the orchestrator's browser pass must cover: typed "AAPL COLA" (or another lookup-known symbol without prices) gives "COLA removed: no prices returned.", the chip and the address lose it; and a link with it is counted, not named.
- App test files: not run, by the brief (builder ran them; orchestrator runs the full suite twice).
