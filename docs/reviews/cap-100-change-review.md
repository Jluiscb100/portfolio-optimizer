# Change review: the max weight per asset starts at 100%

Date: 5 Dec 2026. Reviewer. Branch `wip/cap-100`, uncommitted work, reviewed as `git diff main`. Files changed: `src/optimizer/constraints.py`, `app/components/sidebar.py`, `docs/methodology.md`, `docs/CONTRACTS.md`, and the tests `test_constraints`, `test_app_address`, `test_app_smoke`, `test_app_tabs`, `test_app_risk`, `test_app_methodology`, `test_app_links`.

**Verdict: PASS.** No blocking findings; one medium (a spec line, documentation only) and three low ones below. The code change is the simplest correct implementation of the owner's decision of 5 Dec 2026.

## What changed

`default_max_weight(n)` returns 1.0 for every selection (the constants `DEFAULT_CAP` and `DEFAULT_CAP_MARGIN` are gone); the sidebar's fallback before any assets load is 100; the methodology sentence on where the slider starts and the "Last reviewed" date; the contract comment; the tests that assumed a 30% default now assume 100%, or set 30% explicitly where the 30% behaviour is the point.

## Evidence

**1. Implementation and leftovers.** The sidebar still sets the slider from `default_max_weight` until the visitor chooses a cap, so lowering stays available and a cap from a link is kept (`test_a_cap_from_the_address_is_a_chosen_cap`, the new `test_a_link_without_cap_opens_at_100_and_a_link_with_cap_30_keeps_30`). Grep over `app/`, `src/`, `tests/`, `scripts/`, `.claude/agents/`, `README.md`, `docs/PLAN.md`, `docs/methodology.md`, `docs/CONTRACTS.md` for `30%`, `1/N plus`, `plus 5`, `DEFAULT_CAP`, `0.38`, `38%`, `55%`, `default cap`: the only stale statement of the old rule is `docs/PLAN.md:137` (M1). `docs/PLAN.md:319` (T03, cap 38%) is a completed task with an explicit cap, still true. `tests/test_app_one_asset.py:69` ("30% cannot be met by two assets") refers to a cap of 30 set by the link, still true. `app/labels.py` has no default-cap wording. `docs/STATUS.md` and earlier reviews are history and were not checked as current text.

**2. Tests.** No assertion was dropped without a replacement:
- `test_constraints.py`: the rule tests are replaced by "100% for 1 to 60 assets, and feasible". Correct for the new rule.
- `test_app_smoke.py`: the default for ten, two and three assets is now 100 with five columns and no cap warning; the table and answer checks compute at 1.0, matching what the app now shows.
- `test_app_address.py`: the `cap: 38` expectations are removed because the default no longer depends on N; the new test covers the plain link at 100, three assets at 100, `?cap=30` kept, and a moved slider written. The target test now uses the default line as the longest one and still checks that a shorter line (12%) writes `auto`.
- `test_app_tabs.py`: the capped single-assets note gets a new test at an explicit 30% (`test_the_capped_single_assets_note_shows_when_the_cap_is_below_100`); the target default is checked both ways (100 then 30). One assertion was lost, see L3.
- `test_app_links.py`: the extra `risk-contribution` link is allowed only when `CONTRIBUTION_HEDGE` is on the page, and the tag count adds the same one, so the counts stay exact either way.
- "because the cap sets the weights" was never pinned by an app test; it stays covered at package level with explicit caps (`tests/test_narrative.py:685, 1056, 1184, 1202, 1681, 1703`). Weights at the cap stay covered by `test_methods.py` (explicit 30%, 35%, 40% caps) and by `test_a_cap_at_one_over_n_puts_every_cell_at_the_strongest_tint`.

**3. `tests/test_example_figures.py`** (not edited): 15 passed. The "all five at the saved rate" sentence is built with `default_max_weight(len(DEFAULT_PRESET))`, so it is now the 100% case. Computed at the saved rate: at 30% Maximum Sharpe holds at most 30.00% (21.79% / 14.07%), at 100% it holds at most 30.32% (21.82% / 14.09%); both round to the same sentence, so the pin is right but would also pass at 30% (L2). The RESULTS, Ledoit-Wolf and calm-asset pins use `CAP = 0.30` explicitly and are unchanged and still the reviewed Parts 4 and 5 reference. Header comments: "cap 30%" (lines 42, 46) is accurate for those pins; "the default cap" (line 49) is accurate but no longer says which.

