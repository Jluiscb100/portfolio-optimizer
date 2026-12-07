# Contracts · Portfolio Optimizer

Change only with a logged reason (orchestrator) or the owner's approval (anything listed as a hard line in `CLAUDE.md`).

## Package layout

```
portfolio-optimizer/
├─ src/optimizer/            calculation package; never imports streamlit
│  ├─ data.py                download, clean, snapshot fallback; returns PriceData
│  ├─ estimators.py          Inputs, expected returns, covariance (sample, Ledoit-Wolf), per-asset statistics
│  ├─ constraints.py         bounds, cap feasibility check (CapCheck)
│  ├─ methods/
│  │  ├─ __init__.py         METHODS: the five methods in their fixed order
│  │  ├─ base.py             Optimizer (abstract), OptimizationError
│  │  ├─ solver.py           shared SLSQP call for minimum variance and maximum Sharpe (a helper, not a method)
│  │  ├─ equal_weight.py
│  │  ├─ min_variance.py
│  │  ├─ max_sharpe.py
│  │  ├─ risk_parity.py
│  │  └─ inverse_volatility.py
│  ├─ metrics.py             PortfolioResult, RunResult, run_all, risk contribution, VaR and CVaR
│  ├─ frontier.py            frontier, Monte Carlo cloud, target volatility, CML
│  └─ narrative.py           the answer (two to six sentences) from templates
├─ app/
│  ├─ Home.py                Streamlit entry point: reads the address, draws the page, writes the address
│  ├─ cache.py               every cached call into the package, each with a maximum number of entries
│  ├─ labels.py              every word the app puts on screen, the Methodology section keys and anchors
│  ├─ assets/
│  │  ├─ style.css           the app's stylesheet
│  │  └─ anchor.js           the one script: lands a link on its Methodology heading; keeps address writes out of the history; works the panel buttons below 1024 px
│  ├─ components/
│  │  ├─ address.py          the page address: parameters, parsing, reading and writing, Methodology links
│  │  ├─ page.py             page frame: styles, the script element, notices, data line, legend, footer
│  │  ├─ sidebar.py          the control panel
│  │  ├─ answer.py           the answer (two to six sentences)
│  │  ├─ selection.py        the method selector
│  │  ├─ table.py            the comparison table
│  │  ├─ tabs.py             the tabs, in order, and which one is open
│  │  ├─ tab_comparison.py   frontier, layers, target-volatility slider and cards, points table
│  │  ├─ tab_weights.py      weights heatmap table
│  │  ├─ tab_risk.py         concentration table, risk contribution dot plot, correlation heatmap
│  │  ├─ tab_data.py         per-asset statistics (sample volatility), daily prices and returns, three CSV downloads
│  │  └─ tab_methodology.py  the Methodology tab, drawn from docs/methodology.md
│  └─ charts/
│     ├─ theme.py            Plotly theme and the method colors
│     ├─ frontier.py         the frontier chart and its layers
│     └─ risk.py             the risk contribution dot plot and the correlation heatmap
├─ data/snapshots/           preset_prices.csv (the default preset) and risk_free.csv (saved T-bill rate)
├─ tests/
│  ├─ resources/             prices_fixture.csv; frozen_windows.csv (four test windows cut from the snapshot)
│  └─ test_*.py
├─ scripts/                  refresh_snapshot.py (prices only), refresh_risk_free.py (rate only)
├─ docs/                     PLAN, CONTRACTS, STATUS, methodology, copy-7c (on-screen wording), reviews/, screenshots/
├─ .streamlit/config.toml    theme
├─ .github/workflows/ci.yml
├─ pyproject.toml, uv.lock, requirements.txt
├─ LICENSE (MIT), README.md, CLAUDE.md
└─ context/                  local only, gitignored
```

## Core shapes

