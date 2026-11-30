# Part 6 · App: control panel, answer placeholder, cards, theme · full review

Date: 2026-11-29. Reviewed: the uncommitted app work on top of `c1bbdb8` (`app/Home.py`, `app/cache.py`, `app/components/`, `app/charts/theme.py`, `app/assets/style.css`, `.streamlit/config.toml`, `tests/test_app_smoke.py`, the app-builder entry in `docs/STATUS.md`). The uncommitted package, scripts, snapshot and their tests were taken as given (another review covers them). Nothing in the repo was changed by this review except this file and one entry in `docs/STATUS.md`. Every experiment ran from scripts and copies in a folder outside the repo. No git command that changes anything was run.

State reviewed: the files as they stood at 21:38 on 29 Nov 2026 (last written between 21:10 and 21:15). The app-builder's layout-only fixes to `app/assets/style.css` and the markup in `cards.py`, `answer.py` and `page.py` had not landed yet, so line numbers in those four files will shift; none of the findings below is about those four layout items, and they need a short change review once they land (lint, tests, that escaping and the card figures are intact).

## Verdict: PASS to take Part 6 to the owner's gate. Not yet cleared for a push to `main`.

The page does what Part 6 asks: the example loads by default, five cards appear in the fixed order, every control recomputes, every figure on the cards equals what the package returns, and none of the inputs I tried produced a stack trace or an empty screen. The hard lines on architecture, data, colors, secrets and `context/` hold.

Two things are worth fixing before the owner looks, because each takes minutes and one is a hard line: A1 (the footer does not say "no liability", which hard line 8 names) and A2 (the empty-state text is false when no ticker is selected). The push is a separate matter: `main` deploys to the public URL, so the items in group B must be done before it.

## What I ran

| Check | Result |
|---|---|
| `uv run ruff check` | All checks passed |
| `uv run ruff format --check` | 37 files already formatted |
| `uv run pytest` | 516 passed in 18.2 s |
| Headless start on port 8731 | `/_stcore/health` returned `ok`; server log has no warning or error; the served page declares `<html lang="en">`; stopped by process id; the instance on 8655 was not touched |
| Smoke tests with the network blocked | 11 passed, 0 attempts (non-loopback socket connects, DNS lookups and curl_cffi requests all counted and refused, plus a dead proxy) |
| `AppTest` against real Yahoo | first run 6.0 s, reruns from cache 0.05 to 0.15 s; 30 tickers 4.0 s, 50 tickers 6.3 s |

The app-builder's evidence in `docs/STATUS.md` reproduces (counts, health, the preset line `10 assets · daily prices from 29 Nov 2021 to 27 Nov 2026 · Yahoo Finance`, the caption with 4.15% on 27 Nov 2026).

## Behaviour, verified by running

All through `AppTest` on `app/Home.py`, real Yahoo unless stated.

