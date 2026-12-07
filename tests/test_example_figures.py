"""The example's figures, pinned. The only tests whose expected values depend on the saved data.

Every other test computes what it expects from the data it reads, so it keeps passing when the
saved prices (`data/snapshots/preset_prices.csv`) or the saved rate
(`data/snapshots/risk_free.csv`) are refreshed. These do not: they hold the figures the example
shows today, digit for digit, so that a change in the calculation cannot move them unnoticed.
After a refresh, update the figures here and nowhere else.

The refresh runs by hand on the 5th of each month (or the next day the owner is available). Both
scripts stop at the last trading day of the previous month, whatever the day or time they run, so
the saved data always ends there.

1. `uv run python scripts/refresh_snapshot.py` and `uv run python scripts/refresh_risk_free.py`
2. `uv run pytest`: the failures should all be in this file, each naming the figure that moved.
3. `uv run python tests/test_example_figures.py` prints the block of figures as the data now
   gives them. Read the differences (a month of new prices moves most of them a little), then
   paste the block over the one below, between the two marker lines.
4. `uv run pytest` again: everything passes.

If a test outside this file fails after a refresh, that test pins a figure it should compute:
fix the test, or move it here.
"""

import json
import textwrap
from functools import cache

import pytest

from optimizer.constraints import default_max_weight
from optimizer.data import DEFAULT_PRESET, saved_prices, saved_risk_free
from optimizer.estimators import build_inputs
from optimizer.methods import RiskParity
from optimizer.metrics import RunResult, run_all
from optimizer.narrative import one_sentence_answer
from test_methods import PRESET_ORDER, calm_asset_inputs
from test_narrative import assert_reads_well

YEARS = 5
RATE = 0.04  # a round rate for the reviewed table; the last sentence uses the saved rate
CAP = 0.30

# What is pinned:
# RESULTS: the five methods on the example (5 years of saved prices, rate 4.00%, cap 30%, sample
#   covariance), average return and volatility, as reviewed in Parts 4 and 5.
# LEDOIT_WOLF_AAPL_VARIANCE: AAPL's annualized variance in the Ledoit-Wolf covariance of the
#   same five years.
# CALM_ASSET_WEIGHTS: risk parity at a 30% cap on the ten stocks plus a very calm asset, which
#   is held at the cap.
# SENTENCES: the answer above the results at the round rate, and as the example opens (the
#   saved rate and the default cap, 100%).

# --- the figures: edit only between these two lines ---------------------------------------------
RESULTS = {
    "equal_weight": "14.7606% / 13.2869%",
    "min_variance": "16.2159% / 12.2227%",
    "max_sharpe": "21.7697% / 14.0477%",
    "risk_parity": "15.1062% / 12.8371%",
    "inverse_volatility": "14.8720% / 12.9067%",
}
LEDOIT_WOLF_AAPL_VARIANCE = "0.0782519"
CALM_ASSET_WEIGHTS = {
    "AAPL": "5.2%",
    "HD": "5.7%",
    "JNJ": "9.0%",
    "JPM": "6.4%",
    "KO": "8.4%",
    "MSFT": "6.4%",
    "PG": "7.8%",
    "UNH": "6.0%",
    "WMT": "7.0%",
    "XOM": "8.1%",
}
SENTENCES = {
    "all five": (
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% "
        "a year on average, with swings (volatility) of about 14.0%. Minimum variance was the "
        "steadiest mix, with swings of about 12.2%."
    ),
    "three selected": (
        "Looking back at the 3 methods you selected, Maximum Sharpe earned the most above cash "
        "for the risk it took. It averaged 21.8% a year, with swings (volatility) of about "
        "14.0%. Inverse volatility was the steadiest mix, with swings of about 12.9%."
    ),
    "three selected without the best two": (
        "Looking back at the 3 methods you selected, Risk parity earned the most above cash for "
        "the risk it took. It averaged 15.1% a year, with swings (volatility) of about 12.8%, "
        "and was also the steadiest mix."
    ),
    "three selected, one without a result": (
        "Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned "
        "the most above cash for the risk it took: 21.8% a year on average, with swings "
        "(volatility) of about 14.0%. Equal weight was the steadiest mix, with swings of about "
        "13.3%."
    ),
    "all five at the saved rate": (
        "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% "
        "a year on average, with swings (volatility) of about 14.1%. Minimum variance was the "
        "steadiest mix, with swings of about 12.2%."
    ),
}
# --- end of the figures -------------------------------------------------------------------------

THREE = ["equal_weight", "max_sharpe", "inverse_volatility"]
WITHOUT_THE_BEST_TWO = ["equal_weight", "risk_parity", "inverse_volatility"]
ONE_FAILED = ["equal_weight", "min_variance", "max_sharpe"]


