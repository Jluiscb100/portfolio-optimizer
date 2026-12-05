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
