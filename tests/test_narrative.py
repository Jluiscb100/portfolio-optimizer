"""The one-sentence answer: fixed words, and only numbers that were computed."""

import re
from dataclasses import replace
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from optimizer import narrative
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs
from optimizer.methods import METHODS, MaxSharpe, OptimizationError, solver
from optimizer.metrics import RunResult, run_all
from optimizer.narrative import format_percent, one_sentence_answer

NAMES = {method.key: method.name for method in METHODS}
KEYS = list(NAMES)
GLOSS = "earned the most above cash for the risk it took"


def make_inputs(n=6, seed=0, rf=0.02, cap=1.0):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    vol = rng.uniform(0.10, 0.40, n)
    sample = rng.normal(size=(400, n)) + 0.6 * rng.normal(size=(400, 1))
    cov = pd.DataFrame(np.corrcoef(sample, rowvar=False) * np.outer(vol, vol), names, names)
    return Inputs(
        mu=pd.Series(rng.uniform(0.03, 0.15, n), index=names), cov=cov, rf=rf, max_weight=cap
    )


def preset_inputs(cap=0.30, rf=0.04):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    return build_inputs(prices, rf, cap)


def window_inputs(tickers, start, end, cap, rf=0.04153):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
    return build_inputs(prices.loc[start:end, tickers], rf, cap)


def by_key(run):
    return {r.key: r for r in run.results}


def numbers_in(sentence):
    """Every run of digits in the sentence, with its sign, decimals and percent sign."""
    return re.findall(r"-?\d+(?:\.\d+)?%?", sentence)


def figures(result):
    """A result's average return and volatility as the sentence prints them."""
    return f"{result.expected_return:.1%}", f"{result.volatility:.1%}"


def assert_reads_well(sentence, most=45):
    assert sentence.endswith(".") and ". " not in sentence  # one sentence
    assert sentence[0].isupper()
    assert "—" not in sentence and "  " not in sentence and "-0.0%" not in sentence
    assert "{" not in sentence and "}" not in sentence
    assert len(sentence.split()) <= most
    # Nothing that reads as advice or as a forecast.
    for word in ("should", "recommend", "best choice", "buy", "sell", "advice", "will ", "expect"):
        assert word not in sentence.lower()


# The preset and the normal case ---------------------------------------------------------------


def test_normal_case_on_the_preset():
    inputs = preset_inputs()
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs)
    best, calm = by_key(run)["max_sharpe"], by_key(run)["min_variance"]
    assert sentence == (
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took, "
        f"averaging {best.expected_return:.1%} a year with swings (volatility) of about "
        f"{best.volatility:.1%}, while Minimum variance was the steadiest mix, with swings of "
        f"about {calm.volatility:.1%}."
    )
    assert numbers_in(sentence) == ["21.8%", "14.0%", "12.2%"]
    assert_reads_well(sentence)
    assert 25 <= len(sentence.split()) <= 40


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("cap", [1.0, 0.30, 0.20])
def test_every_number_in_the_sentence_is_a_computed_value(seed, cap):
    inputs = make_inputs(seed=seed, cap=cap)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs)
    best = max(run.results, key=lambda r: r.sharpe)
    calm = min(run.results, key=lambda r: r.volatility)
    assert best.key == "max_sharpe" and calm.key == "min_variance"
    # In order: the best trade-off's return and volatility, then the steadiest's volatility.
    assert numbers_in(sentence) == [*figures(best), f"{calm.volatility:.1%}"]
    assert sentence.startswith(f"With hindsight, Maximum Sharpe {GLOSS}, averaging ")
    assert "Minimum variance was the steadiest mix" in sentence
    assert_reads_well(sentence)


