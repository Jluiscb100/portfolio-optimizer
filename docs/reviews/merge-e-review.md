# Merge E (Part 8, the release), full review of docs and hygiene · 2 Dec 2026

Level: full review of `wip/merge-e` at `b8db918` against `main` (`6d9f1bf`, merge D, already reviewed and deployed). Bounded as asked: a release review of the README, the screenshots and the public repo's hygiene, not a re-review of the app's math. No code changed in this branch (`git diff main..wip/merge-e --stat`: `README.md`, `docs/STATUS.md`, 14 new PNGs in `docs/screenshots/`). Git: read-only commands only. Files changed by this review: this file only. Scratch scripts and screenshots live in the session scratch folder, outside the repo. The full pytest suite was not run (the orchestrator runs it alone on the final commit).

## Verdict

**PASS for merging to `main`.** Nothing blocks. The README is short, accurate on every point checked against the code and `docs/methodology.md`, carries all eight disclosures faithfully, renders cleanly on GitHub with every image and link working, and the repo is clean for a public release: `context/` untracked and ignored, no private path, email, secret or private name in any tracked file, every image free of metadata. One medium finding (M1, one sentence of the README overstates the "Learn more" links) should be fixed in the same merge; it is a one-line wording change that the orchestrator can check by diff, with no new review. The rest are lows or owner decisions.

## Findings

| Id | Severity | Owner | File | What | Why it matters | How to reproduce |
|---|---|---|---|---|---|---|
| M1 | medium | devops | `README.md:33` | "Each control and metric has a short plain-language explanation and a "Learn more" link to its part of the methodology." The sidebar controls (assets, period, exact dates, latest prices, risk-free rate, max weight, covariance) have a `help=` tooltip but no "Learn more" link: the Methodology links exist only for the five methods, the seven metrics, the highlight note, the tab blocks and the footer (`labels.METHODOLOGY_SECTIONS`, `page.learn_more`). | The README is the public face of the repo; a claim that is not true of every control is the kind of overstatement `context/red-lines.md` and the style rule on absolutes forbid. | `grep -n "href\|methodology" app/components/sidebar.py` finds nothing; `app/labels.py:175-190` lists every link target. Suggested: "Each control has a short plain-language explanation, and each method and metric a "Learn more" link to its part of the methodology." |
| L1 | low | devops | `README.md:21` | "The app opens on a ready-made example, so the screen is never empty." True on opening, but if the visitor removes every asset the app shows a prompt instead of results (`docs/screenshots/gate-desktop-empty-selection.png`). | Same rule on absolutes; easy to make exact. | Clear the asset box in the app. Suggested: "so the first screen is never empty" or "so you never start from an empty screen". |
| L2 | low (owner decision) | orchestrator | `docs/screenshots/look-*.png` | The ten `look-*` images are for the owner's approval of the look and will be public on `main`. Two of them (`look-returns-30-assets-10y-log-desktop.png`, `-phone.png`) show a logarithmic Returns axis that the app does not have (made in a scratch copy, per `docs/STATUS.md`). | A visitor browsing `docs/screenshots/` could take the log images as a feature of the app. Nothing private is in them. | Open the two files. Options: keep them (they are named "look-" and described in STATUS), or keep the approval images off `main` after the owner decides. Conservative: leave the log pair off `main` until the owner chooses the axis. |
| L3 | low (cosmetic) | devops | `README.md:11-17` | The Risk and Returns screenshots sit side by side at 463 px each; the Risk image is 1461 px tall and the Returns one 1022, so the Returns cell is centred with blank space above and below, and the text inside both is small at that size (sharp when clicked, GitHub opens the full image). | Reads fine, slightly uneven. | Open the README on GitHub at 1400 px (screenshot below). Optional: stack them, or crop Risk to the concentration table and contribution chart. |
| L4 | info | orchestrator | CI | The CI run on `b8db918` was in progress at the time of this review (`check`, started 03:24 UTC); `main` at `6d9f1bf` is green. | `main` only takes green work (hard line 10). | GitHub API `commits/b8db918.../check-runs`. Confirm it is green before the merge. |

## 1. README accuracy, claim by claim

