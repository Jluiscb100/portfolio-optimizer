"""Properties of the five methods, on synthetic covariance matrices with fixed seeds."""

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import OptimizeResult, minimize

from optimizer.constraints import (
    InfeasibleCapError,
    bounds,
    cap_and_renormalize,
    check_cap,
    percent_down,
    percent_up,
)
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs, daily_returns
from optimizer.methods import (
    METHODS,
    EqualWeight,
    InverseVolatility,
    MaxSharpe,
    MinVariance,
    OptimizationError,
    RiskParity,
    risk_parity,
    solver,
)
from optimizer.metrics import portfolio_result, risk_contribution, run_all

KEYS = ["equal_weight", "min_variance", "max_sharpe", "risk_parity", "inverse_volatility"]
TOL = 1e-8  # constraints: sum to 1, long-only, cap


def make_inputs(n=6, seed=0, rf=0.02, cap=1.0, correlation=None):
    """Random but fixed inputs: vols 10% to 40%, a common factor, returns 3% to 15%."""
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    vol = rng.uniform(0.10, 0.40, n)
    if correlation is None:
        sample = rng.normal(size=(400, n)) + 0.6 * rng.normal(size=(400, 1))
        corr = np.corrcoef(sample, rowvar=False)
    else:
        corr = np.full((n, n), correlation) + (1 - correlation) * np.eye(n)
    cov = pd.DataFrame(corr * np.outer(vol, vol), index=names, columns=names)
    mu = pd.Series(rng.uniform(0.03, 0.15, n), index=names)
    return Inputs(mu=mu, cov=cov, rf=rf, max_weight=cap)


def random_feasible(n, cap, count, seed=1):
    """Random long-only portfolios that sum to 1 and respect the cap (rejection sampling)."""
    rng = np.random.default_rng(seed)
    w = rng.dirichlet(np.ones(n), size=count * 50)
    return w[w.max(axis=1) <= cap][:count]


def volatility(w, inputs):
    return np.sqrt(w @ inputs.cov.to_numpy() @ w)


def sharpe(w, inputs):
    return (w @ inputs.mu.to_numpy() - inputs.rf) / volatility(w, inputs)


# --- the contract ---------------------------------------------------------------------------


def test_methods_are_the_five_keys_in_fixed_order():
    assert [m.key for m in METHODS] == KEYS
    assert all(m.name and m.formula for m in METHODS)


@pytest.mark.parametrize("method", METHODS, ids=KEYS)
@pytest.mark.parametrize("cap", [1.0, 0.5, 0.30, 0.20])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_weights_sum_to_one_and_respect_the_cap(method, cap, seed):
    inputs = make_inputs(n=6, seed=seed, cap=cap)
    w = method.weights(inputs)
    assert list(w.index) == list(inputs.mu.index)
    assert abs(w.sum() - 1) < TOL
    assert w.min() >= -TOL
    assert w.max() <= cap + TOL


@pytest.mark.parametrize("method", METHODS, ids=KEYS)
@pytest.mark.parametrize("n", [2, 3, 7, 10, 49])
def test_cap_exactly_one_over_n_gives_equal_weights(method, n):
    inputs = make_inputs(n=n, seed=3, cap=1 / n)
    assert check_cap(n, 1 / n).feasible
    assert np.allclose(method.weights(inputs), 1 / n, atol=TOL)


@pytest.mark.parametrize("method", METHODS, ids=KEYS)
def test_infeasible_cap_raises(method):
    with pytest.raises(InfeasibleCapError):
        method.weights(make_inputs(n=5, cap=0.19))


def test_check_cap_reports_the_lowest_cap_that_works():
    check = check_cap(8, 0.10)
    assert not check.feasible
    assert check.min_cap == 1 / 8
    assert check.message == (
        "A cap of 10% cannot be met with 8 assets: the weights would add up to 80% at most. "
        "The lowest cap that works is 12.5% (1 divided by the number of assets)."
    )
    # T05: "a cap of" reads right before any figure, also those said with a vowel sound.
    for cap, n_assets, total in [(0.08, 10, "80%"), (0.11, 9, "99%"), (0.18, 5, "90%")]:
        assert check_cap(n_assets, cap).message.startswith(
            f"A cap of {cap:.0%} cannot be met with {n_assets} assets: the weights would add "
            f"up to {total} at most. "
        )
    assert "is 33.34% (" in check_cap(3, 0.30).message  # rounded up, never below 1/N
    # A cap just under 1/N: the cap is shown rounded down and the minimum rounded up, so the
    # sentence never says that X% fails and X% works.
    close = check_cap(7, 0.1428).message
    assert "A cap of 14.28%" in close and "99.96% at most" in close and "is 14.29% (" in close
    assert "A cap of 50% cannot be met with 1 asset:" in check_cap(1, 0.5).message
    assert "A cap of 29% cannot" in check_cap(3, 0.29).message  # no 28.99% from floating point
    ok = check_cap(8, 0.125)
    assert ok.feasible and ok.message is None
    assert check_cap(10, 0.1).feasible and check_cap(3, 1 / 3).feasible
    assert bounds(3, 0.4) == [(0.0, 0.4)] * 3
    assert bounds(3, 1.5) == [(0.0, 1.0)] * 3