def test_the_best_trade_off_is_measured_above_cash():
    # MSFT and WMT, review finding N3: return divided by volatility ranks equal weight first,
    # return above the risk-free rate divided by volatility ranks maximum Sharpe first.
    inputs = window_inputs(["MSFT", "WMT"], "2021-03-24", "2023-03-24", 1.0)
    run = run_all(inputs)
    results = by_key(run)
    plain = max(run.results, key=lambda r: r.expected_return / r.volatility)
    assert plain.key == "equal_weight"
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(f"With hindsight, Maximum Sharpe {GLOSS}, averaging ")
    assert numbers_in(sentence)[:2] == list(figures(results["max_sharpe"]))


def test_ties_between_different_mixes_go_to_the_first_method_in_the_fixed_order():
    inputs = make_inputs(seed=0)
    run = run_all(inputs)
    top = by_key(run)["max_sharpe"]
    results = [replace(r, sharpe=top.sharpe, volatility=top.volatility) for r in run.results]
    sentence = one_sentence_answer(RunResult(results, {}), inputs)
    assert sentence.startswith(f"With hindsight, Equal weight both {GLOSS} and was the steadiest")


# The selection --------------------------------------------------------------------------------


def test_no_selection_means_all_five_in_any_order_or_container():
    for inputs in (preset_inputs(), make_inputs(seed=3, rf=0.20), make_inputs(n=4, cap=0.25)):
        run = run_all(inputs)
        everything = one_sentence_answer(run, inputs)
        assert one_sentence_answer(run, inputs, None) == everything
        assert one_sentence_answer(run, inputs, selected=KEYS) == everything
        assert one_sentence_answer(run, inputs, selected=tuple(reversed(KEYS))) == everything
        assert one_sentence_answer(run, inputs, selected=KEYS + KEYS[:2]) == everything


def test_three_methods_selected_on_the_preset():
    inputs = preset_inputs()
    run = run_all(inputs)
    results = by_key(run)
    sentence = one_sentence_answer(
        run, inputs, selected=["inverse_volatility", "equal_weight", "max_sharpe"]
    )
    assert sentence == (
        "Looking back at the 3 methods you selected, Maximum Sharpe earned the most above "
        "cash for the risk it took, averaging 21.8% a year with swings (volatility) of about "
        f"14.0%, while Inverse volatility was the steadiest mix, with swings of about "
        f"{results['inverse_volatility'].volatility:.1%}."
    )
    assert_reads_well(sentence)
    # Without maximum Sharpe and minimum variance the comparison is among the other three,
    # and risk parity is both the best trade-off and the steadiest of them.
    kept = ["equal_weight", "risk_parity", "inverse_volatility"]
    best = max((results[k] for k in kept), key=lambda r: r.sharpe)
    calm = min((results[k] for k in kept), key=lambda r: r.volatility)
    assert best.key == calm.key == "risk_parity"
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert sentence == (
        f"Looking back at the 3 methods you selected, Risk parity both {GLOSS} and was the "
        f"steadiest mix, averaging {best.expected_return:.1%} a year with swings (volatility) "
        f"of about {best.volatility:.1%}."
    )


@pytest.mark.parametrize("key", KEYS)
def test_one_method_selected_is_described_without_a_comparison(key):
    inputs = preset_inputs()
    run = run_all(inputs)
    only = by_key(run)[key]
    sentence = one_sentence_answer(run, inputs, selected=[key])
    assert sentence == (
        f"{NAMES[key]} averaged {only.expected_return:.1%} a year over this period, with "
        f"swings (volatility) of about {only.volatility:.1%}."
    )
    for word in ("most", "best", "steadiest", "hindsight", "selected", "Of the", "Looking"):
        assert word not in sentence
    assert_reads_well(sentence)


def test_one_method_selected_that_has_no_result():
    inputs = make_inputs(seed=3, rf=0.20)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    assert one_sentence_answer(run, inputs, selected=["max_sharpe"]) == (
        "Maximum Sharpe has no result for these assets and settings."
    )


