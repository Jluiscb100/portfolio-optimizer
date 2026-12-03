# Merge F, waves 1 to 4: change review (3 Dec 2026)

Reviewer (Opus 5.5). Scope: `git diff 6316b8a..HEAD` on `wip/corrections` at `0ee2f7b`. Out of scope: H37 (only `docs/answer-forms.md` checked for figures and claims), H38, H01, H17.

**Verdict: PASS for moving on to the owner's report.** No high finding. F1 needs an owner decision before `main`; the rest are low. `main` stays gated on the owner, H37, H38, H01, H17 and the full review.

## Evidence

- Lint and full suite: the orchestrator's run (ruff clean, 1691 passed at `0ee2f7b`). Not rerun.
- Hard lines: `grep streamlit src/optimizer/` finds nothing. `git ls-files context` is empty. No private paths, emails or em dashes in the added lines. The colors added to `app/assets/style.css` are all from the palette (`#1A1A24 #1F6FD4 #6B6878 #820AD1 #E4E1EC #FFFFFF`). `app/assets/anchor.js` and `.streamlit/` are unchanged. The footer and Methodology disclosures are still there.
- `docs/answer-forms.md`: cases A1, A5 and B1 run again with the package; the current texts and figures match word for word (A1: 21.8%, 14.1%, 12.2%; A5: 14.9%, 14.4%, 14.3%; B1: 4.15%, 14.6%). The example's 5-year window really is 29 Nov 2021 to 27 Nov 2026, as the document says.
- Browser: a fresh copy on port 8716, headless Chromium, stopped at the end. Example unless stated otherwise.
  - 1440, 1280 and 390 px. Header band, fonts, method colors, table alignment and highlights look right. The answer is left-aligned (H31). "New to this? Start here" is closed on load at every width. It opens and closes with Enter, with a tap at 390, and on click. Its paragraphs are justified at 1280 and left-aligned at 390, with the list dots in method colors. Rows are in the H12 order. "More below..." sits above the tab bar (H13). The swipe hint shows under the comparison table at 390 and not at 1280 (H08). The footer's last line has "Luis Cruz" linking to LinkedIn and "GitHub" linking to `https://github.com/Jluiscb100/portfolio-optimizer`, both `_blank`, at 1440 and 390 (H22). The period's three options sit on one row with "Exact dates" below them (H06). There are no error boxes.
  - Typing ZZZZQQ: the note "ZZZZQQ removed: no prices returned." shows, the chip is gone, and the header reads 10 assets for 10 chips. On reload the note is gone. Typing WALMEX.MX: "WALMEX.MX removed: this version only accepts assets quoted in US dollars." shows and the chip is gone (H07, H27).
  - `?assets=` at 390 with the panel closed: one tap on "Use the ready-made example" restores the example (H25). The empty box at 1280 shows the whole placeholder "Type a ticker, press Enter" (H36). The menu has no "Select all" (H39).
  - Old link `?assets=AAPL+MSFT&period=dates&from=2023-01-03&to=2024-06-28`: "Exact dates" is ticked, the dates are 3 Jan 2023 to 28 Jun 2024, and the address is unchanged (H06).
  - NVDA, SPY and GLD, 1 May to 20 Nov 2026: the sentence says "(4.15% a year)" and the slider shows 4.15% (H19).
  - Hovers at 1440 and 390: each of the five points shows its name and largest holdings, for example Maximum Sharpe "WMT 30.0%, XOM 26.3%, JNJ 13.8%" and Minimum variance "JNJ 22.5%, KO 20.4%, XOM 13.5%", matching the table (H14).
  - Inputs, 3 years, at 1440 and 390: the line links to `?period=3y&tab=risk#correlation-heatmap` with `_self`. After the click, Risk is open and the heatmap heading sits 94 px (1440) and 80 px (390) from the top (H15).
  - AAPL alone, 3 years: no Maximum Sharpe note. AAPL and MSFT: the note is back (H26).
  - 30 large caps (AAPL ... MCD), 3 years, at 1280x800: the box scrolls inside itself and Period sits at 377 to 437 px, so it is reachable without scrolling the panel (H28). The Returns table is 778 of 778 px, with no sideways scroll (H05).
  - At 390: the method checkboxes sit in rows of 2, 2 and 1 (H32). With one method ticked every hint is `po-swipe--few`. With two, the hint shows only under the comparison table (356 px of content in a 308 px frame) and not under Weights (308 of 308).
  - Data tab, AAPL, NVDA and XOM: the names are "Apple Inc.", empty for NVDA, and "ExxonMobil Holdings Corporation" (H11, the name as Yahoo gives it).
  - Screenshots are in the scratch folder `%TEMP%\rev-mergef-a1\` (not in the repo).

## Code checks on H07 and the address

- Termination: each pass of `take_out_own_assets` (`app/Home.py:120`) removes at least one ticker that is in the box, and only box tickers count (`in_box`), so the loop ends.
- Yahoo outage: `dropped_for_good` returns nothing when `no_answer_from_yahoo` holds (snapshot source or no prices). Assets Yahoo did not answer for (`unanswered`) are excluded, so they stay.
- Link assets go through `screen_link_assets` (counted, never named), keyed on `assets_by_link()`, which is read on every run.
- A removal note is shown once: it is picked by `Note.ticker`, and on the next run the ticker is no longer asked for.
- Extra download: `prices_chosen` before the controls uses the same cache key as the results call (same tickers, start and end), so it costs nothing extra. A second download happens only after a removal, and none when what remains is the saved example (the ZZZZQQ run).
- No ticker comes back into the address: `get_assets` reads the box after `take_out`.
- H06: `put_period`/`get_period` keep `period=dates` and the 3y, 5y and 10y codes.
- `format_rate` gives two decimals and never "-0.00%".
- H22: one constant, `labels.GITHUB_USER`, builds both GitHub addresses.

## Findings

**F1 (medium, decision for the owner; owner of the build: app-builder).** A removal on a run without typing is permanent, even when the reason depends on the period. Steps: `?assets=AAPL+MSFT+ABNB` (5 years: three chips), then click "10 years". The note "ABNB removed: no full history: first price on 10 Dec 2020, window starts 3 Dec 2016." shows and ABNB leaves the box and the address. Click "5 years" again: the chips are AAPL and MSFT only, and ABNB does not come back. `app/Home.py:120` (`take_out_own_assets`, called from `screen_assets` on every run, not only typed ones). This follows PLAN section 3 rule (4), which lists "no full history" and "too many gaps" as dropped for good, so it is not a defect against the text. But those two reasons depend on the period, and before merge F the asset stayed in the box. This is the builder's unsettled decision on removals during runs without typing. Recommendation: on a run without typing, take out only reasons that do not depend on the period (unknown, other currency, unsupported type), and keep "no full history" and "too many gaps" in the box with their note, as before. Otherwise, confirm with the owner that losing the asset is acceptable.

**F2 (low, decision for the owner).** A box made only of rejected tickers is not emptied, including when Yahoo did answer. From reading the code: `get_prices` returns empty prices when every ticker is rejected, so `no_answer_from_yahoo` is true and `dropped_for_good` returns `[]`. WALMEX.MX alone in the box therefore stays as a chip with its note on every run. Rule (5) covers unknown tickers ("a selection of only unknown assets looks like" no prices), but a currency or type reject is an answer from Yahoo, and H07 names "not quoted in US dollars". This is the builder's first unsettled decision; the conservative choice is acceptable if the owner confirms it.

**F3 (low, orchestrator).** `docs/STATUS.md` logs only wave 1. Waves 2 to 4 have no entry: no evidence and no "pending owner decision" items. In particular, three things are missing: the builder's three unsettled H07 decisions (F1, F2, and notes under the box for removals without typing), the two wave 1d pending items being carried forward, and the XOM name.

**F4 (low, data-engineer/app-builder, for the owner's report).** H11 asks for names "in the help text of each chip". Only the Data tab's Name column is built; the asset box has no names (`app/components/sidebar.py`), and the reason is logged nowhere (probably that Streamlit's multiselect has no help text per chip). Say so to the owner, as H39's wording asks for such cases.

**F5 (low, orchestrator).** `CLAUDE.md:114` says `refresh_snapshot.py` "writes only that file", and `CLAUDE.md:118` says "commit the two data files". The script now also writes `data/snapshots/preset_names.csv`. The docstring in `scripts/refresh_snapshot.py` ("Refuses to overwrite it") is also ambiguous now that there are two files.

**F6 (low, quant; the owner was told in wave 1).** `docs/methodology.md:9` says "Inverse volatility takes only each asset's own volatility", and the H10 line says "how much each asset moves on its own" (`app/labels.py:593`). With Ledoit-Wolf, the diagonal the method reads (`inverse_volatility.py:22`) is shrunk towards the average variance of all the assets, so it is not only the asset's own figure. The methodology's next sentences say the estimator applies, so the text is defensible. A clause such as "(with Ledoit-Wolf, pulled towards the average)" would make it exact. The on-screen line is the owner's own wording; leave it to him.

**F7 (low, app-builder).** At 390 px the "i" of Minimum variance in the method selector runs past its column: the button spans 364 to 381 px, while the column and the page content end at 374 px (`.st-key-po-selector`, `app/assets/style.css:1702`). The control is not cut off, but it sits in the page's right padding. Seen in Chromium with the example.

**F8 (low, app-builder).** The H08 fallback for browsers without scroll timelines (`app/components/table.py:72`, `SWIPE_FROM = 2`, for example Firefox) shows the hint for any table with two or more methods, even one that fits. In Chromium the Weights table with two methods fits at 390 px (308 of 308 px). PLAN says the hint shows "only when the table is wider than its frame". Accept this as a fallback or raise the threshold. Owner's call, low.

## Not checked here (for the hand-check list)

- H02 on the public URL at 1280 and 390. The CSS comment says the avatar still partly covers the last column on a phone.
- H34 on a real phone.
- H22 opening from a real phone.
- Observation, not merge F: after Enter in the asset box at 1280, the open "No results" menu covers the area under the box where typed notes are drawn, until focus leaves the box.

# Merge F: full review (code), before `main` (3 Dec 2026)

Reviewer (Opus 5.5). Scope: `git diff 028949c..HEAD` on `wip/corrections` at `1b92845` (F1, F7, F8 fixes, the left-out wording, H37, H01, H38, H30, the inactive quick period, H17), plus the hard lines over the whole merge. Code, tests and documents only; the browser pass is a separate report by another reviewer and is not claimed here.

**Verdict: PASS for `main`, subject to the owner's approval.** No high finding. G1 is on-screen copy that the answer change made inaccurate; I recommend fixing it (one line) before the merge. The rest are low, decisions for the owner or document upkeep.

## Evidence

- Hard lines. `grep` finds no Streamlit import in `src/optimizer/`. `git ls-files context` is empty and `context/` is ignored (`.gitignore:10`). The added lines hold no private paths, emails, secrets or em dashes (the one em dash is in a test assertion that forbids it). The colors added under `app/` are all from the palette: `#1A1A24 #3A8DF2 #6B6878 #820AD1 #E4E1EC #FFFFFF`. The footer and the Methodology disclosures are unchanged.
- Numbers by code (H37). Every template in `src/optimizer/narrative.py` is filled only from `format_percent`/`format_rate` of result or input fields, or from counts. The 25-word choice is computed (`MAX_WORDS`, `say()`), never judged. The sweep test (`tests/test_narrative.py:1153`) still checks that every number printed is a computed figure or a count.
- `docs/answer-forms.md` against the package. I wrote a script that parses each case (assets, dates, rate, cap, ticked and removed methods), runs `one_sentence_answer` and compares the output with the Recommended text, or the Proposed one, or the Current one where it says unchanged. A1 to F2: 34 of 34 are equal word for word. F3 is the fixed `No method is selected.`
- Script and package tests run alone: `tests/test_app_links.py -k "script or panel"` 17 passed; `asset_points` tests 5 passed. Lint and the full suite: the orchestrator's run (ruff clean, 1713 passed at `1b92845`). Not rerun.
- The reported flake (item 7): `test_a_message_beside_real_assets_is_nowhere_on_the_page_while_yahoo_is_down` run alone 4 times, 4 passed. Every app test module uses the autouse `no_network` fixture (fresh app modules and caches per test), so I found no cache carry-over between tests. Within the test, both runs see the same failing Yahoo, and the 2-minute `recent_prices` TTL cannot change that. Not reproduced and no order dependency found. If it fails again, keep the assertion diff: the only plausible sources left are timing (a run that straddles midnight changes `date.today()`) or memory pressure during the full suite.

