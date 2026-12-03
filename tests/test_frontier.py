"""The efficient frontier under the cap: feasible, monotone, consistent with the methods, and
drawn closely enough that straight segments between its points show the true curve."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from optimizer import frontier as frontier_module
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs
from optimizer.frontier import (
    FRONTIER_MAX_POINTS,
    FRONTIER_POINTS,
    FRONTIER_TOLERANCE,
    asset_points,
    efficient_frontier,
    min_volatility_weights,
)
from optimizer.methods import OptimizationError, solver
from optimizer.metrics import run_all

TOL = 1e-8
KEYS = ["equal_weight", "min_variance", "max_sharpe", "risk_parity", "inverse_volatility"]


def make_inputs(n=6, seed=0, rf=0.02, cap=1.0):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    vol = rng.uniform(0.10, 0.40, n)
    sample = rng.normal(size=(400, n)) + 0.6 * rng.normal(size=(400, 1))
    cov = pd.DataFrame(np.corrcoef(sample, rowvar=False) * np.outer(vol, vol), names, names)
    return Inputs(
        mu=pd.Series(rng.uniform(0.03, 0.15, n), index=names), cov=cov, rf=rf, max_weight=cap
    )


def preset_inputs(cap):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    return build_inputs(prices, 0.04, cap)


CASES = [(make_inputs(seed=s, cap=c), c) for s in (0, 1, 2) for c in (1.0, 0.30, 0.20)] + [
    (make_inputs(n=2, seed=3, cap=c), c) for c in (1.0, 0.7)
]


@pytest.mark.parametrize("covariance", ["sample", "ledoit_wolf"])
def test_asset_points_are_each_assets_own_numbers(covariance):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    inputs = build_inputs(prices, 0.04, 0.30, covariance=covariance)
    points = asset_points(inputs)
    assert list(points.index) == list(inputs.mu.index)
    assert list(points.columns) == ["volatility", "expected_return"]
    for ticker in inputs.mu.index:
        assert points.loc[ticker, "volatility"] == pytest.approx(
            np.sqrt(inputs.cov.loc[ticker, ticker]), rel=1e-12
        )
        assert points.loc[ticker, "expected_return"] == inputs.mu[ticker]
    # Holding one asset is the one-hot portfolio: same numbers as any portfolio of the package.
    w = np.zeros(len(inputs.mu))
    w[0] = 1.0
    assert points["volatility"].iloc[0] == pytest.approx(np.sqrt(w @ inputs.cov.to_numpy() @ w))


@pytest.fixture(params=range(len(CASES)))
def case(request):
    inputs, cap = CASES[request.param]
    run = run_all(inputs)
    return inputs, cap, run, efficient_frontier(inputs, run)


def test_shapes_are_plain_data(case):
    inputs, _, run, frontier = case
    assert list(frontier.points.columns) == ["volatility", "expected_return", "sharpe"]
    assert len(frontier.points) == len(frontier.weights)
    assert 2 * FRONTIER_POINTS - 1 <= len(frontier.points) <= FRONTIER_MAX_POINTS
    assert list(frontier.weights.columns) == list(inputs.mu.index)
    assert list(frontier.methods.index) == [r.key for r in run.results] == KEYS
    assert list(frontier.methods.columns) == ["name", "volatility", "expected_return", "sharpe"]
    assert frontier.methods.loc["max_sharpe", "name"] == "Maximum Sharpe"
    for result in run.results:
        row = frontier.methods.loc[result.key]
        assert row["volatility"] == result.volatility
        assert row["expected_return"] == result.expected_return
        assert row["sharpe"] == result.sharpe
    assert np.isfinite(frontier.points.to_numpy()).all()
    assert frontier.unchecked_segments == 0


def test_every_point_is_a_feasible_portfolio_with_the_numbers_shown(case):
    inputs, cap, _, frontier = case
    w = frontier.weights.to_numpy()
    assert np.abs(w.sum(axis=1) - 1).max() < TOL
    assert w.min() >= 0 and w.max() <= cap + TOL
    for i in range(len(w)):  # recomputed one by one, not with the vectorized expression
        variance = w[i] @ inputs.cov.to_numpy() @ w[i]
        mean = w[i] @ inputs.mu.to_numpy()
        row = frontier.points.iloc[i]
        assert row["volatility"] == pytest.approx(np.sqrt(variance), rel=1e-12)
        assert row["expected_return"] == pytest.approx(mean, rel=1e-12)
        assert row["sharpe"] == pytest.approx((mean - inputs.rf) / np.sqrt(variance), rel=1e-10)


def test_frontier_is_monotone_and_convex(case):
    _, _, _, frontier = case
    assert (np.diff(frontier.points["volatility"]) > 0).all()
    steps = np.diff(frontier.points["expected_return"])
    assert (steps > 0).all()
    # Efficient and convex: each extra unit of return costs more volatility than the last.
    slope = np.diff(frontier.points["volatility"]) / steps
    assert (np.diff(slope) > -1e-6).all()


def test_frontier_starts_at_minimum_variance_and_ends_at_the_highest_return(case):
    inputs, cap, run, frontier = case
    by_key = {r.key: r for r in run.results}
    first, last = frontier.points.iloc[0], frontier.points.iloc[-1]
    assert first["volatility"] == pytest.approx(by_key["min_variance"].volatility, abs=1e-12)
    assert np.allclose(frontier.weights.iloc[0], by_key["min_variance"].weights, atol=1e-12)
    # The highest return any portfolio within the cap can have: best assets filled to the cap.
    ranked = inputs.mu.sort_values(ascending=False).to_numpy()
    fill = np.minimum(cap, np.clip(1 - cap * np.arange(len(ranked)), 0, None))
    assert last["expected_return"] == pytest.approx(ranked @ fill, abs=1e-12)


def test_no_method_is_above_the_frontier_and_maximum_sharpe_is_on_it(case):
    inputs, _, run, frontier = case
    points = frontier.points
    start = frontier.weights.iloc[0].to_numpy()
    for result in run.results:
        assert result.volatility >= points["volatility"].iloc[0] - 1e-9
        if result.expected_return <= points["expected_return"].iloc[0]:
            continue  # below the efficient part: only the volatility floor applies
        w = min_volatility_weights(inputs, result.expected_return, start)
        best_volatility = np.sqrt(w @ inputs.cov.to_numpy() @ w)
        assert result.volatility >= best_volatility - 1e-7
        if result.key == "max_sharpe":
            assert result.volatility == pytest.approx(best_volatility, abs=1e-6)
            # ...and it is a point of the plotted line, so its marker cannot be off it.
            drawn = np.interp(
                result.expected_return, points["expected_return"], points["volatility"]
            )
            assert drawn == pytest.approx(result.volatility, abs=1e-12)
            row = np.abs(points["expected_return"] - result.expected_return).argmin()
            assert (frontier.weights.iloc[row].to_numpy() == result.weights.to_numpy()).all()
    assert points["sharpe"].max() <= {r.key: r for r in run.results}["max_sharpe"].sharpe + 1e-9


def test_frontier_beats_random_portfolios(case):
    inputs, cap, _, frontier = case
    n = len(inputs.mu)
    random = np.random.default_rng(5).dirichlet(np.ones(n), size=20000)
    random = random[random.max(axis=1) <= cap]
    mean = random @ inputs.mu.to_numpy()
    vol = np.sqrt(np.einsum("ij,jk,ik->i", random, inputs.cov.to_numpy(), random))
    points = frontier.points
    inside = mean >= points["expected_return"].iloc[0]
    drawn = np.interp(mean[inside], points["expected_return"], points["volatility"])
    assert (vol[inside] >= drawn - 2e-4).all()
    assert (vol >= points["volatility"].iloc[0] - 1e-9).all()


@pytest.mark.parametrize("n", [2, 4, 10])
def test_cap_of_exactly_one_over_n_collapses_to_one_point(n):
    inputs = make_inputs(n=n, seed=4, cap=1 / n)
    run = run_all(inputs)
    frontier = efficient_frontier(inputs, run)
    assert len(frontier.points) == len(frontier.weights) == 1
    assert np.allclose(frontier.weights.iloc[0], 1 / n, atol=TOL)
    equal = run.results[0]
    assert frontier.points["volatility"].iloc[0] == pytest.approx(equal.volatility)
    assert frontier.points["expected_return"].iloc[0] == pytest.approx(equal.expected_return)
    assert len(frontier.methods) == 5


def test_two_assets_frontier_is_the_segment_between_them():
    # No cap: from the minimum-variance mix to 100% in the asset with the higher return.
    inputs = make_inputs(n=2, seed=3)
    run = run_all(inputs)
    frontier = efficient_frontier(inputs, run, n_points=11)
    assert len(frontier.points) >= 21
    top = inputs.mu.idxmax()
    assert frontier.weights[top].iloc[-1] == pytest.approx(1.0)
    assert (np.diff(frontier.weights[top]) > 0).all()
    assert frontier.points["expected_return"].iloc[-1] == pytest.approx(inputs.mu.max())


def test_preset_frontier():
    for cap in (1.0, 0.30, 0.15, 0.12):
        inputs = preset_inputs(cap)
        run = run_all(inputs)
        frontier = efficient_frontier(inputs, run)
        w = frontier.weights.to_numpy()
        assert len(w) >= 2 * FRONTIER_POINTS - 1
        assert np.abs(w.sum(axis=1) - 1).max() < TOL and w.max() <= cap + TOL and w.min() >= 0
        assert (np.diff(frontier.points["volatility"]) > 0).all()
        assert frontier.points["volatility"].iloc[0] == pytest.approx(run.results[1].volatility)


def test_failed_methods_are_left_out_of_the_method_points():
    inputs = make_inputs(seed=1, rf=0.50)  # nothing beats 50%: maximum Sharpe has no answer
    run = run_all(inputs)
    frontier = efficient_frontier(inputs, run)
    assert list(frontier.methods.index) == [k for k in KEYS if k != "max_sharpe"]
    assert len(frontier.points) >= FRONTIER_POINTS and (frontier.points["sharpe"] < 0).all()


def test_a_point_the_solver_cannot_find_is_left_out_but_the_ends_stay(monkeypatch):
    inputs = make_inputs(seed=0, cap=0.3)
    run = run_all(inputs)
    full = efficient_frontier(inputs, run)
    real = solver.solve
    calls = []

    def flaky(*args, **kwargs):
        calls.append(1)
        if len(calls) % 3 == 0:
            raise OptimizationError("no answer")
        return real(*args, **kwargs)

    monkeypatch.setattr("optimizer.frontier.solve", flaky)
    partial = efficient_frontier(inputs, run)
    assert 2 < len(partial.points) < len(full.points)
    assert partial.points.iloc[0].equals(full.points.iloc[0])
    assert partial.points.iloc[-1].equals(full.points.iloc[-1])
    assert (np.diff(partial.points["volatility"]) > 0).all()
    # The caller is told: the line is drawn, but not all of it could be checked (review B1).
    assert full.unchecked_segments == 0
    assert partial.unchecked_segments > 0


def test_unchecked_segments_counts_what_could_not_be_confirmed(monkeypatch):
    # The review's forced failure: no answer for any return in a band of the range. The
    # first-pass point in the band is left out and the segment across the band cannot be
    # checked at its middle, so exactly that is reported and the rest of the line is as usual.
    inputs = preset_inputs(0.30)
    run = run_all(inputs)
    full = efficient_frontier(inputs, run)
    assert full.unchecked_segments == 0
    low, high = full.points["expected_return"].iloc[[0, -1]]
    real = frontier_module.min_volatility_weights

    def no_answer_in_the_band(inputs, target_return, start, on_evaluation=None):
        if low + 0.45 * (high - low) < target_return < low + 0.55 * (high - low):
            raise OptimizationError("no answer")
        return real(inputs, target_return, start, on_evaluation)

    monkeypatch.setattr(frontier_module, "min_volatility_weights", no_answer_in_the_band)
    partial = efficient_frontier(inputs, run)
    assert partial.unchecked_segments >= 1
    assert len(partial.points) < len(full.points)
    assert partial.points.iloc[0].equals(full.points.iloc[0])
    assert partial.points.iloc[-1].equals(full.points.iloc[-1])
    assert (np.diff(partial.points["volatility"]) > 0).all()
    tangency = next(r for r in run.results if r.key == "max_sharpe")
    assert (partial.weights.to_numpy() == tangency.weights.to_numpy()).all(axis=1).any()


def test_unchecked_segments_counts_the_segments_left_when_the_splitting_stops(monkeypatch):
    inputs = preset_inputs(0.30)
    run = run_all(inputs)
    full = efficient_frontier(inputs, run)
    assert len(full.points) > 20 and full.unchecked_segments == 0
    monkeypatch.setattr(frontier_module, "FRONTIER_MAX_POINTS", 15)
    stopped = efficient_frontier(inputs, run)
    assert len(stopped.points) == 15
    assert 1 <= stopped.unchecked_segments <= 14
    # A single point has no segment to check.
    one = make_inputs(n=4, seed=4, cap=0.25)
    assert efficient_frontier(one, run_all(one)).unchecked_segments == 0


def test_frontier_point_that_misses_its_target_return_raises(monkeypatch):
    inputs = make_inputs(seed=0)
    monkeypatch.setattr("optimizer.frontier.solve", lambda **kwargs: kwargs["start"])
    with pytest.raises(OptimizationError, match="did not settle"):
        min_volatility_weights(inputs, inputs.mu.max(), np.full(6, 1 / 6))


# Review finding F1: the drawn line against the true curve -------------------------------------


# HARD is a fixed calendar window (its data is the point), so its prices are read from a frozen
# cut of the saved file that the monthly refresh never touches.
FROZEN = Path(__file__).parent / "resources" / "frozen_windows.csv"


def window_inputs(start, end, cap, rf=0.04153, path=SNAPSHOT_PATH):
    prices = pd.read_csv(path, index_col=0, parse_dates=True, comment="#")
    return build_inputs(prices.loc[start:end], rf, cap)


def largest_gap(expected_return, volatility, true_volatility):
    """How far the straight segments run from the true curve, as a share of the line's width
    in volatility: the largest (and the lowest) drawn minus true volatility, checked at the
    quarter, the middle and three quarters of every segment."""
    gaps = []
    for i in range(len(expected_return) - 1):
        for share in (0.25, 0.5, 0.75):
            target = expected_return[i] + share * (expected_return[i + 1] - expected_return[i])
            drawn = volatility[i] + share * (volatility[i + 1] - volatility[i])
            gaps.append(drawn - true_volatility(target, i))
    width = volatility[-1] - volatility[0]
    return max(gaps) / width, min(gaps) / width


def frontier_gap(inputs, frontier):
    """`largest_gap` of a Frontier, the true curve solved point by point."""
    cov = inputs.cov.to_numpy()

    def true_volatility(target, i):
        w = min_volatility_weights(inputs, target, frontier.weights.iloc[i].to_numpy())
        return np.sqrt(w @ cov @ w)

    points = frontier.points
    return largest_gap(
        points["expected_return"].to_numpy(), points["volatility"].to_numpy(), true_volatility
    )


# The review's example, where 40 equal steps in return left 55% of the width to one segment.
HARD = ("2024-09-10", "2025-09-12", 0.20)


def test_equal_steps_in_return_do_not_show_the_true_curve():
    # Why the points are not equally spaced: the same check on the previous spacing.
    inputs = window_inputs(*HARD, path=FROZEN)
    run = run_all(inputs)
    mu, cov = inputs.mu.to_numpy(), inputs.cov.to_numpy()
    ends = efficient_frontier(inputs, run).points["expected_return"].iloc[[0, -1]]
    rows = [run.results[1].weights.to_numpy()]
    for target in np.linspace(ends.iloc[0], ends.iloc[1], 40)[1:]:
        rows.append(min_volatility_weights(inputs, target, rows[-1]))
    w = np.array(rows)
    volatility = np.sqrt(np.einsum("ij,jk,ik->i", w, cov, w))

    def true_volatility(target, i):
        x = min_volatility_weights(inputs, target, w[i])
        return np.sqrt(x @ cov @ x)

    worst, _ = largest_gap(w @ mu, volatility, true_volatility)
    assert worst > 0.30
    tangency = next(r for r in run.results if r.key == "max_sharpe")
    drawn = np.interp(tangency.expected_return, w @ mu, volatility)
    assert (drawn - tangency.volatility) / (volatility[-1] - volatility[0]) > 0.25


def test_drawn_line_is_within_the_stated_tolerance_on_the_hard_example():
    # Reference: PyPortfolioOpt (cvxpy), not this package.
    from pypfopt import EfficientFrontier

    inputs = window_inputs(*HARD, path=FROZEN)
    run = run_all(inputs)
    points = efficient_frontier(inputs, run).points

    def true_volatility(target, i):
        reference = EfficientFrontier(
            inputs.mu, inputs.cov, weight_bounds=(0, HARD[2]), solver="CLARABEL"
        )
        reference.efficient_return(target)
        return reference.portfolio_performance(risk_free_rate=inputs.rf)[1]

    worst, lowest = largest_gap(
        points["expected_return"].to_numpy(), points["volatility"].to_numpy(), true_volatility
    )
    assert worst <= FRONTIER_TOLERANCE and lowest >= -1e-6
    width = points["volatility"].iloc[-1] - points["volatility"].iloc[0]
    assert np.diff(points["volatility"]).max() < 0.15 * width
    tangency = next(r for r in run.results if r.key == "max_sharpe")
    drawn = np.interp(tangency.expected_return, points["expected_return"], points["volatility"])
    assert drawn == pytest.approx(tangency.volatility, abs=1e-12)


def test_drawn_line_is_within_the_stated_tolerance(case):
    inputs, _, _, frontier = case
    worst, lowest = frontier_gap(inputs, frontier)
    assert worst <= FRONTIER_TOLERANCE and lowest >= -1e-6


# Eight one-year windows with their ends spread over the saved file, then its last five years,
# all counted back from the file's last date, so the monthly refresh never leaves one outside
# the file. On the file ending 27 Nov 2026 the ends run from 1 Mar 2018 to 1 Nov 2026.
LAST = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).index[-1]
REAL_WINDOWS = [
    (str((end - pd.DateOffset(years=1)).date()), str(end.date()), cap)
    for end in pd.date_range(
        LAST - pd.DateOffset(years=8, months=8, days=26), LAST - pd.Timedelta(days=26), periods=8
    )
    for cap in (1.0, 0.30, 0.20)
] + [
    (str((LAST - pd.DateOffset(years=5)).date()), str(LAST.date()), cap)
    for cap in (1.0, 0.30, 0.15, 0.12)
]


@pytest.mark.parametrize("window", REAL_WINDOWS, ids=lambda w: f"{w[0]}-{w[1]}-cap{w[2]}")
def test_drawn_line_is_within_the_stated_tolerance_on_real_windows(window):
    inputs = window_inputs(*window)
    run = run_all(inputs)
    frontier = efficient_frontier(inputs, run)
    points = frontier.points
    worst, lowest = frontier_gap(inputs, frontier)
    assert worst <= FRONTIER_TOLERANCE and lowest >= -1e-6
    assert len(points) < FRONTIER_MAX_POINTS and frontier.unchecked_segments == 0
    assert (np.diff(points["volatility"]) > 0).all()
    tangency = next(r for r in run.results if r.key == "max_sharpe")
    drawn = np.interp(tangency.expected_return, points["expected_return"], points["volatility"])
    assert drawn == pytest.approx(tangency.volatility, abs=1e-12)
    again = efficient_frontier(inputs, run)
    assert again.points.equals(points) and again.weights.equals(frontier.weights)


def test_first_pass_needs_at_least_the_two_ends():
    inputs = make_inputs(seed=0, cap=0.3)
    run = run_all(inputs)
    for n_points in (1, 0, -3):
        with pytest.raises(ValueError, match="at least 2"):
            efficient_frontier(inputs, run, n_points=n_points)
    # With only the two ends as a first pass the line is still refined to the tolerance.
    frontier = efficient_frontier(inputs, run, n_points=2)
    worst, _ = frontier_gap(inputs, frontier)
    assert worst <= FRONTIER_TOLERANCE and len(frontier.points) >= 3


def test_frontier_solves_do_not_stall(monkeypatch):
    # At the tightest tolerance of the methods the solver reached each answer in a few
    # iterations and then spent up to 122 more, with 1,269 evaluations, on this input.
    inputs = make_inputs(n=30, seed=0)
    run = run_all(inputs)
    log = []
    real = solver.minimize

    def logged(*args, **kwargs):
        result = real(*args, **kwargs)
        log.append((result.nit, result.nfev))
        return result

    monkeypatch.setattr(solver, "minimize", logged)
    frontier = efficient_frontier(inputs, run)
    assert len(log) >= len(frontier.points) - 3
    assert max(nit for nit, _ in log) <= 40
    assert max(nfev for _, nfev in log) <= 100
