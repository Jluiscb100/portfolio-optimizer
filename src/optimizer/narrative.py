"""The answer above the results: templates filled with computed values, nothing else.

Every number in the answer is formatted from a field of the results or the inputs, or is a
count of methods or assets; the words are fixed. The answer describes what the methods did
on this history ("with hindsight": they are built and measured on the same period). It is not
advice. "Cash" is the risk-free rate. It is two to five short sentences: the method that
earned the most above cash for its risk (or the statement that none did), then the steadiest
mix; where the first would pass MAX_WORDS, the count of methods that could be computed, and if
that is not enough the best's figures, get a sentence of their own. Two is usual, three when
the best is shared or tied or the first sentence is split, four when a method in scope has no
result as well and the count no longer fits inside the opener. When the best ended the period
below what cash would have given (`growth_of_cash`, judged on the values as printed), one
sentence after its figures says so and why; five sentences only when that comes on top of a
four-sentence form. When the best put everything in one asset, and that asset has the highest
Sharpe ratio of the assets, one sentence after its figures names the asset (one more sentence,
so six at the very most). When every compared portfolio shows the lowest volatility, one sentence
says they were about equally steady instead of naming them all.

Four rules keep it true. It compares only the methods in scope: the ones the visitor ticked
(`selected`), all five by default. It only speaks for the methods that have a result: one
without a result is named only to say so, and "could be computed" is said only when a method
in scope is missing. Methods that end at the same weights are one portfolio: they are never
set against each other. And a tie is decided on what the comparison table shows: portfolios
whose Sharpe ratio prints the same at SHARPE_DECIMALS as the highest are named together, and
so are those whose volatility prints the same as the lowest, so the answer and the table's
highlights cannot disagree. Except Maximum Sharpe: it has the highest ratio by construction,
so when it is among the tied it is named alone (its portfolio, shared or not) and the other
tied portfolios came close, within the table's smallest step. Methods on its weights are one
portfolio with it, never "close"; when every tied method is on its weights, nothing is tied.
"""

from collections.abc import Sequence
from dataclasses import replace

import numpy as np
import pandas as pd

from optimizer.estimators import Inputs
from optimizer.methods import METHODS, OptimizationError
from optimizer.methods.max_sharpe import max_return_weights
from optimizer.metrics import PortfolioResult, RunResult, growth_of_cash, growth_of_one

SAME_WEIGHTS_TOLERANCE = 1e-6  # every weight within 0.0001 points: the same portfolio
SHARPE_DECIMALS = 2  # the precision at which a Sharpe ratio is shown, and at which it ties
RATE_DECIMALS = 2  # the risk-free rate in percent, as its slider shows it ("4.15%")
MAX_WORDS = 25  # a sentence longer than this is split where the wording allows it

# How the highest Sharpe ratio is said in plain words, for one portfolio and for several that
# show the same ratio. The one place this wording lives.
GLOSS = "earned the most above cash for the risk it took"
GLOSS_TIED = "tied for the most above cash for the risk they took"

