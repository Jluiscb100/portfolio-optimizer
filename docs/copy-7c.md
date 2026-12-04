# On-screen wording added in Part 7c

The source is `app/labels.py`; this page copies it for the owner's review, and a test (`tests/test_app_tabs.py`) fails if a line in the tables below is not in that file word for word. "Maximum Sharpe" is the package's name for the method. `{names}`, `{sign}`, `{limit}` and `{count}` are filled in by the app (for example "Risk parity and Inverse volatility" and "×2").

## Comparison tab: the layers beside the chart

| Text | Where it appears |
|---|---|
| Random portfolios | Checkbox above the chart; also the legend entry while it is ticked |
| Shows random mixes of the same assets as dots, so you can see the region the allowed portfolios cover. | Info bubble beside the "Random portfolios" checkbox |
| Each dot is a random mix of the same assets, measured with the same historical averages and covariances as everything else on this chart. It is not a simulation of returns. | Under the chart while "Random portfolios" is ticked (the calculation package's own sentence) |
| Capital market line | Checkbox above the chart; also the legend entry while the line is drawn |
| Draws the straight line from the risk-free rate through Maximum Sharpe: the mixes of cash and that portfolio. | Info bubble beside the "Capital market line" checkbox |
| Beyond Maximum Sharpe the line is dashed: reaching it would mean borrowing at the risk-free rate, which this app does not model, so it is shown only as theory. | Under the chart while the line's dashed stretch is drawn; hidden when there is no dashed stretch to see (for example a frontier of one point) |
| Risk-free rate | Title of the hover box on the small ring where the line starts, at zero volatility |
| Single assets | Checkbox above the chart (merge F, H17); also the legend entry while its dots are drawn |
| Shows each asset on its own as a dot, so you can compare holding one asset with the mixes. | Info bubble beside the "Single assets" checkbox |
| Each grey dot is one asset held on its own. | Under the chart while "Single assets" is ticked and there are two or more assets, when the max weight per asset is 100%. Each dot's hover box has the ticker, the company or fund name when the app has one, and its average return and volatility |
| Each grey dot is one asset held on its own. The max weight per asset keeps the methods from holding a single asset, so some dots can sit beyond the efficient frontier. Move it to 100% and the frontier reaches the asset with the highest average return. | The same note while the max weight per asset is below 100% (the owner's wording, to be confirmed) |
| Efficient frontier (one point) | Legend entry when the frontier is a single point (drawn as a ring) |
| {names} share a point on the chart, marked {sign}. | Under the chart when two or more ticked methods sit on the same point; the sign is also drawn beside that point |
| The efficient frontier's points as a table | Label of the expander under the chart |
| Points of the efficient frontier | Name of the table inside that expander, for screen readers |

## Comparison tab: the chosen volatility

| Text | Where it appears |
|---|---|
| Choose a volatility | Checkbox above the chart; ticking it shows the slider |
| Adds a slider: pick a level of volatility and see which portfolio had the highest average return at that level over the period you chose, with cash and without. | Info bubble beside the "Choose a volatility" checkbox |
| The capital market line stays on here: the mix with cash sits on it. | Under the checkboxes while the slider is shown and Maximum Sharpe has a result (the line's checkbox is then ticked and greyed) |
| Target volatility | Label of the slider |
| How much the portfolio's value swings in a year. The result is worked out when you let go of the slider. | The "?" help of the slider |
| Each marker had the highest average return at this volatility over the period you chose: the mix with cash among all portfolios, the fully invested one among those that hold no cash. | Above the result cards, under the chart, when there are two cards |
| The marker is the portfolio that had the highest average return at this volatility over the period you chose. | Above the single card when it is the mix with cash (the target is below the volatility of Minimum variance) |
| The marker is the fully invested portfolio that had the highest average return at this volatility over the period you chose. | Above the single card when it is the fully invested portfolio (the target is at or above the volatility of Maximum Sharpe, or Maximum Sharpe has no result) |
| Mix with cash | Legend entry, card title and hover title of the filled diamond |
| Fully invested | Legend entry, card title and hover title of the open diamond |
| In cash | Figure label in each result card and in the diamonds' hover boxes |
| None: everything is in cash. | In the "Mix with cash" card under "Largest holdings", with the slider at 0% |
| Below the volatility of Maximum Sharpe, the mix with cash is that portfolio plus cash at the risk-free rate, as the capital market line shows; the max weight per asset applies to the invested part. | Under the result cards whenever Maximum Sharpe has a result |
| At this volatility, holding cash would not have raised the average return, so the only answer is fully invested. | Under the single card when the target is at or above the volatility of Maximum Sharpe |
| No fully invested mix of these assets was this calm, so the only answer holds cash. | Under the single card when the target is below the volatility of Minimum variance |
| No fully invested mix of these assets was this calm, so the only answer holds cash, though too little to show in the figure above. | The same place, when the card prints "In cash 0.0%": the mix holds cash, but less than the figure's one decimal can show (for example the slider's top step on a frontier of one point) |
| Maximum Sharpe has no result here, so there is no mix with cash to show. | Under the single card when Maximum Sharpe has no result |
| Only one level of volatility is possible here, so there is nothing to choose. | In place of the slider when Maximum Sharpe has no result and the frontier is a single point |
| This target could not be worked out | Title of the notice when the calculation for a target fails |
| That volatility is outside what these assets can reach. Pick one inside the slider's range. | Body of that notice for a target outside the range (the slider's limits should prevent it) |

Also shown, in the calculation package's own words (not in `app/labels.py`; the same test checks both quotations against the package):

- Under the chart when "Capital market line" is ticked and there is no line to draw: the reason Maximum Sharpe has no result, the same sentence as under the comparison table (for example the one that says no portfolio within the cap averaged more than the risk-free rate). If Maximum Sharpe is missing without a reason of its own, the line's own sentence is shown: "Maximum Sharpe has no result, so there is no capital market line to draw."
- Body of the notice when a target takes too long: "This took too long for these assets. Try a different target or fewer assets."

## Comparison tab: the chart's text alternative

Read by screen readers; each sentence is added after the chart's existing description while its layer is drawn.

| Text | Where it appears |
|---|---|
| Random portfolios are dots behind the line. | Alt text while "Random portfolios" is ticked |
| The capital market line runs from the risk-free rate through Maximum Sharpe. | Alt text while the line is drawn |
| Grey dots show each asset held on its own. | Alt text while the single assets are drawn |
| Diamond markers show the portfolio for the chosen volatility. | Alt text while a chosen volatility is shown |

## Methodology tab

The tab's body is `docs/methodology.md`; only the tab's own words are listed here.

| Text | Where it appears |
|---|---|
| Methodology | Name of the third tab |
| On this page | Heading of the list of links at the top of the tab |
| Read this page on GitHub | Link under that list |
| Formula | Label of the collapsed block under each method |
| The methodology could not be loaded just now. | In the tab when the document cannot be read |
| This part of the methodology could not be found just now. | Under a method's heading when its section is missing from the document |

## Page address

The selection is kept in the page address, with the open tab, the three chart layers and the chosen volatility, so it can be shared by link. A value in a link that cannot be used falls back to the default, with one notice above the results that names the controls and never repeats the value. `{names}` is filled in from the control names below (for example "the period and the risk-free rate") and `{limit}` with the most assets the app takes (30). Each notice is shown once: it is gone at the visitor's next action.

Assets, typed or in a link, are used only if they look like a ticker symbol: at most 20 plain characters, letters and digits (at least one letter) that may be joined by a single ".", "-" or "=", with "^" allowed in front. Anything else is left out before any lookup and is never repeated on the page: one notice gives the number of entries left out, `{count}`.

An asset that looks like a ticker but cannot be used is treated by who wrote it. Typed by the visitor, it is named with the reason in "A note on the data", as before, and taken out of the asset box on the same run, so the note is shown once, as its tag disappears (owner, 2 Dec, H07); it is never written into the page address or into the app's own links, so a reload, Back or "Learn more" carry only the assets in use and show no notice. An asset Yahoo Finance did not answer for is not taken out: it stays in the box, named in the data notes, and is tried again. In a link, an asset that cannot be used is taken out of the selection and never named, in the asset box or in a note: the link notice gives only the number, and the address is rewritten without it.

When Yahoo Finance gives nothing for the selection as a whole (it did not answer, or every asset is unknown to it: the two look the same), nothing is dropped and the address keeps every asset. Typed assets are named in the data notes as before. A link's assets that cannot be confirmed are not shown or named: the link notice gives their number and says to try again later, and opening the link again once Yahoo answers brings them back (owner's decision of 2 Dec).

