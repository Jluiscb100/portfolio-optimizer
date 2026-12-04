# Merge G review · code and browser

Reviewer, 4 Dec 2026. Branch `wip/corrections-2` at `e78898c`, against `main` at `1731be2` (`git diff 1731be2..e78898c`, 24 files). Scope: `docs/PLAN.md` Part 10, items N01 to N24 as built. Out of scope on purpose (waiting for the owner): N06 (proposal only, `docs/answer-forms-n06.md`), the new sentence of the Assets "?" (N02), the methodology's date line (N17).

## Verdict

**FAIL**, on one medium finding (G-1) that is small to fix. Everything else in Part 10 that was built checks as written in the browser with real clicks and taps, apart from what is already logged as pending the owner (N12's typed-date error, N05's reading). The rest of the findings are low.

## Findings

### G-1 · medium · data-engineer · A real ticker can be told "Assets go by their ticker"

**What.** The N02 rule in `src/optimizer/data.py` (`_no_prices`) gives the long note (`REASON_NO_PRICES_UNKNOWN`) to any ticker with no prices whose Yahoo lookup did not answer. A failed lookup and a lookup that found nothing look the same (`quote_info` returns `(None, None)` for both). So when Yahoo is down or rate-limiting, for both the download and the lookup, a real ticker outside the saved data is removed with: "NVDA removed: no prices returned. Assets go by their ticker, a short code such as TSLA for Tesla. You can look one up on Yahoo Finance." Before this merge it read "NVDA removed: no prices returned."

**Why it matters.** It tells a visitor who typed a correct ticker that they don't know what a ticker is, at the moment the app is already failing them. The brief asked whether any real ticker gets this note: yes, in an outage. Ordinary paths are right: the saved data's tickers keep the short note (`from_saved`), and a ticker Yahoo's lookup confirmed keeps "Yahoo Finance sent no prices this time. Try again later."

**Reproduce** (offline, no network). With `download_yahoo` raising and `quote_info` returning `(None, None)` for every ticker, `get_prices(["NVDA"], date(2023,1,2), date(2025,11,28))` gives these notes: `Yahoo Finance returned no prices for these tickers. Check the symbols or try again later.` and `NVDA removed: no prices returned. Assets go by their ticker, a short code such as TSLA for Tesla. You can look one up on Yahoo Finance.` The tests pin this as intended: `test_no_answer_note_when_yahoo_sends_nothing_and_nothing_is_saved` and the `test_note_presentation.py` outage scenario now expect `REASON_NO_PRICES_UNKNOWN` there.

**Suggested direction (the owner of the file decides).** Give the long note only when Yahoo answered for something in the same request: the download returned prices for at least one ticker, or the lookup answered for at least one. When nothing answered at all (the `not known` branch of `_prices_for`, with no lookup answers), keep the short note. The owner's check ("Tesla" and ZZZZQQ) still passes with this change.

### G-2 · low · app-builder · A test whose name is no longer true, and a weaker check

`tests/test_app_address.py::test_two_hundred_unknown_words_in_a_link_cost_thirty_lookups_and_show_nothing`. The words now do show: the limit note names the 170 that were cut (`T030` to `T199`). The old check `"T0" not in page_and_box(at)` (none of `T000` to `T099` shown anywhere) became `"T000" not in page_and_box(at)`, which checks one word of the thirty that are used. Suggested: rename the test, assert that no word in `MANY[:30]` shows on the page or in the box, and assert the limit note equals `limit_note(MANY[30:])`.

### G-3 · low · app-builder · An assertion that tests the test itself

`tests/test_app_address.py::test_the_notice_sentences_are_plain_single_sentences` adds `assert "—" not in limit_note(["IBM", "KO"])`. `limit_note` is the test's own helper, so the line always passes. The app's sentence is still pinned elsewhere (`test_the_limit_is_one_number_in_one_place` compares `labels.assets_limit(30, ["IBM"])` with the exact text), so no coverage is lost. Suggested: check `labels.assets_limit(30, ["IBM", "KO"])` instead.

### G-4 · low · app-builder, owner's call · The weights file does not say which settings made it

