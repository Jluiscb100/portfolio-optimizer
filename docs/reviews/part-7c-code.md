# Review · Part 7c, merge A · code, tests, numbers, hard lines, documents

Date: 2026-12-02. Reviewer: fresh session. Level: full review, the code half. The browser pass is a separate task and a separate file (`docs/reviews/part-7c-browser.md`); nothing in this file was looked at in a browser, and the look of the page is **not verified here**.

Scope: everything on `wip/part-7c` since `main` at `4356fc0`; head `901b063`, working tree clean when I started (29 files, 6,625 lines added). All checks below were produced by me in a scratch folder outside the repo, on a copy made with `git archive HEAD`; the repo's own suite was run in the repo. No builder's figure is repeated without being re-measured, unless marked "read only".

## A. Lint, format, the suite

| Command | Where | Result |
|---|---|---|
| `uv run ruff check` | repo, `901b063` | All checks passed! |
| `uv run ruff format --check` | repo | 58 files already formatted |
| `uv run pytest` | repo | **1393 passed** in 399 s |
| the suite with the network refused, test files in reverse order | scratch copy, with a plugin of mine that refuses and logs every connection, name lookup and `curl_cffi` request to an outside address (self-tested first: all three, and a `yfinance` call, are refused and logged) | **1393 passed, 0 attempts logged** |

## B. Hard lines

| Line | Check | Result |
|---|---|---|
| 1 | `grep -rn streamlit src/` | no match: the package does not import Streamlit |
| 2 | Numbers only from code | The address only sets control keys (`PARAMS[*].put` writes session keys of the sidebar, the selector, the layers, the target and the tab; nothing it reads is printed as a figure). The layers print package values through `labels.percent` and `Metric.show` only (section E: 260 inputs, 0 differences against my own formatter). The only numbers typed in the new code are drawing thresholds (`MIN_STRETCH`, marker sizes), the slider grid and `MAX_ASSETS`, which the notice fills in from the constant |
| 3 | Yahoo data only; the frozen file | `tests/resources/frozen_windows.csv`: 1,018 rows, 10 tickers, 4,708 filled cells of 10,180. Every filled cell equals the text of `data/snapshots/preset_prices.csv` at the same date and ticker (0 text differences, so 0 numeric ones); every date and ticker exists in the snapshot; the four windows are complete and `DataFrame.equals` the snapshot's (253, 505, 253 and 253 rows). No other data file was added |
| 4 | `context/` | `git ls-files context` gives 0 files; `git check-ignore -v context/x` names `.gitignore:10`; nothing staged; the diff's added lines never mention `context/` and quote nothing from it |
| 5 | Secrets, private paths, emails | Searched every added line of the diff for email addresses, drive and home paths, `Desktop`, `AppData`, key, secret, token, password and bearer strings: no match (the only hits were the `@st.cache_data` and `@pytest` decorators). `app/assets/anchor.js` holds no address, key or identifier |
| 6 | Palette | Every colour literal the diff adds under `app/` (`style.css`, charts): `#1A1A24` ink, `#6B6878` secondary, `#E4E1EC` and `#F0EEF5` lines, `#FBFAFC` background, `#FFFFFF` surface, `#820AD1` violet (the disclosures' edge), `#1F6FD4` blue text (links in the contents list), and one `rgba(26, 26, 36, 0.14)`, which is ink at 14% for the hover box's shadow. No new colour; the layers are in ink or the line neutral, never in a method colour. Fonts added: Space Grotesk and Inter only; no `url(`, `@import` or outside address in the stylesheet |
| 8 | Disclosures | The eight sentences of `docs/PLAN.md` section 7 are on the Methodology tab word for word, in the tab's last block, outside every collapsed block (the five expanders are the methods' "Formula" blocks and hold no anchor and no disclosure). The footer's short form covers all eight and is drawn before the results, so it is on the page in every state. With the document missing the tab shows the eight from the plan; with both missing, one sentence, and the footer stays (section F) |
| owner's decision | The temporary sentence | "Some sections describe charts and tabs that arrive in the next version of the app." is still line 3 of `docs/methodology.md` and is not on the page (nor is "next version" anywhere in the tab) |
| 9, 10 | Git | I ran only `status`, `log`, `diff`, `show`, `ls-files`, `check-ignore` and `archive` (to my scratch folder). Nothing in the repo was changed by me except this file and my STATUS entry |

## C. The page address as untrusted input

Read `app/components/address.py` line by line, then attacked it two ways: the parser directly (63,344 calls) and the whole page through `AppTest` with `at.query_params` (about 300 page loads).

