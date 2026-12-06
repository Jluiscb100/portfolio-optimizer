# Change review: F01 to F03 (fifth user and design review), 6 Dec 2026

Branch `wip/f01-f03`, uncommitted working tree against `main`. Change review, not a full review.

**Verdict: PASS.** No high or medium findings. Three low findings, none blocking.

## Scope

`app/Home.py`, `app/assets/style.css` (comment only), `app/components/tab_data.py`,
`app/components/tab_inputs.py`, `app/components/table.py`, `app/labels.py`, `docs/STATUS.md`,
`tests/test_app_one_asset.py`, `tests/test_app_smoke.py`.

## Checks run

- `uv run ruff check`: all checks passed. `uv run ruff format --check`: 72 files already formatted.
- pytest not run and no server started, at the orchestrator's request (it runs the suite).
- **Browser step: not done by the reviewer** (no server, by instruction). The orchestrator does it
  before anything goes to `main`: Data tab statistics table and Inputs covariance matrix at a width
  where they overflow (open panel 640 to 1100 px, and 390 px), the hint appears with the right
  wording, and does not appear when the table fits; the method tables' hint unchanged.
- `git ls-files context`: empty. `git check-ignore context`: ignored. Nothing under `context/` staged.
- `src/optimizer/`: no Streamlit import. The change does not touch `src/`; `app/components/table.py`
  imports `TOLERANCE` from `optimizer.constraints`, which is the allowed direction.
- No em dash in the diff (the only dash in `table.py` is the pre-existing en dash `NO_VALUE`).

## F01, F02: hint under the statistics and covariance tables

- Wording, exact: `SCROLL_HINT_COLUMNS = "Scroll the table sideways to see the other columns."` and
  `SWIPE_HINT_COLUMNS = "Swipe the table to see the other columns."` (`app/labels.py:176-177`) match
  the owner's text character for character; wide wording in `.po-swipe__wide`, phone wording in
  `.po-swipe__narrow`, as for the method tables.
- One timeline per block: the hint follows its frame inside the same string, so it lands in the same
  `stMarkdownContainer`. Data: `stats_table` returns one `.po-table-wrap` plus the hint
  (`tab_data.py:115-120`). Inputs: the covariance block is heading + one `table()` frame + hint + two
  notes (`tab_inputs.py:111-116`); the average-return table is in its own `page.html` call with no
  hint. `.po-table-wrap` declares `--po-table` for every table (`style.css:409-413`), and the block's
  `timeline-scope` (`style.css:1865`) resolves to the only frame in it. The hint cannot show under
  the wrong table.
- Other callers of `swipe_hint()` (`tab_returns.py:145`, `tab_risk.py:84,105`, `tab_weights.py:61`,
  `table.py:116`) call it with no arguments; the defaults keep the method wording. Not broken.

## F03: Maximum Sharpe's note at a cap of 1/N

- Rule: `only_one_portfolio(n, cap) = n * cap <= 1 + TOLERANCE` (`table.py:129-132`). With a feasible
  cap (the page stops earlier when `n * cap < 1 - TOLERANCE`, `Home.py:218`), this is true exactly at
  one asset or a cap of 1/N, where the feasible set is the single equal-weight point and every method
  must land on it. That is the correct reading of "the cap puts every method on the same portfolio":
  above 1/N, Equal weight stays at 1/N while any method pinned at the cap differs, so all five cannot
  share a portfolio except by coincidence. Not wrongly hidden in any feasible case; the one-asset case
  (H26) is still covered (n = 1 gives `cap <= 1`).
- `max_weight` comes from `model.max_weight` (`Home.py:243`), the same value the run uses (`key`,
  `Home.py:226`), so the table and the run agree.
- Signature change: `table.render` has one caller (`Home.py:243`), updated.
- See finding 1 for the one place the note and the "because the cap sets the weights" sentence can
  still sit side by side.

## Tests

- `test_the_statistics_and_the_covariance_tables_have_a_scroll_hint_for_columns`
  (`tests/test_app_smoke.py:984`): fails without the change (no `SWIPE_HINT_COLUMNS`, hint count 0).
  Checks exact wording, position right after `</table></div>`, one hint per block, no hint under the
  average table, and one frame per block holding a hint. Good.
- `test_with_a_cap_of_1_over_n_the_maximum_sharpe_note_is_gone` (`tests/test_app_one_asset.py:105`):
  fails on main's app code at the first step (2 assets at 50%: main hides the note only for one
  asset). See finding 2 for the guards.

## Findings

1. **Low. The note can still sit beside "because the cap sets the weights" above 1/N.**
   Where: `app/components/table.py:129-150` against `src/optimizer/narrative.py:259-269, 398, 539`.
   What: `cap_sets_the_weights` fires whenever the methods the answer groups (the ticked ones, or the
   tied best group) would differ without the cap; that can happen above 1/N. Reproduce: two assets,
   cap 60%, tick only Minimum variance and Maximum Sharpe; if both land at 60/40 on the same asset
   the answer says they "land on the same portfolio here, because the cap sets the weights" and the
   table still shows "a small change in them can move these weights a lot". Why it matters: mild
   tension, not a contradiction: above 1/N the cap bounds the weights but a change in returns can
   still move them (here from 60/40 to 40/60), so the note stays true. The implemented rule matches
   the owner's words ("every method"). Owner: orchestrator, to mention to the owner only if he wants
   the note to follow the answer's rule instead; no change recommended.
2. **Low. The F03 test can pass with no Maximum Sharpe result.**
   Where: `tests/test_app_one_asset.py:111-112, 117-120`. What: steps 1 and 3 assert the note is
   absent, which is also true if Maximum Sharpe has no result (its failure text, not the note, is
   shown) or, in step 3, if no table is drawn (step 3 has no `table_markup(at)` guard and no
   `notices(at, CAP_TITLE) == []`). Step 2 (note back at 51%) does need a result, so the fake prices
   happen to give one today. Why it matters: a later change to the fake prices could turn steps 1 and
   3 into vacuous passes. Fix: assert in steps 1 and 3 that the comparison table has a Maximum Sharpe
   value (or no `NO_RESULT` in its column) and add the table and no-notice guards to step 3. Owner:
   app-builder (tests).
3. **Low. Stale wording in a CSS comment.** Where: `app/assets/style.css:1858-1863`. What: the H08
   comment still says "a count of methods cannot say reliably whether it overflows"; since F01 and F02
   the hint is also under tables whose columns are assets. The updated comment at `style.css:717-718`
   is right. Why it matters: reading only. Owner: app-builder. Not blocking.

## docs/STATUS.md, "Later versions" entries of 2026-12-06

Checked against the code where the code can say it: F04 (the no-answer text "No portfolio within the
cap..." is `src/optimizer/methods/max_sharpe.py:44`; "within the limits" is `NOTHING_BEATS_CASH`,
`narrative.py:97`; Methodology says 100% "means no cap", `docs/methodology.md:97`, the slider help says
"no limit"), F05 (`STEADIEST_BELOW_CASH` and `STEADIEST_AFTER_CASH`, `narrative.py:100-108`, end in
"a year"; the others do not), F06 ("Methods to compare" is a bold markdown line,
`app/components/selection.py:75`), F07 to F10 and F18 (not checkable without a browser; worded as
findings, consistent with the earlier entries). Accurate; no em dashes.
