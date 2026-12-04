"""Estimators and metrics, on the fixture and on numbers worked out by hand."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.covariance import LedoitWolf

from optimizer.data import DEFAULT_PRESET, SNAPSHOT_PATH, saved_prices
from optimizer.estimators import (
    ANNUALIZATION_NOTES,
    CALENDAR_DAYS,
    MIN_RETURNS,
    MIN_RETURNS_PER_ASSET,
    MIN_VOLATILITY,
    SHORT_PERIOD_DAYS,
    TRADING_DAYS,
    InputError,
    Inputs,
    annualization_factor,
    annualization_note,
    asset_statistics,
    build_inputs,
    daily_returns,
    expected_returns,
    ledoit_wolf_covariance,
    sample_covariance,
    short_period_note,
)
from optimizer.methods import OptimizationError
from optimizer.metrics import (
    Drawdown,
    correlation,
    growth_of_cash,
    growth_of_one,
    growth_per_year,
    historical_var_cvar,
    max_drawdown,
    portfolio_result,
    portfolio_returns,
    risk_contribution,
    run_all,
)

FIXTURE = Path(__file__).parent / "resources" / "prices_fixture.csv"
KEYS = ["equal_weight", "min_variance", "max_sharpe", "risk_parity", "inverse_volatility"]


@pytest.fixture
def prices():
    return pd.read_csv(FIXTURE, index_col=0, parse_dates=True)


@pytest.fixture
def hand():
    """Two assets: vols 20% and 30%, correlation 0.25, weights 60/40."""
    names = ["A", "B"]
    cov = pd.DataFrame([[0.04, 0.015], [0.015, 0.09]], index=names, columns=names)
    inputs = Inputs(mu=pd.Series([0.08, 0.12], index=names), cov=cov, rf=0.02, max_weight=1.0)
    return inputs, pd.Series([0.6, 0.4], index=names)


# --- estimators -----------------------------------------------------------------------------


def test_daily_returns_are_simple_returns(prices):
    returns = daily_returns(prices)
    assert returns.shape == (len(prices) - 1, prices.shape[1])
    assert returns.index[0] == prices.index[1]
    assert not returns.isna().any().any()
    expected = prices.iloc[1, 0] / prices.iloc[0, 0] - 1
    assert returns.iloc[0, 0] == pytest.approx(expected)
    # Simple returns compound back to the price path (log returns would not).
    growth = (1 + returns).prod()
    assert np.allclose(growth, prices.iloc[-1] / prices.iloc[0])


def test_expected_returns_and_sample_covariance(prices):
    returns = daily_returns(prices)
    values = returns.to_numpy()
    n = len(values)
    assert np.allclose(expected_returns(returns), values.sum(axis=0) / n * 252)
    centered = values - values.mean(axis=0)
    by_hand = centered.T @ centered / (n - 1) * 252
    assert np.allclose(sample_covariance(returns), by_hand)
    assert not np.allclose(sample_covariance(returns), centered.T @ centered / n * 252)


def test_build_inputs(prices):
    inputs = build_inputs(prices, rf=0.03, max_weight=0.5)
    returns = daily_returns(prices)
    pd.testing.assert_series_equal(inputs.mu, expected_returns(returns))
    pd.testing.assert_frame_equal(inputs.cov, sample_covariance(returns))
    assert inputs.rf == 0.03 and inputs.max_weight == 0.5
    assert list(inputs.mu.index) == list(prices.columns) == list(inputs.cov.columns)
    shrunk = build_inputs(prices, rf=0.03, max_weight=0.5, covariance="ledoit_wolf")
    pd.testing.assert_frame_equal(shrunk.cov, ledoit_wolf_covariance(returns))
    with pytest.raises(KeyError):
        build_inputs(prices, rf=0.03, max_weight=0.5, covariance="other")


def test_ledoit_wolf_covariance(prices):
    returns = daily_returns(prices)
    cov = ledoit_wolf_covariance(returns)
    assert np.allclose(cov, LedoitWolf().fit(returns.to_numpy()).covariance_ * 252)
    assert list(cov.index) == list(cov.columns) == list(prices.columns)
    assert np.allclose(cov, cov.T)
    assert np.linalg.eigvalsh(cov.to_numpy()).min() > 0
    # Shrinking towards a scaled identity pulls the off-diagonal terms towards zero.
    sample = sample_covariance(returns).to_numpy()
    off = ~np.eye(len(cov), dtype=bool)
    assert np.abs(cov.to_numpy()[off]).sum() < np.abs(sample[off]).sum()


def test_scikit_learn_is_loaded_only_for_the_ledoit_wolf_option():
    # A fresh interpreter: the default path (sample covariance, the five methods) must never
    # import scikit-learn, which costs a noticeable part of a second when the app starts.
    import json
    import subprocess
    import sys

    script = """
import json, sys
import pandas as pd
from optimizer.estimators import build_inputs
from optimizer.metrics import run_all
prices = pd.read_csv(sys.argv[1], index_col=0, parse_dates=True).iloc[-1255:]
inputs = build_inputs(prices, 0.04, 0.30, covariance="sample")
solved = len(run_all(inputs).results)
before = sorted(m for m in sys.modules if m.split(".")[0] == "sklearn")
shrunk = build_inputs(prices, 0.04, 0.30, covariance="ledoit_wolf")
print(json.dumps({"solved": solved, "before": before, "after": "sklearn" in sys.modules,
                  "cov": shrunk.cov.to_numpy().tolist()}))
