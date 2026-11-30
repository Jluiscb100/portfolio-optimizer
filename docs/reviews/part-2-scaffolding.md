# Review · Part 2 (Scaffolding) · change review · 2026-11-29

Scope: the uncommitted scaffolding created by devops, checked before the first commit. File name follows the orchestrator's request (`part-2-scaffolding.md`) instead of the `part-N-YYYY-MM-DD.md` pattern in the reviewer definition.

## Verdict

**PASS for everything that can be checked locally**, with three items to settle before the first push or the deploy (F1, F2, F3). Part 2 itself stays open: CI green and the public URL are its success criteria and cannot be checked until the repo exists.

## Findings, by severity

### Medium

**F1 · Streamlit Community Cloud will read `uv.lock`, not `requirements.txt`.** Owner: devops.
- Where: `uv.lock` and `requirements.txt` both at the repo root; `CLAUDE.md` Technical decisions ("`requirements.txt` exported for Streamlit Community Cloud"); devops entry in `docs/STATUS.md`.
- Evidence: the Community Cloud dependency page (docs.streamlit.io, "App dependencies", read today) gives the precedence `uv.lock`, `Pipfile`, `environment.yml`, `requirements.txt`, `pyproject.toml`, says the first one found is used, and warns to use only one dependency file. It does not say whether dev dependencies or the project itself are installed from `uv.lock`.
- Why it matters: the "runtime deps only" guarantee of `requirements.txt` does not apply to the deploy as the repo stands. The outcome is unknown until the deploy: it may work, install the dev group too (PyPortfolioOpt and its solver stack), or fail. This is the first thing to look at in the Cloud build log.
- Reproduce: read the precedence list on the page above; `ls uv.lock requirements.txt`.

**F2 · The status line that would be published is stale, and no Part 1 approval is logged.** Owner: orchestrator.
- Where: `CLAUDE.md:7` ("Part 1 (Plan) is in review. Nothing is built yet."), `docs/STATUS.md:10` (same), `docs/PLAN.md:134` (Part 1 box unchecked).
- Why it matters: Part 1 is an owner gate (hard line 7). Part 2 was built with no logged explicit approval, and the first public commit would state that nothing is built. Either the approval exists and is not logged, or the gate was skipped; I cannot tell which from the files.

**F3 · The first commit would publish a personal email address in the commit metadata.** Owner: the repo owner (decision), devops (setup).
- Evidence: `git config user.email` is a personal webmail address (not quoted here). No file contains an email address; this is about the author field of every commit.
- Why it matters: public and permanent once pushed; changing it later means rewriting history. If that is intended, no action. Otherwise set a GitHub noreply address before the first commit.

### Low

**F4 · The tests do not prove the import path used on Streamlit Cloud.** Owner: devops (wrote `tests/test_app_smoke.py`; note `app/**` and `tests/test_app.py` belong to app-builder from Part 6).
- Evidence: `uv sync` installs the project as editable (`.venv/Lib/site-packages/_editable_impl_optimizer.pth` points at `src`), so `import optimizer` in `app/Home.py:9` succeeds in the tests and in CI even if line 7 were deleted.
- I checked the real mechanism separately: with the `src` entry removed from `sys.path`, `import optimizer` fails; running `app/Home.py` through AppTest in that same process then succeeds with no exception and loads `src/optimizer/__init__.py`. So the `sys.path` insert is sound; it is just not covered by the suite.
- `tests/test_app_smoke.py:11` asserts only the title. It does not assert the "Package version 0.1.0" caption, which is the only visible evidence that the package was imported.

**F5 · `test_core_never_imports_streamlit` is a substring search, not an import check.** Owner: devops now, quant once methods land. `tests/test_package.py:12-14`.
- It passes today only because `src/optimizer/__init__.py:1` spells "Streamlit" with a capital S; a lowercase mention in any comment or docstring fails the test with no import present. It also cannot see an indirect import. Fine as a tripwire for an empty package, weak as the guard for hard line 1.

**F6 · Wording in files that will be public.** No hit is a confidentiality breach; each is a judgment call.
- `.gitignore:9`: comment refers to a "private vault". A personal note; I would reword it. Owner: devops.
- `CLAUDE.md:49`: names another project of the owner. Not a third party; owner's call.
- `docs/PLAN.md:3` and `docs/STATUS.md:10`: name files under `context/` (product notes, comparables, a university project) and "the comparables research". File names only, no content. Shows that a competitor benchmark exists. Owner's call. Owner of the files: orchestrator.
- `CLAUDE.md:1` and `LICENSE:3`: the owner's name (with the designation after his personal name). Intended.

**F7 · `README.md:5` placeholder is not logged.** Owner: devops. "Live app: #placeholder" is correct per the placeholder rule, but "Pending owner input" in `docs/STATUS.md` has no line for the live URL.

