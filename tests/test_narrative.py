"""The answer above the results (two to six short sentences, built on 3 Dec from the texts of
docs/answer-forms.md): fixed words, and only numbers that were computed."""

import re
from dataclasses import replace
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from optimizer import narrative
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import Inputs, build_inputs
from optimizer.methods import METHODS, MaxSharpe, OptimizationError, solver
from optimizer.metrics import RunResult, growth_of_cash, growth_of_one, run_all
from optimizer.narrative import format_percent, format_sharpe, one_sentence_answer

NAMES = {method.key: method.name for method in METHODS}
KEYS = list(NAMES)
GLOSS = "earned the most above cash for the risk it took"
GLOSS_TIED = "tied for the most above cash for the risk they took"
CLOSE = "came close, within 0.01 in Sharpe ratio"
ALL_FIVE = "Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility"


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


# Fixed calendar windows: each is a period whose data shows one case (a shared corner, a return
# below cash), which a window moved by even a month does not. Their prices are a frozen cut of
# the saved file that the monthly refresh never touches.
FROZEN = Path(__file__).parent / "resources" / "frozen_windows.csv"


def window_inputs(tickers, start, end, cap, rf=0.04153):
    prices = pd.read_csv(FROZEN, index_col=0, parse_dates=True, comment="#")
    return build_inputs(prices.loc[start:end, tickers], rf, cap)


def by_key(run):
    return {r.key: r for r in run.results}


def numbers_in(sentence):
    """Every run of digits in the sentence, with its sign, decimals and percent sign."""
    return re.findall(r"-?\d+(?:\.\d+)?%?", sentence)


def figures(result):
    """A result's average return and volatility as the sentence prints them."""
    return f"{result.expected_return:.1%}", f"{result.volatility:.1%}"


def with_fields(run, **fields):
    """The run with some fields replaced, as in with_fields(run, sharpe={"max_sharpe": 1.2})."""
    results = [
        replace(r, **{field: by_key[r.key] for field, by_key in fields.items() if r.key in by_key})
        for r in run.results
    ]
    return RunResult(results, dict(run.failures))


# What the comparison table highlights, written out here on its own: the methods whose Sharpe
# ratio shows the same at two decimals as the highest (and beat cash), and those whose volatility
# shows the same at one decimal as the lowest.


def shown_sharpe(value):
    return f"{round(value, 2) + 0.0:.2f}"  # the app's labels.number(value, 2), written out


def top_keys(results):
    top = shown_sharpe(max(r.sharpe for r in results))
    return [r.key for r in results if r.sharpe > 0 and shown_sharpe(r.sharpe) == top]


def calm_keys(results):
    def shown(value):
        return f"{round(value, 3) + 0.0:.1%}"  # the app's labels.percent(value), written out

    low = shown(min(r.volatility for r in results))
    return [r.key for r in results if shown(r.volatility) == low]


def portfolios_of(results):
    groups = []
    for result in results:
        for group in groups:
            if np.abs(result.weights.to_numpy() - group[0].weights.to_numpy()).max() <= 1e-6:
                group.append(result)
                break
        else:
            groups.append([result])
    return groups


def with_mates(keys, results):
    """The keys, plus the methods that share a portfolio with one of them, in the fixed order."""
    groups = [g for g in portfolios_of(results) if any(r.key in keys for r in g)]
    return [r.key for r in results if any(r is member for g in groups for member in g)]


def keys_named_in(text):
    return [key for key in KEYS if NAMES[key] in text]


def sentences_of(text):
    """The sentences of an answer (a full stop and a space end one; "21.8%" has none)."""
    return re.split(r"(?<=\.) ", text)


def word_counts(text):
    """Words per sentence, counted between spaces ("21.8%" is one word)."""
    return [len(s.split()) for s in sentences_of(text)]


def best_named(sentence):
    """The methods the sentence says earned the most above cash, or None if it names none."""
    for gloss in (GLOSS, GLOSS_TIED):
        if gloss in sentence:
            return keys_named_in(sentence[: sentence.index(gloss)])
    return None


def close_named(text):
    """The methods the answer says came close to Maximum Sharpe, or None if it names none."""
    sentence = next((s for s in sentences_of(text) if CLOSE in s), None)
    return None if sentence is None else keys_named_in(sentence[: sentence.index(CLOSE)])


def steady(text):
    """Where the answer speaks of the steadiest: the words it uses, or "" if it does not."""
    return next((w for w in ("steadiest", "equally steady") if w in text), "")


def steadiest_named(text):
    """The methods the answer calls the steadiest."""
    sentence = next(s for s in sentences_of(text) if "steadiest" in s)
    if sentence.startswith(("They were also", "It was also")) or "and was also the" in sentence:
        return close_named(text) or best_named(text)  # "it" or "they": the last ones named
    after = re.search(r"the steadiest mix(?:es)? (?:was|were) (.*?), with", sentence)
    if after:
        return keys_named_in(after[1])
    return keys_named_in(sentence[: sentence.index(" the steadiest")])


def assert_reads_well(text, most=narrative.MAX_WORDS, sentences=3):
    parts = sentences_of(text)
    assert 1 <= len(parts) <= sentences
    for part in parts:  # each sentence ends with a full stop, starts with a capital, and is short
        assert part.endswith(".") and part[0].isupper() and len(part.split()) <= most
    assert "—" not in text and "  " not in text and "-0.0%" not in text
    assert "{" not in text and "}" not in text
    # Nothing that reads as advice or as a forecast.
    for word in ("should", "recommend", "best choice", "buy", "sell", "advice", "will ", "expect"):
        assert word not in text.lower()
    # The first "swings" says what it is.
    if "swings" in text:
        assert text[text.index("swings") :].startswith("swings (volatility)")


# The normal case ------------------------------------------------------------------------------


# Five different portfolios with figures fixed here, so that whole sentences can be written out
# without depending on the saved prices (the example's own sentences are pinned in
# tests/test_example_figures.py). TIED has two methods that show the same Sharpe ratio.
TABLE_RETURN = dict(zip(KEYS, [0.1476, 0.1622, 0.2177, 0.1511, 0.1487], strict=True))
TABLE_VOLATILITY = dict(zip(KEYS, [0.1329, 0.1222, 0.1408, 0.1284, 0.1291], strict=True))
TABLE_SHARPE = dict(zip(KEYS, [0.81, 1.0, 1.26, 0.87, 0.84], strict=True))
TIED = TABLE_SHARPE | {"max_sharpe": 1.234, "risk_parity": 1.231}
# Two others tied, Maximum Sharpe below them (the figures are set here, not computed).
TIED_OTHERS = TABLE_SHARPE | {"max_sharpe": 1.1, "risk_parity": 1.234, "inverse_volatility": 1.231}


def table():
    """Inputs and a run of five different portfolios that carry the figures above."""
    inputs = make_inputs(seed=0)
    run = run_all(inputs)
    assert len(portfolios_of(run.results)) == 5
    fields = {"expected_return": TABLE_RETURN, "volatility": TABLE_VOLATILITY}
    return inputs, with_fields(run, sharpe=TABLE_SHARPE, **fields)


def test_normal_case():
    inputs, run = table()
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% "
        "a year on average, with swings (volatility) of about 14.1%. Minimum variance was the "
        "steadiest mix, with swings of about 12.2%."
    )
    best, calm = by_key(run)["max_sharpe"], by_key(run)["min_variance"]
    assert numbers_in(sentence) == [*figures(best), f"{calm.volatility:.1%}"]
    assert_reads_well(sentence, sentences=2)
    assert word_counts(sentence) == [25, 11]  # the document's A1


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("cap", [1.0, 0.30, 0.20])
def test_every_number_in_the_sentence_is_a_computed_value(seed, cap):
    inputs = make_inputs(seed=seed, cap=cap)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs)
    best = max(run.results, key=lambda r: r.sharpe)
    calm = min(run.results, key=lambda r: r.volatility)
    assert best.key == "max_sharpe" and calm.key == "min_variance"
    assert_reads_well(sentence)
    assert len(portfolios_of(run.results)) == 5
    tops, calmest = top_keys(run.results), calm_keys(run.results)
    assert best_named(sentence) == ["max_sharpe"] and steadiest_named(sentence) == calmest
    low = f"{calm.volatility:.1%}"
    if len(tops) > 1:
        # Under a tight cap some methods show the same Sharpe ratio as Maximum Sharpe: it is
        # named alone with its figures, the others came close, then the steadiest's volatility.
        assert sentence.startswith(f"With hindsight, Maximum Sharpe {GLOSS}: ")
        assert GLOSS_TIED not in sentence
        assert close_named(sentence) == [key for key in tops if key != "max_sharpe"]
        assert numbers_in(sentence) == [*figures(best), "0.01", low]
        return
    # In order: the best trade-off's return and volatility, then the steadiest's volatility.
    assert numbers_in(sentence) == [*figures(best), low]
    assert sentence.startswith(f"With hindsight, Maximum Sharpe {GLOSS}: ")
    assert "Minimum variance was the steadiest mix" in sentence or len(calmest) > 1


def test_the_best_trade_off_is_measured_above_cash():
    # MSFT and WMT, review finding N3: return divided by volatility ranks equal weight first,
    # return above the risk-free rate divided by volatility ranks maximum Sharpe first.
    inputs = window_inputs(["MSFT", "WMT"], "2021-03-24", "2023-03-24", 1.0)
    run = run_all(inputs)
    results = by_key(run)
    plain = max(run.results, key=lambda r: r.expected_return / r.volatility)
    assert plain.key == "equal_weight"
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(f"With hindsight, Maximum Sharpe {GLOSS}: ")
    assert numbers_in(sentence)[:2] == list(figures(results["max_sharpe"]))


# Ties at the precision the table shows --------------------------------------------------------


