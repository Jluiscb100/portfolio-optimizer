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
│  ├─ components/            sidebar, cards, tabs (one file each)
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
    notes: list[str]            # plain-English messages the app can show

# When no ticker survives, prices is an empty frame of shape (0, 0): test prices.empty.

@dataclass
class Inputs:
    mu: pd.Series               # annualized expected returns
    cov: pd.DataFrame           # annualized covariance
    rf: float                   # risk-free rate
    max_weight: float           # per-asset cap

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

def build_inputs(prices, rf, max_weight, covariance="sample") -> Inputs: ...   # covariance: "sample" or "ledoit_wolf"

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
| Inverse volatility | `#1F6FD4` (deep blue) |

If two colors are too close on a chart, the app-builder proposes an adjustment within the palette and logs it.
