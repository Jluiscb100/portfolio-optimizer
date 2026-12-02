"""The random-portfolio cloud, the capital market line and the target-risk portfolio.

Stated tolerances: cloud weights sum to 1 and respect the cap within 1e-12; a target-risk
portfolio's volatility equals its target within TARGET_TOLERANCE (1e-6); its expected return
is within 1e-6 of PyPortfolioOpt's and of the two-asset closed form.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pypfopt import EfficientFrontier

from optimizer import frontier as frontier_module
from optimizer.constraints import cap_and_renormalize
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs
from optimizer.frontier import (
    CLOUD_CAPTION,
    CLOUD_PORTFOLIOS,
    FRONTIER_TOLERANCE,
    TARGET_TOLERANCE,
    cap_rows,
    capital_market_line,
    efficient_frontier,
    frontier_weights_at_volatility,
    min_volatility_weights,
    random_cloud,
    target_risk_portfolio,
    target_risk_range,
)
from optimizer.methods import OptimizationError
from optimizer.metrics import run_all

TOL = 1e-12


def make_inputs(n=6, seed=0, rf=0.02, cap=1.0):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    vol = rng.uniform(0.10, 0.40, n)
    sample = rng.normal(size=(400, n)) + 0.6 * rng.normal(size=(400, 1))
    cov = pd.DataFrame(np.corrcoef(sample, rowvar=False) * np.outer(vol, vol), names, names)
    return Inputs(
        mu=pd.Series(rng.uniform(0.03, 0.15, n), index=names), cov=cov, rf=rf, max_weight=cap
    )


SNAPSHOT = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)


def preset_inputs(cap, rf=0.04):
    return build_inputs(SNAPSHOT.iloc[-1255:], rf, cap)


def hard_window_inputs():
    # The review's hard window, a fixed calendar period (its data is the point), read from a
    # frozen cut of the saved file that the monthly refresh never touches.
    frozen = Path(__file__).parent / "resources" / "frozen_windows.csv"
    prices = pd.read_csv(frozen, index_col=0, parse_dates=True, comment="#")
    return build_inputs(prices.loc["2024-09-10":"2025-09-12"], 0.04153, 0.20)


def built(inputs):
    run = run_all(inputs)
    return run, efficient_frontier(inputs, run)


def max_sharpe(run):
    return next(r for r in run.results if r.key == "max_sharpe")


# n, seed, cap: no cap, loose, tight (1.05/N), exactly 1/N, two assets
CASES = [
    (6, 0, 1.0),
    (6, 1, 0.30),
    (6, 2, 0.20),
    (6, 2, 1.05 / 6),
    (6, 0, 1 / 6),
    (10, 3, 0.15),
    (25, 4, 0.06),
    (2, 3, 1.0),
    (2, 3, 0.7),
    (2, 3, 0.5),
]


@pytest.fixture(params=CASES, ids=lambda c: f"n{c[0]}-seed{c[1]}-cap{c[2]:.3f}")
def case(request):
    n, seed, cap = request.param
    inputs = make_inputs(n=n, seed=seed, cap=cap)
    run, frontier = built(inputs)
    return inputs, cap, run, frontier, random_cloud(inputs, 3000)


# The cloud -----------------------------------------------------------------------------------


def test_every_cloud_portfolio_is_feasible_with_the_numbers_shown(case):
    inputs, cap, _, _, cloud = case
    w = cloud.weights.to_numpy()
    assert w.shape == (3000, len(inputs.mu))
    assert list(cloud.weights.columns) == list(inputs.mu.index)
    assert list(cloud.points.columns) == ["volatility", "expected_return", "sharpe"]
    assert np.isfinite(w).all() and np.isfinite(cloud.points.to_numpy()).all()
    assert np.abs(w.sum(axis=1) - 1).max() < TOL
    assert w.min() >= 0 and w.max() <= cap + TOL
    for i in range(0, len(w), 50):  # recomputed one by one, not with the vectorized expression
        variance = w[i] @ inputs.cov.to_numpy() @ w[i]
        mean = w[i] @ inputs.mu.to_numpy()
        row = cloud.points.iloc[i]
        assert row["volatility"] == pytest.approx(np.sqrt(variance), rel=1e-12)
        assert row["expected_return"] == pytest.approx(mean, rel=1e-12)
        assert row["sharpe"] == pytest.approx((mean - inputs.rf) / np.sqrt(variance), rel=1e-10)


def test_no_cloud_portfolio_is_above_the_efficient_frontier(case):
    inputs, _, _, frontier, cloud = case
    line = frontier.points
    volatility = cloud.points["volatility"].to_numpy()
    mean = cloud.points["expected_return"].to_numpy()
    assert (volatility >= line["volatility"].iloc[0] - 1e-9).all()
    assert (mean <= line["expected_return"].iloc[-1] + 1e-12).all()
    if len(line) == 1:
        return
    # Every frontier point has the highest return for its volatility, so no dot that is less
    # volatile than a frontier point can have a higher return than it. All dots, all points.
    at_or_right = np.searchsorted(line["volatility"].to_numpy(), volatility)
    reachable = at_or_right < len(line)
    ceiling = line["expected_return"].to_numpy()[at_or_right[reachable]]
    assert (mean[reachable] <= ceiling + 1e-7).all()
    # And exactly, for the dots nearest the drawn line (its straight segments run slightly to
    # the right of the true curve, so a dot may sit just left of a segment, never of the
    # curve): no portfolio with the same return has less risk.
    inside = mean >= line["expected_return"].iloc[0]
    drawn = np.interp(mean[inside], line["expected_return"], line["volatility"])
    nearest = np.flatnonzero(inside)[np.argsort(volatility[inside] - drawn)[:25]]
    start = frontier.weights.iloc[0].to_numpy()
    for i in nearest:
        best = min_volatility_weights(inputs, mean[i], start)
        assert volatility[i] >= np.sqrt(best @ inputs.cov.to_numpy() @ best) - 1e-7


def furthest_left_of_the_drawn_line(frontier, cloud):
    """How far the furthest dot sits to the left of the drawn frontier (straight segments
    between its points), as a share of the line's width in volatility; 0 when none does."""
    line = frontier.points
    mean = cloud.points["expected_return"].to_numpy()
    volatility = cloud.points["volatility"].to_numpy()
    inside = mean >= line["expected_return"].iloc[0]
    drawn = np.interp(mean[inside], line["expected_return"], line["volatility"])
    width = line["volatility"].iloc[-1] - line["volatility"].iloc[0]
    return max(0.0, (drawn - volatility[inside]).max() / width)