def test_two_methods_that_show_the_same_sharpe_are_named_together():
    inputs, full = table()
    run = with_fields(full, sharpe=TIED_OTHERS)
    assert top_keys(run.results) == ["risk_parity", "inverse_volatility"]
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        "With hindsight, Risk parity and Inverse volatility tied for the most above cash for the "
        "risk they took. They averaged 15.1% and 14.9% a year, with swings (volatility) of "
        "about 12.8% and 12.9%. Minimum variance was the steadiest mix, with swings of about "
        "12.2%."
    )
    results = by_key(run)
    best, second = results["risk_parity"], results["inverse_volatility"]
    calm = results["min_variance"]
    assert numbers_in(sentence) == [
        f"{best.expected_return:.1%}",
        f"{second.expected_return:.1%}",
        f"{best.volatility:.1%}",
        f"{second.volatility:.1%}",
        f"{calm.volatility:.1%}",
    ]
    assert_reads_well(sentence)
    assert word_counts(sentence) == [18, 15, 11]  # the document's A8


@pytest.mark.parametrize(
    ("first", "second", "tied"),
    [
        (1.234, 1.231, True),  # differ in the third decimal, print alike
        (1.2349, 1.2251, True),  # almost a hundredth apart, both print 1.23
        (1.234, 1.234, True),
        (1.2351, 1.2349, False),  # two ten-thousandths apart, print 1.24 and 1.23
        (1.235, 1.2349999, False),
        (1.24, 1.23, False),
    ],
)
def test_a_tie_is_decided_on_the_ratios_as_the_table_prints_them(first, second, tied):
    inputs, full = table()
    pair = ["risk_parity", "inverse_volatility"]
    sharpe = TIED_OTHERS | {"risk_parity": first, "inverse_volatility": second}
    run = with_fields(full, sharpe=sharpe)
    assert (format_sharpe(first) == format_sharpe(second)) is tied
    sentence = one_sentence_answer(run, inputs)
    assert best_named(sentence) == (pair if tied else ["risk_parity"])
    assert (GLOSS_TIED in sentence) is tied and (GLOSS in sentence) is not tied
    # The same with the two the other way round: the order of the methods decides nothing.
    swapped = sharpe | {"risk_parity": second, "inverse_volatility": first}
    sentence = one_sentence_answer(with_fields(run, sharpe=swapped), inputs)
    assert best_named(sentence) == (pair if tied else ["inverse_volatility"])
    # With Maximum Sharpe as one of the two, the same rule decides whether the other came close.
    sharpe = TIED | {"max_sharpe": first, "risk_parity": second}
    sentence = one_sentence_answer(with_fields(full, sharpe=sharpe), inputs)
    assert best_named(sentence) == ["max_sharpe"] and GLOSS_TIED not in sentence
    assert close_named(sentence) == (["risk_parity"] if tied else None)


def test_the_sharpe_format_is_the_tables():
    # The app's labels.number(value, 2): two decimals, never a negative zero. The tie rule
    # rests on these strings.
    assert narrative.SHARPE_DECIMALS == 2
    shown = {
        1.234: "1.23",
        1.235: "1.24",
        1.2349: "1.23",
        2.675: "2.67",
        0.005: "0.01",
        0.004: "0.00",
        -0.004: "0.00",
        -0.0: "0.00",
        -0.005: "-0.01",
        -1.2649: "-1.26",
        1.0: "1.00",
        12.3456: "12.35",
    }
    for value, text in shown.items():
        assert format_sharpe(value) == text == shown_sharpe(value)
    for value in np.random.default_rng(0).normal(0, 1.5, 2000):
        assert format_sharpe(value) == shown_sharpe(value) != "-0.00"


def test_three_or_more_tied_are_named_without_figures():
    inputs, full = table()
    calm = by_key(full)["min_variance"]
    three = TIED_OTHERS | {"equal_weight": 1.226}
    sentence = one_sentence_answer(with_fields(full, sharpe=three), inputs)
    # No figures were given before the steadiest's, so that is where swings is defined.
    assert sentence == (
        "With hindsight, Equal weight, Risk parity and Inverse volatility tied for the most "
        "above cash for the risk they took. Minimum variance was the steadiest mix, with "
        f"swings (volatility) of about {calm.volatility:.1%}."
    )
    assert numbers_in(sentence) == ["12.2%"]
    assert_reads_well(sentence)
    assert word_counts(sentence) == [20, 12]
    # The steadiest is one of the tied.
    four = three | {"min_variance": 1.229}
    sentence = one_sentence_answer(with_fields(full, sharpe=four), inputs)
    assert sentence == (
        "With hindsight, Equal weight, Minimum variance, Risk parity and Inverse volatility "
        "tied for the most above cash for the risk they took. Minimum variance was also "
        f"the steadiest mix, with swings (volatility) of about {calm.volatility:.1%}."
    )
    assert_reads_well(sentence)
    # All five tied but for Maximum Sharpe, and all five as steady as each other (T06).
    level = dict.fromkeys(KEYS, 1.23) | {"max_sharpe": 1.1}
    swings = {key: 0.1221 + 0.00005 * i for i, key in enumerate(KEYS)}
    sentence = one_sentence_answer(with_fields(full, sharpe=level, volatility=swings), inputs)
    assert sentence == (
        "With hindsight, Equal weight, Minimum variance, Risk parity and Inverse volatility "
        f"{GLOSS_TIED}. All 5 methods were about equally steady, with swings (volatility) near "
        "12.2%."
    )
    assert_reads_well(sentence)
    # Every tied method the steadiest too: "they".
    swings = {key: 0.1221 + 0.00005 * i for i, key in enumerate(KEYS)} | {"max_sharpe": 0.15}
    sentence = one_sentence_answer(with_fields(full, sharpe=level, volatility=swings), inputs)
    assert sentence == (
        "With hindsight, Equal weight, Minimum variance, Risk parity and Inverse volatility "
        f"{GLOSS_TIED}. They were also the steadiest mixes, with swings (volatility) of about "
        "12.2%."
    )
    assert_reads_well(sentence)


def test_two_tied_when_the_steadiest_is_one_of_them_or_both():
    inputs, full = table()
    kept = ["risk_parity", "inverse_volatility"]
    run = with_fields(full, sharpe=TIED_OTHERS)
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert sentence == (
        "Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied "
        "for the most above cash for the risk they took. They averaged 15.1% and 14.9% a year, "
        "with swings (volatility) of about 12.8% and 12.9%. Risk parity was also the steadiest "
        "mix, with swings of about 12.8%."
    )
    assert_reads_well(sentence)
    # Both print the same volatility too: the two compared are about equally steady (T06).
    swings = {"risk_parity": 0.1284, "inverse_volatility": 0.1281}
    run = with_fields(full, sharpe=TIED_OTHERS, volatility=swings)
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert sentence == (
        "Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied "
        "for the most above cash for the risk they took. They averaged 15.1% and 14.9% a year, "
        "with swings (volatility) of about 12.8% and 12.8%. Both methods were about equally "
        "steady, with swings near 12.8%."
    )
    assert_reads_well(sentence)


def test_methods_that_share_one_portfolio_are_not_a_tie():
    # Risk parity and inverse volatility are one portfolio with two assets: the same Sharpe
    # ratio twice, and still one entry.
    inputs = make_inputs(n=2, seed=3)
    full = run_all(inputs)
    shared = by_key(full)["risk_parity"]
    assert narrative.same_mix(shared, by_key(full)["inverse_volatility"])
    kept = ["equal_weight", "risk_parity", "inverse_volatility"]
    lower = with_fields(full, sharpe={"equal_weight": shared.sharpe - 0.05})
    assert top_keys([r for r in lower.results if r.key in kept]) == kept[1:]
    sentence = one_sentence_answer(lower, inputs, selected=kept)
    assert sentence == (
        "Looking back at the 3 methods you selected, Risk parity and Inverse volatility land on "
        f"the same portfolio here. It {GLOSS}: {shared.expected_return:.1%} a year on average, "
        f"with swings (volatility) of about {shared.volatility:.1%}. It was also the steadiest "
        "mix."
    )
    assert_reads_well(sentence)  # the document's A16
    assert "tied" not in sentence
    assert "tied" not in one_sentence_answer(full, inputs, selected=kept[1:])
    # A different portfolio that shows the same ratio is a tie: the methods are named in the
    # fixed order, with no figures, and the shared portfolio is still the steadiest.
    level = with_fields(full, sharpe={"equal_weight": shared.sharpe + 0.001})
    assert shown_sharpe(shared.sharpe) == shown_sharpe(shared.sharpe + 0.001)
    sentence = one_sentence_answer(level, inputs, selected=kept)
    assert sentence == (
        "Looking back at the 3 methods you selected, Equal weight, Risk parity and Inverse "
        f"volatility {GLOSS_TIED}. The portfolio shared by Risk parity and Inverse "
        f"volatility was also the steadiest mix, with swings (volatility) of about "
        f"{shared.volatility:.1%}."
    )
    assert_reads_well(sentence, most=26)  # the opener and three names leave no way to shorten


def test_the_best_is_a_portfolio_two_methods_share():
    # The document's A5: the shared portfolio is the best, another method is the steadiest.
    inputs = make_inputs(n=2, seed=3)
    full = with_fields(
        run_all(inputs),
        sharpe={"risk_parity": 0.5, "inverse_volatility": 0.5},
        expected_return={"risk_parity": 0.149, "inverse_volatility": 0.149},
        volatility={
            "risk_parity": 0.1444,
            "inverse_volatility": 0.1444,
            "min_variance": 0.1431,
            "equal_weight": 0.15,
            "max_sharpe": 0.15,
        },
    )
    sentence = one_sentence_answer(full, inputs)
    assert sentence == (
        "With hindsight, the portfolio shared by Risk parity and Inverse volatility "
        f"{GLOSS}. It averaged 14.9% a year, with swings (volatility) of about 14.4%. Minimum "
        "variance was the steadiest mix, with swings of about 14.3%."
    )
    assert_reads_well(sentence)