```python
@dataclass
class PriceData:
    prices: pd.DataFrame        # adjusted close, index=date, columns=tickers
    source: str                 # "yahoo" or "snapshot"
    start: date                 # first date actually in prices (the requested start if prices is empty)
    end: date                   # last date actually in prices (the requested end if prices is empty)
    dropped: list[str]          # tickers removed (missing data, no full history, not US-dollar), reason in notes
    notes: list[Note]           # plain-English messages the app can show; last, one INFO `TEXT_MOVE` per kept asset whose cleaned prices move +100% or more or -50% or less in one day, for its largest such move (nothing removed; merge D)
    asset_types: dict[str, str] # kept tickers in column order: "equity", "etf", "cryptocurrency", or "unknown" if
                                # the lookup failed; saved data is "equity"; {} for the empty result
    unanswered: list[str]       # subset of `dropped`, request order, default []: only when Yahoo gave nothing for the whole
                                # selection, the tickers whose lookup knows the symbol (it answered with a currency or a type),
                                # so a passing failure is likely. Each one's note is `TEXT_NO_ANSWER` ("NVDA: Yahoo Finance sent
                                # no prices this time. Try again later.", a warning) when there are no prices at all; when the
                                # saved data stands in, the note says why it is not in the saved data. After a partial answer
                                # (prices for some tickers) a ticker without prices is retried once on its own and, if still
                                # empty, removed for good ("NVDA removed: no prices returned.") and is NOT listed here.
                                # Filled by get_prices only; saved_prices() leaves it [].
    names: dict[str, str]       # company or fund name of each kept ticker, column order, default {}. Only tickers the saved
                                # names file (data/snapshots/preset_names.csv, the example's 10 tickers, fetched from Yahoo by
                                # scripts/refresh_snapshot.py) holds have an entry, on the saved-data and the Yahoo path alike.
                                # Yahoo's per-ticker lookup the app already makes (fast_info) carries no name, so a typed
                                # ticker outside the example has no entry: show the name or nothing, never a guess.
    period_dependent: list[str] # subset of `dropped`, in its order, default []: tickers dropped for no full history in the window or too much missing data (the period can change that); every other drop is period-independent. Set on every path (Yahoo, saved data, fallback)

# Calendar: the trading days come from the non-crypto tickers that pass the full-history rule (all tickers if every
# one is crypto; an unknown type counts as non-crypto). Crypto is read on those dates, so its weekend moves fold into
# the next trading day's return. No asset is removed because others trade on more days.

@dataclass
class Note:
    kind: str                   # "info" or "warning"; the app decides how to show a note by kind only,
                                # never by matching its text, so rewording a note cannot change its presentation
    text: str                   # the sentence shown on screen
    ticker: str | None = None   # the one ticker this note says was removed or dropped (each ticker in PriceData.dropped has exactly one such note); None for every other note

# When no ticker survives, prices is an empty frame of shape (0, 0): test prices.empty.

@dataclass
class Inputs:
    mu: pd.Series               # annualized expected returns
    cov: pd.DataFrame           # annualized covariance
    rf: float                   # risk-free rate
    max_weight: float           # per-asset cap
    periods_per_year: int = 252 # what mu and cov were annualized with: 365 only when every asset is a
                                # cryptocurrency, otherwise 252; set by build_inputs from the asset types

class Optimizer(ABC):
    name: str                   # display name
    key: str                    # one of: equal_weight, min_variance, max_sharpe, risk_parity, inverse_volatility
    formula: str                # LaTeX shown in the app
    @abstractmethod
    def weights(self, inputs: Inputs) -> pd.Series: ...   # sums to 1, within bounds
    def note(self, weights: pd.Series, inputs: Inputs) -> str | None: ...   # optional; built from computed values

class OptimizationError(RuntimeError): ...   # a method has no answer; the message is plain English for the screen,
                                             # the solver's own words are in .detail (for logs, not the screen)

class InputError(ValueError): ...            # raised by build_inputs: too few daily returns (at least 60, and two per
                                             # asset) or an asset with annualized volatility below MIN_VOLATILITY (1e-5);
                                             # plain-English message; the app catches it

def build_inputs(prices, rf, max_weight, covariance="sample", asset_types=None) -> Inputs: ...
# covariance: "sample" or "ledoit_wolf"; asset_types: PriceData.asset_types

def annualization_factor(asset_types) -> int: ...   # the one place the rule lives: 365 only when there is at least
                                                    # one asset and every type is "cryptocurrency"; unknown, mixed, empty or None give 252
def annualization_note(periods_per_year: int) -> str: ...   # the caption line for the screen

@dataclass
class PortfolioResult:
    key: str
    weights: pd.Series
    expected_return: float
    volatility: float
    sharpe: float
    effective_n: float
    max_weight: float
    top3_weight: float
    risk_contribution: pd.Series   # shares that sum to 1
    note: str | None               # e.g., ERC deviation when a cap binds

@dataclass
class RunResult:
    results: list[PortfolioResult]     # the methods that solved, in the fixed order
    failures: dict[str, str]           # method key -> plain-English reason; one failure does not blank the others

def run_all(inputs: Inputs) -> RunResult: ...   # raises InfeasibleCapError when the cap is below 1/N; call check_cap first

@dataclass
class CapCheck:
    feasible: bool
    min_cap: float                     # 1/N
    message: str | None                # the warning the app shows when the cap cannot be met

def check_cap(n_assets: int, max_weight: float) -> CapCheck: ...

def portfolio_result(key, weights, inputs, note=None) -> PortfolioResult: ...
# aligns weights to the inputs by label; ValueError if the assets differ; OptimizationError if the weights are
# invalid or a metric is undefined; a result never holds NaN or inf

def short_period_note(returns: pd.DataFrame) -> str | None: ...
# "Short period: results are less reliable." when the period is under one year, else None

@dataclass
class RiskFreeRate:
    rate: float                        # annual, as a decimal (0.04153 is 4.153%)
    as_of: date                        # the quote's own date
    source: str                        # "yahoo" or "snapshot"

def risk_free_default() -> RiskFreeRate: ...   # latest 13-week US Treasury bill yield from Yahoo; saved value if Yahoo fails

def saved_risk_free() -> RiskFreeRate: ...     # the saved rate, range-checked, source "snapshot", no Yahoo call;
                                               # the app's slider default for every selection

def month_end_cut(today: date) -> date: ...    # the last day of the month before `today`; the refresh scripts
                                               # save prices and rate up to it, never later (owner, 7 Dec 2026)

def saved_prices(tickers: list[str], years: int) -> PriceData: ...
# the last `years` years of the saved prices (end = the file's last date), no Yahoo call; source "snapshot",
# no notes when complete, same cleaning as the snapshot path of get_prices; ValueError if no ticker is given, a ticker is
# not saved, or the file does not reach back far enough. Used for the ready-made example's first view.
# optimizer.data imports yfinance only when a Yahoo call is made.

@dataclass
class Frontier:
    points: pd.DataFrame       # one row per point, lowest volatility first; columns volatility, expected_return, sharpe
    weights: pd.DataFrame      # same rows as points; one column per asset; rows sum to 1
    unchecked_segments: int    # 0 normally; above 0 a stretch of the line could not be confirmed within the 0.5%
                               # tolerance (a point the solver could not find), and the app should say the line is approximate
    methods: pd.DataFrame      # index = method key (fixed order, solved methods only); columns name, volatility,
                               # expected_return, sharpe; copied from the RunResult so markers and the table agree

def efficient_frontier(inputs: Inputs, run: RunResult, n_points: int = 11) -> Frontier: ...
# n_points is the first pass; the line is refined where it bends, so the row count varies (up to 200) and can be 1
# (cap at 1/N); the maximum-Sharpe portfolio is a row when it has a result; n_points below 2 raises ValueError
# long-only, fully invested, same cap as the methods; from minimum variance to the highest feasible return;
# raises OptimizationError only if minimum variance itself has no answer

def default_max_weight(n_assets: int) -> float: ...
# the slider's default cap: 100% (no cap) for any number of assets

@dataclass
class Cloud:
    points: pd.DataFrame       # one row per random portfolio: volatility, expected_return, sharpe
    weights: pd.DataFrame      # same rows; one column per asset; rows sum to 1, within the cap

def random_cloud(inputs: Inputs, n_portfolios: int = 5000, seed: int = 0) -> Cloud: ...
# random long-only capped portfolios evaluated with the same mu and cov; NOT a simulation of returns

@dataclass
class CapitalMarketLine:
    points: pd.DataFrame       # index risk_free, tangency, end; columns volatility, expected_return; empty if no line
    slope: float | None        # the maximum Sharpe ratio
    reason: str | None         # plain English when there is no line (maximum Sharpe has no answer)

def capital_market_line(inputs, run, frontier, max_volatility=None) -> CapitalMarketLine: ...
# the stretch from tangency to end would need borrowing: the app draws it as theory

def asset_points(inputs: Inputs) -> pd.DataFrame: ...
# each asset on its own: index the tickers, columns volatility (sqrt of its variance in cov) and expected_return (its mu)

@dataclass
class TargetRiskRange:
    lowest: float              # slider minimum
    fully_invested_from: float # minimum-variance volatility
    tangency: float | None     # maximum-Sharpe volatility
    highest: float             # slider maximum

def target_risk_range(frontier: Frontier) -> TargetRiskRange: ...

@dataclass
class TargetRisk:
    target: float
    points: pd.DataFrame       # index with_cash and/or fully_invested; columns volatility, expected_return, sharpe, cash
    weights: pd.DataFrame      # same rows; one column per asset, shares of the whole; row + cash = 1

def target_risk_portfolio(inputs, run, frontier, target: float) -> TargetRisk: ...
# long-only, no borrowing; ValueError if the target is outside target_risk_range by more than 1e-6 (within that
# margin it is held at the end); OptimizationError with a plain message
# when the search exceeds its fixed budget (20 steps or 2000 evaluations), so a slider cannot freeze the page.
# The cap applies to the invested portion; below the maximum-Sharpe volatility it is maximum Sharpe plus cash.

def format_percent(value: float) -> str: ...   # narrative: one decimal, never "-0.0%"; the sentence's own formatting
def format_rate(value: float) -> str: ...      # narrative: the risk-free rate with RATE_DECIMALS = 2, as on its slider (H19)
SHARPE_DECIMALS = 2
def format_sharpe(value: float) -> str: ...    # narrative: the Sharpe ratio as the table shows it; ties in the sentence are
                                             # decided on these strings, so the table and the sentence cannot disagree

def one_sentence_answer(run: RunResult, inputs: Inputs, selected: Sequence[str] | None = None,
                        prices: pd.DataFrame | None = None) -> str: ...
# selected: the ticked method keys, any order; None means all five; empty gives "No method is selected.";
# an unknown key raises ValueError
# prices: the prices `inputs` were built from; with them the answer says when the best ended below cash (T03),
# without them it never does
# templates filled with computed values only; two to six sentences, never raises on failed methods

def format_usd(value: float) -> str: ...       # narrative: a value of 1 USD invested, "0.68 USD", as the Returns tab
```