def test_a_failed_method_inside_and_outside_the_selection():
    inputs = preset_inputs()
    full = run_all(inputs)
    results = by_key(full)
    run = RunResult([r for r in full.results if r.key != "min_variance"], {"min_variance": "x"})
    # Inside: both facts in one sentence, and the failed method is not named.
    sentence = one_sentence_answer(
        run, inputs, selected=["equal_weight", "min_variance", "max_sharpe"]
    )
    best, calm = results["max_sharpe"], results["equal_weight"]
    assert sentence == (
        "Looking back at the 3 methods you selected, of which 2 could be computed, Maximum "
        f"Sharpe {GLOSS}, averaging {best.expected_return:.1%} a year with swings (volatility) of "
        f"about {best.volatility:.1%}, while Equal weight was the steadiest mix, with swings "
        f"of about {calm.volatility:.1%}."
    )
    assert_reads_well(sentence, most=50)
    # Outside: the selection is complete, so nothing is said about what could be computed.
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"])
    assert sentence.startswith("Looking back at the 2 methods you selected, Maximum Sharpe")
    assert "could be computed" not in sentence
    # All five selected: only the count of those computed.
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(
        "Looking back at the 5 methods, of which 4 could be computed, Maximum Sharpe"
    )
    assert "you selected" not in sentence
    # Only one of the selected methods has a result: no comparison.
    sentence = one_sentence_answer(run, inputs, selected=["min_variance", "risk_parity"])
    only = results["risk_parity"]
    assert sentence == (
        "Of the 2 methods you selected, only Risk parity could be computed: it averaged "
        f"{only.expected_return:.1%} a year with swings (volatility) of about "
        f"{only.volatility:.1%}."
    )


def test_some_methods_failed(monkeypatch):
    inputs = make_inputs(seed=1)

    def failing(fun, x0, **kwargs):
        from scipy.optimize import OptimizeResult

        return OptimizeResult(x=np.asarray(x0), success=False, message="no")

    monkeypatch.setattr(solver, "minimize", failing)
    run = run_all(inputs)
    assert sorted(run.failures) == ["max_sharpe", "min_variance"]
    sentence = one_sentence_answer(run, inputs)
    best = max(run.results, key=lambda r: r.sharpe)
    calm = min(run.results, key=lambda r: r.volatility)
    assert sentence.startswith("Looking back at the 5 methods, of which 3 could be computed, ")
    assert NAMES[best.key] in sentence and NAMES[calm.key] in sentence
    expected = list(figures(best))
    if best.key != calm.key:
        expected.append(f"{calm.volatility:.1%}")
    assert numbers_in(sentence) == ["5", "3", *expected]
    assert_reads_well(sentence)


