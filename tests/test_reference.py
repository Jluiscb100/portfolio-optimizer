"""Cross-check against PyPortfolioOpt (dev dependency only) on the preset snapshot.

Stated tolerance: weights within 1e-4 (0.01 percentage points) of PyPortfolioOpt's, volatility
and Sharpe within 1e-6.
"""

import numpy as np
import pandas as pd
import pytest
from pypfopt import EfficientFrontier

from optimizer.data import DEFAULT_PRESET, SNAPSHOT_PATH
from optimizer.estimators import build_inputs
from optimizer.methods import MaxSharpe, MinVariance
from optimizer.metrics import portfolio_result, run_all

WEIGHT_TOL = 1e-4
VALUE_TOL = 1e-6
RF = 0.04
CAPS = [1.0, 0.30, 0.15, 0.10]
YEARS = [3, 5, 10]


def snapshot_inputs(years, cap, covariance="sample"):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
    start = prices.index[-1] - pd.DateOffset(years=years)
    return build_inputs(prices.loc[start:], RF, cap, covariance)


def reference(inputs):
    return EfficientFrontier(inputs.mu, inputs.cov, weight_bounds=(0, inputs.max_weight))


@pytest.mark.parametrize("cap", CAPS)
@pytest.mark.parametrize("years", YEARS)
@pytest.mark.parametrize("covariance", ["sample", "ledoit_wolf"])
def test_min_variance_matches_pyportfolioopt(years, cap, covariance):
    inputs = snapshot_inputs(years, cap, covariance)
    ours = portfolio_result("min_variance", MinVariance().weights(inputs), inputs)
    frontier = reference(inputs)
    theirs = pd.Series(frontier.min_volatility())
    _, their_vol, _ = frontier.portfolio_performance(risk_free_rate=RF)
    assert np.abs(ours.weights - theirs).max() < WEIGHT_TOL
    assert ours.volatility == pytest.approx(their_vol, abs=VALUE_TOL)


@pytest.mark.parametrize("cap", CAPS)
@pytest.mark.parametrize("years", YEARS)
@pytest.mark.parametrize("covariance", ["sample", "ledoit_wolf"])
def test_max_sharpe_matches_pyportfolioopt(years, cap, covariance):
    inputs = snapshot_inputs(years, cap, covariance)
    ours = portfolio_result("max_sharpe", MaxSharpe().weights(inputs), inputs)
    frontier = reference(inputs)
    theirs = pd.Series(frontier.max_sharpe(risk_free_rate=RF))
    _, _, their_sharpe = frontier.portfolio_performance(risk_free_rate=RF)
    assert np.abs(ours.weights - theirs).max() < WEIGHT_TOL
    assert ours.sharpe == pytest.approx(their_sharpe, abs=VALUE_TOL)


@pytest.mark.parametrize("cap", CAPS)
@pytest.mark.parametrize("years", YEARS)
def test_preset_runs_with_every_method(years, cap):
    inputs = snapshot_inputs(years, cap)
    assert sorted(inputs.mu.index) == sorted(DEFAULT_PRESET)
    run = run_all(inputs)
    assert run.failures == {} and len(run.results) == 5
    by_key = {r.key: r for r in run.results}
    for result in run.results:
        assert abs(result.weights.sum() - 1) < 1e-8
        assert result.weights.min() >= -1e-8 and result.weights.max() <= cap + 1e-8
        assert by_key["min_variance"].volatility <= result.volatility + 1e-9
        assert by_key["max_sharpe"].sharpe >= result.sharpe - 1e-9
    risk_parity = by_key["risk_parity"]
    if risk_parity.max_weight < cap - 1e-6:
        assert np.allclose(risk_parity.risk_contribution, 0.1, atol=1e-6)
        assert risk_parity.note is None
    else:
        assert "cannot be equal" in risk_parity.note
