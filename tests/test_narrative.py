"""The one-sentence answer: fixed words, and only numbers that were computed."""

import re

import numpy as np
import pandas as pd
import pytest

from optimizer import narrative
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs
from optimizer.methods import solver
from optimizer.metrics import RunResult, run_all
from optimizer.narrative import one_sentence_answer


def make_inputs(n=6, seed=0, rf=0.02, cap=1.0):
    rng = np.random.default_rng(seed)
    names = [f"A{i}" for i in range(n)]
    vol = rng.uniform(0.10, 0.40, n)
    sample = rng.normal(size=(400, n)) + 0.6 * rng.normal(size=(400, 1))
    cov = pd.DataFrame(np.corrcoef(sample, rowvar=False) * np.outer(vol, vol), names, names)
    return Inputs(
        mu=pd.Series(rng.uniform(0.03, 0.15, n), index=names), cov=cov, rf=rf, max_weight=cap
    )


def by_key(run):
    return {r.key: r for r in run.results}


def numbers_in(sentence):
    """Every run of digits in the sentence, with its decimals and percent sign."""
    return re.findall(r"\d+(?:\.\d+)?%?", sentence)


def assert_reads_well(sentence):
    assert sentence.endswith(".") and ". " not in sentence  # one sentence
    assert "—" not in sentence and "  " not in sentence and "-0.0%" not in sentence
    assert "{" not in sentence and "}" not in sentence
    assert 15 <= len(sentence.split()) <= 45
    for word in ("should", "recommend", "best choice", "buy", "sell", "advice", "will "):
        assert word not in sentence.lower()


def test_normal_case_on_the_preset():
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True).iloc[-1255:]
    inputs = build_inputs(prices, 0.04, 0.30)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs)
    best, calm = by_key(run)["max_sharpe"], by_key(run)["min_variance"]
    assert sentence == (
        "Over this period, Maximum Sharpe averaged the most return for the risk it took, "
        f"{best.expected_return:.1%} a year with swings (volatility) of about "
        f"{best.volatility:.1%}, while Minimum variance was the steadiest mix, with swings of "
        f"about {calm.volatility:.1%}."
    )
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
    assert numbers_in(sentence) == [
        f"{best.expected_return:.1%}",
        f"{best.volatility:.1%}",
        f"{calm.volatility:.1%}",
    ]
    assert "Maximum Sharpe" in sentence and "Minimum variance" in sentence
    assert_reads_well(sentence)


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
    names = {"equal_weight": "Equal weight", "risk_parity": "Risk parity"}
    names["inverse_volatility"] = "Inverse volatility"
    assert sentence.startswith("Of the 3 methods that could be computed for this period, ")
    assert names[best.key] in sentence and names[calm.key] in sentence
    expected = [f"{best.expected_return:.1%}", f"{best.volatility:.1%}"]
    if best.key != calm.key:
        expected.append(f"{calm.volatility:.1%}")
    assert numbers_in(sentence) == ["3", *expected]
    assert_reads_well(sentence)


def test_one_method_is_both_the_steadiest_and_the_best_trade_off():
    inputs = make_inputs(seed=2)
    run = run_all(inputs)
    only = by_key(run)["min_variance"]
    run = RunResult(results=[by_key(run)["equal_weight"], only], failures={"max_sharpe": "x"})
    if only.sharpe < run.results[0].sharpe:
        pytest.skip("equal weight has the better Sharpe on these inputs")
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        "Of the 2 methods that could be computed for this period, Minimum variance was both "
        "the steadiest mix and the one that averaged the most return for the risk it took: "
        f"{only.expected_return:.1%} a year with swings (volatility) of about "
        f"{only.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_nothing_beats_the_risk_free_rate():
    inputs = make_inputs(seed=3, rf=0.20)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    sentence = one_sentence_answer(run, inputs)
    calm = by_key(run)["min_variance"]
    assert sentence == (
        "Over this period, no mix of these assets within the limits averaged more than the "
        "risk-free rate of 20.0%, so there is no best trade-off to show; the steadiest mix was "
        f"Minimum variance, with swings (volatility) of about {calm.volatility:.1%} a year."
    )
    assert numbers_in(sentence) == ["20.0%", f"{calm.volatility:.1%}"]
    assert_reads_well(sentence)


