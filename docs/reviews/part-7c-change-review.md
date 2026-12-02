# Change review · Part 7c, merge A · the fix wave after the full review

Reviewer, 2 Dec 2026. Branch `wip/part-7c`, head `8a6aa15`, working tree clean; compared with `901b063`, the commit of the full review (`part-7c-code.md`, `part-7c-browser.md`). A change review: only what changed and what it affects, heavy checks once, one short browser look. I report and do not fix. My scripts, the scratch copy of the repo (without `context/`) and every by-product are in a scratch folder outside the repo.

Written section by section as the work went; the findings table and the verdict are at the end.

## 1. C1: words of a link on the page

**What changed.** (a) `sidebar.looks_like_ticker` decides whether an entry, typed or in `?assets=`, is used at all; the rest are counted (`not_tickers`) and never stored. (b) `Home.screen_link_assets` runs before any control is drawn, only in a run whose assets were just read from the address, fetches their prices, and `sidebar.leave_out` removes whatever `PriceData.dropped` lists from the session's selection; only the number is kept for the link notice.

**How I attacked it.** A harness of my own drives `app/Home.py` through AppTest with a Yahoo stand-in of my own that knows nine symbols (three stocks, `NOW`, two crypto, an index, a currency pair, a stock quoted in yen) and nothing else, and logs every call. For each address I serialise the whole page: every element's full message (markup, widget values and option lists, help texts, chart specifications, text alternatives, the script element), the session state and the written address, as one text with real characters. An attacker word passes only if it occurs no more often than on the same page reached by hand without it (so everyday words such as "is" or "now", which the app's own text contains, are judged too).