N18 reads "dates and settings in the file name like the other CSV files". The other files carry dates only, and so does `portfolio-weights-2021-11-29-to-2026-11-27.csv`. Nothing in its name or its content records the cap, the risk-free rate or the estimators, although the weights depend on all of them. Two downloads with caps of 25% and 40% get the same name. The statistics file at least carries `risk_free_rate` as a column. The columns are the method keys (`equal_weight`, `min_variance`, `max_sharpe`, `risk_parity`, `inverse_volatility`), in the snake_case of the other files. Not logged as a decision. Suggested: ask the owner whether "settings" means the cap (for example `...-cap-30.csv`) or whether dates only is fine.

### Notes (not findings)

- **"Back to the top" adds one history entry and `#po-methodology-top` to the address** (history length 2 to 3 on the first press; Back then returns to the same tab at the same place). The "On this page" links already work the same way (the same plain `href="#..."`), so this is not a regression. Opening a link that carries the fragment lands on the list (checked at 390 px).
- **Footer at 768 px is justified, not left-aligned.** This follows `CLAUDE.md` (left only below about 640 px, and the footer line is wide at 768). Hyphenation is on and the screenshot shows no wide gaps. At 390 px it is left-aligned with `hyphens: manual`. The brief expected left at 768: if the owner wants that, it is a change to the rule, not a bug.
- **At 1024 px the comparison table (971 px) is wider than its frame (904 px) and the swipe hint is hidden** (it shows from 640 to 1023 px). This came before this merge and is outside Part 10; I mention it for a later pass.
- **Brief open-then-close at 768 px.** With a stored "open" choice, a reload at 768 px showed the panel open for the first sample (at most 250 ms), then closed. The builder had already logged this.

## Code review, item by item

| Item | Built as written | Notes |
|---|---|---|
| N01 | yes | The "?" is a separate `st.markdown(help=...)` beside the checkbox, in a container with key `po-exact`. The help text is unchanged. |
| N02 | yes, apart from G-1 | Exact text in `REASON_NO_PRICES_UNKNOWN`. Saved-data tickers and lookup-confirmed tickers keep their notes. |
| N03 | yes | The Name column is hidden below 640 px and the name sits under the ticker (`.po-asset-name`). Number columns have a 4.5rem minimum. |
| N04 | yes | `.po-table-wrap { margin-right: 0 }` at 640 px and below. The desktop margin is unchanged. |
| N05 | yes (conservative reading, pending the owner) | The box spans the column and the content keeps 50rem. The answer card and the expander are 2.5rem in from 641 px. |
| N07 | yes | Names under the tickers in Weights at every width. The Data tab keeps its own rule. |
| N08, N14 | yes | `anchor.js` presses Streamlit's own control at most once, after the panel is drawn, only when its state differs from the width rule. The wait is bounded at 5 s. There is no loop and no history entry. If Streamlit renamed `data-collapsed`, the worst case is one press on a missing control, which does nothing. |
| N09 | yes | `visibility: visible` below 1024 px. The header's `position: relative; z-index: 1` (the 3 Dec fix) stays. |
| N10, N22 | yes | Measured below. |
| N11 | yes | Capture-phase `keydown`. It reads only `e.key`, runs only at 640 px or less and only inside `stMultiSelect`, then blurs once after 150 ms. No synthetic events. If Streamlit renames the box, it does nothing. |
| N12 | partly (pending the owner, logged) | `last_price_day` gives today, or the Friday before on a weekend. The address parser uses the same bound (`parse_date`, and the from >= to check), so a link with `to=` a weekend day falls back with the usual notice. Typing a later date still shows Streamlit's own "Date set outside allowed range" error. |
| N15 | yes | First column at least 13rem from 641 px. |
| N16 | yes | `ASSETS_CUT` now holds the list. Typed runs and links share one path. The list is not shortened (pending the owner). |
| N17 (part) | yes | 20 links, one per section, all to `#po-methodology-top`. |
| N18 | yes, see G-4 | Deferred download (`ignore_rerun`). Fractions at full precision. A method with no result keeps an empty column. |
| N19, N23, N24 | yes | Exact texts. N23 keeps "Hover over or tap the chart to read a date." after the owner's two sentences (pending the owner). Effective N is "higher". |