| Text | Where it appears |
|---|---|
| A note on this link | Title of the notice when a link holds a value that cannot be used |
| The link's value for {names} could not be used, so the default is shown. | Body of that notice for one value |
| The link's values for {names} could not be used, so the defaults are shown. | Body of that notice for two or more values |
| the period | In `{names}`: an unknown period |
| the start date | In `{names}`: a "from" that is not a date, is outside the date box's limits, or is not before the end date |
| the end date | In `{names}`: the same for "to" |
| the risk-free rate | In `{names}`: a rate that is not a number, is outside the slider, or is between two of its steps |
| the max weight per asset | In `{names}`: a cap that is not a whole percent inside the slider |
| the methods to compare | In `{names}`: an unknown method, or none |
| the covariance estimator | In `{names}`: an unknown estimator |
| the random portfolios | In `{names}`: a "cloud" that is not 1 |
| the capital market line | In `{names}`: a "line" that is not 1 |
| the single assets | In `{names}`: a "single" that is not 1 |
| the target volatility | In `{names}`: a "target" that is not "auto" or a percent on the slider's steps, or is outside the range these assets can reach |
| the open tab | In `{names}`: an unknown tab |
| the scale of the growth chart | In `{names}`: a "scale" that is not "log" |
| 1 asset in this link had no usable prices and was left out. | In the same notice ("A note on this link"), when one asset of a link looks like a ticker but could not be used (unknown to Yahoo Finance, no prices, or any other reason) |
| {count} assets in this link had no usable prices and were left out. | The same for two or more assets |
| Yahoo Finance returned no usable prices for 1 asset in this link, so it is not shown. Check the link or try again later. | In the same notice, when Yahoo Finance gave nothing for the link's selection as a whole and one asset could not be confirmed; the address keeps it |
| Yahoo Finance returned no usable prices for {count} assets in this link, so they are not shown. Check the link or try again later. | The same for two or more assets |
| Too many assets | Title of the notice when more assets are given than the limit, typed or in a link |
| This app compares up to {limit} assets at a time, so only the first {limit} are used. Left out: {left_out}. | Body of that notice when the assets were typed (they are named) |
| This app compares up to {limit} assets at a time, so only the first {limit} are used. 1 asset in this link was left out. | Body of that notice for one asset of a link (a link's assets are only counted, never named) |
| This app compares up to {limit} assets at a time, so only the first {limit} are used. {count} assets in this link were left out. | The same for two or more assets of a link |
| Check the tickers | Title of the notice when entries that do not look like a ticker symbol were left out, typed or in a link |
| 1 entry was left out because it does not look like a ticker symbol such as AAPL or BTC-USD. | Body of that notice for one entry |
| {count} entries were left out because they do not look like ticker symbols such as AAPL or BTC-USD. | Body of that notice for two or more entries |

## Empty state

Added in merge F (H25). With no asset selected, the message "Pick at least one asset" holds a button that brings the example back in one tap, also on a phone with the panel closed.

| Text | Where it appears |
|---|---|
| Use the ready-made example | Button inside the empty state's message |

## Under the answer: "New to this? Start here"

Added in merge F (H10). A closed expander right under the answer sentence, built like "The efficient frontier's points as a table". It says which inputs each method takes from the history; it never ranks the methods and never reads as a backtest. In the list each method's name is bold and follows its color dot, as in the legend and the table.

| Text | Where it appears |
|---|---|
| New to this? Start here | Label of the expander |
| Putting all your money in one stock means its bad days are your bad days. Spreading it across several softens the swings, because they rarely all fall at once. That is called diversification. This page takes a set of stocks and shows five different ways to split the money between them, and how each one would have done over the period you choose. | First paragraph inside it |
| What each method takes from the history | Heading of the list inside it |
| nothing. Every asset gets the same share. | After "Equal weight:" in that list |
| how much each asset moves on its own. | After "Inverse volatility:" |
| how much each asset moves and how they move together, to give each one the same share of the risk. | After "Risk parity:" |
| the same information, to find the calmest mix. | After "Minimum variance:" |
| all of that, plus each asset's average return. | After "Maximum Sharpe:" |
| The more a method takes from the history, the more its result depends on the future looking like the past. | Closing line of that list |
| How to read this page. Each of the five methods follows a different criterion. The answer above describes how two of them behaved over this period: the one built for the most return per unit of risk, and the one built to be the steadiest. The table compares all five side by side. The tabs further down show the detail: the weights, the risk, the data behind them and the methodology. | Last paragraph inside it |

## Inputs and Data tabs

Added in merge F. The Inputs tab no longer draws the correlation heatmap (it is on the Risk tab only); one line under the covariance table opens the Risk tab on it. The Data tab's statistics table gets a column with the company or fund name.

| Text | Where it appears |
|---|---|
| The correlation heatmap is on the Risk tab. | Link under the covariance table in the Inputs tab; it opens the Risk tab on the heatmap |
| Name | Column header after the ticker in the Data tab's statistics table; empty for a ticker the app has no name for (only the ready-made example's ten have one) |

## Footer

The footer is on every page, in every state. Only its opening changed in this part (the owner's wording of 2 Dec for the first disclosure); the rest is as before.

| Text | Where it appears |
|---|---|
| For education only. This is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method. | The first sentences of the footer |
| Made by Luis Cruz, CFA. Source code and tests on GitHub. | The footer's last line (merge F, H22). "Luis Cruz" opens the owner's profile and "GitHub" the public repository, each in a new browser tab |