`Inputs` lives in `estimators.py`, `PortfolioResult` and `RunResult` in `metrics.py`.

Historical VaR and CVaR are a separate function, `historical_var_cvar(returns, weights, level=0.95)`, because they need the daily returns, which `Inputs` does not carry. Convention: one-day horizon, losses as positive numbers, historical method on the portfolio's daily simple returns.

Portfolio daily returns, growth of 1 USD, its compound growth per year (merge H) and maximum drawdown (merges B to D) live in `metrics.py`:

```python
def portfolio_returns(returns: pd.DataFrame, weights: pd.Series) -> pd.Series: ...
# The portfolio's daily simple return on each date of `returns` (from daily_returns): sum_i w_i r_i,t.
# Constant weights, i.e. rebalanced daily to the same weights. Weights matched to the columns by label.
# Index: the dates of `returns`. historical_var_cvar uses this same series.

def growth_of_one(prices: pd.DataFrame, weights: pd.Series) -> pd.Series: ...
# What 1 USD invested on the first price date is worth on each price date, rebalanced daily to the same weights.
# Index: every date of `prices`; exactly 1.0 on the first date, then the cumulative product of 1 + portfolio return.
# The ending value shown on screen is growth.iloc[-1].

def growth_of_cash(prices: pd.DataFrame, rf: float, periods_per_year: int) -> pd.Series: ...
# What 1 USD held as cash is worth on each price date: (1 + rf / P) ** t after t daily returns, P = Inputs.periods_per_year.
# rf is the slider's rate held over the whole period. The answer's "below cash" (T03) compares with its last value.

def growth_per_year(growth: pd.Series, periods_per_year: int) -> float: ...
# Compound growth per year (CAGR) of a value series such as growth_of_one: (W_T / W_0) ** (P / T) - 1, with
# T = len(growth) - 1 daily returns and P = Inputs.periods_per_year (252, or 365 when every asset is crypto),
# the basis of the average return. A fraction (-0.075 is -7.5%). Shown as "Growth per year (compound)".

@dataclass
class Drawdown:
    depth: float                          # largest fall from a peak, a positive fraction (0.25 = 25%); 0.0 if none
    peak_date: pd.Timestamp | None        # last date at the peak value before the fall; None if no drawdown
    trough_date: pd.Timestamp | None      # lowest point of that fall; None if no drawdown
    recovery_date: pd.Timestamp | None    # first date after the trough at or above the peak; None if not recovered
    recovered: bool                       # False: the period ends before the peak is reached again ("not yet recovered")
    duration_days: int | None             # price dates from peak to recovery; None if not recovered; 0 if no drawdown
    duration_calendar_days: int | None    # calendar days from peak to recovery; None if not recovered; 0 if no drawdown

NO_DRAWDOWN = Drawdown(0.0, None, None, None, True, 0, 0)

def max_drawdown(growth: pd.Series) -> Drawdown: ...
# Of a value series such as growth_of_one. Drawdown on each date: 1 - W_t / max(W_s, s <= t); the maximum is the
# deepest. Ties: the earliest trough of that depth; its peak is the last date at the peak value before the trough.
# Recovery: the first later date whose value is at or above the peak. A series that never falls below an earlier
# value gives NO_DRAWDOWN. The duration is that of the deepest drawdown, not the longest time under water;
# on screen and in the methodology it is labelled as exactly that, never "maximum drawdown duration" (owner, 2 Dec).
# Depth shown as a fall ("-25.0%"); the duration's unit always visible ("days with a price" for crypto-only). No rolling figures.
```

