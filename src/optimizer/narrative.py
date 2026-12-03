"""The one-sentence answer: templates filled with computed values, nothing else.

Every number in the sentence is formatted from a field of the results or the inputs, or is a
count of methods or assets; the words are fixed. The sentence describes what the methods did
on this history ("with hindsight": they are built and measured on the same period). It is not
advice. "Cash" is the risk-free rate.

Four rules keep it true. It compares only the methods in scope: the ones the visitor ticked
(`selected`), all five by default. It only speaks for the methods that have a result: one
without a result is named only to say so, and "could be computed" is said only when a method
in scope is missing. Methods that end at the same weights are one portfolio: they are never
set against each other. And a tie is decided on what the comparison table shows: portfolios
whose Sharpe ratio prints the same at SHARPE_DECIMALS as the highest are named together, and
so are those whose volatility prints the same as the lowest, so the sentence and the table's
highlights cannot disagree.
"""

from collections.abc import Sequence
from dataclasses import replace

import numpy as np

from optimizer.estimators import Inputs
from optimizer.methods import METHODS, OptimizationError
from optimizer.methods.max_sharpe import max_return_weights
from optimizer.metrics import PortfolioResult, RunResult

SAME_WEIGHTS_TOLERANCE = 1e-6  # every weight within 0.0001 points: the same portfolio
SHARPE_DECIMALS = 2  # the precision at which a Sharpe ratio is shown, and at which it ties
RATE_DECIMALS = 2  # the risk-free rate in percent, as its slider shows it ("4.15%")

# How the highest Sharpe ratio is said in plain words, for one portfolio and for several that
# show the same ratio. The one place this wording lives.
GLOSS = "earned the most above cash for the risk it took"
GLOSS_TIED = "tied for the most above cash for the risk they took"

# Templates start in lower case where an opener or a scope can come first; the first letter of
# the finished sentence is capitalized. A comparison says once that it is made with hindsight:
# its opener is "with hindsight" or "looking back at ...", never both.
# A comparison is a first part about the best trade-off (one portfolio, two tied, or more)
# and an ending about the steadiest. {was} and {mix} agree in number with {steadiest}.
BEST = (
    "{opener}{best} {gloss}, averaging {best_return} a year with swings "
    "(volatility) of about {best_volatility}"
)
TWO_TIED = (
    "{opener}{best} {gloss_tied}, averaging {best_return} and {second_return} a year with "
    "swings (volatility) of about {best_volatility} and {second_volatility}"
)
# Three methods or more, or a shared portfolio among them: no figures, the table has them.
SEVERAL_TIED = "{opener}{best} {gloss_tied}"
WHILE_STEADIEST = (
    ", while {steadiest} {was} the steadiest {mix}, with swings of about {steadiest_volatility}."
)
ALSO_STEADIEST = (
    ", and {steadiest} {was} also the steadiest {mix}, with swings of about {steadiest_volatility}."
)
# After TWO_TIED when the same two are the steadiest: their swings were just given.
BOTH_ALSO_STEADIEST = ", and they were also the steadiest mixes."
ONE_METHOD_IS_BOTH = (
    "{opener}{best} both {gloss} and was the steadiest mix, averaging "
    "{best_return} a year with swings (volatility) of about {best_volatility}."
)
SHARED_PORTFOLIO_IS_BOTH = (
    "{opener}{best} land on the same portfolio here{cause}; that portfolio {gloss} and was the "
    "steadiest mix, averaging {best_return} a year with swings (volatility) of about "
    "{best_volatility}."
)
NOTHING_BEATS_CASH = (
    "no mix of these assets within the limits averaged more than cash ({risk_free} a year), "
    "so there is no best trade-off to show; {opener}the steadiest {mix} {was} {steadiest}, with "
    "swings (volatility) of about {steadiest_volatility} a year."
)
NONE_ABOVE_CASH = (
    "{opener}{steadiest} {was} the steadiest {mix}, with swings (volatility) of "
    "about {steadiest_volatility} a year, and none of them averaged more than cash "
    "({risk_free} a year)."
)
SAME_PORTFOLIO = (
    "{who} land on the same portfolio here{cause}: that portfolio averaged {mix_return} a year "
    "with swings (volatility) of about {mix_volatility}."
)
SAME_PORTFOLIO_EQUAL = (
    "{who} land on the same portfolio here{cause}: {weight} in each of the {n_assets} assets, "
    "averaging {mix_return} a year with swings (volatility) of about {mix_volatility}."
)
ONE_SELECTED = (
    "{best} averaged {mix_return} a year over this period, with swings (volatility) of about "
    "{mix_volatility}."
)
ONE_SELECTED_NO_RESULT = "{missing} has no result for these assets and settings."
ONE_SOLVED = (
    "{scope}only {best} could be computed: it averaged {mix_return} a year with swings "
    "(volatility) of about {mix_volatility}."
)
SINGLE_ASSET = (
    "with a single asset there is nothing to split: every method holds 100% of {asset}, "
    "which averaged {mix_return} a year with swings (volatility) of about {mix_volatility}."
)
SINGLE_ASSET_HELD = (
    "{holders} {hold} 100% of {asset}, which averaged {mix_return} a year with swings "
    "(volatility) of about {mix_volatility}{no_result}."
)
NO_RESULT = "none of the methods could be computed for these assets and settings."
NO_RESULT_SELECTED = (
    "none of the {count} methods you selected could be computed for these assets and settings."
)
NOTHING_SELECTED = "no method is selected."