# Templates start in lower case where an opener or a scope can come first; the first letter of
# every finished sentence is capitalized. A comparison says once that it is made with
# hindsight: its opener is "with hindsight" or "looking back ...", never both.
# A comparison is a first part about the best trade-off (one portfolio, two tied, or more) and a
# second about the steadiest. {was} and {mix} agree in number with {steadiest}; {swings} is
# "swings (volatility)" where the answer has not said yet what swings are, else "swings".
BEST = (
    "{opener}{best} {gloss}: {mix_return} a year on average, with swings (volatility) of "
    "about {mix_volatility}."
)
BEST_CLAIM = "{opener}{best} {gloss}."
TWO_TIED = (
    "{opener}{best} {gloss_tied}: {mix_return} and {second_return} a year on average, with "
    "swings (volatility) of about {mix_volatility} and {second_volatility}."
)
TWO_TIED_CLAIM = "{opener}{best} {gloss_tied}."
TWO_TIED_FIGURES = (
    "they averaged {mix_return} and {second_return} a year, with swings (volatility) of about "
    "{mix_volatility} and {second_volatility}."
)
# Maximum Sharpe among the tied: the other tied portfolios came close. {margin} is the smallest
# step the table prints, so two ratios that print the same are always within it.
CAME_CLOSE = "{close} came close, within {margin} in Sharpe ratio."
# Three methods or more, or a shared portfolio among them: no figures, the table has them.
SEVERAL_TIED = "{opener}{best} {gloss_tied}."
AVERAGED = "it averaged {mix_return} a year, with swings (volatility) of about {mix_volatility}."
STEADIEST = "{steadiest} {was} the steadiest {mix}, with {swings} of about {steadiest_volatility}."
ALSO_STEADIEST = (
    "{steadiest} {was} also the steadiest {mix}, with {swings} of about {steadiest_volatility}."
)
# After TWO_TIED when the same two are the steadiest: their swings were just given.
BOTH_ALSO_STEADIEST = "they were also the steadiest mixes."
ITSELF_ALSO_STEADIEST = "it was also the steadiest mix."
AVERAGED_AND_STEADIEST = (
    "it averaged {mix_return} a year, with swings (volatility) of about {mix_volatility}, and "
    "was also the steadiest mix."
)
# Methods that share the portfolio that is both the best and the steadiest.
SHARED_PORTFOLIO = "{opener}{best} land on the same portfolio here{cause}."
SHARED_PORTFOLIO_BEST = (
    "it {gloss}: {mix_return} a year on average, with swings (volatility) of about "
    "{mix_volatility}."
)
NOTHING_BEATS_CASH = (
    "no mix of these assets within the limits averaged more than cash ({risk_free} a year), "
    "so there is no best trade-off to show."
)
STEADIEST_BELOW_CASH = (
    "{opener}the steadiest {mix} {was} {steadiest}, with swings (volatility) of about "
    "{steadiest_volatility} a year."
)
NONE_ABOVE_CASH = "{opener}none of them averaged more than cash ({risk_free} a year)."
STEADIEST_AFTER_CASH = (
    "{steadiest} {was} the steadiest {mix}, with swings (volatility) of about "
    "{steadiest_volatility} a year."
)
SAME_PORTFOLIO = "{who} land on the same portfolio here{cause}."
SAME_PORTFOLIO_EQUAL = (
    "{who} land on the same portfolio here{cause}: {weight} in each of the {n_assets} assets."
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
SINGLE_ASSET = "with a single asset there is nothing to split: every method holds 100% of {asset}."
SINGLE_ASSET_HELD = (
    "{holders} {hold} 100% of {asset}, which averaged {mix_return} a year with swings "
    "(volatility) of about {mix_volatility}."
)
NO_RESULT = "none of the methods could be computed for these assets and settings."
NO_RESULT_SELECTED = (
    "none of the {count} methods you selected could be computed for these assets and settings."
)
NOTHING_SELECTED = "no method is selected."

# The best holds one asset alone (its weight prints as 100.0%), and that asset has the highest
# Sharpe ratio of the assets: one sentence after the best's figures. {only_asset} is a ticker
# of the inputs, so one that has prices. Possible only with no cap (owner, 5 Dec 2026).
EVERYTHING_IN_ONE = "it put everything in {only_asset}, the asset that did best for its risk."
# The best ended the period below cash (T03): one sentence after its figures. {ending} is its
# ending value of 1 USD; for tied portfolios the highest of theirs, "or less". At or above 1 USD
# the money grew, so cash's own ending value is said too. Each is at most MAX_WORDS.
EVEN_SO = (
    "even so, 1 USD in it ended the period at {ending}: with swings this large, the money grows "
    "less than the average suggests."
)
EVEN_SO_GREW = (
    "even so, 1 USD in it ended the period at {ending} ({cash_ending} in cash): with swings, "
    "money grows less than the average suggests."
)
EVEN_SO_EACH = (
    "even so, 1 USD in each ended the period at {ending} or less: with swings this large, money "
    "grows less than the average suggests."
)
EVEN_SO_EACH_GREW = (
    "even so, 1 USD in each ended the period at {ending} or less, below cash: with swings, money "
    "grows less than the average suggests."
)
# Every compared portfolio shows the same lowest volatility (T06): one sentence instead of the
# list. {equally} is "all 4 methods", "both methods", or "both" after an opener that already
# names the methods you selected.
EQUALLY_STEADY = "{equally} were about equally steady, with {swings} near {steadiest_volatility}."
EQUALLY_STEADY_AFTER_CASH = (
    "{equally} were about equally steady, with swings (volatility) near {steadiest_volatility} "
    "a year."
)
EQUALLY_STEADY_BELOW_CASH = (
    "{opener}{equally} were about equally steady, with swings (volatility) near "
    "{steadiest_volatility} a year."
)
ALL_METHODS = "all {solved} methods"
BOTH_METHODS = "both methods"
BOTH = "both"
# The templates that carry the best's figures: the T03 sentence follows the first of them.
FIGURES = (
    BEST,
    TWO_TIED,
    AVERAGED,
    TWO_TIED_FIGURES,
    SHARED_PORTFOLIO_BEST,
    AVERAGED_AND_STEADIEST,
)

# Which methods a comparison is among: `count` in scope, `solved` of them with a result. Both
# are at least 2 wherever they are printed. The one place these phrases live. Where the first
# sentence would be too long, the count of methods that could be computed is a sentence of its
# own (COMPUTED, COMPUTED_SELECTED) and the opener is LOOKING_BACK.
WITH_HINDSIGHT = "with hindsight, "
LOOKING_BACK = "looking back, "
LOOKING_BACK_SELECTED = "looking back at the {count} methods you selected, "
LOOKING_BACK_COMPUTED = "looking back at the {count} methods, of which {solved} could be computed, "
LOOKING_BACK_SELECTED_AND_COMPUTED = (
    "looking back at the {count} methods you selected, of which {solved} could be computed, "
)
COMPUTED = "of the {count} methods, {solved} could be computed."
COMPUTED_SELECTED = "of the {count} methods you selected, {solved} could be computed."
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
IT = "it"
WAS, MIX = "was", "mix"
WERE, MIXES = "were", "mixes"
SWINGS, SWINGS_DEFINED = "swings", "swings (volatility)"
BECAUSE_OF_THE_CAP = ", because the cap sets the weights"
HOLDS = "holds"
EACH_HOLD = "each hold"
HAS_NO_RESULT = "{missing} has no result{why}."
HAVE_NO_RESULT = "{missing} have no result{why}."
BELOW_CASH = " because that return was below cash"


def format_percent(value: float) -> str:
    """A percentage as the answer prints it: one decimal, never "-0.0%"."""
    return f"{round(value, 3) + 0.0:.1%}"


def format_rate(value: float) -> str:
    """The risk-free rate as the answer prints it: RATE_DECIMALS in percent, like the slider,
    never "-0.00%"."""
    return f"{round(value * 100, RATE_DECIMALS) + 0.0:.{RATE_DECIMALS}f}%"


def format_usd(value: float) -> str:
    """A value of 1 USD invested as the Returns tab prints it: "0.68 USD"."""
    return f"{round(value, 2) + 0.0:.2f} USD"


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


def together(sentences: list[str]) -> str:
    """The sentences as one text, each starting with a capital letter."""
    return " ".join(sentence(text) for text in sentences)


def say(values: dict, *plans: list[str]) -> list[str]:
    """The sentences of a comparison, the fewest that keep each within MAX_WORDS.

    A plan is a list of templates, the first starting with the opener. Plans go from the
    fewest sentences to the most. When some methods could not be computed (`counted`), the
    first plan is tried with the count inside the opener, then with the count as a sentence
    of its own ("Of the 5 methods, 4 could be computed. Looking back, ..."), and the other
    plans only in that form. If none fits, the last is used.
    """
    counted = values["counted"]

    def render(plan: list[str], own_sentence: bool) -> list[str]:
        opener = LOOKING_BACK if own_sentence else values["opener"]
        texts = [template.format(**values | {"opener": opener}) for template in plan]
        return [counted, *texts] if own_sentence else texts

    attempts = [render(plans[0], False)] if counted else []
    attempts += [render(plan, bool(counted)) for plan in plans]
    fits = (a for a in attempts if all(len(text.split()) <= MAX_WORDS for text in a))
    return next(fits, attempts[-1])


def one_sentence_answer(
    run: RunResult,
    inputs: Inputs,
    selected: Sequence[str] | None = None,
    prices: pd.DataFrame | None = None,
) -> str:
    """The answer shown above the results, for the results of `run_all(inputs)`.

    `selected` holds the keys of the methods to speak for, in any order; None means all five.
    Only those methods are compared and named. An empty selection gives "No method is
    selected."; a key that is not a method raises ValueError. `prices` are the prices the
    inputs were built from; with them the answer says when the best ended the period below
    cash, without them it never does. (The name is from the version that was one sentence; the
    answer is now two to five sentences.)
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
        return together([NOTHING_SELECTED])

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
            return together([ONE_SELECTED_NO_RESULT.format(**values)])
        return together([(NO_RESULT if everything else NO_RESULT_SELECTED).format(**values)])
    first = results[0]
    values |= {
        "best": names[first.key],
        "mix_return": format_percent(first.expected_return),
        "mix_volatility": format_percent(first.volatility),
    }
    if count == 1:
        return together([ONE_SELECTED.format(**values)])

    if n_assets == 1:
        if everything and complete:
            return together([SINGLE_ASSET.format(**values), AVERAGED.format(**values)])
        values |= {
            "holders": joined([names[key] for key in solved_keys]),
            "hold": HOLDS if solved == 1 else EACH_HOLD,
        }
        texts = [SINGLE_ASSET_HELD.format(**values)]
        if missing:
            below = missing == [names["max_sharpe"]] and inputs.mu.iloc[0] < inputs.rf
            no_result = HAS_NO_RESULT if len(missing) == 1 else HAVE_NO_RESULT
            texts.append(no_result.format(**values, why=BELOW_CASH if below else ""))
        return together(texts)

    if solved == 1:
        values["scope"] = "" if everything else SELECTED.format(**values)
        return together([ONE_SOLVED.format(**values)])
    if complete:
        opener, counted = WITH_HINDSIGHT if everything else LOOKING_BACK_SELECTED, ""
    else:
        opener = LOOKING_BACK_COMPUTED if everything else LOOKING_BACK_SELECTED_AND_COMPUTED
        counted = COMPUTED if everything else COMPUTED_SELECTED
    values["opener"] = opener.format(**values)
    values["counted"] = counted.format(**values)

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
        template = SAME_PORTFOLIO_EQUAL if equal else SAME_PORTFOLIO
        return together([template.format(**values), AVERAGED.format(**values)])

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
        "swings": SWINGS,
    }
    # Every compared portfolio shows the lowest volatility: one sentence for all of them.
    if len(steadiest) == len(portfolios):
        values["equally"] = (ALL_METHODS if solved > 2 else BOTH_METHODS).format(**values)
        # "Looking back at the 2 methods you selected, both were ..."
        values["equally_after_opener"] = (
            BOTH if solved == 2 and complete and not everything else values["equally"]
        )

    def steady(template):
        """The steadiest sentence, or the one for all of them when every portfolio is as steady."""
        if "equally" not in values:
            return template
        if template == STEADIEST_AFTER_CASH:
            return EQUALLY_STEADY_AFTER_CASH
        if template == STEADIEST_BELOW_CASH:
            return EQUALLY_STEADY_BELOW_CASH.replace("{equally}", "{equally_after_opener}")
        return EQUALLY_STEADY

    def even_so(groups):
        """The sentence that says the best ended the period below cash, or None. Judged on the
        values as printed, so it never sets two equal figures against each other."""
        if prices is None:
            return None
        cash = growth_of_cash(prices, inputs.rf, inputs.periods_per_year).iloc[-1]
        cash = round(float(cash), 2)
        ending = max(round(float(growth_of_one(prices, g[0].weights).iloc[-1]), 2) for g in groups)
        if ending >= cash:
            return None
        values.update(ending=format_usd(ending), cash_ending=format_usd(cash))
        if len(groups) == 1:
            return EVEN_SO if ending < 1 else EVEN_SO_GREW
        return EVEN_SO_EACH if ending < 1 else EVEN_SO_EACH_GREW

    def everything_in_one(groups):
        """The sentence that names the one asset the best holds, or None. Said of one portfolio
        only, whose largest weight prints as 100.0%, and only when that asset has the highest
        Sharpe ratio of the assets, so "did best for its risk" is true whatever the method."""
        if len(groups) != 1:
            return None
        weights = groups[0][0].weights
        asset = weights.idxmax()
        if format_percent(weights[asset]) != format_percent(1.0):
            return None
        ratios = (inputs.mu - inputs.rf) / np.sqrt(np.diag(inputs.cov))
        if ratios.idxmax() != asset:
            return None
        values["only_asset"] = asset
        return EVERYTHING_IN_ONE

    def after_figures(groups):
        """What follows the best's figures: the one asset it holds, then how it ended."""
        said = (everything_in_one(groups), even_so(groups))
        return [text for text in said if text is not None]

    def told(sentences, *plans):
        """The plans with the sentences after the one that gives the best's figures, or after
        the first when none does."""
        if not sentences:
            return plans
        placed = []
        for plan in plans:
            at = next((i for i, template in enumerate(plan) if template in FIGURES), 0)
            placed.append([*plan[: at + 1], *sentences, *plan[at + 1 :]])
        return placed

    highest = max(sharpe(group) for group in portfolios)
    if highest <= 0:
        # Is it true of every allowed portfolio, or only of the methods in scope?
        excess = inputs.mu.to_numpy() - inputs.rf
        best_possible = max_return_weights(excess, min(inputs.max_weight, 1.0)) @ excess
        if best_possible > 0:
            return together(say(values, [NONE_ABOVE_CASH, steady(STEADIEST_AFTER_CASH)]))
        # Maximum Sharpe has no result here by definition, and the first clause says why.
        if everything and missing == [names["max_sharpe"]]:
            values |= {"opener": WITH_HINDSIGHT, "counted": ""}
        below = steady(STEADIEST_BELOW_CASH)
        return together([NOTHING_BEATS_CASH.format(**values), *say(values, [below])])

    # Above cash is judged on the true value: a portfolio that did not beat cash is never
    # among the best, even if its ratio prints the same. One set of figures per portfolio
    # (its first method's).
    top = format_sharpe(highest)
    tied = [g for g in portfolios if sharpe(g) > 0 and format_sharpe(sharpe(g)) == top]
    best = tied[0]
    values |= {
        "gloss_tied": GLOSS_TIED,
        "best": named(tied),
        "mix_return": format_percent(best[0].expected_return),
        "mix_volatility": format_percent(best[0].volatility),
    }
    if len(tied) == 1 and len(steadiest) == 1 and steadiest[0] is best:
        if len(best) == 1:
            return together(
                say(
                    values,
                    *told(
                        after_figures([best]),
                        [BEST, ITSELF_ALSO_STEADIEST],
                        [BEST_CLAIM, AVERAGED_AND_STEADIEST],
                    ),
                )
            )
        shared_keys = [result.key for result in best]
        values |= {
            "best": joined([names[key] for key in shared_keys]),
            "cause": BECAUSE_OF_THE_CAP if cap_sets_the_weights(shared_keys, inputs) else "",
        }
        return together(
            say(
                values,
                *told(
                    after_figures([best]),
                    [SHARED_PORTFOLIO, SHARED_PORTFOLIO_BEST, ITSELF_ALSO_STEADIEST],
                ),
            )
        )

    leader = next((g for g in tied if any(r.key == "max_sharpe" for r in g)), None)
    if leader is not None and len(tied) > 1:
        # Maximum Sharpe has the highest ratio by construction: it is named alone, with its
        # figures where the sentence fits, and the other tied portfolios came close.
        close = [group for group in tied if group is not leader]
        values |= {
            "best": label(leader),
            "mix_return": format_percent(leader[0].expected_return),
            "mix_volatility": format_percent(leader[0].volatility),
            "close": named(close),
            "margin": format_sharpe(10**-SHARPE_DECIMALS),
        }
        end = STEADIEST
        if all(any(group is other for other in tied) for group in steadiest):
            end = ALSO_STEADIEST  # every steadiest portfolio is already named
            if len(steadiest) == len(close) and all(
                any(group is other for other in close) for group in steadiest
            ):
                values["steadiest"] = IT if len(steadiest) == 1 else THEY
        end = steady(end)
        # Without the best's figures, the steadiest sentence is where swings is first used.
        defined = end.replace("{swings}", SWINGS_DEFINED)
        plans = told(
            after_figures([leader]), [BEST, CAME_CLOSE, end], [BEST_CLAIM, CAME_CLOSE, defined]
        )
        return together(say(values, *plans))

    whole, claim, figures = BEST, BEST_CLAIM, AVERAGED
    if len(tied) > 1:
        whole = claim = SEVERAL_TIED
        values["swings"] = SWINGS_DEFINED
    if [len(group) for group in tied] == [1, 1]:
        whole, claim, figures = TWO_TIED, TWO_TIED_CLAIM, TWO_TIED_FIGURES
        values |= {
            "second_return": format_percent(tied[1][0].expected_return),
            "second_volatility": format_percent(tied[1][0].volatility),
            "swings": SWINGS,
        }
    end = STEADIEST
    if all(any(group is other for other in tied) for group in steadiest):
        end = ALSO_STEADIEST  # every steadiest portfolio is already named
        if len(steadiest) == len(tied):
            values["steadiest"] = THEY
            if whole == TWO_TIED:
                end = BOTH_ALSO_STEADIEST
    end = steady(end)
    sentence = after_figures(tied)
    if whole == claim:
        return together(say(values, *told(sentence, [whole, end])))
    return together(say(values, *told(sentence, [whole, end], [claim, figures, end])))