def test_cap_and_renormalize():
    w = cap_and_renormalize(np.array([6.0, 3.0, 1.0]), 0.5)
    assert np.allclose(w, [0.5, 0.375, 0.125]) and w.sum() == pytest.approx(1.0, abs=1e-15)
    assert np.allclose(cap_and_renormalize(np.array([6.0, 3.0, 1.0]), 1.0), [0.6, 0.3, 0.1])
    # Only zero weights are left to take what the capped assets give up.
    w = cap_and_renormalize(np.array([0.5, 0.5, 0.0]), 0.4)
    assert np.allclose(w, [0.4, 0.4, 0.2])


def test_run_all_raises_on_an_infeasible_cap():
    with pytest.raises(InfeasibleCapError):
        run_all(make_inputs(n=5, cap=0.1))


# --- minimum variance -----------------------------------------------------------------------


@pytest.mark.parametrize("cap", [1.0, 0.30, 0.20])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_min_variance_has_the_lowest_volatility(cap, seed):
    inputs = make_inputs(n=6, seed=seed, cap=cap)
    run = run_all(inputs)
    by_key = {r.key: r.volatility for r in run.results}
    assert not run.failures
    assert all(by_key["min_variance"] <= v + 1e-9 for v in by_key.values())
    random_vols = [volatility(w, inputs) for w in random_feasible(6, cap, 2000)]
    assert by_key["min_variance"] <= min(random_vols) + 1e-9


def test_min_variance_two_assets_matches_the_closed_form():
    cov = pd.DataFrame([[0.04, 0.006], [0.006, 0.09]], index=["A", "B"], columns=["A", "B"])
    inputs = Inputs(mu=pd.Series([0.08, 0.10], index=["A", "B"]), cov=cov, rf=0.02, max_weight=1.0)
    w_a = (0.09 - 0.006) / (0.04 + 0.09 - 2 * 0.006)
    assert np.allclose(MinVariance().weights(inputs), [w_a, 1 - w_a], atol=1e-7)
    # With a cap below the free solution the cap binds and the rest goes to the other asset.
    inputs.max_weight = 0.6
    assert np.allclose(MinVariance().weights(inputs), [0.6, 0.4], atol=1e-7)


def test_min_variance_uncorrelated_assets_is_inverse_variance():
    inputs = make_inputs(n=5, seed=4, correlation=0.0)
    inverse_variance = 1 / np.diag(inputs.cov)
    expected = inverse_variance / inverse_variance.sum()
    assert np.allclose(MinVariance().weights(inputs), expected, atol=1e-6)


# --- maximum Sharpe -------------------------------------------------------------------------


@pytest.mark.parametrize("cap", [1.0, 0.30, 0.20])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_max_sharpe_has_the_highest_sharpe(cap, seed):
    inputs = make_inputs(n=6, seed=seed, cap=cap)
    run = run_all(inputs)
    by_key = {r.key: r.sharpe for r in run.results}
    assert all(by_key["max_sharpe"] >= s - 1e-9 for s in by_key.values())
    random_sharpes = [sharpe(w, inputs) for w in random_feasible(6, cap, 2000)]
    assert by_key["max_sharpe"] >= max(random_sharpes) - 1e-9


def test_max_sharpe_uncorrelated_assets_matches_the_closed_form():
    # Diagonal covariance: w proportional to (mu - rf) / variance, and nothing in an asset
    # whose expected return is below the risk-free rate.
    inputs = make_inputs(n=5, seed=5, correlation=0.0)
    inputs.mu.iloc[1] = inputs.rf - 0.03
    raw = np.clip(inputs.mu - inputs.rf, 0, None) / np.diag(inputs.cov)
    w = MaxSharpe().weights(inputs)
    assert w.iloc[1] < 1e-7
    assert np.allclose(w, raw / raw.sum(), atol=1e-6)