def test_a_tie_inside_a_selection_with_a_failed_method():
    inputs, full = table()
    full = with_fields(full, sharpe=TIED)
    run = RunResult([r for r in full.results if r.key != "min_variance"], {"min_variance": "x"})
    sentence = one_sentence_answer(
        run, inputs, selected=["equal_weight", "min_variance", "max_sharpe", "risk_parity"]
    )
    # The count in a sentence of its own (N06, the document's N8 with four selected).
    assert sentence == (
        "Of the 4 methods you selected, 3 could be computed. Looking back, Maximum Sharpe "
        f"{GLOSS}: 21.8% a year on average, with swings (volatility) of about 14.1%. Risk parity "
        f"{CLOSE}. It was also the steadiest mix, with swings of about 12.8%."
    )
    assert_reads_well(sentence, sentences=4)
    assert word_counts(sentence) == [10, 25, 9, 11]
    # The tied method outside the selection, or without a result, is not part of it.
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"])
    assert sentence.startswith(
        f"Looking back at the 2 methods you selected, Maximum Sharpe {GLOSS}"
    )
    run = RunResult([r for r in full.results if r.key != "risk_parity"], {"risk_parity": "x"})
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(
        f"Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe {GLOSS}: "
    )
    assert "tied" not in sentence and "Risk parity" not in sentence


# Maximum Sharpe among the tied (N06) -----------------------------------------------------------
# Approved on 4 Dec (docs/answer-forms-n06.md). Maximum Sharpe has the highest ratio by
# construction, so when other portfolios print the same ratio it is named alone and they "came
# close, within 0.01 in Sharpe ratio". The cases are the document's, on a frozen cut of the
# saved prices that the monthly refresh never touches.
TIES = Path(__file__).parent / "resources" / "frozen_ties.csv"
TIE_WINDOWS = {
    "AAPL-JNJ-KO": (["AAPL", "JNJ", "KO"], "2023-11-27", "2026-11-27", 0.0415, 0.45),
    "JPM-KO-MSFT": (["JPM", "KO", "MSFT"], "2020-11-27", "2022-11-25", 0.10, 0.60),
    "PG-UNH-XOM": (["PG", "UNH", "XOM"], "2023-11-27", "2024-11-27", 0.0415, 0.45),
    "AAPL-KO": (["AAPL", "KO"], "2024-11-27", "2025-11-26", 0.10, 1.0),
    "HD-JPM-PG-WMT": (["HD", "JPM", "PG", "WMT"], "2018-11-27", "2023-11-27", 0.0415, 0.26),
    "AAPL-HD-JNJ-KO-UNH": (
        ["AAPL", "HD", "JNJ", "KO", "UNH"],
        "2023-11-27",
        "2026-11-27",
        0.0415,
        0.21,
    ),
    "AAPL-MSFT-PG-UNH-WMT": (
        ["AAPL", "MSFT", "PG", "UNH", "WMT"],
        "2023-11-27",
        "2025-11-26",
        0.10,
        0.21,
    ),
    "JNJ-JPM-PG-UNH-WMT": (
        ["JNJ", "JPM", "PG", "UNH", "WMT"],
        "2024-11-27",
        "2025-11-26",
        0.0415,
        0.21,
    ),
}
SOME = ["equal_weight", "max_sharpe", "inverse_volatility"]
NOT_MAX_SHARPE = [key for key in KEYS if key != "max_sharpe"]
# Form: (window, selected, methods without a result, answer, words per sentence).
TIE_FORMS = {
    "N1": (
        "AAPL-JNJ-KO",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 23.6% a "
        "year on average, with swings (volatility) of about 13.8%. Inverse volatility came close, "
        "within 0.01 in Sharpe ratio. Minimum variance was the steadiest mix, with swings of "
        "about 13.6%.",
        [25, 9, 11],
    ),
    "N2": (
        "JPM-KO-MSFT",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 12.9% a "
        "year on average, with swings (volatility) of about 16.7%. Minimum variance came close, "
        "within 0.01 in Sharpe ratio. It was also the steadiest mix, with swings of about 16.6%.",
        [25, 9, 11],
    ),
    "N3": (
        "PG-UNH-XOM",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 18.7% a "
        "year on average, with swings (volatility) of about 11.6%. Minimum variance came close, "
        "within 0.01 in Sharpe ratio. Minimum variance and Maximum Sharpe were also the "
        "steadiest mixes, with swings of about 11.6%.",
        [25, 9, 15],
    ),
    "N4": (
        "AAPL-KO",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 18.9% a "
        "year on average, with swings (volatility) of about 17.1%. The portfolio shared by Risk "
        "parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum "
        "variance was the steadiest mix, with swings of about 16.3%.",
        [25, 16, 11],
    ),
    "N5": (
        "HD-JPM-PG-WMT",
        None,
        [],
        "With hindsight, the portfolio shared by Minimum variance and Maximum Sharpe earned the "
        "most above cash for the risk it took. Equal weight, Risk parity and Inverse volatility "
        "came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe and Inverse "
        "volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.",
        [21, 14, 18],
    ),
    "N6": (
        "AAPL-HD-JNJ-KO-UNH",
        None,
        [],
        "With hindsight, the portfolio shared by Minimum variance, Maximum Sharpe and Inverse "
        "volatility earned the most above cash for the risk it took. Risk parity came close, "
        "within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe, Risk parity and Inverse "
        "volatility were also the steadiest mixes, with swings (volatility) of about 13.9%.",
        [23, 9, 20],
    ),
    "N7": (
        "AAPL-JNJ-KO",
        ["max_sharpe", "inverse_volatility"],
        [],
        "Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash "
        "for the risk it took. Inverse volatility came close, within 0.01 in Sharpe ratio. It "
        "was also the steadiest mix, with swings (volatility) of about 13.7%.",
        [20, 9, 12],
    ),
    "N7, 3 selected": (
        "AAPL-JNJ-KO",
        SOME,
        [],
        "Looking back at the 3 methods you selected, Maximum Sharpe earned the most above cash "
        "for the risk it took. Inverse volatility came close, within 0.01 in Sharpe ratio. It "
        "was also the steadiest mix, with swings (volatility) of about 13.7%.",
        [20, 9, 12],
    ),
    "N8": (
        "AAPL-JNJ-KO",
        None,
        ["equal_weight"],
        "Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most "
        "above cash for the risk it took: 23.6% a year on average, with swings (volatility) of "
        "about 13.8%. Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum "
        "variance was the steadiest mix, with swings of about 13.6%.",
        [8, 25, 9, 11],
    ),
    "N8, 3 selected": (
        "AAPL-JNJ-KO",
        SOME,
        ["equal_weight"],
        "Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned "
        "the most above cash for the risk it took: 23.6% a year on average, with swings "
        "(volatility) of about 13.8%. Inverse volatility came close, within 0.01 in Sharpe "
        "ratio. It was also the steadiest mix, with swings of about 13.7%.",
        [10, 25, 9, 11],
    ),
    "N9": (
        "HD-JPM-PG-WMT",
        None,
        ["equal_weight"],
        "Of the 5 methods, 4 could be computed. Looking back, the portfolio shared by Minimum "
        "variance and Maximum Sharpe earned the most above cash for the risk it took. Risk "
        "parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum "
        "variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with "
        "swings (volatility) of about 19.8%.",
        [8, 21, 12, 18],
    ),
    "N10": (
        "AAPL-HD-JNJ-KO-UNH",
        ["min_variance", "max_sharpe", "risk_parity"],
        [],
        "Looking back at the 3 methods you selected, the portfolio shared by Minimum variance and "
        "Maximum Sharpe earned the most above cash for the risk it took. Risk parity came close, "
        "within 0.01 in Sharpe ratio. All 3 methods were about equally steady, with swings "
        "(volatility) near 13.9%.",  # T06 since 4 Dec: every compared portfolio is as steady
        [27, 9, 12],
    ),
    # Unchanged: Maximum Sharpe not ticked (U1) or without a result (U2), and a true tie, where
    # the methods share its weights (U3, U4).
    "U1": (
        "HD-JPM-PG-WMT",
        NOT_MAX_SHARPE,
        [],
        "Looking back at the 4 methods you selected, Equal weight, Minimum variance, Risk parity "
        "and Inverse volatility tied for the most above cash for the risk they took. Minimum "
        "variance and Inverse volatility were also the steadiest mixes, with swings (volatility) "
        "of about 19.8%.",
        [28, 16],
    ),
    "U2": (
        "HD-JPM-PG-WMT",
        None,
        ["max_sharpe"],
        "Of the 5 methods, 4 could be computed. Looking back, Equal weight, Minimum variance, "
        "Risk parity and Inverse volatility tied for the most above cash for the risk they took. "
        "Minimum variance and Inverse volatility were also the steadiest mixes, with swings "
        "(volatility) of about 19.8%.",
        [8, 22, 16],
    ),
    "U3": (
        "AAPL-MSFT-PG-UNH-WMT",
        None,
        [],
        "With hindsight, the portfolio shared by Maximum Sharpe and Inverse volatility earned the "
        "most above cash for the risk it took. It averaged 14.9% a year, with swings (volatility) "
        "of about 14.4%. Minimum variance was the steadiest mix, with swings of about 14.3%.",
        [21, 11, 11],
    ),
    "U4": (
        "JNJ-JPM-PG-UNH-WMT",
        None,
        [],
        "With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility "
        "land on the same portfolio here, because the cap sets the weights. It earned the most "
        "above cash for the risk it took: 6.5% a year on average, with swings (volatility) of "
        "about 15.2%. It was also the steadiest mix.",
        [23, 22, 6],
    ),
}


def tie_run(window, failed=()):
    tickers, start, end, rf, cap = TIE_WINDOWS[window]
    prices = pd.read_csv(TIES, index_col=0, parse_dates=True, comment="#")
    inputs = build_inputs(prices.loc[start:end, tickers], rf, cap)
    full = run_all(inputs)
    run = RunResult(
        [r for r in full.results if r.key not in failed],
        dict(full.failures) | dict.fromkeys(failed, "x"),
    )
    return inputs, run