**Parser, directly.** For each of the 12 parameters, 150 hostile values (script and HTML text, 100,000-character strings, control characters, a lone surrogate, right-to-left and zero-width marks, Arabic, full-width and superscript digits, `1e1`, `+5`, `-0`, `0x10`, `1_0`, `NaN`, `inf`, numbers with spaces and line ends, 37-digit decimals, dates in every ISO form and at the limits), each alone, each with `period=dates`, all parameters hostile at once, then 60,000 random mixes. Results:
- **Nothing raised.** No call took longer than 0.5 s (a page load with three 200,000-digit numbers took 0.44 s; Streamlit itself drops a query above 524,288 characters).
- **Every accepted value is one the control can produce**: the rate is a float on the 0.05 grid from 0 to 10, the cap a whole percent from 5 to 100, a date a `date` between 1 Jan 1980 and today, the methods a non-empty subset in the fixed order, the target `auto` or whole slider steps, the tab one of the three names, the layers only `1`.
- **Every value given is either used or named** as unusable (never silently lost, except dates without `period=dates`, which are not read by design), and what is written for the accepted values parses back to the same values.
- All 49 pairs of edge dates (the day before 1 Jan 1980, that day, today, tomorrow, the default start) are accepted exactly when both are inside the date boxes' limits and the start is before the end.

**Through the page.** 17 hostile values in each parameter one at a time (204 loads), all 12 at once (34 loads, then a rerun), repeated parameters and lists, 200 assets, a 20,000-character ticker, nine date pairs at the edges, an empty value for each parameter:
- No exception on any load.
- For every parameter except `assets`, the hostile text is nowhere on the page: one notice names the control ("the period", "the open tab"...), never the value, and it is gone on the next run.
- No raw `<script`, `<img` or `<svg` in anything the page sends as markup; every `href` the page builds is percent-encoded (no `<`, `>` or quote), and none starts with `javascript`.
- After each load the controls hold in-range, on-grid values and the address the app wrote back parses clean and writes itself.
- A repeated parameter counts once (the last); 200 assets become the first 30 with the limit notice; a typed 31st asset gives the same notice.
- An empty value: `assets=` is the empty selection (by design, no notice); every other parameter empty gives the notice and the default.

**A shared address against the same selection by hand.** 24 selections of my own (2 to 10 assets in random order; 3, 5, 10 years and exact dates; rates from 0.5% to 9.8%; caps from 13% to 84% and the default; 1 to 5 methods; both estimators; the layers in every mix; the target on its default and moved; each of the three tabs). For each: the address the hand-made session wrote, opened in a new session, gives the same controls, the same sentence, the same table markup, the same data line, the same chart JSON, legend, target and cards, the same "Learn more" addresses, no notice, and rewrites the same address; `parse` of that address has nothing unusable and `query(parse(address))` is the address. 24 of 24.

**What I found.**

