# Portfolio Optimizer · Luis Cruz, CFA

## Where the project is

Read this first. Everything below it is detail.

**Status (6 Dec 2026): v1 is live on `main` (merge G, deployed check passed 4 Dec). Merge H, the corrections from the third user and design review (`docs/PLAN.md` Part 11), is on `main` (`7a09c9b`) and passed the deployed check (4 Dec). Merge I (5 Dec, the owner's decision: the max weight per asset starts at 100%, with the wording that goes with it) is on `main` (`9a19568`) and passed the deployed check (5 Dec). Merge J (5 Dec, from the fourth review: a double click on Period keeps the option pressed, and an asset with no prices gets one retry and is then removed) is on `main` (`56b52d1`) and passed the deployed check (6 Dec). Merge K (6 Dec, the owner's last change for v1: tables in Inter with tabular figures) is on `main` (`07fc87b`) and passed the deployed check (6 Dec). Merge L (6 Dec, from the fifth review: a scroll hint on the Data statistics and Inputs covariance tables, and no Maximum Sharpe note when a cap of 1/N leaves one portfolio) is on `main` (`915611a`) and passed the deployed check (6 Dec). Merge M (7 Dec, owner decision: the saved data ends on the last trading day of a month and is refreshed on the 5th; the December refresh, data to 30 Nov 2026) is on `main` (`0260520`) and passed the deployed check (7 Dec).** The app is live at https://luiscruz-portfolio-optimizer.streamlit.app/ with the control panel, the one-sentence answer, the method selector, the comparison table, and seven tabs: Comparison, Weights, Risk, Inputs, Data, Returns and Methodology. The selection lives in the page address, so it can be shared by link. Every part passed review (`docs/reviews/`). To resume, read "Resume here" at the top of `docs/STATUS.md`. Next: the owner's real-phone checks, a mouse double click on Period in Safari and Firefox, his GitHub rename (one line, `GITHUB_USER` in `app/labels.py`) and a deployed check, then the handover to the site project. The plan is `docs/PLAN.md`. Goal: the complete app, done well, as soon as reasonably possible, with no temporary pieces that get redone later.

## What this is

A free, educational web app where anyone picks a set of stocks and compares five ways to build a portfolio: equal weight, minimum variance, maximum Sharpe, risk parity and inverse volatility. It is the featured project on the owner's professional site, which links to it (the site and this app live apart).

Two kinds of users, one screen:
- Someone who knows finance and wants to tweak everything.
- Someone who does not, who starts from a ready-made example and reads plain-language explanations.

## How to work: a framework, not a straitjacket

These documents are a guide. The orchestrator and the agents may adjust when the context calls for it: create a new agent for something not foreseen, merge agents, reassign files, split or reorder a part, swap a minor tool. Every such decision is logged in `docs/STATUS.md` (what changed and why). Changes of scope (adding or removing features, moving things between v1 and v2) are proposed to the owner. The reviewer validates everything, including the orchestrator's own decisions.

**Hard lines (only the owner can change them):**
1. Calculation is separate from the screen: `src/optimizer/` never imports Streamlit. The same package must serve a future FastAPI backend (v2).
2. Numbers are always computed by code, never typed or estimated by a model. The one-sentence answer is built from templates filled with computed values.
3. Data: Yahoo Finance via `yfinance` only. No other paid or licensed data sources. No data from any employer.
4. `context/` stays in `.gitignore` and is never published or quoted. The reviewer checks this before every push.
5. No secrets in the repo.
6. The owner's visual identity (`context/brand-identity.md`); no new colors.
7. The owner's sign-off gates (Part 1 and Part 6).
8. The disclosures in `docs/PLAN.md` section 7 are visible in the app (short form in the footer, full text in Methodology): educational only, no liability for use, past performance does not guarantee future results, and the rest.
9. Git belongs to the orchestrator. Agents never run a git command that changes the working tree, the index, the history or the configuration: for example `add`, `commit`, `checkout`, `switch`, `restore`, `reset`, `stash`, `clean`, `rm`, `mv`, `apply`, `merge`, `rebase`, `pull`, `push`, `branch` or `tag`, and nothing through `gh` either. If a file needs restoring or undoing, by any means, the agent stops and tells the orchestrator. Any command that only reads is fine (`status`, `diff`, `log`, `show`, `ls-files`, `check-ignore` and the like); the reviewer needs it for the `context/` check.
10. Commits and pushes. The orchestrator decides when to commit and push. Conditions every time: the `context/` check passes (nothing under `context/` tracked or staged) and no private paths or emails are in the files; nothing destructive without the owner's approval (no force push, no history rewrite, no deleting branches or runs). Work that has not passed review goes to a separate branch, never to `main`. `main` only receives reviewed work with lint and tests green, because it deploys to the public app; after each merge to `main` the app is rebooted on Streamlit Community Cloud (its file watcher is off). On a work branch, checkpoints are saved every 30 to 45 minutes or when an agent finishes a step, and red tests are fine there.

