# C09 change review: tables in Inter (5 Dec 2026)

Scope: commit `8c777f6` on `wip/c09-table-font` (`app/assets/style.css`, `CLAUDE.md`, `tests/test_app_smoke.py`). Bounded change review. Browser pass not done by the reviewer (the orchestrator is running it on port 8579); the look is not verified here.

**Verdict: PASS**, with one decision flagged for the owner (finding 1) and the browser checks in point 4 still owed by the orchestrator.

## Evidence

- `uv run pytest tests/test_app_smoke.py -q -p no:cacheprovider -k tables_are_set_in_inter`: 1 passed.
- `uv run ruff check`: all checks passed.
- `git ls-files context`: nothing tracked; `git check-ignore context`: ignored.
- The commit contains no private paths, emails or wording from the local identity file.
- No colour added or changed.

## 1. The identity, and the CLAUDE.md sentence

The identity's typography table gives two rows. One is titles, headings and key figures (Space Grotesk). The other is body, tables and long text (Inter), and it names Inter's tabular figures. It also asks for `tabular-nums` so the figures in a financial table line up by column. Read as a whole, the table goes under Inter. The word the identity uses for "headings" could, taken alone, also mean a table's column headers, so headers are the one open reading. The orchestrator's reading (headers under Inter) is the more natural one, because the identity puts tables as a unit in the Inter row. The new CLAUDE.md sentence is faithful, except that "(their headers and figures included)" is the orchestrator's reading, not the identity's words. That is fine once the owner confirms it.

## 2. Every table and the rule that sets its font now

All eight HTML tables carry `.po-table`, which now sets Inter. None of the descendant rules sets a font family except `.po-table td.po-table__text`, which sets Inter as well. The tables are: comparison (`table.py`), target-line points (`tab_comparison.py`), weights (`tab_weights.py`), concentration and risk contribution (`tab_risk.py`), the inputs tables (one builder in `tab_inputs.py`, used for the average returns and the covariance), Data statistics (`tab_data.py`) and the Returns summary (`tab_returns.py`).

- Header cells, row headers, figure cells, heat cells, highlighted cells, "n/a" cells, the name under a ticker (`.po-asset-name`), the unit under a row label (`.po-row-unit`) and the words cells all inherit Inter from `.po-table`.
- No media or container query and no inline `style=` sets a font. The only inline styles are `--w` and `--cap`.
- `st.dataframe` grids (Data tab): drawn in the theme `font`, which is Inter (`.streamlit/config.toml`).
- `docs/methodology.md` has no markdown tables.
- The "i" button (`.po-info__button`, Space Grotesk, line 532) sits inside some header cells. It is a help control showing one letter, not a figure, so it is outside the decision. Its tooltip is Inter.

## 3. What keeps Space Grotesk

- Header title `.po-header h1`.
- Notice title `.po-notice__title`.
- Answer label `.po-answer__label`.
- Help button `.po-info__button`.
- Start heading `.po-start__heading`.
- Tab labels.
- Target card: the name `.po-target__name`, the key figures `.po-target__value` and the holding weights `.po-target__holding b`.
- Empty-state heading `.po-empty h3`.
- Methodology h4 and expander titles.
- Table-of-contents label `.po-toc__label`.
- Block titles `.po-block-title`.
- Plotly chart titles (`HEADING_FONT`). Chart text and hover labels are Inter (`BODY_FONT`).

My judgment: none of these is a table. The target card's figures are key figures in a card, which the identity puts under Space Grotesk. The holding weights (`.po-target__holding b`) are the closest case, a short list of figures. Their keeping Space Grotesk is defensible, but the owner decides.

## Findings

1. **Decision for the owner (minor), `CLAUDE.md` line 85 and `style.css` lines 355 to 365.** Column headers now use Inter on the orchestrator's reading of the identity. The alternative reading keeps headers in Space Grotesk. The owner confirms which. Owner: orchestrator, then the owner.
2. **Browser checks owed (major until done), `style.css` lines 1570 to 1720 and 427 to 437.** Inter's figures are wider than Space Grotesk's, so these layouts need a look:
   - the Data statistics table at 1280 px (fixed widths: `min-width: 4.5rem`, the name column at 8rem, and the 11rem and 7rem caps);
   - the Returns summary, whose fixed 16rem row headers were tuned so all five columns fit at 1280 px;
   - the comparison table and the weights table at 390 px;
   - the covariance matrix (columns at `min-width: 5rem`) with 10 or more assets;
   - the average-returns table (`max-width: 26rem`);
   - the word cells capped at `10ch`.

   Owner: orchestrator (browser pass).
3. **Cleanup (trivial), `style.css` line 1104.** `font-family: Inter` on `.po-table td.po-table__text` now repeats what it inherits. It is harmless. Owner: app-builder; optional.
4. **Test limit (note), `tests/test_app_smoke.py` line 1730.** The test is real: it fails against the old stylesheet, it finds Space Grotesk anywhere else, and it counts the eight tables. It reads only the stylesheet and the source, so it cannot see what the browser renders, whether Streamlit's own CSS overrides the font, or whether the font loads. It also cannot see a table written outside `app/components/`. The browser pass covers these.