def test_max_sharpe_cap_can_force_an_asset_below_the_risk_free_rate():
    # Three assets, 40% cap: at least 20% must go to something, here the losing asset.
    inputs = make_inputs(n=3, seed=6, cap=0.40)
    inputs.mu.iloc[0] = inputs.rf - 0.05
    w = MaxSharpe().weights(inputs)
    assert abs(w.sum() - 1) < TOL and w.max() <= 0.40 + TOL
    assert w.iloc[0] == pytest.approx(0.20, abs=1e-6)
    best_random = max(sharpe(x, inputs) for x in random_feasible(3, 0.40, 2000))
    assert sharpe(w.to_numpy(), inputs) >= best_random - 1e-9


def test_max_sharpe_refuses_when_every_expected_return_is_below_the_risk_free_rate():
    inputs = make_inputs(n=5, seed=7, rf=0.20)
    with pytest.raises(OptimizationError, match="risk-free rate of 20.00%") as caught:
        MaxSharpe().weights(inputs)
    # The message is shown on screen, where the term is "average return", never "expected".
    assert str(caught.value) == (
        "No portfolio within the cap has an average return above the risk-free rate of 20.00%, "
        "so the Sharpe ratio cannot be maximized."
    )
    run = run_all(inputs)
    assert run.failures["max_sharpe"] == str(caught.value)
    assert [r.key for r in run.results] == [k for k in KEYS if k != "max_sharpe"]
    assert list(run.failures) == ["max_sharpe"]


def test_max_sharpe_single_asset_below_the_risk_free_rate_does_not_mention_the_cap():
    # With one asset the cap does not apply (the app passes 100%), so the reason must not cite it.
    inputs = make_inputs(n=1, seed=7, rf=0.20)
    with pytest.raises(OptimizationError) as caught:
        MaxSharpe().weights(inputs)
    assert str(caught.value) == (
        "The asset's average return is not above the risk-free rate of 20.00%, "
        "so the Sharpe ratio cannot be maximized."
    )


def test_max_sharpe_refuses_when_the_cap_leaves_no_portfolio_above_the_risk_free_rate():
    # One asset beats the risk-free rate, but at 25% each the best portfolio does not.
    names = ["A", "B", "C", "D"]
    cov = pd.DataFrame(np.diag([0.04, 0.05, 0.06, 0.07]), index=names, columns=names)
    mu = pd.Series([0.06, 0.01, 0.01, 0.01], index=names)
    with pytest.raises(OptimizationError):
        MaxSharpe().weights(Inputs(mu=mu, cov=cov, rf=0.04, max_weight=0.25))
    w = MaxSharpe().weights(Inputs(mu=mu, cov=cov, rf=0.04, max_weight=1.0))
    assert w["A"] == pytest.approx(1.0, abs=1e-7)


def test_max_sharpe_starts_from_a_portfolio_with_negative_excess_return():
    # Equal weights lose to the risk-free rate here; the answer must still be the global one.
    inputs = make_inputs(n=6, seed=8, rf=0.10)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.14]
    assert inputs.mu.mean() < inputs.rf
    w = MaxSharpe().weights(inputs)
    best_random = max(sharpe(x, inputs) for x in random_feasible(6, 1.0, 5000))
    assert sharpe(w.to_numpy(), inputs) >= best_random - 1e-9
    assert w["A5"] == pytest.approx(1.0, abs=1e-6)  # the only asset above the risk-free rate


# --- risk parity ----------------------------------------------------------------------------


@pytest.mark.parametrize("n", [2, 3, 6, 10, 20])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_risk_parity_contributions_are_equal_when_no_cap_binds(n, seed):
    inputs = make_inputs(n=n, seed=seed)
    w = RiskParity().weights(inputs)
    assert np.allclose(risk_contribution(w, inputs.cov), 1 / n, atol=1e-8)
    assert np.allclose(w, equal_contribution_by_coordinate_descent(inputs.cov), atol=1e-7)
    assert RiskParity().note(w, inputs) is None


def test_risk_parity_two_assets_is_inverse_volatility():
    inputs = make_inputs(n=2, seed=9)
    assert np.allclose(RiskParity().weights(inputs), InverseVolatility().weights(inputs), atol=1e-6)


def test_risk_parity_equal_correlations_is_inverse_volatility():
    inputs = make_inputs(n=6, seed=10, correlation=0.3)
    assert np.allclose(RiskParity().weights(inputs), InverseVolatility().weights(inputs), atol=1e-6)


def test_risk_parity_with_a_binding_cap_reports_the_deviation():
    free = RiskParity().weights(make_inputs(n=6, seed=0))
    cap = free.max() - 0.05
    inputs = make_inputs(n=6, seed=0, cap=cap)
    method = RiskParity()
    w = method.weights(inputs)
    assert_capped_risk_parity(w, inputs.cov, cap)
    assert w[free.idxmax()] == pytest.approx(cap, abs=1e-9)
    assert np.allclose(w, capped_by_coordinate_descent(inputs.cov, cap), atol=1e-6)
    shares = risk_contribution(w, inputs.cov)
    gap = np.abs(shares - 1 / 6).max()
    assert gap > 1e-3
    assert method.note(w, inputs) == (
        f"Equal risk contributions would need {percent_up(free.max())} in {free.idxmax()}, "
        f"above the {percent_down(cap)} cap, so they cannot be equal: they range from "
        f"{shares.min():.1%} to {shares.max():.1%} instead of 16.7% each "
        f"(largest gap {gap * 100:.1f} percentage points)."
    )