**4. Methodology.** No other paragraph contradicts a 100% default: the 1/N section, the frontier "within the cap", the cloud, "Single assets on the chart" ("outside the rules whenever the max weight per asset is below 100%", and the 100% case described) and the capital market line all read correctly at 100%. The methodology test pins the new date; no test pins the slider sentence (none did before).

**5. Hard lines.** `git ls-files context` empty; `git status` shows nothing under `context/` modified or staged. No private paths, emails or em dashes in the diff. No Streamlit import added to `src/optimizer/`. The only number in on-screen text is the rule itself (100%), as the old sentence stated 30%; no computed figure typed by hand.

**6. Checks run here** (one file at a time, as asked): `tests/test_constraints.py` 65 passed; `tests/test_example_figures.py` 15 passed; `tests/test_narrative.py` 132 passed. No server started; the browser step was done by the orchestrator (1280 and 390 px) and was not repeated.

## Findings

| # | Level | Where | What and why | Owner | Reproduce |
|---|---|---|---|---|---|
| M1 | medium | `docs/PLAN.md:137` | The scope table still says "Default cap follows the number of assets: the larger of 30% and 1/N plus 5 percentage points ... v1 ... Owner decision". The plan is the spec read first; it now contradicts the code and the owner's 5 Dec decision. Replace the row (or mark it superseded) with the 5 Dec decision | orchestrator | read the line |
| L1 | low | `docs/methodology.md:97` | The brief said no on-screen wording changes in this step, but the Methodology tab now shows new copy: "which means no cap: a method may put everything in one asset. Lower it to see how a limit changes each portfolio." The change was needed (the old sentence became false) and the copy is plain and true, but beyond "The slider starts at 100%." it is new wording: list it for the owner's yes | orchestrator (owner decides) | Methodology tab, "The cap and the 1/N rule" |
| L2 | low | `tests/test_example_figures.py:49, 94-98` | The "all five at the saved rate" pin is now computed at 100%, but the sentence is identical at 30% on today's data, so it cannot tell the two defaults apart (the default itself is pinned by `test_constraints.py` and the smoke test, so nothing is unguarded). Optional: say "the default cap (100%)" in the comment on line 49 | quant | the script in Evidence 3 |
| L3 | low | `tests/test_app_tabs.py:679-681`, `715-732` | The removed assertion that a weight sitting at the cap gets the strongest tint is no longer made at a cap where only some weights reach it. The 15% test checks every cell against `min(weight / 0.15, 1)` but does not assert that any cell is at 15%; only the 10% test (every cell at the cap) still forces saturation. Optional: add `assert any(w == 0.15 for w, _ in cells)` to the 15% test | app-builder | read the tests |

Not findings: the second test in `test_constraints.py` partly repeats the first (harmless); `test_app_links.py` accepting the hedge note conditionally keeps exact counts in both cases.

## Change review of `5eeb2be` (owner decisions of 5 Dec: shade, frontier sentence, the one asset, slider sentence)

Scope: `git diff 75f034b 5eeb2be`. Not repeated (done by the orchestrator): full suite, ruff, browser pass at 1280 and 390 px. Run here: `uv run pytest tests/test_narrative.py -q -p no:cacheprovider` gives 135 passed; one-off probes and one mutation run, below.

**Verdict: FAIL** on M1 (a test that does not prove what its name says, on the rule that keeps the new sentence true). The code itself is correct; the rest is low.

### What was checked