## The one script (`app/assets/anchor.js`)

- One instance per document still holds: the click listener and the 768 to 1023 px opener sit after the `window.poAnchor` guard, so a Streamlit rerun adds neither again.
- Runaway timers: none. Besides the tick timer (`LIMIT` 15 s, stops on input), there are two new intervals, each cleared on success or after a fixed bound: `back` after 2 s, `once` after 5 s. The relaxed count test (`tests/test_app_links.py:636-638`) still pins one `timer = setInterval(` with its single `clearInterval(timer)`, three intervals in all and three `performance.now() - began > ` bounds. It does not pin the bound values (2000, 5000), so a future edit could raise them unnoticed (G9).
- Focus. `focus()` runs only inside the click listener, after the visitor's own click on "See the results" has closed the panel, so nothing takes focus on load. The relaxed test (`test_app_links.py:656`) dropped `focus(` from the words that could move the page, and `test_..._panel_buttons_...` only counts one `.focus()`. Nothing pins that it stays inside the click handler (G9). Moving focus to the header button can scroll the page to the top. Here that is the intended move to the results, and it comes from a click.
- Pin test (`test_app_links.py:714`): every selector and attribute name the script uses is asserted in the script and in the installed Streamlit's front-end bundle. `"stSidebar"` is a substring of the two other names, so its own check proves little, but `data-collapsed` and the two button test ids are specific. Adequate.
- The script reads no input values and makes no network or storage calls. It writes nothing into the page: `.click()` presses Streamlit's own controls. CONTRACTS "The one script" describes all of this accurately.