| Input | What the user sees | Verdict |
|---|---|---|
| Default | Example loaded, 5 cards: Equal weight, Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility | ok |
| Period 3, 5, 10 years | Windows start 29 Nov 2023, 2021, 2016; cards change each time | ok |
| Exact dates, default | Same as 5 years | ok |
| Risk-free 0% and 10% | Sharpe changes on all cards, Maximum Sharpe weights change | ok |
| Cap 100%, 10%, 9%, 5% | 100%: Maximum Sharpe largest weight 42.3%. 10% (exactly 1/N): five identical cards plus the risk parity note. 9% and 5%: the 1/N warning, no cards, no crash | ok |
| Ledoit-Wolf | Cards change | ok |
| `AAPL, MSFT, WALMEX.MX` | "WALMEX.MX removed: only US-dollar assets in this version; other currencies are coming." then the cap warning (see B1) | ok, see B1 |
| `WALMEX.MX, SAP.DE` | Empty state plus both rejections | ok, copy see A2 |
| `AAPL, MSFT, MSFTT` (typo) | "MSFTT removed: no prices returned." | ok |
| `AAPLL` only | Empty state plus "Yahoo Finance returned no prices for these tickers. Check the symbols or try again later." | ok |
| `AAPL, MSFT, BTC-USD`, cap 100% | 5 cards, quiet note with 571 dates left out | ok |
| No ticker | Empty state, no crash | copy wrong, A2 |
| `aapl, " msft", AAPL` | Treated as AAPL and MSFT | ok |
| `AAPL, MSFT, ARM, RDDT` | Both late listings removed with the reason | ok |
| `^GSPC, GC=F, EURUSD=X` with two stocks | Accepted (already pending with the owner) | ok |
| Exact dates, 30 and 84 days | "This period has 19 (57) daily returns, and at least 60 daily returns are needed for 10 assets. Choose a longer period." | ok |
| 95, 240, 330 days | 5 cards and "Short period: results are less reliable." | ok |
| 355 and 364 days | 5 cards, no short-period note (see C8) | package rule |
| Same day, start after end | "The start date must be before the end date." | ok |
| Weekend only (28 to 29 Nov 2026) | "This period has 0 daily returns..." | ok, see C9 |
| Start 1 Jan 1980 | 5 assets kept, 5 removed with the first-price date, 5 cards | ok |
| 1990 to 1995, 2008 to 2009 | 5 cards | ok |
| End date in the future, start before 1980 | No crash through `AppTest` (which does not enforce the picker limits); in a browser the picker blocks both | ok |
| Period button deselected | Results stay on 5 years with no button highlighted | C3 |
| Maximum Sharpe replaced by a method that raises `OptimizationError` | Its card shows the reason, the other four show numbers; with all five failing, five failure cards | ok |
| Risk parity replaced by a method that raises `ZeroDivisionError` | Uncaught: Streamlit's exception box with the traceback | B3 |
| Yahoo down, preset | "saved data (Yahoo Finance was unavailable)", 5 cards, caption "(saved value)" | ok |
| Yahoo down, `NVDA` | Empty state, "try again later" | ok, see B2 |
| Yahoo down, 2010 to 2015 | Empty state with eleven lines of notes | ok, noisy |

## Numbers on screen (hard line 2), verified by running

For five input sets I computed the results with the package directly (`get_prices`, `build_inputs`, `run_all`), formatted them and compared with the text of the cards, including order, names and notes. All equal.

| Tickers | Period | rf | Cap | Estimator | Cards |
|---|---|---|---|---|---|
| Example | 5 years | 4.15% | 30% | sample | match |
| Example | 3 years | 2.50% | 15% | Ledoit-Wolf | match |
| Example | 10 years | 7.35% | 100% | sample | match |
| AAPL, MSFT, BTC-USD, KO, XOM | 5 years | 0% | 45% | Ledoit-Wolf | match |
| NVDA, TSLA, SPY, TLT, GLD, BIL | 3 years | 4% | 35% | sample | match |

In every case the weights sum to 1 and the largest weight is at or below the cap. The preset at defaults reads 14.8% / 13.3% / 0.80, 16.2% / 12.2% / 0.99, 21.8% / 14.1% / 1.25, 15.1% / 12.8% / 0.85, 14.9% / 12.9% / 0.83, consistent with the Part 4 table at a slightly different risk-free rate.

`risk_free_default()` returned `RiskFreeRate(0.04153, 2026-11-27, "yahoo")`; the slider default is 4.15 and the caption says 4.15% on 27 Nov 2026 (Yahoo Finance). During a simulated outage the caption says "(saved value)".