- A. `everything_in_one` (`src/optimizer/narrative.py:467-481`): said only for one group, largest weight printing as 100.0%, and that asset at the highest `(mu - rf)/sigma` of the inputs. A probe over 400 random 2 to 3 asset inputs at no cap and every selection found it in the plain, claim, shared-portfolio ("It earned ... It put everything in A1 ... It was also the steadiest mix.") and Maximum-Sharpe-tie ("... It put everything in A0 ... Minimum variance came close ...") forms; every one read correctly, the pronoun always points at the best. After the S4 "It put everything in MSFT" the "Even so, 1 USD in it" could be read as MSFT; at 100.0% both readings give the same value, so it stays true. The sentence is 13 words plus one ticker, so it never changes which plan `say` picks. No typed number; the ticker is `weights.idxmax()`, the inputs' index (hard line 2 respected). The guard is reachable: with A0 (mu 10%, vol 10%), A1 (50%, 50%), A2 (-20%, 40%), correlations 0.9/0.9/0.5, no cap, selection Minimum variance + Equal weight, Minimum variance is the best at 100% A0 while A1 has the highest ratio, and the sentence is rightly left out.
- B. The ticker: `Home.py:239` passes `data.prices` to `cache.answer`; `inputs_for` builds the inputs from those columns; `data.py` `clean` keeps only tickers with prices that pass rules 1 and 2 (`data.py:242`), `get_prices` drops rejected types and currencies first, and `estimators` raises on a flat asset. Link tickers are also screened by `sidebar.py:114` (alphanumeric groups). A word from a link that failed validation or has no prices cannot reach the sentence. It is escaped on the page (`app/components/answer.py`, `escape(sentence)`).
- C. Shade tests are real: strongest tint only on the largest weight shown, every cell on a binding 15% cap at the strongest tint (`len(on_cap) >= 2`), one scale across columns (a column's lower peak is lighter). **L3 is closed.** Frontier forms pinned at 0.30 and 1.0 and on the example page. S4 pin and the `<= 6` change are right.
- D. Code is the simplest form. No `weights_shade` or old caption left outside history.
- E. Slider sentence is the owner's word for word (`docs/methodology.md:97`). The new bullet is accurate except L2.
- F. `git ls-files context` is empty; no private paths, emails or em dashes in the added lines.

### Findings

| # | Severity | Where | What and why | Owner | Reproduce |
|---|---|---|---|---|---|
| M1 | medium | `tests/test_narrative.py:1954-1965` (and `1915-1951`) | `test_a_method_all_in_an_asset_that_did_not_do_best_is_not_said_to` is vacuous: on its inputs Minimum variance (100% A0) is never named the best in any selection (Equal weight, Risk parity or Inverse volatility always beat it), so the guard `if ratios.idxmax() != asset: return None` (`narrative.py:478-479`) is never reached. Mutation run: with those two lines deleted, all three new tests still pass. The "exactly when" test checks the converse only for Maximum Sharpe holders, so it cannot catch it either. This guard is what makes "the asset that did best for its risk" true. Fix: use inputs where the best is a non-Maximum-Sharpe portfolio at 100% (the A0/A1/A2 case in A above, selection `["min_variance", "equal_weight"]`) and assert the sentence is absent | quant | delete `narrative.py:478-479` in a copy and run the three tests |
| L1 | low | `docs/methodology.md:366`, `src/optimizer/narrative.py:6, 321`, `docs/CONTRACTS.md:24, 36, 256`, `app/cache.py:128`, `app/components/answer.py:1`, `app/assets/style.css:205`, `tests/test_narrative.py:1, 1833` | Still "two to five sentences" while one more can be added (six at most; module docstring says so lower down). The Methodology tab opens with "two to five" and ends "One more sentence is added", which reads as a contradiction to a visitor. Recommend "two to six" in one pass (methodology: keep "One more sentence is added when ..." as the reason) | quant (docs, src, tests), app-builder (app), orchestrator (CONTRACTS) | grep "two to five" |
| L2 | low | `docs/methodology.md` new bullet, last sentence | "Nothing is said ... when several methods tie as the best": it is said in the Maximum Sharpe tie form, where Maximum Sharpe is named alone and the others "came close" (probe output above). True by the section's own tie rule, but easy to misread. Suggest "when several methods are named together as the best" | quant | probe: tied Maximum Sharpe + Minimum variance at no cap |
| L3 | low | `app/assets/style.css:448-454`, `tests/test_app_tabs.py:144, 271` | Comments still describe the scale as weight over the max weight per asset, "how close a weight is to the limit", and `table_cap` as "the max weight per asset"; `--cap` now carries the largest weight shown | app-builder | read the comments |

Not findings: `FRONTIER_SINGLE_POINT` still says "this max weight per asset" at 100%; outside the owner's decision and still true. The new sentence after a 100% best never pushes a sentence past MAX_WORDS.