## F1 (`PriceData.period_dependent`)

- Set on every path. `clean` appends rule 1 and rule 2 drops to the caller's list. `_package` (Yahoo and saved data) passes it to both `PriceData` returns. `get_prices` re-orders it to the order of `dropped` (`src/optimizer/data.py:445`). The early returns (no tickers, all rejected, no answer) leave the default `[]`, which is correct because they drop for other reasons.
- The app picks notes by `Note.ticker` (`app/Home.py:111`), never by their text. `dropped_for_good(data, typed)` (`app/Home.py:69`) leaves out `period_dependent` only when `typed` is false, so typed runs keep H07. `tests/test_app_address.py:978` covers 5 to 10 to 5 years and the typed run.
- The two "left out of this period" notes are `Note(WARNING, ..., ticker)` like `_removed`, so the kind is unchanged.

## H17

- `asset_points` (`src/optimizer/frontier.py:212`) is the square root of the diagonal of `cov` and `mu`, so it follows the estimator. Tests cover the sample and Ledoit-Wolf estimators and the one-hot portfolio identity.
- Address `single`: off by default and written as `1`. `yes`, `0` and an empty value each give the notice "the single assets", and all three are tested.
- One asset: the box stays ticked and in the address, and the chart, legend and note leave the layer out (tested).
- Example: I recomputed the 5-year example at a 30% cap. WMT and XOM sit beyond the line's end. None is above and to the left of the line inside its range of returns, as the methodology says. At 100% the line ends exactly at XOM, the asset with the highest return. Both are also pinned in `tests/test_app_tabs.py:1264` and `:1313`.
- Label rule: unit tests for 12 and 13 assets, coincident dots, and boxes side by side and stacked. Labels are hidden at 640 px and below. Hover text escapes the ticker and the name.

