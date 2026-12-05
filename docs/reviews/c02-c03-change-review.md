# Change review: C02 and C03 (branch `wip/c02-c03`)

## C02

Reviewer, 5 Dec 2026. Change review of commit `6cd2078` (`app/assets/anchor.js`, `app/components/sidebar.py`, two tests, `docs/STATUS.md`). Bounded by the orchestrator's brief: the commit only (uncommitted C03 work ignored), no pytest run and no server started (another agent was running tests), so no new browser pass by the reviewer. The orchestrator's browser trials (30 of 30, mouse and touch) are taken as logged evidence, not repeated.

**Verdict: PASS.** Both fixes are root-cause fixes, small, and fail safe. Findings below are low or informational; none blocks.

### What was checked

(a) The script's click rule.
- No PointerEvent (older browsers fire `click` as a plain MouseEvent): `pointerType` is `undefined`, the guard is false, nothing is dropped. The result is the behaviour before the fix, never worse. Same for a pen (`"pen"`) and for an empty `pointerType`.
- Keyboard (`detail` 0) and screen readers' synthetic clicks (`detail` 0 or 1) never pass `detail > 1`.
- A deliberate second click: within the system's double-click time and on the same spot it is dropped (the selection stays, which is what the callback would have done anyway); a slower one passes and the callback puts the period back. Either way the option stays pressed. Nothing a visitor can want is lost: the control cannot be cleared by design.
- Two quick clicks on two different options: different spots, so `detail` is 1 each and both pass.
- Selector width: the only `st.segmented_control`/button group in `app/` is "Period" (`sidebar.py:356`); the one `st.radio` (covariance) has its own label. The new test pins that "Period" is the only button group. Not too wide, not too narrow.
- Press state: only `click` is stopped; `pointerdown`/`pointerup`/`mousedown`/`mouseup` still reach the control, so no press state can be left half-way. The listener sits on the window in the capture phase, ahead of React's root listener, the same pattern as the existing Enter rule.
- Script rules: no `<` in the new code (only `>`), no network, storage or reading of typed text; `FORBIDDEN` words absent.

(b) The press counter.
- `controls()` picks up `period_presses` (an int, not in `BOOKKEEPING`); `write()` stores it in `ENDED`, so the next run without a press compares equal: it does not make every later run a change.
- It never reaches the address, a link or a download name: `on_screen()`/`query()` go only through `PARAMS`; the only iteration over the whole session is `controls()` (`address.py:371`).
- Counted only in the second branch (control cleared, exact dates off). The first branch (a new option, or leaving exact dates) already changes `period` or the exact-dates box. The third (exact dates on, control empty) cannot come from a press. "Back to the example" and a link with `?period=` do not touch the counter; `read()` then sets `period` and the control is redrawn from it.
- Back/Forward with no press: no counter change, `control_changed()` false, navigation applied as before.

Tests: `test_a_second_press_on_the_period_just_chosen_does_not_undo_it` is real (logged as failing before the fix, 5 years instead of 10; it checks control, address and the ten-year start date, then the in-step case). `test_the_script_drops_the_second_click_of_a_double_click_on_period` is a text pin plus the label check: it guards against renames, not behaviour.

Hard lines: `git ls-files context` empty; no private paths or emails in the commit (author line is the GitHub noreply address).

### Findings

1. **Low, `docs/STATUS.md` (5 Dec entry), orchestrator.** The entry does not say plainly that the click rule's behaviour has no automated test (AppTest cannot run the script; the new test only pins its text) and rests on the browser trials, which were in one browser engine. Add that sentence, and add to the owner's hand-check list: a mouse double click on a new Period option in Safari and Firefox on the public app (where `click` may not carry `pointerType`, the fix is then inactive and the old symptom of (a) would remain).
2. **Low, `app/assets/anchor.js:2-15`, app-builder.** The header says "It does four things" and then lists seven (tab bar, landing, history, panel buttons, Enter in the asset box, the Period double click, the panel by width). Pre-existing miscount, made worse by this commit. Also a broken line at 13 ("On load it also sets the panel by the window" ends short). Reword to "several things" or the true count.
3. **Low, `app/components/address.py:364-368`, app-builder.** `controls()` says it holds "every control's value"; it now also carries a counter that a callback writes to mark a press that leaves the control unchanged (`sidebar.PERIOD_PRESSES`). One clause there would keep the next reader from removing it as noise.
4. **Info, `app/components/sidebar.py:307`.** The counter extends the existing T02 rule (a control's change wins over the address the run carries) to one more case. If a visitor presses Back and, before that run ends, a second time on the selected period, the press wins and Back is undone. This is the same trade-off every control already has; no action.
5. **Info, docs.** `docs/CONTRACTS.md` and `docs/PLAN.md` list no session keys or script rules at this level; nothing to add there.

### Not done in this review

- The fixed browser step: not run by the reviewer (no server, by the brief). The orchestrator's logged trials cover this change; the final browser pass of the branch (planned in STATUS before `main`) must include a mouse double click on a new Period option.
- Lint and tests: not run, by the brief. The orchestrator's full-suite run before `main` covers them.