@pytest.mark.parametrize("form", TIE_FORMS)
def test_maximum_sharpe_is_named_alone_when_it_ties(form):
    window, selected, failed, answer, words = TIE_FORMS[form]
    inputs, run = tie_run(window, failed)
    sentence = one_sentence_answer(run, inputs, selected)
    assert sentence == answer
    assert word_counts(sentence) == words
    # Over MAX_WORDS only where the opener and the names leave no shorter form (N10, U1).
    assert_reads_well(sentence, most=28, sentences=4)
    solved = [r for r in run.results if selected is None or r.key in selected]
    tops = with_mates(top_keys(solved), solved)
    if form.startswith("N"):
        # The close methods are exactly the tied ones whose weights differ from Maximum
        # Sharpe's; those on its weights are named with it, never as close.
        leader = with_mates(["max_sharpe"], solved)
        assert best_named(sentence) == leader
        assert close_named(sentence) == [key for key in tops if key not in leader]
        assert GLOSS_TIED not in sentence
        # Maximum Sharpe has the highest ratio, on the true values too. A method on its
        # weights can differ in the last bits (2e-16 on CI's Linux), hence the tolerance.
        best = max(r.sharpe for r in solved)
        assert best == pytest.approx(by_key(run)["max_sharpe"].sharpe, rel=0, abs=1e-12)
    else:
        assert CLOSE not in sentence


def test_the_margin_is_the_tables_smallest_step(monkeypatch):
    assert narrative.format_sharpe(10**-narrative.SHARPE_DECIMALS) == "0.01"
    inputs, full = table()
    sharpe = TABLE_SHARPE | {"max_sharpe": 1.2344, "risk_parity": 1.2341}
    sentence = one_sentence_answer(with_fields(full, sharpe=sharpe), inputs)
    assert "Risk parity came close, within 0.01 in Sharpe ratio." in sentence
    # With three decimals in the table, the tie and the margin follow.
    monkeypatch.setattr(narrative, "SHARPE_DECIMALS", 3)
    sentence = one_sentence_answer(with_fields(full, sharpe=sharpe), inputs)
    assert "Risk parity came close, within 0.001 in Sharpe ratio." in sentence
    sharpe |= {"risk_parity": 1.2334}
    assert "came close" not in one_sentence_answer(with_fields(full, sharpe=sharpe), inputs)


def test_a_method_that_did_not_beat_cash_is_never_among_the_best():
    # 0.004 and -0.004 both show 0.00 in the table. Above cash is judged on the true value.
    inputs, full = table()
    kept = ["max_sharpe", "risk_parity"]
    run = with_fields(full, sharpe={"max_sharpe": 0.004, "risk_parity": -0.004})
    assert shown_sharpe(0.004) == shown_sharpe(-0.004) == "0.00"
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert best_named(sentence) == ["max_sharpe"] and "tied" not in sentence
    run = with_fields(full, sharpe={"max_sharpe": 0.004, "risk_parity": 0.0})
    assert best_named(one_sentence_answer(run, inputs, selected=kept)) == ["max_sharpe"]
    run = with_fields(full, sharpe={"max_sharpe": 0.004, "risk_parity": 0.001})
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert best_named(sentence) == ["max_sharpe"] and close_named(sentence) == ["risk_parity"]
    run = with_fields(full, sharpe={"max_sharpe": -0.001, "risk_parity": -0.004})
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert best_named(sentence) is None and "none of them averaged more than cash" in sentence


def test_portfolios_that_show_the_same_lowest_volatility_are_the_steadiest_together():
    inputs, full = table()
    best = by_key(full)["max_sharpe"]
    start = (
        f"With hindsight, Maximum Sharpe {GLOSS}: {best.expected_return:.1%} a year on average, "
        f"with swings (volatility) of about {best.volatility:.1%}. "
    )
    run = with_fields(full, volatility={"min_variance": 0.12222, "risk_parity": 0.12249})
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        f"{start}Minimum variance and Risk parity were the steadiest mixes, with swings of "
        "about 12.2%."
    )
    assert_reads_well(sentence)
    # Decided on the printed percentages: 12.249% and 12.251% are not a tie.
    run = with_fields(full, volatility={"min_variance": 0.12249, "risk_parity": 0.12251})
    sentence = one_sentence_answer(run, inputs)
    assert sentence == f"{start}Minimum variance was the steadiest mix, with swings of about 12.2%."
    # The best trade-off is as steady as another: both are named as the steadiest.
    swings = {"min_variance": 0.1403, "max_sharpe": 0.1404, "risk_parity": 0.15}
    run = with_fields(full, volatility=swings | {"equal_weight": 0.15, "inverse_volatility": 0.15})
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        f"With hindsight, Maximum Sharpe {GLOSS}: {best.expected_return:.1%} a year on average, "
        "with swings (volatility) of about 14.0%. Minimum variance and Maximum Sharpe "
        "were the steadiest mixes, with swings of about 14.0%."
    )
    assert_reads_well(sentence)


def test_the_steadiest_together_when_nothing_beats_cash():
    inputs = make_inputs(seed=3, rf=0.20)
    full = run_all(inputs)
    assert list(full.failures) == ["max_sharpe"]
    calm = by_key(full)["min_variance"]
    low = f"{calm.volatility:.1%}"
    run = with_fields(full, volatility={"risk_parity": calm.volatility + 0.0001})
    assert calm_keys(run.results) == ["min_variance", "risk_parity"]
    sentence = one_sentence_answer(run, inputs)
    assert sentence == (
        "No mix of these assets within the limits averaged more than cash (20.00% a year), so "
        "there is no best trade-off to show. With hindsight, the steadiest mixes were Minimum "
        f"variance and Risk parity, with swings (volatility) of about {low} a year."
    )
    assert_reads_well(sentence)
    # The methods in scope are below cash while a better mix exists.
    inputs = make_inputs(seed=3, rf=0.12)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.30]
    results = [r for r in run_all(inputs).results if r.sharpe < 0][:2]
    assert len(results) == 2
    low = min(r.volatility for r in results)
    run = RunResult([replace(r, volatility=low + 0.0001 * i) for i, r in enumerate(results)], {})
    sentence = one_sentence_answer(run, inputs, selected=[r.key for r in results])
    assert sentence == (
        "Looking back at the 2 methods you selected, none of them averaged more than cash "
        f"(12.00% a year). Both methods were about equally steady, with swings (volatility) "
        f"near {low:.1%} a year."
    )
    assert_reads_well(sentence)


# The selection --------------------------------------------------------------------------------


def test_no_selection_means_all_five_in_any_order_or_container():
    for inputs in (preset_inputs(), make_inputs(seed=3, rf=0.20), make_inputs(n=4, cap=0.25)):
        run = run_all(inputs)
        everything = one_sentence_answer(run, inputs)
        assert one_sentence_answer(run, inputs, None) == everything
        assert one_sentence_answer(run, inputs, selected=KEYS) == everything
        assert one_sentence_answer(run, inputs, selected=tuple(reversed(KEYS))) == everything
        assert one_sentence_answer(run, inputs, selected=KEYS + KEYS[:2]) == everything


def test_three_methods_selected():
    inputs, run = table()
    sentence = one_sentence_answer(
        run, inputs, selected=["inverse_volatility", "equal_weight", "max_sharpe"]
    )
    assert sentence == (
        "Looking back at the 3 methods you selected, Maximum Sharpe earned the most above "
        "cash for the risk it took. It averaged 21.8% a year, with swings (volatility) of "
        "about 14.1%. Inverse volatility was the steadiest mix, with swings of about 12.9%."
    )
    assert_reads_well(sentence)
    assert word_counts(sentence) == [20, 11, 11]  # the document's A2
    # Without maximum Sharpe and minimum variance the comparison is among the other three,
    # and risk parity is both the best trade-off and the steadiest of them.
    kept = ["equal_weight", "risk_parity", "inverse_volatility"]
    sentence = one_sentence_answer(run, inputs, selected=kept)
    assert sentence == (
        f"Looking back at the 3 methods you selected, Risk parity {GLOSS}. It averaged 15.1% "
        "a year, with swings (volatility) of about 12.8%, and was also the steadiest mix."
    )
    assert word_counts(sentence) == [20, 17]  # the document's A14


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
    inputs, full = table()
    results = by_key(full)
    run = RunResult([r for r in full.results if r.key != "min_variance"], {"min_variance": "x"})
    # Inside: both facts in one sentence, and the failed method is not named.
    sentence = one_sentence_answer(
        run, inputs, selected=["equal_weight", "min_variance", "max_sharpe"]
    )
    best, calm = results["max_sharpe"], results["equal_weight"]
    assert sentence == (
        "Of the 3 methods you selected, 2 could be computed. Looking back, Maximum "
        f"Sharpe {GLOSS}: {best.expected_return:.1%} a year on average, with swings "
        f"(volatility) of about {best.volatility:.1%}. Equal weight was the steadiest mix, "
        f"with swings of about {calm.volatility:.1%}."
    )
    assert_reads_well(sentence)
    assert word_counts(sentence) == [10, 25, 11]  # the document's A4
    # Outside: the selection is complete, so nothing is said about what could be computed.
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"])
    assert sentence.startswith("Looking back at the 2 methods you selected, Maximum Sharpe")
    assert "could be computed" not in sentence
    # All five selected: only the count of those computed.
    sentence = one_sentence_answer(run, inputs)
    assert sentence.startswith(
        "Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe"
    )
    assert "you selected" not in sentence
    assert word_counts(sentence) == [8, 25, 11]  # the document's A3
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
    assert best.key == calm.key == "risk_parity"
    # Risk parity and inverse volatility show the same Sharpe ratio here, so both are named.
    tied = ["risk_parity", "inverse_volatility"]
    assert top_keys(run.results) == tied and calm_keys(run.results) == ["risk_parity"]
    first, second = (figures(by_key(run)[key]) for key in tied)
    assert sentence == (
        f"Of the 5 methods, 3 could be computed. Looking back, Risk parity and Inverse "
        f"volatility {GLOSS_TIED}. They averaged {first[0]} and {second[0]} a year, with "
        f"swings (volatility) of about {first[1]} and {second[1]}. Risk parity was also the "
        f"steadiest mix, with swings of about {first[1]}."
    )
    assert_reads_well(sentence, sentences=4)