# The preset at several caps, the review's hard window, and the two synthetic inputs where
# dots showed left of the line when it had 40 points equally spaced in return.
DRAWN_LINE_CASES = (
    [lambda cap=cap: preset_inputs(cap) for cap in (1.0, 0.5, 0.30, 0.20, 0.15, 0.12, 0.11)]
    + [hard_window_inputs]
    + [lambda: make_inputs(seed=0), lambda: make_inputs(seed=2, cap=0.2)]
)


@pytest.mark.parametrize("build", DRAWN_LINE_CASES)
def test_no_cloud_dot_is_visibly_left_of_the_drawn_frontier(build):
    # A dot can lie exactly on the true curve (the corner portfolios of a tight cap do), and a
    # straight segment between two points of a curve passes to the right of it, so "never left
    # of the drawn line" can only hold up to how closely the line follows the curve: within
    # FRONTIER_TOLERANCE of the line's width, by construction of the line.
    inputs = build()
    _, frontier = built(inputs)
    assert furthest_left_of_the_drawn_line(frontier, random_cloud(inputs)) <= FRONTIER_TOLERANCE


def test_cloud_is_reproducible_with_the_seed():
    inputs = make_inputs(cap=0.3)
    first, again, other = random_cloud(inputs), random_cloud(inputs), random_cloud(inputs, seed=1)
    assert len(first.points) == len(first.weights) == CLOUD_PORTFOLIOS == 5000
    assert first.points.equals(again.points) and first.weights.equals(again.weights)
    assert not first.weights.equals(other.weights)
    assert random_cloud(inputs, seed=7).weights.equals(random_cloud(inputs, seed=7).weights)
    assert len(random_cloud(inputs, 250).points) == 250