def test_one_method_is_both_the_steadiest_and_the_best_trade_off():
    inputs = make_inputs(seed=2)
    run = run_all(inputs)
    only = by_key(run)["min_variance"]
    assert only.sharpe > run.results[0].sharpe
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "min_variance"])
    assert sentence == (
        "Looking back at the 2 methods you selected, Minimum variance both earned the most "
        "above cash for the risk it took and was the steadiest mix, averaging "
        f"{only.expected_return:.1%} a year with swings (volatility) of about "
        f"{only.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_one_solved_method():
    inputs = make_inputs(seed=1)
    full = run_all(inputs)
    only = by_key(full)["equal_weight"]
    failures = {r.key: "x" for r in full.results if r.key != "equal_weight"}
    sentence = one_sentence_answer(RunResult([only], failures), inputs)
    assert sentence == (
        f"Only Equal weight could be computed: it averaged {only.expected_return:.1%} a year "
        f"with swings (volatility) of about {only.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_no_method_could_be_computed():
    inputs = make_inputs()
    run = RunResult(results=[], failures=dict.fromkeys(KEYS, "x"))
    assert one_sentence_answer(run, inputs) == (
        "None of the methods could be computed for these assets and settings."
    )
    assert one_sentence_answer(run, inputs, selected=KEYS[:3]) == (
        "None of the 3 methods you selected could be computed for these assets and settings."
    )


def test_an_empty_selection_and_an_unknown_key():
    inputs = make_inputs()
    run = run_all(inputs)
    for nothing in ([], ()):
        assert one_sentence_answer(run, inputs, selected=nothing) == "No method is selected."
    with pytest.raises(ValueError, match="Unknown method key: hrp"):
        one_sentence_answer(run, inputs, selected=["max_sharpe", "hrp"])
    with pytest.raises(ValueError, match="Unknown method keys: black_litterman, hrp"):
        one_sentence_answer(run, inputs, selected=["hrp", "black_litterman"])


# Methods that land on the same portfolio ------------------------------------------------------


def test_same_weights_from_two_methods_are_one_portfolio_in_the_sentence():
    # The cap decides everything: three assets at 30% and 10% in the fourth, for both methods.
    inputs = window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30)
    run = run_all(inputs)
    low, best = by_key(run)["min_variance"], by_key(run)["max_sharpe"]
    assert np.allclose(low.weights, best.weights, atol=1e-6)
    numbers = (
        f"{low.expected_return:.1%} a year with swings (volatility) of about {low.volatility:.1%}."
    )
    shared = (
        "Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap "
        "sets the weights; that portfolio earned the most above cash for the risk it took "
        f"and was the steadiest mix, averaging {numbers}"
    )
    expected = "With hindsight, " + shared
    assert one_sentence_answer(run, inputs) == expected
    assert_reads_well(expected, most=46)
    # The last bit of a float must not change the sentence, whichever way it falls.
    for sharpe_up, volatility_up in ((True, True), (True, False), (False, True), (False, False)):
        nudged = replace(
            best,
            sharpe=np.nextafter(low.sharpe, np.inf if sharpe_up else -np.inf),
            volatility=np.nextafter(low.volatility, np.inf if volatility_up else -np.inf),
        )
        results = [nudged if r.key == "max_sharpe" else r for r in run.results]
        assert one_sentence_answer(RunResult(results, {}), inputs) == expected
    # Only those two selected: the owner's sentence, then the numbers.
    assert one_sentence_answer(run, inputs, selected=["max_sharpe", "min_variance"]) == (
        "Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap "
        f"sets the weights: that portfolio averaged {numbers}"
    )
    # A third method selected with them: the scope first.
    sentence = one_sentence_answer(
        run, inputs, selected=["equal_weight", "min_variance", "max_sharpe"]
    )
    assert sentence == "Looking back at the 3 methods you selected, " + shared
    assert_reads_well(sentence, most=52)


def test_no_cause_is_stated_when_the_methods_cannot_be_computed_without_the_cap(monkeypatch):
    # Review T1: whether the cap is the cause is only said when it could be checked.
    inputs = window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30)
    run = run_all(inputs)
    pair = ["min_variance", "max_sharpe"]
    assert narrative.cap_sets_the_weights(pair, inputs) is True
    assert "because the cap sets the weights" in one_sentence_answer(run, inputs, selected=pair)
    real = MaxSharpe.weights

    def no_answer_without_the_cap(self, inputs):
        if inputs.max_weight >= 1:
            raise OptimizationError("no answer")
        return real(self, inputs)

    monkeypatch.setattr(MaxSharpe, "weights", no_answer_without_the_cap)
    assert narrative.cap_sets_the_weights(pair, inputs) is False
    sentence = one_sentence_answer(run, inputs, selected=pair)
    assert sentence.startswith(
        "Minimum variance and Maximum Sharpe land on the same portfolio here: that portfolio"
    )