# --- inverse volatility ---------------------------------------------------------------------


def test_inverse_volatility_formula():
    inputs = make_inputs(n=6, seed=11)
    inverse_vol = 1 / np.sqrt(np.diag(inputs.cov))
    w = InverseVolatility().weights(inputs)
    assert np.allclose(w, inverse_vol / inverse_vol.sum(), atol=1e-12)
    assert InverseVolatility().note(w, inputs) is None


def test_inverse_volatility_cap_holds_after_renormalizing():
    # Vols chosen so that capping the first asset pushes the second above the cap too.
    names = ["A", "B", "C", "D"]
    vol = np.array([0.10, 0.13, 0.30, 0.40])
    cov = pd.DataFrame(np.diag(vol**2), index=names, columns=names)
    inputs = Inputs(mu=pd.Series(0.08, index=names), cov=cov, rf=0.02, max_weight=0.35)
    raw = (1 / vol) / (1 / vol).sum()
    assert raw[0] > 0.35 > raw[1]  # only the first asset starts above the cap
    w = InverseVolatility().weights(inputs)
    assert abs(w.sum() - 1) < 1e-12
    assert w.max() <= 0.35 + 1e-12
    assert w["A"] == pytest.approx(0.35) and w["B"] == pytest.approx(0.35)
    # The uncapped assets keep their 1/volatility proportions.
    assert w["C"] / w["D"] == pytest.approx(vol[3] / vol[2])
    assert "The 35% cap binds on A, B: they are held at the cap" in InverseVolatility().note(
        w, inputs
    )
    inputs.max_weight = 0.40  # now only A is above the cap
    w = InverseVolatility().weights(inputs)
    assert "The 40% cap binds on A: it is held at the cap" in InverseVolatility().note(w, inputs)


# --- hard cases -----------------------------------------------------------------------------


@pytest.mark.parametrize("method", METHODS, ids=KEYS)
@pytest.mark.parametrize("cap", [1.0, 0.30])
def test_highly_correlated_assets(method, cap):
    inputs = make_inputs(n=5, seed=12, cap=cap, correlation=0.995)
    w = method.weights(inputs)
    assert abs(w.sum() - 1) < TOL and w.min() >= -TOL and w.max() <= cap + TOL
    if method.key == "min_variance":
        best_random = min(volatility(x, inputs) for x in random_feasible(5, cap, 2000))
        assert volatility(w.to_numpy(), inputs) <= best_random + 1e-9
    if method.key == "max_sharpe":
        best_random = max(sharpe(x, inputs) for x in random_feasible(5, cap, 2000))
        assert sharpe(w.to_numpy(), inputs) >= best_random - 1e-9
    if method.key == "risk_parity" and cap == 1.0:
        assert np.allclose(risk_contribution(w, inputs.cov), 1 / 5, atol=1e-6)


@pytest.mark.parametrize("method", METHODS, ids=KEYS)
def test_two_assets(method):
    inputs = make_inputs(n=2, seed=13, cap=0.7)
    w = method.weights(inputs)
    assert abs(w.sum() - 1) < TOL and w.min() >= 0.3 - TOL and w.max() <= 0.7 + TOL
    result = portfolio_result(method.key, w, inputs)
    assert result.top3_weight == pytest.approx(1.0)


SOLVER_METHODS = [MinVariance(), MaxSharpe()]  # the methods that go through solver.solve


@pytest.mark.parametrize("method", SOLVER_METHODS, ids=lambda m: m.key)
def test_solver_failure_raises_instead_of_returning_weights(method, monkeypatch):
    def failing(fun, x0, **kwargs):
        return OptimizeResult(x=np.asarray(x0), success=False, message="Iteration limit reached")

    monkeypatch.setattr(solver, "minimize", failing)
    with pytest.raises(OptimizationError) as caught:
        method.weights(make_inputs())
    # Plain English on screen; the solver's own words only in `detail`, for logs.
    assert str(caught.value) == (
        "The calculation did not settle on an answer for these assets and settings."
    )
    assert caught.value.detail == "SLSQP: Iteration limit reached"


