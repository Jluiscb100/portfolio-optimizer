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


---

# Part 6 gate build · review before the merge to `main` · 30 Nov 2026

Reviewed: `app/**`, `.streamlit/config.toml` and `tests/test_app_smoke.py` on branch `wip/parts-5-6` (started at `8530488`, finished at `ff8a46b`; the app files are the same in both), against `main` at `78cc898`. Started from the code; the earlier review of this round left nothing. Out of scope, another reviewer has them: `frontier.py`, `narrative.py`, `estimators.py`, `constraints.py`, their tests and `docs/methodology.md`. Files this review changed: this section, the matching section in `docs/reviews/part-3-data.md`, one entry in `docs/STATUS.md`, and `tests/test_note_presentation.py`, which the owner asked the reviewer to write (section 6). Experiments that change code ran in copies outside the repo.

## Verdict: PASS for merging to `main`, with one decision for the owner first (H1)

Everything the owner decided for this gate is built as decided, every figure on the page is the package's, the example's first view makes no network call, and nothing I tried produced a traceback or a wrong number. H1 is not a defect of the build: three of the eight disclosures of `docs/PLAN.md` section 7 are not on the public page until the Methodology tab exists, and hard line 8 is the owner's to read. Findings A1 to A3 are real and small; they can be fixed before the merge if the app-builder has an hour, or first thing in Part 7.

## What I ran

| Check | Result |
|---|---|
| `uv run ruff check`, `uv run ruff format --check` | clean |
| `uv run pytest` at `8530488`, before my rewrite | 1027 passed, 4 errors, all in `tests/test_note_presentation.py` |
| `tests/test_app_smoke.py`, `tests/test_data.py`, `tests/test_package.py`, `tests/test_note_presentation.py` with every way out of the machine refused and counted (socket connects other than loopback, DNS, `curl_cffi` and `requests` sessions) | 190 passed, 0 outbound attempts |
| Fresh copy of the app in Chrome, port 8737, and a copy with a forced error on port 8738; both stopped | section 1 |
| `AppTest` scripts of my own, independent of the app-builder's tests | sections 2 to 4 |

## 1. The browser step: done

Chrome, a fresh copy started for this review (never a running one), desktop at 1600 px, and the page framed at 800 px and 390 px. What I saw:

- **Header band, fonts, colors.** Violet to blue band with the subtitle as decided; headings and figures in Space Grotesk, text in Inter (both reported as loaded by the browser); tabular figures on; the five dots in the table header and beside the checkboxes are `#6B6878`, `#3A8DF2`, `#820AD1`, `#0BA376`, `#1F6FD4` in the fixed order; highlight fill `#F0EEF5` with bold.
- **First view.** "10 assets · daily prices from 29 Nov 2021 to 27 Nov 2026 · the example's saved prices from Yahoo Finance", the educational line, the card "What this period shows", five ticked checkboxes, the table with seven rows, the note "Highlighted: the strongest value in each row among the methods shown.", no "Learn more" link, the footer with the link.
- **"Use the latest prices".** The line became "10 assets · daily prices from 30 Nov 2021 to 27 Nov 2026 · Yahoo Finance" and the figures moved slightly (the window now ends today); the button is gone for the rest of the visit.
- **Three assets and the cap line (the owner's extra request).** AAPL, MSFT, JNJ opened with results at 38%. With the slider at 20% the sidebar read "Too low: the minimum here is 34%." and the main area "A 20% cap cannot be met with 3 assets: the weights would add up to 60% at most. The lowest cap that works is 33.34% (1 divided by the number of assets)."; at 33% the same two messages (with 99%); at 34% the results came back. Also through `AppTest` with AAPL, MSFT, KO: the same three outcomes.
- **Two assets** opened with results at 55%. Ten assets under 10% read "Too low: the minimum here is 10%.".
- **Unticking.** Columns disappear one by one, the sentence follows the selection, the last ticked box is disabled and cannot be unticked.
- **A failed method.** PFE alone at a 100% cap: the Maximum Sharpe column is seven dashes in gray, never highlighted, and its reason is under the table in the alert color.
- **A rejected ticker, a typo with markup, stock and crypto together.** KO, btc-usd, ^FTSE and `<b>zz</b>`: one alert "A note on the data" with two lines (the index removed with the type reason although it is also not in dollars, so one note; the typo shown as text, not as bold), one quiet notice "Good to know" with "Crypto is measured on stock trading days; weekend moves are included in the next trading day's return.", results for two assets.
- **Empty selection.** The educational line, "Pick at least one asset", the footer.
- **Keyboard.** Tab order: sidebar controls, then each checkbox followed by its info button, the table frame, the seven metric info buttons, the footer link. On a metric info button: Space opened the definition, Enter closed it, Space opened it again, Escape closed it, Tab moved on and hid it; the five checkboxes stayed ticked throughout; focus ring in violet.
- **Widths.** At 800 px the sidebar stays open and the main column is 486 px; the table scrolls inside its frame with the metric column fixed and its edge shadow; no sideways scroll of the page. At 390 px the sidebar collapses to its expand control, text is left-aligned, the table scrolls sideways under the fixed column. See A3 for the answer card at 800 px.
- **An unexpected error** (forced in a copy): the header, then Streamlit's own box "This app has encountered an error. The original error message is redacted ...", no path and no traceback on the page; the traceback with the message is in the server log. The footer is not drawn in that state (A6).
- No console errors.

Not seen in the browser: a period under one year and exact dates (covered by `AppTest` only), a real phone, a browser without the popover API, the deployed page.

## 2. Numbers (hard line 2)

My own script compared the page with the package for 139 pages: every one of the 31 possible selections on the example, then 108 combinations of period (3, 5, 10 years), cap (10, 11, 15, 30, 57, 100%), rate (0, 4.15, 9.95%) and estimator. 4,340 cells equal the package's value at the displayed precision; every highlight follows the rule (direction per row, ties at the displayed precision, none for Effective N, computed among the selected methods); the sentence on screen equals `one_sentence_answer(run, inputs, selected)` on every page. The app tests do not assert the sentence's wording, only equality with the package, so the quant's rewording at `ff8a46b` broke none of them.

`highlighted` on its own: 17.31% and 17.34% are both marked (same text), 12.349% and 12.351% are not (12.3% and 12.4%), one method is marked alone, no values gives no mark.

`sidebar.lowest_cap_on_slider` for 1 to 60 assets: always the smallest whole percent that `check_cap` accepts, and one less is refused. 2, 3, 6, 7, 10 and 30 assets give 50, 34, 17, 15, 10 and 5; exact values never round up. `default_max_weight` is feasible for every count.

The only arithmetic in `app/` is formatting, the comparison for highlights, the cap rounding and percent to decimal conversions of the sliders. One typed figure in on-screen copy: "annualized with 252 trading days" (`app/components/sidebar.py:209`), see A7.

## 3. First load and the cache

Three cold processes, `AppTest` first run of the example: 2.61, 2.81 and 2.70 s in total, of which imports 0.97 to 1.03 s and the first run 1.64 to 1.78 s. After the run `yfinance`, `curl_cffi` and `sklearn` are not in `sys.modules` (so no Yahoo call is possible on that path), and 0 socket or DNS attempts were counted.

Other paths: "Use the latest prices", any other selection and exact dates go through `cache.prices` to `get_prices`. Keys: `recent_prices` and `yahoo_prices` on tickers, start and end; `saved_example` on tickers and years; `results` on the price frame, rate, cap and estimator; `answer` on those plus the selection. Streamlit's hash of a frame covers its values, index, column names and dtypes (read in `streamlit/runtime/caching/hashing.py`). The saved example and a live result live in different caches and the data line is chosen by the path, not by the data, so they cannot be confused: the saved example always says "the example's saved prices from Yahoo Finance", a live result "Yahoo Finance", and a fallback "saved data (Yahoo Finance was unavailable)" with the warning. When the saved prices are old the line shows their real last date, which is honest and calm; nothing else says they are not current (A8).

`fileWatcherType = "none"`: the app starts and serves; `streamlit config show` gives `"none"`, and with `--server.fileWatcherType auto` on the command line gives `"auto"`. `showErrorDetails = "none"` and `toolbarMode = "minimal"` are in effect (no Deploy button, no developer menu seen).

## 4. State

- **Selector.** At least one stays on in normal use. Two findings: A1 (the selection is lost after any state without results) and A4 (zero selected is reachable in one rerun).
- **Cap slider.** Follows `default_max_weight` for the assets that survived (1, 2, 3, 6, 7 assets: 100, 55, 38, 30, 30) until the visitor moves it; then the value is kept across selections and across "Back to the example", and an infeasible value gives the warning. Consequence of the decision, for the owner: A2.
- **Period.** Quick periods on the example use the saved prices; exact dates and any other selection use Yahoo.

## 5. Info controls

Markup as designed: a `type="button"` with `popovertarget`, an empty `popover="auto"` element, a `role="tooltip"` bubble shown by CSS. In the browser: 12 controls, each named "About <name>", each described by its definition, no duplicate ids on the page, none inside a label or a form. Without the popover API the stylesheet falls back to showing the bubble on focus (read, not run). The twelve definitions are accurate as finance. Two wording notes: A9.

`app/labels.py` is the single source for the table and the selector. One second wording of a definition lives outside it: the risk-free help says "Sharpe is the return above this rate for each unit of volatility." (`app/components/sidebar.py:153`).

## 6. Notes by kind, and the test the owner asked for

`app/components/page.py:129-130` sorts notes by `Note.kind` only. No file under `app/` reads the text of a note or of a package message to decide anything.

`tests/test_note_presentation.py` was rewritten (it is in the tree at `ff8a46b`; 25 tests, about 20 s, offline, clean under `ruff check` and `ruff format --check`, no import from another test file). What it proves:

1. **Every note, both paths, through the real app.** Twelve scenarios drive the real data layer and render the result with `app/Home.py` under `AppTest`: eleven through `get_prices` as after "Use the latest prices" (results from Yahoo, the empty result, the fallback to saved data, rejections by type and currency, the three "Could not confirm" notes, late listing, gaps, data ending early, dates left out in the singular and the plural, stocks with crypto, crypto only) and one through `saved_prices` as on the example's first view, on a damaged copy of the saved prices in a temporary folder. For each note it reads from the page whether it sits in the quiet notice or in the alert. A scenario fails if the app did not call the path under test exactly once.
2. **Coverage is enforced.** Every wording template in `optimizer.data` (`REMOVED`, `REASON_*`, `REJECT_*`, `TEXT_*`; 21 today) must be produced by a scenario; a new template fails the test until a scenario covers it.
3. **Rewording changes nothing.** Every template is replaced three times (a bare tag with its values; every phrase an old or a likely classifier would match, in every note; those phrases placed only in notes of the opposite kind) and the presentation of every note must be the same as with today's wording.
4. **The owner's table.** Date notes and the crypto line are quiet; every other note is an alert, per template.
5. **The source of `app/`.** An AST scan fails if a file imports a pattern module, imports or reads a wording constant of the package, applies a string test to something named like a message, or compares or searches a message.

Proof that it bites, in a copy outside the repo with this classifier put back into `app/components/page.py`:

```python
quiet = lambda n: any(m in n.text for m in ("left out", "removed because", "Crypto is"))
info = [n.text for n in notes if quiet(n)]
warnings = [n.text for n in notes if not quiet(n)]
```

Result: 3 failed, 22 passed. With today's wording nothing looks different on the page; the test fails anyway:

```
E   AssertionError: ('TEXT_LEFT_OUT', '[TEXT_LEFT_OUT]  3 dates them ODD')
E   assert 'po-notice--alert' == 'po-notice--info'

E   AssertionError: only tags and values
E   Differing items:
E   {'stocks and crypto together': ['po-notice--alert']} != {'stocks and crypto together': ['po-notice--info']}
E   {'calendar notes, singular': ['po-notice--alert', 'po-notice--alert']} != {'calendar notes, singular': ['po-notice--info', 'po-notice--info']}
E   {"the example's first view on damaged saved prices": ['po-notice--alert', 'po-notice--alert', 'po-notice--alert']} != {... ['po-notice--alert', 'po-notice--info', 'po-notice--alert']}

E   AssertionError: {'app\\components\\page.py': ['line 129: looks inside a message: m in n.text']}
```

Limits. The presentation is read from the markup `AppTest` returns (the class of the notice), not from pixels: a stylesheet that drew both kinds alike would pass. The scan is a heuristic: it misses a message passed under an unrelated parameter name, matching moved to a helper outside `app/`, and `getattr` tricks; the rendering tests are the real guard. Notes that are not `Note` objects (the cap message, `InputError`, the short-period line, method failures) are covered by the scan only. The test knows the two class names `po-notice--info` and `po-notice--alert`. In one of four runs of the mutated copy, while the machine was out of memory, `pandas.read_csv` raised "out of memory"; it did not recur in six further runs.

## 7. Styling safety

The three stylesheet tests are in place and bite (section 9). Selectors that depend on Streamlit's own markup, and what an upgrade that renames them would break (no automated test can see any of this; `streamlit==1.67.0` is pinned exactly, so an upgrade is a deliberate step and needs the browser step):

| Selector | Used for | If it stops matching |
|---|---|---|
| `.stMainBlockContainer`, `[data-testid="stMarkdownContainer"] p` | justification; also the prefix of the rules for the subtitle, the educational line, the answer text, method notes, the table note and the empty state | paragraphs fall back to Streamlit's defaults; the answer loses its size and weight, the educational line its box |
| `[data-testid="stSidebar"]`, `stCaptionContainer` | sidebar border, left alignment | sidebar text follows the main rules |
| `stMultiSelect`, `stMultiSelectTagsContainer`, with `:has(>)` | lifts the height cap of the assets box | ten chips scroll inside four and a half rows |
| `.st-key-po-selector`, `[class*="st-key-po-pick-"]`, `.st-key-pick-<key>` | selector layout; the method color variable of each checkbox dot | dots lose their color (the variable is unset) |
| `stCheckbox ... p::before` | the dot beside each checkbox | no dots |
| `stElementContainer`, `stMarkdown`, `stMarkdownContainer` forced to `position: static` inside the selector, with `:has(>)` | anchors each method bubble to the selector | bubbles anchor to their icon and can leave a phone screen |
| `.stApp` | tabular figures | proportional figures outside the table |

Every color literal in `app/` and the config is in the palette; the two `rgba(26, 26, 36, ...)` shadows are the ink color with transparency. No less-than sign in the stylesheet. Alignment: justified with hyphenation at normal width, left in the sidebar, the educational line, the subtitle, bubbles, the table note, and everything under 640 px; one gap, A3.

## 8. Escaping, errors, disclosures, copy

Every dynamic string goes through `escape` before `unsafe_allow_html` (titles, note lines, the sentence, method names and notes, definitions, the link address); seen in the browser with a ticker of markup characters. Copy: plain English, no em dashes, no emojis, nothing that reads as advice; "assets" wherever ETFs and crypto are accepted ("stocks" only in the footer's "the example stocks", which is correct, and in the list "Stocks, ETFs and US-dollar crypto"). The en dash is used once, as the "no result" mark in a failed method's cells, with `aria-label="No result"`. Checked against the owner's local red lines: examples illustrate a method, nothing recommends.

The educational line is present in every state: results, cap warning, empty selection, wrong dates, no usable ticker, too little history (seen or run in each).

## 9. Tests

74 app tests, offline (proved above). What they catch and miss, and the order check, are in the last section, "Mutations and test order".

## Findings

**H1 (hard line 8; the owner decides before the merge). Three of the eight disclosures are not on the public page yet.** `app/components/page.py:161-171`. The footer covers items 1 to 5 of `docs/PLAN.md` section 7 (education only and no recommendation, no responsibility, past performance, hypothetical results on past data, third-party data with errors or delays). Items 6 (no fees, taxes or transaction costs), 7 (survivorship bias) and 8 (the model assumes the past represents the future; results depend on the period) are planned "in full in Methodology", and that tab arrives in Part 7. Until then they are nowhere in the app. Either accept that for the days until Part 7, or add one sentence to the footer now.

**A1 (medium-low; app-builder). The method selection is forgotten after any state without results.** `app/components/selection.py:22-23, 36-37`. The checkboxes are not drawn in the cap warning, the empty selection, wrong dates or too little history; Streamlit drops the state of widgets that are not drawn, and the next run with results sets all five back on. Seen in the browser: Equal weight unticked, cap lowered below the minimum and raised again, all five ticked. The selector is meant to be the single page-wide selection state. Fix idea: keep the selection in a plain session key that the checkboxes write to.

**A2 (low; for the owner, a consequence of "a visitor's own choice is kept"). After the cap slider is touched once, a smaller selection opens on the cap warning.** `app/components/sidebar.py:174-176`. Seen in the browser: the slider moved and put back to 55% with two assets, then one asset selected: "A 55% cap cannot be met with 1 asset ...". The same happens going from ten assets at a chosen 20% to three. That is the behaviour the default by number of assets was introduced to avoid, and there is no way back to "follow the default" within the visit. Options: accept; or raise a chosen cap that became infeasible to the minimum and say so in one line.

**A3 (low, visual; app-builder). Between about 641 and 1000 px the answer card is justified in a narrow column.** `app/assets/style.css:15-19, 30-36, 192-200`. The left-alignment switch looks at the screen width (640 px), not at the column. At 800 px the sidebar is open, the main column is 486 px and the answer text (20 px type, about 33 characters per line) is justified with wide gaps between words; the footer and method notes are justified in the same column at about 60 characters, which is within the rule. The design rule says left under roughly 45 characters per line. Fix idea: left-align the answer text by the width of its container, or raise the breakpoint for it.

**A4 (low; app-builder). Zero methods selected is reachable.** `app/components/selection.py:52`. The last box is disabled only after a rerun, so two boxes unticked within one rerun (two quick clicks) leave none: the card reads "No method is selected.", the table has only the metric column, the caption "At least one method stays on." is absent, and all boxes are enabled, so the visitor can recover. Reproduced with `AppTest` by setting the last two boxes to false before one run; not reproduced by hand. No test covers it.

**A5 (low; quant, package wording shown by the app).** The failure reason for maximum Sharpe says "No portfolio within the cap has an expected return above the risk-free rate of 4.15% ..." while the screen says "Average return" everywhere by the owner's decision. Also, a table cell can read "-0.0%" for a tiny negative average return (`"{:.1%}"` in `app/labels.py`), while the sentence never does (`narrative.format_percent`).

**A6 (low; app-builder). On an unexpected error the footer is not drawn**, so the short disclosures are missing in exactly that state (`app/Home.py:76-77`: the exception stops the script before `page.footer()`). Streamlit's error box also carries its own "Ask Google" and "Ask ChatGPT" links and its own red. A `try`/`finally` around `show_results()` would keep the footer.

**A7 (low; app-builder with the quant). "annualized with 252 trading days" is typed in the app** (`app/components/sidebar.py:209`). It is true today; it will be wrong for a crypto-only selection the day the annualisation rule on hold is built. Take the figure from the package when that change lands.

**A8 (low; app-builder).** The Period help says "ending at the latest close" (`app/components/sidebar.py:102`); on the saved example the period ends at the saved file's last date, which after a monthly refresh can be weeks old. The data line states the true date.

**A9 (low; app-builder).** "The average loss on those worst days, the worst 1 in 20." reads alone in its bubble, where "those" has nothing to point to. A stray tab stop named "Link to heading" (Streamlit's anchor on the page title) sits between the sidebar and the first checkbox.

**A10 (low; orchestrator). `docs/screenshots/gate-phone-footer.png` is out of date**: it shows the removed "What do these numbers mean?" block and the developer toolbar with "Deploy". Nothing private. The four images that are 607 px high may all be from the earlier round; worth a look before they are shown on the site. All thirteen PNG files carry no metadata (only `IHDR`, `IDAT`, `IEND` chunks).

**A11 (note; app-builder).** The caches have no size limit (`app/cache.py`); every distinct rate, cap, estimator and selection adds an entry for the life of the process. Entries are small; worth a `max_entries` before traffic.

## Hard lines

No Streamlit import under `src/optimizer/`. `git ls-files context` is empty and `context/` is ignored. No secret, private path or address in the changed files. Yahoo only. Palette only. Disclosures: H1. Numbers from code only: section 2.

## Not verified

- A real phone (tap to open and close a definition), a browser without the popover API, the deployed page from a clean browser, Yahoo from the Cloud, the saving from turning the file watcher off on the Cloud.
- A period under one year and exact dates in the browser (run through `AppTest` only).
- A4 by hand.

## Mutations and test order (app)

Each change was made in a copy outside the repo and `tests/test_app_smoke.py` plus `tests/test_note_presentation.py` were run against it (99 tests).

Caught (the number of failing tests in brackets): highlight direction flipped for volatility (2), largest weight (2) and CVaR (2); Effective N highlighted (3); tie rule removed (1); a failed method highlighted (1); a failed method showing a figure instead of the dash (1); selection not applied to the highlights (1) or to the sentence (1); the last method can be unticked (1); default cap ignored (2); chosen cap reset when the selection changes (9); educational line missing in the cap-warning state (1) and with no assets (1); the example calling Yahoo on its first view (18, and 6 more in the note test); the saved rate replaced by a live call (8); the cap line rounded to the nearest instead of up (4) and without the floating-point guard (2); a metric definition (1) or a method definition (1) changed outside `labels.py`; escaping removed from the note list (1) and from method notes (1); a less-than sign in the CSS (1); `popovertarget` removed (1); `aria-describedby` removed (3); the name dropped from `aria-label` (4); notes shown by their text (3, and 5 in the note test); the data line saying "Yahoo Finance" for the saved example (9); the footer link changed (1); the highlight note reworded (2); the subtitle reworded (1); the VaR row dropped (8); each of the three config values changed (1 each); a failed download kept for an hour (1); `InputError` not caught (1); the cap check skipped (7); the rate left out of the results (4).

Not caught by any test:

| Change | Why it matters | Owner |
|---|---|---|
| Educational line missing when the start date is after the end date | the owner asked for the line in every state without results; the parametrized test covers the cap warning and the empty selection only | app-builder |
| Escaping removed from a single-line notice (`<p>{line}</p>` in `page.notice`) | caught only by the reviewer's note test (4 errors), by accident of a scenario with one note; no app test shows one note containing markup | app-builder |
| Escaping removed from the sentence, from a definition, from the empty state | these hold package text and constants today, so the risk is low; a ticker name inside the sentence is the one place where visitor input could arrive | app-builder |
| The selection surviving a state without results (A1), zero methods selected (A4) | no test | app-builder |

Order: the whole suite with the test files in reverse order gives 1033 passed, the same as in the normal order; no order dependence, including the test that hides the editable install and imports the package again.