def test_solved_methods_below_the_risk_free_rate_but_a_better_mix_exists():
    # One asset beats the risk-free rate, yet maximum Sharpe is missing (as after a solver
    # failure): the sentence may only speak for the methods that were computed.
    inputs = make_inputs(seed=3, rf=0.12)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.30]
    full = run_all(inputs)
    kept = [r for r in full.results if r.key != "max_sharpe" and r.sharpe <= 0]
    assert len(kept) >= 2
    run = RunResult(results=kept, failures={"max_sharpe": "x"})
    sentence = one_sentence_answer(run, inputs)
    calm = min(kept, key=lambda r: r.volatility)
    assert sentence.startswith(f"Of the {len(kept)} methods that could be computed")
    assert "none of them averaged more than the risk-free rate of 12.0%" in sentence
    assert numbers_in(sentence) == [str(len(kept)), f"{calm.volatility:.1%}", "12.0%"]
    assert "no mix of these assets" not in sentence
    assert_reads_well(sentence)


@pytest.mark.parametrize("n", [2, 4, 7])
def test_cap_at_one_over_n_every_method_gives_the_same_mix(n):
    inputs = make_inputs(n=n, seed=4, cap=1 / n)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs)
    mix = run.results[0]
    assert sentence == (
        f"All 5 methods end at the same mix here, {1 / n:.1%} in each of the {n} assets, which "
        f"averaged {mix.expected_return:.1%} a year with swings (volatility) of about "
        f"{mix.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_same_mix_when_a_method_failed():
    inputs = make_inputs(n=4, seed=4, cap=0.25, rf=0.50)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(
        "The 4 methods that could be computed end at the same mix here, 25.0%"
    )
    assert_reads_well(sentence)


def test_single_asset():
    cov = pd.DataFrame([[0.04]], index=["AAPL"], columns=["AAPL"])
    inputs = Inputs(mu=pd.Series([0.10], index=["AAPL"]), cov=cov, rf=0.02, max_weight=1.0)
    run = run_all(inputs)
    assert run.failures == {}
    assert one_sentence_answer(run, inputs) == (
        "With a single asset there is nothing to split: every method holds 100% of AAPL, "
        "which averaged 10.0% a year with swings (volatility) of about 20.0%."
    )


def test_no_method_could_be_computed():
    inputs = make_inputs()
    run = RunResult(results=[], failures={"equal_weight": "x"})
    assert one_sentence_answer(run, inputs) == (
        "None of the methods could be computed for these assets and settings."
    )


def test_templates_hold_no_digits_of_their_own():
    # Hard line 2: the only literal number in any template is the "100%" of a single asset.
    templates = [v for k, v in vars(narrative).items() if k.isupper() and isinstance(v, str)]
    assert len(templates) >= 12
    for template in templates:
        assert re.sub(r"\{[a-z_]+\}", "", template).replace("100%", "").isascii()
        assert not re.search(r"\d", re.sub(r"\{[a-z_]+\}", "", template).replace("100%", ""))


def test_negative_zero_is_never_printed():
    assert narrative.percent(-0.0004) == "0.0%" and narrative.percent(-0.0126) == "-1.3%"


# Review of Part 5, priority 1: N2, N1, N4, N5 ------------------------------------------------


def window_inputs(tickers, start, end, cap, rf=0.04153):
    prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
    return build_inputs(prices.loc[start:end, tickers], rf, cap)


@pytest.mark.parametrize("ticker", ["UNH", "HD", "PG"])
def test_single_asset_below_the_risk_free_rate_does_not_speak_for_a_failed_method(ticker):
    inputs = window_inputs([ticker], "2024-11-21", "2025-11-25", 1.0)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    sentence = one_sentence_answer(run, inputs)
    asset = run.results[0]
    assert "every method" not in sentence and "Maximum Sharpe" not in sentence
    assert sentence == (
        f"With a single asset there is nothing to split: {ticker} averaged "
        f"{asset.expected_return:.1%} a year with swings (volatility) of about "
        f"{asset.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_no_template_speaks_for_a_failed_method():
    # Every subset of the methods treated as failed, on several inputs: the sentence never
    # names a failed method, never says "every method" or "all 5", and whenever a method
    # other than maximum Sharpe is missing it says how many were computed.
    from itertools import combinations

    names = {m.key: m.name for m in narrative.METHODS}
    for inputs in (make_inputs(seed=0), make_inputs(seed=3, rf=0.20), make_inputs(n=4, cap=0.25)):
        full = run_all(inputs)
        for size in range(1, len(full.results)):
            for failed in combinations([r.key for r in full.results], size):
                kept = [r for r in full.results if r.key not in failed]
                failures = dict(full.failures) | dict.fromkeys(failed, "x")
                sentence = one_sentence_answer(RunResult(kept, failures), inputs)
                for key in failures:
                    assert names[key] not in sentence
                assert "every method" not in sentence and "All 5" not in sentence
                if len(kept) == 1:
                    assert sentence.startswith(f"Only {names[kept[0].key]} could be computed")
                elif set(failures) != {"max_sharpe"} or "no mix of these" not in sentence:
                    assert f"{len(kept)} methods that could be computed" in sentence
                assert " 1 methods" not in sentence
                assert sentence.endswith(".") and ". " not in sentence and "{" not in sentence
                assert len(sentence.split()) <= 45


def test_same_weights_from_two_methods_are_one_portfolio_in_the_sentence():
    # The cap decides everything: three assets at 30% and 10% in the fourth, for both methods.
    inputs = window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30)
    run = run_all(inputs)
    low, best = by_key(run)["min_variance"], by_key(run)["max_sharpe"]
    assert np.allclose(low.weights, best.weights, atol=1e-6)
    expected = (
        "Over this period, Minimum variance and Maximum Sharpe end at the same mix, which was "
        "both the steadiest mix and the one that averaged the most return for the risk it "
        f"took: {low.expected_return:.1%} a year with swings (volatility) of about "
        f"{low.volatility:.1%}."
    )
    assert one_sentence_answer(run, inputs) == expected
    assert_reads_well(expected)
    # The last bit of a float must not change the sentence, whichever way it falls.
    from dataclasses import replace

    for sharpe_up, volatility_up in ((True, True), (True, False), (False, True), (False, False)):
        nudged = replace(
            best,
            sharpe=np.nextafter(low.sharpe, np.inf if sharpe_up else -np.inf),
            volatility=np.nextafter(low.volatility, np.inf if volatility_up else -np.inf),
        )
        results = [nudged if r.key == "max_sharpe" else r for r in run.results]
        assert one_sentence_answer(RunResult(results, {}), inputs) == expected


def test_ties_between_different_mixes_go_to_the_first_method_in_the_fixed_order():
    from dataclasses import replace

    inputs = make_inputs(seed=0)
    run = run_all(inputs)
    top = by_key(run)["max_sharpe"]
    results = [replace(r, sharpe=top.sharpe, volatility=top.volatility) for r in run.results]
    sentence = one_sentence_answer(RunResult(results, {}), inputs)
    assert sentence.startswith("Over this period, Equal weight was both the steadiest mix")


def test_one_solved_method():
    inputs = make_inputs(seed=1)
    full = run_all(inputs)
    only = by_key(full)["equal_weight"]
    failures = {r.key: "x" for r in full.results if r.key != "equal_weight"}
    sentence = one_sentence_answer(RunResult([only], failures), inputs)
    assert sentence == (
        "Only Equal weight could be computed for this period: it averaged "
        f"{only.expected_return:.1%} a year with swings (volatility) of about "
        f"{only.volatility:.1%}."
    )
    assert_reads_well(sentence)


def test_the_percentage_format_is_public_and_unchanged():
    for value in (0.21770, 0.14048, -0.0004, -0.0126, 0.04153, 0.0825, 1.0):
        assert narrative.format_percent(value) == f"{round(value, 3) + 0.0:.1%}"
    assert narrative.format_percent(-0.0004) == "0.0%"
    assert narrative.format_percent(0.04153) == "4.2%"
