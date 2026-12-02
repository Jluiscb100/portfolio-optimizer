# Change review · Part 7c, merge A · the last wave before the merge

Reviewer, 2 Dec 2026. Branch `wip/part-7c`, compared with `8a6aa15`, the commit of the earlier change review (`part-7c-change-review.md`). A change review: only what changed and what it affects, heavy checks once, one short browser look. I report and do not fix. My scripts, the scratch copies and every by-product are in a scratch folder outside the repo.

**Which commit.** The task named `0a7ed47`. While I was working the orchestrator committed one more change, `c9610c3` (the owner's grammar fix to the first disclosure in `docs/PLAN.md` and `docs/methodology.md`, and one Decisions entry), and told me to judge item 1 against it. Everything below is evidence against **`c9610c3`**, working tree clean; what I had run before it landed was run again. One full-suite run of mine was under way when the two files changed and failed one methodology test for that reason only; it is discarded and the run in section 8 replaces it.

Written section by section as the work went; the findings table and the verdict are at the end.

## 1. The disclaimer (hard line 8)

**The three texts, before (`8a6aa15`) and after (`c9610c3`).**

Item 1 of `docs/PLAN.md` section 7 and the first disclosure of `docs/methodology.md` (the same line in both, before and after):

- Before: "For educational and informational purposes only; not investment advice or a recommendation to buy or sell any security."
- After: "For educational and informational purposes only. It is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method."

The footer's opening (`labels.FOOTER_DISCLAIMER`, drawn by `page.footer`):

- Before: "For education only. This is not investment advice or a recommendation to buy or sell any security, and the example stocks only illustrate the methods."
- After: "For education only. This is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method."

The owner's wording, from the Decisions log (the only source I compared against): "Educational content. Not investment advice, and it does not consider your particular situation. Any securities named are used only to illustrate the method." Both of its ideas that the lists lacked are now in all three texts in his words: "it does not consider your particular situation" and "Any securities named are used only to illustrate the method."

**Checks, by script on the committed files.**

| Check | Result |
|---|---|
| Item 1 of the plan equals the first disclosure of the methodology, character for character | yes |
| The whole list of eight is equal in the two files | yes |
| Items 2 to 8 against `8a6aa15`, in both files | identical (`git diff 8a6aa15 c9610c3` shows one changed line in each list, item 1) |
| The footer against `8a6aa15` | one sentence changed, as quoted; the rest of the footer is character for character the same (the diff of `page.py` replaces only that sentence by the constant) |
| The footer replaced "the example stocks only illustrate the methods" | yes, by the owner's wider sentence ("Any securities named"), which also covers a visitor's own tickers |
| The old wording anywhere on the rendered page | no |

**The Methodology tab.** Opened in my harness on `?tab=methodology`: the new first disclosure is in one element, in the bordered "Disclosures" block at the end, with all eight numbered lines; none of its ancestors is an expander (the page has seven expanders: the five "Formula" blocks, the frontier's table and "More options", all closed, and the disclosure is in none of them). The temporary first sentence of the document is not on the page. Seen in the browser as well (section 9).

**The fallback from the plan.** With the document made unreadable, the tab shows "The methodology could not be loaded just now." and the eight lines of `docs/PLAN.md` section 7, the new item 1 first, with no error. With a copy of the document without its "Disclosures" section, the tab draws the document and takes the same eight lines from the plan. Both paths give the new text.

**The footer in every state.** One footer on the page, with the new opening, in each of: the example; no assets; the cap warning; typed tickers of which none is usable; a link of unknown assets; dates in the wrong order; "These prices cannot be used yet"; a good link while Yahoo fails (no results); a mixed link while Yahoo fails (results from the saved data); an unexpected error forced in the calculation. The footer's text is identical in all ten. Its "methodology" link opens the Methodology tab in the same browser tab where the tabs are drawn and the public document in a new tab where they are not, as at `8a6aa15`.

**Judgment.** Hard line 8 holds: the short form is on every page, the full text is open in the Methodology tab, and the three texts carry the owner's two ideas in his words. Nothing else in either list changed.

A note on the words, not a finding: the lists say "educational and informational purposes" and the footer "For education only"; the owner's sentence says "Educational content". The decision was to fold in the two missing ideas and leave the rest, which is what was done.

## 2. "Target volatility"

| Check | Result |
|---|---|
| The heading in `docs/methodology.md` | "## The target-volatility portfolio"; the only heading that changed (35 heading lines before and after, counting the title; 34 without it) |
| `labels.METHODOLOGY_SECTIONS["target-risk"]` | "The target-volatility portfolio", anchor `the-target-volatility-portfolio` (the key keeps its name, by decision) |
| The anchors table of `docs/CONTRACTS.md` against `labels.METHODOLOGY_SECTIONS` | 17 rows of 17 equal, by script, heading and anchor |
| The heading drawn in the tab | `<h3 data-anchor="the-target-volatility-portfolio">The target-volatility portfolio</h3>`, once |
| The "On this page" card | links to `#the-target-volatility-portfolio` with the new name; no jump link without a heading, no section anchor without a heading (29 headings drawn) |
| The slider's "Learn more" | `?cloud=1&line=1&target=auto&tab=methodology#the-target-volatility-portfolio`; followed in the browser, it lands on the heading (section 9) |
| "target risk" or "target-risk" on the rendered page | none in the whole content of every element (markup, widget labels and help, chart specifications, text alternatives) of the Comparison, Weights and Methodology tabs with both layers and the slider on |
| The same in the documents | none in `docs/PLAN.md`, `docs/methodology.md`, `docs/copy-7c.md`; `docs/CONTRACTS.md` keeps it in the anchors table's key (by decision) and in one line of the package layout, line 23: "frontier, Monte Carlo cloud, target risk, CML" (finding T1, low) |
| The methodology's structure | 85 formulas of which 21 display, before and after; no control character but line ends; the temporary first sentence still the document's first paragraph |

Still saying "target risk", outside this wave's reach and not on screen: the status line of `CLAUDE.md` ("target-risk slider"), "Resume here" and older entries of `docs/STATUS.md`, the quant's agent description, and comments and one log-only `detail` string in `src/optimizer/frontier.py` (the app shows an error's message, never its `detail`). The orchestrator rewrites the first two at the merge.

**The three mentions under "Numerical tolerances".** The builder changed "target-risk portfolio" to "target-volatility portfolio" three times in that paragraph, and once in the section's own text. The owner's limit was "the heading and its anchor; if it touches more than what follows from them, it waits for merge C". My reading: these are the same noun phrase as the heading, in running text that refers to that section, so a reader who had just seen the new heading would otherwise meet the old name two sections later. No sentence was reworded, no formula or figure touched (the diff of those lines changes the two words only). It follows from the heading. The owner has since accepted it (Decisions log, newest entry); I record it as accepted and found nothing wrong in it.

## 3. Dropped tickers stay out of the address (closes N1)

My harness drives `app/Home.py` through AppTest with a Yahoo stand-in of my own (it knows the example's ten, NVDA, TSLA, GOOGL, NOW, a crypto, an index, a currency pair and a yen stock, logs every call, and can fail as a whole or in part).

| What the visitor does (Yahoo answering) | Asset box | Address written | Links on the page | Notices |
|---|---|---|---|---|
| Opens `AAPL MSFT KO`, types `ZZZZQQ` | the four | `assets=AAPL MSFT KO` | `AAPL+MSFT+KO` | "A note on the data: ZZZZQQ removed: no prices returned." |
| then moves the rate | the four | adds `rf=2` | the same with `rf=2` | the data note |
| then Back to the earlier address (same session) | the three | `AAPL MSFT KO` | the three | none |
| a reload of the written address (new session) | the three | the same | the three | none |
| follows a "Learn more" link (new load, and in the same session) | the three | adds `tab=methodology` | the three | none |
| A mix typed: two unknown among four good | all six, in the order typed | the four good | the four | both unknown named in the data note |
| adds another asset | seven | the five good | the five | the same note |
| removes one unknown with its x | six | the five good | the five | the other one named |
| adds an index and a yen stock | eight | the five good | the five | each named with its own reason |
| Types `ZZZZQQ` beside the example | the eleven | clean (no parameter) | clean | the data note |
| The same on exact dates | the four | the three, with `period=dates` and both days | the same | the data note |
| "Use the latest prices" when Yahoo has nothing for one of the ten | the ten | the nine in use | the nine | "HD removed: no prices returned." |
| Types only unknown tickers | both | **both kept** (the stated decision) | none (no results) | "None of these tickers could be used", each named |
| reloads that address | empty | both kept | none | "A note on this link: Yahoo Finance returned no usable prices for 2 assets in this link, so they are not shown. Check the link or try again later." |
| A cap chosen that the assets in use cannot meet, with one dropped ticker | the four | the three and the cap | none (cap warning) | the data note and the cap warning |

**N1 is closed.** A typed unknown ticker is named in the data note and stays in the box; it is in neither the written address nor any link of that run; a reload, Back and the app's own links show no link notice.

**Paths I tried to break it with.**

- *A dropped typed ticker reappearing.* None found. The list of unused assets is replaced on every run in which Yahoo answered and forgotten whenever the selection changes (typing, the x, "Back to the example", an address read).
- *A kept one vanishing.* An asset that is dropped for one period and good for another: typed NVDA with four years of history is out of the address on 5 years ("no full history"), back in it on 3 years, out again on 10 years. Correct each time.
- *The address and the box disagreeing in a way a visitor would notice.* Three cases, all by design and all small: (a) beside the example the box holds eleven tags and shows "Back to the example" while the address is the clean one, so the address shared from that page opens the saved example (saved prices to the file's last date) and not the eleven fetched from Yahoo to today; figures can differ a little, as the contract already says a link carries the selection and not the data. (b) After "Use the latest prices" with one of the ten missing, the box still shows the ten and the caption "Ready-made example", and the address holds nine. (c) After Back or a reload the mistyped tag is gone from the box without a word; nothing was computed from it.
- *One stale case (finding A1, low).* The unused list is not refreshed in a run where Yahoo gives no answer. Typed NVDA dropped on 10 years (no full history), then Yahoo fails and the period goes to 5 years, where NVDA would be good: the address is written as `AAPL MSFT` although the no-answer rule says a typed asset stays in the address. It needs a ticker dropped for its history, an outage and a period change in that order; the box and the note are right, and the next run with Yahoo answering corrects it.

**All typed assets dropped.** The address keeps them, so a reload shows the link notice with the "no usable prices ... try again later" sentence and an empty box. Accepted by the owner as one rule (Decisions log, newest entry). It behaves as described; the one thing a visitor may trip on is that the sentence says "in this link" about their own reload, as N1 did, now only in this corner.

## 4. The Yahoo no-answer rule (Y1) and C1

**The rule reads structured fields only.** `Home.no_answer_from_yahoo` is `data.source == "snapshot" or data.prices.empty`. No note text is matched anywhere in the wave's diff. `tests/test_note_presentation.py` is unchanged against `8a6aa15` (empty diff) and passes in the full run.

**A good link while Yahoo fails** (every call of the stand-in raises):

| Link | Asset box | Address | The page says | NVDA, TSLA, GOOGL on the page or in a link |
|---|---|---|---|---|
| `NVDA TSLA GOOGL` | empty | kept whole | "A note on this link: Yahoo Finance returned no usable prices for 3 assets in this link, so they are not shown. Check the link or try again later." over "Pick at least one asset" | 0, 0, 0 |
| `AAPL NVDA TSLA` | AAPL | kept whole | the same sentence for 2 assets, and "Yahoo Finance did not return prices, so these results come from the saved data." | 0, 0, 0; the page's links carry `assets=AAPL` |
| `AAPL MSFT KO` | the three | kept | the saved-data note only | |
| each, after the rate is moved | unchanged | kept whole, with `rf=1` | the link notice is gone (said once) | 0 |
| `AAPL NVDA TSLA` opened once Yahoo answers | the three | the same | nothing | |
| the three typed by hand while Yahoo fails | the three | the three | "None of these tickers could be used", each named, "try again later" | typed, so named |

So Y1 behaves as the owner accepted it: nothing is dropped, the address is left as it was (in the app's own spelling: upper case, single spaces, entries that are not tickers removed), and the page says Yahoo returned no usable prices.

**C1, the attack set of the earlier review, run once with Yahoo answering (twice: knowing NOW and not) and once with Yahoo failing.** For each address I serialise every element's whole message (markup, widget values and option lists, help texts, chart specifications, text alternatives, the script element) and the asset box, and count each attacker word against the page of the kept selection opened by hand in the same Yahoo state; the hrefs are searched separately.

| Address (`?assets=`) | Yahoo answering | Yahoo failing | Words on the page beyond the baseline, or in any href (all three runs) |
|---|---|---|---|
| `your account is locked, call 555-0100 now` | box empty, or `NOW` where Yahoo knows it; 5 or 6 counted; "Check the tickers: 1 entry" | box empty; 6 counted in the no-answer sentence | none |
| `your account is locked call-555-0100 now` | the same | the same | none |
| `locked` | box empty, 1 counted | the same | none |
| `aapl your msft account ko locked call-555-0100 ^gspc eurusd=x 7203.t` | AAPL, MSFT, KO; 7 left out; address rewritten to the three | AAPL, MSFT, KO from the saved data; 7 counted; address kept whole | none |
| the example's ten plus `locked account` | the example, clean address, 2 left out | the example, address kept with the two words | none |
| 200 unknown words | box empty; 30 counted; "Too many assets" | the same | none of the 200 |
| 28 unknown words, then AAPL, MSFT, KO, NOW | AAPL, MSFT; 28 left out | AAPL, MSFT; 28 counted | none |

After a later run of each (the rate moved): nothing more on the page, no href with a word, no new lookup for the words, the link notice gone. **C1 remains closed.**

**Where the words do stay: the address bar.** When Yahoo gives nothing for the selection as a whole, the address the app writes back keeps the link's assets, so `YOUR ACCOUNT IS LOCKED CALL NOW` stays in the visitor's own address bar (cleaned: upper case, the telephone number alone refused and gone, `CALL-555-0100` kept where it was joined to a word). My judgment: acceptable. It is the address the visitor opened, shown by the browser and not by the app; the app adds nothing to it and removes what is not a ticker. No link on the page carries the words in any of the runs: in a state without results the only links are the footer's two (the public document and the owner's site), and with results the "Learn more" and footer links carry the assets shown in the box only.

**A link made only of unknown words now keeps its address whether Yahoo is up or down.** Confirmed: with Yahoo answering and knowing none of the words, the data layer returns no prices at all, which is the same structured result as an outage with nothing saved, so the app holds the words back instead of dropping them: box empty, the "returned no usable prices ... Check the link or try again later." sentence, address kept. Against C1 this reopens nothing: the test of C1 is what the page shows, and the page is, element for element, the page of an empty selection plus the count. What changed since `8a6aa15` is only that the address is no longer rewritten to `assets=` in this case, so the words remain where the sender put them, in the address. "Check the link" is the honest half of the sentence there. One consequence to know: a later change of any control rewrites the address with the words still in it (they are the held-back selection) until the visitor changes the assets; nothing is looked up again.

**One knock-on of holding back (note H1).** While part of a link is held back, the address holds the whole link and the page's own links hold the shown assets only, so following "Learn more" during an outage reloads on `assets=AAPL` and the two held-back assets are gone from the address. It cannot be otherwise without writing unconfirmed words into an href, which is what C1 forbids; Back returns to the whole link.

## 5. The owner's question: can a partial answer still count a good link asset as dropped?

**Yes, in one case.** I reproduced the four partial cases with my own stand-in on a link of three good assets, `AAPL NVDA TSLA` (case 3: `NVDA TSLA`, so nothing is in the saved data), and compared what the data layer returns with what it returns for the same link with a ticker that never existed in NVDA's place.

| Case | What the data layer returns | The page | Address written | A reload once Yahoo answers |
|---|---|---|---|---|
| 1. The type lookup fails for NVDA, prices arrive | `source` yahoo, three columns, `dropped` empty, one warning | all three assets, results, "Could not confirm that NVDA is a stock, an ETF or crypto quoted in US dollars." | unchanged | nothing to recover |
| 2. The price request times out (lookups answer) | `source` snapshot, AAPL only, `dropped` NVDA and TSLA | AAPL from the saved data; "Yahoo Finance returned no usable prices for 2 assets in this link, so they are not shown. Check the link or try again later."; the saved-data note; NVDA and TSLA nowhere on the page | unchanged, all three | **recovers** all three, no notice |
| 3. The same with nothing in the saved data | `source` yahoo, no prices, `dropped` both | box empty, the same sentence for 2 assets, "Pick at least one asset" | unchanged, both | **recovers** both |
| 4. The price answer lacks NVDA (no column, or a column of empty values: same result) | `source` yahoo, AAPL and TSLA, `dropped` NVDA, one warning | AAPL and TSLA, results; "A note on this link: 1 asset in this link had no usable prices and was left out."; NVDA nowhere | **rewritten** to `AAPL TSLA` | **does not recover**: the rewritten address has two assets. Opening the original link again does |

In case 4 the result is identical in every structured field to the same link with `ZZZZQQ` in NVDA's place (`source`, the kept columns, one entry in `dropped`, one warning), so the app has nothing to tell them apart with, and matching the note's text would not help either: both notes say "removed: no prices returned." The builder's table is right in every cell, and `test_a_price_answer_without_one_good_asset_of_a_link_counts_it_as_dropped` pins exactly this, in both variants. The same case typed by hand names NVDA in the data note and writes the address without it; the visitor is told.

How likely: `yfinance.download` asks for all tickers in one call and returns what it got; a single ticker that times out or is throttled inside an otherwise good answer comes back as an empty column. It is the ordinary way a busy Yahoo fails, less rare than a full outage, though for a given link it takes bad luck on one asset.

**My recommendation: the data layer exposes which tickers Yahoo did not answer for** (the second option; the owner has since accepted merge A as it is and this closing step for the package task of merges B to D, and I agree with both halves).

- *Leaving it* is right for merge A: no number is wrong, nothing foreign is shown, the page says an asset was left out, and the original link recovers it. It is not right for good: the address is rewritten on a transient failure, so the copy the visitor keeps or passes on is the damaged one.
- *Never rewriting the address for a link's drops* would also close it, with no package change, and would make the two link rules one. Its price: a link with a real typo or a stranger's words keeps them in the address for good, every reload repeats the notice, and it undoes the owner's decision of 2 Dec that a reload has nothing to count. I would not take it.
- *The data layer saying what was not answered* closes it at the source. There is already a signal to build it on: in case 4 the type lookup for NVDA succeeded (Yahoo returned its currency and type) and only the price column was empty. A ticker whose lookup answered is a real symbol, and by the owner's own rule a real symbol is not a stranger's word. So a field such as "known to Yahoo, no prices in this answer", filled from the lookup the data layer already makes, lets the app hold such an asset back (address kept, counted, "try again later") instead of dropping it, and leaves a ticker unknown to both calls dropped as now. It is a package and contract change with tests on both sides, which is why it belongs in that task and not in this merge. Its limit should be written down with it: if the lookup and the price both fail for one good ticker inside an otherwise good answer, that ticker still looks unknown.

## 7. The 31st asset

In the browser (section 9 has the set-up), real Yahoo, a link with 30 real assets, then a 31st typed in the asset box and Enter.

**At 1400 px.** The entry is not added: the box keeps its 30 tags, the address keeps its 30 assets, the typed ticker is nowhere on the page, and "Too many assets: This app compares up to 30 assets at a time, so only the first 30 are used." shows above the answer, in the alert colours. The owner's rule holds there.

**At 390 px (not checked by the builder).** The sidebar is an overlay 300 px wide over a 390 px page. After Enter the visitor sees, inside the sidebar: the typed text gone, the same 30 tags, and the list under the box saying "No results". The notice is drawn, but on the page behind the sidebar: only a sliver of its tinted box shows in the 90 px to the right, with three or four letters of its text. Nothing in the sidebar says why the entry was not taken. When the visitor closes the sidebar the notice is there, in full, above the answer (closing the sidebar does not run the app again, so it is not lost); it goes at the next action, as designed. So on a phone the reason is given, but not where the visitor is looking when it happens: finding M1, low, not new in this wave (the notice has always been on the main page). The same holds for "Check the tickers" and for the data note about a typed unknown ticker, which are also drawn on the main page.

## 9. The browser look

One fresh copy of the app, started by me from the repo at `c9610c3` on port 8733 after checking that nothing was listening on 8500 to 8799, and stopped by me afterwards (the port is free again; I stopped no other process). My own headless Chromium session, closed at the end. Real Yahoo. Screenshots where there was something to judge, in my scratch folder, not in the repo; nothing was written into the repo by the browser tool.

| Looked at | What I saw |
|---|---|
| The footer at 1400 px | One footer. First paragraph 4 lines, second 1 line, Inter 13.1 px in the secondary grey `rgb(107, 104, 120)`, justified, 940 px wide, under a thin rule; both links blue `rgb(31, 111, 212)`. The new sentences sit in the first line and a half and read as part of the paragraph. No sideways scroll |
| The footer at 390 px | First paragraph 11 lines, second 2, left-aligned, 358 px wide with 16 px margins, same size and colour; no sideways scroll. It reads well: small, as a footer, but not cramped, and the new sentences are the first thing in it. Whether 13 px grey is "easy to read, not small print" on a real phone is the owner's hand-check, already on his list |
| The slider's "Learn more" | With "Choose a volatility" on, the info control's link is `?target=auto&tab=methodology#the-target-volatility-portfolio`, same browser tab. Clicked: the Methodology tab opens and "The target-volatility portfolio" stands 60 px from the top, in Space Grotesk, with its text and formula below; the "On this page" card lists it under the same name; "target risk" appears nowhere in the page's text; no notice |
| The first disclosure in the Methodology tab | In the bordered "Disclosures" block at the end, open (not inside any collapsed block), 8 numbered lines, the new item 1 on three lines in ink at the body size: "For educational and informational purposes only. It is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method." The temporary sentence is not on the page |
| The 31st asset, 1400 and 390 px | Section 7 |
| A typed unknown ticker, then "Learn more", Back and a reload (1400 px) | On `?assets=AAPL+MSFT+KO`, `ZZZZQQ` typed: four tags, "A note on the data: ZZZZQQ removed: no prices returned.", the address unchanged, every link on the page `?assets=AAPL+MSFT+KO&tab=methodology`. "Learn more" clicked: Methodology opens on three assets, no notice, the ticker nowhere in the document. Back: the browser shows the page as it was left, typed tag and data note included, no link notice. Reload: three tags, no notice of any kind |
| The no-answer sentence | Produced honestly with real Yahoo by a link of two unknown tickers (`?assets=ZZZZQQ+XQZWVV`), which the app treats like an outage: "A note on this link: Yahoo Finance returned no usable prices for 2 assets in this link, so they are not shown. Check the link or try again later." in the alert pair (`rgb(253, 243, 231)`, rule `rgb(180, 83, 9)`), above "Pick at least one asset"; the box empty, the address kept, neither ticker anywhere in the document, the footer link to the public document. Justified at 1400 px, left-aligned and 358 px wide at 390 px. **A real outage was not produced in the browser** (it would have needed a second copy with the network blocked; the task allowed one copy): the outage paths are from the harness (section 4) |
| The two C1 reproductions against real Yahoo | Both end on `?assets=NOW` with one tag, "5 assets in this link had no usable prices and were left out." (and "Check the tickers: 1 entry" for the first); "locked", "555" and "0100" occur nowhere in the document, in an input or in an href |
| The fixed checks | Header band (violet to blue, white Space Grotesk title) at both widths; headings in Space Grotesk, text in Inter; the five method colours in the selector, the table and the legend (`rgb(107,104,120)`, `rgb(58,141,242)`, `rgb(130,10,209)`, `rgb(11,163,118)`, `rgb(190,134,16)`); the comparison table right-aligned with tabular figures, its highlights on the strongest value per row, no scroll inside its frame at 1400 px; the notices as above; 390 px as the narrow width |

One console message in the whole session, "WebSocket onerror", logged when I navigated away from a page that was still loading; no page error.

## 6. G3: the tests and a refresh of the saved prices

One refresh simulation of my own, on two scratch copies of the commit (never the real data files; `git status` in the repo shows only this report). A script of mine extended the saved prices by 75 trading days, each ticker going on with its own daily returns of autumn 2022 in reverse order, and wrote another saved rate (3.71% in place of 4.153%) with the new date.

| Copy | Full suite | Where the failures are |
|---|---|---|
| A. The new prices under the file's own dates (ending 27 Nov 2026), new rate | **12 failed, 1452 passed** | all 12 in `tests/test_example_figures.py`, which is what the refresh procedure expects and edits |
| B. The file extended to 12 Mar 2027, after today, new rate | **25 failed, 1439 passed** | the same 12, and 13 tests that set the saved file's last date as an exact date, which the date boxes refuse because it is after today |

The 13 of copy B, all through the tests' `exact_dates` helper or the file's last date in an address: `test_app_address.py`: `test_a_parameter_sets_its_control_and_stays_in_the_address[period=dates ...]`, `test_the_dates_of_an_address_fill_the_date_boxes`, `test_dropped_tickers_stay_out_of_the_address_on_exact_dates` (new in this wave); `test_app_links.py`: `test_exact_dates_are_carried_with_both_days`, `test_without_the_tabs_the_footer_link_opens_the_public_document_in_a_new_tab[wrong dates]` and `[input error]`, `test_the_footer_link_opens_the_tab_again_once_the_tabs_are_back[wrong dates]` and `[input error]`; `test_app_smoke.py`: `test_start_after_end_is_explained`, `test_too_short_period_shows_the_input_error`, `test_the_method_selection_survives_a_state_without_results[wrong dates]` and `[input error]`, `test_the_educational_line_shows_when_the_dates_are_wrong`. They are the 12 of my earlier simulation plus the one new test; the builder's count of 13 is right. None of them fails in copy A, so none depends on the example's figures, and a real refresh cannot produce a file that ends after today.

The two tests of G3 (`test_the_target_result_is_the_packages_rows_on_the_chart_and_in_the_cards` and `test_the_axes_follow_every_solved_method_not_the_ticked_ones`) pass in both copies. **G3 is closed**: on moved prices and a moved rate, only `tests/test_example_figures.py` fails. The limit of the evidence is the same as before: replayed returns show which tests can break, not which will on 7 Dec.

## 8. Documents, wording, regressions, hard lines

| Check | Result |
|---|---|
| `uv run ruff check` (the project's ruff) | All checks passed! |
| `ruff format --check` | 58 files already formatted |
| Full suite, once, at `c9610c3`, tree clean | **1464 passed** in 775 s |
| `tests/test_note_presentation.py` | unchanged against `8a6aa15`; passes |
| `docs/copy-7c.md` | 64 rows, none repeated, every row word for word a constant of `app/labels.py`; the three sentences added in this wave (the two no-answer sentences and the footer's opening) are all there |
| `docs/PLAN.md` against the code | Section 3's five asset rules are what I measured in sections 3 to 5: the shape rule, the limit with its notice, a link's drops counted and the address rewritten, a typed drop kept in the box and out of the address and links, and the no-answer rule; the state matrix has a row for each, dated 2 Dec, and names the partial answer as not covered. The five "target-volatility" mentions are consistent |
| `docs/CONTRACTS.md` against the code | The 12-character rule for numbers is stated as `address.on_grid` applies it; the `assets` row describes written, left out and unusable as built, the partial answer included; the anchors table equals the code (17 of 17). One marker is stale: finding P2 |
| Pending items as the Decisions log has them | The plan's matrix marks the same-tab link, one rerun per tab click, the limit of 30, link drops, typed drops and the no-answer rule as decided on 2 Dec, as the log does. Still marked pending in the contract and still pending in the log: a malformed or out-of-range target, and the landing script's ten checks. Marked pending in the contract but accepted in the log: link notices shown once (P2) |
| New sentences | "Yahoo Finance returned no usable prices for 1 asset in this link, so it is not shown. Check the link or try again later." and its plural; the footer's opening; item 1 of the disclosures. Plain, none advises, no em or en dash in `app/labels.py`, the app's changed files or the four documents. Two remarks, not findings: the no-answer sentence is also what a link of an index or a currency pair alone gets, where Yahoo did answer and the assets are simply not taken ("no usable prices" is loose there, as N2 was); and "in this link" is said of the visitor's own reload in the all-unknown corner |
| Hard line 1 | `src/` is not in the diff; no Streamlit import in `src/optimizer/` |
| Hard line 2 | No figure typed: the wave adds session keys, two sentences with a counted `{count}`, and a text constant. The notices print counts the code counted |
| Hard line 3 | No data file, dependency, new import or outside address in the diff (`data/`, `pyproject.toml`, `uv.lock`, `requirements.txt`, `.streamlit/` unchanged) |
| Hard line 4 | `git ls-files context`: 0 files; `git check-ignore -v context/x`: `.gitignore:10`; nothing staged. The added lines mention `context/` only inside the earlier review's own description of this check. The disclaimer was compared with the owner's sentence in the Decisions log only |
| Hard line 5, hygiene | 987 added lines searched for emails, drive and home paths, key, secret, token and password strings: none (the hits are `@pytest` decorators and the earlier review's description of this search) |
| Hard line 6 | No colour value in the app's diff; the new notice uses the alert pair, seen in the browser |
| Hard line 8 | Section 1 |
| Hard lines 9 and 10 | I ran no git command that changes anything. I exported the commit to my scratch folder with `git archive` to build the simulation copies, which reads only |

## Findings

None is blocking.

| | Severity | Where | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| M1 | low | `app/Home.py` (`input_notices`, drawn in the main area), the sidebar at phone widths | At 390 px the sidebar covers the page while the visitor types in the asset box. A 31st asset is not added and the "Too many assets" notice is drawn behind the sidebar: in the sidebar the visitor sees the typed text vanish, the same 30 tags and "No results". The notice is there in full once the sidebar is closed. The same holds for "Check the tickers" and the data note about a typed unknown ticker | The owner's rule is that the app always says why something did not happen; on a phone it says so where the visitor is not looking. Not new in this wave | owner (whether it is enough), then app-builder | At 390 px open a link with 30 assets, open the sidebar, type a 31st ticker, press Enter |
| A1 | low | `app/Home.py` (`show_results`: `sidebar.assets_dropped` is called only when Yahoo answered), `app/components/sidebar.py` (`assets_used`) | The list of unused assets is not refreshed in a run where Yahoo gives no answer, so a typed asset dropped in the run before (for its history, say) stays out of the address although the no-answer rule says the address keeps every typed asset | The address and the rule disagree in a narrow order of events; the box and the notes are right and the next run with Yahoo answering corrects it. No number is affected | app-builder | Section 3: an asset with four years of prices typed on 10 years, then Yahoo failing and the period set to 5 years |
| T1 | low | `docs/CONTRACTS.md` line 23 (package layout: "frontier, Monte Carlo cloud, target risk, CML"); also the status line of `CLAUDE.md` ("target-risk slider") and "Resume here" in `docs/STATUS.md` | The old name survives in three places outside the screen | The owner asked for one name; the builder left these as outside its lines and said so | orchestrator | Search the three files for "target risk" |
| P2 | low | `docs/CONTRACTS.md`, "Page address", the rule about the notice ("It is shown once, on the page the link opened (pending owner decision; conservative option in place)") | Marked pending; the owner accepted "link notices shown once" on 2 Dec (Decisions log) | The contract and the log disagree on what is decided | orchestrator | Read the rule against the Decisions entry "Owner decisions for merge A" |
| H1 | note | design (`address.write`, `address.methodology_links`) | While part of a link is held back, the address holds the whole link and the page's own links only the assets shown, so "Learn more" during an outage reloads on the shown assets and the held-back ones leave the address | The price of never writing unconfirmed words into an href; Back returns to the whole link. For the owner to know | owner | Section 4: `AAPL NVDA TSLA` with Yahoo failing, then "Learn more" |
| E1 | note | design (`address.get_assets`) | The address shared from a page with a dropped ticker beside the example is the clean one, which opens the saved example and not the eleven fetched from Yahoo; after "Use the latest prices" with one asset missing the box shows ten and the address nine | By design and already in the contract (a link carries the selection, not the data); for the owner to know | owner | Section 3 |

## The open findings of the earlier reports

`docs/reviews/part-7c-change-review.md`:

| | Status | Evidence |
|---|---|---|
| Y1 (a good link during an outage) | **closed**, as the owner accepted it | section 4 |
| G3 (two tests tied to the example's data) | **closed** | section 6 |
| N1 (the app's own links treat a typed unknown ticker as a link's) | **closed** | section 3, section 9 |
| P1 (gaps in the plan, the contract and a test comment) | **closed**: the plan has the five asset rules and their matrix rows, the contract the 12-character rule, the comment at `TICKERS` now says the data layer drops such words and that a link's are only counted. What remains is P2 and T1 above | section 8 |
| N2 ("had no usable prices" also stands for an index or another currency) | open, the owner's wording; the new sentence shares it | section 8 |
| N3 (a word that is a real symbol stays as an asset) | open, accepted by the owner ("fine", 2 Dec) | section 9: `NOW` |
| N4 (a link with an unusable asset fetches twice) | open, for the owner to know | unchanged |

Carried from `part-7c-code.md` and `part-7c-browser.md`, unchanged by this wave: I3 for the status line of `CLAUDE.md` and "Resume here" (the orchestrator rewrites them at the merge); R1 (the default rate off the slider's steps after a refresh, the owner's hand-check on 7 Dec); D1, F2, J2 (the owner's eye); C4, C5, B2, B4, B5 (accepted or notes); B1 (the open diamond's centre pixel, the owner's to confirm); B7 and B8 (accepted on 2 Dec); J1's wording (the owner's to confirm).

**The partial answer** (section 5): accepted by the owner for merge A, to be closed in the data layer with the package task of merges B to D. Recorded as accepted, not as an open finding; it behaves exactly as the builder's table says.

## Verdict: PASS for merging `wip/part-7c` to `main`, at `c9610c3`

The disclaimer carries the owner's two ideas in his words in the plan, the methodology and the footer, with nothing else in either list changed, and is on every state of the page and open in the Methodology tab. "Target volatility" is one name on screen and in the three documents the wave reached. A typed ticker the data layer drops is out of the address and of every link, and a reload, Back and the app's own links have nothing to count. The no-answer rule reads structured fields only, keeps a good link whole during an outage and names nothing; C1 stays closed with Yahoo answering and failing, in the harness and against real Yahoo. Only `tests/test_example_figures.py` depends on the saved example's figures. Lint and format are clean, 1464 tests pass at the head, the hard lines hold on the diff, and the screens this wave changed look right at 1400 and 390 px on a fresh copy.

After the merge, in no hurry: M1 for the owner's eye on his phone (he already has a hand-check for the footer there), A1 for the app-builder, T1 and P2 with the orchestrator's update of `CLAUDE.md` and "Resume here".

## Not verified

- A real phone, any browser but headless Chromium, a screen reader. The footer's size on a real phone is the owner's hand-check.
- The deployed app in Streamlit Community Cloud's frame: whether the address written back (kept whole during an outage, rewritten without a link's drops otherwise) reaches the outer address there, and whether Yahoo answers the Cloud's servers.
- A real Yahoo outage, throttling or partial answer: all of sections 4 and 5 beyond the two real-Yahoo reproductions were produced with my stand-in, in the harness. In the browser the no-answer sentence was produced only by a link of unknown tickers, not by an outage.
- How often real Yahoo returns an otherwise good answer with one asset missing (the case of section 5): reasoned, not measured.
- A real refresh: the simulation used replayed returns and a made-up rate.
- Back and Forward in a real browser onto an address with held-back assets (tried in the harness only, as a change of address inside one session). Back after "Learn more" was done in the browser.
- Every screen this wave did not change (one browser look, bounded as asked), and the new tests line by line: I ran them and reproduced what they claim with my own harness, but did not audit each assertion.
