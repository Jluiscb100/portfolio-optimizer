# Merge A, the browser pass · 2 Dec 2026

Level: the single browser pass of the full review of merge A (branch `wip/part-7c` at `901b063`, against `main` at `4356fc0`; working tree clean). The code, the tests and the hard lines are in the other reviewer's file, `docs/reviews/part-7c-code.md`; nothing of that is repeated here and the test suite was not run.

How: my own headless Chromium (Playwright scripts started from a scratch folder outside the repo, a new browser per script, no shared session), on one fresh copy of the app started for this review on port 8734 (`uv run streamlit run app/Home.py --server.headless true --server.port 8734`). Nothing was listening on ports 8500 to 8800 before. Widths: 1400, 1280, 800 and 390 px. Files this review changed: this file and one entry in `docs/STATUS.md`. Git: read-only commands only. Screenshots are in the scratch folder (paths in the final message), not in the repo.

Sections are appended as each item finishes. If the file stops before a "Verdict" heading, the review was interrupted and the sections present are all that was looked at.

## 1. Comparison tab, the example

- **Layers off.** The chart is the one of `docs/screenshots/part7-desktop-comparison-frontier.png`: same line, same five dots at the same places, same axes (12 to 17% and 14 to 24%), same legend. The only addition is the row of three checkboxes with their "i" above the legend. Address: no parameters.
- **Random portfolios on.** A cloud of small light-grey dots behind the line (one trace, not hoverable); legend gains "Random portfolios"; the sentence "Each dot is a random mix ... It is not a simulation of returns." appears under the chart. Address `?cloud=1`.
- **Capital market line on.** A thin grey line from a small white ring at 0% / 4.15% up to Maximum Sharpe, solid; beyond Maximum Sharpe it continues **dashed** (Plotly `dash: "dash"`, and clearly dashed to the eye), and the sentence under the chart says "Beyond Maximum Sharpe the line is dashed: ...". Drawing and sentence agree. Legend gains "Capital market line". Address `?line=1`. The volatility axis now starts below 0%, so the five dots take the right third of the chart.
- **Both on.** Both layers, both legend entries, both sentences, in that order. Address `?cloud=1&line=1`.
- **The slider at its default.** Ticking "Choose a volatility" shows a slider "Target volatility" from 0.0% to 16.7%, at 12.3% (the first step at which a fully invested portfolio exists), two cards and two diamonds: "Mix with cash" 12.3% / 19.6% / 12.6% in cash, "Fully invested" 12.3% / 17.6% / 0.0%. Address `...&target=auto`.
- **Below minimum variance (8.0%).** One filled diamond on the line, one card ("Mix with cash", 8.0% / 14.2% / 43.1% in cash), and "No fully invested mix of these assets was this calm, so the only answer holds cash." Legend: "Mix with cash" only.
- **Between (13.0%).** Two diamonds nested: the open one larger (20 px) underneath, the filled one smaller (9 px) on top, both visible at 1400 and 390 px; two cards (20.5% with 7.6% in cash; 20.2% fully invested). Keyboard: eight presses of the right arrow on the slider took it from 12.3% to 13.1% with one result at the end.
- **Above the tangency (15.0%).** One open diamond, one card ("Fully invested", 15.0% / 22.6%), and "At this volatility, holding cash would not have raised the average return, so the only answer is fully invested." Legend: "Fully invested" only.
- **The line's checkbox.** While the slider is shown, "Capital market line" is ticked and greyed, with "The capital market line stays on here: the mix with cash sits on it." under the row. Unticking the slider gives the visitor's own choice back in both directions (line not chosen before: unticked again; chosen before: still ticked), and the address never writes `line=1` for the held state.
- **Legend entries follow the layers** in every state above.
- **Hover.** Maximum Sharpe dot (3 px off centre): "Maximum Sharpe, Average return 21.8%, Volatility 14.1%, Sharpe 1.25"; Inverse volatility: 14.9% / 12.9% / 0.83 (the table's figures). Filled diamond: "Mix with cash, Average return 20.5%, Volatility 13.0%, In cash 7.6%". Open diamond (8 px left of centre): "Fully invested, 20.2%, 13.0%, In cash 0.0%". Risk-free ring: "Risk-free rate, Average return 4.15%, Volatility 0.0%". The box is white with rounded corners, a light border and padding, with dotted guide lines to both axes: V1 of the last review is closed.
- **The slider's end labels** end 8 px above the legend (1400 and 390 px).
- **390 px.** The three checkboxes stack one per row, the slider takes the full width, the legend wraps to five rows, the two cards stack and read well (figures 19 px in Space Grotesk), notes are left-aligned, no sideways page scroll (document 390 of 390).
- Console: no error or warning.

Findings: B1 (hovering the exact centre of the "Fully invested" diamond gives the frontier line's box, with 20.1% where the card says 20.2%), B2 (with the line or the slider on, the axis starts at zero and Equal weight, Risk parity and Inverse volatility pile up; at 390 px only the amber one can be seen). Both low; table at the end.

## 2. Edge states (1400 px, opened by address)

- **Cap at exactly 1/N (`?cap=10&line=1`).** One ink ring with the amber dot inside and "×5" beside it; the legend opens with a ring and "Efficient frontier (one point)"; under the chart "Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility share a point on the chart, marked ×5."; the capital market line is drawn solid from the risk-free ring to the point and stops there; **no borrowing sentence** (there is no dashed stretch). With the slider (`?cap=10&target=auto`): range 0.0 to 13.2%, at 13.2%, one card "Mix with cash" (13.2% / 14.7% / 0.7% in cash). V2 of the last review (hidden dots with no sign, ring without a legend entry) is closed.
- **BTC-USD with ETH-USD, cap 100% (real Yahoo).** One-point frontier; two "×2" signs (Minimum variance with Maximum Sharpe; Risk parity with Inverse volatility), each with its sentence under the chart; line solid, no borrowing sentence. With the slider: range 0.0 to 50.6%, at 50.6%; one card "Mix with cash, 50.6% / 13.9% / In cash 0.0%, BTC-USD 100.0%" over the note "No fully invested mix of these assets was this calm, so the only answer holds cash." (finding B3: the card prints 0.0% cash under a sentence that says the answer holds cash).
- **PFE alone.** Ring with "×4", no Maximum Sharpe dot or legend entry; with the slider ticked: "Only one level of volatility is possible here, so there is nothing to choose." ends 9 px above the legend (no touch); the line's checkbox is ticked and not greyed, and the package's reason shows under the chart ("No portfolio within the cap has an average return above the risk-free rate of 4.15%, so the Sharpe ratio cannot be maximized.").
- **Maximum Sharpe without a result and a real frontier line: produced.** `?assets=PFE+NKE+DIS&rf=10&cap=100&line=1&target=auto` (risk-free rate at its maximum): the frontier is a line (20.4% to 29.4% volatility, returns from -4.2% to about 2%), four method dots, no Maximum Sharpe; the slider runs 20.5% to 29.4% and starts in the middle (24.9%); one open diamond and one card ("Fully invested, 24.9% / 1.2% / In cash 0.0%, DIS 78.9%, PFE 21.1%"); under it "Maximum Sharpe has no result here, so there is no mix with cash to show."; no capital market line, its checkbox ticked and free, the package's reason under the chart; the answer says "No mix of these assets within the limits averaged more than cash (10.0% a year) ...". A second try (`?assets=PFE+VZ+PYPL+BA&rf=10`, default cap) gave a line shorter than one slider step: the legend says "Efficient frontier" (a line) while the slider's place says "Only one level of volatility is possible here" (note B4).
- No sideways page scroll and no console message in any of these.

## 3. Methodology tab (1400, 1280, 800 and 390 px)

- **Looks designed.** An opening of three paragraphs, then a white rounded card "ON THIS PAGE" (the five methods with their colored dots on the left, the general sections on the right in two levels, "Read this page on GitHub" at the foot; one column at 390 px), then one rounded card per method (colored dot and name, a plain summary, "The idea.", "When it works well, and its main weakness.", and a closed "Formula" block), then the general sections open, and the disclosures in a card with a violet bar. The text column is at most 800 px wide. No raw markdown anywhere (no `$$`, `\frac`, `**` or `#` in the tab's text).
- **Fonts.** Headings in Space Grotesk (21.6 px 700 and 17.3 px 600), body in Inter, at all four widths.
- **Alignment.** Long paragraphs: justified with `hyphens: auto` at 1400, 1280 and 800 px; left with no hyphenation at 390 px. List items left at every width. Page language `en`.
- **Formulas.** `.katex` 85 and `.katex-display` 21 at every width, 0 `.katex-error`: the document's counts.
- **Formula blocks.** Five, all closed on arrival, each opens on a click (5 of 5 open after clicking); the formulas inside render.
- **Disclosures.** The heading and all eight numbered items are on the page without a click, outside any collapsed block, at every width.
- **Wide formulas.** None is wider than its line at 1400 and 1280 px; at 800 and 390 px six are (for example 470 px of formula in 292 px), each scrolls inside its own line (`overflow-x: auto`) and the page does not widen (document 390 of 390, 800 of 800). There is no visible hint that the line scrolls (the formula is simply cut at the right edge): note B5.
- **The temporary first sentence** ("Some sections describe charts and tabs that arrive in the next version of the app.") is not on the page.
- **"Read this page on GitHub"**: `https://github.com/Jluiscb100/portfolio-optimizer/blob/main/docs/methodology.md`, `target="_blank"`, `rel="noopener"`; the address answers 200. The click itself is in section 5.
- **"On this page" links** jump without reloading (a marker set in the page survives the click, no navigation request), the address gains only the fragment, and the heading stops 60 px from the top at 1400 and 390 px.
- No sideways page scroll and no console message at any width, blocks closed or open.

## 4. The address (1400 px)

One walk from the untouched example, the address read after every action:

| Action | The address gains or changes |
|---|---|
| The example, untouched | no parameters at all |
| Type `nvda` in Assets, Enter | `?assets=AAPL+MSFT+...+HD+NVDA`; the box shows the tag "NVDA" in upper case |
| Type `amd intc` (one entry, a space between), Enter | `...+NVDA+AMD+INTC`; two tags, "AMD" and "INTC" |
| Period "3 years" | `&period=3y` |
| Period "Exact dates" | `&period=dates&from=2021-12-02&to=2026-12-02` (both dates always written) |
| Type a start date, then an end date | `from=2023-01-03`, then `to=2025-06-30` |
| Risk-free rate, two steps right | `&rf=4.25` |
| Max weight per asset, one step right | `&cap=31` |
| Untick Equal weight | `&methods=min_variance+max_sharpe+risk_parity+inverse_volatility` |
| "More options", Ledoit-Wolf | `&cov=ledoit_wolf` (opening the block itself changes nothing) |
| Tick "Random portfolios" | `&cloud=1` |
| Tick "Capital market line" | `&line=1` |
| Tick "Choose a volatility" | `&target=auto` |
| Slider, three steps right | `target=12.5` |
| Tab Weights, Methodology, Comparison | `&tab=weights`, `&tab=methodology`, then no `tab` |

- **Reload on the full address** (thirteen assets, exact dates, rate, cap, four methods, Ledoit-Wolf, both layers, target 12.5, Weights open): the same view comes back: same address, assets, dates, sliders, ticked methods, layers with the line held, target and open tab. The only visible difference is that "More options" is closed again (its estimator is still the one in the address).
- **Back and Forward.** The browser history grew by exactly one entry per change (16 entries for 15 changes; opening "More options" adds none). Back walked them one at a time, and at each step the controls matched the address (methods all ticked again, cap 30, rate 4.15, 3 years, 5 years, thirteen assets, eleven, the example with a clean address); one more Back leaves the app. Forward re-applied them one at a time. This is the owner's decision as built.
- No notice appeared at any step and the console stayed empty.

## Measurement (a): from a click on "Learn more" to the Methodology heading at rest

Method. Headless Chromium on this machine, the app local on port 8734, one browser session per width that has already loaded the page (so the browser cache and the app's result caches are warm, as for a visitor who has been on the page). Start: the example with both layers on and Equal weight unticked (`?methods=...&cloud=1&line=1`), Comparison open. The "i" of Sharpe in the table is clicked, then its "Learn more". The clock starts just before that click (the page reloads in the same browser tab). Every 20 ms the heading "Sharpe" is located. "At rest" is the first moment from which the heading stayed within 1 px for 500 ms with the app idle; "first in view" is the first moment the heading was in the top 400 px of the viewport. The offset is the heading's distance from the top of the viewport at rest. Then the mouse wheel is turned 500 px at once and the scroll position is read for 2.5 s: "fought" means it moved back. 11 runs per width, plus 3 runs per width in which the wheel is turned the moment the heading first reaches its place.

| Width | Runs | At rest: min | median | max | First in view: min | median | max | Offset from the top | Wheel fought |
|---|---|---|---|---|---|---|---|---|---|
| 1400 px | 11 | 1.55 s | 1.74 s | 1.91 s | 0.64 s | 1.31 s | 1.54 s | 59.9 px in 11 of 11 | 0 of 11 |
| 390 px | 11 | 2.21 s | 2.67 s | 3.11 s | 0.91 s | 1.94 s | 2.08 s | 60.0 px in 11 of 11 | 0 of 11 |

In the 3 extra runs per width with the wheel turned at once (heading in place after 1.4 to 2.1 s at 1400 px and 1.9 to 2.7 s at 390 px), the wheel was not fought either (0 of 6): the page stayed 500 px further down. In all 28 runs the link opened in the same browser tab (no new page), Methodology was the open tab and the address was the start address plus `&tab=methodology#sharpe`. The 60 px are Streamlit's own top bar: the heading sits directly under it.

These are figures of this machine with the app and the browser on the same computer. **Streamlit Community Cloud will differ** (network, a shared and slower processor, the frame around the app); it has to be measured there after the merge.

## Measurement (b): a tab click on the ready-made example

Method. Same browser and copy, 1400 px. A listener in the page takes the time of the pointer press on the tab and then checks every animation frame: "content drawn" is the first frame in which the clicked tab is selected and its content is on screen (the chart, the weights table, the "On this page" card); "app idle" is the first frame, after the rerun that the click causes was seen running, in which Streamlit reports the app idle again. The figure is the later of the two. One warm-up cycle, then 11 cycles Comparison, Weights, Methodology, Comparison. Every click caused one rerun (33 of 33 in each state).

| State | Tab click | Runs | Min | Median | Max | Of which: content drawn (min / median / max) |
|---|---|---|---|---|---|---|
| Both layers on (`?cloud=1&line=1`) | Comparison to Weights | 11 | 0.66 s | 0.77 s | 0.84 s | 0.06 / 0.08 / 0.12 s |
| | Weights to Methodology | 11 | 0.69 s | 0.78 s | 0.88 s | 0.11 / 0.13 / 0.16 s |
| | Methodology to Comparison | 11 | 0.71 s | 0.81 s | 0.88 s | 0.08 / 0.11 / 0.13 s |
| Layers off (the example) | Comparison to Weights | 11 | 0.48 s | 0.54 s | 0.66 s | 0.04 / 0.04 / 0.05 s |
| | Weights to Methodology | 11 | 0.53 s | 0.57 s | 0.65 s | 0.08 / 0.10 / 0.11 s |
| | Methodology to Comparison | 11 | 0.53 s | 0.58 s | 0.66 s | 0.05 / 0.06 / 0.08 s |

Reading: the visitor sees the clicked tab's content after about a tenth of a second in every case, because the browser switches tabs by itself; the rerun that follows (the price of the tab in the address) keeps the app busy for about 0.55 s with the layers off and about 0.8 s with both on, during which the content is already readable. The layers add about a quarter of a second. Local figures; **the Cloud will differ**.

## 5. Links to the Methodology tab (1400 and 390 px)

Start for every link: the example with four controls changed (`?rf=4.25&cap=31&methods=min_variance+max_sharpe+risk_parity+inverse_volatility&cloud=1&line=1&target=13.0`), Comparison open. Ten links per width, twenty in all:

| Link | How | Lands on |
|---|---|---|
| Metric bubble (Volatility) | mouse: click the "i", click "Learn more" | "Volatility" |
| Method bubble (Risk parity) | mouse | "Risk parity" |
| Layer info (Capital market line) | mouse | "The capital market line" |
| The highlight note's "Learn more" | mouse | "The metrics" |
| The footer's "methodology" | mouse | "Limitations" |
| Metric bubble (Sharpe) | keyboard: Enter on the "i", Tab, Enter | "Sharpe" |
| Method bubble (Maximum Sharpe) | keyboard: Space on the "i", Tab, Enter | "Maximum Sharpe" |
| Layer info (Random portfolios) | keyboard: Enter, Tab, Enter | "The cloud of random portfolios" |
| Layer info (Choose a volatility) | keyboard: Space, Tab, Enter | "The target-risk portfolio" |
| The footer's "methodology" | keyboard: Enter on the link | "Limitations" |

- **20 of 20**: the same browser tab (no new page; the page reloads), the Methodology tab open, the right heading 60 px from the top (directly under Streamlit's top bar), the address equal to the start address plus `&tab=methodology#section`.
- **Back on Comparison** (one click on the tab) in 20 of 20: the rate 4.25, the cap 31, the four ticked methods, the cloud, the line held beside the slider and the target 13.0 are all as before.
- **Keyboard.** Enter and Space both open the definition; one Tab reaches "Learn more" (underlined, with the violet focus ring); Enter follows it.
- **"Use the latest prices" is the one thing lost**, confirmed. On the example the button changed the data line from "daily prices from 29 Nov 2021 to 27 Nov 2026 · the example's saved prices from Yahoo Finance" to "daily prices from 2 Dec 2021 to 1 Dec 2026 · Yahoo Finance" and the button went away. After the highlight note's "Learn more" and one click back to Comparison, the data line reads the saved prices again and the button is back. Nothing says so: to a visitor the dates in the data line and the figures step back to the saved ones in silence. It is correct by the owner's decision (the latest prices stay out of the address) and the data line stays truthful; whether it deserves a word is his (finding B7, low).
- **"On this page" links** jump without a reload (section 3).
- **"Read this page on GitHub"** opens a new browser tab at the public file's address, and the app's tab stays where it was. (GitHub answered my headless browser with its overload page at that moment; the same address answered 200 twice from the command line.)
- **The footer link in a state without results** (finding B6). Empty selection (`?assets=`): the link is `?assets=&tab=methodology#limitations`; clicking it reloads the page and shows exactly the same screen ("Pick at least one asset"), with no tabs and no methodology. Cap below the minimum (`?cap=5`): the same, the cap warning again. The selection is kept, as the builder logged, but to a visitor the link does nothing, and in those states the footer's sentence points to a methodology (and to the full disclosures) that cannot be reached from the page.
- Console: no message in either width.

## 6. Notices for unusable link values

| Address opened | The notice ("A note on this link") | What the page shows | Address afterwards |
|---|---|---|---|
| `?period=7y` | "The link's value for the period could not be used, so the default is shown." | 5 years | clean |
| `?rf=99` | "... for the risk-free rate ..." | 4.15% | clean |
| `?cap=abc` | "... for the max weight per asset ..." | 30% | clean |
| `?methods=foo` | "... for the methods to compare ..." | all five ticked | clean |
| `?target=abc` | "... for the target volatility ..." | slider off | clean |
| `?target=99&cloud=yes` | "The link's values for the random portfolios and the target volatility could not be used, so the defaults are shown." | cloud off; slider on at its default 12.3% | `?target=auto` |
| `?period=dates&from=2025-01-01&to=2024-01-01` | "The link's values for the start date and the end date could not be used, so the defaults are shown." | exact dates on the default dates | `?period=dates&from=2021-12-02&to=2026-12-02` |
| nine bad values at once (`period`, `rf`, `cap`, `methods`, `target`, `cloud`, `tab`, `cov`, `line`) | one notice naming all nine, in the controls' order, ending "... and the open tab could not be used, so the defaults are shown." | the example, slider on at its default | `?target=auto` |

- **Wording.** Plain, one sentence, singular and plural right, the controls named as the screen names them. It never repeats the value (checked in the notice's own text in every case).
- **Placement and look.** One cream box with the amber-brown bar and title (`#B45309` on `#FDF3E7`, the palette's alert pair), directly under the educational line and above the answer and the table (notice at 288 px, answer at 373 px from the top at 1400 px); left-aligned, rounded; at 390 px it wraps to seven lines and stays above the answer. With nine names the sentence is long but still reads.
- **Gone after the next action**: unticking one method removed it in every case; a reload of the rewritten address does not bring it back.
- A hostile value in `assets` (`<b>x</b>`) is shown as text in the data note, never as markup.
- Console: no message.

## Measurement (c): what a visitor sees past 30 assets

Method. 35 real US tickers, in this order: AAPL MSFT JNJ JPM XOM PG KO WMT UNH HD NVDA AMZN GOOGL META V MA PEP COST MRK ABBV CVX BAC CSCO ORCL ADBE CRM MCD NKE DIS INTC, then IBM TXN QCOM HON CAT. Real Yahoo downloads through the app. Each case once at 1400 px and once at 390 px, with the same result at both.

| | Typing a 31st asset (30 on screen, `ibm` typed in the Assets box, Enter) | Opening an address with 35 assets |
|---|---|---|
| Notice title | "Too many assets" | "Too many assets" |
| Notice text | "This app compares up to 30 assets at a time, so only the first 30 are used." | the same |
| Where it sits | One cream alert box directly under the educational line and above the answer (at 1400 px: 288 px from the top, the answer at 373 px; at 390 px: 386 px, the answer at 494 px) | the same |
| Assets kept | The 30 that were there, AAPL to INTC; IBM is not added | The first 30 of the address, AAPL to INTC; IBM, TXN, QCOM, HON and CAT are left out |
| The Assets box | 30 tags, ending "NKE, DIS, INTC": the typed ticker does not stay as a 31st tag | 30 tags, ending "NKE, DIS, INTC" |
| The address | unchanged: `?assets=` with the same 30 | rewritten to the first 30 |
| Results | computed for the 30 ("30 assets · daily prices from 2 Dec 2021 to 1 Dec 2026 · Yahoo Finance") | the same |
| After the next action (one method unticked) | the notice is gone; still 30 | the notice is gone; still 30; a reload of the rewritten address shows no notice |

How it reads. The notice is calm and exact, and the box and the address agree with it. It does not name the assets that were left out; with a typed ticker that is obvious (it is the one just typed), with a link the visitor has to compare the box with what they expected (note B8). The notice shows once: a visitor who types a 32nd ticker gets it again.

## 7. General regressions (1400, 1280, 800 and 390 px)

States opened at each width: the example on each of the three tabs, both layers with a target, the cap at 1/N, the empty selection, a cap below the minimum, and a link notice on the Weights tab (32 page loads).

- **Header band.** The violet-to-blue gradient (`#820AD1` to `#3A8DF2`), 20 px radius, title in Space Grotesk, white: as before.
- **Fonts.** Space Grotesk for the title, the tab names, the headings and the figures; Inter for the text; tabular figures in every table.
- **Method colours.** `#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#BE8610` in the selector, the headers of both tables, the legend, the chart's markers and the "On this page" list: the same five everywhere, amber for Inverse volatility.
- **Comparison table.** Six highlighted cells on `#F0EEF5`, figures right-aligned, as in the committed screenshot. It now fits its frame at 1400 px (938 of 938) and at 1280 px (818 of 818, method names on two lines): the 16 px inner scroll noted in the last two reviews is gone. At 800 and 390 px it scrolls inside its frame with the metric column sticky, as before.
- **Weights heatmap.** Unchanged: the same shades (10.0% at alpha 0.17, zeros grey without fill), the caption "Shade: darker means closer to the max weight per asset (30%)." with its period; it scrolls inside its frame at 390 px (474 in 356).
- **The frontier's points as a table** (new): opens with Enter from the keyboard; 41 rows of volatility, average return, Sharpe and largest holdings in the comparison table's look; scrolls inside its frame at 390 px. K1 of the last review is closed.
- **Footer.** The two disclosure sentences and the data line are on every state, results or not; justified at desktop widths, left at 390 px; "methodology" is a same-tab link, "Luis Cruz" opens the owner's site in a new tab. The educational line is above the results in every state.
- **No sideways page scroll**: the document is exactly as wide as the viewport in all 32 loads, and in every other state of this review.
- **The hidden script container** is 0 px high with `display: none` in every state; the page ends at the footer followed by Streamlit's usual bottom padding (160 px, the same with and without results). No empty block.
- **Console**: 0 errors and 0 warnings in every script of this review (about 150 page loads).
- Seen in passing, not from this merge: on the very first load in a new browser the selector's checkboxes show Streamlit's grey placeholders for a moment after the app reports idle.
- The app copy ran from start to end without being stopped by the system; I stopped it at the end (port 8734 free again).

## Findings

None is blocking. B6 and B7 are consequences of options already logged as pending owner decisions; they are here so he sees how they read on screen.

| | Severity | Where | What | Why it matters | Owner | How to reproduce |
|---|---|---|---|---|---|---|
| B6 | medium, owner's decision | `app/components/page.py` (`footer`), `app/Home.py` (the states without results) | In a state without results the footer's "methodology" link reloads the same screen: no tabs, no methodology, nothing changes | The footer sentence sends the reader to "the methodology" for the model's assumptions, and the full disclosures live there (hard line 8: short form in the footer, full text in Methodology). In these states the link looks broken and the full text cannot be reached from the page. The logged alternative (the document on GitHub in a new tab in those states) would fix both | app-builder, after the owner's yes | Open `?assets=` or `?cap=5`, click "methodology" in the footer |
| B3 | low | `app/components/tab_comparison.py` (`target_result`, the notes), wording in `app/labels.py` | On a one-point frontier the slider starts at its top step, where the card reads "Mix with cash ... In cash 0.0%" directly above "No fully invested mix of these assets was this calm, so the only answer holds cash." | The card and the sentence under it disagree to the eye (the cash is 0.02%, printed 0.0%) | app-builder (wording with the quant) | `?assets=BTC-USD+ETH-USD&cap=100&target=auto` |
| B7 | low, owner's decision | the links to Methodology; `app/components/sidebar.py` ("Use the latest prices") | After "Use the latest prices", following any "Learn more" or the footer link and coming back shows the saved prices again (dates and figures step back, the button returns) with no word about it | Correct by his decision, and the data line stays truthful, but figures change without the visitor having asked | owner; app-builder if he wants a word | Example, click "Use the latest prices", click the highlight note's "Learn more", click "Comparison" |
| B2 | low, owner's eye | `app/charts/frontier.py` (the axis range with the line or a target) | With the capital market line or the slider on, the volatility axis starts at zero and the methods take the right third; Equal weight, Risk parity and Inverse volatility then overlap, and at 390 px only the amber dot can be seen (no "×N", since they are not the same point) | The line's own picture needs the origin, so this is a trade-off, but three of the five methods cannot be told apart on a phone in that state; the table and the hover still give them | app-builder, owner to see | `?line=1` at 390 px |
| B1 | low | `app/charts/frontier.py` (the target markers) | Hovering the exact centre of the "Fully invested" diamond shows the frontier line's box (20.1% at 13.0%) instead of the diamond's (20.2%); a few pixels off centre it is right | The same centre-pixel quirk the owner accepted for the method dots, now on a marker whose figure differs by 0.1 point from the line's nearest point | app-builder | `?target=13.0`, pointer on the middle of the open diamond |
| B4 | note | `app/components/tab_comparison.py` (`slider_steps`), `app/labels.py` (`TARGET_ONE_LEVEL`) | A frontier shorter than one slider step is drawn and named as a line while the slider's place says "Only one level of volatility is possible here" | Slightly contradictory; rare | app-builder | `?assets=PFE+VZ+PYPL+BA&rf=10&target=auto` |
| B5 | note | `app/assets/style.css` (display formulas) | At 800 and 390 px six formulas are wider than their line and scroll inside it with nothing showing that they do | A reader on a phone may take the cut formula for the whole | app-builder | `?tab=methodology` at 390 px, open "Formula" under Minimum variance |
| B8 | note | `app/labels.py` (the asset-limit notice) | "Too many assets" does not say which assets were left out | Obvious when typing; from a link the visitor has to work it out | owner for the wording | a link with 35 tickers |

Closed from `docs/reviews/part-7a-tabs.md`: V1 (hover box), V2 (shared points and the ring's legend entry), K1 (the line's points by keyboard, through the table) and P3 (the table's 16 px inner scroll at 1400 px).

## Verdict: PASS on the look and the behaviour of merge A at `901b063`

Everything merge A adds to the screen is there, works and looks like the rest of the app at 1400, 1280, 800 and 390 px: the three layers with their legend entries and sentences (the theory stretch dashed, as the sentence says), the slider with its cards and nested diamonds, the "×N" sign, the rounded hover box, the points table; a Methodology tab that reads as a designed page with 85 and 21 formulas rendered, closed formula blocks, the eight disclosures in the open and no temporary sentence; an address that follows every control, survives a reload and steps back one change at a time; twenty of twenty links landing on their heading in the same browser tab with the selection kept; calm notices that name the control and never the value and are gone at the next action; the limit of 30 assets as described. No sideways scroll, no console message, no empty block, nothing of the earlier screens changed except the table now fitting at 1400 px.

No blocking finding. For the owner before or with the merge: B6 (the footer link in states without results), then B7, B2 and B3.

## Not verified

- A real phone: tap on an "i", tap hover on the chart, the slider by touch, the on-screen keyboard in the Assets box.
- Any browser other than headless Chromium (Firefox, Safari).
- The deployed app inside Streamlit Community Cloud's frame: whether the outer address carries the query and the fragment in and follows changes, Back and Forward there, the landing position there, and all three timings there (measurements (a) and (b) are local figures).
- GitHub's rendering of the public file from the "Read this page on GitHub" link in a browser (GitHub served its overload page to the headless browser; the address answered 200 from the command line).
- The states the tests force and I could not produce with real input: the frontier's error notice, "The line is approximate in places", "This target could not be worked out".
- A screen reader's reading of the chart's text alternative and of the notices.
