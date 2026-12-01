"""On-screen metric labels, and one-line definitions of the metrics and methods, in one place.

For Part 7 (the Data tab): `optimizer.estimators.asset_statistics` must receive
`inputs.periods_per_year` (365 for a crypto-only selection, else 252), so its per-asset figures
are annualized like the ones the methods use; build the inputs with `cache.inputs_for`.

The comparison table, the method selector, and the Risk and Methodology tabs of Part 7 take
their words from here, so they cannot drift apart. Method display names come from the package
(`METHODS[i].name`); only their definitions live here. Every entry carries the key of its
Methodology section, for the "Learn more" links.
"""

from dataclasses import dataclass

from optimizer.narrative import SHARPE_DECIMALS

# The Methodology tab's address. None until the tab exists (Part 7); setting it turns on every
# "Learn more" link on the page at once.
METHODOLOGY_URL: str | None = None

# Where the footer's "methodology" link points. Until the Methodology tab exists it is the
# document on GitHub; Part 7 switches it to the tab here, in this one line.
FOOTER_METHODOLOGY_HREF = (
    "https://github.com/Jluiscb100/portfolio-optimizer/blob/main/docs/methodology.md"
)


# Every number the app writes goes through these two. Rounding first and adding 0.0 turns a
# negative value that rounds to zero into a plain zero, so nothing reads "-0.0%". `percent` with
# one decimal is the same expression as `optimizer.narrative.format_percent`, and `number` at
# the package's SHARPE_DECIMALS the same as `optimizer.narrative.format_sharpe`, so the table,
# the charts and the sentence always print a value alike (tests/test_app_smoke.py holds them
# together).
def percent(value: float, decimals: int = 1) -> str:
    return f"{round(value, decimals + 2) + 0.0:.{decimals}%}"


def prints_as_zero(value: float, decimals: int = 1) -> bool:
    """Whether `percent` writes this value as zero ("0.0%"): the same rounding, as a number."""
    return round(value, decimals + 2) == 0


def number(value: float, decimals: int) -> str:
    return f"{round(value, decimals) + 0.0:.{decimals}f}"


@dataclass(frozen=True)
class Metric:
    label: str
    definition: str  # one sentence
    is_percent: bool
    decimals: int
    better: str | None  # "higher", "lower", or None for no highlight
    section: str  # Methodology section key

    def show(self, value: float) -> str:
        """The value as the table prints it."""
        if self.is_percent:
            return percent(value, self.decimals)
        return number(value, self.decimals)


METRICS = {
    "expected_return": Metric(
        "Average return",
        "The historical average of the daily returns over the period, annualized, not a forecast.",
        True,
        1,
        "higher",
        "average-return",
    ),
    "volatility": Metric(
        "Volatility",
        "How much the value swings in a year; lower is calmer.",
        True,
        1,
        "lower",
        "volatility",
    ),
    "sharpe": Metric(
        "Sharpe",
        "Return above the risk-free rate for each unit of volatility.",
        False,
        SHARPE_DECIMALS,  # the package's: the sentence decides ties at this precision
        "higher",
        "sharpe",
    ),
    "effective_n": Metric(
        "Effective N",
        "How many equal-sized holdings the mix is worth; higher means more spread out.",
        False,
        1,
        None,
        "effective-n",
    ),
    "max_weight": Metric(
        "Largest weight",
        "The share of money in the biggest single holding.",
        True,
        1,
        "lower",
        "largest-weight",
    ),
    "var": Metric(
        "1-day VaR (95%)",
        "On 1 day in 20, the loss was at least this much.",
        True,
        2,
        "lower",
        "var",
    ),
    "cvar": Metric(
        "1-day CVaR (95%)",
        "On the worst 1 day in 20, the loss averaged this much.",
        True,
        2,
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


# Tabs and charts (Part 7). Every word a chart or a tab puts on screen is here, next to the
# table's, so the two cannot drift apart. Axis titles are the metric labels above
# (`label("volatility")`, `label("expected_return")`); method names come from the package.
TAB_COMPARISON = "Comparison"
TAB_WEIGHTS = "Weights"

FRONTIER_NAME = "Efficient frontier"  # the line's entry in the legend and its hover title
# The owner's sentence, shown when there is a line. "Below it" is read at the point's own
# volatility: the line is the most return there was at that volatility.
FRONTIER_INTRO = (
    "The line shows, looking back, the highest average return available for each level of "
    "volatility, within the max weight per asset. Points below it earned less for the risk "
    "they took."
)
# Shown instead of the sentence above when the frontier has one point.
FRONTIER_SINGLE_POINT = (
    "There is no line here: with these assets and this max weight per asset, the calmest "
    "portfolio is also the one with the highest average return, so the line is a single point."
)
FRONTIER_IN_SAMPLE = (
    "In-sample: the line and the points are measured on the same history, so this is not a "
    "forecast."
)
FRONTIER_APPROXIMATE = (
    "The line is approximate in places: some of its points could not be confirmed."
)
FRONTIER_ERROR_TITLE = "The chart could not be drawn"
FRONTIER_ALT = (
    "Chart of volatility against average return: the efficient frontier as a line and one "
    "point for each selected method."
)
TOP_HOLDINGS = "Largest holdings"  # in the line's hover: the biggest weights at that point

WEIGHTS_INTRO = "Each cell is the share of the portfolio that a method puts in one asset."
# Under the weights table. The scale runs from no fill at 0% to the strongest tint at the max
# weight per asset, so the shade says how close a weight is to the limit; `weights_shade` fills
# in the cap as the slider shows it.
WEIGHTS_SHADE = "Shade: darker means closer to the max weight per asset ({cap})."


def weights_shade(cap: float) -> str:
    return WEIGHTS_SHADE.format(cap=percent(cap, 0))


WEIGHTS_FIRST_COLUMN = "Asset"  # the first column's header, for screen readers
WEIGHTS_REGION = "Weights of each asset under the selected methods"  # the table's name
