# Status · Portfolio Optimizer

One section per agent; append only to your own. Newest entry first. Format: `- [YYYY-MM-DD] <status>: <detail>`.
How to append: read the file, insert, write it back. Never use a string-replacement substitution on this file.

---

## Orchestrator

- [2026-11-29] Part 2 built and reviewed locally, waiting on the owner: scaffolding by devops, change review PASS on everything checkable locally (`docs/reviews/part-2-scaffolding.md`), findings F4 to F7 fixed by devops and rechecked (`ruff check` All checks passed!; `ruff format --check` 12 files already formatted; `pytest` 3 passed). F2 fixed: status line in `CLAUDE.md` and the Part 1 and Part 2 boxes in `docs/PLAN.md` updated. Nothing is committed or pushed. Part 2 closes when the owner pushes, CI is green and the placeholder app is live. Open for the owner: F1, F3, F6 (see Pending owner input). F8 goes to the app-builder in Part 6.
- [2026-11-29] Part 1 approved by the owner (gate passed). Instruction: aim for the minimum cut in `docs/PLAN.md` section 9 first.
- [2026-11-28] Part 1 in review: CLAUDE.md, docs/PLAN.md and docs/CONTRACTS.md drafted from the owner's decisions, the comparables research and his reference notebook.

## Decisions log

Changes the orchestrator or agents made to the framework (new agents, reassignments, reordering), with the reason.

- [2026-11-29] Part 2 models: mid-tier model for the devops build (the plan and contracts already specify it); strongest model for the change review, because it includes the hygiene check before the first public push.
- [2026-11-29] Part 2: the orchestrator held back the first commit. Reason: the review found that the git author email is a personal address (F3), and a pushed commit cannot be changed without rewriting history. The owner decides the author email and makes or approves the first commit.
- [2026-11-29] Part 2: `optimizer` is imported in the app through a `sys.path` insert of `src/` in `app/Home.py` (devops), so the deploy does not depend on how Streamlit Community Cloud installs the project. Covered by the smoke test.
- [2026-11-29] Part 2: `docs/` and `context/` are excluded from ruff (devops), because ruff formats Markdown code blocks and wanted to rewrite `docs/CONTRACTS.md`. Reviewer judged it acceptable.
- [2026-11-29] Owner decisions before Part 2: exact start and end dates in v1; new Inputs and Data tabs (CSV download); historical VaR and CVaR in Risk if time; full disclosures (PLAN section 7); simple returns and sample covariance; assets without full history are removed with a notice; Excel and PDF audit report, beta and CAPM moved to v2.

## Pending owner input

- Repo name on GitHub and Streamlit Community Cloud account (owner logs in).
- Git author email for the first commit: the configured one is a personal address; a GitHub noreply address is the alternative (review F3).
- Dependency file on Streamlit Community Cloud: its documentation says `uv.lock` is read before `requirements.txt` when both exist (review F1). Proposal: keep both, read the first build log, adjust if needed.
- Wording in files that become public (review F6): the mention of another project of the owner in `CLAUDE.md`, and the names of `context/` files and "the comparables research" in `docs/PLAN.md` and this file. Keep or reword.
- Default preset tickers (proposal by the quant, owner confirms).
- Live app URL for `README.md` (currently `#placeholder`), after the first deploy.

## data-engineer

## quant

## app-builder

## devops

- [2026-11-29] Part 2 review fixes F4 to F7 done (not committed). F4: smoke test hides the editable install (drops `src` from `sys.path`, unloads `optimizer`) and asserts the version caption; verified it fails with `ModuleNotFoundError` when the `sys.path.insert` in `app/Home.py` is removed, and passes with it restored. F5: streamlit guard now parses imports with `ast`. F6: `.gitignore` comment reworded. F7: live URL added to Pending owner input. Evidence: `ruff check` All checks passed!; `ruff format --check` 12 files already formatted; `pytest` 3 passed.

- [2026-11-29] Part 2 scaffolding done locally, not committed or pushed; GitHub repo and Streamlit deploy are owner steps. Tools: uv 0.12.5, Python 3.12.14 (uv managed, pinned in `.python-version`). Evidence:
  - `uv sync`: Resolved 67 packages; Checked 67 packages (after lock). Pins: numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, scikit-learn 1.9.1, yfinance 1.8.0, streamlit 1.67.0, plotly 7.2.0; dev: pytest 9.2.0, ruff 0.17.6, PyPortfolioOpt 1.6.0.
  - `uv run ruff check`: All checks passed!
  - `uv run ruff format --check`: 12 files already formatted
  - `uv run pytest`: 3 passed (package import, no streamlit under src/optimizer, AppTest smoke of app/Home.py)
  - App start: `streamlit run app/Home.py --server.headless true --server.port 8765`; `/_stcore/health` returned `ok`, `/` returned HTTP 200; process stopped, health no longer answers.
  - Decision: `optimizer` is imported on Streamlit Cloud through a `sys.path` insert of `src/` in `app/Home.py` (works with any installer); `requirements.txt` lists runtime deps only. `docs/` and `context/` excluded from ruff because ruff 0.17 formats Markdown code blocks and wanted to rewrite `docs/CONTRACTS.md`.
  - Not verified: CI on GitHub and the public URL (need the repo and the deploy).

## reviewer

- [2026-11-29] Part 2 change review: PASS on what can be checked locally; Part 2 stays open until CI is green and the public URL is live. Report: `docs/reviews/part-2-scaffolding.md`. Ran myself: `uv sync --locked`, ruff check and format check, pytest (3 passed), headless app start and stop with `/_stcore/health`, `git check-ignore` on `context/`, `git add --dry-run -A` (27 files, none under `context/`), hygiene scan of every file to be committed. Settle before the first push or deploy: F1 Streamlit Community Cloud reads `uv.lock` before `requirements.txt` (devops); F2 stale "Part 1 in review, nothing built" status line and no logged Part 1 approval (orchestrator); F3 personal email in the git author field (owner decides). Low: F4 to F8 in the report.