# Which methods a comparison is among: `count` in scope, `solved` of them with a result. Both
# are at least 2 wherever they are printed. The one place these phrases live.
WITH_HINDSIGHT = "with hindsight, "
LOOKING_BACK_SELECTED = "looking back at the {count} methods you selected, "
LOOKING_BACK_COMPUTED = "looking back at the {count} methods, of which {solved} could be computed, "
LOOKING_BACK_SELECTED_AND_COMPUTED = (
    "looking back at the {count} methods you selected, of which {solved} could be computed, "
)
# The same where nothing is compared: only one method has a result, or all land on one
# portfolio.
SELECTED = "of the {count} methods you selected, "
SELECTED_AND_COMPUTED = "of the {count} methods you selected, {solved} could be computed; "
ALL_OF_THEM = "all {solved} methods"
THOSE_SELECTED = "the {count} methods you selected"
THOSE_COMPUTED = "the {solved} methods that could be computed"
THOSE_SELECTED_AND_COMPUTED = SELECTED_AND_COMPUTED + "they"

SHARED_BY = "the portfolio shared by {methods}"
THEY = "they"
WAS, MIX = "was", "mix"
WERE, MIXES = "were", "mixes"
BECAUSE_OF_THE_CAP = ", because the cap sets the weights"
HOLDS = "holds"
EACH_HOLD = "each hold"
HAS_NO_RESULT = "; {missing} has no result"
HAVE_NO_RESULT = "; {missing} have no result"
BELOW_CASH = " because that return was below cash"


def format_percent(value: float) -> str:
    """A percentage as the sentence prints it: one decimal, never "-0.0%"."""
    return f"{round(value, 3) + 0.0:.1%}"


def format_rate(value: float) -> str:
    """The risk-free rate as the sentence prints it: RATE_DECIMALS in percent, like the slider,
    never "-0.00%"."""
    return f"{round(value * 100, RATE_DECIMALS) + 0.0:.{RATE_DECIMALS}f}%"


def format_sharpe(value: float) -> str:
    """A Sharpe ratio as the comparison table prints it: SHARPE_DECIMALS, never "-0.00"."""
    return f"{round(value, SHARPE_DECIMALS) + 0.0:.{SHARPE_DECIMALS}f}"


def same_weights(a, b) -> bool:
    """Every weight within SAME_WEIGHTS_TOLERANCE, in absolute terms whatever its size."""
    return np.allclose(a, b, rtol=0, atol=SAME_WEIGHTS_TOLERANCE)