@pytest.mark.parametrize("method", SOLVER_METHODS, ids=lambda m: m.key)
@pytest.mark.parametrize("bad", [[0.5, 0.5, 0.5], [1.2, -0.2, 0.0], [0.9, 0.1, 0.0], [np.nan] * 3])
def test_solver_success_with_infeasible_weights_raises(method, bad, monkeypatch):
    def lying(fun, x0, **kwargs):
        return OptimizeResult(x=np.array(bad), success=True, message="ok")

    monkeypatch.setattr(solver, "minimize", lying)
    with pytest.raises(OptimizationError, match="outside the allowed limits") as caught:
        method.weights(make_inputs(n=3, cap=0.8))
    assert caught.value.detail.startswith("SLSQP weights: sum")


def test_run_all_reports_solver_failures_and_keeps_the_other_methods(monkeypatch):
    def failing(fun, x0, **kwargs):
        return OptimizeResult(x=np.asarray(x0), success=False, message="Iteration limit reached")

    monkeypatch.setattr(solver, "minimize", failing)
    monkeypatch.setattr(risk_parity, "NEWTON_MAX_ITERATIONS", 1)
    run = run_all(make_inputs(cap=0.2))
    assert [r.key for r in run.results] == ["equal_weight", "inverse_volatility"]
    assert list(run.failures) == ["min_variance", "max_sharpe", "risk_parity"]
    for reason in run.failures.values():
        assert "Iteration limit" not in reason and "SLSQP" not in reason
        assert reason.endswith("for these assets and settings.")


@pytest.mark.parametrize("cap", [1.0, 0.2])
@pytest.mark.parametrize("constant", ["NEWTON_MAX_ITERATIONS", "MAX_HALVINGS"])
def test_risk_parity_that_does_not_converge_raises_instead_of_returning_weights(
    cap, constant, monkeypatch
):
    monkeypatch.setattr(risk_parity, constant, 1 if constant == "NEWTON_MAX_ITERATIONS" else 0)
    with pytest.raises(OptimizationError) as caught:
        RiskParity().weights(make_inputs(cap=cap))
    assert str(caught.value) == "Risk parity could not be solved for these assets and settings."
    assert caught.value.detail == "Newton iteration did not converge"


def test_risk_parity_survives_a_far_start_and_a_step_that_overshoots():
    # Full Newton steps from these starts leave the box or raise the objective; the halving
    # has to bring them back. The answer is checked through its optimality conditions.
    cov = make_inputs(n=8, seed=5).cov.to_numpy()
    matrix = cov / np.mean(np.diag(cov)) / 1e-3
    for start in (np.full(8, 0.3), np.full(8, 1e-6), np.linspace(1e-4, 0.3, 8)):
        w = risk_parity.bounded_minimum(matrix, 0.3, start)
        contribution = w * (matrix @ w)
        under = w < 0.3
        assert w.min() > 0 and w.max() <= 0.3
        assert np.allclose(contribution[under], 1, atol=1e-8)
        assert (contribution[~under] <= 1 + 1e-8).all()


def test_risk_parity_refuses_a_covariance_it_cannot_solve():
    # Two assets that cancel each other exactly: no portfolio has equal risk contributions.
    names = ["A", "B"]
    cov = pd.DataFrame([[0.04, -0.04], [-0.04, 0.04]], index=names, columns=names)
    inputs = Inputs(mu=pd.Series(0.08, index=names), cov=cov, rf=0.02, max_weight=1.0)
    with pytest.raises(OptimizationError, match="Risk parity could not be solved"):
        RiskParity().weights(inputs)


@pytest.mark.parametrize("method", SOLVER_METHODS, ids=lambda m: m.key)
@pytest.mark.parametrize("cap", [1.0, 0.30, 0.15])
def test_weights_are_exactly_zero_or_clearly_positive(method, cap):
    # Review Q6: no 1e-17 left over from the solver, and the sum and the cap still hold.
    inputs = make_inputs(n=10, seed=2, cap=cap)
    w = method.weights(inputs).to_numpy()
    assert (w == 0).any()  # these inputs leave assets out
    assert ((w == 0) | (w >= solver.ZERO_TOLERANCE)).all()
    assert abs(w.sum() - 1) < 1e-12
    assert w.max() <= cap


def test_tiny_solver_weights_become_zero_and_the_sum_stays_one(monkeypatch):
    def noisy(fun, x0, **kwargs):
        x = np.array([0.6 - 3e-9, 0.4, 1e-9, 2e-9, 3e-17])
        return OptimizeResult(x=x, success=True, message="ok")

    monkeypatch.setattr(solver, "minimize", noisy)
    w = MinVariance().weights(make_inputs(n=5, cap=0.6)).to_numpy()
    assert list(w[2:]) == [0.0, 0.0, 0.0]
    assert w.sum() == pytest.approx(1.0, abs=1e-15) and w.max() <= 0.6
    assert np.allclose(w[:2], [0.6, 0.4], atol=1e-8)