def test_one_method_is_both_the_steadiest_and_the_best_trade_off():
    inputs = make_inputs(seed=2)
    run = run_all(inputs)
    only = by_key(run)["min_variance"]
    assert only.sharpe > run.results[0].sharpe
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "min_variance"])
    assert sentence == (
        f"Looking back at the 2 methods you selected, Minimum variance {GLOSS}. It averaged "
        f"{only.expected_return:.1%} a year, with swings (volatility) of about "
        f"{only.volatility:.1%}, and was also the steadiest mix."
    )
    assert_reads_well(sentence)
    assert word_counts(sentence) == [20, 17]  # the document's A14
    # With hindsight the first sentence has room for the figures, and the steadiest follows.
    inputs, run = table()
    sentence = one_sentence_answer(
        with_fields(run, sharpe=TABLE_SHARPE | {"min_variance": 1.5}), inputs
    )
    assert sentence == (
        f"With hindsight, Minimum variance {GLOSS}: 16.2% a year on average, with swings "
        "(volatility) of about 12.2%. It was also the steadiest mix."
    )
    assert word_counts(sentence) == [25, 6]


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
    swings = f"with swings (volatility) of about {low.volatility:.1%}."
    shared = (
        "Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap "
        f"sets the weights. It {GLOSS}: {low.expected_return:.1%} a year on average, {swings} "
        "It was also the steadiest mix."
    )
    expected = "With hindsight, " + shared
    assert one_sentence_answer(run, inputs) == expected
    assert_reads_well(expected)  # the document's A15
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
        f"sets the weights. It averaged {low.expected_return:.1%} a year, {swings}"
    )
    # A third method selected with them: the scope first.
    sentence = one_sentence_answer(
        run, inputs, selected=["equal_weight", "min_variance", "max_sharpe"]
    )
    assert sentence == "Looking back at the 3 methods you selected, " + shared
    assert_reads_well(sentence)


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
        "Minimum variance and Maximum Sharpe land on the same portfolio here. It averaged"
    )


def large_holdings():
    """Inputs and a minimum-variance result given weights with two large holdings."""
    inputs = make_inputs(seed=0)
    weights = pd.Series([0.40, 0.25, 0.20, 0.10, 0.04, 0.01], index=inputs.mu.index)
    return inputs, replace(by_key(run_all(inputs))["min_variance"], weights=weights)


def test_same_portfolio_means_every_weight_within_the_stated_tolerance():
    # Review N6 and T1: 0.0001 points on every weight, in absolute terms, also for a large
    # weight (numpy's default relative tolerance would add a 100,000th of each weight to it).
    assert narrative.SAME_WEIGHTS_TOLERANCE == 1e-6
    inputs, low = large_holdings()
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


def test_the_tolerance_does_not_grow_with_the_size_of_a_holding():
    # Review T2: weight moved between two large holdings. With numpy's default relative
    # tolerance each could differ by its own 100,000th on top (4e-6 more at a 40% holding),
    # and these would pass as the same portfolio.
    assert narrative.same_weights([0.5, 0.3, 0.2], [0.5 + 2e-6, 0.3 - 2e-6, 0.2]) is False
    assert narrative.same_weights([0.5, 0.3, 0.2], [0.5 + 9e-7, 0.3 - 9e-7, 0.2]) is True
    assert narrative.same_weights([1.0, 0.0], [1.0 - 5e-6, 5e-6]) is False
    inputs, low = large_holdings()
    big, second = low.weights.nlargest(2).index
    assert low.weights[second] > 0.10  # a relative tolerance would allow 2e-6 here
    pair = ["min_variance", "max_sharpe"]
    for shift, same in ((9e-7, True), (1.5e-6, False)):
        weights = low.weights.copy()
        weights[big] -= shift
        weights[second] += shift
        other = replace(low, key="max_sharpe", weights=weights)
        assert np.allclose(low.weights, other.weights)  # numpy's default calls both the same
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
        "Looking back at the 2 methods you selected, none of them averaged more than cash "
        f"(12.00% a year). {NAMES[calm.key]} was the steadiest mix, with swings (volatility) "
        f"of about {calm.volatility:.1%} a year."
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
        "Risk parity and Inverse volatility land on the same portfolio here. It averaged "
        f"{pair[0].expected_return:.1%} a year, with swings (volatility) of about "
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
        f"Looking back at the 3 methods you selected, Equal weight {GLOSS}. It averaged "
        f"{equal.expected_return:.1%} a year, with swings (volatility) of about "
        f"{equal.volatility:.1%}. The portfolio shared by Risk parity and Inverse "
        f"volatility was the steadiest mix, with swings of about {shared.volatility:.1%}."
    )
    assert_reads_well(sentence)  # the document's A6, in a selection


@pytest.mark.parametrize("n", [2, 4, 7])
def test_cap_at_one_over_n_every_method_gives_the_same_portfolio(n):
    inputs = make_inputs(n=n, seed=4, cap=1 / n)
    run = run_all(inputs)
    mix = run.results[0]
    tail = (
        f"land on the same portfolio here, because the cap sets the weights: {1 / n:.1%} in "
        f"each of the {n} assets. It averaged {mix.expected_return:.1%} a year, with swings "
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
    assert_reads_well(sentence, most=26)  # the opener and the weights leave no way to shorten
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:4])
    assert sentence.startswith("Of the 4 methods you selected, 3 could be computed; they" + tail)
    assert_reads_well(sentence, most=30)
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    assert sentence.startswith("Of the 3 methods you selected, 2 could be computed; they" + tail)


def test_same_portfolio_without_equal_weights_names_no_split():
    # Minimum variance and maximum Sharpe at the same corner of the cap, nothing else selected.
    inputs = window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30)
    run = run_all(inputs)
    sentence = one_sentence_answer(run, inputs, selected=["min_variance", "max_sharpe"])
    shared = by_key(run)["min_variance"]
    assert "in each of" not in sentence and numbers_in(sentence) == list(figures(shared))


# A single asset -------------------------------------------------------------------------------


def test_single_asset():
    cov = pd.DataFrame([[0.04]], index=["AAPL"], columns=["AAPL"])
    inputs = Inputs(mu=pd.Series([0.10], index=["AAPL"]), cov=cov, rf=0.02, max_weight=1.0)
    run = run_all(inputs)
    assert run.failures == {}
    assert one_sentence_answer(run, inputs) == (
        "With a single asset there is nothing to split: every method holds 100% of AAPL. "
        "It averaged 10.0% a year, with swings (volatility) of about 20.0%."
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
        f"{ticker}, {numbers}. Maximum Sharpe has no result because that return was below "
        "cash."
    )
    assert_reads_well(sentence)
    # A selection: only its methods are named.
    assert one_sentence_answer(run, inputs, selected=["equal_weight", "max_sharpe"]) == (
        f"Equal weight holds 100% of {ticker}, {numbers}. Maximum Sharpe has no result because "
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
    assert sentence == f"Equal weight holds 100% of AAPL, {numbers}. Maximum Sharpe has no result."
    run = RunResult(full.results[:1], dict.fromkeys(KEYS[1:], "x"))
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    assert sentence == (
        f"Equal weight holds 100% of AAPL, {numbers}. Minimum variance and Maximum Sharpe have "
        "no result."
    )


# Nothing beats cash ---------------------------------------------------------------------------


def test_nothing_beats_cash():
    inputs = make_inputs(seed=3, rf=0.20)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    calm = by_key(run)["min_variance"]
    start = (
        "No mix of these assets within the limits averaged more than cash (20.00% a year), so "
        "there is no best trade-off to show. "
    )
    end = (
        "the steadiest mix was Minimum variance, with swings (volatility) of about "
        f"{calm.volatility:.1%} a year."
    )
    sentence = one_sentence_answer(run, inputs)
    assert sentence == f"{start}With hindsight, {end}"
    assert numbers_in(sentence) == ["20.00%", f"{calm.volatility:.1%}"]
    assert_reads_well(sentence)
    assert word_counts(sentence) == [23, 16]  # the document's B1
    sentence = one_sentence_answer(run, inputs, selected=["equal_weight", "min_variance"])
    assert sentence == f"{start}Looking back at the 2 methods you selected, {end}"
    # Maximum Sharpe is selected and has no result: the count is of those that have one, in a
    # sentence of its own when the second would pass 25 words.
    sentence = one_sentence_answer(run, inputs, selected=KEYS[:3])
    counted = "Of the 3 methods you selected, 2 could be computed. Looking back, "
    assert sentence == f"{start}{counted}{end}"
    # Another method missing as well.
    run = RunResult(run.results[1:], {"max_sharpe": "x", "equal_weight": "x"})
    sentence = one_sentence_answer(run, inputs)
    counted = "Of the 5 methods, 3 could be computed. Looking back, "
    assert sentence == f"{start}{counted}{end}"
    assert_reads_well(sentence)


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
        f"Looking back at the {len(kept)} methods you selected, none of them averaged more "
        f"than cash (12.00% a year). {NAMES[calm.key]} was the steadiest mix, with swings "
        f"(volatility) of about {calm.volatility:.1%} a year."
    )
    assert "no mix of these assets" not in sentence.lower()
    assert_reads_well(sentence)
    # The same when maximum Sharpe is missing (as after a solver failure), all five selected.
    run = RunResult([r for r in full.results if r.key in kept], {"max_sharpe": "x"})
    if len(kept) == 4:
        sentence = one_sentence_answer(run, inputs)
        assert sentence.startswith("Looking back at the 5 methods, of which 4 could be computed, ")
        assert "none of them averaged more than cash (12.00% a year). " in sentence


# Every selection, every failure ---------------------------------------------------------------


def subsets(keys, smallest=0):
    return [c for size in range(smallest, len(keys) + 1) for c in combinations(keys, size)]