def test_cloud_is_spread_out_not_a_thin_blob():
    inputs = preset_inputs(1.0)
    n = len(inputs.mu)
    cloud = random_cloud(inputs)
    largest = cloud.weights.max(axis=1)
    # Both ends are there: mixes of everything, and near single-asset portfolios.
    assert largest.min() < 0.2 and largest.max() > 0.99
    assert (cloud.weights.idxmax(axis=1)[largest > 0.9].nunique()) == n
    assert cloud.points["expected_return"].max() > inputs.mu.max() - 0.005
    assert cloud.points["expected_return"].min() < inputs.mu.min() + 0.005
    # Wider than the usual draw (uniform numbers divided by their sum), same number of dots.
    plain = np.random.default_rng(0).random((CLOUD_PORTFOLIOS, n))
    plain /= plain.sum(axis=1, keepdims=True)
    plain_volatility = np.sqrt(np.einsum("ij,jk,ik->i", plain, inputs.cov.to_numpy(), plain))
    spread = cloud.points["volatility"].max() - cloud.points["volatility"].min()
    assert spread > 2 * (plain_volatility.max() - plain_volatility.min())


def test_cloud_reaches_the_corners_of_a_tight_cap():
    inputs = preset_inputs(0.12)
    cloud = random_cloud(inputs)
    at_cap = (cloud.weights.to_numpy() >= 0.12 - 1e-12).sum(axis=1)
    assert at_cap.max() == 8  # 8 assets at 12% and the last 4% in a ninth: a corner
    assert len(np.unique(at_cap)) >= 5  # and many portfolios in between
    _, frontier = built(inputs)
    top = frontier.points["expected_return"].iloc[-1]
    assert cloud.points["expected_return"].max() > top - 0.002


def test_cap_of_exactly_one_over_n_makes_every_dot_the_equal_weight_portfolio():
    for n in (2, 3, 7, 10):
        inputs = make_inputs(n=n, seed=4, cap=1 / n)
        cloud = random_cloud(inputs, 500)
        assert np.abs(cloud.weights.to_numpy() - 1 / n).max() < TOL
        equal = run_all(inputs).results[0]
        assert np.allclose(cloud.points["volatility"], equal.volatility, rtol=1e-12)
        assert np.allclose(cloud.points["expected_return"], equal.expected_return, rtol=1e-12)


def test_cap_rows_follows_the_single_portfolio_rule():
    rng = np.random.default_rng(11)
    for n, cap in ((5, 0.3), (5, 0.21), (8, 0.125), (3, 1.0), (4, 0.6)):
        raw = rng.random((200, n)) ** 6
        rows = cap_rows(raw, cap)
        one_by_one = np.array([cap_and_renormalize(r, cap) for r in raw])
        assert np.abs(rows - one_by_one).max() < TOL
        assert np.abs(rows.sum(axis=1) - 1).max() < TOL and rows.max() <= cap + TOL


def test_cap_rows_shares_equally_when_nothing_is_left_to_go_by():
    rows = cap_rows(np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 3.0, 1.0, 0.0]]), 0.4)
    assert np.allclose(rows[0], [0.4, 0.2, 0.2, 0.2], atol=TOL)
    assert np.allclose(rows[1], [0.1, 0.4, 0.4, 0.1], atol=TOL)


def test_cloud_says_it_is_not_a_simulation_and_stays_away_from_portfolio_result():
    assert "It is not a simulation of returns." in CLOUD_CAPTION
    assert "NOT a simulation of returns" in random_cloud.__doc__
    assert "—" not in CLOUD_CAPTION
    assert not hasattr(frontier_module, "portfolio_result")


# The capital market line ---------------------------------------------------------------------