## The agent team (starting point; the orchestrator may adapt it)

The main session is the **orchestrator**: it assigns each part, runs the reviewer after every part, routes findings back, and asks the owner at the gates.

| Agent | Owns | File |
|---|---|---|
| data-engineer | price download, cache, snapshot, data quality | `.claude/agents/data-engineer.md` |
| quant | estimators, methods, constraints, metrics, frontier, narrative, and their tests | `.claude/agents/quant.md` |
| app-builder | the Streamlit app, charts, theme, copy on screen | `.claude/agents/app-builder.md` |
| devops | project setup, dependencies, CI, deploy to Streamlit Community Cloud, README | `.claude/agents/devops.md` |
| reviewer | independent review; reports, never fixes | `.claude/agents/reviewer.md` |

**Git belongs to the orchestrator** (hard lines 9 and 10): agents use read-only git only, and each agent file repeats the rule.

**The loop for each part:** assign, build, log evidence in `docs/STATUS.md`, reviewer checks against the part's success criteria and writes `docs/reviews/part-N-*.md`, findings go back to the owner of the file, repeat until PASS.

**Model per task (dynamic).** The orchestrator chooses the model for each task it assigns, not per agent: the strongest available for deciding, planning, judging, deep reviews and ambiguous or high-risk work (the math, confidentiality); a mid-tier model for building what the plan and contracts already specify; the lightest for mechanical tasks (renaming, moving, searching, running commands). Log the choice in `docs/STATUS.md` when it is not the obvious one. Usage limits are real; spend the strongest model where judgment matters.

**Working rules for sessions, tasks and limits (owner, 2 Dec 2026).**
1. One orchestrator session per part or merge, resumed from "Resume here" in `docs/STATUS.md`, instead of one ever-growing session. When a part merges, close the session after updating "Resume here".
2. Split work into small tasks, each ending in a checkpoint, so each task runs on the model it needs and a usage cut loses at most one small task.
3. Run tasks in parallel when they touch different files and none needs another's result; one after another when they depend on each other or edit the same files. No fixed cap on agents: show the waves in the plan.
4. Near the usage limit, finish what is running before starting anything new. If a task is cut, resume it on the same model.
5. Bounded reviews: the change review looks only at what changed; the browser pass runs once, on the final version; screenshots only where there is a visual judgment.

**Working without stopping (owner, 2 Dec 2026).** The orchestrator goes through the approved order without waiting for the owner. When something needs his decision, it takes the most conservative option, logs it in `docs/STATUS.md` as "pending owner decision" and continues. It stops only for a hard line or an owner sign-off gate. At a natural stopping point (the end of a part, or before a merge to `main`) it sends one report: what was done; "Decisions for you", numbered, each with a recommendation; the on-screen wording to review; the list of things to check by hand.

**Two review levels.** A *change review* for small fixes: only the changed files and what they affect, plus lint, tests and the app starting; heavy checks once and only if relevant. A *full review* when closing a part, before release, or when the orchestrator judges it necessary. Any review of a change that touches what the screen shows includes a fixed step: start a fresh copy of the app and look at it in the browser, because the automated tests cannot see styling. If the reviewer has no browser, the orchestrator does this step before anything goes to `main`.