def test_methods_do_not_change_the_inputs():
    inputs = make_inputs(cap=0.3)
    mu, cov = inputs.mu.copy(), inputs.cov.copy()
    run_all(inputs)
    pd.testing.assert_series_equal(inputs.mu, mu)
    pd.testing.assert_frame_equal(inputs.cov, cov)


def test_equal_weight():
    assert np.allclose(EqualWeight().weights(make_inputs(n=4)), 0.25)


def test_solver_retries_with_a_looser_tolerance_before_giving_up(monkeypatch):
    calls = []

    def stubborn(fun, x0, **kwargs):
        calls.append(kwargs["options"]["ftol"])
        result = minimize(fun, x0, **kwargs)
        result.success = len(calls) > 1  # the tightest tolerance "fails"
        return result

    monkeypatch.setattr(solver, "minimize", stubborn)
    inputs = make_inputs()
    w = MinVariance().weights(inputs)
    assert calls == [1e-12, 1e-10]
    monkeypatch.undo()
    assert np.allclose(w, MinVariance().weights(inputs), atol=1e-5)


@pytest.mark.parametrize("n,seed", [(20, 3), (20, 4), (30, 1)])
def test_risk_parity_with_most_assets_at_the_cap(n, seed):
    cap = 1.1 / n
    inputs = make_inputs(n=n, seed=seed, cap=cap)
    w = RiskParity().weights(inputs)
    assert_capped_risk_parity(w, inputs.cov, cap)
    assert (w >= cap - 1e-7).sum() >= n / 2
    assert "cannot be equal" in RiskParity().note(w, inputs)


# --- negative correlations (review Q1) ------------------------------------------------------

# Volatilities 37%, 23%, 31%; correlations -0.76, -0.78, +0.49.
HEDGED_3 = [
    [0.1372, -0.0646, -0.0906],
    [-0.0646, 0.0526, 0.0353],
    [-0.0906, 0.0353, 0.0985],
]
HEDGED_5 = [
    [0.1094, 0.0313, -0.0181, -0.0351, 0.0250],
    [0.0313, 0.0178, -0.0318, 0.0093, 0.0168],
    [-0.0181, -0.0318, 0.1879, -0.1181, -0.1001],
    [-0.0351, 0.0093, -0.1181, 0.1843, 0.0869],
    [0.0250, 0.0168, -0.1001, 0.0869, 0.1255],
]


def inputs_from(cov, cap=1.0):
    names = [f"A{i}" for i in range(len(cov))]
    cov = pd.DataFrame(np.asarray(cov, dtype=float), index=names, columns=names)
    return Inputs(mu=pd.Series(0.10, index=names), cov=cov, rf=0.02, max_weight=cap)


def mixed_sign_inputs(n, seed, cap=1.0):
    """Three factors with loadings of both signs: correlations are positive and negative."""
    rng = np.random.default_rng(1000 * n + seed)
    loadings = rng.normal(size=(n, 3))
    raw = loadings @ loadings.T + np.diag(rng.uniform(0.2, 2.0, n))
    scale = rng.uniform(0.10, 0.45, n) / np.sqrt(np.diag(raw))
    return inputs_from(raw * np.outer(scale, scale), cap)


def equal_contribution_by_coordinate_descent(cov):
    """Independent ERC solution: one asset at a time, each from its own quadratic equation.

    x_i solves cov_ii x_i^2 + (sum_{j != i} cov_ij x_j) x_i = 1, so every asset ends with the
    same x_i (cov x)_i. Not the algorithm the package uses.
    """
    cov = np.asarray(cov) / np.mean(np.diag(cov))
    x = 1 / np.sqrt(np.diag(cov))
    for _ in range(200_000):
        previous = x.copy()
        for i in range(len(x)):
            others = cov[i] @ x - cov[i, i] * x[i]
            x[i] = (-others + np.sqrt(others**2 + 4 * cov[i, i])) / (2 * cov[i, i])
        if np.abs(x - previous).max() < 1e-14:
            break
    return x / x.sum()