def test_capital_market_line_passes_through_the_risk_free_rate_and_maximum_sharpe(case):
    inputs, _, run, frontier, cloud = case
    line = capital_market_line(inputs, run, frontier)
    tangency = max_sharpe(run)
    assert line.reason is None
    assert list(line.points.index) == ["risk_free", "tangency", "end"]
    assert list(line.points.columns) == ["volatility", "expected_return"]
    assert tuple(line.points.loc["risk_free"]) == (0.0, inputs.rf)
    assert tuple(line.points.loc["tangency"]) == (tangency.volatility, tangency.expected_return)
    # The slope is the maximum Sharpe ratio, computed here from the weights.
    w = tangency.weights.to_numpy()
    sharpe = (w @ inputs.mu.to_numpy() - inputs.rf) / np.sqrt(w @ inputs.cov.to_numpy() @ w)
    assert line.slope == pytest.approx(sharpe, rel=1e-12) and line.slope > 0
    end = line.points.loc["end"]
    assert end["volatility"] == max(frontier.points["volatility"].iloc[-1], tangency.volatility)
    assert end["expected_return"] == pytest.approx(inputs.rf + sharpe * end["volatility"])
    # Nothing is above the line: not the frontier, not a method, not a random portfolio.
    for points in (frontier.points, frontier.methods, cloud.points):
        on_line = inputs.rf + line.slope * points["volatility"]
        assert (points["expected_return"] <= on_line + 1e-9).all()


def test_capital_market_line_extent():
    inputs = make_inputs(cap=0.3)
    run, frontier = built(inputs)
    tangency = max_sharpe(run)
    far = capital_market_line(inputs, run, frontier, max_volatility=0.5)
    assert far.points.loc["end", "volatility"] == 0.5
    assert far.points.loc["end", "expected_return"] == pytest.approx(inputs.rf + far.slope * 0.5)
    near = capital_market_line(inputs, run, frontier, max_volatility=0.01)  # left of tangency
    assert tuple(near.points.loc["end"]) == pytest.approx(
        (tangency.volatility, tangency.expected_return), rel=1e-12
    )


def test_no_capital_market_line_when_nothing_beats_the_risk_free_rate():
    inputs = make_inputs(seed=1, rf=0.50)
    run, frontier = built(inputs)
    line = capital_market_line(inputs, run, frontier)
    assert line.points.empty and list(line.points.columns) == ["volatility", "expected_return"]
    assert line.slope is None
    assert line.reason == run.failures["max_sharpe"]
    assert "risk-free rate of 50.00%" in line.reason


# The target-risk portfolio -------------------------------------------------------------------


def assert_fully_invested(weights, cap):
    assert abs(weights.sum() - 1) < 1e-9
    assert weights.min() >= 0 and weights.max() <= cap + 1e-9


def test_target_risk_range_comes_from_the_frontier(case):
    inputs, _, run, frontier, _ = case
    limits = target_risk_range(frontier)
    by_key = {r.key: r for r in run.results}
    assert limits.lowest == 0.0
    assert limits.fully_invested_from == pytest.approx(by_key["min_variance"].volatility, rel=TOL)
    assert limits.tangency == by_key["max_sharpe"].volatility
    assert limits.highest == frontier.points["volatility"].iloc[-1]
    assert limits.fully_invested_from - 1e-9 <= limits.tangency <= limits.highest + 1e-9