In `estimators.py`:

```python
def asset_statistics(returns: pd.DataFrame, rf: float, periods_per_year: int) -> pd.DataFrame: ...
# periods_per_year is required (pass Inputs.periods_per_year). Columns mean, std, min, max, cv, sharpe, one row
# per asset. std is always the sample standard deviation (n - 1), whatever covariance estimator the inputs use.
# cv = std / mean, NaN (shown as "n/a") when the mean is zero or negative.
```

Adding a method in v2 means adding one file in `methods/` and registering its key and color here.

## Page address

The contract for shared links (`app/components/address.py`, one table of parameters). Links other people have saved depend on these names, codes and value forms: change them only with a logged reason in `docs/STATUS.md`, because a rename breaks every link already shared.

Rules:
- The address only selects inputs. Every number on screen is still computed by the package from them; nothing read from the address is printed as a figure.
- Every value the app accepts is one its control could produce: on the slider's own steps and inside its limits, a known code, a real date inside the date boxes' limits. Anything else is unusable.
- A number (`rf`, `cap`, a `target` other than `auto`) is plain digits with at most one point, no sign, no exponent and no spaces, and at most 12 characters long, leading and trailing zeros included (`000000000030` reads as 30; 13 characters of any kind are unusable). Nothing is rounded onto a step on the way in.
- An absent parameter means the control's default. A value at its default is left out when the app writes the address, so the ready-made example keeps a clean address until the visitor changes something.
- An unusable value gives the control's default, and one notice ("A note on this link") names the control, never the value. It is shown once, on the page the link opened (owner's decision of 2 Dec).
- A parameter given more than once counts once: the last one.
- The address is read before any widget is drawn, when it differs from the one this session last wrote (a first load with parameters, Back, Forward), and written once after the last widget, only if it changed. The address is replaced, never added to the history (owner's decision of 2 Dec, replacing "Back undoes one change at a time", which did not hold on Streamlit Community Cloud): one Back leaves the app, Forward reloads it with the selection the address carries, and after a "Learn more" (a real page load inside the app's frame) Back returns to where the visitor was. The one script does this (below).
- Parameters the app does not own stay in the address but are not copied into the links the app builds (pending owner decision; conservative option in place).
- "Use the latest prices" is never in the address. Following a link drops it, and nothing is said (owner's decision of 2 Dec).
- An asset dropped only because of the period (`PriceData.period_dependent`: no full history, too many gaps) stays in the box and in the address with the data layer's note, unless it is among the tickers just typed on this run (a period or date change, "Use the latest prices", a tab click, or typing another ticker, does not take it out); the other drops take it out as above (merge F, F1, G4).
- Lists are written with their items separated by `+` (a space in the query).
- A link carries the selection, not the data: a value left at its default (the saved T-bill rate, a quick period ending at the latest saved date) follows the app on the day the link is opened. Only exact dates and a moved rate give the same figures later.

| Parameter | Written as | Left out when | Unusable value |
|---|---|---|---|
| `assets` | the tickers in the asset box, in its order (`AAPL+MSFT`): an asset the data layer dropped for good is taken out of the box before the box is drawn, on the run that shows its note (H07), so it is never written into the address or into a link the app builds | the assets in use are the ready-made example, in its own order | Cleaned like typed tickers: split on spaces and commas, upper case, no duplicates. An entry must have a ticker's shape before it is looked up or shown: at most 20 ASCII characters, letters and digits in groups joined by a single `.`, `-` or `=`, at least one letter, one `^` allowed in front only; entries that fail are left out and only counted, in the notice "Check the tickers". More than 30: the first 30 are kept, with the notice "Too many assets" (owner's decision of 2 Dec: the limit stays). An asset that arrives by link (first load, a followed link, Back or Forward) and that the data layer drops is left out of the selection and never named: the notice gives only how many, and the address is rewritten without it (owner's decision of 2 Dec); an asset of the visitor's own is named in the data note once and taken out of the asset box on that run (owner's decision of 2 Dec, H07, replacing the earlier rule that it stays in the box). When Yahoo Finance gives nothing for the selection as a whole (`PriceData.source` is `snapshot`, or `prices` is empty), nothing is dropped and the address keeps every asset: typed assets are named in the data notes as before, and a link's assets that the saved data cannot confirm are held back from the page (not shown, not named, not in the links the app builds), counted in the link notice, and shown again when the link is opened once Yahoo answers (owner's decision of 2 Dec). A partial answer, where Yahoo returns prices for some assets and nothing for one, is handled by the data layer: the asset with no prices is retried once on its own, and if it still has none it is removed for good ("COLA removed: no prices returned." when Yahoo's lookup knows the symbol, the long note about tickers when it does not), so `unanswered` is empty and it is a dropped asset like any other: a typed one loses its chip and leaves the address, a link's is taken out, counted and never named (owner's decision of 5 Dec, C03). A good asset whose lookup also failed cannot be told from a typo and is still dropped. `assets=` with no value is the empty selection |
| `period` | `3y`, `5y`, `10y` or `dates` | `5y`, the default | 5 years, notice |
| `from`, `to` | an ISO date, `2024-01-31` | the period is not `dates`; with `dates` both are always written, so a link means the same days whenever it is opened | Read only with `period=dates`. Not a date, before 1 Jan 1980 or after today: that box's default (5 years ago, today), notice. A start not before the end: the dates given go back to their defaults, notice |
| `rf` | the risk-free rate in percent, plain digits (`4.15`) | it equals the slider's default (the saved rate, to two decimals) | Plain digits with at most one point, 0 to 10 on steps of 0.05; otherwise the default, notice |
| `cap` | the max weight per asset, a whole percent (`25`) | the visitor has not chosen a cap, so it follows the number of assets | A whole number from 5 to 100; otherwise the cap follows the number of assets, notice. A cap from a link counts as chosen |
| `methods` | the ticked method keys in the fixed order (`min_variance+max_sharpe`) | all five are ticked | Keys separated by spaces or commas, in any order; none, or any unknown key, makes the whole value unusable: all five, notice |
| `cov` | `sample` or `ledoit_wolf` | `sample` | the sample estimator, notice |
| `cloud`, `line`, `single` | `1` (`single` is "Single assets", merge F, H17) | the visitor has not ticked the box (the line held on beside a mix with cash is not written) | Anything but `1`: unticked, notice |
| `target` | `auto` while the slider follows its default; otherwise the volatility in percent with one decimal (`12.3`) | "Choose a volatility" is off | Its presence ticks "Choose a volatility". Not `auto` and not plain digits on the 0.1 grid up to 1000: the box stays off, notice. On the grid but outside this selection's range: the box on, the slider at its default, notice, judged once there are results (both pending owner decision; conservative options in place) |
| `scale` | `log` while "Log scale" is ticked above the Returns tab's Growth of 1 USD chart (merge E) | the box is off: the linear scale | Anything but `log`, in that case: the linear scale, notice |
| `tab` | the tab's name in lower case (`methodology`) | the first tab, `comparison` | Read in any case. Not a tab's name: the first tab, notice |

The fragment (`#the-metrics`) is the Methodology heading the page lands on; the anchors are below.

In a state without results the tabs are not drawn: there the footer's link opens `docs/methodology.md` on GitHub in a new browser tab (orchestrator's fix after review finding I1, 2 Dec).