def test_same_portfolio_means_every_weight_within_the_stated_tolerance():
    # Review N6 and T1: 0.0001 points on every weight, in absolute terms, also for a large
    # weight (numpy's default relative tolerance would add a 100,000th of each weight to it).
    assert narrative.SAME_WEIGHTS_TOLERANCE == 1e-6
    inputs = preset_inputs(cap=1.0)
    results = by_key(run_all(inputs))
    low = results["min_variance"]
    big, small = low.weights.idxmax(), low.weights[low.weights > 0.01].idxmin()
    assert low.weights[big] > 0.20  # large enough for a relative tolerance to matter

    def moved(shift):
        weights = low.weights.copy()
        weights[big] -= shift
        weights[small] += shift
        return replace(low, key="max_sharpe", weights=weights)

    pair = ["min_variance", "max_sharpe"]
    for shift, same in ((5e-7, True), (9e-7, True), (1.5e-6, False), (3e-6, False)):
        other = moved(shift)
        assert narrative.same_mix(low, other) is same
        sentence = one_sentence_answer(RunResult([low, other], {}), inputs, selected=pair)
        assert ("land on the same portfolio" in sentence) is same


def test_a_best_method_that_earned_exactly_the_rate_did_not_beat_cash():
    # Review T1: a Sharpe ratio of exactly zero is not "the most above cash".
    inputs = make_inputs(seed=3, rf=0.12)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.30]
    full = run_all(inputs)
    kept = [r for r in full.results if r.sharpe < 0][:2]
    assert len(kept) == 2
    level = replace(kept[1], expected_return=inputs.rf, sharpe=0.0)
    run = RunResult([kept[0], level], {})
    calm = min(run.results, key=lambda r: r.volatility)
    sentence = one_sentence_answer(run, inputs, selected=[r.key for r in run.results])
    assert sentence == (
        f"Looking back at the 2 methods you selected, {NAMES[calm.key]} was the steadiest mix, "
        f"with swings (volatility) of about {calm.volatility:.1%} a year, and none of them "
        "averaged more than cash (12.0% a year)."
    )
    assert GLOSS not in sentence


@pytest.mark.parametrize("cap", [1.0, 0.9, 0.55])
def test_the_cap_is_named_as_the_cause_only_when_it_is(cap):
    # With two assets risk parity and inverse volatility are the same portfolio with or without
    # a cap (about 70% and 30% here), so even a cap that binds (55%) is not why they agree.
    inputs = make_inputs(n=2, seed=3, cap=cap)
    run = run_all(inputs)
    pair = [by_key(run)["risk_parity"], by_key(run)["inverse_volatility"]]
    assert np.allclose(pair[0].weights, pair[1].weights, atol=1e-6)
    assert (pair[0].weights.max() > 0.55) == (cap > 0.55)
    sentence = one_sentence_answer(run, inputs, selected=["risk_parity", "inverse_volatility"])
    assert sentence == (
        "Risk parity and Inverse volatility land on the same portfolio here: that portfolio "
        "averaged "
        f"{pair[0].expected_return:.1%} a year with swings (volatility) of about "
        f"{pair[0].volatility:.1%}."
    )
    assert "cap" not in sentence
    assert_reads_well(sentence)


def test_a_shared_portfolio_in_one_role_is_named_as_shared():
    inputs = make_inputs(n=2, seed=3)
    run = run_all(inputs)
    results = by_key(run)
    kept = ["equal_weight", "risk_parity", "inverse_volatility"]
    shared, equal = results["risk_parity"], results["equal_weight"]
    assert shared.sharpe < equal.sharpe and shared.volatility < equal.volatility
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert sentence == (
        f"Looking back at the 3 methods you selected, Equal weight {GLOSS}, averaging "
        f"{equal.expected_return:.1%} a year with swings (volatility) of about "
        f"{equal.volatility:.1%}, while the portfolio shared by Risk parity and Inverse "
        f"volatility was the steadiest mix, with swings of about {shared.volatility:.1%}."
    )
    assert_reads_well(sentence, most=50)


