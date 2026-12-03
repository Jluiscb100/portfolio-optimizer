"""The efficient frontier under the same constraints as the methods, as plain data to plot."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from optimizer.estimators import Inputs
from optimizer.methods import METHODS, MinVariance, OptimizationError
from optimizer.methods.max_sharpe import max_return_weights
from optimizer.methods.solver import solve
from optimizer.metrics import RunResult

# The line is drawn as straight segments between points, so the points must be dense wherever
# the curve bends or runs long. Equal steps in expected return are not: they are small steps in
# volatility at the low-risk end and very large ones at the top. So the line is built in two
# passes: FRONTIER_POINTS equally spaced in expected return, then every segment is checked at
# its middle against the true curve and split until it is close enough (FRONTIER_TOLERANCE).
FRONTIER_POINTS = 11  # first pass; the line has at least twice as many points, more where it bends
# The guarantee: at any expected return, the drawn line is at most this fraction of the line's
# width in volatility to the right of the true frontier (and never left of it). A segment is
# accepted when it is within half of it at its middle, which bounds the whole segment because
# the frontier's volatility is a convex function of its return.
FRONTIER_TOLERANCE = 0.005
FRONTIER_MAX_POINTS = 200  # a stop for the splitting; not reached on any input tried
SAME_VOLATILITY = 1e-9  # volatilities this close are the same (solver noise is below it)
RETURN_TOLERANCE = 1e-7  # how closely a frontier point must hit its target return
# Stopping tolerances for the frontier's solves. The tightest one the methods use (1e-12) is
# below what the solver can confirm for these problems: it reaches the answer in a few
# iterations and then spends hundreds more, with about ten evaluations each, failing to prove
# it (one target-risk solve at 40 assets: 516 iterations and 5,442 evaluations, 1.3 s, before
# giving up at 1e-12; 2 iterations at 1e-10). Dozens of solves per line make that the
# difference between a fraction of a second and several. What the looser tolerance costs: the
# variance is still right to ten digits, the weights to about 1e-5 where the curve is flat.
FRONTIER_FTOLS = (1e-10, 1e-8)
FRONTIER_MAX_ITERATIONS = 200  # per tolerance; a frontier solve normally needs under 30


@dataclass
class Frontier:
    points: pd.DataFrame  # one row per point, lowest volatility first:
    #                       columns volatility, expected_return, sharpe
    weights: pd.DataFrame  # same rows as `points`; one column per asset, each row sums to 1
    methods: pd.DataFrame  # index = method key, in the fixed order, only the methods that
    #                        solved: columns name, volatility, expected_return, sharpe
    unchecked_segments: int = 0  # segments of the line not confirmed within FRONTIER_TOLERANCE
    #                              of the true curve; above 0 the line is approximate


def min_volatility_weights(
    inputs: Inputs,
    target_return: float,
    start: np.ndarray,
    on_evaluation: Callable[[], None] | None = None,
) -> np.ndarray:
    """The lowest-volatility portfolio with that expected return: long-only, summing to 1,
    within the cap. Raises OptimizationError if the solver has no answer.

    `on_evaluation`, if given, is called every time the solver evaluates the variance, so a
    caller can count the work and stop it (see `frontier_weights_at_volatility`)."""
    mu = inputs.mu.to_numpy()
    cov = inputs.cov.to_numpy()
    variance_scale = np.trace(cov) / len(mu)
    return_scale = np.abs(mu).max()
    hits_target = {
        "type": "eq",
        "fun": lambda w: (w @ mu - target_return) / return_scale,
        "jac": lambda w: mu / return_scale,
    }

    def variance(w):
        if on_evaluation:
            on_evaluation()
        return w @ cov @ w / variance_scale

    w = solve(
        objective=variance,
        gradient=lambda w: 2 * cov @ w / variance_scale,
        start=start,
        max_weight=inputs.max_weight,
        extra_constraints=[hits_target],
        ftols=FRONTIER_FTOLS,
        max_iterations=FRONTIER_MAX_ITERATIONS,
    )
    if abs(w @ mu - target_return) > RETURN_TOLERANCE:
        raise OptimizationError(
            "The calculation did not settle on an answer for these assets and settings.",
            detail=f"frontier point misses its target return by {w @ mu - target_return!r}",
        )
    return w


def refined(inputs: Inputs, rows: list[np.ndarray]) -> tuple[list[np.ndarray], int]:
    """Frontier portfolios `rows` (ordered by expected return) with points added until every
    straight segment is within FRONTIER_TOLERANCE of the true curve, and the number of
    segments for which that could not be confirmed (normally 0).

    Each segment is checked where a chord of a convex curve is typically furthest from it, in
    the middle: the lowest-volatility portfolio for the middle return is solved and added to
    the line, and if the segment was further from it than allowed its two halves are checked
    in turn. A middle the solver cannot find leaves its segment as it is, and that segment is
    counted as unchecked; so are the segments not reached when the splitting stops at
    FRONTIER_MAX_POINTS.
    """
    mu = inputs.mu.to_numpy()
    cov = inputs.cov.to_numpy()

    def volatility(w):
        return np.sqrt(w @ cov @ w)

    width = volatility(rows[-1]) - volatility(rows[0])
    allowed = max(FRONTIER_TOLERANCE / 2 * width, SAME_VOLATILITY)
    rows = list(rows)
    unchecked = 0
    i = 0
    while i < len(rows) - 1 and len(rows) < FRONTIER_MAX_POINTS:
        left, right = rows[i], rows[i + 1]
        try:
            middle = min_volatility_weights(inputs, (left @ mu + right @ mu) / 2, start=left)
        except OptimizationError:
            unchecked += 1
            i += 1
            continue
        gap = (volatility(left) + volatility(right)) / 2 - volatility(middle)
        rows.insert(i + 1, middle)
        if gap <= allowed:
            i += 2  # both halves are closer still
    return rows, unchecked + len(rows) - 1 - i  # plus the segments the stop left unvisited


def efficient_frontier(inputs: Inputs, run: RunResult, n_points: int = FRONTIER_POINTS) -> Frontier:
    """The efficient frontier from the minimum-variance portfolio up to the highest-return
    portfolio the cap allows, plus where each method of `run` sits.

    Every point is a long-only portfolio that sums to 1 within the cap, the same constraints
    as the methods, and has the lowest volatility for its expected return. Volatility and
    return use the same mu and cov as everything else.

    The points are placed so that straight segments between them show the true curve: at any
    expected return the drawn line is within FRONTIER_TOLERANCE of the line's width in
    volatility of the true frontier (see `refined`). `n_points` (at least 2) is the number of
    points of the first pass, equally spaced in expected return; the result has about twice as
    many, more where the curve bends, so the number of rows varies from one input to the
    next (at most FRONTIER_MAX_POINTS). When maximum Sharpe has a result it is one of the
    points, with the weights of `run`, so its marker is on the drawn line. The first point is the
    minimum-variance portfolio and the last the highest-return portfolio.

    When only one portfolio is possible (a cap of exactly 1/N) or all expected returns are
    equal, the frontier is a single point. A point the solver cannot find is left out; the
    two ends are always there, so the line is still drawn. `unchecked_segments` tells the
    caller when that cost the guarantee above: it counts the segments that could not be
    checked against the true curve (see `refined`). It is 0 on every input tried; above 0 the
    line is approximate and the caller should say so. A first-pass point left out is not
    counted by itself, because the stretch it leaves is checked like any other segment.
    Raises OptimizationError if the minimum-variance portfolio itself cannot be found.
    """
    if n_points < 2:
        raise ValueError("n_points must be at least 2: the two ends of the frontier.")
    mu = inputs.mu.to_numpy()
    cov = inputs.cov.to_numpy()
    lowest = MinVariance().weights(inputs).to_numpy()
    highest = max_return_weights(mu, min(inputs.max_weight, 1.0))
    low, high = lowest @ mu, highest @ mu

    rows = [lowest]
    unchecked = 0
    if high - low > RETURN_TOLERANCE:
        targets = list(np.linspace(low, high, n_points)[1:-1])
        # Maximum Sharpe takes the place of the first-pass point nearest to it.
        tangency = next((r.weights.to_numpy() for r in run.results if r.key == "max_sharpe"), None)
        margin = RETURN_TOLERANCE + 1e-6 * (high - low)
        if tangency is not None and low + margin < tangency @ mu < high - margin:
            nearest = np.abs(np.array(targets) - tangency @ mu).argmin() if targets else 0
            targets[nearest : nearest + 1] = [tangency @ mu]
        else:
            tangency = None
        for target in targets:
            if tangency is not None and target == tangency @ mu:
                rows.append(tangency)
                continue
            try:
                rows.append(min_volatility_weights(inputs, target, start=rows[-1]))
            except OptimizationError:
                continue
        rows, unchecked = refined(inputs, [*rows, highest])
    weights = np.array(rows)

    expected_return = weights @ mu
    volatility = np.sqrt(np.einsum("ij,jk,ik->i", weights, cov, weights))
    points = pd.DataFrame(
        {
            "volatility": volatility,
            "expected_return": expected_return,
            "sharpe": (expected_return - inputs.rf) / volatility,
        }
    )
    names = {method.key: method.name for method in METHODS}
    methods = pd.DataFrame(
        {
            "name": [names[r.key] for r in run.results],
            "volatility": [r.volatility for r in run.results],
            "expected_return": [r.expected_return for r in run.results],
            "sharpe": [r.sharpe for r in run.results],
        },
        index=pd.Index([r.key for r in run.results], name="key"),
    )
    return Frontier(points, pd.DataFrame(weights, columns=inputs.mu.index), methods, unchecked)


def asset_points(inputs: Inputs) -> pd.DataFrame:
    """Each asset held on its own, measured with the same mu and cov as everything else.

    One row per asset, in the inputs' order (index: the tickers); columns `volatility` (the
    square root of the asset's own variance in `cov`, so it follows the chosen covariance
    estimator) and `expected_return` (its own average return in `mu`)."""
    return pd.DataFrame(
        {
            "volatility": np.sqrt(np.diag(inputs.cov.to_numpy())),
            "expected_return": inputs.mu.to_numpy(),
        },
        index=inputs.mu.index,
    )


# The random-portfolio cloud ------------------------------------------------------------------

# 5,000 portfolios of 10 assets take about 10 ms to draw and evaluate (20,000: 35 to 65 ms),
# so the calculation does not limit the number; what the browser has to receive and draw does.
# 5,000 dots already fill the region and keep the chart light.
CLOUD_PORTFOLIOS = 5000
CLOUD_SEED = 0
# Each portfolio starts from one uniform number per asset raised to a power p, with p drawn
# between 1 and this value (evenly on a log scale). p = 1 gives well-spread mixes, a large p
# puts nearly everything in one or two assets: 32 is where the cloud of the 10-asset example
# reaches the single-asset corners.
CLOUD_MAX_POWER = 32
CLOUD_CAPTION = (
    "Each dot is a random mix of the same assets, measured with the same historical averages "
    "and covariances as everything else on this chart. It is not a simulation of returns."
)


@dataclass
class Cloud:
    points: pd.DataFrame  # one row per random portfolio: volatility, expected_return, sharpe
    weights: pd.DataFrame  # same rows as `points`; one column per asset, each row sums to 1


def cap_rows(raw: np.ndarray, cap: float) -> np.ndarray:
    """Each row of `raw` (positive numbers) as weights that sum to 1 with nothing above the cap.

    The same rule as `constraints.cap_and_renormalize`, for many portfolios at once: weights
    above the cap are held at the cap and what is left is shared among the others in
    proportion to `raw` (equally if nothing is left to go by). At most N rounds.
    """
    w = raw / raw.sum(axis=1, keepdims=True)
    capped = np.zeros(raw.shape, dtype=bool)
    for _ in range(raw.shape[1]):
        over = w > cap
        if not over.any():
            break
        capped |= over
        share = np.where(capped, 0.0, raw)
        share = np.where(share.sum(axis=1, keepdims=True) > 0, share, ~capped)
        total = share.sum(axis=1, keepdims=True)
        total[total == 0] = 1.0  # every asset of that row is at the cap: nothing to share
        left = 1 - cap * capped.sum(axis=1, keepdims=True)
        w = np.where(capped, cap, share / total * left)
    return w


def random_cloud(
    inputs: Inputs, n_portfolios: int = CLOUD_PORTFOLIOS, seed: int = CLOUD_SEED
) -> Cloud:
    """Random portfolios of the same assets, evaluated with the same mu and cov as the methods.

    This is NOT a simulation of returns: nothing about the future, or about other possible
    pasts, is drawn. Only the weights are random. Each dot answers "what average return and
    volatility would this mix have had with these historical inputs", so the cloud shows the
    region the allowed portfolios cover, and the efficient frontier is its upper-left edge.
    It does not show how likely any outcome is, and where the dots are dense says something
    about how the weights were drawn, nothing about the assets.

    Every portfolio is long-only, sums to 1 and respects the cap. How the weights are drawn:
    one uniform number per asset (the usual way), raised to a power p that differs from one
    portfolio to the next (1 to CLOUD_MAX_POWER), then normalized, with anything above the
    cap held at the cap and the rest shared out (`cap_rows`). The power is what spreads the
    cloud: with p = 1 every portfolio holds a bit of everything and the dots bunch around
    equal weight, with a large p a few assets take nearly everything and the dots reach the
    corners. The same seed gives the same cloud. With a cap of exactly 1/N every row is the
    equal-weight portfolio.
    """
    rng = np.random.default_rng(seed)
    uniform = 1 - rng.random((n_portfolios, len(inputs.mu)))  # in (0, 1]
    power = CLOUD_MAX_POWER ** rng.random((n_portfolios, 1))
    weights = cap_rows(uniform**power, min(inputs.max_weight, 1.0))

    expected_return = weights @ inputs.mu.to_numpy()
    volatility = np.sqrt(np.einsum("ij,jk,ik->i", weights, inputs.cov.to_numpy(), weights))
    points = pd.DataFrame(
        {
            "volatility": volatility,
            "expected_return": expected_return,
            "sharpe": (expected_return - inputs.rf) / volatility,
        }
    )
    return Cloud(points, pd.DataFrame(weights, columns=inputs.mu.index))


# The capital market line ---------------------------------------------------------------------

NO_TANGENCY = "Maximum Sharpe has no result, so there is no capital market line to draw."


@dataclass
class CapitalMarketLine:
    points: pd.DataFrame  # index risk_free, tangency, end (in that order): columns volatility,
    #                       expected_return. No rows when there is no line.
    slope: float | None  # the maximum Sharpe ratio; None when there is no line
    reason: str | None  # plain English, why there is no line; None when there is one


def capital_market_line(
    inputs: Inputs, run: RunResult, frontier: Frontier, max_volatility: float | None = None
) -> CapitalMarketLine:
    """The straight line from the risk-free rate through the maximum-Sharpe portfolio.

    Three points: `risk_free` (volatility 0, the risk-free rate), `tangency` (the maximum
    Sharpe portfolio of `run`, with the numbers of its result) and `end`, further along the
    same line: expected_return = rf + slope x volatility, with slope the maximum Sharpe ratio.

    From `risk_free` to `tangency` the line is made of mixes of cash and the maximum-Sharpe
    portfolio that anyone can hold. From `tangency` to `end` it would take borrowing at the
    risk-free rate, which this app does not offer: that stretch is theory, to be drawn as
    such. `end` is at `max_volatility` if given, else at the right end of the frontier, and
    never left of `tangency`.

    When maximum Sharpe has no result (nothing within the cap beats the risk-free rate, or
    the solver failed) there is no line: `points` has no rows, `slope` is None and `reason`
    says why. Never raises for that.
    """
    columns = ["volatility", "expected_return"]
    tangency = next((r for r in run.results if r.key == "max_sharpe"), None)
    if tangency is None:
        reason = run.failures.get("max_sharpe", NO_TANGENCY)
        return CapitalMarketLine(pd.DataFrame(columns=columns, dtype=float), None, reason)
    if max_volatility is None:
        max_volatility = frontier.points["volatility"].iloc[-1]
    end = max(max_volatility, tangency.volatility)
    points = pd.DataFrame(
        [
            [0.0, inputs.rf],
            [tangency.volatility, tangency.expected_return],
            [end, inputs.rf + tangency.sharpe * end],
        ],
        index=["risk_free", "tangency", "end"],
        columns=columns,
    )
    return CapitalMarketLine(points, tangency.sharpe, None)


# The target-risk portfolio -------------------------------------------------------------------

TARGET_TOLERANCE = 1e-6  # how closely a target-risk portfolio must hit its volatility
# Near its top end the frontier can gain a lot of volatility for very little return, so the
# return is searched much more finely than the volatility has to be met.
RETURN_SEARCH_TOLERANCE = 1e-12
# The work one target may cost, so a slider can never hang the page. Two fixed limits, both
# counts and neither a clock, so the same input always ends the same way: at most this many
# steps in the search (it needs 4 to 7), and at most this many evaluations of the variance by
# the solver over all of them (the most seen on 1,260 targets of 30 to 50 assets is 204; a
# search that stalls as described above needs many thousands). At 50 assets 2,000
# evaluations take about half a second.
TARGET_RISK_MAX_SOLVES = 20
TARGET_RISK_MAX_EVALUATIONS = 2000
TOO_LONG = "This took too long for these assets. Try a different target or fewer assets."


@dataclass
class TargetRiskRange:
    lowest: float  # the slider's minimum: 0 when cash can be mixed in, else fully_invested_from
    fully_invested_from: float  # minimum-variance volatility: no all-stock mix goes below it
    tangency: float | None  # volatility of the maximum-Sharpe portfolio; None without one
    highest: float  # the slider's maximum: volatility of the highest-return portfolio


@dataclass
class TargetRisk:
    target: float  # the volatility asked for (held at the end of the range if a hair outside)
    points: pd.DataFrame  # index: with_cash and fully_invested, only the rows that exist;
    #                       columns volatility, expected_return, sharpe, cash
    weights: pd.DataFrame  # same rows; one column per asset, as shares of the whole
    #                        portfolio: a row plus its cash sums to 1


def target_risk_range(frontier: Frontier) -> TargetRiskRange:
    """The volatilities `target_risk_portfolio` accepts, for the slider's limits.

    Without borrowing, no portfolio is both efficient and more volatile than the
    highest-return portfolio (the right end of the frontier), so that is the top. With a
    maximum-Sharpe portfolio any volatility down to 0 can be reached by keeping part in cash;
    without one there is no mix with cash to show, so the range covers the fully invested
    portfolios only and starts at the minimum-variance volatility.
    `lowest` and `highest` are equal when there is no maximum-Sharpe portfolio and only one
    point on the frontier.
    """
    volatility = frontier.points["volatility"]
    has_tangency = "max_sharpe" in frontier.methods.index
    tangency = float(frontier.methods.loc["max_sharpe", "volatility"]) if has_tangency else None
    return TargetRiskRange(
        lowest=0.0 if has_tangency else float(volatility.iloc[0]),
        fully_invested_from=float(volatility.iloc[0]),
        tangency=tangency,
        highest=float(volatility.iloc[-1]),
    )


def frontier_weights_at_volatility(inputs: Inputs, frontier: Frontier, target: float) -> np.ndarray:
    """The frontier portfolio with that volatility: the highest expected return among the
    long-only portfolios that sum to 1 within the cap and are no more volatile than `target`.

    `target` must lie between the two ends of the frontier. Along the frontier volatility
    grows with expected return, so the expected return whose lowest-volatility portfolio has
    exactly the target volatility is found by Brent's root search between the two frontier
    points on either side of the target. The answer is therefore always a frontier portfolio.
    Raises OptimizationError if a solve fails, if the volatility found is not the target, or
    (with the TOO_LONG message) if the search uses up its steps or its evaluations.
    """
    cov = inputs.cov.to_numpy()
    volatility = frontier.points["volatility"].to_numpy()
    on_frontier = frontier.weights.to_numpy()
    nearest = np.abs(volatility - target).argmin()
    if abs(volatility[nearest] - target) <= SAME_VOLATILITY:
        return on_frontier[nearest]
    below = np.flatnonzero(volatility < target)[-1]
    expected_return = frontier.points["expected_return"].to_numpy()
    low, high = expected_return[below], expected_return[below + 1]
    known = {low: volatility[below], high: volatility[below + 1]}  # the two frontier points
    evaluations = 0

    def count():
        nonlocal evaluations
        evaluations += 1
        if evaluations > TARGET_RISK_MAX_EVALUATIONS:
            detail = f"more than {TARGET_RISK_MAX_EVALUATIONS} evaluations of the variance"
            raise OptimizationError(TOO_LONG, detail=detail)

    def miss(target_return):
        if target_return in known:
            return known[target_return] - target
        w = min_volatility_weights(inputs, target_return, on_frontier[below], count)
        return np.sqrt(w @ cov @ w) - target

    try:
        found = brentq(
            miss, low, high, xtol=RETURN_SEARCH_TOLERANCE, maxiter=TARGET_RISK_MAX_SOLVES
        )
    except RuntimeError as error:  # scipy: the search used up its solves
        raise OptimizationError(TOO_LONG, detail=str(error)) from error
    w = min_volatility_weights(inputs, found, on_frontier[below], count)
    if abs(np.sqrt(w @ cov @ w) - target) > TARGET_TOLERANCE:
        raise OptimizationError(
            "The calculation did not settle on an answer for these assets and settings.",
            detail=f"target-risk volatility {np.sqrt(w @ cov @ w)!r} for a target of {target!r}",
        )
    return w


def target_risk_portfolio(
    inputs: Inputs, run: RunResult, frontier: Frontier, target: float
) -> TargetRisk:
    """The best portfolio for a chosen volatility, with and without cash.

    Rules: long-only, no borrowing. The stocks are always a portfolio that sums to 1 within
    the cap; "with cash" means holding a share y of that portfolio and 1 - y at the risk-free
    rate, with 0 <= y <= 1 (the cap applies to the stock portfolio, not to its share of the
    total).

    Two rows, each present only when it exists:

    - `with_cash`: the highest expected return at that volatility when cash is allowed.
      Up to the maximum-Sharpe (tangency) volatility it is the point of the capital market
      line: y = target / tangency volatility in the maximum-Sharpe portfolio and the rest in
      cash, expected return rf + maximum Sharpe x target. At the tangency volatility it is
      the maximum-Sharpe portfolio itself (no cash). Above it, going further up the line
      would need borrowing, so the best is the fully invested portfolio below, with no cash.
      Absent when maximum Sharpe has no result.
    - `fully_invested`: the highest expected return at that volatility with everything in
      stocks, the point of the efficient frontier at that volatility. Absent below the
      minimum-variance volatility, where no such portfolio exists.

    Below the tangency volatility `with_cash` has the higher return of the two, at it they
    are the same portfolio, above it they are the same row. Volatility equals the target
    within TARGET_TOLERANCE. `sharpe` is NaN for the one point with zero volatility (all cash).

    `target` must be within `target_risk_range(frontier)` (`lowest` to `highest`), else
    ValueError. A target outside it by no more than TARGET_TOLERANCE (a float that drifted)
    is held at that end of the range, at both ends alike, and the `target` returned is the
    one held; so weights and cash are never negative.
    `run` and `frontier` must come from the same `inputs`. Raises
    OptimizationError if the solver cannot find the fully invested portfolio, or, with the
    plain message TOO_LONG, if finding it would take more than a fixed amount of work
    (TARGET_RISK_MAX_SOLVES search steps, TARGET_RISK_MAX_EVALUATIONS evaluations).
    """
    limits = target_risk_range(frontier)
    if not limits.lowest - TARGET_TOLERANCE <= target <= limits.highest + TARGET_TOLERANCE:
        raise ValueError(
            f"The target volatility {target!r} is outside {limits.lowest!r} to {limits.highest!r}."
        )
    target = min(max(target, limits.lowest), limits.highest)
    rows = {}  # label -> (weights as shares of the whole portfolio, cash)

    if target >= limits.fully_invested_from - TARGET_TOLERANCE:
        clipped = min(max(target, limits.fully_invested_from), limits.highest)
        invested = frontier_weights_at_volatility(inputs, frontier, clipped)
        rows["fully_invested"] = (invested, 0.0)

    tangency = next((r for r in run.results if r.key == "max_sharpe"), None)
    if tangency is not None:
        if target <= tangency.volatility:
            share = target / tangency.volatility
            rows = {"with_cash": (share * tangency.weights.to_numpy(), 1 - share)} | rows
        else:
            rows = {"with_cash": rows["fully_invested"]} | rows

    weights = np.array([w for w, _ in rows.values()])
    cash = np.array([c for _, c in rows.values()])
    expected_return = weights @ inputs.mu.to_numpy() + cash * inputs.rf
    volatility = np.sqrt(np.einsum("ij,jk,ik->i", weights, inputs.cov.to_numpy(), weights))
    excess = expected_return - inputs.rf
    sharpe = np.divide(excess, volatility, out=np.full(len(rows), np.nan), where=volatility > 0)
    points = pd.DataFrame(
        {
            "volatility": volatility,
            "expected_return": expected_return,
            "sharpe": sharpe,
            "cash": cash,
        },
        index=list(rows),
    )
    weights = pd.DataFrame(weights, index=list(rows), columns=inputs.mu.index)
    return TargetRisk(target, points, weights)
