"""On-screen metric labels, and one-line definitions of the metrics and methods, in one place.

The Data tab passes `annualization_factor` of the selection's types (365 for a crypto-only
selection, else 252), the rule the inputs apply, to `optimizer.estimators.asset_statistics`,
so its per-asset figures are annualized like the ones the methods use.

The comparison table, the method selector, and the Risk, Data and Methodology tabs take
their words from here, so they cannot drift apart. Method display names come from the package
(`METHODS[i].name`); only their definitions live here. Every entry carries the key of its
Methodology section, for the "Learn more" links.
"""

from dataclasses import dataclass

from optimizer.methods import MaxSharpe
from optimizer.narrative import SHARPE_DECIMALS

# The Methodology tab's address on the ready-made example. Every "Learn more" link and the
# footer's "methodology" link go to this tab at the anchor of their section, in the same browser
# tab, with the visitor's selection added to the address (components/address.py builds them):
# following one reloads the page, which starts a new session, and the address brings the
# selection back. None turns every "Learn more" link off at once and sends the footer to GitHub.
TAB_QUERY = "tab"
METHODOLOGY_URL: str | None = f"?{TAB_QUERY}=methodology"

# The public repository. The owner's pending GitHub rename changes GITHUB_USER, here and nowhere
# else: the footer's "GitHub" link and the methodology document's address both build on it.
GITHUB_USER = "Jluiscb100"
GITHUB_REPO = "portfolio-optimizer"
GITHUB_URL = f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}"
# The document itself on GitHub, linked from the Methodology tab.
METHODOLOGY_GITHUB_URL = f"{GITHUB_URL}/blob/main/docs/methodology.md"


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
        "What it earned above cash for each unit of swings (volatility) it went through; "
        "higher is better.",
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
        "higher",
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
    # Shown in the Risk tab's concentration block only, not in the comparison table.
    "top3_weight": Metric(
        "Top 3 weight",
        "The share of money in the three biggest holdings together.",
        True,
        1,
        None,
        "top-3-weight",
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
TABLE_ROWS = ["expected_return", "volatility", "sharpe", "max_weight", "effective_n", "var", "cvar"]


@dataclass(frozen=True)
class MethodInfo:
    definition: str  # one sentence, read after the method's name and a colon
    section: str


METHOD_INFO = {
    "equal_weight": MethodInfo("the same share in every asset.", "equal-weight"),
    "min_variance": MethodInfo("the mix with the lowest past volatility.", "minimum-variance"),
    "max_sharpe": MethodInfo(
        "the mix that earned the most above cash for each unit of swings (volatility) it "
        "went through.",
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
# Under the comparison table, above the tab bar, for everyone: where the rest of the page is.
MORE_BELOW = "More below: weights, risk, inputs, data, returns and the methodology."
# Under each table with a column for each method, while it scrolls sideways: the phone wording
# (below 641 px, where the app's phone rules start) and the one for wider screens.
SWIPE_HINT = "Swipe the table to see the other methods."
# With the data notes (info) when the last price is of the day the page is opened (T07).
LAST_PRICE_TODAY = "The last price is today's and may not be a closing price yet."
SCROLL_HINT = "Scroll the table sideways to see the other methods."
# The same hint under a table whose columns are not methods (F01, F02 of the fifth review): the
# Data statistics and the Inputs covariance matrix.
SWIPE_HINT_COLUMNS = "Swipe the table to see the other columns."
SCROLL_HINT_COLUMNS = "Scroll the table sideways to see the other columns."


def label(key: str) -> str:
    return METRICS[key].label


def method_line(name: str, key: str) -> str:
    """The one-line definition of a method, for example "Equal weight: the same share..."."""
    return f"{name}: {METHOD_INFO[key].definition}"


# Every section key above, and the footer's, with the heading of docs/methodology.md it opens.
# The Methodology tab gives each heading of the document the anchor `methodology_anchor(heading)`,
# so a key reaches its section through this one table (tests/test_app_methodology.py checks that
# every key names a heading the document has).
METHODOLOGY_SECTIONS = {
    "equal-weight": "Equal weight",
    "minimum-variance": "Minimum variance",
    "maximum-sharpe": "Maximum Sharpe",
    "risk-parity": "Risk parity",
    "inverse-volatility": "Inverse volatility",
    "average-return": "Average return",
    "volatility": "Volatility",
    "sharpe": "Sharpe",
    "effective-n": "Effective N",
    "largest-weight": "Largest weight",
    "var": "1-day VaR (95%)",
    "cvar": "1-day CVaR (95%)",
    "comparison-table": "The metrics",  # the highlight note: how each row's number is built
    "limitations": "Limitations",  # the footer: fees, survivorship, model assumptions
}
FOOTER_SECTION = "limitations"


def methodology_anchor(heading: str) -> str:
    """A heading's anchor: lower case, words joined by hyphens ("1-day VaR (95%)" gives
    "1-day-var-95")."""
    words = "".join(c if c.isalnum() else " " for c in heading.lower()).split()
    return "-".join(words)


# Tabs and charts (Part 7). Every word a chart or a tab puts on screen is here, next to the
# table's, so the two cannot drift apart. Axis titles are the metric labels above
# (`label("volatility")`, `label("expected_return")`); method names come from the package.
TAB_COMPARISON = "Comparison"
TAB_WEIGHTS = "Weights"
TAB_METHODOLOGY = "Methodology"

FRONTIER_NAME = "Efficient frontier"  # the line's entry in the legend and its hover title
# The owner's sentence, shown when there is a line. "Below it" is read at the point's own
# volatility: the line is the most return there was at that volatility. The cap clause is
# left out at a 100% cap, where there is no cap (owner, 5 Dec).
FRONTIER_INTRO = (
    "The line shows, looking back, the highest average return available for each level of "
    "volatility{within}. Points below it earned less for the risk they took."
)


def frontier_intro(cap: float) -> str:
    return FRONTIER_INTRO.format(within=", within the max weight per asset" if cap < 1 else "")


# Shown instead of the sentence above when the frontier has one point.
FRONTIER_SINGLE_POINT = (
    "There is no line here: with these assets and this max weight per asset, the calmest "
    "portfolio is also the one with the highest average return, so the line is a single point."
)
# Under the cap slider when the selection is one asset and the slider is below 100%: the cap
# does not apply then (owner, 2 Dec; components/sidebar.py).
CAP_ONE_ASSET = "With one asset the cap does not apply."
# The owner's sentence (2 Dec), shown instead of both above when the selection is one asset.
FRONTIER_ONE_ASSET = "With one asset there is only one portfolio, so the chart has a single point."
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
# Under the weights table. One scale for the whole table: no fill at 0%, the strongest tint at
# the largest weight shown (owner, 5 Dec).
WEIGHTS_SHADE = "Shade: darker means a larger weight."


WEIGHTS_FIRST_COLUMN = "Asset"  # the first column's header, for screen readers
WEIGHTS_REGION = "Weights of each asset under the selected methods"  # the table's name


# Risk tab, merge B (components/tab_risk.py, charts/risk.py). Three blocks, each with a heading
# and an info control that links to its Methodology section: concentration, risk contribution,
# correlation. VaR and CVaR stay in the comparison table (owner's decision of 2 Dec).
TAB_RISK = "Risk"
RISK_INTRO = (
    "Where each portfolio's risk sits: how much of the money is in a few holdings, which "
    "assets bring the risk, and how the assets moved together."
)
# The blocks' sections, for the "Learn more" link beside each heading.
RISK_SECTIONS = {
    "concentration": "concentration",
    "contribution": "risk-contribution",
    "correlation": "correlation",
}
METHODOLOGY_SECTIONS.update(
    {
        "concentration": "Concentration",
        "top-3-weight": "Top 3 weight",
        "risk-contribution": "Risk contribution",
        "correlation": "Correlation",
    }
)

CONCENTRATION_TITLE = "Concentration"
CONCENTRATION_HELP = (
    "How much of the money sits in a few holdings. Read the three numbers together."
)
CONCENTRATION_ROWS = ["effective_n", "max_weight", "top3_weight"]  # METRICS keys, in order
CONCENTRATION_REGION = "Concentration of the selected methods"  # the table's name

CONTRIBUTION_TITLE = "Risk contribution"
CONTRIBUTION_HELP = (
    "The share of a portfolio's risk that comes from each asset. It can be quite different "
    "from the share of the money."
)
CONTRIBUTION_INTRO = (
    "Each dot is the share of a portfolio's risk that comes from one asset, and each method's "
    "shares add up to 100%. Hover over or tap a row to compare an asset's share of the risk "
    "with its share of the money."
)
# Instead of the intro when no ticked method has a result: the card has no dots, and the
# methods' own reasons follow, as under the comparison table.
CONTRIBUTION_NONE = "No method you ticked has a result here."
CONTRIBUTION_AXIS = "Share of risk"
CONTRIBUTION_HOVER_RISK = "Risk"  # in the hover box, before the share of risk
CONTRIBUTION_HOVER_WEIGHT = "Weight"  # and before the weight
# Under the chart only when a ticked method has an asset with a share below zero.
CONTRIBUTION_HEDGE = (
    "A share below zero is not an error: that asset tended to move against the others, so it "
    "took risk away, like a hedge. The other shares then add up to more than 100%, and all of "
    "them together still make 100%."
)
CONTRIBUTION_ALT = (
    "Chart of the share of risk each asset brings to each selected method: one row per asset, "
    "one dot per method, and a line at zero."
)
CONTRIBUTION_TABLE = "The shares of risk as a table"  # the expander under the chart
CONTRIBUTION_REGION = "Share of risk from each asset under the selected methods"

CORRELATION_TITLE = "Correlation"
CORRELATION_HELP = "How closely two assets moved together, from −1 (opposite) to 1 (as one)."
CORRELATION_HOVER = "Correlation"
CORRELATION_PAIR = "{a} and {b}"  # the hover box's title: the two assets of a cell
CORRELATION_READ = (
    "Violet means the two assets tended to move together, blue that they tended to move in "
    "opposite directions, and white that there was little link either way."
)
# Under the heatmap: which covariance estimator it was computed from (the sidebar's choice).
CORRELATION_SOURCE = {
    "sample": "Computed from the sample covariance, the estimator chosen under More options.",
    "ledoit_wolf": (
        "Computed from the Ledoit-Wolf covariance, the estimator chosen under More options, "
        "which pulls correlations towards zero."
    ),
}
CORRELATION_ALT = (
    "Heatmap of the correlation between every pair of selected assets, from −1 in blue to "
    "1 in violet."
)


# Comparison tab, Part 7c: the chart's layers, the target-volatility slider, the sign for
# methods on one point, and the table of the line's points. One block, so the chart's extra
# wording stays together. The reason for a missing capital market line is the package's
# (`CapitalMarketLine.reason`), shown as it is.
MAX_SHARPE = MaxSharpe.name  # the package's name for the method the line goes through

# The layers' sections of the methodology, for the "Learn more" link of each info control;
# added here to the table of section keys above.
LAYER_SECTIONS = {
    "cloud": "random-portfolios",
    "line": "capital-market-line",
    "single": "single-assets",
    "target": "target-risk",
}
METHODOLOGY_SECTIONS.update(
    {
        "random-portfolios": "The cloud of random portfolios",
        "capital-market-line": "The capital market line",
        "single-assets": "Single assets on the chart",
        "target-risk": "The target-volatility portfolio",
    }
)

FRONTIER_POINT_NAME = "Efficient frontier (one point)"  # the ring's entry in the legend

LAYER_CLOUD = "Random portfolios"  # the checkbox and the legend entry
LAYER_CLOUD_HELP = (
    "Shows random mixes of the same assets as dots, so you can see the region the allowed "
    "portfolios cover."
)
LAYER_LINE = "Capital market line"  # the checkbox and the legend entry
LAYER_LINE_HELP = (
    f"Draws the straight line from the risk-free rate through {MAX_SHARPE}: the mixes of cash "
    "and that portfolio."
)
# Under the chart while the line's dashed stretch is drawn (the owner's wording). The stretch
# is theory (docs/methodology.md); with no stretch to see, the sentence is not shown.
LINE_NOTE = (
    f"Beyond {MAX_SHARPE} the line is dashed: reaching it would mean borrowing at the risk-free "
    "rate, which this app does not model, so it is shown only as theory."
)
# Under the chart while the random portfolios are drawn: what they are, and that they are not
# a simulation of returns. The package's own sentence, word for word (its CLOUD_CAPTION); it is
# written out here because the app's modules do not read the package's wording constants
# (tests/test_note_presentation.py), and tests/test_app_tabs.py fails if the two ever differ.
CLOUD_NOTE = (
    "Each dot is a random mix of the same assets, measured with the same historical averages "
    "and covariances as everything else on this chart. It is not a simulation of returns."
)
RISK_FREE_NAME = "Risk-free rate"  # hover title of the line's start, at zero volatility

# Each asset on its own as a grey dot (merge F, H17). The note under the chart is the owner's
# wording, to be confirmed by him.
LAYER_SINGLE = "Single assets"  # the checkbox and the legend entry
LAYER_SINGLE_HELP = (
    "Shows each asset on its own as a dot, so you can compare holding one asset with the mixes."
)
SINGLE_NOTE = "Each grey dot is one asset held on its own."
# Added while the max weight per asset is below 100%, the only case where a dot can sit beyond
# the line.
SINGLE_NOTE_CAPPED = (
    SINGLE_NOTE + " The max weight per asset keeps the methods from holding a single asset, so "
    "some dots can sit beyond the efficient frontier. Move it to 100% and the frontier reaches "
    "the asset with the highest average return."
)

LAYER_TARGET = "Choose a volatility"  # the checkbox that shows the slider and its markers
LAYER_TARGET_HELP = (
    "Adds a slider: pick a level of volatility and see which portfolio had the highest average "
    "return at that level over the period you chose, with cash and without."
)
# Under the layer checkboxes while the slider needs the line (the mix with cash sits on it).
LINE_STAYS_ON = "The capital market line stays on here: the mix with cash sits on it."
TARGET_SLIDER = "Target volatility"
TARGET_SLIDER_HELP = (
    "How much the portfolio's value swings in a year. The result is worked out when you let go "
    "of the slider."
)
# Above the result cards, by the answers shown (the package's row names), so the sentence is
# true of every marker on the chart: with two, each is the highest of its own kind.
TARGET_INTRO = {
    ("with_cash",): (
        "The marker is the portfolio that had the highest average return at this volatility "
        "over the period you chose."
    ),
    ("fully_invested",): (
        "The marker is the fully invested portfolio that had the highest average return at "
        "this volatility over the period you chose."
    ),
    ("with_cash", "fully_invested"): (
        "Each marker had the highest average return at this volatility over the period you "
        "chose: the mix with cash among all portfolios, the fully invested one among those "
        "that hold no cash."
    ),
}
# The owner's model, in one sentence near the result.
TARGET_MODEL = (
    f"Below the volatility of {MAX_SHARPE}, the mix with cash is that portfolio plus cash at "
    "the risk-free rate, as the capital market line shows; the max weight per asset applies to "
    "the invested part."
)
# The two answers, by the package's row names: the legend entries, the cards and the hovers.
TARGET_NAMES = {"with_cash": "Mix with cash", "fully_invested": "Fully invested"}
TARGET_CASH = "In cash"
TARGET_ALL_CASH = "None: everything is in cash."
# Said when only one of the two answers exists, or when they are the same portfolio.
TARGET_SAME = (
    "At this volatility, holding cash would not have raised the average return, so the only "
    "answer is fully invested."
)
TARGET_BELOW_FRONTIER = (
    "No fully invested mix of these assets was this calm, so the only answer holds cash."
)
# The same, when the cash is so little that the card prints it as zero.
TARGET_BELOW_FRONTIER_BARELY = (
    "No fully invested mix of these assets was this calm, so the only answer holds cash, "
    "though too little to show in the figure above."
)
TARGET_NO_CASH_MIX = f"{MAX_SHARPE} has no result here, so there is no mix with cash to show."
# Instead of the slider when there is nothing to slide between.
TARGET_ONE_LEVEL = "Only one level of volatility is possible here, so there is nothing to choose."
TARGET_ERROR_TITLE = "This target could not be worked out"
TARGET_OUT_OF_RANGE = (
    "That volatility is outside what these assets can reach. Pick one inside the slider's range."
)

# Methods that print the same figures sit on one point of the chart and only the top dot can
# be seen: a small count beside the dot, and a line under the chart that names them.
SHARED_POINT = "{names} share a point on the chart, marked {sign}."


def shared_sign(count: int) -> str:
    return f"×{count}"


def name_list(names: list[str]) -> str:
    """ "A", "A and B", "A, B and C"."""
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} and {names[-1]}"


def shared_point(names: list[str]) -> str:
    return SHARED_POINT.format(names=name_list(names), sign=shared_sign(len(names)))


# The line's points for readers who cannot hover: an expander with a plain table.
POINTS_TABLE = "The efficient frontier's points as a table"
POINTS_REGION = "Points of the efficient frontier"  # the table's name

# What the layers add to the chart's text alternative, in the order they are drawn.
ALT_CLOUD = "Random portfolios are dots behind the line."
ALT_LINE = f"The capital market line runs from the risk-free rate through {MAX_SHARPE}."
ALT_TARGET = "Diamond markers show the portfolio for the chosen volatility."
ALT_SINGLE = "Grey dots show each asset held on its own."


def frontier_alt(cloud: bool, line: bool, target: bool, single: bool = False) -> str:
    extra = [(cloud, ALT_CLOUD), (line, ALT_LINE), (single, ALT_SINGLE), (target, ALT_TARGET)]
    return " ".join([FRONTIER_ALT, *(text for shown, text in extra if shown)])


# The page address (components/address.py) and the asset limit. A link is untrusted text, so a
# notice names the control a value was for and never repeats the value. One sentence for all
# the values a link got wrong, shown once, on the page the link opened.
LINK_NOTICE_TITLE = "A note on this link"
LINK_ONE_DROPPED = "The link's value for {names} could not be used, so the default is shown."
LINK_SEVERAL_DROPPED = "The link's values for {names} could not be used, so the defaults are shown."
# How the sentence names each control, by its parameter in the address.
LINK_CONTROLS = {
    "period": "the period",
    "from": "the start date",
    "to": "the end date",
    "rf": "the risk-free rate",
    "cap": "the max weight per asset",
    "methods": "the methods to compare",
    "cov": "the covariance estimator",
    "cloud": "the random portfolios",
    "line": "the capital market line",
    "single": "the single assets",
    "target": "the target volatility",
    "scale": "the scale of the growth chart",
    "tab": "the open tab",
}


# Assets of a link that the data layer could not use (unknown, no prices, any reason). They
# are taken out of the selection and never named: a link's words are not the visitor's own.
# Shown in the same notice as the sentence above; `link_assets_left_out` fills in the number.
LINK_ONE_ASSET_LEFT_OUT = "1 asset in this link had no usable prices and was left out."
LINK_SEVERAL_ASSETS_LEFT_OUT = "{count} assets in this link had no usable prices and were left out."


def link_assets_left_out(count: int) -> str:
    if count == 1:
        return LINK_ONE_ASSET_LEFT_OUT
    return LINK_SEVERAL_ASSETS_LEFT_OUT.format(count=count)


# Assets of a link while Yahoo Finance gave no answer for the selection as a whole: they may
# be good ones, so they are not dropped and the address keeps them, but they cannot be told
# from a stranger's words either, so they are not shown or named. Same notice, same place;
# `link_assets_unchecked` fills in the number.
LINK_ONE_ASSET_UNCHECKED = (
    "Yahoo Finance returned no usable prices for 1 asset in this link, so it is not shown. "
    "Check the link or try again later."
)
LINK_SEVERAL_ASSETS_UNCHECKED = (
    "Yahoo Finance returned no usable prices for {count} assets in this link, so they are not "
    "shown. Check the link or try again later."
)


def link_assets_unchecked(count: int) -> str:
    if count == 1:
        return LINK_ONE_ASSET_UNCHECKED
    return LINK_SEVERAL_ASSETS_UNCHECKED.format(count=count)


def link_dropped(params: list[str]) -> str:
    controls = [LINK_CONTROLS[param] for param in params]
    template = LINK_ONE_DROPPED if len(controls) == 1 else LINK_SEVERAL_DROPPED
    return template.format(names=name_list(controls))


# More assets than the limit. Typed in the asset box, the notice names the ones left out
# (`assets_limit`). From a link it only counts them (`link_assets_limit`): a link's words past
# the limit are never looked up, so they are someone else's words and are never put on the page.
ASSETS_LIMIT_TITLE = "Too many assets"
ASSETS_LIMIT = (
    "This app compares up to {limit} assets at a time, so only the first {limit} are used. "
    "Left out: {left_out}."
)
LINK_ONE_ASSET_CUT = (
    "This app compares up to {limit} assets at a time, so only the first {limit} are used. "
    "1 asset in this link was left out."
)
LINK_SEVERAL_ASSETS_CUT = (
    "This app compares up to {limit} assets at a time, so only the first {limit} are used. "
    "{count} assets in this link were left out."
)


def assets_limit(limit: int, left_out: list[str]) -> str:
    """left_out: the tickers cut, in the order they were given."""
    return ASSETS_LIMIT.format(limit=limit, left_out=", ".join(left_out))


def link_assets_limit(limit: int, count: int) -> str:
    """count: how many of a link's assets were cut; they are not named."""
    template = LINK_ONE_ASSET_CUT if count == 1 else LINK_SEVERAL_ASSETS_CUT
    return template.format(limit=limit, count=count)


# Entries, typed or in a link, that do not look like a ticker (sidebar.looks_like_ticker). They
# are left out before anything is looked up and are never repeated: the notice gives their
# number only; `assets_refused` fills it in.
ASSETS_REFUSED_TITLE = "Check the tickers"
ASSETS_ONE_REFUSED = (
    "1 entry was left out because it does not look like a ticker symbol such as AAPL or BTC-USD."
)
ASSETS_SEVERAL_REFUSED = (
    "{count} entries were left out because they do not look like ticker symbols such as AAPL "
    "or BTC-USD."
)


def assets_refused(count: int) -> str:
    return ASSETS_ONE_REFUSED if count == 1 else ASSETS_SEVERAL_REFUSED.format(count=count)


# The expander under the answer sentence, closed on load, for someone new (merge F, H10). Three
# parts; the framing is factual: what each method takes from the history, never a ranking and
# never a backtest. Every word is the plan's (docs/PLAN.md, 9.3).
START_TITLE = "New to this? Start here"
START_WHY = (
    "Putting all your money in one stock means its bad days are your bad days. Spreading it "
    "across several softens the swings, because they rarely all fall at once. That is called "
    "diversification. This page takes a set of stocks and shows five different ways to split "
    "the money between them, and how each one would have done over the period you choose."
)
START_TAKES = "What each method takes from the history"
# By method key, in the order of the plan's list; each line is the method's name (the package's),
# a colon and this.
START_TAKES_LINES = {
    "equal_weight": "nothing. Every asset gets the same share.",
    "inverse_volatility": "how much each asset moves on its own.",
    "risk_parity": (
        "how much each asset moves and how they move together, to give each one the same share "
        "of the risk."
    ),
    "min_variance": "the same information, to find the calmest mix.",
    "max_sharpe": "all of that, plus each asset's average return.",
}
START_TAKES_CLOSING = (
    "The more a method takes from the history, the more its result depends on the future "
    "looking like the past."
)
START_HOW = (
    "How to read this page. Each of the five methods follows a different criterion. The "
    "answer above describes how two of them behaved over this period: the one built for the "
    "most return per unit of risk, and the one built to be the steadiest. The table compares "
    "all five side by side. The tabs further down show the detail: the weights, the risk, the "
    "data behind them and the methodology."
)
START_SHARE = "The page address keeps your selection, so you can share it."  # the last line (N19)

# The button inside the empty state (no asset selected) that brings the example back (H25).
EXAMPLE_BUTTON = "Use the ready-made example"
# The two buttons that open and close the control panel on screens narrower than 1024 px (H01).
PANEL_OPEN = "Choose your assets"
PANEL_CLOSE = "See the results"


# The footer's opening (components/page.py): the short form of the first disclosure of
# docs/PLAN.md section 7, in the owner's approved words for its last two ideas.
FOOTER_DISCLAIMER = (
    "For education only. This is not investment advice or a recommendation to buy or sell any "
    "security, and it does not consider your particular situation. Any securities named are "
    "used only to illustrate the method."
)
# The footer's last line (merge F, H22): the first name opens the owner's profile, "GitHub" the
# public repository (GITHUB_URL), both in a new browser tab (components/page.py).
FOOTER_AUTHOR = "Luis Cruz"
FOOTER_CODE = "GitHub"
FOOTER_MADE_BY = f"Made by {FOOTER_AUTHOR}, CFA. Source code and tests on {FOOTER_CODE}."

# Methodology tab, Part 7c (components/tab_methodology.py). Its text is docs/methodology.md, read
# when the tab is drawn; only the tab's own words are here, and the headings it looks up.
METHODOLOGY_FORMULA = "Formula"  # the collapsed block under each method
METHODOLOGY_CONTENTS = "On this page"  # the list of jump links at the top
METHODOLOGY_TOP = "Back to the top"  # the link at the end of each section (N17), to that list
METHODOLOGY_TOP_ANCHOR = "po-methodology-top"  # the list's id; not the anchor of any heading
METHODOLOGY_GITHUB = "Read this page on GitHub"
METHODOLOGY_UNAVAILABLE = "The methodology could not be loaded just now."
METHODOLOGY_SECTION_MISSING = "This part of the methodology could not be found just now."
# The document's heading for the disclosures, and the plan's, which the tab falls back to.
METHODOLOGY_DISCLOSURES = "Disclosures"
PLAN_DISCLOSURES = "7. Disclosures"


# Data tab, merge C (components/tab_data.py). Two blocks, each with a heading and an info control
# that links to its Methodology section: the statistics of each asset, and the daily prices and
# returns. Each column of the statistics table has its own info control in a row of keys above
# the table. Three CSV files, one per table.
TAB_DATA = "Data"
DATA_INTRO = (
    "The numbers behind every tab, for the dates on screen: each asset on its own, then the "
    "daily prices and returns they come from, ready to download."
)
DATA_SECTIONS = {"statistics": "asset-statistics", "series": "returns-and-inputs"}
METHODOLOGY_SECTIONS.update(
    {
        "asset-statistics": "Statistics for each asset",
        "returns-and-inputs": "Returns and inputs",
    }
)

STATS_TITLE = "Statistics for each asset"
STATS_HELP = "Each asset measured on its own over the dates you chose, before any portfolio."
STATS_KEYS = "What the columns mean"  # before the row of info controls above the table
STATS_FIRST_COLUMN = "Asset"
# After the ticker (merge F, H11): the company or fund's name, only for the tickers the data
# layer knows a name for (PriceData.names, the ready-made example's ten); empty for the rest.
STATS_NAME_COLUMN = "Name"
STATS_REGION = "Statistics for each asset on its own"  # the table's name


@dataclass(frozen=True)
class Column:
    label: str  # the column's header and its info control's name
    definition: str  # one sentence
    is_percent: bool
    decimals: int


# The statistics table's columns, by the package's names (optimizer.estimators.asset_statistics),
# in order. The volatility's label says it is the sample one (owner's decision of 2 Dec).
STATS_COLUMNS = {
    "mean": Column("Average return", METRICS["expected_return"].definition, True, 1),
    "std": Column(
        "Volatility (sample)",
        "How much the asset's value swings in a year, always the sample measure, whichever "
        "estimator you chose.",
        True,
        1,
    ),
    "min": Column(
        "Worst day",
        "The asset's lowest return on a single day of the period, not annualized.",
        True,
        2,
    ),
    "max": Column(
        "Best day",
        "The asset's highest return on a single day of the period, not annualized.",
        True,
        2,
    ),
    "cv": Column(
        "Coefficient of variation",
        "Volatility for each unit of average return; n/a when the average return is zero or "
        "negative.",
        False,
        2,
    ),
    "sharpe": Column("Sharpe", METRICS["sharpe"].definition, False, SHARPE_DECIMALS),
}
NOT_AVAILABLE = "n/a"  # a coefficient of variation with a mean of zero or below (owner, 2 Dec)
STATS_NOTE = (
    "Average return and volatility are annualized; the worst and best day are single-day returns."
)
# After the note above: one of these two, by the estimator chosen, so the sample volatility is
# said once (browser review of merge D, L2).
STATS_SAMPLE = "The volatility here is always the sample one."
STATS_LEDOIT_WOLF = (
    "You chose Ledoit-Wolf under More options: the portfolios use it, and the Inputs tab "
    "shows it. The volatility, coefficient of variation and Sharpe columns here keep the "
    "sample figures."
)

SERIES_TITLE = "Daily prices and returns"
SERIES_HELP = (
    "Adjusted closing prices, which include dividends and splits, and the simple return from "
    "one trading day to the next."
)
SERIES_INTRO = (
    "Each return is the change from one trading day's price to the next, so the returns start "
    "one day after the prices."
)
PRICES_TABLE = "Daily prices (adjusted closes)"  # the expanders
RETURNS_TABLE = "Daily returns"
DATE_COLUMN = "Date"

# The downloads: one CSV file per table, named for what it holds and the dates of the prices.
DOWNLOAD_STATS = "Download the statistics (CSV)"
DOWNLOAD_PRICES = "Download the prices (CSV)"
DOWNLOAD_RETURNS = "Download the returns (CSV)"
DOWNLOAD_WEIGHTS = "Download the weights (CSV)"  # in the Weights tab (N18)
FILE_NAMES = {
    "weights": "portfolio-weights-{start}-to-{end}.csv",
    "statistics": "asset-statistics-{start}-to-{end}.csv",
    "prices": "daily-prices-{start}-to-{end}.csv",
    "returns": "daily-returns-{start}-to-{end}.csv",
}
# The statistics file's header, by the package's names; plus the risk-free rate the Sharpe used.
CSV_ASSET = "asset"
CSV_NAME = "name"
CSV_DATE = "date"
CSV_STATS_COLUMNS = {
    "mean": "average_return_annualized",
    "std": "volatility_sample_annualized",
    "min": "worst_day",
    "max": "best_day",
    "cv": "coefficient_of_variation",
    "sharpe": "sharpe",
}
CSV_RISK_FREE = "risk_free_rate"


def file_name(table: str, start, end) -> str:
    """start and end are dates; written as 2026-11-30."""
    return FILE_NAMES[table].format(start=f"{start:%Y-%m-%d}", end=f"{end:%Y-%m-%d}")


# Inputs tab, merge D (components/tab_inputs.py). Three blocks, each with a heading and an info
# control that links to its Methodology section: the average return of each asset (the
# package's expected return, called "Average return" on screen, owner's decision at the Part 6
# gate) and the covariance matrix, which follows the estimator chosen under More options (the
# average returns are the same with either one). The correlation heatmap is on the Risk tab
# only; the Inputs tab has one line that links to it (merge F, H15).
TAB_INPUTS = "Inputs"
INPUTS_INTRO = (
    "The numbers every method starts from: what each asset returned on average, and how much "
    "the assets moved, alone and together."
)
INPUTS_SECTIONS = {
    "average": "returns-and-inputs",
    "covariance": "returns-and-inputs",
}
# The line next to the covariance table, as a link to the Risk tab's heatmap; HEATMAP_ANCHOR is
# the id of that block's heading row there. It differs from the Methodology anchor
# "correlation" on purpose: both tabs are on the page, and an id must be one.
INPUTS_HEATMAP_LINK = "The correlation heatmap is on the Risk tab."
HEATMAP_ANCHOR = "correlation-heatmap"

AVERAGE_TITLE = "Average return of each asset"
AVERAGE_HELP = (
    "The historical average of each asset's daily returns over the period, annualized. It "
    "sets each portfolio's return in the comparison, and Maximum Sharpe and the efficient "
    "frontier use it to choose weights. It describes the past, not a forecast."
)
AVERAGE_COLUMN = "Average return (annualized)"
AVERAGE_REGION = "Average return of each asset"  # the table's name
AVERAGE_NOTE = "The same with either covariance estimator."

COVARIANCE_TITLE = "Covariance matrix (annualized)"
COVARIANCE_HELP = (
    "How much each asset's returns varied (the shaded diagonal) and how each pair varied "
    "together (the other cells). The methods use it to measure risk."
)
COVARIANCE_REGION = "Annualized covariance between every pair of selected assets"
COVARIANCE_DECIMALS = 4
COVARIANCE_READ = (
    "Each cell on the diagonal is an asset's variance, its volatility squared. A cell above "
    "zero means the two assets tended to move the same way."
)
# Under the covariance table: which estimator it is (the sidebar's choice).
COVARIANCE_SOURCE = {
    "sample": "The sample covariance, the estimator chosen under More options.",
    "ledoit_wolf": (
        "The Ledoit-Wolf covariance, the estimator chosen under More options, which pulls the "
        "sample covariance towards a simpler one to reduce noise."
    ),
}


# Returns tab, merge D (components/tab_returns.py, charts/returns.py). Two blocks: the growth of
# 1 USD for each ticked method, and a summary per method with its ending value, its maximum
# drawdown and the recovery time of that deepest fall (owner's decisions of 2 Dec: constant
# weights, labelled "rebalanced daily to the same weights"; the depth as a fall; never "maximum
# drawdown duration"). The ending value is the plain figure; the compound growth per year (CAGR,
# merge H, T13) is its own row under it, the package's `metrics.growth_per_year`.
TAB_RETURNS = "Returns"
RETURNS_INTRO = (
    "What 1 USD in each portfolio would have become over the period you chose, and how deep "
    "its worst fall was."
)
RETURNS_SECTIONS = {
    "growth": "growth-of-1-usd",
    "summary": "returns-over-the-period",
    "ending": "growth-of-1-usd",
    "growth_per_year": "growth-per-year-compound",
    "drawdown": "maximum-drawdown",
    "recovery": "recovery-time-of-the-deepest-fall",
}
METHODOLOGY_SECTIONS.update(
    {
        "returns-over-the-period": "Returns over the period",
        "growth-of-1-usd": "Growth of 1 USD",
        "growth-per-year-compound": "Growth per year (compound)",
        "maximum-drawdown": "Maximum drawdown",
        "recovery-time-of-the-deepest-fall": "Recovery time of the deepest fall",
    }
)

GROWTH_TITLE = "Growth of 1 USD"
GROWTH_HELP = (
    "What 1 USD put into each portfolio on the first day would have been worth on each later day."
)
GROWTH_INTRO = (
    "In-sample: each portfolio is measured on the same prices its weights came from. It is "
    "brought back to those weights every day, not bought once and left alone. Hover over or "
    "tap the chart to read a date."
)
GROWTH_AXIS = "Value of 1 USD"
GROWTH_NONE = "No method you ticked has a result here."
GROWTH_ALT = (
    "Line chart of what 1 USD would have been worth on each day of the period in each selected "
    "portfolio, rebalanced daily to the same weights, with a dotted line at 1 USD."
)
# The chart's one control, above it beside its info control; off by default. In the page
# address as scale=log (components/address.py).
GROWTH_LOG = "Log scale"
GROWTH_LOG_HELP = (
    "On a log scale each step up the axis is the same percentage change, so a move from 1 to "
    "2 USD looks as tall as one from 5 to 10 USD. It helps when one line ends far above the "
    "others."
)
GROWTH_ALT_LOG = "The value axis is on a log scale."

SUMMARY_TITLE = "Over the whole period"
SUMMARY_HELP = (
    "For each portfolio: what 1 USD became, its deepest fall from a peak, and how long that "
    "fall took to recover."
)
SUMMARY_REGION = "Ending value, maximum drawdown and recovery time of the selected methods"


@dataclass(frozen=True)
class SummaryRow:
    label: str
    definition: str  # one sentence


SUMMARY_ROWS = {
    "ending": SummaryRow(
        "Ending value of 1 USD",
        "What 1 USD invested on the first day was worth on the last day, rebalanced daily to "
        "the same weights.",
    ),
    "growth_per_year": SummaryRow(
        "Growth per year (compound)",
        "How fast the money actually grew each year, known as the compound annual growth rate "
        "(CAGR). It is not the same as the average return: large swings pull it lower, even "
        "below zero, and small ones can leave it slightly higher.",
    ),
    "drawdown": SummaryRow(
        "Maximum drawdown",
        "The deepest fall from a peak to a later low, shown as a fall.",
    ),
    "recovery": SummaryRow(
        "Recovery time of the deepest fall",  # its unit goes on a line under it (RECOVERY_UNITS)
        "From the peak before the deepest fall to the first day back at that peak.",
    ),
}
NOT_YET_RECOVERED = "Not yet recovered"
NO_FALL = "No fall"
# The recovery time's unit: trading days, or days with a price when every asset is crypto
# (the app's crypto-only rule, the one that annualizes over 365 days). It is stated once, on a
# small line under the row's name, and the cells hold the bare count, so the method names stay
# on one line on a desktop, as in the comparison table (browser review of merge D, L1).
RECOVERY_UNITS = {
    "trading": "in trading days",
    "crypto": "in days with a price",
}
# Under the table: the unit in words, and what the recovery time is not.
RECOVERY_NOTE = {
    "trading": (
        "Recovery time counts trading days, the dates with a price. It is the time the deepest "
        "fall took to recover, not the longest time spent below a peak."
    ),
    "crypto": (
        "Every asset here is crypto, which has a price every day, so recovery time counts days "
        "with a price. It is the time the deepest fall took to recover, not the longest time "
        "spent below a peak."
    ),
}


def usd(value: float) -> str:
    """A value of 1 USD invested, as "1.85 USD"."""
    return f"{number(value, 2)} USD"
