# Merge F, waves 1 to 4: change review (3 Dec 2026)

Reviewer (Opus 5.5). Scope: `git diff 6316b8a..HEAD` on `wip/corrections` at `0ee2f7b`. Out of scope: H37 (only `docs/answer-forms.md` checked for figures and claims), H38, H01, H17.

**Verdict: PASS for moving on to the owner's report.** No high finding. F1 needs an owner decision before `main`; the rest are low. `main` stays gated on the owner, H37, H38, H01, H17 and the full review.

## Evidence

- Lint and full suite: the orchestrator's run (ruff clean, 1691 passed at `0ee2f7b`). Not rerun.
- Hard lines: `grep streamlit src/optimizer/` finds nothing. `git ls-files context` is empty. No private paths, emails or em dashes in the added lines. The colors added to `app/assets/style.css` are all from the palette (`#1A1A24 #1F6FD4 #6B6878 #820AD1 #E4E1EC #FFFFFF`). `app/assets/anchor.js` and `.streamlit/` are unchanged. The footer and Methodology disclosures are still there.
- `docs/answer-forms.md`: cases A1, A5 and B1 run again with the package; the current texts and figures match word for word (A1: 21.8%, 14.1%, 12.2%; A5: 14.9%, 14.4%, 14.3%; B1: 4.15%, 14.6%). The example's 5-year window really is 29 Nov 2021 to 27 Nov 2026, as the document says.
- Browser: a fresh copy on port 8716, headless Chromium, stopped at the end. Example unless stated otherwise.
  - 1440, 1280 and 390 px. Header band, fonts, method colors, table alignment and highlights look right. The answer is left-aligned (H31). "New to this? Start here" is closed on load at every width. It opens and closes with Enter, with a tap at 390, and on click. Its paragraphs are justified at 1280 and left-aligned at 390, with the list dots in method colors. Rows are in the H12 order. "More below..." sits above the tab bar (H13). The swipe hint shows under the comparison table at 390 and not at 1280 (H08). The footer's last line has "Luis Cruz" linking to LinkedIn and "GitHub" linking to `https://github.com/Jluiscb100/portfolio-optimizer`, both `_blank`, at 1440 and 390 (H22). The period's three options sit on one row with "Exact dates" below them (H06). There are no error boxes.
  - Typing ZZZZQQ: the note "ZZZZQQ removed: no prices returned." shows, the chip is gone, and the header reads 10 assets for 10 chips. On reload the note is gone. Typing WALMEX.MX: "WALMEX.MX removed: this version only accepts assets quoted in US dollars." shows and the chip is gone (H07, H27).
  - `?assets=` at 390 with the panel closed: one tap on "Use the ready-made example" restores the example (H25). The empty box at 1280 shows the whole placeholder "Type a ticker, press Enter" (H36). The menu has no "Select all" (H39).
  - Old link `?assets=AAPL+MSFT&period=dates&from=2023-01-03&to=2024-06-28`: "Exact dates" is ticked, the dates are 3 Jan 2023 to 28 Jun 2024, and the address is unchanged (H06).
  - NVDA, SPY and GLD, 1 May to 20 Nov 2026: the sentence says "(4.15% a year)" and the slider shows 4.15% (H19).
  - Hovers at 1440 and 390: each of the five points shows its name and largest holdings, for example Maximum Sharpe "WMT 30.0%, XOM 26.3%, JNJ 13.8%" and Minimum variance "JNJ 22.5%, KO 20.4%, XOM 13.5%", matching the table (H14).
  - Inputs, 3 years, at 1440 and 390: the line links to `?period=3y&tab=risk#correlation-heatmap` with `_self`. After the click, Risk is open and the heatmap heading sits 94 px (1440) and 80 px (390) from the top (H15).
  - AAPL alone, 3 years: no Maximum Sharpe note. AAPL and MSFT: the note is back (H26).
  - 30 large caps (AAPL ... MCD), 3 years, at 1280x800: the box scrolls inside itself and Period sits at 377 to 437 px, so it is reachable without scrolling the panel (H28). The Returns table is 778 of 778 px, with no sideways scroll (H05).
  - At 390: the method checkboxes sit in rows of 2, 2 and 1 (H32). With one method ticked every hint is `po-swipe--few`. With two, the hint shows only under the comparison table (356 px of content in a 308 px frame) and not under Weights (308 of 308).
  - Data tab, AAPL, NVDA and XOM: the names are "Apple Inc.", empty for NVDA, and "ExxonMobil Holdings Corporation" (H11, the name as Yahoo gives it).
  - Screenshots are in the scratch folder `%TEMP%\rev-mergef-a1\` (not in the repo).

## Code checks on H07 and the address

- Termination: each pass of `take_out_own_assets` (`app/Home.py:120`) removes at least one ticker that is in the box, and only box tickers count (`in_box`), so the loop ends.
- Yahoo outage: `dropped_for_good` returns nothing when `no_answer_from_yahoo` holds (snapshot source or no prices). Assets Yahoo did not answer for (`unanswered`) are excluded, so they stay.
- Link assets go through `screen_link_assets` (counted, never named), keyed on `assets_by_link()`, which is read on every run.
- A removal note is shown once: it is picked by `Note.ticker`, and on the next run the ticker is no longer asked for.
- Extra download: `prices_chosen` before the controls uses the same cache key as the results call (same tickers, start and end), so it costs nothing extra. A second download happens only after a removal, and none when what remains is the saved example (the ZZZZQQ run).
- No ticker comes back into the address: `get_assets` reads the box after `take_out`.
- H06: `put_period`/`get_period` keep `period=dates` and the 3y, 5y and 10y codes.
- `format_rate` gives two decimals and never "-0.00%".
- H22: one constant, `labels.GITHUB_USER`, builds both GitHub addresses.

## Findings

**F1 (medium, decision for the owner; owner of the build: app-builder).** A removal on a run without typing is permanent, even when the reason depends on the period. Steps: `?assets=AAPL+MSFT+ABNB` (5 years: three chips), then click "10 years". The note "ABNB removed: no full history: first price on 10 Dec 2020, window starts 3 Dec 2016." shows and ABNB leaves the box and the address. Click "5 years" again: the chips are AAPL and MSFT only, and ABNB does not come back. `app/Home.py:120` (`take_out_own_assets`, called from `screen_assets` on every run, not only typed ones). This follows PLAN section 3 rule (4), which lists "no full history" and "too many gaps" as dropped for good, so it is not a defect against the text. But those two reasons depend on the period, and before merge F the asset stayed in the box. This is the builder's unsettled decision on removals during runs without typing. Recommendation: on a run without typing, take out only reasons that do not depend on the period (unknown, other currency, unsupported type), and keep "no full history" and "too many gaps" in the box with their note, as before. Otherwise, confirm with the owner that losing the asset is acceptable.

**F2 (low, decision for the owner).** A box made only of rejected tickers is not emptied, including when Yahoo did answer. From reading the code: `get_prices` returns empty prices when every ticker is rejected, so `no_answer_from_yahoo` is true and `dropped_for_good` returns `[]`. WALMEX.MX alone in the box therefore stays as a chip with its note on every run. Rule (5) covers unknown tickers ("a selection of only unknown assets looks like" no prices), but a currency or type reject is an answer from Yahoo, and H07 names "not quoted in US dollars". This is the builder's first unsettled decision; the conservative choice is acceptable if the owner confirms it.

**F3 (low, orchestrator).** `docs/STATUS.md` logs only wave 1. Waves 2 to 4 have no entry: no evidence and no "pending owner decision" items. In particular, three things are missing: the builder's three unsettled H07 decisions (F1, F2, and notes under the box for removals without typing), the two wave 1d pending items being carried forward, and the XOM name.

**F4 (low, data-engineer/app-builder, for the owner's report).** H11 asks for names "in the help text of each chip". Only the Data tab's Name column is built; the asset box has no names (`app/components/sidebar.py`), and the reason is logged nowhere (probably that Streamlit's multiselect has no help text per chip). Say so to the owner, as H39's wording asks for such cases.

**F5 (low, orchestrator).** `CLAUDE.md:114` says `refresh_snapshot.py` "writes only that file", and `CLAUDE.md:118` says "commit the two data files". The script now also writes `data/snapshots/preset_names.csv`. The docstring in `scripts/refresh_snapshot.py` ("Refuses to overwrite it") is also ambiguous now that there are two files.

**F6 (low, quant; the owner was told in wave 1).** `docs/methodology.md:9` says "Inverse volatility takes only each asset's own volatility", and the H10 line says "how much each asset moves on its own" (`app/labels.py:593`). With Ledoit-Wolf, the diagonal the method reads (`inverse_volatility.py:22`) is shrunk towards the average variance of all the assets, so it is not only the asset's own figure. The methodology's next sentences say the estimator applies, so the text is defensible. A clause such as "(with Ledoit-Wolf, pulled towards the average)" would make it exact. The on-screen line is the owner's own wording; leave it to him.

**F7 (low, app-builder).** At 390 px the "i" of Minimum variance in the method selector runs past its column: the button spans 364 to 381 px, while the column and the page content end at 374 px (`.st-key-po-selector`, `app/assets/style.css:1702`). The control is not cut off, but it sits in the page's right padding. Seen in Chromium with the example.

**F8 (low, app-builder).** The H08 fallback for browsers without scroll timelines (`app/components/table.py:72`, `SWIPE_FROM = 2`, for example Firefox) shows the hint for any table with two or more methods, even one that fits. In Chromium the Weights table with two methods fits at 390 px (308 of 308 px). PLAN says the hint shows "only when the table is wider than its frame". Accept this as a fallback or raise the threshold. Owner's call, low.

## Not checked here (for the hand-check list)

- H02 on the public URL at 1280 and 390. The CSS comment says the avatar still partly covers the last column on a phone.
- H34 on a real phone.
- H22 opening from a real phone.
- Observation, not merge F: after Enter in the asset box at 1280, the open "No results" menu covers the area under the box where typed notes are drawn, until focus leaves the box.