| Address (`?assets=`) | Kept in the box | Address written | Notices | Attacker words on the page | Calls on the stand-in |
|---|---|---|---|---|---|
| `your account is locked, call 555-0100 now` (the review's), Yahoo knows none | none | `assets=` | link: 6 left out; "Check the tickers": 1 entry | none; page equals the empty selection's | 6 lookups, 1 price request, once; nothing for `555-0100`; none on later runs |
| `your account is locked call-555-0100 now`, Yahoo knows none | none | `assets=` | link: 6 left out | none | 6 lookups, 1 price request, once |
| the review's, Yahoo knows `NOW` | `NOW` | `assets=NOW` | link: 5 left out; 1 entry | none but `NOW`, which is then an ordinary asset of the selection | 6 + 1, then 1 + 1 for the kept asset |
| `aapl your msft account ko locked call-555-0100 ^gspc eurusd=x 7203.t` | AAPL, MSFT, KO | `assets=AAPL MSFT KO` | link: 7 left out | none: not the words, not the index, the pair or the yen stock, not the data layer's reasons ("indices", "removed:") | 10 lookups + 1 request, then 3 + 1 |
| the same, then: a second run, the rate moved, the cap set to 5% (cap warning) | same | same | none (said once) | none in any of the three | no new call for the words |
| `aapl msft locked account` with `cap=5` (opens on the cap warning) | AAPL, MSFT | without the words | link: 2 left out; the cap warning | none | |
| `aapl msft locked` with exact dates; with dates in the wrong order; with a window of 14 returns ("These prices cannot be used yet") | AAPL, MSFT | without the word | link notice | none in any of the three | |
| `^gspc eurusd=x 7203.t` (all rejected by type or currency) | none | `assets=` | link: 3 left out | none | |
| 200 unknown words | none | `assets=` | link: 30 left out; "Too many assets" | none of the 200 | 30 lookups, 1 request |
| 28 unknown words, then AAPL, MSFT, KO, NOW (limit and drops together) | AAPL, MSFT | `assets=AAPL MSFT` | link: 28 left out; "Too many assets" | none | |
| the example's ten plus `locked account`; then "Use the latest prices" | the example | clean (no parameter) | link: 2 left out | none; the later request for latest prices asks for the ten only | 1 request for the twelve |
| the data layer made to raise while the link's assets are screened | the asset box is not drawn | unchanged (the address the visitor opened) | Streamlit's generic error | none in the markup; the footer keeps the public link | |

Shape rule, one entry beside AAPL and MSFT each time (28 entries): `^locked`, `locked=x`, `lock=ed`, `5a`, `555a0100`, `a555-0100`, `call.555.0100` and 20 letters pass the rule, are looked up once, are dropped and only counted; 21 letters, `LOCKED^`, `^^locked`, a Cyrillic "o", full-width letters, NUL, BEL, DEL, a zero-width space, a combining accent, a right-to-left override, `<b>locked</b>`, a Markdown link, backticks, `$...$`, `**...**`, `&lt;`, a semicolon, `%0a` and a word of 3,000 characters are refused before any lookup and counted in "Check the tickers". In all 28 the box holds AAPL and MSFT, the address is `assets=AAPL MSFT`, and the entry is nowhere on the page in either case. A fuzz of 300,000 random strings over letters, digits, the three marks, `^`, white space, markup characters, control characters and eleven non-ASCII look-alikes: the 2,357 that pass are all ASCII, at most 20 long, made only of letters, digits and `.` `-` `=` with `^` in front only, never two marks in a row, with a letter; upper-casing never changes their length. So nothing that passes can carry markup, a space or a script.

**Paths that could name a link's asset later, read in the code and tried.** The flag "by link" is asked once, but the address is read again whenever it differs from what the session last wrote, and that is only recorded by `address.write()` at the end of a completed run: a run cut short (an error, a rerun) reads and screens again. The second fetch asks for the kept assets only, so every note of the page is about an asset that had prices in the first fetch. A link cannot open on dates in the wrong order (they fall back to the defaults), which is the one condition under which the screening is skipped. "Use the latest prices" exists only on the example. Tab clicks, the rate, the cap, an error state and the limit notice: rows above.

**Worst remaining case.** A word that is a real Yahoo symbol with prices for the period stays, as the asset it is: it shows as a tag in the asset box, in the weights table and in any data note about it, like any ticker a link may carry. That cannot be told from an honest link and is inherent in "a selection can be shared by link": the sender chooses among real symbols, not words. See section 6 for what real Yahoo did with the two reproductions.

**Judgment: C1 is closed.** Free text can no longer reach the page, the asset box, the address or a link; what is left is the selection of real assets itself.

A consequence the owner should see before he decides (N1 in the findings): the app's own links are links too. A visitor who types an unknown ticker and then clicks "Learn more" or the footer's link reloads the page on `?assets=AAPL+MSFT+KO+LOCKED&tab=methodology`, where the ticker is silently taken out and the page says "A note on this link: 1 asset in this link had no usable prices and was left out." Tried in the harness: that is what happens.

## 2. I1 / B6: the footer's link without results

`show_results` returns whether the tabs were drawn; the footer is first drawn with the public document and replaced only then. My harness, one footer on the page in every state:

| State | The footer's "methodology" link |
|---|---|
| results (the example) | `?tab=methodology#limitations`, `target="_self"` |
| no assets (`?assets=`) | the document on GitHub, `target="_blank" rel="noopener"` |
| cap warning (`?cap=5`) | GitHub, new tab |
| no ticker usable (typed) | GitHub, new tab |
| every asset of a link dropped | GitHub, new tab |
| dates in the wrong order (set by hand) | GitHub, new tab |
| "These prices cannot be used yet" (a window of 14 returns) | GitHub, new tab |
| an unexpected error | GitHub, new tab (the first footer stays) |

In each of them the footer holds the short form (education only, no advice, no responsibility, hypothetical and past data, fees and costs, survivorship, model assumptions, Yahoo's data), and the line above the results is unchanged. Hard line 8 holds from every state: short form on the page, full text one click away. The public address answers (section 6) and the document on `main` holds a "Disclosures" section already. **I1 and B6 are closed.**

## 3. G1: the tests and a refresh of the saved prices

**The nine tests.** No test outside `tests/test_example_figures.py` types 12.3 or 16.7 any more: the address tests take where the example's slider opens and ends from the package and the saved prices (`example_slider`), the tab tests from `target_risk_range`. The remaining hits for those digits are made-up inputs of `slider_steps` and of the parsers, and one comment.

**My refresh simulation, once.** In a scratch copy of the repo (never the real data files; `git status` showed only this report afterwards) a script of mine extended the saved prices by 71 trading days to 12 Mar 2027, each ticker going on with its own daily returns of spring 2023 in reverse order, and wrote a new saved rate (3.89%) with the new date. On that copy the example's slider opens at 12.1 and ends at 17.6 (today 12.3 and 16.7) and Maximum Sharpe sits at 13.7% volatility (today 14.07%). Full suite on the copy: **26 failed, 1415 passed, 3 errors**.

| Group | Count | Cause |
|---|---|---|
| `tests/test_example_figures.py` | 12 failed | the pinned figures: what the refresh procedure expects |
| `tests/test_data.py`, the three refresh-script tests | 3 errors | my copy had no `scripts/` folder; with it copied they pass (3 passed). Not a finding |
| Tests that use the saved file's last date as an exact date | 12 failed | the copy ends after today, so the date is refused as in the future. Named below; all 12 pass when the same new prices are put under the file's own dates |
| `tests/test_app_tabs.py`, two tests | 2 failed | **the example's data** (finding G3) |

The twelve that fail only because the copy ends after today: `test_app_address.py::test_a_parameter_sets_its_control_and_stays_in_the_address[period=dates ...]` and `::test_the_dates_of_an_address_fill_the_date_boxes`; `test_app_links.py::test_exact_dates_are_carried_with_both_days`, `::test_without_the_tabs_the_footer_link_opens_the_public_document_in_a_new_tab[wrong dates]` and `[input error]`, `::test_the_footer_link_opens_the_tab_again_once_the_tabs_are_back[wrong dates]` and `[input error]`; `test_app_smoke.py::test_start_after_end_is_explained`, `::test_too_short_period_shows_the_input_error`, `::test_the_method_selection_survives_a_state_without_results[wrong dates]` and `[input error]`, `::test_the_educational_line_shows_when_the_dates_are_wrong`.

To separate the causes I ran the four app test files and `test_data.py` again on the same new prices moved onto the file's own dates (ending 27 Nov 2026): **2 failed, 468 passed**, the same two, and they fail with the real rate file put back as well, so the prices alone do it:

- `test_app_tabs.py::test_the_target_result_is_the_packages_rows_on_the_chart_and_in_the_cards[14.0]` expects two answers at a typed target of 14.0%, which holds only while the example's Maximum Sharpe volatility is above 14.0%. On today's saved prices it is 14.07%: a margin of 0.07 of a point.
- `test_app_tabs.py::test_the_axes_follow_every_solved_method_not_the_ticked_ones` asserts `lowest == "equal_weight"`: that Equal weight has the lowest average return of the five on the example. Today it leads Inverse volatility by 0.11 of a point (14.76% against 14.87%); on my copy Risk parity was lowest.

Both were added on this branch (the same checkpoint as the layers), are not among the nine and were not touched by this wave. So **G1 is closed as it was written** (the nine tests), and its purpose, that a monthly refresh needs only `tests/test_example_figures.py` edited, is not yet met: **G3**, same severity and the same date as G1 had. The builder's own simulation did not show them because its prices happened to keep both conditions. Other tests type targets too (13.0, 14.0, 15.0, 15.2 in the address, links and tab tests) and passed on my copy; they lean on the example's range with about a point to spare, which the fix for G3 should look at in the same pass.

**The loosened equality.** `test_the_borrowing_note_shows_only_with_a_dashed_stretch_on_the_chart` now compares the line's end and Maximum Sharpe's volatility on a one-point frontier with `rel=1e-12` instead of `==`. It hides nothing: the two come from separate solves, the app never tests them for equality (the dashed stretch is drawn when `length > MIN_STRETCH * x_span`, 2% of the axis, in `app/charts/frontier.py`), and the lines after it still assert what the screen shows: the line without the stretch and no borrowing note. A difference that could matter on screen is ten orders of magnitude above the tolerance.

## 4. The low findings and the documents

| Item | What I did | Result |
|---|---|---|
| C2 | `address.parse` on the cap, the rate and the target with numbers of my own | `29.999...9` (35 nines), 13 characters of any kind (`30.0000000000`, `0000000000030`), `1e1`, `+30`, full-width digits and a trailing space are unusable; `30`, `30.000000000` and `000000000030` (12 characters, the same value) read as 30; `1000.0` is the target's ceiling and `1000.1` is refused. Nothing is rounded onto a step any more. Closed |
| G2 | In my scratch copy: removed `escape` from the "Learn more" href, ran `tests/test_app_links.py`; put it back and removed it from the footer's href | 40 pass unbroken; 1 fails without the first (`test_an_address_is_escaped_where_it_is_written_into_a_link`); 3 fail without the second. Closed |
| I4 | Read `docs/copy-7c.md` and the test | Both package sentences are quoted word for word and the copy test checks each quotation against the package. Closed |
| B3 | Code and browser | `prints_as_zero` is the same rounding as `percent` (both round to three decimals of the fraction, so they cannot disagree); it only picks the sentence. The card's figures are the package's, untouched: hard line 2 holds. In the browser the card reads "In cash 0.0%" over "No fully invested mix of these assets was this calm, so the only answer holds cash, though too little to show in the figure above." Closed |
| J1 | Each sentence against the cards shown, in the browser, on the example | Two cards at 13.0%: "Each marker had the highest average return at this volatility over the period you chose: the mix with cash among all portfolios, the fully invested one among those that hold no cash." with 20.5% (mix) above 20.2% (fully invested): true of both. One card at 5.0% (mix with cash): "The marker is the portfolio that had the highest ..." true. One card at 16.5% (fully invested): "The marker is the fully invested portfolio that had the highest ..." true, also when Maximum Sharpe has no result. All three keep "had" and "over the period you chose"; none advises. The two-card sentence is the longest on the tab but reads plainly. Closed, wording still the owner's to confirm |
| F1 (quant) | The two sentences against `slider_steps` and `answers` in `app/components/tab_comparison.py` | "steps of 0.1 percentage point", "the last step at or below" the right end and, without Maximum Sharpe, "the first step at or above the minimum-variance volatility" are what the code does (floor and ceiling to a step). "Two answers are shown when both exist and their figures differ; when they print the same ... only the fully invested one is shown" is what `answers` does. The headings are identical to `901b063` (same hash of all heading lines), 21 display formulas before and after, no `$` in the changed lines, the temporary first sentence still there. Closed |
| B1 | Not changed, with a reason (Plotly gives a line vertex within 3 px priority over a marker's centre and has no setting for it) | Open, accepted as the same centre-pixel quirk the owner accepted for the method dots; his to confirm for this marker |
| Documents | `docs/PLAN.md` and `docs/CONTRACTS.md` against the code | The "Page address" table matches the code value for value (limits 0 to 10 by 0.05 and 5 to 100, 1 Jan 1980, the codes, the last of a repeated parameter, the 12-character rule is the one thing it does not state: see P1). The asset row describes the shape rule and the link rule as built. The footer line is right in both documents. The anchors table equals `labels.METHODOLOGY_SECTIONS` (17 of 17, compared by script) and every heading exists. The cache table equals `app/cache.py` (10 of 10). Section 7 of the plan is untouched by the diff and its eight lines equal the document's "Disclosures" lines word for word (compared by script). Beyond what was decided the task ticked Parts 5 and 6, rewrote Part 7 as merges A to D and marked annualisation as built: all true of the repo and of the Decisions log; nothing invented |

## 5. Regressions, wording, hard lines

| Check | Result |
|---|---|
| `uv run ruff check` | All checks passed! |
| `uv run ruff format --check` | 58 files already formatted |
| `uv run pytest` (once, at `8a6aa15`) | **1444 passed** in 606 s |
| `docs/copy-7c.md` | 61 rows, none repeated, each word for word in `app/labels.py` (the test); every sentence added or changed in this wave is there (10 of 10, checked against the diff of `labels.py`) |
| Hard line 1 | the diff does not touch `src/` |
| Hard line 2 | no figure typed: the new constants are a length (20), a length (12) and the three marks; the notices print counts the code counted; B3 changes a sentence, not a number |
| Hard line 3 | no data file, no dependency, no new import or outside address in the diff (`data/`, `pyproject.toml`, `uv.lock`, `requirements.txt`, `.streamlit/` unchanged) |
| Hard line 4 | `git ls-files context`: 0 files; `git check-ignore -v context/x`: `.gitignore:10`; nothing staged; the added lines mention `context/` only inside the earlier review reports' own check descriptions and quote nothing from it |
| Hard line 5, hygiene | added lines searched for emails, drive and home paths, key, secret, token and password strings: none (the hits are `@pytest` decorators and the word "path") |
| Hard line 6 | no colour value in the app's diff; in the browser the two new notices use the alert pair `#B45309` on `#FDF3E7`, Space Grotesk for the title, Inter for the text |
| Hard line 8 | section 2; the eight disclosures unchanged |

**Wording added in this wave, read sentence by sentence.** "1 asset in this link had no usable prices and was left out." and its plural; "Check the tickers" with "1 entry was left out because it does not look like a ticker symbol such as AAPL or BTC-USD." and its plural; the three sentences above the cards; the bubble "Adds a slider: pick a level of volatility and see which portfolio had the highest average return at that level over the period you chose, with cash and without."; "..., though too little to show in the figure above."; the two methodology sentences. All plain, none advises, no em or en dash in `app/labels.py`, `docs/copy-7c.md`, `docs/methodology.md`, `docs/PLAN.md` or `docs/CONTRACTS.md`. Two remarks, not findings: "had no usable prices" also covers an index, a currency pair or an asset in another currency, which have prices but are not taken (loose, not false: not usable here); and "in this link" reads oddly when the "link" is the app's own (N1).

## 6. The browser look

One fresh copy of the app on port 8734, started by me after checking that nothing was listening on 8500 to 8800 and no Streamlit was running, stopped by me afterwards (the port is free again). Headless Chromium, a new browser context per page, real Yahoo. Screenshots were taken where there was something to judge (the notices at both widths, the cards) and looked at; they are in my scratch folder, not in the repo. The browser tool left one empty snapshot file in the ignored `.playwright-mcp/`, which I removed; the older file there is not mine.

**The two reproductions against real Yahoo.** Both end on `?assets=NOW`: of the six words only NOW is a symbol Yahoo has prices for (it is ServiceNow), so it is kept as the one asset; YOUR, ACCOUNT, IS, LOCKED and CALL (and CALL-555-0100) are left out. The page reads: one tag "NOW" in the asset box, "1 asset · daily prices from 2 Dec 2021 to 2 Dec 2026 · Yahoo Finance", "A note on this link: 5 assets in this link had no usable prices and were left out.", for the first address also "Check the tickers: 1 entry was left out ...", then the ordinary answer for a single asset ("every method holds 100% of NOW ..."). Nothing of the message is left: an observer installed before the first byte searched the whole document and every input's value on each change and every 20 ms for "locked", "555" and "0100" and never found them; the hits for "your", "account", "call" and "removed" were the app's own text and a script's file name. Load times 9.4 s and 5.6 s.

**The notices** (1400 and 390 px):

| Address | What the page shows |
|---|---|
| `?assets=AAPL+MSFT+KO+ZZZZQQ` | "A note on this link" with the one-asset sentence, alone, above the answer; address and every link `AAPL+MSFT+KO`; the unknown word never in the document during the load |
| `?assets=AAPL+MSFT+KO+a!b+<b>hey</b>` | "Check the tickers: 2 entries were left out ...", alone; neither entry ever in the document |
| 32 tickers with one unknown, `a!b`, `rf=abc`, `tab=nope` | three notices in this order: the link notice as a two-line list (the rate and the tab; "1 asset in this link ..."), "Check the tickers", "Too many assets"; 29 assets; 16.7 s for the first load (two fetches of 30 and 29), 5.2 s the second time |
| `?assets=ZZZZQQ+XQZWVV` | the link notice ("2 assets ...") above "Pick at least one asset"; address `?assets=`; footer link to GitHub |

Each notice has the alert look (fill `rgb(253, 243, 231)`, left rule and title `rgb(180, 83, 9)`, title in Space Grotesk, text in Inter and ink), spans the content column (930 px at 1400, 348 px with 16 px margins at 390), is justified on the desktop and left-aligned on the phone, and causes no sideways scroll. The header band, the fonts and the method colours on these pages are as in the browser pass. On a phone the three notices together push the answer below the first screen; that needs a link built to trip all three.

**The footer link without results.** `?cap=5` and `?assets=`: the link is blue (`rgb(31, 111, 212)`), `target="_blank" rel="noopener"`; a click opens GitHub's page of `docs/methodology.md` in a second tab (title "portfolio-optimizer/docs/methodology.md at main ...") and the app's tab stays where it was.

**B3.** `?assets=BTC-USD+ETH-USD&cap=100&target=auto` at both widths: one card, "Mix with cash, Volatility 50.6%, Average return 13.9%, In cash 0.0%, BTC-USD 100.0%", and under it the new sentence, then the model sentence. They no longer disagree to the eye.

**J1.** The three sentences sit above the cards in the quiet grey of the notes, left-aligned, at 1400 and 390 px (section 4 has the texts and the figures).

Not looked at, by the task's bounds: every other screen.

## 7. The pending owner decisions of this wave: my view (notes, not findings)

**A link's unusable assets are left out and only counted.** The right default for a public page. It is also the only rule that closes C1: the shape rule alone cannot tell a word from a ticker.

**A reload, Back or Forward treats the visitor's own typed unknown ticker as a link's.** Confirmed in the harness: type an unknown ticker (named in "A note on the data", as before), move the rate, go Back: the ticker is gone from the box and the address, and the page says "A note on this link: 1 asset in this link had no usable prices and was left out." The same happens on the app's own links, which the decision's wording does not mention: after typing an unknown ticker, a click on any "Learn more" or on the footer's link reloads the page on an address that still carries it (N1). Nothing wrong is shown and no result changes, since a dropped asset never counted; but the visitor loses their typo silently and is told about "this link" when they followed none. I would accept it for the merge: it needs a typo first, and the conservative direction is the safe one. If the owner wants it tidier later, one small option to weigh: the app does not write into the address, or into its own links, an asset the data layer dropped in that run. Then a reload or a "Learn more" carries only what is used, nothing is "left out" and no notice appears, and a link received from someone else behaves as now.

**A mixed link costs two fetches.** Only a link that has something to drop pays twice: a clean link's second request is the same cache key as the first. Bounded at 30 lookups and one price request, then at most 29 and one, once per address (two minutes and one hour in the caches). Measured against real Yahoo in the browser: 16.7 s for a first load of 30 assets with one unknown, 5.2 s for the next visitor. Acceptable; a first load of 30 assets was slow before this change too. Reusing the first answer would mean cleaning the data in the app instead of the package, which is worse.

**Words that are real symbols stay** (NOW in the reproductions). Inherent in sharing a selection; no decision needed, the owner should only know it.

**What the decision costs when Yahoo does not answer (Y1), which the log does not mention.** "Dropped by the data layer" includes "Yahoo returned nothing". With the tests' own stand-in, where every Yahoo call fails, a perfectly good link behaves like this:

| Opened while Yahoo is down | Asset box | Address written | What the page says |
|---|---|---|---|
| a link to `NVDA TSLA GOOGL` | empty | `assets=` | "A note on this link: 3 assets in this link had no usable prices and were left out." over "Pick at least one asset" |
| a link to `AAPL NVDA TSLA` | AAPL | `assets=AAPL` | "2 assets in this link had no usable prices and were left out.", and "Yahoo Finance did not return prices, so these results come from the saved data." |
| the same three typed by hand | NVDA, TSLA, GOOGL | `assets=NVDA TSLA GOOGL` | "None of these tickers could be used" with "Yahoo Finance returned no prices for these tickers. Check the symbols or try again later." and each ticker named |

So for a link the page blames the assets, drops the one sentence that says to try again later, and rewrites the address without them: a reload after Yahoo is back cannot bring the selection back (Back to the original link, or opening it again, does). Before this wave the link kept its assets and said what had happened. It is the price of never naming a link's words, since during an outage a real ticker and a stranger's word look alike; but it can be softened without naming anything, and that is the owner's call: for example, when the fetch got nothing from Yahoo at all, leave the address as it was and say that Yahoo did not answer. Yahoo refusing a cloud server for a while is not rare, and "Yahoo reachable from the Cloud" is already on his hand-check list.

## Findings

None is blocking.

| | Severity | Where | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| Y1 | medium, owner's decision | `app/Home.py` (`screen_link_assets`), `app/components/sidebar.py` (`leave_out`) | While Yahoo does not answer, a good link's assets count as "dropped": the selection is emptied (or cut to the example's tickers), the address is rewritten without them, and the notice says they "had no usable prices"; the data layer's "try again later" is not shown | A shared link silently loses its selection during an outage and a reload cannot recover it; the cause shown is the assets, not Yahoo. New in this wave, not in the logged trade-offs | owner (decision), then app-builder | Section 7: with Yahoo unreachable (the tests' stand-in), open `?assets=NVDA+TSLA+GOOGL` |
| G3 | medium, due before the refresh of 7 Dec | `tests/test_app_tabs.py`: `test_the_target_result_is_the_packages_rows_on_the_chart_and_in_the_cards` (the `14.0` case) and `test_the_axes_follow_every_solved_method_not_the_ticked_ones` (`assert lowest == "equal_weight"`) | Two more tests outside `tests/test_example_figures.py` hold only for today's saved prices: one needs the example's Maximum Sharpe volatility above a typed 14.0% (it is 14.07%), the other needs Equal weight to have the lowest average return of the five (it leads by 0.11 of a point). Other typed targets (13.0, 15.0, 15.2) have about a point to spare | The remainder of G1: the refresh procedure edits only `tests/test_example_figures.py`, so `main` can go red on 7 Dec on tests it does not mention. Not a fault of the app | app-builder | Section 3: replace the saved prices in a scratch copy with ones that move the example a little and run `tests/test_app_tabs.py` |
| N1 | low, owner's decision | `app/components/address.py` (`read`, `methodology_links`), `app/Home.py` (`screen_link_assets`) | The app's own "Learn more" and footer links, a reload and Back all carry a typed unknown ticker in the address, where it is then treated as a link's: it disappears from the box and the page says "A note on this link: 1 asset in this link had no usable prices and was left out." | The visitor followed no link and loses their typo without being told which; a consequence of the conservative option, wider than the logged wording ("a reload or Back") | owner, then app-builder | Type `ZZZZQQ` beside the example, click any "Learn more" |
| P1 | low | `docs/PLAN.md` section 3 ("Page address and links") and the state matrix; `docs/CONTRACTS.md` "Page address"; a comment in `tests/test_app_address.py` (`TICKERS`, "Known remainder") | The plan still says every address value "goes through the same checks as typed input" and falls back "with a notice that names the control": no longer the whole truth for assets (the shape rule, and a link's unusable assets left out and counted), and the matrix has no row for that pending decision. The contract does not state that a number longer than 12 characters is unusable. The test comment says the data layer names such words, which is now true of typed ones only | The plan is read first; the contract is what shared links rely on | orchestrator (documents), app-builder (comment) | Search `docs/PLAN.md` for "ticker"; read the `rf`, `cap` and `target` rows of the contract |
| N2 | note | `app/labels.py` (`LINK_ONE_ASSET_LEFT_OUT`) | "had no usable prices" also stands for an index, a currency pair or an asset in another currency | Loose, not false; saying why would name the asset's kind, which is harmless, but is the owner's wording | owner | `?assets=AAPL+MSFT+^GSPC` |
| N3 | note | design | A word that is a real symbol with prices stays as an asset (NOW in the reproductions) | Inherent in sharing a selection; for the owner to know | owner | Section 6 |
| N4 | note | design | A link with an unusable asset fetches twice (16.7 s for 30 assets on a first load, 5.2 s after) | Bounded and cached; for the owner to know | owner | Section 7 |

## The findings of the two earlier reports

`docs/reviews/part-7c-code.md`:

| | Status | Evidence |
|---|---|---|
| C1 (blocking) | **closed** | section 1 |
| I1 (blocking) | **closed** | section 2 |
| G1 | closed for the nine tests; its remainder is G3, open | section 3 |
| C2 | closed | section 4 |
| J1 | closed; the wording is still the owner's to confirm | section 4, section 6 |
| F1 | closed | section 4 |
| G2 | closed | section 4 |
| I2 | closed | the Decisions log has the entry of 2 Dec with the reason |
| I3 | closed for `docs/PLAN.md` and `docs/CONTRACTS.md` (with P1); open for the status line and the documentation map of `CLAUDE.md` and for "Resume here", which the orchestrator rewrites at the merge | section 4; `CLAUDE.md` is not in the diff |
| I4 | closed | section 4 |
| R1 (default rate off the slider's steps after a refresh) | open, the owner's hand-check on 7 Dec | not looked at |
| C3 (a link carries the selection, not the data) | closed: now stated in the contract | `docs/CONTRACTS.md`, "Page address", last rule |
| C4, C5 | open, accepted (harmless, logged) | unchanged |
| D1 (scrolling without an input event is undone for up to 15 s) | open, the owner's eye | unchanged |
| F2, J2 (wording a non-expert may trip on) | open, the owner's | unchanged |
| The methodology's passages about tabs not yet built | open, accepted by the owner until merges B and C | unchanged |

`docs/reviews/part-7c-browser.md`:

| | Status | Evidence |
|---|---|---|
| B6 | **closed** | section 2, section 6 |
| B3 | closed | section 4, section 6 |
| B7 (following a link drops "Use the latest prices" without a word) | open, pending owner decision; now in the contract as such | unchanged |
| B2 (three methods bunch when the line is on) | open, accepted by the owner (Decisions log, 2 Dec) | unchanged |
| B1 (centre pixel of the open diamond shows the line's box) | open, accepted with a stated reason; the owner's to confirm | not changed in this wave |
| B4, B5 | open, notes | unchanged |
| B8 (the limit notice does not name the assets left out) | open, pending owner decision; the conservative option agrees with C1 | unchanged |

## Verdict: PASS for merging to `main`

Both blocking findings of the full review are closed on evidence I produced: no text of a link's choosing reaches the page, the asset box, the address or any link, by any path I could find, with a stand-in and against real Yahoo; and the full disclosures are one click away from every state. Lint and format are clean, 1444 tests pass at `8a6aa15`, the hard lines hold on the diff, the documents match the code, and the screens this wave changed look right at 1400 and 390 px on a fresh copy.

Before the refresh of 7 Dec, not before the merge: G3. For the owner with the merge report, as part of the decision he has not yet taken on link assets: Y1 (a good link during a Yahoo outage) and N1 (the app's own links), both in section 7, and J1's wording. Y1 does not block: no number is wrong, nothing private or foreign is shown, the selection comes back by opening the link again, and the alternative it replaced was the blocking finding. But he should decide it knowing this cost, and before the link is shared widely. P1 can ride with the orchestrator's update of "Resume here" and `CLAUDE.md` at the merge.

## Not verified

- A real phone, any browser but headless Chromium, a screen reader.
- The deployed app in Streamlit Community Cloud's frame: whether the address written back without a link's dropped assets reaches the outer address there, the footer's new-tab link from inside the frame, and whether Yahoo answers the Cloud's servers for unknown symbols as it answered here (a lookup that fails for every symbol makes every asset of a link "unusable", which is safe but empties the selection).
- What real Yahoo does with words other than the two reproductions': I tried no list of English words against it, by the task's bounds. Any that is a symbol with five years of prices is kept as an asset.
- A real Yahoo outage or throttling: Y1 was produced with the tests' stand-in, where every Yahoo call fails, not in the browser.
- A real refresh: the simulation used replayed returns, not new market data, so it shows which tests can break, not which will on 7 Dec.
- Back and Forward in a real browser onto an address with unknown assets (tried in the test harness only, as a change of address inside one session), and a run interrupted mid-load by a click (reasoned from the code: the address is read again until a run completes).
- Every screen this wave did not change (one browser look, bounded as asked).
- The forced states I could not produce with real input in the browser: an unexpected error (the generic message and the footer were checked in the harness only).
