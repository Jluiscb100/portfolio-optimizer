"""On-screen metric labels, and one-line definitions of the metrics and methods, in one place.

The comparison table, the method selector, and the Risk and Methodology tabs of Part 7 take
their words from here, so they cannot drift apart. Method display names come from the package
(`METHODS[i].name`); only their definitions live here. Every entry carries the key of its
Methodology section, for the "Learn more" links.
"""

from dataclasses import dataclass

# The Methodology tab's address. None until the tab exists (Part 7); setting it turns on every
# "Learn more" link on the page at once.
METHODOLOGY_URL: str | None = None


@dataclass(frozen=True)
class Metric:
    label: str
    definition: str  # one sentence
    fmt: str
    better: str | None  # "higher", "lower", or None for no highlight
    section: str  # Methodology section key


METRICS = {
    "expected_return": Metric(
        "Average return",
        "The historical average of the daily returns over the period, annualized, not a forecast.",
        "{:.1%}",
        "higher",
        "average-return",
    ),
    "volatility": Metric(
        "Volatility",
        "How much the value swings in a year; lower is calmer.",
        "{:.1%}",
        "lower",
        "volatility",
    ),
    "sharpe": Metric(
        "Sharpe",
        "Return above the risk-free rate for each unit of volatility.",
        "{:.2f}",
        "higher",
        "sharpe",
    ),
    "effective_n": Metric(
        "Effective N",
        "How many equal-sized holdings the mix is worth; higher means more spread out.",
        "{:.1f}",
        None,
        "effective-n",
    ),
    "max_weight": Metric(
        "Largest weight",
        "The share of money in the biggest single holding.",
        "{:.1%}",
        "lower",
        "largest-weight",
    ),
    "var": Metric(
        "1-day VaR (95%)",
        "On 1 day in 20, the loss was at least this much.",
        "{:.2%}",
        "lower",
        "var",
    ),
    "cvar": Metric(
        "1-day CVaR (95%)",
        "The average loss on those worst days, the worst 1 in 20.",
        "{:.2%}",
        "lower",
        "cvar",
    ),
}

# Rows of the comparison table, in order. Remove "var" and "cvar" here to drop those rows.
TABLE_ROWS = ["expected_return", "volatility", "sharpe", "effective_n", "max_weight", "var", "cvar"]


@dataclass(frozen=True)
class MethodInfo:
    definition: str  # one sentence, read after the method's name and a colon
    section: str


METHOD_INFO = {
    "equal_weight": MethodInfo("the same share in every asset.", "equal-weight"),
    "min_variance": MethodInfo("the mix with the lowest past volatility.", "minimum-variance"),
    "max_sharpe": MethodInfo(
        "the mix with the most return above the risk-free rate for each unit of volatility.",
        "maximum-sharpe",
    ),
    "risk_parity": MethodInfo("each asset adds the same amount of risk.", "risk-parity"),
    "inverse_volatility": MethodInfo(
        "calmer assets get more, in proportion to one over their volatility.",
        "inverse-volatility",
    ),
}

HIGHLIGHT_NOTE = "Highlighted: the strongest value in each row among the methods shown."
HIGHLIGHT_SECTION = "comparison-table"


def label(key: str) -> str:
    return METRICS[key].label


def method_line(name: str, key: str) -> str:
    """The one-line definition of a method, for example "Equal weight: the same share..."."""
    return f"{name}: {METHOD_INFO[key].definition}"


def learn_more_href(section: str) -> str | None:
    """The "Learn more" address for a Methodology section, or None while there is no tab."""
    return f"{METHODOLOGY_URL}#{section}" if METHODOLOGY_URL else None