def test_target_risk_below_at_and_above_the_tangency_volatility(case):
    inputs, cap, run, frontier, cloud = case
    mu, cov = inputs.mu.to_numpy(), inputs.cov.to_numpy()
    limits = target_risk_range(frontier)
    tangency = max_sharpe(run)
    columns = ["volatility", "expected_return", "sharpe", "cash"]

    # Below the minimum-variance volatility: only the mix with cash exists.
    target = 0.4 * limits.fully_invested_from
    low = target_risk_portfolio(inputs, run, frontier, target)
    assert low.target == target and list(low.points.index) == ["with_cash"]
    assert list(low.points.columns) == columns
    assert list(low.weights.columns) == list(inputs.mu.index)
    row, w = low.points.loc["with_cash"], low.weights.loc["with_cash"].to_numpy()
    share = target / tangency.volatility
    assert np.allclose(w, share * tangency.weights.to_numpy(), atol=TOL)
    assert row["cash"] == pytest.approx(1 - share) and w.sum() + row["cash"] == pytest.approx(1)
    assert row["volatility"] == pytest.approx(target, abs=1e-12)
    assert row["volatility"] == pytest.approx(np.sqrt(w @ cov @ w), rel=1e-12)
    assert row["expected_return"] == pytest.approx(w @ mu + row["cash"] * inputs.rf, rel=1e-12)
    assert row["expected_return"] == pytest.approx(inputs.rf + tangency.sharpe * target)
    assert row["sharpe"] == pytest.approx(tangency.sharpe)

    # At the tangency volatility: both rows are the maximum-Sharpe portfolio, no cash.
    at = target_risk_portfolio(inputs, run, frontier, limits.tangency)
    assert list(at.points.index) == ["with_cash", "fully_invested"]
    assert at.points.loc["with_cash", "cash"] == 0
    assert np.allclose(at.weights.loc["with_cash"], tangency.weights, atol=TOL)
    for label in at.points.index:
        assert at.points.loc[label, "volatility"] == pytest.approx(limits.tangency, abs=1e-6)
        assert at.points.loc[label, "expected_return"] == pytest.approx(
            tangency.expected_return, abs=1e-6
        )

    # Between minimum variance and tangency: both exist and the mix with cash is better.
    if limits.tangency - limits.fully_invested_from > 1e-4:
        target = (limits.fully_invested_from + limits.tangency) / 2
        mid = target_risk_portfolio(inputs, run, frontier, target)
        assert list(mid.points.index) == ["with_cash", "fully_invested"]
        assert (np.abs(mid.points["volatility"] - target) <= TARGET_TOLERANCE).all()
        assert_fully_invested(mid.weights.loc["fully_invested"].to_numpy(), cap)
        assert mid.points.loc["fully_invested", "cash"] == 0
        assert mid.points.loc["with_cash", "cash"] > 0
        gain = (
            mid.points.loc["with_cash", "expected_return"]
            - mid.points.loc["fully_invested", "expected_return"]
        )
        assert gain > 0

    # Above tangency: no borrowing, so the best is on the frontier and holds no cash.
    if limits.highest - limits.tangency > 1e-4:
        target = (limits.tangency + limits.highest) / 2
        high = target_risk_portfolio(inputs, run, frontier, target)
        assert list(high.points.index) == ["with_cash", "fully_invested"]
        assert high.points.loc["with_cash"].equals(high.points.loc["fully_invested"])
        assert high.weights.loc["with_cash"].equals(high.weights.loc["fully_invested"])
        assert high.points.loc["with_cash", "cash"] == 0
        assert abs(high.points.loc["with_cash", "volatility"] - target) <= TARGET_TOLERANCE
        assert_fully_invested(high.weights.loc["fully_invested"].to_numpy(), cap)
        on_line = inputs.rf + tangency.sharpe * target
        assert high.points.loc["with_cash", "expected_return"] < on_line

    # The two ends of the slider.
    top = target_risk_portfolio(inputs, run, frontier, limits.highest)
    assert np.allclose(top.weights.loc["fully_invested"], frontier.weights.iloc[-1], atol=TOL)
    zero = target_risk_portfolio(inputs, run, frontier, limits.lowest)
    assert zero.points.loc["with_cash", "cash"] == 1 and (zero.weights.to_numpy() == 0).all()
    assert zero.points.loc["with_cash", "expected_return"] == inputs.rf
    assert zero.points.loc["with_cash", "volatility"] == 0
    assert np.isnan(zero.points.loc["with_cash", "sharpe"])


