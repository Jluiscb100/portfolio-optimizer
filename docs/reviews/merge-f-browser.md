# Merge F · Full review, browser pass (3 Dec 2026)

Reviewer (Opus 5.5). Branch `wip/corrections` at `1b92845`, the final version. Code and tests are reviewed separately in `merge-f-review.md`; pytest was not run here.

**Setup.** A fresh copy started for this pass (`uv run streamlit run app/Home.py --server.port 8720 --server.headless true`, port checked free first) and stopped at the end. Headless Chromium (Playwright < 1.64), a fresh browser context per run, touch and mobile emulation below 1000 px. Widths 1440, 1280, 1024, 768 and 390 px. Figures below come from the screen or from the chart's own data on the page; tickers stated next to each. Screenshots stay in the reviewer's scratch folder (not in the repo).

**Verdict: PASS.** Every Part 9 check a browser can see passed. Four low findings (V1 to V4), none blocks `main`.

## The three visitors

- **Newcomer on a phone (390 px).** Lands on the example with the panel closed; "Choose your assets" is a full-width white button in the header band (318 x 44 px). The answer is the first thing read, left-aligned, two sentences. "New to this? Start here" sits closed under it. One tap opens the panel; removing HD with its x and tapping "See the results" (purple, full width at the panel's end) closes the panel and shows 9 assets, live Yahoo, new answer. The ">>" icon was never touched. Footer left-aligned, 13 px, readable; both links open a new tab.
- **Finance student at 1280 px.** Panel open, no H01 buttons. Comparison table rows in the H12 order, highlights on the strongest value per row, "More below: ..." under it above the tab bar. Inputs line "The correlation heatmap is on the Risk tab." opens Risk on the heatmap. Returns "Over the whole period" fits: five columns, headers wrapping, "USD" kept, no sideways scroll (wrap 778 = content 778).
- **Professional at 1440 px.** Single assets layer, cap at 100%, the example plus TSLA, 30 tickers, exact dates, three-method answers: all behave as written (details below).

## Part 9 checks

| Item | Result | Evidence |
|---|---|---|
| H01 | Pass | 390: panel closed on load (x = -300), button visible; open, remove HD, "See the results": panel closed, header "9 assets", focus back on "Choose your assets", `history.length` 2 -> 2, Back goes to the previous page (`about:blank`). 768: panel open by default (as approved), "See the results" at its end, same flow passes. 1024 and 1280: neither button rendered (0 x 0). |
| H04 | Pass | "Use the latest prices" and "Back to the example (Diversified US large caps)" have a 1 px `#E4E1EC` border like "More options" at 1440, 1280, 390. |
| H25 | Pass | 390, panel closed, box cleared: card "Pick at least one asset" with the purple "Use the ready-made example"; one tap restores the ten example chips. See V3 for the copy. |
| H06 + inactive quick period | Pass | One row at every width. `?period=dates`: "Exact dates" ticked, From/To shown, and none of 3/5/10 years highlighted (all three white, ink text, grey border). See V2 for the date boxes. |
| H07 | Pass | Typed ZZZZQQ on the example: note "ZZZZQQ removed: no prices returned.", chip gone, header "10 assets" = 10 chips. Typed WALMEX.MX: note "WALMEX.MX removed: this version only accepts assets quoted in US dollars." (H27 text exact), chip gone, 10 = 10. |
| F1 repro | Pass | `?assets=AAPL+MSFT+ABNB`: 5 years, 3 chips, no note. 10 years: 3 chips kept, header "2 assets", note "ABNB is left out of this period: no full history (first price on 10 Dec 2020, the period starts on 3 Dec 2016).", address `...&period=10y`. Back to 5 years: 3 chips, ABNB used again, address clean. |
| H28 | Pass | 30 tickers (AAPL ... DIS) at 1280: box 200 px high with its own scroll (content 504 px); "Period" label at y = 378 of an 800 px window. |
| H32 | Pass | 390: method checkboxes in two columns (x = 16 and 199): EW / MinVar, MaxSharpe / RP, IV alone. |
| H34 | Pass | 390, measured by hit testing from each control's centre: "i" 24 x 24, "?" 25 x 25, chip x 24 x 24 (drawing 15 x 7), checkbox label 59 x 24. Drawing unchanged. Real phone: hand check. |
| H36 | Pass | Empty box at 1280: "Type a ticker, press Enter" fully visible. |
| H39 | Pass | The menu shows no "Select all" (only "No results" when every option is chosen). |
| O1 | Pass | "Your portfolio" at y 18 to 41, level with the collapse button (y 16 to 44), no overlap at 1440, 1280, 390. |
| H05 | Pass | See the student above. |
| H12, H13 | Pass | Row order Average return, Volatility, Sharpe, Largest weight, Effective N, 1-day VaR (95%), 1-day CVaR (95%); "More below: weights, risk, inputs, data, returns and the methodology." above the tabs. |
| H08 | Pass | 390: one "Swipe the table to see the other methods." shown, under the comparison table that overflows; the others hidden. |
| H02 | Pass (local) | Table wrap margin-right 40 px at 1280, 48 px at 390. The badge and avatar exist only on the public URL: hand check after the merge. |
| H26 | Pass | `?assets=NVDA`: no Maximum Sharpe note; example: present. |
| H31 + H37 | Pass | Answer `text-align: left` at 1440, 1280, 768, 390. Example: "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Minimum variance was the steadiest mix, with swings of about 12.2%." `?assets=NVDA`: "With a single asset there is nothing to split: every method holds 100% of NVDA. It averaged 46.4% a year, with swings (volatility) of about 54.0%." Example with EW, MaxSharpe, RP ticked: three sentences ("Looking back at the 3 methods you selected, Maximum Sharpe ... It averaged 21.8% a year, with swings (volatility) of about 14.1%. Risk parity was the steadiest mix, with swings of about 12.8%."). EW, RP, IV ticked: "... Risk parity earned the most above cash ... It averaged 15.1% a year ... and was also the steadiest mix." EW only: "Equal weight averaged 14.8% a year over this period, with swings (volatility) of about 13.3%." NVDA SPY GLD 1 May to 20 Nov 2026: "No mix ... averaged more than cash (4.15% a year) ..." (23 and 25 words). Every sentence seen is at most 25 words. |
| H10 | Pass | Closed on first load at every width; opens and closes by mouse and by keyboard (Enter); the three parts are the exact texts of Part 9.3; method dots in the method colours; list items left, paragraphs justified at 1280 (expander about 800 px wide). The answer stays above it. |
| H38 | Pass | Maximum Sharpe "i": "the mix that earned the most above cash for each unit of swings (volatility) it went through." Sharpe "i": "What it earned above cash for each unit of swings (volatility) it went through; higher is better." |
| H30 | Pass | Assets "?": "Stocks, ETFs and US-dollar crypto from Yahoo Finance. Type one ticker or several, separated by spaces or commas, and press Enter; remove one with its x." |
| H15 | Pass | Link `?tab=risk#correlation-heatmap`, same tab; click opens the Risk tab with the heatmap in view. |
| H14 | Pass | Example at 1440, 1280, 390: hovering each centre names its method and lists "Largest holdings" (MinVar JNJ 22.5%, KO 20.4%, XOM 13.5%; MaxSharpe WMT 30.0%, XOM 26.3%, JNJ 13.8%; IV KO 13.7%, JNJ 12.7%, PG 12.5%; equal to the Weights tab). Risk parity and Inverse volatility sit about 10 px apart and each centre names its own. `?assets=NVDA`: one hover lists all five names. |
| H22 | Pass | "Made by Luis Cruz, CFA. Source code and tests on GitHub."; "Luis Cruz" to LinkedIn and "GitHub" to the public repository, both `target=_blank rel=noopener`; left-aligned at 390, justified with hyphens at 1280. |
| H17 | Pass | Example `?single=1`: ten grey dots (AAPL, MSFT, JNJ, JPM, XOM, PG, KO, WMT, UNH, HD) with ticker labels at 1440; the line ends at volatility 16.8% / return 23.3%; no dot above and left of it (KO 16.9% / 16.0% is the nearest). Note under the chart is the Part 9.6 wording. `&cap=100`: the line's last point is (26.61%, 26.14%), exactly XOM, the highest average return. Example plus TSLA (live Yahoo): eleven dots, x axis to 65%, TSLA at 59.7% / 22.5%. One asset (NVDA): the layer draws no separate dot; the five methods sit on NVDA with the "x5" label. 30 tickers and 390 px: dots drawn without labels (tickers in the hover). See V4. |

Also checked: header band gradient violet to blue, Space Grotesk headings and figures, Inter body, method colours the same in checkboxes, table headers, chart, hover and Start here; justified body on desktop with hyphenation, left in cards, notes and below 640 px; no em dashes seen on screen; disclaimer short form under the header and full text in the footer.

## Findings

**V1 (low, 768 px, app-builder; for the owner's judgment).** At 768 px the panel opens by default (as approved), leaving about 470 px for the results: the comparison table shows two and a half methods and scrolls sideways, and the swipe hint (phone width only by design) does not appear. Evidence: the 768 px full-page shot of the example. A first-time visitor at tablet width sees a cut table with no hint until he presses "See the results". Options: show the hint below 1024 px too, or accept.

**V2 (low, 1280 px and other desktop widths, app-builder).** With "Exact dates" ticked, the From and To boxes are too narrow for the date: they show "2021/12" and "2026/12" with the day cut off (`?period=dates`, example). Probably present before merge F (H06 moved the control, not the boxes); worth a look while in the panel.

**V3 (low, 390 and 768 px with the panel closed, app-builder; copy for the owner).** The empty state says "Type a ticker in the panel on the left, or go back to the ready-made example." At phone width there is no panel on the left until "Choose your assets" is pressed. A wording that works at every width (for example naming "Choose your assets" below 1024 px) is the owner's call.

**V4 (low, H17, owner's judgment already pending).** When one asset is far more volatile than the mixes, the axes stretch to it and the five methods bunch at the left: example plus TSLA (x axis 6% to 65%, the methods within 12% to 15%) and the 30-ticker list (AAPL ... DIS, x axis to about 65%). This is the axes judgment Part 9.6 says to bring to the owner; nothing is broken. Also with 30 tickers a grey dot sits under the Equal weight halo; the hover still separates them.

No finding on overlap, broken layout or default-looking elements beyond these.

## Hand checks for the owner (real phone and public URL)

1. H01 on a real phone: tap "Choose your assets", remove a chip, tap "See the results"; then press Back once and confirm it leaves the app.
2. H34: the "i", "?", chip x and checkboxes are easy to tap and nothing looks different.
3. H02 on the public URL after the merge at 1280 and 390 px: the badge and avatar do not cover the last column.
4. H22: both footer links from the phone open a new tab.
5. H10: "New to this? Start here" opens and closes with a tap.
6. H25: at 390 with the panel closed, clear the box, tap "Use the ready-made example" once.
7. H17 and V4: the Single assets layer on the example, at 100%, and with a volatile ticker added; decide on the axes and confirm the note's wording.
8. V1 at tablet width if he has one.