# Each case is the inputs and, for the ties, the fields replaced in their results. With two
# assets risk parity and inverse volatility are one portfolio, so they get the same values.
SWEEP = {
    "preset": (preset_inputs(), {}),
    "synthetic": (make_inputs(seed=0), {}),
    "below-cash": (make_inputs(seed=3, rf=0.20), {}),
    "cap-1/N": (make_inputs(n=4, cap=0.25), {}),
    "two-assets": (make_inputs(n=2, seed=3), {}),
    "same-corner": (
        window_inputs(["JPM", "KO", "PG", "XOM"], "2020-05-27", "2021-05-26", 0.30),
        {},
    ),
    "single": (window_inputs(["UNH"], "2024-11-21", "2025-11-25", 1.0), {}),
    "two-tied": (make_inputs(seed=0), {"sharpe": TIED}),
    "three-tied": (make_inputs(seed=0), {"sharpe": TIED | {"min_variance": 1.229}}),
    "all-tied": (
        make_inputs(seed=0),
        {
            "sharpe": {key: 0.502 + 0.0005 * i for i, key in enumerate(KEYS)},
            "volatility": {key: 0.15105 + 0.00008 * i for i, key in enumerate(KEYS)},
        },
    ),
    "steadiest-tied": (
        make_inputs(seed=0),
        {"volatility": {"min_variance": 0.1222, "risk_parity": 0.1224, "equal_weight": 0.1218}},
    ),
    "both-tied": (
        make_inputs(seed=0),
        {
            "sharpe": TIED,
            "volatility": {"min_variance": 0.1282, "risk_parity": 0.1284, "max_sharpe": 0.1281},
        },
    ),
    "tied-around-zero": (
        make_inputs(seed=0),
        {"sharpe": dict(zip(KEYS, [0.004, -0.004, 0.001, -0.2, 0.0], strict=True))},
    ),
    "tied-with-a-shared-portfolio": (
        make_inputs(n=2, seed=3),
        {
            "sharpe": dict(zip(KEYS, [0.402, 0.30, 0.398, 0.401, 0.401], strict=True)),
            "volatility": dict(zip(KEYS, [0.1161, 0.1163, 0.15, 0.1164, 0.1164], strict=True)),
        },
    ),
}


# Measured over this sweep (12,896 answers, 627 of them with a method that came close to Maximum
# Sharpe): 277 of them (2.1%) have a sentence over MAX_WORDS, at most 30 words, and none has
# more than 4 sentences. All are a long opener (the count, or a
# selection of three or four method names) that the wording cannot shorten.
LONGEST_SENTENCE = 30


@pytest.mark.parametrize("case", SWEEP)
def test_every_selection_and_every_failure_gives_a_true_sentence(case):
    inputs, fields = SWEEP[case]
    full = with_fields(run_all(inputs), **fields)
    n_assets = len(inputs.mu)
    fixed = {"100%", narrative.format_rate(inputs.rf), format_percent(1 / n_assets), str(n_assets)}
    for failed in subsets([r.key for r in full.results]):
        kept = [r for r in full.results if r.key not in failed]
        run = RunResult(kept, dict(full.failures) | dict.fromkeys(failed, "x"))
        for selected in subsets(KEYS, smallest=1):
            sentence = one_sentence_answer(run, inputs, selected=list(selected))
            # Sentences are short; the few over MAX_WORDS are a long opener that cannot be
            # split further (see LONGEST_SENTENCE).
            assert_reads_well(sentence, most=LONGEST_SENTENCE, sentences=4)
            if max(word_counts(sentence)) > narrative.MAX_WORDS:
                assert sentence.startswith(("Looking back at the", "Of the", "The "))
            # The best before the steadiest; swings is explained at its first use.
            for gloss in (GLOSS, GLOSS_TIED):
                if gloss in sentence and steady(sentence):
                    assert sentence.index(gloss) < sentence.index(steady(sentence))
            solved = [r for r in kept if r.key in selected]
            # Only the selected methods are named, and a method without a result only to say so.
            for key in KEYS:
                if key not in selected:
                    assert NAMES[key] not in sentence
                elif key in run.failures and NAMES[key] in sentence:
                    assert "no result" in sentence
            # Every number is a computed value at the printed precision, a count, or the
            # table's step in "came close, within 0.01".
            allowed = fixed | {str(len(selected)), str(len(solved))}
            allowed |= {"0.01"} if CLOSE in sentence else set()
            for result in solved:
                allowed |= set(figures(result))
            assert set(numbers_in(sentence.replace(inputs.mu.index[0], ""))) <= allowed
            # Counts agree in number: a count of one is never printed.
            assert not re.search(r"\b1 (methods|assets|could|you)", sentence)
            # A comparison only among at least two computed methods.
            if len(solved) < 2 or n_assets == 1:
                assert not steady(sentence)
            # A comparison says it is made with hindsight exactly once, nothing else does.
            lower = sentence.lower()
            said = lower.count("with hindsight") + lower.count("looking back")
            assert said == (1 if steady(sentence) else 0)
            if len(solved) < len(selected) and len(selected) > 1 and n_assets > 1:
                assert "could be computed" in sentence or "No mix of these assets" in sentence
            if len(solved) == len(selected):
                assert "could be computed" not in sentence and "no result" not in sentence
            # The methods named are the ones the table highlights: every method that shows the
            # top Sharpe ratio, and every one that shows the lowest volatility, with the
            # methods that share their portfolios. More than one portfolio is said as a tie,
            # except that Maximum Sharpe's portfolio is named alone and the others came close.
            if n_assets == 1 or len(portfolios_of(solved)) < 2:
                assert "tied" not in sentence and not steady(sentence)
                assert CLOSE not in sentence
                continue
            tops = with_mates(top_keys(solved), solved)
            several = len(portfolios_of([r for r in solved if r.key in tops])) > 1
            if several and "max_sharpe" in tops:
                leader = with_mates(["max_sharpe"], solved)
                assert best_named(sentence) == leader
                assert close_named(sentence) == [key for key in tops if key not in leader]
                assert GLOSS_TIED not in sentence
            else:
                assert best_named(sentence) == (tops or None)
                assert (GLOSS_TIED in sentence) is several and CLOSE not in sentence
            # "Tied" is never said of Maximum Sharpe.
            tied = [s for s in sentences_of(sentence) if GLOSS_TIED in s]
            assert not any(NAMES["max_sharpe"] in s for s in tied)
            calm = with_mates(calm_keys(solved), solved)
            calm_portfolios = len(portfolios_of([r for r in solved if r.key in calm]))
            if calm_portfolios == len(portfolios_of(solved)):
                # T06: every portfolio is as steady, so one sentence counts them, no list.
                assert "steadiest" not in sentence
                count = "both" if len(solved) == 2 else f"all {len(solved)} methods"
                assert re.search(rf"\b{count}\b[^.]* were about equally steady", lower)
                continue
            assert steadiest_named(sentence) == calm
            assert ("steadiest mixes" in sentence) is (calm_portfolios > 1)


# The words ------------------------------------------------------------------------------------


def test_templates_hold_no_digits_of_their_own():
    # Hard line 2: the only literal numbers in any template are the "100%" of a single asset
    # and the "1 USD" invested, the amount the Returns tab follows.
    templates = [v for k, v in vars(narrative).items() if k.isupper() and isinstance(v, str)]
    assert len(templates) >= 12
    for template in templates:
        words = re.sub(r"\{[a-z_]+\}", "", template).replace("100%", "").replace("1 USD", "")
        assert words.isascii() and not re.search(r"\d", words)
        assert "—" not in template


def test_the_wording_of_the_trade_off_lives_in_one_place():
    assert narrative.GLOSS == GLOSS and narrative.GLOSS_TIED == GLOSS_TIED
    glosses = ("GLOSS", "GLOSS_TIED")
    templates = [v for k, v in vars(narrative).items() if k.isupper() and k not in glosses]
    assert not any("above cash for" in t for t in templates if isinstance(t, str))


def test_the_rate_is_shown_with_the_sliders_two_decimals():
    # H19: the risk-free slider shows "%.2f%%" of the rate in percent, so "4.15%".
    for value in (0.0415, 0.04153, 0.0, 0.10, 0.2, 0.12, 0.0005):
        assert narrative.format_rate(value) == f"{round(value * 100, 2) + 0.0:.2f}%"
    assert narrative.format_rate(0.0415) == "4.15%"
    assert narrative.format_rate(0.04153) == "4.15%"
    assert narrative.format_rate(0.0) == "0.00%"
    assert narrative.format_rate(-0.00001) == "0.00%"
    # Every form that quotes the rate: nothing beats cash, and none in scope above cash.
    inputs = make_inputs(seed=3, rf=0.2015)
    run = run_all(inputs)
    assert list(run.failures) == ["max_sharpe"]
    assert "(20.15% a year)" in one_sentence_answer(run, inputs)
    inputs = make_inputs(seed=3, rf=0.1215)
    inputs.mu[:] = [0.02, 0.03, 0.04, 0.05, 0.06, 0.30]
    full = run_all(inputs)
    kept = [r.key for r in full.results if r.sharpe <= 0]
    assert "none of them averaged more than cash (12.15% a year). " in one_sentence_answer(
        full, inputs, selected=kept
    )


def test_the_percentage_format_is_public_and_unchanged():
    for value in (0.21770, 0.14048, -0.0004, -0.0126, 0.04153, 0.0825, 1.0):
        assert format_percent(value) == f"{round(value, 3) + 0.0:.1%}"
    assert format_percent(-0.0004) == "0.0%" and format_percent(-0.0126) == "-1.3%"
    assert format_percent(0.04153) == "4.2%"