| Claim | Checked against | Result |
|---|---|---|
| Five methods: equal weight, minimum variance, maximum Sharpe, risk parity, inverse volatility; all on the same price history | `src/optimizer/methods`, PLAN section 5 | true |
| Live app link | loaded in the browser, 200, app renders | true |
| Opens on a ready-made example | sidebar default, local copy shows "Ready-made example: Diversified US large caps" | true (L1 on "never empty") |
| Up to 30 tickers; 3, 5 or 10 years or exact dates; risk-free rate; max weight per asset | `sidebar.py:23` `PERIODS`, `:31` `MAX_ASSETS = 30`, sliders at `:355`, `:394` | true |
| One sentence: "earned the most above cash for the risk it took" and "the steadiest" | `narrative.py` `GLOSS`, `WHILE_STEADIEST`; the local copy prints exactly that | true |
| Table rows: average return, volatility, Sharpe, effective N, largest weight, one-day VaR and CVaR; strongest value highlighted; tick methods, page follows | `labels.TABLE_ROWS`, the local screenshot, earlier part reviews | true |
| Seven tabs and their contents (frontier with random portfolios, CML, target-volatility slider; shaded weights; risk shares, correlations, concentration; inputs with covariance and heatmap; Data with CSV downloads; Returns with growth of 1 USD, deepest fall and its recovery; Methodology with full disclosures) | `app/components/tab_*.py`, `tab_comparison.py` checkboxes and slider, `tab_risk.py` three blocks, methodology "Returns over the period" | true |
| Selection in the page address, survives a reload | `app/components/address.py`; deployed `?tab=methodology` opens the Methodology tab | true |
| "Learn more" on each control and metric | `labels.METHODOLOGY_SECTIONS`, `sidebar.py` | overstated (M1) |
| Daily adjusted closes from Yahoo through `yfinance`, simple returns, sample covariance or Ledoit-Wolf under "More options" | PLAN 6b, methodology "Data" and "Returns and inputs", `sidebar.py:411-419` | true |
| SLSQP for minimum variance, maximum Sharpe and the frontier; long-only, fully invested, under the cap | methodology "Numerical tolerances" | true |
| Saved copy of the example's prices, also the fallback when Yahoo does not answer | methodology "The ready-made example and the saved prices" (the copy covers only the example's assets; the README's "its prices" says the same) | true |
| What it accepts: USD stocks, ETFs and crypto, up to 30, at least 60 daily returns, other currencies removed with a note | methodology "Data" and "Period and minimum history" | true |
| Links to `docs/methodology.md`, `#limitations`, `#known-limitations-of-the-data`, `#disclosures` | headings exist (`methodology.md:118, 356, 366`); anchors present on GitHub | true |
| Run locally: `uv sync`, `uv run streamlit run app/Home.py` | CLAUDE.md "Commands" | matches |
| Develop: `uv sync --group dev`, `pytest`, `ruff check`, `ruff format --check` | `.github/workflows/ci.yml` (CI adds `--locked`) | matches |
| `src/optimizer/` never imports Streamlit | `grep -rn "import streamlit\|from streamlit" src/optimizer`: nothing | true |
| MIT, see LICENSE | `LICENSE`: "MIT License, Copyright (c) 2026 Luis Cruz" | true |

The owner's requirements for the README (PLAN Part 8): what the app is (first paragraph), screenshots (four), a link to the methodology (file and live tab), its limits stated plainly (section "Limits"), how to run (two sections). All present.

**The eight disclosures** (PLAN section 7) against the README's "Limits": 1 educational only, not advice, not your situation, securities named only to illustrate: present, faithful. 2 no responsibility for use: present, same words. 3 past performance: present, verbatim. 4 hypothetical, in-sample, not a forecast: present. 5 third-party data, unofficial library, errors or delays: present. 6 no fees, taxes or trading costs: present, adds "a real portfolio would have earned less", which is the direction the red lines ask to state. 7 survivorship bias: present, worded as in the methodology. 8 history stands in for the future, sensitive to the period: present, adds "above all for maximum Sharpe" (as in methodology "Sensitivity to the period"). All eight present and faithful.

## 2. README on GitHub (headless Chromium, 1400 px)

Opened `https://github.com/Jluiscb100/portfolio-optimizer/blob/wip/merge-e/README.md`.

- Images: all four loaded (`complete`, natural widths 1400, 960, 960, 780); displayed at 981, 463, 463 and 320 px. The phone image is 780 px wide shown at 320, so sharp.
- Links: live app 200; `?tab=methodology` on the deployed app opens with the selected tab "Methodology", no exception, footer present; `docs/methodology.md` 200; the three methodology anchors each found once on the rendered page (`user-content-limitations`, `user-content-known-limitations-of-the-data`, `user-content-disclosures`); the README's own `#limits` anchor present; `LICENSE` 200; uv docs 200. (Three GitHub requests in my link pass got 429 from rate limiting; the same pages loaded in the browser and the anchors were found, so they resolve.)
- Layout at desktop width: title, one-paragraph description, live link, disclaimer line, the large Comparison shot, Risk and Returns side by side, the phone shot, then the text sections and code blocks. Reads well; only L3.