@cache
def current_figures() -> dict:
    """The same figures computed from the saved data as it is now, in the form pinned above."""
    prices = saved_prices(DEFAULT_PRESET, YEARS).prices
    inputs = build_inputs(prices, RATE, CAP)
    run = run_all(inputs)
    without_min_variance = RunResult(
        [r for r in run.results if r.key != "min_variance"], {"min_variance": "no answer"}
    )
    shrunk = build_inputs(prices, RATE, CAP, covariance="ledoit_wolf")
    calm = RiskParity().weights(calm_asset_inputs(PRESET_ORDER, 2e-4, CAP))
    saved_rate = saved_risk_free().rate
    opening = build_inputs(prices, saved_rate, default_max_weight(len(DEFAULT_PRESET)))
    return {
        "RESULTS": {r.key: f"{r.expected_return:.4%} / {r.volatility:.4%}" for r in run.results},
        "LEDOIT_WOLF_AAPL_VARIANCE": f"{shrunk.cov.loc['AAPL', 'AAPL']:.7f}",
        "CALM_ASSET_WEIGHTS": {ticker: f"{calm[ticker]:.1%}" for ticker in PRESET_ORDER},
        "SENTENCES": {
            "all five": one_sentence_answer(run, inputs),
            "three selected": one_sentence_answer(run, inputs, selected=THREE),
            "three selected without the best two": one_sentence_answer(
                run, inputs, selected=WITHOUT_THE_BEST_TWO
            ),
            "three selected, one without a result": one_sentence_answer(
                without_min_variance, inputs, selected=ONE_FAILED
            ),
            "all five at the saved rate": one_sentence_answer(run_all(opening), opening),
        },
    }


def moved(name, now, pinned):
    return (
        f"{name} moved: the saved data now gives {now!r}, pinned is {pinned!r}. After a refresh "
        "of the saved data, update the figures at the top of tests/test_example_figures.py."
    )


@pytest.mark.parametrize("key", RESULTS)
def test_the_results_table_of_the_example(key):
    now = current_figures()["RESULTS"]
    assert list(now) == list(RESULTS)
    assert now[key] == RESULTS[key], moved(f"RESULTS[{key!r}]", now[key], RESULTS[key])


def test_the_ledoit_wolf_variance_of_the_example():
    now = current_figures()["LEDOIT_WOLF_AAPL_VARIANCE"]
    assert now == LEDOIT_WOLF_AAPL_VARIANCE, moved(
        "LEDOIT_WOLF_AAPL_VARIANCE", now, LEDOIT_WOLF_AAPL_VARIANCE
    )


def test_risk_parity_weights_next_to_a_calm_asset():
    now = current_figures()["CALM_ASSET_WEIGHTS"]
    assert now == CALM_ASSET_WEIGHTS, moved("CALM_ASSET_WEIGHTS", now, CALM_ASSET_WEIGHTS)


@pytest.mark.parametrize("name", SENTENCES)
def test_the_sentences_of_the_example(name):
    now = current_figures()["SENTENCES"]
    assert list(now) == list(SENTENCES)
    assert now[name] == SENTENCES[name], moved(f"SENTENCES[{name!r}]", now[name], SENTENCES[name])
    assert_reads_well(now[name], most=48)


@pytest.mark.parametrize("years", [3, 5, 10])
def test_the_example_never_ends_below_cash_or_all_as_steady(years):
    """T03 and T06 (merge H) never show on the ready-made example: at every period of the
    quick buttons, five caps and every rate of the slider in steps of 0.25 points, the best
    ends above cash and the methods are not all as steady. Depends on the saved data: after a
    refresh, a failure here means the example now shows one of those sentences."""
    prices = saved_prices(DEFAULT_PRESET, years).prices
    for cap in (0.15, 0.20, 0.30, 0.50, 1.0):
        for step in range(41):
            inputs = build_inputs(prices, step * 0.0025, cap)
            sentence = one_sentence_answer(run_all(inputs), inputs, prices=prices)
            assert "Even so" not in sentence and "equally steady" not in sentence, (cap, step)


def block() -> str:
    """The figures as the saved data gives them now, written the way the block above is."""
    lines = []
    for name, value in current_figures().items():
        if isinstance(value, str):
            lines.append(f"{name} = {json.dumps(value)}")
            continue
        lines.append(f"{name} = {{")
        for key, item in value.items():
            if len(item) < 60:
                lines.append(f"    {json.dumps(key)}: {json.dumps(item)},")
                continue
            lines.append(f"    {json.dumps(key)}: (")
            pieces = textwrap.wrap(item, 88, drop_whitespace=False)
            lines += [f"        {json.dumps(piece)}" for piece in pieces]
            lines.append("    ),")
        lines.append("}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(block())