**F8 · `app/Home.py:7` inserts `src` into `sys.path` on every rerun.** Streamlit re-executes the script on each interaction, so the list grows by one duplicate entry each time. Harmless now; cheap to guard later. Owner: app-builder.

### Notes (no action required now)

- **CI action versions.** `actions/checkout@v4` and `astral-sh/setup-uv@v5` both exist (tags verified with `git ls-remote`). Newer majors exist (checkout v6, setup-uv v7). `setup-uv` is not given a uv version, so CI uses the latest uv, while the lock was made with 0.12.5. No Python setup step is needed: `uv sync` downloads 3.12 from `.python-version`. `on: push` plus `pull_request` runs twice on pull request branches.
- **Ruff exclusion of `docs` and `context`: acceptable.** I confirmed the stated reason: `uv run ruff format --check --diff docs/CONTRACTS.md` wants to collapse the aligned comments in the shapes block. `context` is already skipped through `.gitignore`, so that entry is redundant but harmless. Ruff still formats the Python blocks in `README.md`, `CLAUDE.md` and `.claude/agents/*.md` (the "12 files" are 5 Python and 7 Markdown). Consequence to keep in mind: code blocks in `docs/methodology.md` and in reviews are not checked.
- **Theme.** `.streamlit/config.toml` uses four colors, all from the palette (`#820AD1`, `#FBFAFC`, `#F0EEF5`, `#1A1A24`). No new colors. Fonts are not set yet (Part 6).
- **Disclosures.** The placeholder page shows no numbers or securities and has no disclaimer line. Hard line 8 applies in full from Part 6 to 8; a one-line educational notice on the placeholder would cost nothing once it is public. `README.md:3` carries one.
- **Python on the Cloud.** `requires-python` is `>=3.12,<3.13`; the owner must pick 3.12 in the deploy dialog.
- **Branch.** The local branch is `master`; decide the default branch name before the first push.
- **Packaging.** `streamlit`, `plotly` and `yfinance` are dependencies of the `optimizer` distribution itself. No effect in v1; worth splitting when the FastAPI backend arrives.

## What I verified by running it

| Check | Result |
|---|---|
| `uv sync --locked` (uv 0.12.5) | Resolved 67 packages, checked 67, exit 0 |
| `uv lock --check` | Lock is current |
| `uv run ruff check` | All checks passed |
| `uv run ruff format --check` | 12 files already formatted |
| `uv run pytest -v` | 3 passed (Python 3.12.14) |
| App start, headless, port 8791 | `/_stcore/health` returned `ok`, `/` returned 200 |
| App stop | Process tree killed; nothing listening on 8791; health no longer answers; no Streamlit process left |
| `requirements.txt` vs a fresh `uv export --no-dev --no-emit-project --no-hashes` | Identical except the output path in the header comment; no pytest, ruff or PyPortfolioOpt |
| `grep streamlit src/` | Only the docstring in `src/optimizer/__init__.py:1`; no import |
| `git check-ignore -v context context/*` | All 11 files under `context/` ignored by `.gitignore:10` |
| `git add --dry-run -A` | 27 files, none under `context/`, `.venv/` or caches (list below); the index was not changed |
| Hygiene scan of the 27 files | No Windows or home paths, no email addresses, no URLs outside `uv.lock` (pypi.org and files.pythonhosted.org only), no keys or tokens, no em or en dashes, no emojis (non-ASCII is math symbols, box drawing and the middle dot), none of the names listed in the private red lines |
| Verbatim overlap with `context/*.md` | 0 lines of 50 or more characters from any context file appear in the publishable files |
| Import path without the installed package | Works (see F4) |
| CI action tags | Exist (see Notes) |

Layout against `docs/CONTRACTS.md`: `src/optimizer/`, `src/optimizer/methods/`, `app/Home.py`, `app/components/`, `app/charts/`, `data/snapshots/`, `scripts/`, `tests/`, `.streamlit/config.toml`, `.github/workflows/ci.yml`, `pyproject.toml`, `uv.lock`, `requirements.txt`, `LICENSE`, `README.md` are present. Module files and `tests/resources/` belong to later parts. The Commands section of `CLAUDE.md` (lines 91 to 100) matches what I ran.

## Read but not run

- `.github/workflows/ci.yml`: same four commands as local; plausible on a clean runner; not executed.
- Streamlit Community Cloud behavior with `uv.lock` (F1): from the documentation only.

## Not verifiable until the push

- CI green on GitHub.
- Placeholder app live at its public URL, and which dependency file the Cloud build actually uses.
- GitHub repo created.

## Part 2 checklist

| Item | State |
|---|---|
| `uv` project, layout, ruff, pytest | Met locally |
| Minimal Streamlit app that imports the package and shows a placeholder | Met locally |
| Theme with the brand palette | Met |
| CI: ruff and pytest on push | Written; not run |
| GitHub repo, deploy on Streamlit Community Cloud | Open (owner step) |
| Commands section of `CLAUDE.md` | Met |