## Findings

**G1 (medium, copy; app-builder, wording for the owner). The H10 expander still says "The sentence above".** `app/labels.py:625`: "The sentence above describes how two of them behaved over this period: ...". Since H37 the answer is two to four sentences, so on screen "The sentence above" now misdescribes the answer right above it. The same text is in `docs/PLAN.md:248` and `docs/copy-7c.md:139`. Proposed wording, kept as close as possible to the owner's approved text: "The answer above describes how two of them behaved ...". It is the owner's text, so he confirms. Reproduce: open the example and open "New to this? Start here".

**G2 (low, copy; owner's pending wording, app-builder). The single-assets note is false at a 100% cap.** `SINGLE_NOTE` (`app/labels.py:403`) is shown "as written, at any cap" (`tests/test_app_tabs.py:1325`). At a 100% cap, "The max weight per asset keeps the methods from holding a single asset" is untrue. "Move it to 100% and the line reaches them" is also loose: the line reaches only the asset with the highest return, and the methodology words this exactly (`docs/methodology.md`, "Single assets on the chart"). "The line" could also be read as the capital market line, which is another layer. Bring both points to the owner with the wording (PLAN 9.6 says he confirms it). Options: drop the cap sentences when the cap is 100%, or say "the efficient frontier".

**G3 (low, app-builder; for the browser reviewer). The ticker labels may overlap between 641 and about 1023 px.** `asset_labels` judges room for a plot `LABEL_PLOT_WIDTH = 560` px wide (`app/charts/frontier.py:135`), and the labels are hidden only at 640 px and below. At 768 px the script now opens the panel on load, which leaves the chart well under 560 px wide, so labels judged to fit may touch. To check: 768 px, example, "Single assets" ticked. If they overlap, the phone rule could extend to 1023 px, or the labels could be judged for a smaller width.

**G4 (low, decision for the owner; app-builder). Typing any ticker takes out a chip that F1 kept.** `dropped_for_good(data, typed=True)` (`app/Home.py:76`) treats every period-dependent drop in the box as permanent on a typed run, not only the ticker just typed. Steps: `?assets=AAPL+MSFT+KO+ABNB`, then 10 years (ABNB stays, with its note), then type any valid ticker: ABNB leaves the box. `tests/test_app_address.py:1013-1016` pins exactly this, with ZZZZQQ. Also, on a typed run the note reads "ABNB is left out of this period" while the chip disappears for good, so going back to 5 years does not bring it back. The owner accepted "on a typed run the H07 rule still takes the chip out" (decision 7). Confirm that he meant chips already kept as well, not only the ticker typed.

**G5 (low, quant/orchestrator, documents). The four-sentence answer is not limited to a tie with a failed method.** STATUS (wave 5 entry) says that "a tie together with a method without a result gives four sentences". A shared best portfolio with one method failed gives four too. For example AAPL, MSFT, PG, UNH and WMT, 27 Nov 2023 to 26 Nov 2025, rate 10%, cap 21%, all five ticked, Equal weight removed: "Of the 5 methods, 4 could be computed. Looking back, the portfolio shared by Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took. It averaged 14.9% a year, with swings (volatility) of about 14.4%. Minimum variance was the steadiest mix, with swings of about 14.3%." A single best behind a long "Looking back, ..." opener can give four as well. Several places say "two or three": `docs/methodology.md:354`, `README.md:20`, the docstrings at `src/optimizer/narrative.py:6` and `:247`, and `tests/test_narrative.py:1`. The test allows four (`sentences=4`), so the code is consistent. Only the words are short of the truth. Suggest "two to four short sentences", or "two or three, four in a few long cases", and correct the STATUS claim for the owner.

**G6 (low, orchestrator). STATUS and CLAUDE.md are behind the branch.** No STATUS entry covers H17 (wave 6): no evidence, no model note, and no record of the axes judgment PLAN 9.6 asks for ("say how the axes behave when one asset is far more volatile than the mixes, and bring the option to the owner if the methods end up bunched"; the axes now take in every dot, so a crypto asset will stretch them). "Resume here" (`docs/STATUS.md:9-20`) still says it is the owner's turn on H37, H38 and H01, with those as next steps. The `CLAUDE.md:7` status line says merge F is "waiting on the owner's approval of H37, H38 and H01". Every Part 9 box in `docs/PLAN.md:224-266` is unticked, though everything but the browser pass is built.

**G7 (low, orchestrator/quant, documents). Leftover "one sentence" wording.**
- `docs/PLAN.md:48` lists "the two layer checkboxes" among what the address keeps. There are now three.
- `docs/methodology.md:360-361` still say "the sentence says so" and "The sentence says the cap is the reason".
- `docs/methodology.md:358` gives "Of the 5 methods, 4 could be computed. Looking back, ..." as the only form, while the short form "Looking back at the 5 methods, of which 4 could be computed, ..." is still used when it fits in 25 words.
- Code comments that `docs/answer-forms.md:567` said would change: `app/components/answer.py:1`, `app/assets/style.css:205` and `app/cache.py:128`.
- `docs/CONTRACTS.md:24` and `:36`.
- `docs/answer-forms.md:5` still says "Nothing is built yet" under the new "Built on 3 Dec" line.

**G8 (low, information). The H17 tests are meaningful; one gap.** The label rule is tested only in isolation and on the example's spans, not at the widths where it is drawn. See G3.

**G9 (low, app-builder, tests). The relaxed script tests could pin a little more.** Assert that the one `.focus()` sits inside the `addEventListener("click"` handler, and that the two bounds are `> 2000` and `> 5000`. Then neither a future focus on load nor a longer wait could pass unnoticed.

**Flake (item 7).** Not reproduced, see Evidence. No finding.

## Not done here

- The browser pass (H01 at 390 and 768 px, the inactive quick period, H17 on screen, G3): the parallel reviewer's report.
- Real phone (H01 taps, H34) and the deployed URL: the owner's hand-check list.

## V3 change review (3 Dec 2026, `34dd545`, reviewer on Sonnet 5.5)

Verdict: **PASS**, no findings. Scope: `git diff 449268f..34dd545` only.

- Text: `app/components/page.py:238` reads "Type a ticker in the asset panel, or use the ready-made example." exactly as the owner worded it. Pinned in `tests/test_app_smoke.py::test_no_ticker_shows_the_empty_state`. `uv run pytest -q tests/test_app_smoke.py -k empty_state`: 6 passed.
- No em dash in the added lines; no private paths or emails in the PLAN row or the STATUS lines; `git ls-files context` empty.
- Browser (fresh copy on port 8722, headless Chromium, stopped afterwards). At 1280 px, with the asset box emptied: the card shows the new sentence and the "Use the ready-made example" button; one click restores the example. At 390 px: the text wraps over two lines and reads well; with the panel open the card sits behind it (by design), and after "See the results" the button is visible and one tap restores the example and its table. The old "panel on the left" wording is gone from both widths. Header band, fonts and method colors unchanged in the shots.
- Not covered (bounded review): the full suite, other tabs, a real phone.