def same_mix(a: PortfolioResult, b: PortfolioResult) -> bool:
    return same_weights(a.weights, b.weights)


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


def cap_sets_the_weights(keys: list[str], inputs: Inputs) -> bool:
    """Whether the cap is why these methods land on the same portfolio: True when, with the
    same inputs and no cap, they would not. False when that cannot be computed."""
    if inputs.max_weight >= 1:
        return False
    uncapped = replace(inputs, max_weight=1.0)
    try:
        weights = [m.weights(uncapped).to_numpy() for m in METHODS if m.key in keys]
    except OptimizationError:
        return False
    return not all(same_weights(w, weights[0]) for w in weights)


def joined(names: list[str]) -> str:
    """ "A", "A and B", "A, B and C"."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def sentence(text: str) -> str:
    return text[0].upper() + text[1:]


def one_sentence_answer(
    run: RunResult, inputs: Inputs, selected: Sequence[str] | None = None
) -> str:
    """The sentence shown above the results, for the results of `run_all(inputs)`.

    `selected` holds the keys of the methods to speak for, in any order; None means all five.
    Only those methods are compared and named. An empty selection gives "No method is
    selected."; a key that is not a method raises ValueError.
    """
    names = {method.key: method.name for method in METHODS}
    if selected is None:
        selected = list(names)
    unknown = sorted(set(selected) - set(names))
    if unknown:
        plural = "" if len(unknown) == 1 else "s"
        raise ValueError(f"Unknown method key{plural}: {', '.join(unknown)}.")
    keys = [key for key in names if key in selected]
    if not keys:
        return sentence(NOTHING_SELECTED)

    results = [result for result in run.results if result.key in keys]
    solved_keys = [result.key for result in results]
    missing = [names[key] for key in keys if key not in solved_keys]
    count, solved, n_assets = len(keys), len(results), len(inputs.mu)
    everything = count == len(names)
    complete = not missing
    values = {
        "gloss": GLOSS,
        "count": count,
        "solved": solved,
        "risk_free": format_rate(inputs.rf),
        "n_assets": n_assets,
        "asset": inputs.mu.index[0],
        "weight": format_percent(1 / n_assets),
        "missing": joined(missing) if missing else "",
    }
    if not results:
        if count == 1:
            return sentence(ONE_SELECTED_NO_RESULT.format(**values))
        return sentence((NO_RESULT if everything else NO_RESULT_SELECTED).format(**values))
    first = results[0]
    values |= {
        "best": names[first.key],
        "mix_return": format_percent(first.expected_return),
        "mix_volatility": format_percent(first.volatility),
    }
    if count == 1:
        return sentence(ONE_SELECTED.format(**values))

    if n_assets == 1:
        if everything and complete:
            return sentence(SINGLE_ASSET.format(**values))
        no_result = ""
        if missing:
            no_result = (HAS_NO_RESULT if len(missing) == 1 else HAVE_NO_RESULT).format(**values)
            if missing == [names["max_sharpe"]] and inputs.mu.iloc[0] < inputs.rf:
                no_result += BELOW_CASH
        values |= {
            "holders": joined([names[key] for key in solved_keys]),
            "hold": HOLDS if solved == 1 else EACH_HOLD,
            "no_result": no_result,
        }
        return sentence(SINGLE_ASSET_HELD.format(**values))

    if solved == 1:
        values["scope"] = "" if everything else SELECTED.format(**values)
        return sentence(ONE_SOLVED.format(**values))
    if complete:
        opener = WITH_HINDSIGHT if everything else LOOKING_BACK_SELECTED
    else:
        opener = LOOKING_BACK_COMPUTED if everything else LOOKING_BACK_SELECTED_AND_COMPUTED
    values["opener"] = opener.format(**values)

    portfolios = distinct_portfolios(results)
    if len(portfolios) == 1:
        if complete and solved == 2:
            who = joined([names[key] for key in solved_keys])
        elif complete:
            who = ALL_OF_THEM if everything else THOSE_SELECTED
        else:
            who = THOSE_COMPUTED if everything else THOSE_SELECTED_AND_COMPUTED
        values |= {
            "who": who.format(**values),
            "cause": BECAUSE_OF_THE_CAP if cap_sets_the_weights(solved_keys, inputs) else "",
        }
        equal = same_weights(first.weights, 1 / n_assets)
        return sentence((SAME_PORTFOLIO_EQUAL if equal else SAME_PORTFOLIO).format(**values))

    def label(group):
        """A portfolio by the method that gives it, or by the methods that share it."""
        methods = joined([names[result.key] for result in group])
        return methods if len(group) == 1 else SHARED_BY.format(methods=methods)

    def named(groups):
        """One portfolio by its label; several by their methods, in the fixed order."""
        if len(groups) == 1:
            return label(groups[0])
        tied_keys = [result.key for group in groups for result in group]
        return joined([names[key] for key in keys if key in tied_keys])

    def sharpe(group):
        return max(result.sharpe for result in group)

    def volatility(group):
        return min(result.volatility for result in group)

    # A tie is what the table shows as one: the portfolios that print the same as the lowest
    # volatility are all the steadiest, those that print the same as the highest Sharpe ratio
    # all the best.
    lowest = format_percent(min(volatility(group) for group in portfolios))
    steadiest = [group for group in portfolios if format_percent(volatility(group)) == lowest]
    values |= {
        "steadiest": named(steadiest),
        "steadiest_volatility": lowest,
        "was": WAS if len(steadiest) == 1 else WERE,
        "mix": MIX if len(steadiest) == 1 else MIXES,
    }
    highest = max(sharpe(group) for group in portfolios)
    if highest <= 0:
        # Is it true of every allowed portfolio, or only of the methods in scope?
        excess = inputs.mu.to_numpy() - inputs.rf
        best_possible = max_return_weights(excess, min(inputs.max_weight, 1.0)) @ excess
        if best_possible > 0:
            return sentence(NONE_ABOVE_CASH.format(**values))
        # Maximum Sharpe has no result here by definition, and the first clause says why.
        if everything and missing == [names["max_sharpe"]]:
            values["opener"] = WITH_HINDSIGHT
        return sentence(NOTHING_BEATS_CASH.format(**values))

    # Above cash is judged on the true value: a portfolio that did not beat cash is never
    # among the best, even if its ratio prints the same. One set of figures per portfolio
    # (its first method's).
    top = format_sharpe(highest)
    tied = [g for g in portfolios if sharpe(g) > 0 and format_sharpe(sharpe(g)) == top]
    best = tied[0]
    values |= {
        "gloss_tied": GLOSS_TIED,
        "best": named(tied),
        "best_return": format_percent(best[0].expected_return),
        "best_volatility": format_percent(best[0].volatility),
    }
    if len(tied) == 1 and len(steadiest) == 1 and steadiest[0] is best:
        if len(best) == 1:
            return sentence(ONE_METHOD_IS_BOTH.format(**values))
        shared_keys = [result.key for result in best]
        values |= {
            "best": joined([names[key] for key in shared_keys]),
            "cause": BECAUSE_OF_THE_CAP if cap_sets_the_weights(shared_keys, inputs) else "",
        }
        return sentence(SHARED_PORTFOLIO_IS_BOTH.format(**values))

    start = BEST if len(tied) == 1 else SEVERAL_TIED
    if [len(group) for group in tied] == [1, 1]:
        start = TWO_TIED
        values |= {
            "second_return": format_percent(tied[1][0].expected_return),
            "second_volatility": format_percent(tied[1][0].volatility),
        }
    end = WHILE_STEADIEST
    if all(any(group is other for other in tied) for group in steadiest):
        end = ALSO_STEADIEST  # every steadiest portfolio is already named
        if len(steadiest) == len(tied):
            values["steadiest"] = THEY
            if start == TWO_TIED:
                end = BOTH_ALSO_STEADIEST
    return sentence((start + end).format(**values))