@pytest.mark.parametrize("n", [2, 4, 7])
def test_cap_at_one_over_n_every_method_gives_the_same_portfolio(n):
    inputs = make_inputs(n=n, seed=4, cap=1 / n)
    run = run_all(inputs)
    mix = run.results[0]
    tail = (
        f"land on the same portfolio here, because the cap sets the weights: {1 / n:.1%} in "
        f"each of the {n} assets, averaging {mix.expected_return:.1%} a year with swings "
        f"(volatility) of about {mix.volatility:.1%}."
    )
    sentence = one_sentence_answer(run, inputs)
    assert sentence == f"All 5 methods {tail}"
    assert_reads_well(sentence)
    # More than two selected methods coinciding, and exactly two.
    three = one_sentence_answer(run, inputs, selected=KEYS[:3])
    assert three == f"The 3 methods you selected {tail}"
    two = one_sentence_answer(run, inputs, selected=["max_sharpe", "risk_parity"])
    assert two == f"Maximum Sharpe and Risk parity {tail}"


def test_same_portfolio_when_a_method_failed():
    inputs = make_inputs(n=4, seed=4, cap=0.25, rf=0.50)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    tail = " land on the same portfolio here, because the cap sets the weights: 25.0% in each"
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith("The 4 methods that could be computed" + tail)
    assert_reads_well(sentence)
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:4])
    assert sentence.startswith("Of the 4 methods you selected, 3 could be computed; they" + tail)
    assert_reads_well(sentence)
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    assert sentence.startswith("Of the 3 methods you selected, 2 could be computed; they" + tail)


def test_same_portfolio_without_equal_weights_names_no_split():
    # Minimum variance and maximum Sharpe at the same corner of the cap, nothing else selected.
    inputs = window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs, selected=["min_variance", "max_sharpe"])
    assert "in each of" not in sentence and numbers_in(sentence) == ["33.9%", "18.7%"]


# A single asset -------------------------------------------------------------------------------


def test_single_asset():
    cov = pd.DataFrame([[0.04]], index=["AAPL"], columns=["AAPL"])
    inputs = Inputs(mu=pd.Series([0.10], index=["AAPL"]), cov=cov, rf=0.02, max_weight=1.0)
    run = run_all(inputs)
    assert run.failures == {}
    assert one_sentence_answer(run, inputs) == (
        "With a single asset there is nothing to split: every method holds 100% of AAPL, "
        "which averaged 10.0% a year with swings (volatility) of about 20.0%."
    )
    assert one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"]) == (
        "Equal weight and Maximum Sharpe each hold 100% of AAPL, which averaged 10.0% a year "
        "with swings (volatility) of about 20.0%."
    )
    assert one_sentence_answer(run, inputs, selected=["risk_parity"]) == (
        "Risk parity averaged 10.0% a year over this period, with swings (volatility) of "
        "about 20.0%."
    )


@pytest.mark.parametrize("ticker", ["UNH", "HD", "PG"])
def test_single_asset_below_cash_says_who_holds_it_and_who_has_no_result(ticker):
    inputs = window_inputs([ticker], "2024-11-21", "2025-11-25", 1.0)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    assert inputs.mu.iloc[0] < inputs.rf
    asset = run.results[0]
    numbers = (
        f"which averaged {asset.expected_return:.1%} a year with swings (volatility) of about "
        f"{asset.volatility:.1%}"
    )
    sentence = one_sentence_answer(run, inputs)
    assert "every method" not in sentence
    assert sentence == (
        "Equal weight, Minimum variance, Risk parity and Inverse volatility each hold 100% of "
        f"{ticker}, {numbers}; Maximum Sharpe has no result because that return was below "
        "cash."
    )
    assert_reads_well(sentence)
    # A selection: only its methods are named.
    assert one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"]) == (
        f"Equal weight holds 100% of {ticker}, {numbers}; Maximum Sharpe has no result because "
        "that return was below cash."
    )
    assert one_sentence_answer(run, inputs, selected=["equal_weight", "risk_parity"]) == (
        f"Equal weight and Risk parity each hold 100% of {ticker}, {numbers}."
    )