No backend and no database in v1: the app stores nothing per user. Accounts and saved portfolios are v2 (FastAPI plus Next.js, like the owner's Prelegal project).

## Documentation map

| File | What it is | When to read it |
|---|---|---|
| `docs/PLAN.md` | Spec (what), delivery plan by parts (how), state matrix, minimum cut | Always, first |
| `docs/CONTRACTS.md` | Package layout, the `Optimizer` interface, data and result shapes, color map | Before changing any interface |
| `docs/STATUS.md` | Log per agent, decisions log, pending owner input | To resume work |
| `docs/methodology.md` | Formulas and assumptions shown in the app (written in Part 5) | Before touching any method |
| `context/` | Local only. Owner's notes, comparables, reference notebook, brand and voice | Before design, copy or scope decisions |

## Technical decisions

- Python 3.12, managed with `uv`. Streamlit Community Cloud installs from `uv.lock` (runtime dependencies only; the dev tools are an opt-in group). `requirements.txt` is exported as a plain runtime list for other hosts.
- Core: numpy, pandas, scipy (SLSQP). Ledoit-Wolf from scikit-learn. No optimization library at runtime; PyPortfolioOpt only as a dev dependency for cross-check tests (it has no risk parity).
- Data: `yfinance`, cached with `st.cache_data` in the app, plus a versioned CSV snapshot in `data/snapshots/` as fallback when Yahoo fails.
- UI: Streamlit, single page with a sidebar control panel and tabs. Charts in Plotly with a theme built from the brand palette.
- Tests: pytest, offline with the fixture CSV and fixed seeds. Lint: ruff.
- License: MIT.

## Design system

Summary of `context/brand-identity.md` (full rules there; it wins if they disagree). Light mode. Violet `#820AD1` brand and actions, blue `#3A8DF2` fill and `#1F6FD4` text, aqua `#0BA376` data and `#08805D` text, ink `#1A1A24`, secondary `#6B6878`, background `#FBFAFC`, surface `#FFFFFF`, lines `#E4E1EC` / `#F0EEF5`, alert `#B45309` on `#FDF3E7`. One colour outside that palette, added by the owner for the charts: amber `#BE8610` for the inverse volatility method. Fonts: Space Grotesk for titles, headings and key figures; Inter for body text, tables (their headers and figures included) and long text, with tabular figures. Each method has one fixed color across every chart (`docs/CONTRACTS.md`). Modern and visual: rounded cards, clean axes, hover details. Never a default-looking chart or a static form. **Body paragraphs are justified** (the owner's preference: it reads as more orderly), with hyphenation on (`hyphens: auto`, page language declared) to avoid gaps; headings and short labels align left, center or right as the layout needs. **Exception: text in cards and other narrow columns (roughly under 45 characters per line) aligns left,** because justification leaves wide gaps there. **On phone widths (below about 640 px) everything aligns left,** footer and method notes included; body paragraphs are justified on desktop widths only. In Streamlit, apply it through the app's CSS for markdown paragraphs.

## Coding standards

1. Simplicity first: the most basic solution that solves the problem. No over-engineering, no unnecessary defensive code.
2. Functions and objects: a clear entity becomes a class (e.g., each optimization method), each in its own file. Easy to read beats clever.
3. Let errors surface; handle exceptions only where needed (the data layer is the main place).
4. Root cause before any fix; prove it with evidence.
5. Concise. Minimal README. No emojis. No em dashes in on-screen copy.

## Placeholders: never block on missing information

If something is missing (copy, a link, an image), use a marked placeholder (lorem ipsum, `#placeholder`), log it under "Pending owner input" in `docs/STATUS.md`, and keep going. Never invent facts.

## Content rules

- On-screen copy in English, warm, plain and natural, following `context/voice-en.md` and `context/style.md`. Explanations for non-experts in one or two sentences, behind a "?" help icon.
- Never cross `context/red-lines.md`.

## Commands

```
uv sync --group dev                                      # install with dev tools (plain `uv sync` = runtime only, as on the Cloud)
uv run streamlit run app/Home.py                         # run the app
uv run streamlit run app/Home.py --server.fileWatcherType auto   # run it for development: reload on file changes (off by default in the config)
uv run pytest                                            # tests
uv run ruff check                                        # lint
uv run ruff format                                       # format (CI uses --check)
uv export --no-dev --no-emit-project --no-hashes -o requirements.txt   # after changing dependencies
uv run python scripts/refresh_snapshot.py                # refresh the saved prices and names of the example (writes only those two files)
uv run python scripts/refresh_risk_free.py               # refresh the saved T-bill rate (writes only that file)
# Both refresh scripts are run by hand on the 5th of each month, or the next day the owner is available (v1); the example and
# the rate slider use the saved files. Both stop at the last trading day of the previous month, whatever the day or time they run.
# After a refresh: run the tests, update the pinned example figures in tests/test_example_figures.py (the only tests that
# depend on the saved data), run the tests again, then commit the three data files and that test file together.
```

## Public repo hygiene

Check this **before the first push**: rewriting history later is costly. This repo is public. Planning docs and agent files are part of the showcase, so keep them clean: no private paths, no personal notes, no commercial or pricing plans, no third-party names beyond public tools. Anything private lives in `context/`.
Images: one folder per type (for example `docs/screenshots/`, `app/assets/`), lowercase kebab-case names that say what the image is, and no metadata in any image.

## Working with the owner

- Close each part with a short report and a numbered "Decisions for you" list; flag anything you did beyond the owner's words for his yes.
- Destructive operations (deleting runs, rewriting git history, deleting files) are approved or run by the owner.
- Tests an agent cannot do (a real phone, opening the deployed URL from a clean browser) go into a hand-check list for the owner.
- Heavy installs (browsers, large toolchains) need an explicit go-ahead.
- If a task is interrupted by usage limits, resume it on the same model.
- **When pausing,** update the status line at the top of this file and write a "Resume here" section at the top of `docs/STATUS.md`: state, whose turn it is, next steps in order, known items, and how to restart.
