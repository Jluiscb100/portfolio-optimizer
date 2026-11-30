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