def test_single_asset_failure_for_another_reason_states_no_cause():
    cov = pd.DataFrame([[0.04]], index=["AAPL"], columns=["AAPL"])
    inputs = Inputs(mu=pd.Series([0.10], index=["AAPL"]), cov=cov, rf=0.02, max_weight=1.0)
    full = run_all(inputs)
    numbers = "which averaged 10.0% a year with swings (volatility) of about 20.0%"
    run = RunResult([r for r in full.results if r.key != "max_sharpe"], {"max_sharpe": "x"})
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"])
    assert sentence == f"Equal weight holds 100% of AAPL, {numbers}; Maximum Sharpe has no result."
    run = RunResult(full.results[:1], dict.fromkeys(KEYS[1:], "x"))
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    assert sentence == (
        f"Equal weight holds 100% of AAPL, {numbers}; Minimum variance and Maximum Sharpe have "
        "no result."
    )


# Nothing beats cash ---------------------------------------------------------------------------


def test_nothing_beats_cash():
    inputs = make_inputs(seed=3, rf=0.20)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    calm = by_key(run)["min_variance"]
    start = (
        "No mix of these assets within the limits averaged more than cash (20.0% a year), so "
        "there is no best trade-off to show; "
    )
    end = (
        "the steadiest mix was Minimum variance, with swings (volatility) of about "
        f"{calm.volatility:.1%} a year."
    )
    sentence = one_sentence_answer(run, inputs)
    assert sentence == f"{start}with hindsight, {end}"
    assert numbers_in(sentence) == ["20.0%", f"{calm.volatility:.1%}"]
    assert_reads_well(sentence)
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "min_variance"])
    assert sentence == f"{start}looking back at the 2 methods you selected, {end}"
    # Maximum Sharpe is selected and has no result: the count is of those that have one.
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    opener = "looking back at the 3 methods you selected, of which 2 could be computed, "
    assert sentence == f"{start}{opener}{end}"
    # Another method missing as well.
    run = RunResult(run.results[1:], {"max_sharpe": "x", "equal_weight": "x"})
    sentence = one_sentence_answer(run, inputs)
    opener = "looking back at the 5 methods, of which 3 could be computed, "
    assert sentence == f"{start}{opener}{end}"
    assert_reads_well(sentence, most=50)


def test_the_cap_can_be_what_keeps_every_mix_below_cash():
    # One asset beats cash, but a 25% cap keeps every allowed mix below it.
    inputs = make_inputs(n=4, seed=3, rf=0.10, cap=0.30)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.20]
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    assert one_sentence_answer(run, inputs).startswith("No mix of these assets within the limits")
    inputs = replace(inputs, max_weight=1.0)
    assert one_sentence_answer(run_all(inputs), inputs).startswith("With hindsight, Maximum")


def test_selected_methods_below_cash_while_a_better_mix_exists():
    # One asset beats cash, so maximum Sharpe has a result; the selected methods do not beat it.
    inputs = make_inputs(seed=3, rf=0.12)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.30]
    full = run_all(inputs)
    kept = [r.key for r in full.results if r.sharpe <= 0]
    assert len(kept) >= 2 and "max_sharpe" not in kept and not full.failures
    calm = min((by_key(full)[k] for k in kept), key=lambda r: r.volatility)
    sentence = one_sentence_answer(full, inputs, selected=kept)
    assert sentence == (
        f"Looking back at the {len(kept)} methods you selected, {NAMES[calm.key]} was the "
        f"steadiest mix, with swings (volatility) of about {calm.volatility:.1%} a year, and "
        "none of them averaged more than cash (12.0% a year)."
    )
    assert "no mix of these assets" not in sentence.lower()
    assert_reads_well(sentence)
    # The same when maximum Sharpe is missing (as after a solver failure), all five selected.
    run = RunResult([r for r in full.results if r.key in kept], {"max_sharpe": "x"})
    if len(kept) == 4:
        sentence = one_sentence_answer(run, inputs)
        assert sentence.startswith("Looking back at the 5 methods, of which 4 could be computed, ")
        assert sentence.endswith("and none of them averaged more than cash (12.0% a year).")