def capped_by_coordinate_descent(cov, cap):
    """Independent answer to the capped problem, with no scipy and no Newton step.

    For a level L each asset in turn takes the weight that makes its own contribution
    x_i (cov x)_i equal to L, or the cap if that weight is above it. A higher L gives larger
    weights, so L is bisected until the weights sum to 1.
    """
    cov = np.asarray(cov) / np.mean(np.diag(cov))
    n = len(cov)
    x = np.full(n, 1 / n)

    def weights_at(level):
        for _ in range(100_000):
            previous = x.copy()
            for i in range(n):
                others = cov[i] @ x - cov[i, i] * x[i]
                root = (-others + np.sqrt(others**2 + 4 * cov[i, i] * level)) / (2 * cov[i, i])
                x[i] = min(root, cap)
            if np.abs(x - previous).max() < 1e-13:
                break
        return x

    low, high = 1e-12, 1.0
    while weights_at(high).sum() < 1:
        high *= 2
    for _ in range(60):
        middle = (low + high) / 2
        if weights_at(middle).sum() < 1:
            low = middle
        else:
            high = middle
    return weights_at(high) / weights_at(high).sum()


def assert_capped_risk_parity(w, cov, cap):
    """The conditions that define the capped answer, checked on the weights themselves.

    Fully invested, positive, within the cap; the assets under the cap all have the same risk
    contribution w_i (cov w)_i, and no asset at the cap has more than that.
    """
    w, cov = np.asarray(w), np.asarray(cov)
    contribution = w * (cov @ w)
    at_cap = w >= cap - 1e-7
    assert abs(w.sum() - 1) < TOL and w.min() > 0 and w.max() <= cap + TOL
    assert at_cap.any() and not at_cap.all()
    level = contribution[~at_cap].mean()
    assert np.allclose(contribution[~at_cap], level, rtol=1e-5, atol=0)
    assert (contribution[at_cap] <= level * (1 + 1e-5)).all()


def test_risk_parity_three_assets_with_negative_correlations():
    inputs = inputs_from(HEDGED_3)
    w = RiskParity().weights(inputs)
    assert np.allclose(risk_contribution(w, inputs.cov), 1 / 3, atol=1e-8)
    # The review's figures, from the matrix before it was rounded to four decimals.
    assert np.allclose(w, [0.3741, 0.3548, 0.2711], atol=2e-4)
    assert np.allclose(w, equal_contribution_by_coordinate_descent(HEDGED_3), atol=1e-8)
    assert RiskParity().note(w, inputs) is None


def test_risk_parity_cap_above_the_equal_contribution_weights_changes_nothing():
    # The equal-contribution portfolio has 33.9% in its largest asset: a 41% cap does not bind.
    free = inputs_from(HEDGED_5)
    capped = inputs_from(HEDGED_5, cap=0.41)
    expected = [0.1029, 0.3386, 0.2676, 0.1633, 0.1277]
    for inputs in (free, capped):
        w = RiskParity().weights(inputs)
        assert np.allclose(w, expected, atol=2e-4)
        assert np.allclose(risk_contribution(w, inputs.cov), 0.2, atol=1e-8)
        assert RiskParity().note(w, inputs) is None


def hedged_stock_inputs(cap):
    """AAPL, MSFT, JPM and a noisy inverse of the ten-stock basket, from the snapshot."""
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    returns = daily_returns(prices)
    basket = returns.mean(axis=1)
    noise = np.random.default_rng(0).normal(0, basket.std(), len(basket))
    returns = returns[["AAPL", "MSFT", "JPM"]].assign(HEDGE=-basket + noise)
    cov = returns.cov() * 252
    return Inputs(mu=returns.mean() * 252, cov=cov, rf=0.04, max_weight=cap)


def test_risk_parity_stocks_and_a_hedge():
    free = hedged_stock_inputs(cap=1.0)
    vol = np.sqrt(np.diag(free.cov))
    assert (free.cov / np.outer(vol, vol)).loc["HEDGE"].drop("HEDGE").max() < -0.2
    w = RiskParity().weights(free)
    assert np.allclose(risk_contribution(w, free.cov), 0.25, atol=1e-8)
    assert w["HEDGE"] > 0.30  # so a 30% cap binds

    capped = hedged_stock_inputs(cap=0.30)
    w = RiskParity().weights(capped)
    assert_capped_risk_parity(w, capped.cov, 0.30)
    assert np.allclose(w, capped_by_coordinate_descent(capped.cov, 0.30), atol=1e-6)
    # The hedge is the asset that wanted more than the cap, so it is the one held at the cap,
    # and the three stocks share the risk equally.
    assert w["HEDGE"] == pytest.approx(0.30, abs=1e-9)
    shares = risk_contribution(w, capped.cov)
    assert np.allclose(shares[["AAPL", "MSFT", "JPM"]], shares["AAPL"], atol=1e-6)
    assert shares["HEDGE"] < 0  # a hedge takes risk out of the portfolio
    note = RiskParity().note(w, capped)
    assert "in HEDGE, above the 30% cap" in note and "-0.0%" not in note
    assert f"they range from {shares.min():.1%} to {shares.max():.1%}" in note
    assert "instead of 25.0% each" in note
    assert note.endswith("A negative contribution means that asset lowers the portfolio's risk.")