# The best below cash (T03) and every method as steady (T06) ---------------------------------
# Approved on 4 Dec (docs/answer-forms-t03-t06.md). The cases are the document's, on frozen
# prices that the monthly refresh never touches: a cut of the saved stock prices, and the
# review's three cryptocurrencies, downloaded once from Yahoo Finance (not in the saved prices).
CASH_STEADY = Path(__file__).parent / "resources" / "frozen_cash_steady.csv"
CRYPTO = Path(__file__).parent / "resources" / "frozen_crypto.csv"
CASH_WINDOWS = {
    "crypto": (["BTC-USD", "ETH-USD", "SOL-USD"], None, None, 0.0415, 0.38),
    "JNJ-JPM-KO-XOM": (["JNJ", "JPM", "KO", "XOM"], "2019-11-27", "2020-11-27", 0.0415, 0.30),
    "HD-JNJ-KO-PG-UNH": (
        ["HD", "JNJ", "KO", "PG", "UNH"],
        "2022-11-27",
        "2023-11-27",
        0.0415,
        0.30,
    ),
    "JNJ-WMT-XOM": (["JNJ", "WMT", "XOM"], "2018-11-26", "2021-11-26", 0.10, 0.38),
    "MSFT-PG-WMT": (["MSFT", "PG", "WMT"], "2021-11-27", "2023-11-27", 0.10, 1.0),
    "AAPL-MSFT": (["AAPL", "MSFT"], "2021-11-29", "2026-11-27", 0.0415, 0.55),
    "JPM-KO-MSFT": (["JPM", "KO", "MSFT"], "2020-11-27", "2022-11-25", 0.10, 0.60),
    "PG-UNH-XOM": (["PG", "UNH", "XOM"], "2023-11-27", "2024-11-27", 0.0415, 0.45),
    "WMT-XOM": (["WMT", "XOM"], "2023-11-27", "2026-11-27", 0.10, 1.0),
    "HD-JPM-PG": (["HD", "JPM", "PG"], "2021-11-29", "2022-11-25", 0.10, 0.35),
    "JNJ-JPM-PG-WMT": (["JNJ", "JPM", "PG", "WMT"], "2022-11-28", "2023-11-27", 0.10, 0.35),
}
EVEN_SO = "Even so, 1 USD in"
EVERYTHING = "It put everything in"
EQUALLY = "were about equally steady"


def cash_case(window, failed=(), cap=None):
    """The prices, the inputs and the run of a window, with `failed` left without a result."""
    tickers, start, end, rf, window_cap = CASH_WINDOWS[window]
    if window == "crypto":
        prices = pd.read_csv(CRYPTO, index_col=0, parse_dates=True, comment="#")
        types = dict.fromkeys(tickers, "cryptocurrency")
    else:
        prices = pd.read_csv(CASH_STEADY, index_col=0, parse_dates=True, comment="#")
        prices, types = prices.loc[start:end, tickers], None
    inputs = build_inputs(prices, rf, window_cap if cap is None else cap, asset_types=types)
    full = run_all(inputs)
    run = RunResult(
        [r for r in full.results if r.key not in failed],
        dict(full.failures) | dict.fromkeys(failed, "x"),
    )
    return prices, inputs, run


# Form: (window, selected, methods without a result, answer, words per sentence).
CASH_FORMS = {
    # T03, below 1 USD: the owner's sentence word for word. R1 is the review's case.
    "R1": (
        "crypto",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a "
        "year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the "
        "period at 0.68 USD: with swings this large, the money grows less than the average "
        "suggests. Minimum variance was the steadiest mix, with swings of about 62.2%.",
        [25, 24, 11],
    ),
    "R2": (
        "crypto",
        ["min_variance", "max_sharpe"],
        [],
        "Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash "
        "for the risk it took. It averaged 13.6% a year, with swings (volatility) of about 65.3%. "
        "Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money "
        "grows less than the average suggests. Minimum variance was the steadiest mix, with "
        "swings of about 62.2%.",
        [20, 11, 24, 11],
    ),
    "R3": (
        "crypto",
        None,
        ["equal_weight"],
        "Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most "
        "above cash for the risk it took: 13.6% a year on average, with swings (volatility) of "
        "about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, "
        "the money grows less than the average suggests. Minimum variance was the steadiest "
        "mix, with swings of about 62.2%.",
        [8, 25, 24, 11],
    ),
    "R5": (
        "crypto",
        NOT_MAX_SHARPE,
        [],
        "Looking back at the 4 methods you selected, Equal weight earned the most above cash for "
        "the risk it took. It averaged 12.3% a year, with swings (volatility) of about 64.9%. "
        "Even so, 1 USD in it ended the period at 0.64 USD: with swings this large, the money "
        "grows less than the average suggests. Minimum variance was the steadiest mix, with "
        "swings of about 62.2%.",
        [20, 11, 24, 11],
    ),
    "R6": (
        "crypto",
        ["risk_parity", "inverse_volatility"],
        [],
        "Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for "
        "the most above cash for the risk they took. They averaged 11.7% and 11.6% a year, with "
        "swings (volatility) of about 62.8% and 62.7%. Even so, 1 USD in each ended the period "
        "at 0.67 USD or less: with swings this large, money grows less than the average "
        "suggests. Inverse volatility was also the steadiest mix, with swings of about 62.7%.",
        [24, 15, 25, 12],
    ),
    "S1": (
        "JNJ-JPM-KO-XOM",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 5.2% a "
        "year on average, with swings (volatility) of about 35.8%. Even so, 1 USD in it ended the "
        "period at 0.99 USD: with swings this large, the money grows less than the average "
        "suggests. Minimum variance was the steadiest mix, with swings of about 35.0%.",
        [25, 24, 11],
    ),
    # T03, the money grew but less than cash: cash's figure in brackets.
    "S2": (
        "HD-JNJ-KO-PG-UNH",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 4.2% a "
        "year on average, with swings (volatility) of about 12.9%. Even so, 1 USD in it ended the "
        "period at 1.03 USD (1.04 USD in cash): with swings, money grows less than the average "
        "suggests. Minimum variance was the steadiest mix, with swings of about 11.3%.",
        [25, 25, 11],
    ),
    "S3": (
        "JNJ-WMT-XOM",
        None,
        [],
        "With hindsight, Minimum variance, Maximum Sharpe and Inverse volatility land on the same "
        "portfolio here, because the cap sets the weights. It earned the most above cash for the "
        "risk it took: 11.7% a year on average, with swings (volatility) of about 19.7%. Even "
        "so, 1 USD in it ended the period at 1.34 USD (1.35 USD in cash): with swings, money "
        "grows less than the average suggests. It was also the steadiest mix.",
        [21, 22, 25, 6],
    ),
    "S4": (
        "MSFT-PG-WMT",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 11.6% a "
        "year on average, with swings (volatility) of about 31.1%. It put everything in MSFT, the "
        "asset that did best for its risk. Even so, 1 USD in it ended the period at 1.15 USD "
        "(1.22 USD in cash): with swings, money grows less than the average suggests. Minimum "
        "variance was the steadiest mix, with swings of about 16.6%.",
        [25, 13, 25, 11],
    ),
    # Five sentences: only on top of a four-sentence form with a method without a result.
    "R4": (
        "JNJ-WMT-XOM",
        ["equal_weight", "min_variance", "max_sharpe", "risk_parity"],
        ["equal_weight"],
        "Of the 4 methods you selected, 3 could be computed. Looking back, Minimum variance and "
        "Maximum Sharpe land on the same portfolio here, because the cap sets the weights. It "
        "earned the most above cash for the risk it took: 11.7% a year on average, with swings "
        "(volatility) of about 19.7%. Even so, 1 USD in it ended the period at 1.34 USD (1.35 USD "
        "in cash): with swings, money grows less than the average suggests. It was also the "
        "steadiest mix.",
        [10, 19, 22, 25, 6],
    ),
    # T06. Q1 is the review's case: ?assets=AAPL+MSFT with the defaults, on the saved prices.
    "Q1": (
        "AAPL-MSFT",
        None,
        [],
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 17.0% a "
        "year on average, with swings (volatility) of about 24.7%. All 5 methods were about "
        "equally steady, with swings near 24.7%.",
        [25, 11],
    ),
    "Q2": (
        "AAPL-MSFT",
        ["equal_weight", "max_sharpe"],
        [],
        "Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash "
        "for the risk it took. It averaged 17.0% a year, with swings (volatility) of about 24.7%. "
        "Both methods were about equally steady, with swings near 24.7%.",
        [20, 11, 10],
    ),
    "Q3": (
        "AAPL-MSFT",
        None,
        ["equal_weight"],
        "Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most "
        "above cash for the risk it took: 17.0% a year on average, with swings (volatility) of "
        "about 24.7%. All 4 methods were about equally steady, with swings near 24.7%.",
        [8, 25, 11],
    ),
    "Q4": (
        "JPM-KO-MSFT",
        ["risk_parity", "inverse_volatility"],
        [],
        "Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for "
        "the most above cash for the risk they took. They averaged 12.6% and 12.6% a year, with "
        "swings (volatility) of about 17.5% and 17.5%. Both methods were about equally steady, "
        "with swings near 17.5%.",
        [24, 15, 10],
    ),
    "Q5": (
        "PG-UNH-XOM",
        ["equal_weight", "min_variance", "max_sharpe"],
        ["equal_weight"],
        "Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned "
        "the most above cash for the risk it took: 18.7% a year on average, with swings "
        "(volatility) of about 11.6%. Minimum variance came close, within 0.01 in Sharpe ratio. "
        "Both methods were about equally steady, with swings near 11.6%.",
        [10, 25, 9, 10],
    ),
    "Q6": (
        "WMT-XOM",
        ["equal_weight", "risk_parity", "inverse_volatility"],
        [],
        "Looking back at the 3 methods you selected, the portfolio shared by Risk parity and "
        "Inverse volatility earned the most above cash for the risk it took. It averaged 27.8% a "
        "year, with swings (volatility) of about 17.0%. All 3 methods were about equally steady, "
        "with swings near 17.0%.",
        [27, 11, 11],
    ),
    "Q7": (
        "HD-JPM-PG",
        ["min_variance", "risk_parity"],
        [],
        "No mix of these assets within the limits averaged more than cash (10.00% a year), so "
        "there is no best trade-off to show. Looking back at the 2 methods you selected, both "
        "were about equally steady, with swings (volatility) near 22.0% a year.",
        [23, 20],
    ),
    "Q8": (
        "JNJ-JPM-PG-WMT",
        ["min_variance", "inverse_volatility"],
        [],
        "Looking back at the 2 methods you selected, none of them averaged more than cash "
        "(10.00% a year). Both methods were about equally steady, with swings (volatility) near "
        "11.0% a year.",
        [18, 13],
    ),
}