@pytest.mark.parametrize("fraction", [0.05, 0.3, 0.6, 0.9, 0.99])
def test_no_feasible_alternative_beats_the_target_risk_portfolio(case, fraction):
    inputs, cap, run, frontier, cloud = case
    limits = target_risk_range(frontier)
    if limits.highest - limits.fully_invested_from < 1e-4:
        return  # one portfolio only: covered by the 1/N test
    target = limits.fully_invested_from + fraction * (limits.highest - limits.fully_invested_from)
    result = target_risk_portfolio(inputs, run, frontier, target)
    assert (np.abs(result.points["volatility"] - target) <= TARGET_TOLERANCE).all()
    assert_fully_invested(result.weights.loc["fully_invested"].to_numpy(), cap)

    # Alternatives: 5,000 random portfolios within the cap plus every frontier point.
    more = random_cloud(inputs, 5000, seed=3).points
    volatility = np.concatenate([more["volatility"], frontier.points["volatility"]])
    mean = np.concatenate([more["expected_return"], frontier.points["expected_return"]])
    # Fully invested: nothing with at most that volatility has a higher return.
    best = result.points.loc["fully_invested", "expected_return"]
    assert (mean[volatility <= target] <= best + 1e-6).all()
    # With cash: any of them at least as volatile, diluted with cash down to the target.
    riskier = volatility >= target
    diluted = inputs.rf + target / volatility[riskier] * (mean[riskier] - inputs.rf)
    assert (diluted <= result.points.loc["with_cash", "expected_return"] + 1e-6).all()
    assert (
        result.points.loc["with_cash", "expected_return"]
        >= result.points.loc["fully_invested", "expected_return"] - 1e-9
    )


@pytest.mark.parametrize("cap", [1.0, 0.30, 0.15])
@pytest.mark.parametrize("fraction", [0.1, 0.5, 0.9])
def test_target_risk_matches_pyportfolioopt(cap, fraction):
    inputs = preset_inputs(cap)
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    target = limits.fully_invested_from + fraction * (limits.highest - limits.fully_invested_from)
    ours = target_risk_portfolio(inputs, run, frontier, target).points.loc["fully_invested"]
    reference = EfficientFrontier(inputs.mu, inputs.cov, weight_bounds=(0, cap))
    reference.efficient_risk(target)
    their_return, their_volatility, _ = reference.portfolio_performance(risk_free_rate=inputs.rf)
    assert their_volatility == pytest.approx(target, abs=1e-6)
    assert ours["volatility"] == pytest.approx(target, abs=TARGET_TOLERANCE)
    assert ours["expected_return"] == pytest.approx(their_return, abs=1e-6)


def test_two_assets_target_risk_matches_the_closed_form():
    inputs = make_inputs(n=2, seed=3)
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    mu, cov = inputs.mu.to_numpy(), inputs.cov.to_numpy()
    for fraction in (0.2, 0.5, 0.8):
        target = limits.fully_invested_from + fraction * (
            limits.highest - limits.fully_invested_from
        )
        # Variance of (x, 1 - x) is a quadratic in x: solve it for the target and keep the
        # root with the higher return.
        a = cov[0, 0] - 2 * cov[0, 1] + cov[1, 1]
        b = 2 * (cov[0, 1] - cov[1, 1])
        c = cov[1, 1] - target**2
        roots = (-b + np.array([1, -1]) * np.sqrt(b * b - 4 * a * c)) / (2 * a)
        expected = max(x * mu[0] + (1 - x) * mu[1] for x in roots if -1e-12 <= x <= 1 + 1e-12)
        result = target_risk_portfolio(inputs, run, frontier, target)
        assert result.points.loc["fully_invested", "expected_return"] == pytest.approx(
            expected, abs=1e-6
        )


@pytest.mark.parametrize("n", [2, 4, 10])
def test_target_risk_with_a_cap_of_exactly_one_over_n(n):
    inputs = make_inputs(n=n, seed=4, cap=1 / n)
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    equal = run.results[0]
    assert limits.lowest == 0
    assert limits.fully_invested_from == limits.highest == pytest.approx(equal.volatility)
    assert limits.tangency == pytest.approx(equal.volatility)
    top = target_risk_portfolio(inputs, run, frontier, limits.highest)
    assert list(top.points.index) == ["with_cash", "fully_invested"]
    assert np.allclose(top.weights.to_numpy(), 1 / n, atol=1e-9)
    assert np.allclose(top.points["cash"], 0, atol=1e-9)
    half = target_risk_portfolio(inputs, run, frontier, limits.highest / 2)
    assert list(half.points.index) == ["with_cash"]
    assert np.allclose(half.weights.to_numpy(), 0.5 / n, atol=1e-9)
    assert half.points.loc["with_cash", "cash"] == pytest.approx(0.5)
    line = capital_market_line(inputs, run, frontier)
    assert line.points.loc["tangency", "volatility"] == pytest.approx(equal.volatility)
    assert line.points.loc["end", "volatility"] == pytest.approx(equal.volatility)