- **C1 (medium).** The one parameter whose text does reach the page is `assets`. The words of a link are split on spaces and commas, upper-cased, sent to Yahoo one by one, and then printed in the app's own notice "A note on the data". `?assets=your+account+is+locked,+call+555-0100+now` shows, under that title: "YOUR removed: no prices returned.", "ACCOUNT removed...", "IS...", "LOCKED...", "CALL...", "555-0100...", "NOW...", and made 8 lookups and 1 download request (counted with the tests' own stand-in for Yahoo). The text is escaped, so this is not script injection; but a third party can send a link that makes the owner's public app display words of their choosing (up to 30 "tickers" of any length: a 3,000-character one was accepted and written back to the address) and ask Yahoo for arbitrary strings on every load. Typed input always did this, but only to the person typing; the address makes it something one person can do to another, which is the reason the 30-asset limit was added. It also contradicts the module's own rule ("No raw value is ever shown", `address.py:31`; "a notice names the control a value was for and never repeats the value", `labels.py:368`). A shape check where typed and linked tickers are cleaned (`sidebar.clean_tickers`: a short length and the characters Yahoo symbols use) would close both, with the link notice naming "the assets" for what is dropped. Owner: app-builder (or data-engineer if the check belongs in the data layer); the wording of the notice is the owner's.
- **C2 (low).** `on_grid` says nothing is rounded on the way in, but `Decimal` arithmetic rounds at 28 significant digits: `cap=29.99999999999999999999999999999999999` is accepted and becomes 29 (not rejected, and not 30), with no notice; `rf=4.15000000000000000000000000000000001` is accepted as 4.15; `target=12.29999999999999999999999999999999999` as 12.3. Every result is still a value on the grid, so no cache key is affected; it is only a wrong reading of a value no control writes. `address.py:66-74`. Owner: app-builder.
- **C3 (note, owner's eye).** A shared link pins the visitor's choices, not the data behind the defaults: a parameter at its default is left out, so a link without `rf` opens on whatever the saved T-bill rate is that day (it changes at the monthly refresh), and a quick period ends at the saved file's last date or today. Only exact dates and a moved rate reproduce the same figures later. This is the design the owner approved ("the address stays clean on the example"); he should know that "share by link" means "the same selection", not "the same numbers for ever".
- **C4 (note).** `date.fromisoformat` in Python 3.12 also reads `20240101` and `2024-W01-1`; both give a real date inside the limits and are rewritten as `2024-01-01`. Harmless.
- **C5 (note).** A link that opens on a state without results keeps an out-of-range target unjudged (`?cap=5&target=99` is rewritten `target=99.0`); when results return it goes back to the default with no notice. Logged by the builder as a decision; it is the quieter of the two options, and consistent with a visitor's own out-of-range choice.
- **Not checkable without a browser:** whether the float a real slider sends for a step (for example 4.15) is bit-for-bit the float the parser gives. If it differed, the only effect would be one more cache entry for the same view.

## D. The one script

`app/assets/anchor.js`, 64 lines, read line by line.

| Question | Answer, with the line |
|---|---|
| Does it only scroll? | Yes. Its one effect on the page is `heading.scrollIntoView({behavior: "instant", block: "start"})` (line 55) |
| Network | None: no `fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, no element created, no `src`, no URL in the file |
| Storage, cookies | None: no `localStorage`, `sessionStorage`, `indexedDB`, `cookie`; the only thing it keeps is `window.poAnchor = true` for the life of the document |
| What it reads | `location.hash` (line 37); the element with that id: whether it is drawn and where its top is (lines 48-56); the app root's `data-test-script-state` attribute (lines 50-51); the clock. It reads no text, no input value, no other attribute |
| The fragment is untrusted | It is URL-decoded inside `try`/`catch` and used only as an argument to `getElementById`: never written into the page, never evaluated. A fragment naming any other element id scrolls to that element, nothing more |
| Handlers that swallow input | None. The four listeners (`wheel`, `touchstart`, `keydown`, `mousedown`) are added with `{capture: true, passive: true}`, call only `stop`, never `preventDefault` or `stopPropagation`, and are removed in `stop` with the matching capture flag |
| Lets go on wheel, touch, key, mouse | Yes: any of the four ends the interval at once (lines 26-32, 45) |
| One instance | `if (window.poAnchor) return;` before anything else (line 18); one `setInterval`, and `start` calls `stop` first, so two timers cannot run |
| Hard time limit | 15,000 ms from each start (line 47). A new start happens only on load and on `hashchange` (a jump link) |
| Without a fragment | `start` returns before any listener or timer is created (line 41) |

**It is the only script.** In `app/` and `.streamlit/`: `unsafe_allow_javascript` appears once (`components/page.py:46`), `<script` once (the line above it); no `components.html`, `components.v1`, `st.iframe`, `iframe`, `srcdoc`, `declare_component`, `javascript:`; no `on...=` attribute in any HTML string. The script element's content is the file's text only (no value from a visitor is formatted into it), and its container is hidden by one rule (`.st-key-po-script { display: none }`).

**Hard line 5 and repo hygiene:** the file has no secret, address, path or name; lowercase kebab-case is not required of a script but its name says what it is.

**Is the Streamlit dependency guarded?** Yes: `tests/test_app_links.py::test_the_script_depends_on_one_attribute_of_streamlit_and_streamlit_still_has_it` pins the exact expression in the script and reads the installed front end's bundles for `data-test-script-state`, `notRunning` and `stApp`. I checked the bundle myself (`static/static/js/index.*.js`: the attribute is set on the `stApp` root from the run state, whose idle value is `notRunning`) and proved the test fails on an upgrade: run against a copy of the bundle with the attribute renamed, and against one with `notRunning` renamed, it raises both times; against the real bundle it passes (section G). If the attribute went away the script would lose only its early stop and end at 15 s or the first input.

**Notes.**
- **D1 (note).** A visitor who scrolls by a means that fires none of the four events (a screen reader's own scrolling, a browser's find-in-page) is brought back to the heading until the page has been quiet for ten checks or 15 s have passed. The usual means (wheel, finger, keys, mouse, the scroll bar) all let go at once.
- **D2 (not verified here).** That the script runs at all, lands on the heading and lets go is a browser matter (the builder's 40 of 40; the browser pass). On Streamlit Community Cloud the app is inside a frame: whether the fragment and query of the outer address reach the frame can only be checked on the deployed app.

## E. The layers' numbers

A harness of my own draws the real Comparison tab (`tab_comparison.settle_target` and `render`, through `AppTest`, on a `View` built from prices I choose) and compares what it sent to the browser with what I compute separately from the package (`build_inputs`, `run_all`, `efficient_frontier`, `random_cloud`, `capital_market_line`, `target_risk_range`, `target_risk_portfolio`) and print with my own formatter (not `labels.py`).

**260 inputs, 0 differences.** Real windows of the snapshot (1 to 10 tickers, 61 to 2,513 rows) and of the fixture; caps at exactly 1/N, one and five points above, the default, 100% and random; rates from 0 to 10%; both estimators; 52 as crypto-only (365 days); 1 to 5 ticked methods; every mix of the three layers; the target on its default, at each end, at the maximum-Sharpe volatility and at random steps. Among them: 66 with no maximum Sharpe, 86 frontiers of one point, 26 with no slider to show, 169 target results, 111 groups of methods on one point.

| What | Checked | Result |
|---|---|---|
| Cloud | The trace's x and y equal `random_cloud(inputs).points`, 5,000 points, exactly (148 inputs); its sentence shows once while it is on and never while it is off | equal |
| Capital market line | The solid trace is the package's `risk_free` and `tangency` points; the ring is at (0, the rate) and its hover prints the rate with two decimals; `tangency` is the maximum-Sharpe point of the table; the dashed trace is `tangency` and `end` (178 lines drawn) | equal |
| No line | With maximum Sharpe missing: no line trace, and the package's reason is the note under the chart (40 inputs) | as the package says |
| The theory stretch | Drawn exactly when it is longer than 2% of the volatility axis (48 drawn, 130 left out), and **drawn with `dash: "dash"`**, the solid stretch never dashed (the owner's word) | holds |
| The borrowing note | Shown exactly when the figure holds the dashed trace, never otherwise (260 of 260) | holds |
| Slider limits | Lowest and highest are whole 0.1 steps, inside `target_risk_range` (never below `lowest`, never above `highest`) and within one step of each end; every position accepted by the package (no `ValueError` on any of the 169); the default is the first step with a fully invested portfolio, or the middle without maximum Sharpe | holds |
| Target markers | One per answer shown, at the package's volatility and return; hover figures are the package's values under the table's formatting; the guide is at the target; the portfolio's volatility is within 1e-6 of the slider's value | equal |
| Cards | Volatility, average return and "In cash" are the package's row, formatted like the table; the largest holdings are the three largest weights that do not print as 0.0%; "None: everything is in cash." when there are none; one card when the two rows print alike (23 inputs), two when they differ (31), the cash mix alone below minimum variance (92) | equal |
| Shared points | The "×n" signs and the lines under the chart equal the groups of ticked, solved methods whose three figures print alike under my formatter, with n the size of each group | equal |
| Method points | The ticked, solved methods only, at the run's volatility and return | equal |
| Axes | No trace has a point outside the axis ranges | holds |

Through the whole page (section C) the same chart, cards and legend also came out identical for 24 selections made by hand and by address.

## F. The Methodology tab

- **The text comes from the file.** With the tests' own seam (the module's `DOC` pointed at a temporary copy; the real file never touched) I changed a word in the opening, in a disclosure, added a sentence under "Limitations" and one under "Risk parity": all four showed on the page, and none with the real file.
- **Nothing is lost.** Every non-empty line of the document that is not a heading or the temporary sentence is on the page (0 missing); the methods' "formula" parts are inside the five "Formula" expanders.
- **Every key resolves.** All 17 keys of `labels.METHODOLOGY_SECTIONS` give an anchor that is drawn exactly once, on a heading with that text. 29 anchors are drawn, all unique; all 29 jump links of "On this page" land on one; no anchor is inside a collapsed block.
- **Disclosures and the temporary sentence:** section B.

**Passages of the document that are not true of the app as it will be after this merge** (the owner accepted these under the temporary sentence, which the tab does not show; listed, not failed):

| Line | Passage | Why |
|---|---|---|
| 226 | "The Data tab shows each asset on its own: its annualized average return and volatility, its worst and best single day..." | There is no Data tab yet |
| 162 | "One-day figures (VaR, CVaR, an asset's worst and best day) are not annualized." | An asset's worst and best day are shown nowhere yet |
| 166-222 | "Each number in the comparison table is computed from..." followed by "Risk contribution" and "Correlation" | Neither is in the table or anywhere on screen until the Risk tab; only the risk parity note speaks of contributions |
| 5 | "then covers the data, each metric, the charts..." | True of what exists; "the charts" is one chart today |

**About something that is on screen (low, F1):** line 276, "The slider goes from zero (everything in cash) to the volatility of the highest-return portfolio, the right end of the frontier ... starts at the minimum-variance volatility." The slider's ends are moved inward to whole 0.1 points (so every position is one the package accepts): it stops up to 0.1 point short of the right end, and without maximum Sharpe it starts up to 0.1 point above minimum variance. True at the precision the page prints; a clause ("to the nearest 0.1 point inside that range") would make it exact. Owner: quant. Also line 260, "Two answers are shown when both exist": from the maximum-Sharpe volatility up the app shows one card, because the two are the same portfolio, which line 274 says; not false, but the two sentences are 14 lines apart.

**F2 (note, wording).** The control is "Choose a volatility" and "Target volatility"; its "Learn more" lands on a heading that says "The target-risk portfolio". A reader who does not know that risk here means volatility may not see they are the same thing. Owner: the owner's word (quant for the document, app-builder for the label).

## G. The tests' quality

**Mutations.** 50 small breaking changes of my own, each applied to a fresh scratch copy and run against the app test files that should notice it (stopping at the first failure). **49 caught, 1 survived.**

| Area | Changes | Caught |
|---|---|---|
| `address.py`: the parsers and the read and write steps | 15: off-grid numbers accepted; non-ASCII digits accepted; a future date accepted; equal dates accepted; an unknown method ignored instead of named; the first of a repeated parameter wins; foreign parameters dropped; a late out-of-range target not named; a linked cap not kept as chosen; a moved target written as `auto`; a target written without its decimal; a layer accepting `true`; defaults written; dates read without exact dates; the unusable names lost | 15 |
| `sidebar.py`: the asset limit and cleaning | 3: no limit; the limit notice repeating; no upper case | 3 |
| The link builder, the footer and the script element | 7: links without the selection; the query not encoded; no `target="_self"`; **the href not escaped**; the footer kept on the example's link; the target not settled before the links; the script's flag off | 6 |
| The layers: `charts/frontier.py`, `tab_comparison.py` | 14: the theory stretch dotted; always drawn; the cloud's axes swapped; the hover's cash inverted; the shared sign only from three methods; the nesting rule inverted; the solid stretch running to the line's end; each slider end rounded outward; two cards when they print alike; the line not held; no reason when there is no line; the card's cash inverted; the borrowing note whenever the line is on | 14 |
| `cache.py` | 3: a limit removed (target, prices); a limit raised a hundredfold (cloud) | 3 |
| `tabs.py` | 3: a click not stored; the tabs not set from the store; the tab name read case-sensitively | 3 |
| `tab_methodology.py` | 1: the temporary sentence shown | 1 |
| `anchor.js` | 4: a limit ten times longer; another attribute read; no letting go on `mousedown`; a `sendBeacon` call added | 4 |

- **G2 (low).** The survivor: `components/page.py:56`, `href="{escape(href)}"` in `learn_more` changed to `href="{href}"` passes all 350 app tests. Today nothing a visitor controls can reach that attribute unencoded (the builder percent-encodes the query and the anchors are the app's own), so the page is not exposed; the escaping is the second lock, and no test would notice it being removed. A test that gives `learn_more` an address with a quote and an angle bracket would hold it. Owner: app-builder.

**A Streamlit upgrade.** The repo's test of the script's one dependency, run by me against three bundles: the installed one (passes), a copy with `data-test-script-state` renamed (fails), a copy with `notRunning` renamed (fails).

**The suite with the network refused, test files in reverse order:** 1393 passed, 0 attempts (section A).

**The refresh simulation** (my own build: a scratch copy whose snapshot runs to 31 Mar 2027, 83 trading days added by replaying each ticker's own returns of a year earlier, and its first months cut as a real refresh would, so the file is 24 Mar 2017 to 31 Mar 2027). Full suite: **31 failed, 1362 passed.**

| Failures | Where | Why |
|---|---|---|
| 12 | `tests/test_example_figures.py` | Expected: the pinned figures of the example |
| 10 | `test_app_address.py` (2: `...sets_its_control...[period=dates ...]`, `test_the_dates_of_an_address_fill_the_date_boxes`), `test_app_links.py` (3: `test_exact_dates_are_carried_with_both_days`, `test_without_results_the_footer_link_still_carries_the_selection[wrong dates]` and `[input error]`), `test_app_smoke.py` (5: `test_start_after_end_is_explained`, `test_too_short_period_shows_the_input_error`, `test_the_method_selection_survives_a_state_without_results[wrong dates]` and `[input error]`, `test_the_educational_line_shows_when_the_dates_are_wrong`) | Only because the copy ends after today: these tests use the saved file's last date as an exact date, and the date boxes and the address accept nothing after today (the failure text shows `max=2026-12-02` against 2027-03-31). A real refresh never ends after today |
| **9** | `test_app_address.py` (7: `test_the_layers_of_an_address_are_on_the_chart[auto]` and `[top]`, `test_each_layer_writes_its_parameter_and_unticking_takes_it_out`, `test_a_target_outside_this_selections_range_...[16.8]`, `[99]`, `[99.9]`, `[1000]`), `test_app_tabs.py` (2: `test_the_target_follows_its_default_until_moved_and_resets_when_out_of_range`, `test_the_layers_are_computed_in_the_cache_once_per_setting`) | **Not the date: the data.** They pin two figures of the example, where its target slider opens (12.3) and where it ends (16.7): `tests/test_app_address.py:545` (`EXAMPLE_DEFAULT, EXAMPLE_TOP = 12.3, 16.7`, used at 595, 599, 637-643, 716-732), `tests/test_app_tabs.py:1438` and `1633-1636`. On my copy the slider opens at 12.0 and every one of them fails on `12.0 == 12.3` or `0.12 == 0.123` |

- **G1 (medium, with a date).** `CLAUDE.md` says the tests in `tests/test_example_figures.py` are "the only tests that depend on the saved data", and the monthly refresh updates only that file. Since this merge nine more tests do. The next refresh is 7 Dec 2026: unless minimum variance still prints 12.3% and the frontier still ends at 16.7% that day, `main` goes red on files the refresh procedure does not mention. Either compute the two figures in those tests from the results (as the tab tests already do for shared points), or move the two numbers into `tests/test_example_figures.py`. Owner: app-builder. Reproduce: extend the snapshot in a copy and run `tests/test_app_address.py -k "layers or target"`.

**The saved rate off the slider's steps.** The saved rate is 4.153%, which rounds to 4.15 and happens to be a slider step. A refresh will usually give a default that is not (3.987% gives 3.99). In a copy with only that changed: the suite outside the example figures passes (1381), the example's address stays clean, and a link with `rf=3.95` works. Two things follow, both older than this merge: the slider opens on a value that is not one of its own steps, and a visitor who moves it cannot come back to the default by the slider. **R1 (note):** how a real browser slider shows an opening value between two steps was not looked at; it belongs on the hand-check list for 7 Dec.

## H. Cache limits

All ten caches in `app/cache.py` declare `max_entries` (parsed from the file; no other `st.cache` in `app/`): `recent_prices` 16, `yahoo_prices` 32, `saved_example` 8, `risk_free` 1, `results` 500, `answer` 1000, `frontier` 500, `cloud` 32, `market_line` 500, `target_risk` 2000. `tests/test_app_cache.py` fails when a limit is removed or raised a hundredfold (section G, k01 to k03).

Entry sizes, measured by me as Streamlit stores them (pickled), for the example and for the largest selection the app takes (30 assets on every trading day since 1 Jan 1980; a synthetic price walk used for its size only):

| Entry | Example (10 assets, 5 years) | Worst case (30 assets, 12,241 days) |
|---|---|---|
| prices | 112 kB | 3.04 MB |
| cloud | 521 kB | 1.32 MB |
| frontier | 6.5 kB (41 points) | 16.4 kB (53 points); at most about 60 kB at the package's 200-point stop |
| results | 6.2 kB | 10.2 kB |
| target | 1.8 kB | 2.3 kB |
| market line, answer | 1.1 kB, 0.2 kB | 1.1 kB, 0.3 kB |

At every limit at once: **about 32 MB for selections like the example, about 200 to 250 MB in the worst case** (prices 140 MB in the two download caches, the cloud 42 MB, the frontier up to 30 MB, the rest under 12 MB). The builder's figures (30 MB, 200 MB) hold. With the Python process itself (pandas, scipy, scikit-learn, plotly, Streamlit) at roughly 300 MB, the worst case stays near 550 MB: **about 1 GB is safe**, with room for the copies a run makes while it works. Not measured: the real memory of a running process with the caches full (an estimate from stored sizes), and what each open session holds outside the caches.

The limits do not bound the work a link can ask for, only what is kept: each new address still costs one download and one calculation (see C1 for the download side).

## I. Documents

**`docs/copy-7c.md`.** 53 rows; every row's text is a value of `app/labels.py` word for word (checked by walking every constant, dictionary and dataclass of the module, independently of the repo's test). Every label constant this merge added that is wording is in the document; the ones left out are keys, headings of the methodology and addresses, which are not wording. On-screen strings added by this merge outside `labels.py`: none in the app's own code. One gap: the package's sentence "Maximum Sharpe has no result, so there is no capital market line to draw." is first shown on screen by this merge and is described in the document but not quoted, while the other package sentence ("This took too long...") is quoted. Owner: app-builder.

**Stale against what was built** (for the orchestrator, who owns these files):

| File, line | What is stale |
|---|---|
| `docs/PLAN.md:37` | "Comparison: summary table; ..." (the table is above the tabs); the slider is not described as sitting behind its own checkbox, off by default; "places the best portfolio" is not the app's wording (hindsight) |
| `docs/PLAN.md:44` | Methodology "data source and exact dates": the owner decided on 1 Dec that these stay above the results ("plan to be updated"); "the full tab follows in Part 7" |
| `docs/PLAN.md` sections 3 and 8 | Nothing on the selection in the page address, shared links, same-tab "Learn more", the limit of 30 assets or the one script: all owner decisions of 1 and 2 Dec |
| `docs/PLAN.md:175-189` | Parts 5, 6 and 7a are merged and their boxes are still unticked |
| `docs/CONTRACTS.md:25-28` | The `app/` layout has no `cache.py`, `labels.py`, `assets/` (`style.css`, `anchor.js`), `components/address.py` or `components/page.py` |
| `docs/CONTRACTS.md:31, 34` | `tests/resources/` lists only the fixture (now also `frozen_windows.csv`); `docs/` does not list `copy-7c.md` |
| `docs/CONTRACTS.md` | No contract for the address: the parameter names, their codes (`3y`, `dates`, `auto`, `1`) and value forms are now an interface other people's links depend on; a rename breaks every shared link |
| `CLAUDE.md:7` and the documentation map | The status line still says "Next: Part 7c"; `docs/copy-7c.md` is not in the map |
| `docs/STATUS.md` "Resume here" | "6 commits ahead" (12 at `901b063`); links "opened in a new browser tab for now" (same tab now); next steps 1 to 3 are done |

**Decisions log.** The entries of 1 and 2 Dec cover the order of work, the proof and the design of the address, the split into three tasks, and the pending owner decisions. Each "conservative option", checked:

| Pending decision | Option in place | Is it the conservative one? |
|---|---|---|
| Back button | no extra script; Back undoes one change | yes (since decided by the owner) |
| "Learn more" | plain same-tab link with a reload | yes as to scripts; it is what the owner asked for on 1 Dec |
| Limit of 30 assets | first 30 kept, with a notice | yes |
| One rerun per tab click | accepted as the price of the tab in the address | yes: the alternative drops something the owner asked for |
| Cache limits | every cache bounded | yes (since decided) |
| Dashed theory stretch | dashed | yes (since decided) |
| Typed tickers split and upper-cased | same cleaning as a link | yes: one rule for both; no real symbol has a space, a comma or needs lower case |
| Link notices shown once | once | yes |
| Malformed target off, out-of-range target on at its default | as described | yes |
| Parameters the app does not own not copied into links | not copied | yes |
| Script stops after ten quiet checks | ten checks | yes: it only makes the script wait longer before stopping, inside the same 15 s |
| **Footer link in a state without results carries the selection** | the link reloads the same state | **No. See I1** |

- **I1 (medium).** In the five states without results (cap warning, no assets, wrong dates, too few prices, no usable ticker) the footer still says "...simplified model assumptions described in the methodology", and that link (`?cap=5&tab=methodology#limitations`, `?assets=&tab=...`) reloads the same page, where the tabs are not drawn: I followed it from three of those states and the Methodology text, the eight disclosures and any anchor were absent each time (present from the example). So in those states the full disclosures cannot be reached from the app, and the one link in the legal footer goes nowhere. On `main` today that link opens the document on GitHub in every state. The conservative option is the other one the builder named: in a state without results, send the footer link to the document on GitHub in a new tab (or draw the Methodology tab in every state). It bears on hard line 8 (full text in Methodology), so it should be changed or accepted by the owner before the merge, not after. Owner: orchestrator for the decision, app-builder for the change. Reproduce: open `?cap=5`, follow "methodology" in the footer.
- **I2 (low).** The four data-specific test windows were frozen in a new file (`tests/resources/frozen_windows.csv`) instead of made "relative to the snapshot's last date", which is what the owner approved on 1 Dec. The quant's entry calls it "orchestrator's decision"; the Decisions log has no entry and no reason for it. The decision itself is sound (a window chosen for what its data does cannot be relative) and inside the hard lines (section B). Owner: orchestrator.

## J. On-screen copy

Read every string this merge adds (`app/labels.py` lines 242 to 421, `docs/copy-7c.md`) against the hard lines, the owner's local voice, style and red-line notes (read to judge; nothing quoted) and the brief.

- No em dash in `app/`, `docs/copy-7c.md` or `docs/methodology.md`.
- Hindsight is kept everywhere: "had the highest average return ... over the period you chose", "was this calm", "would not have raised". No "best portfolio", "optimal", "will", "expected to", "should", "recommend" in the added wording (searched). The in-sample line stays under the chart in every layer state.
- Nothing reads as an instruction about money. "Target volatility" and "Choose a volatility" are about the chart, and the result is described, not proposed.
- The link notices never repeat a value and are one plain sentence each.
- Plain enough for a non-expert, with two heavy spots: the 40-word sentence under the cards ("Below the volatility of Maximum Sharpe, the mix with cash is ...; the max weight per asset applies to the invested part.") and the line checkbox's bubble ("the mixes of cash and that portfolio").

- **J1 (low, the owner's wording).** "Each marker is the portfolio that had the highest average return at this volatility over the period you chose." When two cards are shown they have the same volatility and different average returns, so both cannot be "the portfolio that had the highest": the fully invested one is the highest among portfolios with no cash. The card titles and the sentence under the cards explain it, but the first sentence a reader meets states something that is not true of the open diamond. The same holds for the bubble of "Choose a volatility". `app/labels.py:292-306`. Reproduce: the example, "Choose a volatility", slider at 13.0%.
- **J2 (note, the owner's eye).** The sentence above the chart, "The line shows, looking back, the highest average return available for each level of volatility, within the max weight per asset. Points below it earned less for the risk they took.", was approved before the layers existed. With the capital market line or a mix with cash on the chart, there are now marks above the frontier at the same volatility. It stays true of fully invested portfolios; it does not say so.
- **F2** (section F) is the same family: "target volatility" on the control, "target-risk" in the heading it links to.

## Findings

| | Severity | Where | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| C1 | medium, **blocking** | `app/components/sidebar.py:67-72` (`clean_tickers`), `app/components/address.py:244` | The words of `?assets=` are upper-cased, sent to Yahoo one by one and printed in the app's notice "A note on the data"; any text, up to 30 words of any length | A link can make the owner's public app show words chosen by whoever sent it, and ask Yahoo for arbitrary strings on each load; it contradicts the module's own rule that no raw value is shown | app-builder (data-engineer if the check goes in the data layer); the notice's wording is the owner's | Open `?assets=your+account+is+locked,+call+555-0100+now` |
| I1 | medium, **blocking** | `app/Home.py:133-134`, `app/components/page.py:211-234` (footer); Decisions log, 2 Dec | In the states without results the footer's "methodology" link reloads the same page, where no Methodology tab is drawn; the full disclosures cannot be reached from there. Logged as the conservative option; it is not | Hard line 8 (full text in Methodology); a dead link in the legal footer; on `main` today the same link always opens the document | orchestrator (decision), app-builder (change) | Open `?cap=5`, follow "methodology" in the footer |
| G1 | medium, due before 7 Dec | `tests/test_app_address.py:545, 595, 599, 637-643, 716-732`; `tests/test_app_tabs.py:1438, 1633-1636` | Nine tests pin two figures of the example (12.3 and 16.7) outside `tests/test_example_figures.py` | The monthly refresh updates only that file; `main` would go red on 7 Dec | app-builder | Section G, refresh simulation |
| C2 | low | `app/components/address.py:66-74` | Numbers longer than 28 significant digits are rounded in the grid check: `cap=29.999...9` (35 nines) becomes 29, silently | A value read wrongly instead of refused; the result is still on the grid | app-builder | `address.parse({"cap": "29.99999999999999999999999999999999999"})` |
| J1 | low | `app/labels.py:292-306` | "Each marker is the portfolio that had the highest average return at this volatility": with two cards, both cannot be | A sentence on screen that is not true of the open diamond | owner for the wording, app-builder | The example, "Choose a volatility", slider at 13.0% |
| F1 | low | `docs/methodology.md:276` (and 260) | The slider's ends are described as the range's ends; the app moves them inward to whole 0.1 points | A sentence shown in the app about something on screen, true only to the printed precision | quant | Compare the slider's ends with the frontier's table |
| G2 | low | `app/components/page.py:56`; `tests/test_app_links.py` | Removing `escape` from the "Learn more" href passes every test | The second lock on a link built from the address is untested | app-builder | Section G |
| I2 | low | `docs/STATUS.md` Decisions log | The decision to freeze four test windows in a new file, instead of making them relative as approved, has no entry and no reason | The owner approved something else; the decision is sound but unlogged | orchestrator | Search the Decisions log for "frozen" |
| I3 | low | `docs/PLAN.md:37, 44`, sections 3 and 8, `:175-189`; `docs/CONTRACTS.md:25-34`; `CLAUDE.md:7`; `docs/STATUS.md` "Resume here" | Stale lines, listed in section I; no contract for the address parameters | Shared links now depend on names nothing records | orchestrator | Section I |
| I4 | low | `docs/copy-7c.md:43` | The package's sentence for a missing capital market line is described, not quoted | The owner reviews the wording from this page | app-builder | Read the paragraph under the second table |
| R1 | note | `app/components/sidebar.py:101-103` | After a refresh the default rate is usually not a slider step (older than this merge) | Not looked at in a browser | owner's hand-check on 7 Dec | Section G |
| C3 | note | design | A link without `rf`, or with a quick period, follows the app's defaults on the day it is opened: same selection, not the same numbers for ever | The owner should know what "share by link" promises | owner | Section C |
| C4, C5 | note | `address.py:98-102`; states without results | Compact ISO dates are read; an out-of-range target on a state without results goes back to the default later with no notice | Harmless; logged by the builder | none | Section C |
| D1 | note | `app/assets/anchor.js:46-60` | Scrolling by a means that fires no wheel, touch, key or mouse event is undone for up to 15 s | Rare; assistive technology | owner's eye | Section D |
| F2, J2 | note | `app/labels.py:203-207, 291-298`; `docs/methodology.md:258` | "Target volatility" links to "The target-risk portfolio"; the sentence above the chart does not say it speaks of fully invested portfolios, and the layers now put marks above the line | Wording a non-expert may trip on | owner | Sections F and J |
| | listed, accepted | `docs/methodology.md:5, 162, 212-226` | Passages about the Data and Risk tabs, shown in the app while those tabs do not exist | Accepted by the owner under the temporary sentence, which the tab hides | quant, with merges B and C | Section F |

## Verdict

**FAIL, narrowly: two blocking findings, C1 and I1.** Each is a few lines, and each can instead be accepted by the owner in writing; a change review of those two changes is enough, this review does not need repeating. G1 does not block the merge (the suite is green today) but must be fixed before the refresh of 7 Dec, and is cheapest in the same round.

Everything else passes on evidence I produced myself: lint and format clean; 1393 tests pass, also in reverse order with the network refused; the package imports no Streamlit; no typed number; the frozen file is the snapshot cell for cell; `context/` untracked and unquoted; no secret, path or email in the diff; palette colours only; the eight disclosures in full and open in the Methodology tab and the short form in the footer; the temporary sentence in the file and off the page. The address never raised in 63,344 parser calls and about 300 page loads, accepts only values its controls can produce, shows no raw value except through the tickers (C1), and reproduced 24 of 24 hand-made selections exactly. The script only scrolls and is the only one. The layers equal the package in 260 of 260 inputs, with the dashed stretch dashed and the borrowing note exactly when it is drawn. 49 of 50 mutations are caught. Memory at every cache limit is about 250 MB at worst.

## Not verified

- **Anything in a browser.** The look of the page, the address bar following the controls, Back and Forward, that the script runs, lands and lets go, the hover styling, phone widths: all of it is the browser pass (`docs/reviews/part-7c-browser.md`). Nothing here should be read as the look being verified.
- The deployed app: whether the outer address's query and fragment reach the app's frame on Streamlit Community Cloud.
- Whether the float a real slider sends for a step is the float the parser gives (section C), and how a real slider shows a default between two steps (R1).
- Real memory of a running process with the caches full (section H is an estimate from stored sizes).
- Real Yahoo behaviour for arbitrary strings in `?assets=` (counted with the tests' stand-in only; I sent nothing to Yahoo).
- `tests/test_app_address.py`, `test_app_links.py`, `test_app_methodology.py` and the new parts of `test_app_tabs.py` line by line: I ran them and broke the code under them, but read only their helpers and the tests my findings touch.
- `app/assets/style.css` (388 added lines): read for colours, fonts and outside addresses only.
- The owner's voice notes in full (the red lines and the style rules were read; nothing in the added wording crosses them as I read them).