"""
    done = subprocess.run(
        [sys.executable, "-c", script, str(SNAPSHOT_PATH)],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(done.stdout)
    assert out["solved"] == 5 and out["before"] == [] and out["after"] is True
    # The option still gives the numbers it gave with the import at the top of the module.
    snapshot = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    returns = daily_returns(snapshot)
    reference = LedoitWolf().fit(returns.to_numpy()).covariance_ * 252
    assert np.allclose(out["cov"], reference, rtol=1e-12, atol=0)


def test_asset_statistics(prices):
    returns = daily_returns(prices)
    stats = asset_statistics(returns, rf=0.02, periods_per_year=252)
    assert list(stats.columns) == ["mean", "std", "min", "max", "cv", "sharpe"]
    assert list(stats.index) == list(prices.columns)
    one = returns["KO"].to_numpy()
    mean, std = one.mean() * 252, one.std(ddof=1) * np.sqrt(252)
    row = stats.loc["KO"]
    assert row["mean"] == pytest.approx(mean) and row["std"] == pytest.approx(std)
    assert row["min"] == one.min() and row["max"] == one.max()
    assert np.isnan(row["cv"])  # KO's mean is negative in the fixture: not available
    msft = stats.loc["MSFT"]
    assert msft["cv"] == pytest.approx(msft["std"] / msft["mean"])
    assert row["sharpe"] == pytest.approx((mean - 0.02) / std)
    # The same numbers the methods use.
    inputs = build_inputs(prices, rf=0.02, max_weight=1.0)
    assert np.allclose(stats["mean"], inputs.mu)
    assert np.allclose(stats["std"] ** 2, np.diag(inputs.cov))


def test_asset_statistics_cv_nan_when_mean_is_exactly_zero():
    # +0.01 and -0.01 alternate: the sum cancels exactly, so the mean is exactly 0.0.
    values = np.tile([0.01, -0.01], 50)
    returns = pd.DataFrame({"ZERO": values})
    assert returns["ZERO"].to_numpy().mean() == 0.0
    row = asset_statistics(returns, rf=0.02, periods_per_year=252).loc["ZERO"]
    assert row["mean"] == 0.0
    assert np.isnan(row["cv"])
    assert np.isfinite(row["std"]) and row["std"] > 0
    assert np.isfinite(row["sharpe"])


# --- annualization by asset type (owner decision) ---------------------------------------------

CRYPTO_TYPES = {"BTC-USD": "cryptocurrency", "ETH-USD": "cryptocurrency"}


@pytest.fixture
def crypto_prices():
    """Two synthetic assets with a price on every calendar day, as crypto has (400 days)."""
    rng = np.random.default_rng(7)
    index = pd.date_range("2025-01-01", periods=400, freq="D")
    daily = rng.normal(0.001, [0.03, 0.045], size=(400, 2))
    return pd.DataFrame(
        100 * np.cumprod(1 + daily, axis=0), index=index, columns=list(CRYPTO_TYPES)
    )


@pytest.mark.parametrize(
    ("asset_types", "factor"),
    [
        ({"BTC-USD": "cryptocurrency"}, 365),
        (CRYPTO_TYPES, 365),
        (CRYPTO_TYPES | {"AAPL": "equity"}, 252),
        (CRYPTO_TYPES | {"SPY": "etf"}, 252),
        (CRYPTO_TYPES | {"XYZ": "unknown"}, 252),
        ({"BTC-USD": "unknown"}, 252),
        ({"AAPL": "equity", "SPY": "etf"}, 252),
        ({"BTC-USD": "Cryptocurrency"}, 252),  # only the data layer's own spelling counts
        ({"BTC-USD": None}, 252),
        ({}, 252),  # all() of nothing is True: no asset must not mean "all crypto"
        (None, 252),
    ],
)
def test_annualization_factor_is_365_only_when_every_asset_is_crypto(asset_types, factor):
    assert annualization_factor(asset_types) == factor
    assert (TRADING_DAYS, CALENDAR_DAYS) == (252, 365)


def test_crypto_only_inputs_are_annualized_with_365(crypto_prices):
    plain = build_inputs(crypto_prices, rf=0.04, max_weight=1.0)
    crypto = build_inputs(crypto_prices, rf=0.04, max_weight=1.0, asset_types=CRYPTO_TYPES)
    assert plain.periods_per_year == 252 and crypto.periods_per_year == 365
    assert np.allclose(crypto.mu / plain.mu, 365 / 252, rtol=1e-12)
    assert np.allclose(crypto.cov / plain.cov, 365 / 252, rtol=1e-12)
    volatility = np.sqrt(np.diag(crypto.cov)) / np.sqrt(np.diag(plain.cov))
    assert np.allclose(volatility, np.sqrt(365 / 252), rtol=1e-12)
    # The numbers themselves, by hand from the daily returns.
    values = (crypto_prices / crypto_prices.shift(1) - 1).iloc[1:].to_numpy()
    assert np.allclose(crypto.mu, values.mean(axis=0) * 365)
    assert np.allclose(np.sqrt(np.diag(crypto.cov)), values.std(axis=0, ddof=1) * np.sqrt(365))
    shrunk = build_inputs(crypto_prices, 0.04, 1.0, "ledoit_wolf", asset_types=CRYPTO_TYPES)
    assert shrunk.periods_per_year == 365
    assert np.allclose(shrunk.cov, LedoitWolf().fit(values).covariance_ * 365)
    # Everything computed from the inputs inherits the factor: the same weights (scaling the
    # covariance does not move minimum variance), a volatility larger by sqrt(365 / 252).
    ours, theirs = run_all(crypto).results[1], run_all(plain).results[1]
    assert ours.key == "min_variance" and np.allclose(ours.weights, theirs.weights, atol=1e-6)
    assert ours.volatility / theirs.volatility == pytest.approx(np.sqrt(365 / 252), rel=1e-6)


@pytest.mark.parametrize(
    "asset_types",
    [
        None,
        {},
        {"BTC-USD": "cryptocurrency"},  # ETH-USD is a column with no type
        {"BTC-USD": "cryptocurrency", "ETH-USD": "unknown"},
        {"BTC-USD": "cryptocurrency", "ETH-USD": "equity"},
        CRYPTO_TYPES | {"AAPL": "equity"},  # a type for a ticker that is not a column
        {"AAPL": "equity", "MSFT": "equity"},  # types for other tickers altogether
    ],
)
def test_build_inputs_uses_252_unless_every_column_is_confirmed_crypto(crypto_prices, asset_types):
    plain = build_inputs(crypto_prices, rf=0.04, max_weight=1.0)
    inputs = build_inputs(crypto_prices, rf=0.04, max_weight=1.0, asset_types=asset_types)
    assert inputs.periods_per_year == 252
    pd.testing.assert_series_equal(inputs.mu, plain.mu, check_exact=True)
    pd.testing.assert_frame_equal(inputs.cov, plain.cov, check_exact=True)


def test_build_inputs_with_an_extra_crypto_type_is_still_all_crypto(crypto_prices):
    extra = CRYPTO_TYPES | {"SOL-USD": "cryptocurrency"}
    inputs = build_inputs(crypto_prices, rf=0.04, max_weight=1.0, asset_types=extra)
    assert inputs.periods_per_year == 365


def test_a_mixed_selection_and_the_saved_example_stay_at_252(snapshot_prices):
    # The saved example as the data layer describes it: every asset an "equity".
    stocks = {ticker: "equity" for ticker in snapshot_prices.columns}
    plain = build_inputs(snapshot_prices, rf=0.04, max_weight=0.30)
    typed = build_inputs(snapshot_prices, rf=0.04, max_weight=0.30, asset_types=stocks)
    mixed = build_inputs(
        snapshot_prices, rf=0.04, max_weight=0.30, asset_types=stocks | {"AAPL": "cryptocurrency"}
    )
    for inputs in (typed, mixed):
        assert inputs.periods_per_year == 252
        pd.testing.assert_series_equal(inputs.mu, plain.mu, check_exact=True)
        pd.testing.assert_frame_equal(inputs.cov, plain.cov, check_exact=True)


def test_the_default_is_252_periods_a_year(snapshot_prices):
    # The figures this default gives on the example, as reviewed before the annualization rule,
    # are pinned in tests/test_example_figures.py.
    assert Inputs.__dataclass_fields__["periods_per_year"].default == 252
    inputs = build_inputs(snapshot_prices, rf=0.04, max_weight=0.30)
    assert inputs.periods_per_year == 252
    returns = daily_returns(snapshot_prices)
    assert np.allclose(inputs.mu, returns.mean() * 252, rtol=1e-12, atol=0)
    assert np.allclose(inputs.cov, returns.cov() * 252, rtol=1e-12, atol=0)
    # Inputs built by hand, without the new field, are 252 too.
    assert Inputs(inputs.mu, inputs.cov, 0.04, 0.30).periods_per_year == 252


def test_asset_statistics_follow_the_factor_of_the_inputs(crypto_prices):
    returns = daily_returns(crypto_prices)
    inputs = build_inputs(crypto_prices, rf=0.04, max_weight=1.0, asset_types=CRYPTO_TYPES)
    stats = asset_statistics(returns, rf=0.04, periods_per_year=inputs.periods_per_year)
    assert np.allclose(stats["mean"], inputs.mu, rtol=1e-12)
    assert np.allclose(stats["std"] ** 2, np.diag(inputs.cov), rtol=1e-12)
    assert np.allclose(stats["sharpe"], (inputs.mu - 0.04) / np.sqrt(np.diag(inputs.cov)))
    # The single-day figures are not annualized: the same with either factor.
    default = asset_statistics(returns, rf=0.04, periods_per_year=TRADING_DAYS)
    pd.testing.assert_frame_equal(stats[["min", "max"]], default[["min", "max"]], check_exact=True)
    assert np.allclose(stats["mean"] / default["mean"], 365 / 252)
    assert np.allclose(stats["std"] / default["std"], np.sqrt(365 / 252))


def test_one_day_var_and_cvar_do_not_depend_on_the_factor(crypto_prices):
    returns = daily_returns(crypto_prices)
    tails = []
    for asset_types in (None, CRYPTO_TYPES):
        inputs = build_inputs(crypto_prices, rf=0.04, max_weight=1.0, asset_types=asset_types)
        weights = pd.Series(0.5, index=inputs.mu.index)  # equal weight, whatever the factor
        tails.append(historical_var_cvar(returns, weights))
    assert tails[0] == tails[1]
    portfolio = returns.to_numpy() @ np.array([0.5, 0.5])
    assert tails[0][0] == pytest.approx(-np.quantile(portfolio, 0.05))


def test_the_volatility_floor_is_annualized_with_the_same_factor():
    # MIN_VOLATILITY is annual: 6.3e-7 a day with 252 periods, 5.2e-7 a day with 365. An asset
    # moving 5.8e-7 a day sits between the two.
    index = pd.date_range("2025-01-01", periods=400, freq="D")
    rng = np.random.default_rng(1)
    steps = np.where(np.arange(400) % 2 == 0, 1.0, -1.0)
    prices = pd.DataFrame(
        {
            "BTC-USD": 100 * np.cumprod(1 + rng.normal(0, 0.03, 400)),
            "STILL-USD": np.cumprod(1 + 5.8e-7 * steps),
        },
        index=index,
    )
    assert 5.8e-7 * np.sqrt(252) < MIN_VOLATILITY < 5.8e-7 * np.sqrt(365)
    with pytest.raises(InputError, match="for STILL-USD in this period"):
        build_inputs(prices, rf=0.04, max_weight=1.0)
    types = {"BTC-USD": "cryptocurrency", "STILL-USD": "cryptocurrency"}
    assert build_inputs(prices, 0.04, 1.0, asset_types=types).periods_per_year == 365


def test_minimum_history_and_the_short_period_note_ignore_the_factor(crypto_prices):
    with pytest.raises(InputError, match="at least 60 daily returns are needed"):
        build_inputs(crypto_prices.iloc[:60], 0.04, 1.0, asset_types=CRYPTO_TYPES)
    build_inputs(crypto_prices.iloc[:61], 0.04, 1.0, asset_types=CRYPTO_TYPES)
    assert short_period_note(daily_returns(crypto_prices)) is None  # 399 days
    assert short_period_note(daily_returns(crypto_prices.iloc[:300])) is not None


def test_annualization_note_takes_its_number_from_the_factor():
    assert annualization_note(252) == (
        "Returns are daily simple returns, annualized with 252 trading days."
    )
    assert annualization_note(365) == (
        "Returns are daily simple returns, annualized with 365 days, because every asset here "
        "is a cryptocurrency, which trades every day."
    )
    assert set(ANNUALIZATION_NOTES) == {TRADING_DAYS, CALENDAR_DAYS}
    for text in ANNUALIZATION_NOTES.values():
        assert not any(character.isdigit() for character in text) and "—" not in text


def test_no_other_252_or_365_in_the_package():
    # The two numbers are written once, in estimators.py; everything else reads the factor.
    # Numbers in the code are looked at, not comments or docstrings.
    import tokenize

    package = Path(__file__).parents[1] / "src" / "optimizer"
    found = []
    for path in sorted(package.rglob("*.py")):
        with path.open("rb") as source:
            for token in tokenize.tokenize(source.readline):
                if token.type == tokenize.NUMBER and token.string in ("252", "365"):
                    found.append((path.name, token.line.split("#")[0].strip()))
    assert found == [
        ("estimators.py", "TRADING_DAYS = 252"),
        ("estimators.py", "CALENDAR_DAYS = 365"),
    ]


# --- metrics --------------------------------------------------------------------------------


def test_portfolio_result_by_hand(hand):
    inputs, weights = hand
    result = portfolio_result("equal_weight", weights, inputs, note="a note")
    variance = 0.36 * 0.04 + 0.16 * 0.09 + 2 * 0.6 * 0.4 * 0.015  # 0.036
    assert result.key == "equal_weight" and result.note == "a note"
    pd.testing.assert_series_equal(result.weights, weights)
    assert result.expected_return == pytest.approx(0.6 * 0.08 + 0.4 * 0.12)
    assert result.volatility == pytest.approx(np.sqrt(variance))
    assert result.sharpe == pytest.approx((0.096 - 0.02) / np.sqrt(0.036))
    assert result.effective_n == pytest.approx(1 / (0.36 + 0.16))
    assert result.max_weight == pytest.approx(0.6)
    assert result.top3_weight == pytest.approx(1.0)
    share_a = 0.6 * (0.6 * 0.04 + 0.4 * 0.015) / variance
    assert np.allclose(result.risk_contribution, [share_a, 1 - share_a])
    assert result.risk_contribution.sum() == pytest.approx(1.0)


def test_concentration_metrics():
    names = list("ABCDE")
    cov = pd.DataFrame(np.eye(5) * 0.04, index=names, columns=names)
    inputs = Inputs(mu=pd.Series(0.05, index=names), cov=cov, rf=0.0, max_weight=1.0)
    equal = portfolio_result("x", pd.Series(0.2, index=names), inputs)
    assert equal.effective_n == pytest.approx(5.0)
    assert equal.top3_weight == pytest.approx(0.6)
    tilted = portfolio_result("x", pd.Series([0.05, 0.4, 0.1, 0.3, 0.15], index=names), inputs)
    assert tilted.max_weight == pytest.approx(0.4)
    assert tilted.top3_weight == pytest.approx(0.85)
    single = portfolio_result("x", pd.Series([1.0, 0, 0, 0, 0], index=names), inputs)
    assert single.effective_n == pytest.approx(1.0)
    assert np.allclose(single.risk_contribution, [1, 0, 0, 0, 0])


def test_correlation(hand):
    inputs, _ = hand
    corr = correlation(inputs.cov)
    assert np.allclose(np.diag(corr), 1.0)
    assert corr.loc["A", "B"] == pytest.approx(0.015 / (0.2 * 0.3))
    assert list(corr.index) == list(corr.columns) == ["A", "B"]


def test_risk_contribution_sums_to_one(prices):
    inputs = build_inputs(prices, rf=0.0, max_weight=1.0)
    weights = pd.Series([0.1, 0.2, 0.3, 0.4], index=prices.columns)
    shares = risk_contribution(weights, inputs.cov)
    assert shares.sum() == pytest.approx(1.0)
    assert list(shares.index) == list(prices.columns)


def test_run_all_on_the_fixture(prices):
    # Q1 2020: only MSFT gained, and at 40% each the best portfolio still loses to the
    # risk-free rate, so maximum Sharpe has no answer and says so.
    inputs = build_inputs(prices, rf=0.01, max_weight=0.4)
    assert (inputs.mu > inputs.rf).sum() == 1
    run = run_all(inputs)
    assert [r.key for r in run.results] == [k for k in KEYS if k != "max_sharpe"]
    assert "risk-free rate of 1.00%" in run.failures["max_sharpe"]
    for result in run.results:
        assert abs(result.weights.sum() - 1) < 1e-8
        assert result.weights.max() <= 0.4 + 1e-8
        assert result.risk_contribution.sum() == pytest.approx(1.0)
        assert result.max_weight == pytest.approx(result.weights.max())
    # Without the cap all five come back, in the fixed order.
    inputs.max_weight = 1.0
    run = run_all(inputs)
    assert [r.key for r in run.results] == KEYS and run.failures == {}
    by_key = {r.key: r for r in run.results}
    assert "historical average returns" in by_key["max_sharpe"].note
    assert by_key["equal_weight"].note is None


def test_historical_var_cvar_by_hand():
    # 101 days: losses of 6% down to 1% on the six worst days, +1% on the other 95. The 5%
    # quantile of 101 values is exactly the sixth worst day, a loss of 1%.
    daily = np.array([-0.06, -0.05, -0.04, -0.03, -0.02, -0.01] + [0.01] * 95)
    returns = pd.DataFrame({"A": daily, "B": 0.0})
    var, cvar = historical_var_cvar(returns, pd.Series([1.0, 0.0], index=["A", "B"]))
    assert var == pytest.approx(0.01)
    # The day that equals the quantile counts: mean of the six losses, not of the worst five.
    assert cvar == pytest.approx(0.035)
    # Half the weight, half the loss.
    half_var, half_cvar = historical_var_cvar(returns, pd.Series([0.5, 0.5], index=["A", "B"]))
    assert half_var == pytest.approx(0.005) and half_cvar == pytest.approx(0.0175)


def test_historical_var_cvar_uses_the_weighted_daily_returns(prices):
    returns = daily_returns(prices)
    weights = pd.Series([0.4, 0.3, 0.2, 0.1], index=["KO", "JNJ", "MSFT", "AAPL"])
    portfolio = sum(weights[t] * returns[t] for t in weights.index).to_numpy()
    var, cvar = historical_var_cvar(returns, weights, level=0.95)
    assert var == pytest.approx(-np.quantile(portfolio, 0.05))
    assert cvar == pytest.approx(-portfolio[portfolio <= np.quantile(portfolio, 0.05)].mean())
    assert cvar >= var > 0


# --- inputs that must be refused (review Q2, Q3, Q4) -----------------------------------------


@pytest.fixture
def snapshot_prices():
    return pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]


def test_build_inputs_refuses_an_asset_with_zero_volatility(snapshot_prices):
    prices = snapshot_prices[["AAPL", "MSFT", "KO"]].assign(CASH=1.0)
    with pytest.raises(InputError) as caught:
        build_inputs(prices, rf=0.04, max_weight=1.0)
    assert str(caught.value) == (
        "No day-to-day price variation for CASH in this period: an asset with zero volatility "
        "cannot be used. Remove it or choose another period."
    )
    # Two of them, and a price that grows by exactly the same factor every day.
    prices = prices.assign(FLAT=5.0, STEADY=1.0001 ** np.arange(len(prices)))
    with pytest.raises(InputError, match="for CASH, FLAT, STEADY in this period"):
        build_inputs(prices, rf=0.04, max_weight=1.0)
    # A nearly constant asset is fine: only zero volatility is undefined.
    calm = snapshot_prices[["AAPL", "MSFT"]].assign(
        CALM=(1 + 1e-4 * np.sin(np.arange(len(prices)))).cumprod()
    )
    run = run_all(build_inputs(calm, rf=0.04, max_weight=1.0))
    assert "inverse_volatility" not in run.failures


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
def test_run_all_never_returns_a_result_that_is_not_finite(snapshot_prices):
    # Inputs built by hand, so the refusal in build_inputs is not in the way.
    returns = daily_returns(snapshot_prices[["AAPL", "MSFT", "KO"]]).assign(CASH=0.0)
    for cap in (1.0, 0.4):
        inputs = Inputs(
            mu=expected_returns(returns), cov=sample_covariance(returns), rf=0.04, max_weight=cap
        )
        run = run_all(inputs)
        assert len(run.results) + len(run.failures) == 5
        for result in run.results:
            numbers = [result.expected_return, result.volatility, result.sharpe]
            numbers += [result.effective_n, result.max_weight, result.top3_weight]
            assert np.isfinite(numbers).all(), result.key
            assert np.isfinite(result.weights).all(), result.key
            assert np.isfinite(result.risk_contribution).all(), result.key
            assert abs(result.weights.sum() - 1) < 1e-8
        assert "inverse_volatility" in run.failures and "equal_weight" not in run.failures
        for reason in run.failures.values():
            assert "nan" not in reason.lower() and reason.endswith(".")


def test_portfolio_result_aligns_weights_by_label(hand):
    inputs, weights = hand
    straight = portfolio_result("x", weights, inputs)
    reversed_order = portfolio_result("x", weights[["B", "A"]], inputs)
    assert reversed_order.expected_return == pytest.approx(straight.expected_return)
    assert reversed_order.volatility == pytest.approx(straight.volatility)
    assert reversed_order.sharpe == pytest.approx(straight.sharpe)
    assert list(reversed_order.weights.index) == ["A", "B"]
    pd.testing.assert_series_equal(reversed_order.risk_contribution, straight.risk_contribution)
    pd.testing.assert_series_equal(
        risk_contribution(weights[["B", "A"]], inputs.cov), straight.risk_contribution
    )


def test_portfolio_result_refuses_weights_for_other_assets(hand):
    inputs, _ = hand
    with pytest.raises(ValueError, match="same assets"):
        portfolio_result("x", pd.Series([0.6, 0.4], index=["A", "C"]), inputs)
    with pytest.raises(ValueError, match="same assets"):
        risk_contribution(pd.Series([1.0], index=["A"]), inputs.cov)


def test_build_inputs_refuses_too_few_observations(snapshot_prices):
    for rows in (1, 2, 4, 6, 60):
        with pytest.raises(InputError, match="at least 60 daily returns are needed"):
            build_inputs(snapshot_prices.iloc[-rows:], rf=0.04, max_weight=1.0)
    with pytest.raises(InputError) as caught:
        build_inputs(snapshot_prices.iloc[-2:], rf=0.04, max_weight=1.0)
    assert str(caught.value) == (
        "This period has 1 daily return, and at least 60 daily returns are needed for "
        "10 assets. Choose a longer period."
    )
    inputs = build_inputs(snapshot_prices.iloc[-61:], rf=0.04, max_weight=1.0)  # 60 returns
    assert np.isfinite(inputs.cov.to_numpy()).all()
    assert MIN_RETURNS == 60 and MIN_RETURNS_PER_ASSET == 2


def test_build_inputs_needs_twice_as_many_returns_as_assets(snapshot_prices):
    # 40 assets (the ten stocks four times, each copy with its own small noise): 80 returns.
    rng = np.random.default_rng(0)
    wide = pd.concat(
        [
            snapshot_prices.mul(1 + 0.01 * rng.normal(size=snapshot_prices.shape)).add_suffix(k)
            for k in "abcd"
        ],
        axis=1,
    )
    with pytest.raises(InputError, match="at least 80 daily returns are needed for 40 assets"):
        build_inputs(wide.iloc[-80:], rf=0.04, max_weight=1.0)
    inputs = build_inputs(wide.iloc[-81:], rf=0.04, max_weight=1.0)
    assert np.linalg.eigvalsh(inputs.cov.to_numpy()).min() > 0


# --- every PortfolioResult is a valid portfolio (change review N3) --------------------------


@pytest.mark.parametrize(
    "weights",
    [[0.5, 0.4], [1.2, -0.2], [0.8, 0.2], [np.nan, 1.0], [np.inf, 0.0]],
    ids=["sum 0.9", "negative", "above the cap", "nan", "inf"],
)
def test_portfolio_result_refuses_weights_that_are_not_a_portfolio(hand, weights):
    inputs, _ = hand
    inputs.max_weight = 0.7
    with pytest.raises(OptimizationError, match="do not add up to 100%"):
        portfolio_result("x", pd.Series(weights, index=["A", "B"]), inputs)
    portfolio_result("x", pd.Series([0.7, 0.3], index=["A", "B"]), inputs)  # at the cap: fine


def test_portfolio_result_refuses_a_portfolio_without_volatility(hand):
    inputs, _ = hand
    all_in_a = pd.Series([1.0, 0.0], index=["A", "B"])
    for variance in (0.0, (MIN_VOLATILITY / 2) ** 2):
        inputs.cov.loc["A", "A"] = variance
        inputs.cov.loc["A", "B"] = inputs.cov.loc["B", "A"] = 0.0
        with pytest.raises(OptimizationError, match="undefined"):
            portfolio_result("x", all_in_a, inputs)
    inputs.cov.loc["A", "A"] = (MIN_VOLATILITY * 2) ** 2
    result = portfolio_result("x", all_in_a, inputs)
    assert result.volatility == pytest.approx(2e-5) and np.isfinite(result.sharpe)
    assert MIN_VOLATILITY == 1e-5


def test_build_inputs_volatility_floor_is_the_same_one(snapshot_prices):
    # An asset is refused below the same annualized volatility as a portfolio.
    steps = np.where(np.arange(len(snapshot_prices)) % 2 == 0, 1.0, -1.0)
    for daily, accepted in ((2e-7, False), (2e-6, True)):
        prices = snapshot_prices[["AAPL", "MSFT"]].assign(STILL=np.cumprod(1 + daily * steps))
        assert daily * np.sqrt(252) < MIN_VOLATILITY or accepted
        if accepted:
            build_inputs(prices, rf=0.04, max_weight=1.0)
        else:
            with pytest.raises(InputError, match="for STILL in this period"):
                build_inputs(prices, rf=0.04, max_weight=1.0)


# --- short period warning (owner decision) --------------------------------------------------


def dated(first, last, freq="B"):
    """Daily returns (values do not matter) on business days or on every day."""
    return pd.DataFrame({"A": 0.0}, index=pd.date_range(first, last, freq=freq))


def test_short_period_note_measures_the_dates_not_the_count():
    note = "Short period: results are less reliable."
    assert SHORT_PERIOD_DAYS == 350
    # Both sides of the threshold: 349 and 350 days from the first to the last return.
    assert short_period_note(dated("2025-01-01", "2025-12-16", "D")) == note
    assert short_period_note(dated("2025-01-01", "2025-12-17", "D")) is None
    # An asset that trades every day: nine months is short although it has 273 returns...
    nine_months = dated("2025-01-01", "2025-09-30", "D")
    assert len(nine_months) == 273 and short_period_note(nine_months) == note
    # ...and a full year of stocks that lost twenty dates in the data layer is not short.
    year = dated("2025-01-02", "2025-12-31")
    thinned = year.drop(year.index[20:220:10])
    assert len(thinned) == 240 and short_period_note(thinned) is None
    assert short_period_note(year.iloc[:0]) == note  # no returns at all


@pytest.mark.parametrize("calendar", ["stocks", "every day"])
def test_short_period_note_one_year_is_not_short_and_eleven_months_is(calendar):
    # Every fifth calendar day of nine years as the end date; the returns start on the second
    # price date of the window, as daily_returns gives them.
    dates = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).index
    if calendar == "every day":
        dates = pd.date_range(dates[0], dates[-1])
    for end in pd.date_range(dates[0] + pd.DateOffset(months=13), dates[-1])[::5]:
        for back in (pd.DateOffset(years=1), pd.Timedelta(days=364)):
            window = dates[(dates >= end - back) & (dates <= end)]
            assert short_period_note(pd.DataFrame(index=window[1:])) is None, end
        window = dates[(dates >= end - pd.DateOffset(months=11)) & (dates <= end)]
        assert short_period_note(pd.DataFrame(index=window[1:])) is not None, end


def test_short_period_note_on_the_snapshot(snapshot_prices):
    returns = daily_returns(snapshot_prices)
    assert short_period_note(returns) is None
    assert short_period_note(returns.iloc[-240:]) == "Short period: results are less reliable."


# --- gaps listed in the review (S5) ----------------------------------------------------------


def test_portfolio_result_refuses_a_negative_weight_under_the_cap(hand):
    inputs, _ = hand
    inputs.max_weight = 1.5  # so that only the lower bound is broken
    with pytest.raises(OptimizationError, match="do not add up to 100%"):
        portfolio_result("x", pd.Series([1.2, -0.2], index=["A", "B"]), inputs)


@pytest.mark.parametrize("field", ["rf", "mu", "cov"])
def test_portfolio_result_refuses_inputs_that_are_not_finite(hand, field):
    inputs, weights = hand
    if field == "rf":
        inputs.rf = np.nan
    elif field == "mu":
        inputs.mu.iloc[0] = np.inf
    else:
        inputs.cov.iloc[0, 1] = inputs.cov.iloc[1, 0] = np.nan
    with pytest.raises(OptimizationError, match="undefined"):
        portfolio_result("x", weights, inputs)


# --- per-asset statistics for the Data tab (owner decisions of 2 Dec) ---------------------------


def test_asset_statistics_need_the_periods_per_year(prices):
    with pytest.raises(TypeError):
        asset_statistics(daily_returns(prices), rf=0.02)


def test_coefficient_of_variation_is_not_available_unless_the_mean_is_positive():
    returns = pd.DataFrame(
        {"up": [0.01, 0.03, -0.01], "flat": [0.01, -0.02, 0.01], "down": [-0.02, 0.01, -0.02]}
    )
    stats = asset_statistics(returns, rf=0.0, periods_per_year=TRADING_DAYS)
    up = returns["up"]
    expected = up.std(ddof=1) * np.sqrt(252) / (up.mean() * 252)
    assert stats.loc["up", "cv"] == pytest.approx(expected)
    assert np.isnan(stats.loc["flat", "cv"]) and np.isnan(stats.loc["down", "cv"])
    # The other columns are still there for every asset.
    assert stats.drop(columns="cv").notna().all().all()


def test_asset_statistics_use_the_sample_volatility_whatever_the_estimator(snapshot_prices):
    returns = daily_returns(snapshot_prices)
    stats = asset_statistics(returns, rf=0.04, periods_per_year=TRADING_DAYS)
    shrunk = build_inputs(snapshot_prices, rf=0.04, max_weight=1.0, covariance="ledoit_wolf")
    assert np.allclose(stats["std"], returns.std(ddof=1) * np.sqrt(252), rtol=1e-12, atol=0)
    assert not np.allclose(stats["std"] ** 2, np.diag(shrunk.cov), rtol=1e-6, atol=0)


# --- portfolio returns, growth of 1 USD, maximum drawdown --------------------------------------


def test_portfolio_returns_by_hand():
    returns = pd.DataFrame(
        {"A": [0.10, -0.05], "B": [0.00, 0.05]}, index=pd.to_datetime(["2024-01-02", "2024-01-03"])
    )
    out = portfolio_returns(returns, pd.Series({"B": 0.25, "A": 0.75}))  # order does not matter
    assert list(out.index) == list(returns.index)
    assert out.to_numpy() == pytest.approx([0.075, -0.025], abs=1e-15)


def test_portfolio_returns_on_the_fixture_are_the_weighted_sum(prices):
    returns = daily_returns(prices)
    weights = pd.Series([0.4, 0.3, 0.2, 0.1], index=prices.columns)
    expected = sum(weights[t] * returns[t] for t in prices.columns)
    assert np.allclose(portfolio_returns(returns, weights), expected, rtol=1e-12, atol=1e-15)


def test_var_and_cvar_rest_on_the_same_portfolio_returns(prices):
    returns = daily_returns(prices)
    weights = pd.Series(0.25, index=prices.columns)
    series = portfolio_returns(returns, weights).to_numpy()
    cutoff = np.quantile(series, 1 - 0.95)
    var, cvar = historical_var_cvar(returns, weights)
    assert var == -cutoff and cvar == -series[series <= cutoff].mean()


def test_growth_of_one_by_hand():
    prices = pd.DataFrame(
        {"A": [100.0, 110.0, 99.0]},
        index=pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]),
    )
    growth = growth_of_one(prices, pd.Series({"A": 1.0}))
    assert list(growth.index) == list(prices.index)
    assert growth.iloc[0] == 1.0
    assert growth.to_numpy() == pytest.approx([1.0, 1.1, 0.99], abs=1e-15)
    assert growth.iloc[-1] == pytest.approx(0.99)  # the ending value; +10% then -10%


def test_growth_of_one_on_the_fixture_is_a_portfolio_rebalanced_daily(prices):
    """Independent computation: walk the days, sell everything at each close and buy the
    same weights again; the value of the holdings is the growth of 1 USD."""
    weights = pd.Series([0.4, 0.3, 0.2, 0.1], index=prices.columns)
    values = [1.0]
    for today, yesterday in zip(prices.to_numpy()[1:], prices.to_numpy()[:-1], strict=True):
        shares = values[-1] * weights.to_numpy() / yesterday
        values.append(float(shares @ today))
    growth = growth_of_one(prices, weights)
    assert growth.iloc[0] == 1.0
    assert np.allclose(growth.to_numpy(), values, rtol=1e-12, atol=0)


def test_growth_of_one_asset_is_its_price_relative(prices):
    weights = pd.Series([0.0, 1.0, 0.0, 0.0], index=prices.columns)
    expected = prices["MSFT"] / prices["MSFT"].iloc[0]
    assert np.allclose(growth_of_one(prices, weights), expected, rtol=1e-12, atol=0)


def test_growth_of_cash_by_hand():
    days = pd.date_range("2024-01-01", periods=4, freq="D")
    prices = pd.DataFrame({"A": [1.0, 2.0, 3.0, 4.0]}, index=days)
    cash = growth_of_cash(prices, 0.10, 2)
    assert list(cash.index) == list(days)
    assert cash.to_numpy() == pytest.approx([1.0, 1.05, 1.1025, 1.157625], abs=1e-15)
    # A year of daily returns at the annualization factor: cash averages exactly the rate, and
    # compounds to a little more; its growth per year is that compounded rate.
    year = pd.DataFrame({"A": 1.0}, index=pd.date_range("2024-01-01", periods=TRADING_DAYS + 1))
    cash = growth_of_cash(year, 0.0415, TRADING_DAYS)
    assert cash.iloc[-1] == pytest.approx((1 + 0.0415 / TRADING_DAYS) ** TRADING_DAYS)
    assert growth_per_year(cash, TRADING_DAYS) == pytest.approx(cash.iloc[-1] - 1)
    assert growth_of_cash(year, 0.0, TRADING_DAYS).eq(1.0).all()


def test_growth_per_year_by_hand():
    days = pd.date_range("2024-01-01", periods=3, freq="D")
    assert growth_per_year(pd.Series([1.0, 1.5, 0.75], index=days), 2) == pytest.approx(-0.25)
    assert growth_per_year(pd.Series([1.0, 1.1, 1.21], index=days), 1) == pytest.approx(0.10)
    # A year is periods_per_year daily returns: 252 for stocks, 365 for crypto alone.
    one_year = pd.Series(np.linspace(1.0, 1.1, TRADING_DAYS + 1))
    assert growth_per_year(one_year, TRADING_DAYS) == pytest.approx(0.10)
    two_years = pd.Series(np.linspace(1.0, 1.21, 2 * TRADING_DAYS + 1))
    assert growth_per_year(two_years, TRADING_DAYS) == pytest.approx(0.10)
    half_year = pd.Series(np.linspace(1.0, 1.5, CALENDAR_DAYS // 2 + 1))
    assert growth_per_year(half_year, CALENDAR_DAYS) == pytest.approx(1.5 ** (365 / 182) - 1)
    assert growth_per_year(pd.Series([2.0, 3.0, 2.2]), 2) == pytest.approx(0.1)  # from W_0


def test_growth_per_year_is_negative_while_the_average_return_is_positive():
    # By hand: +60% then -50%, again and again. The average daily return is +5%, but each
    # pair of days turns 1 USD into 0.80 USD.
    steps = np.tile([1.6, 0.5], TRADING_DAYS // 2)
    prices = pd.DataFrame(
        {"A": np.concatenate([[100.0], 100.0 * np.cumprod(steps)])},
        index=pd.date_range("2024-01-01", periods=TRADING_DAYS + 1, freq="D"),
    )
    weights = pd.Series({"A": 1.0})
    mu = build_inputs(prices, 0.0, 1.0).mu["A"]
    assert mu == pytest.approx(0.05 * TRADING_DAYS)
    rate = growth_per_year(growth_of_one(prices, weights), TRADING_DAYS)
    assert rate == pytest.approx(0.8 ** (TRADING_DAYS / 2) - 1) and rate < 0


def test_growth_per_year_below_cash_on_the_saved_prices():
    """A case from the saved prices (merge H, T03, case S1): Maximum Sharpe averaged above
    cash, yet compounded to a loss over the year."""
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
    prices = prices.loc["2019-11-27":"2020-11-27", ["JNJ", "JPM", "KO", "XOM"]]
    inputs = build_inputs(prices, 0.0415, 0.30)
    best = next(r for r in run_all(inputs).results if r.key == "max_sharpe")
    rate = growth_per_year(growth_of_one(prices, best.weights), inputs.periods_per_year)
    assert best.expected_return > inputs.rf > 0 > rate


def test_growth_per_year_on_the_example():
    """Each method on the example: the compound rate from the daily returns computed another
    way (the mean of their logarithms), and below the average daily return compounded over a
    year, as it must be with any swings at all (the geometric mean is below the arithmetic).
    It need not be below the average return itself, which is annualized without compounding
    (the daily mean times 252): on the example it is above it for all five methods."""
    data = saved_prices(DEFAULT_PRESET, 5)
    inputs = build_inputs(data.prices, 0.0415, 0.30)
    returns = daily_returns(data.prices)
    for result in run_all(inputs).results:
        rate = growth_per_year(growth_of_one(data.prices, result.weights), TRADING_DAYS)
        logs = np.log1p(returns.to_numpy() @ result.weights.to_numpy())
        assert rate == pytest.approx(np.expm1(logs.mean() * TRADING_DAYS), rel=1e-10), result.key
        daily_mean = result.expected_return / TRADING_DAYS
        assert 0 < rate < (1 + daily_mean) ** TRADING_DAYS - 1, result.key


def test_the_methodology_says_the_figures_of_its_average_and_growth_example():
    """The paragraph on average return and growth is arithmetic typed into the document: the
    figures are computed here and the text must say them."""
    document = Path(__file__).parents[1] / "docs" / "methodology.md"
    text = " ".join(document.read_text(encoding="utf-8").split())
    prices = pd.DataFrame({"A": [100.0, 150.0, 75.0]})
    returns = daily_returns(prices)["A"]
    growth = growth_of_one(prices, pd.Series({"A": 1.0}))
    gain, loss = returns.iloc[0], -returns.iloc[1]
    said = (
        f"If a portfolio gains {gain:.0%} one year and loses {loss:.0%} the next, its average "
        f"return is {returns.mean():.0%}, but 1 USD became {growth.iloc[1]:.2f} USD and then "
        f"{growth.iloc[2]:.2f} USD."
    )
    assert said == (
        "If a portfolio gains 50% one year and loses 50% the next, its average return is 0%, "
        "but 1 USD became 1.50 USD and then 0.75 USD."
    )
    assert said in text


def wealth(values):
    """A growth series on consecutive calendar days from 1 Jan 2024."""
    return pd.Series(values, index=pd.date_range("2024-01-01", periods=len(values), freq="D"))


def day(i):
    return pd.Timestamp("2024-01-01") + pd.Timedelta(days=i)


def test_drawdown_by_hand_with_recovery():
    growth = wealth([1.0, 1.2, 0.9, 1.0, 1.25, 1.1])
    out = max_drawdown(growth)
    assert out.depth == pytest.approx(0.25)
    assert (out.peak_date, out.trough_date, out.recovery_date) == (day(1), day(2), day(4))
    assert out.recovered and out.duration_days == 3 and out.duration_calendar_days == 3


def test_drawdown_duration_counts_price_dates_and_calendar_days_apart():
    index = pd.to_datetime(["2024-01-05", "2024-01-08", "2024-01-09", "2024-01-10"])  # Fri..Wed
    out = max_drawdown(pd.Series([1.0, 0.8, 0.9, 1.0], index=index))
    assert out.peak_date == index[0] and out.recovery_date == index[3]
    assert out.duration_days == 3 and out.duration_calendar_days == 5


def test_drawdown_recovered_when_the_peak_is_reached_exactly():
    out = max_drawdown(wealth([1.0, 2.0, 1.0, 2.0]))
    assert out.recovered and out.recovery_date == day(3) and out.duration_days == 2


def test_no_drawdown_at_all():
    for values in ([1.0, 1.1, 1.2, 1.3], [1.0, 1.0, 1.0], [1.0]):
        out = max_drawdown(wealth(values))
        assert out == Drawdown(
            depth=0.0,
            peak_date=None,
            trough_date=None,
            recovery_date=None,
            recovered=True,
            duration_days=0,
            duration_calendar_days=0,
        )


def test_drawdown_at_the_last_date_is_not_yet_recovered():
    out = max_drawdown(wealth([1.0, 1.1, 0.88]))
    assert out.depth == pytest.approx(0.2)
    assert (out.peak_date, out.trough_date) == (day(1), day(2))
    assert not out.recovered
    assert out.recovery_date is None and out.duration_days is None
    assert out.duration_calendar_days is None


def test_drawdown_partly_regained_is_not_yet_recovered():
    out = max_drawdown(wealth([1.0, 2.0, 1.0, 1.5]))
    assert out.depth == 0.5 and out.trough_date == day(2) and not out.recovered


def test_drawdown_from_the_first_date():
    out = max_drawdown(wealth([1.0, 0.9, 1.05]))
    assert out.peak_date == day(0) and out.recovery_date == day(2)


def test_drawdown_ties_take_the_first_trough():
    # Two falls of exactly 50%: the first is reported.
    out = max_drawdown(wealth([1.0, 2.0, 1.0, 2.0, 1.0, 1.5]))
    assert (out.peak_date, out.trough_date, out.recovery_date) == (day(1), day(2), day(3))


def test_drawdown_peak_is_the_last_date_at_the_peak_value():
    # The fall starts after the last close at the peak, so the time under water starts there.
    out = max_drawdown(wealth([1.0, 2.0, 2.0, 1.0, 2.0]))
    assert out.peak_date == day(2) and out.duration_days == 2


def test_drawdown_is_the_deepest_fall_not_the_longest():
    out = max_drawdown(wealth([1.0, 0.95, 0.96, 0.97, 0.98, 0.99, 1.0, 2.0, 1.4, 2.1]))
    assert out.depth == pytest.approx(0.3)
    assert (out.peak_date, out.trough_date, out.recovery_date) == (day(7), day(8), day(9))


def brute_force_drawdown(growth):
    """Independent check: every pair of dates (i before j), the fall 1 - W_j / W_i; the deepest,
    the earliest trough on ties and the latest peak for that trough; the recovery is the first
    later date at or above the peak."""
    w = growth.to_numpy()
    n = len(w)
    falls = np.triu(1 - w[None, :] / w[:, None])  # [i, j], zero below the diagonal
    depth = falls.max()
    if depth <= 0:
        return 0.0, None, None, None
    trough = int(np.flatnonzero((falls == depth).any(axis=0))[0])
    peak = int(np.flatnonzero(falls[:, trough] == depth)[-1])
    later = [k for k in range(trough + 1, n) if w[k] >= w[peak]]
    return depth, peak, trough, (later[0] if later else None)


@pytest.mark.parametrize("weights", [[0.25, 0.25, 0.25, 0.25], [0.0, 0.0, 1.0, 0.0]])
def test_drawdown_on_the_fixture_matches_a_brute_force(prices, weights):
    growth = growth_of_one(prices, pd.Series(weights, index=prices.columns))
    depth, peak, trough, recovery = brute_force_drawdown(growth)
    out = max_drawdown(growth)
    assert out.depth == pytest.approx(depth, rel=1e-12)
    assert out.peak_date == growth.index[peak] and out.trough_date == growth.index[trough]
    assert recovery is None and not out.recovered  # the fixture ends in the March 2020 fall


def test_drawdown_on_the_saved_prices_matches_a_brute_force(snapshot_prices):
    seen = set()
    for ticker in snapshot_prices.columns:
        weights = pd.Series(0.0, index=snapshot_prices.columns)
        weights[ticker] = 1.0
        growth = growth_of_one(snapshot_prices, weights)
        depth, peak, trough, recovery = brute_force_drawdown(growth)
        out = max_drawdown(growth)
        assert out.depth == pytest.approx(depth, rel=1e-12), ticker
        assert out.peak_date == growth.index[peak], ticker
        assert out.trough_date == growth.index[trough], ticker
        if recovery is None:
            assert not out.recovered and out.duration_days is None, ticker
        else:
            assert out.recovery_date == growth.index[recovery], ticker
            assert out.duration_days == recovery - peak, ticker
            days = (growth.index[recovery] - growth.index[peak]).days
            assert out.duration_calendar_days == days, ticker
        seen.add(out.recovered)
    assert seen == {True, False}  # both cases occur in the saved prices