**Hard lines.** No `streamlit` anywhere in `src/optimizer/`. Numbers still come from code (the weights file is the package's own series; `test_the_weights_file_holds_the_packages_weights_one_column_per_ticked_method` compares them exactly). `context/` and `.playwright-mcp/` are ignored (`.gitignore` lines 10 and 12) and nothing under them is tracked (`git ls-files` is empty). The added lines of the diff contain no secrets, private paths or e-mail addresses, and no em dash in `app/` or `src/`. The one colour added is `#6B6878`, the secondary text colour, which is in the palette. The disclosures are intact: the footer shows the short form at every width, and the methodology still has its eight disclosures (the test now skips the "Back to the top" block when it looks for the last block). `uv run ruff check`: all checks passed. Tests: the orchestrator's full run at `e78898c` (1724 passed). I ran no pytest here, to spare memory.

**Merge F behaviour.** The panel's "<<" closes by real click at 1440, 1280 and 1024 px. H01's buttons work at 768 and 390 px. H07 still removes a rejected chip: after ZZZZQQ, 10 chips, none of them ZZZZQQ. A 32-ticker link and a 32-ticker typed run each keep 30 in the address.

## Builders' choices pending the owner (as found)

1. **N12.** The calendar offers no day after today (5 to 7 Dec are disabled on 4 Dec). A date typed past the limit still shows Streamlit's "Error: Date set outside allowed range. Please select a date on or before..." (reproduced at 1280 px by typing day 20 into "To"). The alternative: no limit on the box and a silent clamp in the app.
2. **N05.** From 641 px the answer card and the "Start here" box end 2.5rem short, on the tables' edge: 1160/1160/1160 at 1280 px and 1320 x3 at 1440 px. The alternative keeps a 40 px step.
3. **N16.** The list of what was left out is not shortened: a 200-word link would name about 170.
4. **N23.** "Hover over or tap the chart to read a date." kept after the two new sentences.
5. **N08 note.** At 768 to 1023 px the panel can show open for a moment before the script closes it. A reload at 1024 px or wider always opens it, whatever was chosen before.
6. **N10 note.** The method label spans its cell, so a tap between a name and its "i" ticks the box.
7. **N04 (for the owner's phone check).** With no right margin at 390 px, the tables reach the column edge. On Community Cloud, check that the badge does not cover the last column (H02 had added the phone margin for that).
8. **G-4.** Whether the weights file name should carry the cap.

## Browser pass

A fresh copy, `uv run streamlit run app/Home.py --server.port 8620 --server.headless true` (port checked free), stopped at the end. Headless Chromium (Playwright's headless shell 1243), a fresh context per width: mouse at 1440, 1280 and 1024; touch and mobile emulation at 768 and 390; one plain mouse context at 390 and at 768. Every control was pressed with `page.mouse.click` at its centre, after the pointer moved there, or with `page.touchscreen.tap`. `elementFromPoint` was read at the same point before each press, and it was the intended control every time. Scripts and screenshots are in the reviewer's scratch folder only. `git status` was clean at the end.

| Check | 1440 | 1280 | 1024 | 768 touch | 390 touch | 390 mouse |
|---|---|---|---|---|---|---|
| Panel on load (N08) | open | open | open | closed | closed | closed |
| Load with a stored "open" (N14) | | | | closed (mouse; open for at most 250 ms first) | | closed, all 12 samples |
| "<<" closes, real press (N09) | yes | yes | yes | yes, visible without hover | yes, visible | yes |
| ">>" opens | yes | yes | yes | yes | yes | yes |
| "Choose your assets" / "See the results" | n/a | n/a | n/a | opens / closes, focus back on the button | same | same |
| History length after all presses | 2 | 2 | 2 | 2 | 2 | 2 |
| "Exact dates" "?" (N01) | | help shown, box unticked, 0 reruns | | same | same | |
| Panel "?" touch area (N22) | | | | | 26x29 (Period 45x29) | |
| Method "i" touch area (N22) | | | | | 27x27 | |
| Method "i" at the cell's end (N10) | | edges equal | | edges equal | 191/191/191 and 374/374, one line or two | |
| "Tesla" + Enter (N02) | | exact note | | | exact note; list closed, note at y 248 to 413 (N11) | |
| ZZZZQQ + Enter (N02, H07) | | exact note; chip gone, 10 chips | | | exact note; list closed | |
| 32 by link (N16) | | "Left out: IBM, QCOM." | | | | |
| 32 typed (N16) | | "Left out: IBM, QCOM." | | | "Left out: IBM, QCOM." | |
| Right edges: card / expander / table (N05) | 1320/1320/1320 | 1160/1160/1160 | 904/904/904 | 712/712/712 | 374/374/374 (N04: column 16 to 374) | |
| Effective N highlighted (N24) | 10.0 only | same | same | same | same | |
| Last line of "Start here" (N19) | exact | exact | exact | exact | exact | |
| Stats table (N03) | frame 938, scroll 938, Sharpe in | frame 778, scroll 778, Sharpe in | scrolls (704/522) | scrolls (704/693) | Asset frozen + 2 data columns, name under the ticker | |
| Weights names (N07) | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | |
| Weights download (N18) | file named right, 5 columns, each sums to 1, 0 reruns | same | same | same (tap) | same (tap) | |
| Returns text (N23) | exact | exact | exact | exact | exact | |
| "Ending value" / "Max drawdown" lines (N15) | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 2 / 2 (phone) | |
| Back to the top (N17), from sections 2 and 20 | lands on the list (top 0), tab kept | same | same | same (tap) | same (tap) | |
| Page sideways scroll, seven tabs | none | none | none | none | none | |
| Swipe hint | hidden | hidden | hidden | shown | shown | |
| Footer | justified | justified | justified | justified, no gaps | left, no gaps | |

Look and feel, from screenshots at 1280 and 390 px: the violet-to-blue header band; Space Grotesk headings; the method dots in their fixed colours (grey, amber, green, blue, violet); the comparison table's highlight (`#F0EEF5` background, bold ink); the notices in the alert style. Nothing out of place. At 390 px the Weights names wrap in small grey type under each ticker, and the Data tab shows the name under the ticker in the frozen column.

## Change review of the approved builds (7d92d5d)

Bounded change review of `git diff 874c067..7d92d5d` (13 files), against the owner's decisions of 4 Dec in `docs/STATUS.md`. Reviewer on Opus 5.5. The full suite alone at `7d92d5d` (1745 passed) and `ruff` (clean) were run by the orchestrator; here only targeted scripts, one process at a time. Git read-only; `git status` clean at the end (scratch files outside the repo).

**Verdict: PASS.** No findings at Critical, High, Medium or Low. One informational note (G-5).

### 1. N06: Maximum Sharpe named alone when it ties

- **Forms word for word.** A script built every case of `TIE_FORMS` (N1 to N10, the two "3 selected" variants, U1 to U4) from the saved snapshot `data/snapshots/preset_prices.csv` and from `tests/resources/frozen_ties.csv`, with the methods removed as stated, and compared `one_sentence_answer` with the pinned text: identical from both files, all 16. Each pinned text appears verbatim, as a quoted form, in `docs/answer-forms-n06.md`, except "N7, 3 selected", which the document describes in words ("the text is the same with 3 methods"); see G-5.
- **Owner's pattern.** `CAME_CLOSE = "{close} came close, within {margin} in Sharpe ratio."`, `margin` from `format_sharpe(10**-SHARPE_DECIMALS)` = "0.01". No form uses "its Sharpe".
- **Figures from code.** Recomputed independently for four windows (own daily returns x 252, own SLSQP for Maximum Sharpe and Minimum variance, own equal and inverse-volatility weights): Sharpe ratios agree with the package to 4 decimals (AAPL-JNJ-KO: Maximum Sharpe 1.4115, Inverse volatility 1.4088, both print 1.41; Maximum Sharpe 23.6% a year, 13.8% volatility, as in N1; JPM-KO-MSFT 0.1718 / 0.1715; AAPL-KO 0.5229 for Maximum Sharpe and the Risk parity / Inverse volatility portfolio; AAPL-HD-JNJ-KO-UNH 0.8793 shared, Risk parity 0.8769, both print 0.88).
- **Never "close" above Maximum Sharpe.** Random sweep, 543 valid cases on the snapshot (2 to 6 tickers, random windows, rf 0 to 10%, several caps): the rule applied 29 times; the largest Sharpe of any tied method over Maximum Sharpe's was 2.2e-16 (float noise of a method on its weights); no sentence put "tied" with Maximum Sharpe.
- **Frozen file.** All 11,818 filled cells equal the snapshot's (difference 0), its dates are a subset of the snapshot's, each of the eight windows is complete (no empty cell inside). Header says it is cut from the saved file and never refreshed; nothing in `scripts/` writes it.
- **Methodology.** The tie sentence in "The answer above the results" matches the code: Maximum Sharpe named alone when among the tied, the others "came close, within 0.01 in Sharpe ratio", methods on its weights named with it, never as close. The module docstring says the same.

### 2. Methodology date line

`docs/methodology.md` opens with `Last reviewed on 4 Dec 2026.` under the title. In the browser, the Methodology tab's first three text lines at 1280 and 390: "Last reviewed on 4 Dec 2026.", then the two opening paragraphs.

### 3. Assets "?"

Code string equals the approved text. Browser, fresh copy on port 8621: real pointer click at 1280 (element at the point: the icon's SVG inside `stTooltipHoverTarget`) and real touch tap at 390 (`elementFromPoint`: the help button inside `stTooltipHoverTarget`); tooltip text at both widths, exact: "Stocks, ETFs and US-dollar crypto from Yahoo Finance. Each one goes by its ticker, a short code such as TSLA for Tesla, which you can look up there. Type one ticker or several, separated by spaces or commas, and press Enter; remove one with its x." At 390 it fits the panel and wraps cleanly (screenshot looked at).

### 4. Security: a link's words past the limit are never named

Code reading: `address.read()` sends the link through `take_assets` (`hold_assets` keeps the first 30 and puts the rest in `ASSETS_CUT`), then `assets_arrived_by_link(True)` pops `ASSETS_CUT` in the same step and keeps only `len(cut)`. `put_assets` (earlier in the same loop) also fills `ASSETS_CUT`, and is overwritten and popped the same way. No other caller of `hold_assets` takes link text. The names never survive the read, so no later run can show them; `Home.input_notices` draws the link count in the main area only, the typed list (named) in the main area and under the box. The address is rewritten from the box, so the cut words leave the address.

Attacks, AppTest (scratch file, fake Yahoo that knows every ticker unless stated), all held:

| Attack | Result |
|---|---|
| 30 real + `buynow SCAM CALLME CALL.ME SCAM-NOW ^SCAMIDX PAYME=X VISITMYSITEDOTCOMNOW WWW.X.CO SCAM`, comma-separated | "9 assets in this link were left out." (duplicate counted once); none of the words in page, box value or options, or address; gone after a rerun |
| 30 real + a 29-character word, `<b>SCAM</b>`, `SCAM!`, `CALLME` | refused ones counted under "Check the tickers"; "1 asset in this link was left out."; nothing named |
| Exactly 31 | "1 asset in this link was left out." |
| `rf=SCAM&cap=999&tab=CALLME&methods=BUYNOW` plus 32 assets | link note names only the controls; "2 assets ... were left out."; no word leaked |
| Link past the limit, then typing 2 more, then Back to the example, then typing 1 more | typed ones named ("Left out: NFLX, ADBE.", then "Left out: NFLX."); link words never |
| Paste of 32 typed in the box | named, main area and under the box (the owner's rule) |
| A second link in the same session | count only, nothing leaked |
| Yahoo down, `BUYNOW` first of 31 | box shows the 10 confirmed; "1 asset in this link was left out."; `BUYNOW` not on the page; the address keeps the link's first 30 (merge A's held-back rule, by design) and drops the cut one |

Browser, fresh copy on port 8621, at 1280 (mouse) and 390 (touch), searching `page.content()`, the title and every attribute for the words: space/`+`-separated mixed list (9 cut), URL-encoded commas, space and tab (`%2C`, `%20`, `%09`; 3 cut), three repeated `assets=` parameters (the last one is used; 1 cut), assets plus invalid `rf`, `cap`, `tab`, `methods`, `period` and a foreign `foo=BUYNOW` (2 cut), exactly 31, a long word. Every time the note gave the count only and no cut word was anywhere in the page's HTML or title; the address afterwards held the first 30 only. The one hit, `foo=BUYNOW`, is a foreign parameter the app leaves in the address by design (merge A) and is not on the page. Typing after a link, by real click or tap and keyboard: "Left out: NFLX, ADBE." in the main area and, at 390, under the box (x 20, y 303, 259 x 138 px, readable, screenshot looked at); at 1280 the copy under the box is hidden (0 x 0), as specified. The merge A link notices ("A note on this link", "Check the tickers", the no-prices note) still give names of controls or counts only.

### Answer on screen

The example's answer at 1280 and 390: "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Minimum variance was the steadiest mix, with swings of about 12.2%." No tie on the example, so unchanged, as the document says.

### Findings

- **G-5 (Info). Owner: quant.** `docs/answer-forms-n06.md` gives "N7, 3 selected" in words rather than as a quoted text. The package's text is exactly as described; nothing to fix unless the owner wants every pinned text quoted.

App copy started on port 8621 by the reviewer and stopped at the end; no other process touched.