## Files a first commit would contain

From `git add --dry-run -A`, plus this review:

```
.claude/agents/app-builder.md
.claude/agents/data-engineer.md
.claude/agents/devops.md
.claude/agents/quant.md
.claude/agents/reviewer.md
.github/workflows/ci.yml
.gitignore
.python-version
.streamlit/config.toml
CLAUDE.md
LICENSE
README.md
app/Home.py
app/charts/.gitkeep
app/components/.gitkeep
data/snapshots/.gitkeep
docs/CONTRACTS.md
docs/PLAN.md
docs/STATUS.md
docs/reviews/part-2-scaffolding.md
pyproject.toml
requirements.txt
scripts/.gitkeep
src/optimizer/__init__.py
src/optimizer/methods/__init__.py
tests/test_app_smoke.py
tests/test_package.py
uv.lock
```

---

# Change review · dev tools off the deployed app · 2026-11-29

Scope: the uncommitted devops change: `pyproject.toml` (`[tool.uv] default-groups = []`), `.github/workflows/ci.yml` (`uv sync --locked --group dev`, `actions/checkout@v6`, `astral-sh/setup-uv@v7`), the Commands section of `CLAUDE.md`, `README.md`. `requirements.txt` and `uv.lock` have no diff against the last commit. Taken as given from the orchestrator, who read the first Cloud build log: the Cloud installs from `uv.lock` with a plain uv sync, and that install included the project plus pytest, ruff and PyPortfolioOpt. That settles F1 of the review above: the dev group was installed.

## Verdict

**PASS. Safe to commit and push.** One stale sentence to correct (D1).

## Verified by running

All in a fresh copy of the project outside the repo (tracked and untracked files, no `.venv`, no `context/`), with its own new environment.

| Check | Result |
|---|---|
| `uv lock --check` | `Resolved 67 packages`, no change needed: the lock is current with the edited `pyproject.toml` |
| `uv.lock` versus the repo and the last commit | Byte-identical to the repo file; `git status` shows no change to `uv.lock` or `requirements.txt` |
| Plain `uv sync --locked` | 53 packages. `streamlit 1.67.0`, `yfinance 1.8.0` and `optimizer 0.1.0` (the project) present. `import pytest` fails with `ModuleNotFoundError`; no `pytest` or `ruff` executable; PyPortfolioOpt absent |
| `import streamlit, optimizer` in that environment | Works |
| `uv run pytest` after the plain sync | `Failed to spawn: pytest ... program not found`. Expected; the README puts `uv sync --group dev` first under Develop |
| `uv sync --locked --group dev`, then the documented commands | `ruff check`: All checks passed. `ruff format --check`: 15 files already formatted. `pytest`: 25 passed |
| Dev tools survive `uv run` | `pytest.exe` and `ruff.exe` still present after three `uv run` calls, so the CI steps after the sync keep their tools |
| App from clean | `uv run streamlit run app/Home.py --server.headless true`: `/_stcore/health` returned `ok`, `/` returned 200; process stopped afterwards |
| `requirements.txt` | A fresh `uv export --no-dev --no-emit-project --no-hashes` differs only in the comment line that records the output path |
| CI action tags | `git ls-remote --tags`: `actions/checkout` has `v6`, `astral-sh/setup-uv` has `v7` |

README "Run locally" (`uv sync`, then `uv run streamlit run app/Home.py`) and "Develop" (`uv sync --group dev`, then pytest and ruff) are correct as written, and so is the Commands section of `CLAUDE.md`.

## Findings

### Low

**D1 · `CLAUDE.md:63` still says `requirements.txt` is "exported for Streamlit Community Cloud".** Owner: orchestrator (the file), devops (the content).
- The Cloud reads `uv.lock`, so `requirements.txt` is not what the deploy uses, and two dependency files remain where the Cloud documentation advises one. Either reword the line (the file is a fallback for other hosts) or drop the file and the export command at `CLAUDE.md:99`. Not urgent; the two files agree today.

**D2 · The live URL in `README.md:5` contains the owner's name.** Owner: the repo owner, for information.
- It is his own public app and probably intended. Noted only because the hygiene rule asks for a conscious choice before the push. I did not open the URL.

**D3 · A later plain `uv sync` on a developer machine removes the dev tools.** Owner: devops, for information.
- That is the design, and the `CLAUDE.md` comment says so. `uv run pytest` then fails with "program not found" rather than a hint. No change requested.

## Unverifiable until the push

- That the Cloud's uv version honors `default-groups = []` and the build log no longer lists pytest, ruff and PyPortfolioOpt. Read the next build log.
- That CI passes on GitHub: the tags exist and the same commands pass locally on Windows, but the run is on `ubuntu-latest`.
- That the live URL in the README answers after the redeploy.
