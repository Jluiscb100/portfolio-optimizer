# Full review of Part 7a and 7b before the merge to `main` · 30 Nov 2026

Level: full review. Branch `wip/part-7` at `f22ab4e`, against `main` at `13d7ba8` (`git diff 13d7ba8 HEAD`). What is new: the tab frame with the Comparison and Weights tabs, the amber for inverse volatility, the table fit and the centered empty state (app-builder); ties in the one-sentence answer and the pinned example figures gathered in `tests/test_example_figures.py` (quant).

Files this review changed: this file and one entry in `docs/STATUS.md`. Everything that changes code ran in copies outside the repo (a scratch folder of my own, made with `git archive`). Git: read-only commands only (`status`, `diff`, `log`, `show`, `ls-files`, `ls-tree`, `check-ignore`, `cat-file`, `archive` to a folder outside the repo).

Sections are appended as each check finishes; the verdict and the findings list are at the end. If this file stops before a "Verdict" heading, the review was interrupted and the sections present are all that was checked.

## 1. The browser step on `f22ab4e`: done

Chromium (the Playwright browser tool), on a fresh copy of the app started for this review from an export of `f22ab4e` on port 8741, stopped afterwards (another agent's copy on 8713 was running and was left alone). Real viewport widths: 1400, 1280, 1100, 1080, 1070, 1061, 1060, 1050, 800, 769, 768, 640, 633, 630 and 390 px. Screenshots are in my scratch folder, not in the repo. While this ran, the orchestrator told me two owner decisions were being built in the tree (the amber `#BE8610`, and the heatmap shade anchored to the cap); section 1b looks at those on a second fresh copy. Everything in this section that is about the shade or the amber's exact hex describes `f22ab4e`.

**Tabs.** Exactly two, "Comparison" (open) and "Weights", in Space Grotesk 600, the open one violet with a violet underline. No other tab, no "coming soon". The comparison table is above them. In the empty state there are no tabs.

**The frontier chart (example, 1400 px).** It reads as a designed object, not a default Plotly chart: a white card with the same border and radius as the table; the legend is the page's own (a short ink stroke for "Efficient frontier", then the same colored dots as the table headers) and wraps to three rows at 390 px; the line is ink, 2.5 px; each method is a 13 px dot with a white edge on a soft halo of its own color; no vertical grid, light horizontal grid, gray tick labels and axis titles ("Volatility", "Average return") in Inter; percent ticks in round steps (1 point on x, 2 on y for the example); no mode bar in the page (0 `.modebar` elements), no zoom or drag. 41 line points. Fonts loaded: Inter 400 to 700, Space Grotesk 500 to 700.
- Hover on the line (point 21): "Efficient frontier, Average return 21.2%, Volatility 13.6%, Sharpe 1.25, Largest holdings WMT 27.3%, XOM 24.3%, JNJ 15.8%". Hover on a dot, 3 px off centre: "Maximum Sharpe, Average return 21.8%, Volatility 14.1%, Sharpe 1.25" with a violet border; Minimum variance 16.2% / 12.2% / 0.99, Risk parity 15.1% / 12.8% / 0.85, Inverse volatility 14.9% / 12.9% / 0.83: each equal to its column in the table above. On the exact centre of the Maximum Sharpe dot the box is the line's (same three figures plus holdings): the accepted known item, confirmed.
- Two things that still look like the library's defaults (V1, low): the hover box has square corners and almost no padding next to the page's rounded cards, and nothing marks which point of the line the box describes.

**Colors.** Dots in the table headers, the selector, the legend and the chart: `#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#B57F12` (computed values, the same in all four places). The amber is clearly apart from the two blues and from the other three; on the chart, where Risk parity and Inverse volatility sit 0.1 point apart, green and amber separate at a glance. Header text and legend text are ink, never a method color.

**Unticking methods.** Maximum Sharpe and Equal weight unticked: their dots, legend entries and columns (both tables) go; the axis ranges do not move (x 11.674% to 17.344%, y 13.731% to 24.368% before, after two, after three and after re-ticking); the sentence follows ("Looking back at the 3 methods you selected, ..."). With the Weights tab open, unticking Risk parity leaves the Weights tab open.

**The weights heatmap at `f22ab4e`.** Same frame, header cells and figures as the comparison table; ten rows; "0.0%" cells gray with no fill, a 0.1% cell in ink with a barely visible fill; at 390 px the asset column stays put (`position: sticky`, white) while the method columns scroll under it, and the page itself does not scroll sideways; 30 real tickers give 30 rows, 1224 px tall, no inner vertical scroll. As the owner found, the example reads as nearly one lilac: 10% is alpha 0.157 and 30% is 0.275 (superseded, section 1b).

**The comparison table's fit (sidebar open from 769 px).** Scroll width / frame width of the table: 1400 px 929/929; 1280 px 809/809 (headers on two lines, all five columns visible); 1100 629/629; 1070 599/599; 1061 590/590; **1060 590/589 (scrolls 1 px, scrollbar shown)**; 1050 590/579; 800 590/457; 769 590/426; sidebar collapsed: 768 724/724; 640 597/597; 633 590/590; 630 590/587; 390 590/347 with the metric column sticky. The builder's figures (fits from 1061 and from 633) are exact. The weights table's own smallest width is 474 px.

**Empty state.** "Pick at least one asset" and its sentence are both `text-align: center` at 1400, 800 and 390 px.

**A cap of exactly 1/N (example, cap 10%).** The intro becomes "There is no line here: with these assets and this max weight per asset, the calmest portfolio is also the one with the highest average return, so the line is a single point."; the chart shows one ink ring with the dots inside it; hover inside the ring names all five methods ("Equal weight, Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility, 14.8% / 13.3% / 0.80"), hover on the ring's edge gives the line's box. Only the last dot drawn (amber) is visible, and the ring has no legend entry (V2 below).

**A failed method (PFE alone, cap 100%, real Yahoo).** No Maximum Sharpe dot and no legend entry; a column of dashes in both tables; the note under the table gives the reason; the sentence is the reviewed one ("... each hold 100% of PFE, which averaged -4.3% a year ...; Maximum Sharpe has no result because that return was below cash."). The chart is the single-point form, on a y axis from -5.6% to -3.1%.

**Crypto only (BTC-USD, ETH-USD, cap 100%).** Minimum variance and Maximum Sharpe are both 100% BTC, so the frontier is one point and the single-point sentence shows (true: the calmest mix is also the highest-return one). Equal weight sits at 7.8% / 57.2%, Risk parity and Inverse volatility both at 8.7% / 55.8%. Only three dots can be seen for five legend entries: violet covers blue, amber covers aqua (V2).

**About 30 tickers (30 large US stocks, real Yahoo, cap 30%).** Line of 39 points, axes 9.6% to 30.5% and 12.6% to 39.5% in 5-point steps, the five dots distinct, the table fits (929/929), no sideways page scroll.

**Keyboard.** After the last selector control: the table's scroll region, the seven "About ..." buttons, then the tab list (one stop; Right arrow moves to "Weights" and opens it), then the weights table's scroll region, then the footer links. The chart is a `figure` with the alt text "Chart of volatility against average return: the efficient frontier as a line and one point for each selected method."; it is not a tab stop and its hover boxes cannot be opened from the keyboard. The method figures are all in the table above; the line's own points (and their holdings) have no keyboard or screen-reader route (K1, low, for the next round).

**No sideways page scroll** at any width (document width equals the viewport at all fifteen). **Console:** 0 errors, 0 warnings over the whole session.

**Above the tabs.** Compared with the build reviewed at `675daa6`: the fifth dot is amber; the table's cells are slightly tighter and the method names wrap onto two lines at 1280 px and below (the fit the owner asked for); the header, the data line, the educational line, the answer card, the selector, the highlights, the notes and the footer are as reviewed. The stylesheet diff holds nothing else for that area.

Findings from this section:
- **V2 (low to medium, app-builder; can wait, owner to see).** Methods that land on the same spot are drawn on top of each other and only the last is visible: with two assets Risk parity and Inverse volatility always coincide, at a cap of 1/N all five do. The legend still lists five. The hover names them all, but nothing on the chart itself says so, and on a phone there is no hover until a tap. In the single-point state the ring also has no legend entry ("Efficient frontier" is dropped from the legend when there is no line).
- **V1 (low, app-builder).** The hover box: square, tight, no marker on the line under the pointer.
- **K1 (low, app-builder, next round).** The line's points are reachable by pointer only.

## 1b. The browser step on `60d86f1` (the owner's two changes): partly done, and what is not

A second fresh copy, from an export of `60d86f1`, on port 8742. **This copy did not survive:** after the measurements below, my session was interrupted by a usage limit, and while it was idle the system stopped the copy because the machine was critically short of memory. I did not start a third copy (the notice says not to restart on my own; an agent's instruction is not the owner's). So this section holds what I measured before that, plus one look at the still-open page at 390 px. `908ab24` (the caption's final period) was not seen in a browser at all.

**Seen and measured on the live copy, 1400 px, example:**
- **Amber.** Computed colors of the dots in both tables' headers, the selector (`--method`), the legend and the chart's markers: `#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#BE8610` (rgb 190, 134, 16), identical in all four places. No highlighted cell holds a dot or a method class (0 found), and the highlight class sits on `td` only.
- **The heatmap at four caps** (the slider moved with the keyboard; every shaded cell's computed background compared with `min(w / cap, 1) * 0.5`):

  | Cap | `--cap` | Largest gap from the linear rule (alpha) | A 10.0% cell | The largest weight | Caption |
  |---|---|---|---|---|---|
  | 30% | 0.3000 | 0.0033 (8-bit rounding) | 0.17 | 30.0%: 0.5 | "... (30%)" |
  | 15% | 0.1500 | 0.0027 | 0.333 | 15.0%: 0.5 | "... (15%)" |
  | 10%, exactly 1/N | 0.1000 | 0 | 0.5 | all fifty cells 10.0% at 0.5 | "... (10%)" |
  | 100% | 1.0000 | 0.0028 | 0.05 | 30.3%: 0.153 | "... (100%)" |

  At every cap: cells with the same `--w` have the same background in every column (0 exceptions); "0.0%" cells have no fill and gray text; the text on every shaded cell is ink. The caption follows the slider.
- **How it looks.** At 30% the example now has a visible range (WMT 30.0% and XOM 26.3% under Maximum Sharpe stand out, the equal-weight column is an even light band): the flat lilac is gone. At 1/N the table is one block of the strongest tint, which is what the rule says (every weight is at the limit). **At a 100% cap the table is close to white** (a 10% holding is alpha 0.05, the largest weight of the example 0.15): the same rule, but in that state the shade says little (W1, for the owner's eye).
- **Console** while the copy was alive: no error or warning from the app (the log holds only connection-refused entries from after each copy stopped).

**Seen on the page left open after the copy died (cap 100% state, 390 px):** the weights table scrolls inside its frame (474 px in 347) with the asset column sticky, the caption is left-aligned, the page does not scroll sideways.

**Not done by me, for the orchestrator before the merge:**
1. The heatmap at 390 px at caps of 30%, 15% and 1/N on a live copy (I saw only the 100% state at that width). The builder's committed `docs/screenshots/part7-phone-weights.png` shows 30% at phone width and looks right; that is the builder's evidence, not mine.
2. The caption with its final period (`908ab24`) on screen.
3. A repeat, at the final commit, of the two checks that another agent's use of the same browser could have disturbed in section 1: the 30-ticker selection (during it my page showed a state I had not set, and the cap went from 100% back to 30%) and the keyboard walk. Their results in section 1 are probably sound (the 30-ticker figures are consistent with each other, the keyboard order is what the markup gives) but they are not confirmed. Every other observation in section 1 was made before that agent's session began (my screenshots end at 12:53, its first file is 12:56).

**What in section 1 still stands at `908ab24`:** everything about the tabs, the frontier chart, hover, unticking, the single-point and failed-method states, crypto only, the table's fit, the empty state and the page above the tabs: none of those files changed after `f22ab4e` except the amber's hex (`git diff f22ab4e 908ab24` touches `theme.py`, `config.toml`, `labels.py`, `tab_weights.py`, the heatmap rule in `style.css`, and tests). **Superseded:** the amber's hex and everything about the heatmap's shade and caption.

## 2. Numbers and hard line 2 (item B)

All run on exports of the tree outside the repo, with my own formatting code beside the app's.

**The frontier figure equals the package.** 1,116 inputs from the saved prices (four end dates, windows of 1, 3 and 5 years, 2 to 10 assets, caps from exactly 1/N to 100%, rates 0, 4.15 and 10%), three selections each. In every one: the line's x and y are `efficient_frontier(inputs, run).points` to the bit; one marker (and one halo) per ticked method that solved, in the fixed order, at that result's own volatility and average return, in `METHOD_COLORS[key]`; no marker for an unticked or failed method; each marker's hover figures equal my own formatting of the result (one decimal percent, two-decimal Sharpe, never a negative zero), which is what the table prints; each line point's hover equals my formatting of the point and its three largest weights. Hover strings come from `METRICS[key].show` (`app/charts/frontier.py:38-40`), the table's own formatter.

**The heatmap's cells equal the package's weights.** 60 tables (1 to 10 assets, random selections, a forced failure in some, caps from 1/N to 100%), 1,315 cells: each prints my formatting of `result.weights[asset]`; each `--w` is that weight to four decimals; a failed method is a column of dashes; `--cap` is the cap; 413 cells sit exactly at the cap and none above it. In the browser the rendered alpha is linear in `--w / --cap` (section 1b).

**No number typed in `app/`.** The new strings in `app/labels.py` hold no figure; the caption's "(30%)" is `percent(cap, 0)` of the slider's value (whole percents, so it is exact: `sidebar.py:186-188`). The numbers in `app/charts/frontier.py` and `theme.py` are layout constants (height, marker sizes, padding, tick steps).

**Math in the app.** Only: where the axes start and end (`axis_range`), which tick step to use, which methods print alike (string comparison), and the shade (`min(w / cap, 1) * 0.5` in the stylesheet). The shade is a function of the weight at 0.01 points over the cap, slightly finer than the printed 0.1 points: two cells that print alike can differ by at most 0.005 in alpha (at a 5% cap), which cannot be seen. There is no `pow()` curve and no fallback any more; `min()` inside `calc()` is the only function used. Ink on the strongest tint (violet at half strength over white, rgb 192, 132, 232): **6.33 to 1** by my own computation; gray "0.0%" on white 5.42 to 1.

**Do the axes hide or exaggerate?** In 3,348 figures no point of the line and no solved method is closer than 8% of the span to an edge (the ranges are built from the line and every solved method, ticked or not, plus 12% each side). 318 inputs have a span under two percentage points on one axis (PG with WMT at a 52% cap: 0.24 points of volatility); there the axis keeps its two-point minimum, so the dots sit close together in the middle instead of being stretched apart. Methods far below the line (crypto only, 30 tickers) are inside the frame. The axes do not start at zero, which is said in the code and is the normal reading for this chart; the percent ticks make the scale plain.

## 3. The owner's sentence beside the chart, and the new strings (item C)

"The line shows, looking back, the highest average return available for each level of volatility, within the max weight per asset. Points below it earned less for the risk they took." On screen word for word, with the caption "In-sample: the line and the points are measured on the same history, so this is not a forecast." under the chart.

| State | How often in 1,116 inputs | Is the sentence true? |
|---|---|---|
| A method exactly on the line (Minimum variance at its start, Maximum Sharpe on it) | always | Yes; the sentence says nothing about them |
| Nothing below the line (every solved method within 0.01 points of it; typical with 2 or 3 assets) | 156 inputs | Yes; the second sentence then describes nothing on the chart, which is harmless |
| A method a hair above the drawn line (the line is straight segments under a curve) | 294 method points | Yes to the eye: the largest gap is 0.02 points of return, 0.1% of the axis, under one pixel |
| **A method to the right of the line's end** (more volatile than the highest-return portfolio) | 84 method points; for example HD, KO, MSFT, UNH, XOM, the last 3 years, cap 30%: Equal weight at 13.0% volatility, the line ends at 12.4% | Not false (the end of the line has more return with less volatility, so the point did earn less for its risk), but the point is not under any part of the line and the reader has to work that out (S1, note) |
| One point (cap at 1/N; or the calmest mix is also the highest-return one, as BTC with ETH) | 312 inputs | The other sentence shows: "There is no line here: with these assets and this max weight per asset, the calmest portfolio is also the one with the highest average return, so the line is a single point." True in both kinds of case. With one asset it still says "these assets" (wording nit) |
| `unchecked_segments` above 0 | 0 inputs; forced only in the tests | Adds "The line is approximate in places: some of its points could not be confirmed." Accurate and calm |

**Every new string in `app/labels.py`, read for accuracy, plain English, dashes, advice and forecasts:** the tab names; "Efficient frontier"; the two intro sentences; the in-sample caption; the approximate-line note; "The chart could not be drawn"; the chart's alt text; "Largest holdings"; "Each cell is the share of the portfolio that a method puts in one asset."; "Shade: darker means closer to the max weight per asset (30%)."; "Asset"; "Weights of each asset under the selected methods". No em dash, no en dash, nothing that tells the reader what to do, nothing about the future; "looking back" and "this is not a forecast" both present; "earned less for the risk they took" is in the past tense about measured history. "Efficient frontier" is the one term a non-expert will not know: the sentence beside the chart explains what the line is without using the word, and the word is only in the legend and the hover title. Checked against the owner's local red lines and voice notes (read, not quoted): nothing crosses them.

- **S2 (note, app-builder).** The caption now ends with a period (`908ab24`), but the app's "one sentence, ends with a period" check still leaves it out (`tests/test_app_tabs.py:691-698` lists the other five strings, not `WEIGHTS_SHADE`); its exact text is pinned instead (`:84`, `:713-716`), so a lost period would still fail a test. Add it to the list for tidiness.

## 4. Colors (item D)

Contrast, computed by me (WCAG relative luminance):

| | on `#FFFFFF` | on `#FBFAFC` | on `#F0EEF5` |
|---|---|---|---|
| `#BE8610` (chosen) | 3.18 | 3.05 | 2.76 |
| `#B57F12` (before) | 3.49 | 3.36 | 3.04 |
| `#E8A317` (the owner's first example) | 2.17 | 2.08 | 1.89 |
| for comparison: `#3A8DF2` | 3.35 | 3.22 | 2.91 |
| `#0BA376` | 3.22 | 3.10 | 2.80 |

The builder's figures are exact. The chosen amber passes 3 to 1 on white and on the page background and not on the highlight fill, exactly like the blue and the aqua already in the palette, and like them it never sits there: the highlight is on figure cells only, dots are in header cells, the selector, the legend, the notes and the chart (browser: 0 dots in highlighted cells; a test now holds it).

- **No method color is used for text.** `var(--method)` appears twice in the stylesheet, both `background` (`style.css:229, 292`); in the chart the method colors are marker fills, halos and the hover box's border; header, legend and note text are ink.
- **Every method color comes from `METHOD_COLORS`.** The stylesheet has no method hex for the amber (its method rules are written from the map, `components/page.py:25`); `#BE8610` appears in `app/charts/theme.py:29` and `.streamlit/config.toml:16` only (the config repeats the list for native charts, and a test compares it with the map); charts read `METHOD_COLORS[key]`.
- **Amber against the alert color `#B45309`.** Different roles: the alert is title text and a left bar on its own cream box, the amber is a 9 px dot or a chart point. They can be on screen together (a data warning above the results) but never adjacent, with one theoretical exception: a failed method's note has the method's dot next to its name in the alert color, so a failed Inverse volatility would put the two side by side. I could not make Inverse volatility fail with real input.
- **Recommendation no longer needed** (the owner chose). For the record, on the live page `#B57F12` read as a darker, browner amber and held its own on white; `#BE8610` is the weaker of the two in contrast and the further from the alert orange. Not seen side by side by me.
- **Not recomputed:** the builder's color-vision simulation (its distances were for `#B57F12`).

## 5. Ties in the sentence (item E)

Provenance: the generation runs were made at `f22ab4e` by a helper copy of this reviewer, which was cut off before reporting. Its scripts and raw outputs were left in its scratch folder; I read the scripts, re-ran the analysis over the saved results myself, and confirmed that `src/optimizer/` and the package's tests are unchanged from `f22ab4e` to `908ab24` (`git diff --stat` is empty for them). The figures below are from that re-run.

**An independent reference, not the package's code.** For each run and selection it takes the raw fields of the results, formats them with its own code (decimal rounding of the exact binary value: two decimals for Sharpe, one for percentages), groups methods whose weights all agree within 1e-6, and derives: the methods whose Sharpe prints as the highest string and is above zero on the true value; the methods whose volatility prints as the lowest. It then parses the names and figures out of the sentence `one_sentence_answer` returns and compares.

**Real windows.** 2,400 inputs from the saved prices (11 start dates from 2016 to 2025, six lengths from half a year to ten years, 11 asset sets of 2 to 10, caps of 1/N, 1/N plus 2 points, the default and 100%, rates 0, 2, 4.153, 10 and 25%, both estimators), each with all 31 selections and up to 19 failure sets (none, each single method, each pair, three larger ones, on top of the failures the inputs produce by themselves): **1,294,188 sentences**, 468,420 of them comparisons.
- **Problems found: 0.** In every comparison the methods named as best are exactly those of the reference, the steadiest named are exactly those of the reference, "tied for" appears exactly when two or more distinct portfolios share the top printed ratio, "the steadiest mixes" exactly when two or more share the lowest printed volatility, the two-tied figures are in the order of the names, and "also" and "while" are used the right way round.
- **Every number is a computed value at the printed precision:** every numeric token of every sentence is the formatted return or volatility of a method in scope, the rate, 1/N, 100%, or a count of assets or methods.
- **Hindsight exactly once:** "hindsight" or "ooking back" appears once in every comparison and never twice in any sentence.
- **One shared portfolio is one entry:** no sentence about a single shared portfolio contains "tied" or "steadiest", and methods that share a portfolio are never set against each other.
- **Sentences without a tie are unchanged.** The same inputs through the package at `13d7ba8` in separate processes: 1,161,870 sentences identical; 132,318 differ, and every one of those holds a tie (0 changed without a tie; 0 ties left unchanged).
- Ties are common in real data: 47,132 sentences have a tie for the best, 110,490 a tie for the steadiest.

**Synthetic results built to force every form** (12,000 draws, 372,000 sentences; ratios at rounding boundaries such as 1.2349 and 1.2351, 0.004 and -0.004, shared portfolios among the tied, both sides of zero): all forms appear (two tied, three or more, "also the steadiest", "they were also the steadiest mixes", shared portfolios, none above cash); the only departures from the reference are the third class below.

**Where the table's highlights and the sentence can differ.**
1. *Documented:* ratios that print "0.00" on both sides of zero: the table highlights both, the sentence names only the one above cash. Seen in synthetic input only.
2. *Not a contradiction, but not said anywhere:* when no method in scope beat cash, the table still highlights the highest (least negative) Sharpe while the sentence, correctly, names no best ("... none of them averaged more than cash"). 56,884 real sentences. Worth one clause in the methodology's bullet (E1, note, quant).
3. *Synthetic only:* two methods counted as one portfolio (weights within 1e-6) whose ratios or volatilities fall on opposite sides of a rounding boundary print differently; the sentence names them together and the table highlights one. It needs a difference under one millionth exactly at a boundary; I could not produce it from real prices (E2, note, quant; nothing to do).

**Length and readability.** The longest sentence over all of the above is **62 words**, as the quant reported, and it occurs on real data with one forced failure (KO with PG, March to August 2017, cap 52%, rate 0, Ledoit-Wolf, Minimum variance without a result): "Looking back at the 5 methods, of which 4 could be computed, the portfolio shared by Maximum Sharpe, Risk parity and Inverse volatility earned the most above cash for the risk it took, averaging 11.4% a year with swings (volatility) of about 6.2%, while Equal weight, Maximum Sharpe, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 6.2%." True in every part, and no form is unreadable, but this one is heavy: the same three methods are named twice, and "while" reads as a contrast although the best portfolio is itself among the steadiest (E3, low, quant with the owner: when the best is among several steadiest, say "and it was also among the steadiest mixes, with ..." or drop the repeat). A form I met in the browser on real data reads well: "With hindsight, Maximum Sharpe earned the most above cash for the risk it took, averaging 19.7% a year with swings (volatility) of about 27.9%, while Equal weight, Minimum variance, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 24.7%."

**The tie wording, read as a non-expert and as a compliance reader.** "Maximum Sharpe and Risk parity tied for the most above cash for the risk they took, averaging 21.8% and 15.1% a year with swings (volatility) of about 14.1% and 12.8%": past tense, opened by "With hindsight" or "Looking back", describes what was measured, recommends nothing and predicts nothing. A non-expert may wonder how two mixes with different returns "tied"; the phrase "for the risk they took" carries it and the table's Sharpe row shows the two equal figures. The methodology's new bullet says the tie is decided at the table's two decimals and one decimal, which is what the code does.

**Mutations (in a copy; the helper's log, read by me):** a tie for the best ignored (18 tests fail), a tie for the steadiest ignored (9), a tie reported for one shared portfolio, two ways (18 and 6), a ratio not above cash counted among the tied (2), the two-tied figures in the wrong order (5). All caught, by `tests/test_narrative.py`.

## 6. The test reorganisation (item F)

**A simulated refresh, at `908ab24`, in a copy outside the repo (my run).** The saved prices made a month older (the last 21 rows removed, 30 plausible earlier business days added at the start, so the file runs 18 Oct 2016 to 28 Oct 2026) and the saved rate changed to 4.31% on that last date. This is also the case "the suite runs a month after the last refresh".
- The three app test files and the example file: **12 failed, 165 passed; all 12 are in `tests/test_example_figures.py`** (the five rows of the results table, the Ledoit-Wolf variance, the risk parity weights next to a calm asset, the five sentences), each message naming the figure that moved.
- `python tests/test_example_figures.py` in that copy printed a 48-line block with nothing on stderr; pasted between the two marker lines, **the whole suite passed: 1183 passed.**
- The helper's runs at `f22ab4e` of the whole suite on the same simulation gave the same: 12 failed, all in that file (1178 after pasting). A second simulation there (every ticker's history rescaled by its own factor of 0.989 to 0.998 and rounded again, as a dividend re-adjustment does; dates unchanged): 2 failed, both in that file.

**The app's tests and today's date.** The claim holds for the case that can happen: with the file a month older than the day the suite runs, every app test passes. One dependence is left, harmless in practice: `tests/test_app_smoke.py:88` reads the saved file "up to today" to find its last date, and `app/components/sidebar.py:71` uses today for the date pickers, so a saved file that ends **after** the day the suite runs fails 15 app tests (the helper's "a month later" simulation, which put December prices in a file read on 30 November; with line 88 reading the whole file, 3 remain, all about the date pickers). A real refresh never ends after the day it is run, so this is a note (F1, low, app-builder): read the whole file at line 88.

**Nothing lost in the move.** Each behaviour the moved or rewritten tests guarded was broken in a copy, and a test still fails:

| Broken | Tests that fail |
|---|---|
| Sample covariance with the wrong divisor (moves the results table) | 5 in `test_metrics.py`, 5 in `test_example_figures.py` |
| Ledoit-Wolf centered wrongly (AAPL's pinned variance) | 3 and 1 |
| Default periods per year 365 | 2 in `test_metrics.py` |
| Capped risk parity pulled toward equal weights (the calm-asset weights) | 100 in `test_methods.py`, 1 in `test_example_figures.py` |
| The normal-case wording | 23 in `test_narrative.py`, 4 in `test_example_figures.py` |
| The selection opener reworded | 24 and 2 |
| The failed-method opener printing the wrong count, all five and inside a selection | 5; 3 and 1 |
| The same-portfolio sentence printing the wrong figure | 5 |
| The best portfolio's volatility taken from the steadiest | 26 and 4 |
| Methods outside the selection compared | 44 and 3 |
| The relative tolerance back in `same_weights` (my run) | `test_the_tolerance_does_not_grow_with_the_size_of_a_holding` (the earlier review's T2 is closed) |
| The tolerance at 1e-5 (my run) | 2 |
| "Equal split" said for any shared portfolio (my run) | 6 |
| Ties decided at three decimals instead of the table's two (my run) | 21 |

17 of 17 by the helper and 4 of 4 by me. I found no behaviour that lost its test.

**Known and unchanged:** the fixed date windows in `tests/test_frontier.py` and the sentence tests start to fall out of the ten-year file in March 2027 (logged for Part 8).

## 7. Hard lines, hygiene, contracts, code (item H)

- **1.** No `streamlit` import under `src/optimizer/` (`git grep` at `908ab24`: none). The only package file changed since `13d7ba8` is `narrative.py`.
- **2.** Section 2. **3.** No new data source; my 30-ticker and crypto selections were ordinary Yahoo downloads through the app.
- **4.** `git ls-files context` and `git ls-files .playwright-mcp`: 0 files; both ignored (`git check-ignore`). Nothing in the changed text reads as taken from the local-only material (I read the red lines and voice notes to judge the copy and quote none of it).
- **5 and hygiene.** No private path, email address, key or token in the added lines of the diff `13d7ba8..908ab24` (searched for drive and user paths, addresses, "password", "secret", "token", "api key", scratch paths: none).
- **6.** Stylesheet colors: only palette values, the ink shadows, and the heatmap's violet with computed alpha; **no amber and no less-than sign in `style.css`** (0 `<`). The one color outside the palette is the owner's amber, named in `CLAUDE.md` and `docs/CONTRACTS.md` as `#BE8610`.
- **8.** The educational line and the footer disclosures are on the page in the states I looked at by eye (the example with each tab open, the cap at 1/N, crypto only, 30 tickers); the tests hold them in the other states.
- **9.** Read-only git only.
- **Screenshots.** All 20 tracked PNGs hold only `IHDR`, `IDAT` and `IEND` chunks: no text, EXIF or time metadata. I looked at three of the thirteen changed ones (`part7-desktop-selector-comparison-table.png`, `part7-desktop-weights-cap-15.png`, `part7-phone-weights.png`): the app only, nothing private, kebab-case names. **The two weights screenshots show the caption without its final period** (taken before `908ab24`) (G2, low, orchestrator: retake with the deployed-app set).
- **Saved data.** `data/snapshots/preset_prices.csv` and `risk_free.csv` are the same blobs at `13d7ba8`, at `908ab24` and in the working tree (`24a9a7f...`, `6ad904d...`).
- **`docs/CONTRACTS.md` against the code, for what changed.** `SHARPE_DECIMALS = 2`, `format_sharpe` and the color table (`#BE8610`) match. Still stale, all wording (C2 of the last review, plus two): the layout lists `components/` as "sidebar, cards, tabs" and omits `cache.py`, `labels.py`, `assets/style.css`, `tab_comparison.py`, `tab_weights.py`; `Frontier.methods` says "so markers and cards agree" (there are no cards) and lists `unchecked_segments` before `methods` (it is last in the code); the closing line still says a color adjustment stays "within the palette".
- **`docs/PLAN.md`** section 3 still describes the Weights tab as grouped bars with checkboxes; the owner's decision is a heatmap table (G3, low, orchestrator).
- **Decisions log (review point 6).** The entry of 30 Nov for Part 7a still reads "implemented as `#B57F12` ... a brighter `#BE8610` is offered for his choice" and "the Weights tab is a heatmap table". The three later owner decisions (the amber is `#BE8610`; the shade is anchored to the max weight per asset with the caption naming it; the caption ends with a period) and the deletion of `app/charts/weights.py` with his approval are only in the app-builder's entry and the commit messages. They are consistent with the hard lines; they need their line in the Decisions log (G1, low, orchestrator, before or with the merge).
- **The new app files.** Short and easy to read: `tabs.py` (a list of two entries and a loop), `tab_comparison.py`, `tab_weights.py` (one table builder reusing the comparison table's header and dash cell), `charts/frontier.py` (one `figure` function; the only arithmetic is the axis range). Nothing left from the grouped bars (`app/charts/weights.py` is gone; no import or mention in `app/` or `tests/`). Small leftovers, none new in this diff: `cache.ANSWER_FOLLOWS_SELECTION` (`app/cache.py:90, 105`) still tests whether the package accepts `selected`, which it has for two parts; the template's `colorscale` (`app/charts/theme.py:89`) has no user now that the heatmap is a table.

## 8. Tests (item G)

**Offline, proved.** The whole suite at `908ab24`, in a copy, with the test files in reverse order and a plugin that refuses and counts every socket connection, every name lookup that is not loopback and every `curl_cffi` request (checked first: a connection, a lookup and a `curl_cffi` request to an outside address all raise under it): **1183 passed, 0 attempts.** The same count as in the normal order, so no test depends on another.

**Mutations of the app, in a copy at `908ab24`, each followed by `tests/test_app_tabs.py` and `tests/test_app_smoke.py`.**

Caught (the test that fails first):
- *Chart.* A marker drawn when unticked; the legend listing unticked methods (`test_unticking_a_method_removes_its_marker_and_its_weights_column`). A failed method drawn (`test_a_failed_method_has_no_marker_and_a_column_of_dashes`). The frontier's inputs built without the asset types; the types left out of the frontier's cache key (`test_the_frontier_cache_key_holds_the_asset_types`). The hover printing with its own format (`test_the_frontier_line_is_the_packages_points`). The single-point sentence shown with a line (`test_a_single_point_frontier_shows_the_point_and_says_why`). The mode bar shown; Streamlit's own chart theme (`test_the_chart_keeps_streamlits_theme_off_and_hides_the_mode_bar`). The in-sample caption dropped; the approximate-line note never shown (`test_an_unconfirmed_stretch_of_the_line_is_said_under_the_chart`).
- *Heatmap.* Anchored to the largest weight shown instead of the cap (`test_a_cap_of_100_percent_is_the_whole_scale`). Anchored to 100%, the old scale; the strongest tint at 0.9 instead of 0.5; not clamped above the cap (`test_the_shade_is_straight_in_weight_over_cap_and_one_scale_across_columns`). A cell showing another method's weight; the caption without its final period (`test_the_weights_table_is_the_packages_weights`). Rows in another order than the selection. The caption with a fixed "30%" (`test_changing_the_cap_changes_the_shade_and_the_caption`). A zero-weight cell filled. The weights table without the comparison table's class (so no sticky column).
- *Colors.* The old amber left in the config only, or in the theme only; an amber typed in the stylesheet (`test_the_method_colors_come_from_one_place`, `test_every_chart_color_is_a_palette_color_and_each_method_has_its_own`). A method color used for header text (`test_every_method_color_is_strong_enough_for_a_mark_where_it_sits`).
- *Frame and copy.* The owner's sentence changed (`test_the_chart_wording_is_the_one_in_labels`). A third tab added as a stub (`test_there_are_exactly_two_tabs_below_the_table`). The empty state left-aligned (`test_the_empty_state_message_is_centered_at_every_width`).

28 of 30 caught. **Not caught by any test:**

| | Change | Why it matters | Owner |
|---|---|---|---|
| T1 | The axes computed from the ticked methods only, so they move when a method is unticked (on the return axis: unticking Equal weight in the example would rescale the chart) | The owner's point that the chart stays still while methods are ticked is held only by the browser check (section 1), not by a test. The same change on the volatility axis cannot show on the example, whose range is set by the line | app-builder |
| T2 | The comparison table drawn below the tabs | "The comparison table stays above the tabs" is an owner decision; the test named `..._two_tabs_below_the_table` counts the tabs and does not look at the order | app-builder |
| | Anything about how the page looks that is not in the markup or the stylesheet's text: dots hidden under other dots (V2), the hover box's shape, a near-white heatmap at a 100% cap | Limit of the method; only the browser step sees these | |

**Package mutations** (section 5 and section 6): 21 of 21 caught, among them a tie ignored (two ways) and a tie reported for one shared portfolio (two ways).

Earlier gaps now closed: the last review's T1 (asset types in the cache keys: the frontier's is held, as above; the builder reports the same for `results` and `answer`, which I did not re-break), T2 (the relative tolerance: caught, section 6) and T4 (reported fixed by the builder; not re-broken by me).

## 9. Lint, format, suite (item I)

At `908ab24`, in the repo: `uv run ruff check`: "All checks passed!". `uv run ruff format --check`: "52 files already formatted". `uv run pytest`: **1183 passed** (134 s). In a copy with the test files in reverse order and the network refused: 1183 passed. (At `f22ab4e`, before the two owner changes, the same three commands gave clean, clean and 1178 passed.)

## 10. The full review's fixed points

1. **Success criteria.** `docs/PLAN.md` section 9, the minimum cut, asks for "Comparison tab (frontier with method points) and Weights tab": both are built and are the only tabs. Part 7's own line, "every chart uses the method colors and shows hover details; no empty tab": the one chart does both (sections 1 and 4); neither tab can be empty (a failed method keeps a column of dashes, a frontier that cannot be computed shows a calm notice with the package's reason, and with no results there are no tabs at all). The rest of Part 7 (Risk, Inputs, Data, Returns, Methodology, and the cloud, capital market line and target-risk slider) is not in this branch and, as the owner decided, does not appear on screen in any form.
2. **Hard lines.** Section 7.
3. **Math sanity.** The package's calculation code is unchanged since the reviewed `13d7ba8` (only `narrative.py` changed). On the page the example's table is the reviewed one (14.8 / 16.2 / 21.8 / 15.1 / 14.9% and 13.3 / 12.2 / 14.1 / 12.8 / 12.9%); in 1,315 heatmap cells no weight is above its cap; at a 15% cap six Maximum Sharpe cells sit at exactly 15.0% (the builder's screenshot); in 200 more random inputs every method's and every line point's weights sum to 1 within 3e-16, none is negative or above the cap, Minimum variance is the line's first point and Maximum Sharpe is one of its rows (both to 1e-16).
4. **UX.** No new control; the two tabs are keyboard reachable; method colors are the same in the selector, both tables, the legend and the chart; readable at 1280 px beside the sidebar and at 390 px (frontier and, for the cap states listed in section 1b, the heatmap).
5. **Copy.** Section 3; no em dash in any new string; the sentence tie forms in section 5.
6. **Orchestrator's own decisions.** Running all of Part 7a on the strongest model is logged with its reason. The three latest owner decisions are not yet in the Decisions log (G1).

## Verdict: PASS for merging `wip/part-7` at `908ab24` to `main`, once the orchestrator has done the short browser look listed below

**The code passes.** Every owner decision in the brief and in the three later messages is built as decided: exactly two tabs, the table above them; the frontier line is the package's points and the dots are the table's figures, in the fixed colors, following the selector, with the owner's sentence and the in-sample caption word for word; the heatmap prints the package's weights and shades them linearly in weight over the visitor's cap, with the cap in the caption; the amber is `#BE8610` everywhere from one place and never on the highlight fill; the empty state is centered; the table fits beside the sidebar from 1061 px. The sentence names ties exactly as the table prints them in 1.29 million real sentences with no false one, and is unchanged where there is no tie. A simulated refresh fails only `tests/test_example_figures.py`, and its helper's block makes the suite pass. Lint and format are clean, 1183 tests pass, also in reverse order with the network refused; 28 of 30 app mutations and 21 of 21 package mutations are caught. Nothing I tried produced a wrong number, a false sentence, a traceback or anything private. No finding is above low to medium, and none needs a code change before the merge.

**Why the condition.** The fixed browser step is complete for `f22ab4e` and only partly done for the final commit: my second copy was stopped by the system for lack of memory during an interruption, and I did not start a third. What I measured on it before that (the amber in all four places, the heatmap's shade at caps of 30%, 15%, exactly 1/N and 100% at desktop width, the caption following the cap) is in section 1b. The look of the final commit at phone width is therefore not verified by me, and by the owner's rule it must be before `main`.

### Before the merge (orchestrator; no code change expected)

| | What | Where |
|---|---|---|
| B1 | On a fresh copy at `908ab24`: the Weights tab at 390 px at caps of 30%, 15% and exactly 1/N (legible numbers on the strongest tint, sticky asset column, no sideways page scroll); the caption with its final period at desktop and phone width; one look at the amber on the frontier, the selector and both tables | section 1b |
| B2 | Repeat the two checks another agent's use of the shared browser may have disturbed: a selection of about 30 tickers (both tabs, 1400 and 390 px) and the keyboard walk through the tabs | section 1b |
| G1 | Log the three latest owner decisions and the deletion of `app/charts/weights.py` in the Decisions log | `docs/STATUS.md` |

### Can wait for the next round

| | Severity | Where | What | Owner |
|---|---|---|---|---|
| V2 | low to medium | `app/charts/frontier.py:83-110`, `app/components/tab_comparison.py:36-39` | Methods on the same spot hide each other (two assets: Risk parity under Inverse volatility, always; cap at 1/N: four dots under one); the legend still lists them all; in the single-point state the ring has no legend entry. Reproduce: BTC-USD with ETH-USD at a 100% cap, or the example at a 10% cap | app-builder |
| W1 | low, owner's eye | `app/assets/style.css:445-447` | At a 100% cap the heatmap is nearly white (10% is alpha 0.05), because nothing is near the limit. It is the rule the owner chose; he should see that state once | owner, app-builder |
| E3 | low | `src/optimizer/narrative.py:349-356` | When the best portfolio is itself one of several steadiest, the ending says "while A, B and C were the steadiest mixes" and names the best again; true, but "while" reads as a contrast and the 62-word form is heavy. Input: KO with PG, 1 Mar to 30 Aug 2017, cap 52%, rate 0, Ledoit-Wolf, Minimum variance without a result | quant, owner for the wording |
| E1 | note | `docs/methodology.md:284` | When nothing in scope beat cash the table still highlights the highest Sharpe and the sentence names no best; one clause would say so | quant |
| E2 | note | `src/optimizer/narrative.py:291-295` | Two methods counted as one portfolio can print different ratios at a rounding boundary (synthetic input only) | quant, nothing to do |
| S1 | note | `app/labels.py:173-177` | A method to the right of the line's end is not under any part of the line; the sentence stays true but does not cover it (84 of about 4,000 method points) | app-builder, owner if he wants a clause |
| S2 | note | `tests/test_app_tabs.py:691-698` | The caption is still left out of the "one sentence, ends with a period" list (its exact text is pinned elsewhere) | app-builder |
| V1 | low | `app/charts/theme.py:82-87` | The hover box is square and tight, and nothing marks the point of the line it describes | app-builder |
| K1 | low | `app/components/page.py:154-156` | The line's points and holdings are reachable by pointer only (the method figures are in the table) | app-builder |
| T1 | low | `tests/test_app_tabs.py` | No test fails when the axes follow the ticked methods | app-builder |
| T2 | low | `tests/test_app_tabs.py:199` | No test fails when the table is drawn below the tabs | app-builder |
| F1 | low | `tests/test_app_smoke.py:88` | The saved file's last date is read "up to today"; read the whole file | app-builder |
| G2 | low | `docs/screenshots/part7-desktop-weights*.png`, `part7-phone-weights.png` | The caption in the screenshots has no final period | orchestrator |
| G3 | low | `docs/PLAN.md:38`, `docs/CONTRACTS.md:27, 157-158, 234` | The plan still says grouped bars; the contract's layout, "cards" and "within the palette" are stale | orchestrator |
| | | next round | Methodology tab; cloud, capital market line and target-risk slider (each one more trace and its checkbox, as the code comments already place them); the earlier reviews' M3, T3, N1, A2, A11 are unchanged | as listed there |

## What the owner should decide

1. **W1.** The heatmap at a 100% cap is almost blank. Keep (it is what "closer to the max weight" means), or give the scale a floor for that state.
2. **V2.** Whether overlapping dots need a visible sign on the chart itself (a count, a split dot, a note under the chart) or the hover is enough.
3. **E3.** The wording when the best portfolio is among several steadiest.
4. **S1.** Whether the sentence beside the chart should cover a point beyond the line's end.

## Verified, read only, not verified

**Verified by running or measuring:** the browser step at `f22ab4e` (section 1) and the parts of it at `60d86f1` listed in section 1b; 1,116 inputs of the frontier figure against the package and my own formatting; 1,315 heatmap cells; the contrast figures; 1.29 million real sentences and 372,000 synthetic ones against an independent reference (generated by the helper, analysed by me) and against `13d7ba8`; the refresh simulation and the helper block at `908ab24`; 30 app mutations and 4 package mutations by me, 17 package mutations from the helper's log; lint, format and the suite at `908ab24`, and the suite in reverse order with the network refused; the hygiene searches, the screenshot chunks and the snapshot blobs.

**Read only:** `tests/test_app_tabs.py` and `tests/test_example_figures.py` (I ran them and broke the code under them; I did not review every line); the helper's scripts; `docs/CONTRACTS.md`; the owner's local red lines and voice notes (to judge wording; nothing quoted).

**Not verified:**
- The final commit in a browser at phone width, the caption's period on screen, and the two possibly disturbed checks (B1, B2).
- Hover by tap on a real phone; any browser other than Chromium; the deployed page.
- The frontier's `OptimizationError` notice and the "line is approximate" note on a live page (the tests force both; I could not produce either with real input).
- The builder's color-vision figures for `#BE8610`.
- Exact dates, Ledoit-Wolf and a period under one year with the tabs open.
- That `results` and `answer` still hold the asset types in their cache keys (the builder's tests; I re-broke only the frontier's).
