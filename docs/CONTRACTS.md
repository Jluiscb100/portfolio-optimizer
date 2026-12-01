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
│  ├─ frontier.py            frontier, Monte Carlo cloud, target risk, CML
│  └─ narrative.py           one-sentence answer from templates
├─ app/
│  ├─ Home.py                Streamlit entry point
│  ├─ components/            sidebar, answer, selection, table, tabs and one file per tab
│  └─ charts/                theme.py and one file per chart
├─ data/snapshots/           preset_prices.csv (the default preset) and risk_free.csv (saved T-bill rate)
├─ tests/
│  ├─ resources/prices_fixture.csv
│  └─ test_*.py
├─ scripts/                  refresh_snapshot.py (prices only), refresh_risk_free.py (rate only)
├─ docs/                     PLAN, CONTRACTS, STATUS, methodology, reviews/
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
    notes: list[Note]           # plain-English messages the app can show
    asset_types: dict[str, str] # kept tickers in column order: "equity", "etf", "cryptocurrency", or "unknown" if
                                # the lookup failed; saved data is "equity"; {} for the empty result

# Calendar: the trading days come from the non-crypto tickers that pass the full-history rule (all tickers if every
# one is crypto; an unknown type counts as non-crypto). Crypto is read on those dates, so its weekend moves fold into
# the next trading day's return. No asset is removed because others trade on more days.

@dataclass
class Note:
    kind: str                   # "info" or "warning"; the app decides how to show a note by kind only,
                                # never by matching its text, so rewording a note cannot change its presentation
    text: str                   # the sentence shown on screen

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
# the slider's default cap: the larger of 30% and 1/N plus 5 points, rounded to a whole percent, never above 100%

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
SHARPE_DECIMALS = 2
def format_sharpe(value: float) -> str: ...    # narrative: the Sharpe ratio as the table shows it; ties in the sentence are
                                             # decided on these strings, so the table and the sentence cannot disagree

def one_sentence_answer(run: RunResult, inputs: Inputs, selected: Sequence[str] | None = None) -> str: ...
# selected: the ticked method keys, any order; None means all five; empty gives "No method is selected.";
# an unknown key raises ValueError
# templates filled with computed values only; always returns one sentence, never raises on failed methods
```

`Inputs` lives in `estimators.py`, `PortfolioResult` and `RunResult` in `metrics.py`.

Historical VaR and CVaR are a separate function, `historical_var_cvar(returns, weights, level=0.95)`, because they need the daily returns, which `Inputs` does not carry. Convention: one-day horizon, losses as positive numbers, historical method on the portfolio's daily simple returns.

Adding a method in v2 means adding one file in `methods/` and registering its key and color here.

## Method colors (fixed across every chart)

| Method | Color |
|---|---|
| Equal weight | `#6B6878` (secondary gray; the baseline) |
| Minimum variance | `#3A8DF2` (blue) |
| Maximum Sharpe | `#820AD1` (violet) |
| Risk parity | `#0BA376` (aqua) |
| Inverse volatility | `#BE8610` (amber; changed from deep blue because it was too close to the minimum variance blue) |

If two colors are too close on a chart, the app-builder proposes an adjustment and the owner decides (as he did for the amber). Every method color reaches 3:1 on white and on the page background, and none is used for text.