# Every selection, every failure ---------------------------------------------------------------


def subsets(keys, smallest=0):
    return [c for size in range(smallest, len(keys) + 1) for c in combinations(keys, size)]


@pytest.mark.parametrize(
    "inputs",
    [
        preset_inputs(),
        make_inputs(seed=0),
        make_inputs(seed=3, rf=0.20),
        make_inputs(n=4, cap=0.25),
        make_inputs(n=2, seed=3),
        window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30),
        window_inputs(["UNH"], "2024-11-21", "2025-11-25", 1.0),
    ],
    ids=["preset", "synthetic", "below-cash", "cap-1/N", "two-assets", "same-corner", "single"],
)
def test_every_selection_and_every_failure_gives_a_true_sentence(inputs):
    full = run_all(inputs)
    n_assets = len(inputs.mu)
    fixed = {"100%", format_percent(inputs.rf), format_percent(1 / n_assets), str(n_assets)}
    for failed in subsets([r.key for r in full.results]):
        kept = [r for r in full.results if r.key not in failed]
        run = RunResult(kept, dict(full.failures) | dict.fromkeys(failed, "x"))
        for selected in subsets(KEYS, smallest=1):
            sentence = one_sentence_answer(run, inputs, selected=list(selected))
            # The longest: a selection with a failure inside it and a shared portfolio.
            assert_reads_well(sentence, most=59)
            solved = [r for r in kept if r.key in selected]
            # Only the selected methods are named, and a method without a result only to say so.
            for key in KEYS:
                if key not in selected:
                    assert NAMES[key] not in sentence
                elif key in run.failures and NAMES[key] in sentence:
                    assert "no result" in sentence
            # Every number is a computed value at the printed precision, or a count.
            allowed = fixed | {str(len(selected)), str(len(solved))}
            for result in solved:
                allowed |= set(figures(result))
            assert set(numbers_in(sentence.replace(inputs.mu.index[0], ""))) <= allowed
            # Counts agree in number: a count of one is never printed.
            assert not re.search(r"\b1 (methods|assets|could|you)", sentence)
            # A comparison only among at least two computed methods.
            if len(solved) < 2 or n_assets == 1:
                assert "steadiest" not in sentence
            # A comparison says it is made with hindsight exactly once, nothing else does.
            lower = sentence.lower()
            said = lower.count("with hindsight") + lower.count("looking back")
            assert said == (1 if "steadiest" in sentence else 0)
            if len(solved) < len(selected) and len(selected) > 1 and n_assets > 1:
                assert "could be computed" in sentence or "No mix of these assets" in sentence
            if len(solved) == len(selected):
                assert "could be computed" not in sentence and "no result" not in sentence


# The words ------------------------------------------------------------------------------------


def test_templates_hold_no_digits_of_their_own():
    # Hard line 2: the only literal number in any template is the "100%" of a single asset.
    templates = [v for k, v in vars(narrative).items() if k.isupper() and isinstance(v, str)]
    assert len(templates) >= 12
    for template in templates:
        assert re.sub(r"\{[a-z_]+\}", "", template).replace("100%", "").isascii()
        assert not re.search(r"\d", re.sub(r"\{[a-z_]+\}", "", template).replace("100%", ""))
        assert "—" not in template


def test_the_wording_of_the_trade_off_lives_in_one_place():
    assert narrative.GLOSS == GLOSS
    templates = [v for k, v in vars(narrative).items() if k.isupper() and k != "GLOSS"]
    assert not any("above cash for" in t for t in templates if isinstance(t, str))


def test_the_percentage_format_is_public_and_unchanged():
    for value in (0.21770, 0.14048, -0.0004, -0.0126, 0.04153, 0.0825, 1.0):
        assert format_percent(value) == f"{round(value, 3) + 0.0:.1%}"
    assert format_percent(-0.0004) == "0.0%" and format_percent(-0.0126) == "-1.3%"
    assert format_percent(0.04153) == "4.2%"