@pytest.mark.parametrize("n", [3, 5, 10, 20, 30])
@pytest.mark.parametrize("seed", range(10))
def test_risk_parity_mixed_sign_correlations_without_a_cap(n, seed):
    inputs = mixed_sign_inputs(n, seed)
    vol = np.sqrt(np.diag(inputs.cov))
    assert n < 10 or (inputs.cov / np.outer(vol, vol)).to_numpy().min() < -0.3
    w = RiskParity().weights(inputs)
    assert abs(w.sum() - 1) < TOL and w.min() > 0
    assert np.allclose(risk_contribution(w, inputs.cov), 1 / n, atol=1e-8)
    assert np.allclose(w, equal_contribution_by_coordinate_descent(inputs.cov), atol=1e-7)
    assert RiskParity().note(w, inputs) is None


@pytest.mark.parametrize("n", [3, 5, 8, 12])
@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("fraction", [1.2, 0.9, 0.7])
def test_risk_parity_mixed_sign_correlations_with_a_cap(n, seed, fraction):
    free = equal_contribution_by_coordinate_descent(mixed_sign_inputs(n, seed).cov)
    cap = min(1.0, max(free.max() * fraction, 1.02 / n))
    inputs = mixed_sign_inputs(n, seed, cap)
    w = RiskParity().weights(inputs)
    note = RiskParity().note(w, inputs)
    assert abs(w.sum() - 1) < TOL and w.min() >= -TOL and w.max() <= cap + TOL
    if free.max() <= cap:
        # Equal contributions fit under the cap: that is the answer and there is nothing to say.
        assert np.allclose(w, free, atol=1e-7)
        assert note is None
    else:
        assert_capped_risk_parity(w, inputs.cov, cap)
        assert np.allclose(w, capped_by_coordinate_descent(inputs.cov, cap), atol=1e-6)
        assert "cannot be equal" in note and "-0.0%" not in note
        assert f"instead of {1 / n:.1%} each" in note


# --- a very calm asset next to stocks (change review N1) ------------------------------------


def calm_asset_inputs(stocks, daily_volatility, cap):
    """Snapshot stocks plus an asset that barely moves, like a Treasury-bill fund."""
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    noise = np.random.default_rng(1).normal(0, 1, len(prices))
    calm = np.cumprod(1 + 0.0001 + daily_volatility * noise)
    return build_inputs(prices[stocks].assign(CALM=calm), 0.04, cap)


PRESET_ORDER = ["AAPL", "HD", "JNJ", "JPM", "KO", "MSFT", "PG", "UNH", "WMT", "XOM"]


def test_risk_parity_ten_stocks_and_a_calm_asset_at_a_30_percent_cap():
    # Daily volatility 0.02%, about 0.3% a year. The weights the review printed are pinned in
    # tests/test_example_figures.py; here they are checked against a second way of computing.
    inputs = calm_asset_inputs(PRESET_ORDER, 2e-4, 0.30)
    w = RiskParity().weights(inputs)
    assert w["CALM"] == pytest.approx(0.30, abs=1e-9)
    assert np.allclose(w, capped_by_coordinate_descent(inputs.cov, 0.30), atol=1e-6)
    assert_capped_risk_parity(w, inputs.cov, 0.30)
    shares = risk_contribution(w, inputs.cov)
    assert np.allclose(shares[PRESET_ORDER], shares["AAPL"], rtol=1e-5)
    assert "in CALM, above the 30% cap" in RiskParity().note(w, inputs)


@pytest.mark.parametrize("stocks", [["AAPL", "MSFT", "KO"], PRESET_ORDER], ids=["3", "10"])
@pytest.mark.parametrize("daily_volatility", [5e-4, 2e-4, 1e-4, 3e-5, 1e-5])
@pytest.mark.parametrize("cap", [0.30, 0.50, 0.75])
def test_risk_parity_with_a_cap_and_a_very_calm_asset(stocks, daily_volatility, cap):
    inputs = calm_asset_inputs(stocks, daily_volatility, cap)
    w = RiskParity().weights(inputs)
    assert w["CALM"] == pytest.approx(cap, abs=1e-9)
    assert_capped_risk_parity(w, inputs.cov, cap)
    assert np.allclose(w, capped_by_coordinate_descent(inputs.cov, cap), atol=1e-6)


def test_risk_parity_without_a_bracket_for_the_level_raises(monkeypatch):
    monkeypatch.setattr(risk_parity, "MAX_BRACKET_STEPS", 0)
    with pytest.raises(OptimizationError) as caught:
        RiskParity().weights(make_inputs(cap=0.2))
    assert caught.value.detail == "no bracket for the level lambda"