## Tabs and Methodology anchors

Stable, because addresses and shared links name them.

- Tabs, in order: Comparison, Weights, Risk, Inputs, Data, Returns, Methodology (`app/components/tabs.py`; Inputs and Returns since merge D). In the address a tab is its name in lower case, so renaming a tab breaks the links that name it.
- Every heading of `docs/methodology.md` the tab draws gets the anchor `labels.methodology_anchor(heading)`: lower case, each run of characters that is not a letter or a digit becomes one hyphen, none at either end ("1-day VaR (95%)" gives `1-day-var-95`). Renaming a heading changes its anchor: the links the app builds follow it (through the keys below), links already shared no longer land on it.
- One anchor outside the Methodology tab (merge F, H15): `correlation-heatmap`, on the Risk tab's correlation heading (`page.block_heading(..., anchor=...)`); the Inputs tab links to it as `?...&tab=risk#correlation-heatmap` through `address.tab_link`. It differs from the Methodology anchor `correlation` because both tabs are on the page and an id must be unique.
- Every "Learn more" link and the footer's link are built from one table of section keys (`labels.METHODOLOGY_SECTIONS`); a test checks that every key names a heading the document has.

| Key | Heading in `docs/methodology.md` | Anchor |
|---|---|---|
| `equal-weight` | Equal weight | `equal-weight` |
| `minimum-variance` | Minimum variance | `minimum-variance` |
| `maximum-sharpe` | Maximum Sharpe | `maximum-sharpe` |
| `risk-parity` | Risk parity | `risk-parity` |
| `inverse-volatility` | Inverse volatility | `inverse-volatility` |
| `average-return` | Average return | `average-return` |
| `volatility` | Volatility | `volatility` |
| `sharpe` | Sharpe | `sharpe` |
| `effective-n` | Effective N | `effective-n` |
| `largest-weight` | Largest weight | `largest-weight` |
| `var` | 1-day VaR (95%) | `1-day-var-95` |
| `cvar` | 1-day CVaR (95%) | `1-day-cvar-95` |
| `comparison-table` | The metrics | `the-metrics` |
| `limitations` | Limitations (the footer's link) | `limitations` |
| `random-portfolios` | The cloud of random portfolios | `the-cloud-of-random-portfolios` |
| `capital-market-line` | The capital market line | `the-capital-market-line` |
| `single-assets` | Single assets on the chart | `single-assets-on-the-chart` |
| `target-risk` | The target-volatility portfolio | `the-target-volatility-portfolio` |
| `concentration` | Concentration | `concentration` |
| `top-3-weight` | Top 3 weight | `top-3-weight` |
| `risk-contribution` | Risk contribution | `risk-contribution` |
| `correlation` | Correlation | `correlation` |
| `asset-statistics` | Statistics for each asset | `statistics-for-each-asset` |
| `returns-and-inputs` | Returns and inputs | `returns-and-inputs` |
| `returns-over-the-period` | Returns over the period | `returns-over-the-period` |
| `growth-of-1-usd` | Growth of 1 USD | `growth-of-1-usd` |
| `maximum-drawdown` | Maximum drawdown | `maximum-drawdown` |
| `recovery-time-of-the-deepest-fall` | Recovery time of the deepest fall | `recovery-time-of-the-deepest-fall` |

What the tab expects of the document: each method under a level-2 heading named as above, with its formula under a level-3 heading below it (shown in the closed "Formula" block); a level-2 heading "Disclosures" (anchor `disclosures`), drawn last. If the document cannot be read, or has no disclosures, the tab takes the numbered lines under "7. Disclosures" in `docs/PLAN.md`, so that heading and its eight lines stay word for word.

## Cache limits

Every cache in `app/cache.py` has a maximum number of entries (the entry used longest ago goes first; a dropped entry is computed again when asked for), because an address makes any combination of inputs scriptable and the app runs in about 1 GB on Streamlit Community Cloud. Measured at every limit at once: about 30 MB for selections like the example, about 200 to 250 MB in the worst case (30 assets since 1980). A test fails if a limit is removed or raised a hundredfold.

| Cache | Max entries | Time limit |
|---|---|---|
| `recent_prices` (every download) | 16 | 2 minutes |
| `yahoo_prices` (usable Yahoo results only) | 32 | 1 hour |
| `saved_example` | 8 | none |
| `risk_free` | 1 | none |
| `results` | 500 | none |
| `answer` | 1000 | none |
| `frontier` | 500 | none |
| `cloud` | 32 | none |
| `market_line` | 500 | none |
| `target_risk` | 2000 | none |

## The one script

`app/assets/anchor.js` is the only script the app adds to the page, given through `st.html(..., unsafe_allow_javascript=True)` in a hidden container (`components/page.py`). Any other script is the owner's decision.

- It may read the address's fragment, the heading with that id (whether it is drawn and where its top is) and the app root's `data-test-script-state` attribute (a test pins that name against the installed Streamlit), and it may scroll that heading to the top. (It also does the panel buttons' job, below.)
- It replaces `history.pushState` with `history.replaceState` for the app's page and, when the outer page shares its origin (the Cloud's wrapper does), for the outer page too, so an address write never adds a history entry. This depends on how Streamlit Community Cloud wraps the app; if that changes, the address simply adds entries again and nothing breaks. A hand-check after each deploy covers it.
- It stops at the visitor's first wheel, touch, key or mouse-button event; after ten checks in a row with the heading in place and the app idle (pending owner decision: ten checks instead of the proof's one quiet second); and never later than 15 seconds after a load or a change of anchor. One instance per page.
- On load it may also move the tab bar's own `scrollLeft` (only that, never the page) so the selected tab clears the bar's faded edges at phone width (merge D, review finding C1 of merge C); this runs in the same timed check and stops with it.
- Panel buttons (merge F, H01, owner's decision of 3 Dec: the script option, including opening the panel at 768 px). Below 1024 px the page draws two plain HTML buttons, `Choose your assets` (`.po-panel-open`, in the header band) and `See the results` (`.po-panel-close`, at the end of the panel), which the stylesheet hides at 1024 px and up (the first also while the panel is open). One click listener presses Streamlit's own controls, `[data-testid="stExpandSidebarButton"]` for the first and `[data-testid="stSidebarCollapseButton"] button` for the second; after a close it moves keyboard focus to `Choose your assets` (the one use of `focus()`, once it is drawn, for at most 2 seconds). At 768 to 1023 px, once per load, it presses the expand control if the panel (`[data-testid="stSidebar"]`, attribute `data-collapsed`) is still closed, because Streamlit itself opens the panel only above 768 px; it gives up after 5 seconds. It reads no text and stores nothing. `tests/test_app_links.py` pins these names against the installed Streamlit's front-end files.
- It must not make any network request, use storage or cookies, read text or input values, write into the page, evaluate the fragment, or block input. Nothing from a visitor is put into its text, and the file never contains a less-than sign (Streamlit's sanitizer reads one as markup).

## Method colors (fixed across every chart)

| Method | Color |
|---|---|
| Equal weight | `#6B6878` (secondary gray; the baseline) |
| Minimum variance | `#3A8DF2` (blue) |
| Maximum Sharpe | `#820AD1` (violet) |
| Risk parity | `#0BA376` (aqua) |
| Inverse volatility | `#BE8610` (amber; changed from deep blue because it was too close to the minimum variance blue) |

If two colors are too close on a chart, the app-builder proposes an adjustment and the owner decides (as he did for the amber). Every method color reaches 3:1 on white and on the page background, and none is used for text.