def test_target_risk_without_a_maximum_sharpe_portfolio():
    inputs = make_inputs(seed=1, rf=0.50)  # nothing beats 50%
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    assert limits.tangency is None
    assert limits.lowest == limits.fully_invested_from == frontier.points["volatility"].iloc[0]
    target = (limits.lowest + limits.highest) / 2
    result = target_risk_portfolio(inputs, run, frontier, target)
    assert list(result.points.index) == ["fully_invested"]
    assert result.points.loc["fully_invested", "volatility"] == pytest.approx(target, abs=1e-6)
    assert result.points.loc["fully_invested", "sharpe"] < 0
    with pytest.raises(ValueError, match="outside"):
        target_risk_portfolio(inputs, run, frontier, limits.lowest / 2)


def test_target_outside_the_range_is_refused():
    inputs = make_inputs(cap=0.3)
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    for target in (-0.01, limits.highest + 1e-4, 1.0):
        with pytest.raises(ValueError, match="outside"):
            target_risk_portfolio(inputs, run, frontier, target)


def test_a_target_a_hair_outside_the_range_is_held_at_the_end(case):
    # Review D1: the range check allows TARGET_TOLERANCE of slack for a float that drifted;
    # inside that slack the target is held at the end, at the bottom as at the top, so a
    # target of -5e-07 is all cash and never negative weights with cash above 1.
    inputs, cap, run, frontier, _ = case
    limits = target_risk_range(frontier)
    assert limits.lowest == 0.0
    for asked, end in ((-5e-7, limits.lowest), (limits.highest + 5e-7, limits.highest)):
        held = target_risk_portfolio(inputs, run, frontier, asked)
        exact = target_risk_portfolio(inputs, run, frontier, end)
        assert held.target == end
        assert held.points.equals(exact.points) and held.weights.equals(exact.weights)
        assert held.weights.to_numpy().min() >= 0 and held.points["cash"].between(0, 1).all()
    zero = target_risk_portfolio(inputs, run, frontier, -5e-7)
    assert (zero.weights.to_numpy() == 0).all() and zero.points.loc["with_cash", "cash"] == 1
    for outside in (-2e-6, limits.highest + 2e-6, np.nan):
        with pytest.raises(ValueError, match="outside"):
            target_risk_portfolio(inputs, run, frontier, outside)


def test_a_target_a_hair_below_the_range_without_a_maximum_sharpe_portfolio():
    inputs = make_inputs(seed=1, rf=0.50)  # the range starts at the minimum-variance volatility
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    held = target_risk_portfolio(inputs, run, frontier, limits.lowest - 5e-7)
    assert held.target == limits.lowest and list(held.points.index) == ["fully_invested"]
    assert (held.weights.loc["fully_invested"] == frontier.weights.iloc[0]).all()
    with pytest.raises(ValueError, match="outside"):
        target_risk_portfolio(inputs, run, frontier, limits.lowest - 2e-6)


def test_the_shipped_work_limits_are_the_ones_documented():
    # Review T1: the two budget tests replace these constants, so their values are pinned here.
    assert frontier_module.TARGET_RISK_MAX_SOLVES == 20
    assert frontier_module.TARGET_RISK_MAX_EVALUATIONS == 2000
    assert TARGET_TOLERANCE == 1e-6


def test_target_risk_portfolio_that_misses_its_volatility_raises(monkeypatch):
    inputs = make_inputs(seed=0)
    _, frontier = built(inputs)
    target = frontier.points["volatility"].iloc[[3, 4]].mean()
    assert frontier_weights_at_volatility(inputs, frontier, target) is not None
    # A root search that stops at the lower frontier point: the wrong volatility.
    monkeypatch.setattr("optimizer.frontier.brentq", lambda miss, low, high, **kwargs: low)
    with pytest.raises(OptimizationError, match="did not settle") as caught:
        frontier_weights_at_volatility(inputs, frontier, target)
    assert "target-risk volatility" in caught.value.detail