No result is typed in `app/`. Numeric literals that reach the screen are all settings or copy:
- `app/components/sidebar.py:13` period choices 3, 5, 10; `:67` default "5 years"; `:15` earliest date 1 Jan 1980.
- `:99-102` risk-free slider 0 to 10, step 0.05; `:101` default rounded to two decimals (the package's 4.153% becomes 4.15%, so the app computes with 0.0415).
- `:118-121` cap slider 5 to 100, step 1, default 30.
- `:112` "3-month" and `:143` "252 trading days" in captions. The 252 is typed here and is also `TRADING_DAYS` in `src/optimizer/estimators.py`; two places for one constant.
- `app/components/cards.py:12-20` the formats (`.1%`, `.2f`, `.1f`).
- "five" in three strings (`page.py:32`, `Home.py:49`, `cards.py:53`) while the number of cards comes from `METHODS`.

Math in `app/`: percent to decimal (`/ 100`), `round(rate * 100, 2)`, and the date arithmetic for the quick periods. Nothing financial.

## Findings

Owner is the app-builder unless stated.

### Group A: fix before the owner sees it

**A1. The footer has no "no liability" sentence (hard line 8).** `app/components/page.py:96-105`. Hard line 8 names three things for the visible short form: educational only, no liability for use, past performance. The footer has the first and the third. Against `docs/PLAN.md` section 7: item 1 present; item 2 (no responsibility for use or decisions) absent; item 3 present; item 4 present in part ("hypothetical and computed on past data", without "not a forecast"); item 5 present; items 6, 7 and 8 (costs, survivorship, model assumption) absent, which is a reasonable deferral to the Methodology tab. Item 2 is not a reasonable deferral: there is no Methodology tab until Part 7, so today the app states it nowhere. One sentence fixes it.

**A2. The empty state says something false when no ticker is selected.** `app/Home.py:27` with `app/components/page.py:82-90`. Input: remove every ticker. Shown: "Nothing to compare yet. None of these tickers has usable prices for the dates chosen. Check the symbols, pick other dates, or go back to the ready-made example in the panel on the left." followed by "What happened: Add at least one ticker in the panel on the left." There are no tickers and no dates problem. The same paragraph is also beside the point when every ticker was rejected for its currency (`WALMEX.MX, SAP.DE`): checking symbols or dates will not help. No test catches wording here.

### Group B: fix before the app goes public with this page (before the push to `main`)

**B1. With the default 30% cap, any selection of three assets or fewer shows the cap warning instead of results.** `app/components/sidebar.py:120`, `app/Home.py:42-51`. Inputs: `AAPL, MSFT` (needs 50%), `AAPL, MSFT, BTC-USD` (needs 33.34%), `AAPL` (needs 100%), or four tickers where one is rejected. The warning is correct and clear, and it is one of the plan's differentiators. But this is the first thing a visitor meets after typing two or three tickers of their own, and it reads as an error on first contact. This is a flow decision for the owner, not a defect: keep as is, or change the default or how it adapts to the number of assets. I am not proposing which.

**B2. A failed download is remembered for an hour.** `app/cache.py:13-15`. `st.cache_data(ttl="1h")` stores whatever `get_prices` returns, including the fallback to saved data and the empty result. Reproduced: with Yahoo failing, `cache.prices(("NVDA", "AMD"), ...)` returned the empty result with "Check the symbols or try again later."; with Yahoo working again the same call returned the same empty result until the cache was cleared (then 980 rows from Yahoo). So "try again later" does nothing for an hour, for every visitor who asks for the same tickers and dates, and a short Yahoo hiccup pins the example to "saved data" for an hour. The same holds for the risk-free rate for six hours (`app/cache.py:18-20`), which is harmless. Failures should not be cached, or for much less time.

**B3. Uncaught exceptions show the traceback and server paths to visitors.** `.streamlit/config.toml` (no `[client]` section). In the installed Streamlit 1.67.0 `client.showErrorDetails` defaults to `"full"` (`streamlit/config.py`). The app catches `InputError` and the package turns method failures into `OptimizationError`, so I found no real input that raises. But anything unexpected (I forced a `ZeroDivisionError` inside a method) lands on the visitor's screen with file paths. Setting the option to `"none"` or `"type"` keeps errors surfacing in the logs, which is what the coding standards ask, without showing them to the public. Owner: devops or app-builder.

**B4. The visible `#placeholder` in the answer card and the footer link to `#placeholder`.** `app/components/answer.py:11`, `app/components/page.py:14, 103`. Both are logged under "Pending owner input", as they should be. The link opens the app itself in a new tab. Listed here only so they are not forgotten at the push: the owner decides whether the page may go public with them.

**B5. The plain explanations of the five card metrics are only native hover tooltips.** `app/components/cards.py:43` (`title="..."`), `app/assets/style.css:202` (`cursor: help`). There is no "?" icon, nothing shows on a touch screen, and keyboard users cannot reach them. The content rules ask for explanations behind a "?" help icon. The sidebar controls do have it; the cards, which carry the terms a non-expert most needs explained (Sharpe, Effective N), do not. Whether a phone shows anything cannot be confirmed without a device, but `title` attributes do not open on tap in mobile browsers.

**B6. A change to `src/optimizer/` is not picked up by a running app.** Not a defect in the code; a deploy consequence to know. Streamlit's watcher only reloads modules inside the script's folder (`app/`) or on `PYTHONPATH` (`streamlit/watcher/local_sources_watcher.py`, `_file_should_be_watched`); I checked that `src/optimizer/data.py` is neither. If Streamlit Community Cloud updates a running app in place after a push (the earlier note in `docs/STATUS.md` suggests it did not reinstall), new app code would run against the package modules already in memory. Whoever pushes should reboot the app after any push that touches the package, and confirm in the log. Owner: devops. Not verified on the Cloud.

### Group C: can wait for Part 7

**C1. Test gaps.** `tests/test_app_smoke.py`. The tests are offline (proved above) and assert what their names say. Mutations applied to a copy outside the repo:

| Change | Caught by |
|---|---|
| Cards in reverse order; two cards swapped | `test_preset_shows_five_cards_from_the_snapshot` |
| Cap warning text removed; cap check removed | `test_infeasible_cap_shows_the_warning_and_no_cards` |
| Short-period note not shown | `test_period_under_a_year_shows_the_short_period_note` |
| Cache key without the cap | `test_changing_a_control_recomputes` |
| Cache key without the estimator | `test_covariance_option_recomputes` |
| Price cache key without the dates | `test_too_short_period_shows_the_input_error`, `test_period_under_a_year_shows_the_short_period_note` |
| Price cache key without the tickers | `test_unknown_ticker_only_shows_the_empty_state` |
| Footer removed | `test_preset_shows_five_cards_from_the_snapshot` |
| `InputError` not caught | `test_too_short_period_shows_the_input_error` |
| Example not loaded by default | eight tests |
| **Escaping removed in notices; in cards** | **nothing** |
| **Cache key without the risk-free rate** | **nothing** |
| **Risk-free slider ignored** | **nothing** |
| **Quick period ignored (always 5 years)** | **nothing** |
| **Volatility shown where the return goes; a typed number on the card** | **nothing** |
| **Risk-free default typed as 4%** | **nothing** |
| **A method's failure reason not shown** | **nothing** |
| **Data notes not shown** | **nothing** |
| **Wrong method color** | **nothing** |
| **Help removed from a control** | **nothing** |

The ones I would ask for: one test that compares the card figures with `run_all` on the snapshot (it covers hard line 2 on the screen), one with a ticker containing `<` (escaping), one that moves the risk-free slider, one that picks 3 years, and one that forces a method failure. Colors and helps can be a cheap assertion on `METHOD_COLORS` against the contract and on each widget's `help`.

**C2. The cap notice in the sidebar carries no information.** `app/Home.py:44-45`, `app/components/sidebar.py:26, 129`. Under the slider it says "Too low for these assets. The note on the right says why." On a phone the sidebar is an overlay and nothing is "on the right". A `DeltaGenerator` travels out of the sidebar in `Controls` only for this. Either the slot shows the real minimum (it is in `cap.message` and `cap.min_cap`) or the slot goes.

**C3. The period control can be deselected.** `app/components/sidebar.py:64-74`. Clicking the selected button clears it; the code then falls back to 5 years with nothing highlighted (confirmed: value `None`, 5-year results). `st.segmented_control` in 1.67.0 has a `required` parameter that prevents it.

**C4. Notes are classified by matching their wording.** `app/components/page.py:63-69`. `CALENDAR_MARKERS` looks for "dates left out because" and "dates removed because" inside the package's notes. If the data-engineer rewords a note the app silently shows it in the other style, and no test notices. Also, with two calendar notes the same explanatory sentence is printed twice (input: `AAPL, MSFT, ^GSPC, GC=F, EURUSD=X`). Better solved with the data-engineer (a kind on each note) than in the app.

**C5. Dead CSS selector.** `app/assets/style.css:7-9`. `[data-testid="stDecoration"]` does not exist anywhere in the installed frontend bundle, so the rule does nothing. The other hooks exist in 1.67.0 (`stApp`, `stMainBlockContainer`, `stMarkdownContainer`, `stSidebar`) but all are Streamlit internals and can change on upgrade; the version is pinned, so the exposure is at the next bump. The ones that matter most are `.stMainBlockContainer` (page width, justification) and `[data-testid="stMarkdownContainer"] p` (justification).

**C6. Notice bodies are not justified.** `app/components/page.py:57-60`, `app/assets/style.css:17-21`. The justification rule targets `p`; the notice text sits directly in a `div`, so alerts and info notes stay left-aligned while the footer, the card notes and the answer are justified. Read from the CSS, not seen. These are full-width, so the rule's new exception for narrow columns does not cover them. (Justified text inside the narrow cards is one of the four layout items the orchestrator already has with the app-builder, under the exception the owner added to `CLAUDE.md`; not reported here.)

**C7. Caches have no size limit.** `app/cache.py:23`. `results` has no `ttl` and no `max_entries`; `prices` has no `max_entries`. Measured: about 6 KB per result and 112 KB per 5-year price set, so it takes many distinct inputs to matter on the Cloud's memory, but the growth is unbounded for the life of the process. Related: there is no upper limit on the number of tickers (50 took 6.3 s; nothing stops 500).

**C8. Copy and accuracy, minor.** All in `app/components/`.
- `sidebar.py:106-107`: "The Sharpe ratio measures each portfolio's return above this rate." It is that return per unit of volatility; the card tooltip says it correctly.
- `sidebar.py:112` (and the package docstring): "3-month US Treasury bill yield". The source, Yahoo's `^IRX`, is the 13-week bill's discount rate, which sits a little below the investment yield. A reader with a finance background may notice. Owner: data-engineer or quant with the owner.
- `cards.py:12`: the label "Expected return" is the plan's word and the tooltip is accurate ("The average daily return over the period, scaled to a year."), but the label alone reads as a forecast, and the explanation is behind a hover (B5). For the owner to weigh against his own rules on projections.
- `sidebar.py:51`: "The stocks to split your money between" speaks about the reader's money; the header says the same thing neutrally ("split money between them"). Three sentences where the rule is one or two; the covariance help also has three.
- Dates inside the package's notes are ISO ("first price on 2023-09-14") while the app writes "29 Nov 2021". Owner: data-engineer.
- Package wording seen on screen: "1 dates removed"; "The 50% cap binds on BIL: they are held at the cap" (one asset); during an outage with no usable saved dates, "these results come from the saved data" above an empty state. Owner: data-engineer and quant.
- "Short period: results are less reliable." does not appear for periods of about 350 to 364 days (355 and 364 days tested), because the rule is 240 daily returns. The quant documented why; noted so the owner knows "under one year" is approximate.

**C9. A weekend-only window shows a date outside the request.** Input: exact dates 28 to 29 Nov 2026. The data line reads "from 27 Nov 2026 to 27 Nov 2026": Yahoo returned Friday's bar for a Saturday to Sunday request. The app then stops with the 60-returns message, so nothing wrong is computed. Owner: data-engineer.

**C10. Contract drift.** `docs/CONTRACTS.md` does not mention `RiskFreeRate`, `risk_free_default`, `short_period_note`, `app/cache.py`, `app/assets/`, or the `page` and `answer` components. The method colors are also written twice: `app/charts/theme.py:30-36` (the single source for cards and charts) and `.streamlit/config.toml:14` (`chartCategoricalColors`, a literal by necessity). Owner: orchestrator.

## Caching (verified by running and by reading Streamlit's source)

- `prices(tickers, start, end)`: keyed on all three. The quick periods use today's date, so the key changes at midnight on the server's clock (UTC on the Cloud) and no stale window can carry over. Within the hour an intraday price can be kept as the close; that is the hand-check already pending.
- `results(price_frame, rf, max_weight, covariance)`: keyed on everything that changes the result. Streamlit hashes the frame's shape, its dtypes with the column names, and every value with the index; sampling starts only at 50,000 rows and the largest frame here (1980 to today) has about 11,800. Checked: a renamed column, shifted dates, one value changed by 1e-9 and reordered columns each give a different key. Hashing 11,800 by 10 takes 7 ms.
- No stale result is possible from `results`: it is a pure function of its key. The stale case is B2.
- Returned objects are copies (pickled), so one visitor cannot alter another's result.
- The pickling problem. Reproduced by removing the workaround from the fixture in a copy and running the data tests first: `PicklingError: Can't pickle <class 'optimizer.data.RiskFreeRate'>: it's not the same object as optimizer.data.RiskFreeRate`. It needs the package to be imported again while the app's `cache` module is kept. In the running app Streamlit does the opposite: it drops the modules under `app/` on a file change and never drops `optimizer` (see B6). So it is a test-only artefact, and the fixture's answer (forget the app's modules between tests) is the right one.

## Hard lines

| Line | Result | Evidence |
|---|---|---|
| 1. No Streamlit in the package | holds | `grep streamlit src/ scripts/`: nothing. The package diff matches what the data-engineer and the quant logged; nothing in it looks like app work (authorship of uncommitted changes cannot be proved) |
| 2. Numbers from code | holds | Section above |
| 3. Yahoo only | holds | The app calls only `get_prices` and `risk_free_default` |
| 4. `context/` | holds | `git ls-files context`: 0 files; `git check-ignore` matches `.gitignore:10`. The app's text and the context files share no run of five words except a CSS property, a Python import line and the generic name of the Treasury bill |
| 5. No secrets | holds | No key, token, password, email or private path in `app/`, `.streamlit/` or the test file |
| 6. Palette | holds | List below |
| 8. Disclosures | partly | A1 |

Every color literal in `app/` and `.streamlit/config.toml`: `#FFFFFF`, `#6B6878`, `#E4E1EC`, `#1A1A24`, `#820AD1`, `#F0EEF5`, `#1F6FD4`, `#FDF3E7`, `#B45309`, `#FBFAFC`, `#3A8DF2`, `#0BA376`, `#08805D`. All thirteen are in the palette. Derived values, none of which is a new hue: `linear-gradient(100deg, #820AD1 0%, #3A8DF2 100%)` on the header (one gradient on the page); `rgba(26, 26, 36, 0.08)` for the card hover shadow (ink at 8%); `opacity: 0.95` on the white lead text; `rgba(0,0,0,0)` (transparent legend background) and a white-to-violet color scale in the Plotly template. `secondaryBackgroundColor = "#F0EEF5"` uses a line color as the fill of widgets. Not controllable from here: the shades Streamlit derives from the primary color for hover and focus, and its own red for widget errors.

Method colors come from `METHOD_COLORS` in `app/charts/theme.py` and reach the cards as a CSS variable set in `page.apply_styles`; the values equal the table in `docs/CONTRACTS.md`.

## Design system (read from code; rendering not seen)

- Fonts: `font` and `headingFont` in the form `"<name>:<css url>"` are real options in 1.67.0 (`streamlit/config.py`, parsed by `streamlit/runtime/theme_util.py::_parse_font_config`: split on the first colon, one `family=` per URL, name required). Both lines are written correctly, each URL has one family, and the weights requested (Inter 400 to 700, Space Grotesk 500 to 700) cover those used in the CSS. Consequence: each visitor's browser requests the stylesheet and the font files from Google, which sees the visitor's address; if that is blocked the page falls back to the browser's sans-serif. Both fonts are open licence, so they could be served from the app instead; an owner decision.
- Headings and card figures use Space Grotesk, text uses Inter, `font-variant-numeric: tabular-nums` is set on the app and on the figures.
- Body paragraphs in the main area: `text-align: justify` with `hyphens: auto`; the page declares English. Section titles, card names, labels and the empty state are left or centered. Cards have a 16px radius.
- The stylesheet is injected with `st.html`; in 1.67.0 content that is only `<style>` is sent to the event container and takes no space (`streamlit/elements/html.py`). The cards and notices use `st.markdown(..., unsafe_allow_html=True)`.

## Controls against the plan

- Visible by default: Assets, Period, Risk-free rate, Max weight per asset, plus the collapsed "More options". Four controls. "Exact dates" adds From and To (six). Within the plan's intent.
- Every control has a help text. The "More options" caption gives the return frequency, as the plan asks.
- Slider for the two continuous values and radio for the estimator, as in section 4.
- Period as a segmented control: section 4 says radio, section 3 says "quick buttons". It is a single choice and it is what section 3 describes. I would not send the owner a question for this alone; fix C3 and mention it.
- Assets as one multiselect that accepts typed tickers, with the example loaded and a "Back to the example" button when the selection differs: this meets "ticker input, or a ready-made example, a preset loaded by default". `accept_new_options` is a real parameter in 1.67.0 and `AppTest` keeps typed values, including lower case and odd strings. After editing, the example is one click away (button clicked in a test: ten tickers and five cards back). Two things for the owner: there is one example, while the state matrix says "Presets"; and the hint "Type a ticker, then press Enter" is a placeholder, which a multiselect normally hides while it has selections, so with the example loaded only the "?" says tickers can be typed (needs a browser to confirm).

## Rendered HTML

Every dynamic string is escaped with `html.escape` before it enters markup: package notes, cap message, input errors, failure reasons, method names (`page.py:53-59`, `cards.py:37-47`). The remaining interpolations are constants or values the app derives (dates, counts, the source label, method keys).

Input: tickers `<script>alert(1)</script>`, `<img src=x onerror=alert(1)>`, `<b>bold</b>&amp;`, `A"B' onmouseover=x`, and a string of Markdown syntax. Markup sent to the browser:

`<li>&lt;SCRIPT&gt;ALERT(1)&lt;/SCRIPT&gt; removed: no prices returned.</li><li>&lt;IMG SRC=X ONERROR=ALERT(1)&gt; removed: no prices returned.</li>...<li>A&quot;B&#x27; ONMOUSEOVER=X removed: no prices returned.</li>`

A forced failure message containing `<b>` arrived in the card as `&lt;b&gt;`. Tickers are not read from the URL and nothing is stored, so there is no way to make another visitor's browser render someone's input. Whether the Markdown-looking ticker is drawn literally needs a browser; it can only affect styling of one's own page. No test covers escaping (C1).

## Simplicity

`Home.py` is 66 lines and reads top to bottom; one file per component; no state beyond the widget keys and one callback. The two things I would actually ask to change are C2 (the slot passed out of the sidebar) and C4 (classifying notes by their wording). `app/charts/.gitkeep` and `app/components/.gitkeep` can go now that the folders have files.

## Not verifiable without a browser

- That Inter and Space Grotesk actually load, and that tabular figures apply in Space Grotesk.
- Layout at laptop width (five cards across with `min-height: 19rem`, the ten ticker chips in the sidebar) and at phone width (five columns stacking, the sidebar as an overlay).
- The four layout items from the orchestrator's own browser check (card rows, justified text in narrow cards, the header band under the toolbar, the placeholder's typeface) are with the app-builder and are not part of this report.
- Hover states: the card lift and shadow, and the metric tooltips; nothing on touch (B5).
- The help icons' appearance, the expander, the date pickers refusing out-of-range dates.
- Whether the viewer menu still offers a dark theme, which the hard-coded light surfaces are not designed for.
- Any flash of unstyled content while the stylesheet is re-sent on each rerun.
- On the Cloud: B6, and the real-phone check.

## Decisions the app-builder made beyond the brief, for the owner to confirm

1. One multiselect with typed tickers and a "Back to the example" button, instead of a separate example picker and ticker box; one example only.
2. Period as a segmented control with a fourth option "Exact dates"; default 5 years.
3. Defaults and ranges: cap 30% (range 5 to 100), risk-free 0 to 10% in steps of 0.05, earliest date 1 Jan 1980. See B1 for what the 30% does to small selections.
4. Fonts fetched from Google by each visitor's browser, rather than served by the app.
5. Metric explanations as hover tooltips on the cards rather than "?" icons (B5).
6. The short form of the disclosures and its place: small gray text at the bottom of the page. The owner's own rule for material that names securities asks for more prominence than that, and for one element the footer does not have; he should read the footer against his rule and decide whether a line near the top is wanted.
7. A gradient header band and a hover lift on the cards (both within the palette; one gradient).
8. Calendar notes shown as a quiet info note, other data notes as an alert; the short-period note under the answer.
9. Cache lifetimes of one hour for prices and six hours for the risk-free rate (B2).
10. The label "Expected return" for a historical average (C8).

## For the orchestrator's own decisions

The decisions logged since Part 4 that touch this part (Part 6 in parallel with Part 5 on a placeholder answer; mid-tier model for the build; read-only git for agents) are logged with reasons and are consistent with the hard lines. One reminder: the standing permission to push after a PASS should not be applied to this PASS as it stands, because the push publishes the page; group B first.