The four `readme-*.png` images, looked at one by one:
- `readme-desktop-comparison.png`: the example on Comparison with the answer, the table (highlights on the strongest values) and the frontier with five method points. Matches its alt text. No Cloud badge, no browser chrome.
- `readme-desktop-risk.png`: Risk tab, concentration table, risk-contribution dots, correlation heatmap. Matches its alt text ("how much of each portfolio's risk comes from each asset").
- `readme-desktop-returns.png`: Returns tab, growth of 1 USD for five methods and the "Over the whole period" table. Matches.
- `readme-phone.png`: the header, the answer and the table on a phone width (table scrolled to its first two methods, as on a real phone). Matches.
- All sharp, method colors consistent, no Streamlit Cloud badge, no personal or private data (public tickers, dates, the saved T-bill rate only).

## 3. Copy rules

README: no non-ASCII character at all (so no em or en dash, no emoji); plain, warm, neutral voice; no recommendation or instruction on what to buy, and the "one-line test" of the red lines passes; limits stated with their direction (costs make real returns lower; survivorship flatters the past). No invented facts beyond M1 and L1. No word repeated in neighbouring sentences enough to matter. The added `docs/STATUS.md` lines have no em dash and nothing private.

## 4. Release hygiene, whole tracked tree at `b8db918`

- `git ls-files context`: empty. `.gitignore:10: context/`.
- `git grep` over every tracked file (except `uv.lock`) for drive and home paths (`C:\Users`, `C:/Users`, `/Users/`, `/home/`, `AppData`, `Desktop`): no path (hits are the words "desktop" and "Users" in prose only).
- Email addresses: none.
- Secrets: no key, token, password, `ghp_`, `sk-`, `AKIA`; the only "secret" hit is `.streamlit/secrets.toml` in `.gitignore`.
- Private names and plans (former employers, course providers, personal plans, pricing or paid tiers): none. Remaining mentions already accepted earlier: the owner's own "Prelegal project" in `CLAUDE.md:62` and the `context/` file names in `docs/PLAN.md:3` (owner's call, `docs/reviews/part-2-scaffolding.md`).
- Images: all 34 tracked PNGs are in `docs/screenshots/`, lowercase kebab-case names that say what they show; chunk scan of every PNG at the commit finds no `tEXt`, `iTXt`, `zTXt`, `eXIf` or `tIME` chunk. L2 on the `look-*` files.

## 5. Hard lines, static

- No Streamlit import under `src/optimizer/` (grep above).
- Footer (`app/components/page.py:229-246`, `labels.FOOTER_DISCLAIMER`): educational and not advice, no responsibility, hypothetical and past data, past performance, fees and taxes and trading costs, survivorship bias, model assumptions with a link to the methodology, Yahoo via yfinance unofficial with errors or delays. All eight in short form; seen on the local copy at 1400 and 390 px and on the deployed app.
- Full text: `docs/methodology.md` "Disclosures" is the eight items of PLAN section 7 word for word; the Methodology tab reads that file.
- `LICENSE`: MIT, present.
- Palette: no style change in this branch.

## 6. Lint and the app

- `uv run ruff check`: All checks passed!
- `uv run ruff format --check`: 70 files already formatted.
- Fresh copy on port 8763 (`uv run streamlit run app/Home.py --server.port 8763 --server.headless true`): health "ok"; loaded at 1400 and 390 px, Comparison tab selected, header band, fonts, method colors, table highlights and footer as in the README shot, no exception element. Process stopped by port afterwards; no other process touched. This branch changes no code, so the look is the one merge D's browser review verified.

## 7. Definition of done (PLAN)

| Item | Status |
|---|---|
| Public URL works from a clean browser, including when Yahoo is down (snapshot) | after the merge: deployed clean-browser check and the Yahoo-down fallback on the Cloud |
| CI green; tests offline | `main` green; CI on `b8db918` in progress at review time (L4); full suite run by the orchestrator on the final commit |
| Calculation package has no Streamlit import | met |
| Disclosures visible; no employer data; `context/` not published | met (footer, Methodology, README; hygiene section 4) |
| Owner approved the look; `STATUS.md` updated; URL and screenshots handed to the site project | owner's look approval pending (the `look-*` images); STATUS updated; hand-off to the site project after the merge |

Part 8 checklist: README with screenshots and how to run, met (after M1); final deploy and clean-browser check, after the merge; `context/` not in git, confirmed here.