def test_target_on_a_frontier_point_returns_that_point():
    inputs = make_inputs(seed=0, cap=0.3)
    _, frontier = built(inputs)
    for i in (0, 7, len(frontier.points) - 1):
        w = frontier_weights_at_volatility(inputs, frontier, frontier.points["volatility"].iloc[i])
        assert (w == frontier.weights.iloc[i].to_numpy()).all()


def test_preset_cloud_line_and_target_risk():
    for cap in (1.0, 0.30, 0.15, 0.12):
        inputs = preset_inputs(cap)
        run, frontier = built(inputs)
        w = random_cloud(inputs).weights.to_numpy()
        assert np.abs(w.sum(axis=1) - 1).max() < TOL and w.min() >= 0 and w.max() <= cap + TOL
        line = capital_market_line(inputs, run, frontier)
        assert line.slope == max_sharpe(run).sharpe
        limits = target_risk_range(frontier)
        for target in np.linspace(limits.lowest, limits.highest, 25):
            result = target_risk_portfolio(inputs, run, frontier, float(target))
            assert (np.abs(result.points["volatility"] - target) <= TARGET_TOLERANCE).all()
            assert np.allclose(result.weights.sum(axis=1) + result.points["cash"], 1, atol=1e-9)
            assert result.weights.to_numpy().min() >= 0
            assert result.weights.to_numpy().max() <= cap + 1e-9


def test_target_risk_gives_up_after_a_fixed_number_of_solves(monkeypatch):
    inputs = make_inputs(seed=0)
    run, frontier = built(inputs)
    target = float(frontier.points["volatility"].iloc[[3, 4]].mean())
    assert target_risk_portfolio(inputs, run, frontier, target).target == target
    monkeypatch.setattr(frontier_module, "TARGET_RISK_MAX_SOLVES", 1)
    with pytest.raises(OptimizationError, match="This took too long for these assets") as caught:
        target_risk_portfolio(inputs, run, frontier, target)
    assert "\u2014" not in str(caught.value) and caught.value.detail


def test_target_risk_gives_up_after_a_fixed_number_of_evaluations(monkeypatch):
    # The limit that bounds the work whatever the solver does: evaluations of the variance,
    # counted over the whole search. A count, not a clock, so the outcome is the same each time.
    inputs = make_inputs(n=30, seed=1, cap=0.1)
    run, frontier = built(inputs)
    limits = target_risk_range(frontier)
    target = float((limits.fully_invested_from + limits.highest) / 2)
    counted = []
    real = frontier_module.solve

    def counting(objective, **kwargs):
        def objective_counted(w):
            counted.append(1)
            return objective(w)

        return real(objective=objective_counted, **kwargs)

    monkeypatch.setattr(frontier_module, "solve", counting)
    result = target_risk_portfolio(inputs, run, frontier, target)
    used = len(counted)
    assert 2 <= used <= frontier_module.TARGET_RISK_MAX_EVALUATIONS / 4  # far from the limit
    # One evaluation fewer than it needs: the plain message, every time.
    monkeypatch.setattr(frontier_module, "TARGET_RISK_MAX_EVALUATIONS", used - 1)
    for _ in range(2):
        counted.clear()
        with pytest.raises(OptimizationError) as caught:
            target_risk_portfolio(inputs, run, frontier, target)
        assert str(caught.value) == frontier_module.TOO_LONG
        assert "evaluations" in caught.value.detail and len(counted) == used
    # Exactly what it needs: the same answer as without a limit.
    monkeypatch.setattr(frontier_module, "TARGET_RISK_MAX_EVALUATIONS", used)
    again = target_risk_portfolio(inputs, run, frontier, target)
    assert again.weights.equals(result.weights) and again.points.equals(result.points)
    # The frontier itself is not limited by it.
    monkeypatch.setattr(frontier_module, "TARGET_RISK_MAX_EVALUATIONS", 0)
    assert efficient_frontier(inputs, run).points.equals(frontier.points)