@pytest.mark.parametrize("form", CASH_FORMS)
def test_the_best_below_cash_and_every_method_as_steady(form):
    window, selected, failed, answer, words = CASH_FORMS[form]
    prices, inputs, run = cash_case(window, failed)
    sentence = one_sentence_answer(run, inputs, selected, prices=prices)
    assert sentence == answer
    assert word_counts(sentence) == words
    assert_reads_well(sentence, most=27, sentences=5)
    # Without the prices the answer is the one of before T03; T06 needs no prices.
    before = one_sentence_answer(run, inputs, selected)
    assert EVEN_SO not in before
    assert [s for s in sentences_of(sentence) if not s.startswith(EVEN_SO)] == sentences_of(before)


def test_the_ending_value_is_the_returns_tabs_and_cash_compounds_the_rate():
    prices, inputs, run = cash_case("crypto")
    best = by_key(run)["max_sharpe"]
    ending = growth_of_one(prices, best.weights).iloc[-1]
    sentence = one_sentence_answer(run, inputs, prices=prices)
    assert f"ended the period at {ending:.2f} USD:" in sentence
    # Cash: the rate split over the periods of a year, on every daily return of the period.
    cash = growth_of_cash(prices, inputs.rf, inputs.periods_per_year)
    assert inputs.periods_per_year == 365 and len(prices) == 1826
    assert cash.iloc[0] == 1.0
    assert cash.iloc[-1] == pytest.approx((1 + 0.0415 / 365) ** 1825, rel=1e-12)
    assert ending < 1 < cash.iloc[-1]


def test_no_sentence_when_the_best_and_cash_print_the_same():
    # At a 39% cap the best ends at 1.3481 USD and cash at 1.3498 USD: both print 1.35 USD.
    prices, inputs, run = cash_case("JNJ-WMT-XOM", cap=0.39)
    best = by_key(run)["max_sharpe"]
    ending = growth_of_one(prices, best.weights).iloc[-1]
    cash = growth_of_cash(prices, inputs.rf, inputs.periods_per_year).iloc[-1]
    assert ending < cash and f"{ending:.2f}" == f"{cash:.2f}" == "1.35"
    assert EVEN_SO not in one_sentence_answer(run, inputs, prices=prices)


@pytest.mark.parametrize("window", ["crypto", "JNJ-WMT-XOM", "MSFT-PG-WMT", "AAPL-MSFT"])
def test_below_cash_and_equally_steady_over_every_selection(window):
    """Every selection, with no method or one method without a result: the T03 sentence comes
    right after the best's figures, says only computed figures, and adds no sentence over
    MAX_WORDS; answers have two to six sentences; T06 names no method and adds no number."""
    prices, inputs, full = cash_case(window)
    for failed in [(), *[(r.key,) for r in full.results]]:
        kept = [r for r in full.results if r.key not in failed]
        run = RunResult(kept, dict(full.failures) | dict.fromkeys(failed, "x"))
        for selected in subsets(KEYS, smallest=1):
            sentence = one_sentence_answer(run, inputs, list(selected), prices=prices)
            before = one_sentence_answer(run, inputs, list(selected))
            parts = sentences_of(sentence)
            assert len(parts) <= 6  # five, and the one asset the best holds
            long_now = [s for s in parts if len(s.split()) > narrative.MAX_WORDS]
            assert set(long_now) <= set(sentences_of(before))
            said = [i for i, s in enumerate(parts) if s.startswith(EVEN_SO)]
            if not said:
                assert sentence == before
                continue
            assert len(said) == 1 and len(parts) >= 3
            words = parts[said[0]]
            assert len(words.split()) <= narrative.MAX_WORDS
            # It follows the best's figures, or the claim when the figures are not given.
            # The one asset the best holds, when said, sits between the two.
            previous = parts[said[0] - 1]
            if previous.startswith(EVERYTHING):
                previous = parts[said[0] - 2]
            assert "(volatility) of about" in previous or previous.endswith("took.")
            solved = [r for r in kept if r.key in selected]
            endings = {f"{growth_of_one(prices, r.weights).iloc[-1]:.2f} USD" for r in solved}
            cash = growth_of_cash(prices, inputs.rf, inputs.periods_per_year).iloc[-1]
            usd = re.findall(r"[\d.]+ USD", words.replace("1 USD in", ""))
            assert usd[0] in endings and float(usd[0].split()[0]) < round(cash, 2)
            assert usd[1:] in ([], [f"{cash:.2f} USD"])
            if EQUALLY in sentence:
                assert not re.search(r"\d", re.sub(r"near [\d.]+%", "", words))


def test_equally_steady_counts_the_methods_compared():
    # Everything compared is as steady: the count is of the methods with a result.
    prices, inputs, run = cash_case("AAPL-MSFT")
    for failed in [(), ("equal_weight",), ("equal_weight", "max_sharpe")]:
        kept = RunResult([r for r in run.results if r.key not in failed], run.failures)
        sentence = one_sentence_answer(kept, inputs)
        n = 5 - len(failed)
        assert f"All {n} methods {EQUALLY}" in sentence
        assert "steadiest" not in sentence


# The best holds one asset alone (owner, 5 Dec 2026) ----------------------------------------------


def one_asset_inputs(top="A2"):
    """Three assets with no cap; `top` has by far the highest return, so Maximum Sharpe holds it
    alone. A0 is the calmest and far from the others, so minimum variance leans on it."""
    names = ["A0", "A1", "A2"]
    mu = pd.Series([0.03, 0.05, 0.06], index=names)
    mu[top] = 0.60
    vol = np.array([0.05, 0.30, 0.30])
    cov = pd.DataFrame(np.diag(vol**2) + 0.9 * (np.outer(vol, vol) - np.diag(vol**2)), names, names)
    return Inputs(mu=mu, cov=cov, rf=0.02, max_weight=1.0)


def test_the_best_put_everything_in_one_asset():
    inputs = one_asset_inputs()
    run = run_all(inputs)
    best = next(r for r in run.results if r.key == "max_sharpe")
    assert format_percent(best.weights["A2"]) == "100.0%"
    sentence = one_sentence_answer(run, inputs)
    parts = sentences_of(sentence)
    assert parts[1] == "It put everything in A2, the asset that did best for its risk."
    assert parts[0].startswith("With hindsight, Maximum Sharpe earned the most above cash")
    assert "(volatility) of about" in parts[0] and len(parts) == 3
    assert_reads_well(sentence)
    # The sentence is the package's template, with a ticker of the inputs and nothing else.
    assert narrative.EVERYTHING_IN_ONE == (
        "it put everything in {only_asset}, the asset that did best for its risk."
    )
    # With a cap no method can hold one asset alone, so it is not said.
    capped = replace(inputs, max_weight=0.6)
    assert EVERYTHING not in one_sentence_answer(run_all(capped), capped)
    # One method ticked: nothing is compared, so no best is named and nothing is added.
    assert EVERYTHING not in one_sentence_answer(run, inputs, ["max_sharpe"])


def test_everything_in_one_asset_is_said_only_when_it_is_true():
    """Over many inputs and every selection: the sentence appears exactly when one portfolio is
    named as the best, its largest weight prints as 100.0% and that asset has the highest Sharpe
    ratio of the assets; it names that asset and comes right after the best's figures."""
    seen = 0
    for inputs in [
        one_asset_inputs("A2"),
        one_asset_inputs("A1"),
        *[make_inputs(3, s) for s in range(12)],
    ]:
        run = run_all(inputs)
        ratios = (inputs.mu - inputs.rf) / np.sqrt(np.diag(inputs.cov))
        for selected in subsets(KEYS, smallest=1):
            sentence = one_sentence_answer(run, inputs, list(selected))
            parts = sentences_of(sentence)
            said = [i for i, part in enumerate(parts) if part.startswith(EVERYTHING)]
            holders = [
                r
                for r in run.results
                if r.key in selected and format_percent(r.weights.max()) == "100.0%"
            ]
            if not said:
                # Never left out when Maximum Sharpe is compared with others and holds one asset.
                alone = any(r.key == "max_sharpe" for r in holders)
                assert not (alone and len(selected) > 1 and ratios.max() > 0)
                continue
            seen += 1
            assert len(said) == 1 and said[0] >= 1 and holders
            asset = parts[said[0]].split()[4].rstrip(",")
            assert asset in inputs.mu.index and asset == ratios.idxmax()
            assert any(r.weights.idxmax() == asset for r in holders)
            assert "(volatility) of about" in parts[said[0] - 1]
            assert (
                parts[said[0]]
                == f"It put everything in {asset}, the asset that did best for its risk."
            )
    assert seen > 20


def test_a_method_all_in_an_asset_that_did_not_do_best_is_not_said_to():
    """Minimum variance is named the best and is all in the calmest asset, but another asset has
    the highest Sharpe ratio on its own: "the asset that did best for its risk" is not said."""
    names = ["A0", "A1", "A2"]
    vol = np.array([0.10, 0.50, 0.40])
    corr = np.array([[1, 0.9, 0.9], [0.9, 1, 0.5], [0.9, 0.5, 1]])
    cov = pd.DataFrame(corr * np.outer(vol, vol), names, names)
    mu = pd.Series([0.10, 0.50, -0.20], index=names)
    inputs = Inputs(mu=mu, cov=cov, rf=0.02, max_weight=1.0)
    run = run_all(inputs)
    calm = next(r for r in run.results if r.key == "min_variance")
    assert format_percent(calm.weights["A0"]) == "100.0%"
    assert ((mu - 0.02) / vol).idxmax() == "A1"  # A0 is held alone and did not do best
    sentence = one_sentence_answer(run, inputs, ["equal_weight", "min_variance"])
    assert "Minimum variance earned the most above cash" in sentence  # it is the best named
    assert EVERYTHING not in sentence
