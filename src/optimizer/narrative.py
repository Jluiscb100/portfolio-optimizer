"""The one-sentence answer: templates filled with computed values, nothing else.

Every number in the sentence is formatted from a field of the results or the inputs; the words
are fixed. The sentence describes what the methods did on this history. It is not advice.

Two rules keep it true. It only speaks for the methods that have a result: a method in
`failures` is never named, and no template says "every method" unless every method solved.
And methods that end at the same weights are one portfolio: they are never set against each
other, and ties go to the first method in the fixed order, never to the last bit of a float.
"""

import numpy as np

from optimizer.estimators import Inputs
from optimizer.methods import METHODS
from optimizer.methods.max_sharpe import max_return_weights
from optimizer.metrics import PortfolioResult, RunResult

SAME_WEIGHTS_TOLERANCE = 1e-6

# How the highest Sharpe ratio is said in plain words. The one place this wording lives.
GLOSS = "averaged the most return for the risk it took"

BEST_AND_STEADIEST = (
    "{scope}, {best} {gloss}, {best_return} a year with "
    "swings (volatility) of about {best_volatility}, while {steadiest} was the steadiest mix, "
    "with swings of about {steadiest_volatility}."
)
ONE_METHOD_IS_BOTH = (
    "{scope}, {best} was both the steadiest mix and the one that {gloss}: "
    "{best_return} a year with swings (volatility) of about {best_volatility}."
)
SHARED_MIX_IS_BOTH = (
    "{scope}, {best} end at the same mix, which was both the steadiest mix and the one that "
    "{gloss}: {best_return} a year with swings (volatility) of about {best_volatility}."
)
NOTHING_BEATS_RISK_FREE = (
    "{scope}, no mix of these assets within the limits averaged more than the "
    "risk-free rate of {risk_free}, so there is no best trade-off to show; the steadiest mix "
    "was {steadiest}, with swings (volatility) of about {steadiest_volatility} a year."
)
NOTHING_BEATS_RISK_FREE_SOME_FAILED = (
    "{scope}, no mix of these assets within the limits averaged more than the "
    "risk-free rate of {risk_free}; the steadiest of the {solved} methods that could be "
    "computed was {steadiest}, with swings (volatility) of about {steadiest_volatility} a year."
)
NONE_ABOVE_RISK_FREE = (
    "{scope}, the steadiest mix was {steadiest}, with swings (volatility) of about "
    "{steadiest_volatility} a year, and none of them averaged more than the risk-free rate "
    "of {risk_free}."
)
SAME_MIX_EQUAL = (
    "{scope_all} end at the same mix here, {weight} in each of the {n_assets} assets, which "
    "averaged {mix_return} a year with swings (volatility) of about {mix_volatility}."
)
SAME_MIX = (
    "{scope_all} end at the same mix here, which averaged {mix_return} a year with swings "
    "(volatility) of about {mix_volatility}."
)
ONE_SOLVED = (
    "Only {best} could be computed for this period: it averaged {mix_return} a year with "
    "swings (volatility) of about {mix_volatility}."
)
SINGLE_ASSET = (
    "With a single asset there is nothing to split: every method holds 100% of {asset}, "
    "which averaged {mix_return} a year with swings (volatility) of about {mix_volatility}."
)
SINGLE_ASSET_SOME_FAILED = (
    "With a single asset there is nothing to split: {asset} averaged {mix_return} a year "
    "with swings (volatility) of about {mix_volatility}."
)
NO_RESULT = "None of the methods could be computed for these assets and settings."

# Which methods the sentence speaks for. The one place these phrases live.
ALL_SOLVED = "Over this period"
SOME_SOLVED = "Of the {solved} methods that could be computed for this period"
ALL_SOLVED_SAME = "All {solved} methods"
SOME_SOLVED_SAME = "The {solved} methods that could be computed"


def format_percent(value: float) -> str:
    """A percentage as the sentence prints it: one decimal, never "-0.0%"."""
    return f"{round(value, 3) + 0.0:.1%}"


percent = format_percent


def same_mix(a: PortfolioResult, b: PortfolioResult) -> bool:
    return np.allclose(a.weights, b.weights, atol=SAME_WEIGHTS_TOLERANCE)


def distinct_portfolios(results: list[PortfolioResult]) -> list[list[PortfolioResult]]:
    """The results grouped by mix, groups and members in the fixed order of the methods."""
    groups = []
    for result in results:
        group = next((g for g in groups if same_mix(result, g[0])), None)
        if group is None:
            groups.append([result])
        else:
            group.append(result)
    return groups


def joined(names: list[str]) -> str:
    """ "A", "A and B", "A, B and C"."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def one_sentence_answer(run: RunResult, inputs: Inputs) -> str:
    """The sentence shown above the results, for the results of `run_all(inputs)`."""
    results = run.results
    if not results:
        return NO_RESULT
    names = {method.key: method.name for method in METHODS}
    solved = len(results)
    complete = not run.failures
    n_assets = len(inputs.mu)
    first = results[0]
    values = {
        "gloss": GLOSS,
        "solved": solved,
        "scope": ALL_SOLVED if complete else SOME_SOLVED.format(solved=solved),
        "scope_all": (ALL_SOLVED_SAME if complete else SOME_SOLVED_SAME).format(solved=solved),
        "risk_free": format_percent(inputs.rf),
        "n_assets": n_assets,
        "asset": inputs.mu.index[0],
        "weight": format_percent(1 / n_assets),
        "best": names[first.key],
        "mix_return": format_percent(first.expected_return),
        "mix_volatility": format_percent(first.volatility),
    }

    if n_assets == 1:
        return (SINGLE_ASSET if complete else SINGLE_ASSET_SOME_FAILED).format(**values)
    if solved == 1:
        return ONE_SOLVED.format(**values)
    portfolios = distinct_portfolios(results)
    if len(portfolios) == 1:
        equal = np.allclose(first.weights, 1 / n_assets, atol=SAME_WEIGHTS_TOLERANCE)
        return (SAME_MIX_EQUAL if equal else SAME_MIX).format(**values)

    # One set of numbers per portfolio (its first method's); max and min keep the first of
    # equal values, so a tie goes to the earlier method.
    best = max(portfolios, key=lambda group: group[0].sharpe)
    steadiest = min(portfolios, key=lambda group: group[0].volatility)
    values |= {
        "best": names[best[0].key],
        "best_return": format_percent(best[0].expected_return),
        "best_volatility": format_percent(best[0].volatility),
        "steadiest": names[steadiest[0].key],
        "steadiest_volatility": format_percent(steadiest[0].volatility),
    }
    if best[0].sharpe <= 0:
        # Is it true of every allowed portfolio, or only of the methods that solved?
        excess = inputs.mu.to_numpy() - inputs.rf
        best_possible = max_return_weights(excess, min(inputs.max_weight, 1.0)) @ excess
        if best_possible > 0:
            return NONE_ABOVE_RISK_FREE.format(**values)
        # Maximum Sharpe has no result here by definition; say so if others are missing too.
        values["scope"] = ALL_SOLVED  # the first statement is about every allowed mix
        if set(run.failures) <= {"max_sharpe"}:
            return NOTHING_BEATS_RISK_FREE.format(**values)
        return NOTHING_BEATS_RISK_FREE_SOME_FAILED.format(**values)
    if best is not steadiest:
        return BEST_AND_STEADIEST.format(**values)
    if len(best) == 1:
        return ONE_METHOD_IS_BOTH.format(**values)
    values["best"] = joined([names[result.key] for result in best])
    return SHARED_MIX_IS_BOTH.format(**values)
