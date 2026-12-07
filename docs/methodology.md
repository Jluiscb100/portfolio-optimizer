# Methodology

Last reviewed on 7 Dec 2026.

This page explains how every number in the app is built. It starts with the five methods, one section each, and then covers the data, each metric, the charts, the limits and the disclosures. Each part begins in plain words; the formulas come after, for readers who want them.

You pick a set of assets and a period. The app gets their daily prices from Yahoo Finance (the ready-made example opens on a saved copy of them, see Data), measures how each asset behaved over that period (its average return, how much it moved, and how the assets moved together) and builds five portfolios from those measurements, each with a different rule. It does not forecast, it does not simulate possible futures, and it does not tell you what to buy. Everything on the screen describes the period you chose.

Every portfolio follows the same three rules: no short selling (every weight is zero or more), fully invested (the weights add up to 100%), and no asset above the maximum weight you set (the cap).

**What each method takes from the history.** Equal weight takes nothing: every asset gets the same share. Inverse volatility takes only each asset's own volatility (with Ledoit-Wolf, each volatility is pulled slightly towards the average of all the assets). Risk parity takes the covariance matrix, that is, how much each asset moves and how the assets move together, and uses it to give each asset the same share of the risk. Minimum variance takes the same covariance matrix and uses it to find the mix with the lowest volatility. Maximum Sharpe takes the covariance matrix and each asset's average return; it also uses the risk-free rate, which is a setting, not part of the history. The volatilities and the covariance matrix come from the estimator you choose (see Returns and inputs). The more a method takes from the history, the more its result depends on the future looking like the past.

## Equal weight

Equal weight puts the same share in every asset.

**The idea.** If you have no reliable view on which asset is better or riskier, treating them all alike is the honest starting point. It needs no estimates at all, which is why it is the baseline the other four methods are compared with.

**When it works well, and its main weakness.** It works well when the inputs are too noisy to trust, because it cannot be fooled by them. Its weakness is that it ignores risk entirely: a very volatile asset gets as much as a calm one.

### Equal weight: formula

With $N$ assets, the weight of each asset $i$ is

$$w_i = \frac{1}{N}$$

## Minimum variance

Minimum variance looks for the mix with the smallest swings.

**The idea.** Assets that do not move together partly cancel each other out. This method uses how much each asset moves and how the assets move together to find the calmest combination the rules allow. It does not look at average returns at all.

**When it works well, and its main weakness.** It works well when a steady ride matters most, and it avoids the least reliable input, the average returns. Its weakness is concentration: it often puts most of the money in a few calm assets and may leave others at zero.

### Minimum variance: formula

With $w$ the weights, $\Sigma$ the covariance matrix and $w_{\max}$ the cap:

$$\min_{w} \quad w^\top \Sigma w \quad \text{subject to} \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

## Maximum Sharpe

Maximum Sharpe looks for the mix with the most return for the risk it takes.

**The idea.** Any return above what cash earns has to be paid for with risk. This method measures that price as average return above the risk-free rate divided by volatility, and picks the mix where it is best.

**When it works well, and its main weakness.** It gives the best trade-off between return and risk over the period you chose. Its weakness is that it leans hardest on historical average returns, the least reliable input, so a small change in the period can move its weights a lot. If no portfolio within the cap has an average return above the risk-free rate, this method has no answer and the app says so.

### Maximum Sharpe: formula

With $\mu$ the average returns and $r_f$ the risk-free rate:

$$\max_{w} \quad \frac{w^\top \mu - r_f}{\sqrt{w^\top \Sigma w}} \quad \text{subject to} \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

## Risk parity

Risk parity sets the weights so that each asset adds the same amount of risk.

**The idea.** Splitting money equally is not the same as splitting risk equally: one volatile asset can account for most of a portfolio's swings. Risk parity gives calm assets more weight and volatile ones less, taking into account how they move together, until every asset contributes the same share of the total risk. It does not use average returns.

**When it works well, and its main weakness.** It works well for spreading risk rather than money, and it tends to stay diversified. Its weakness is that it accepts whatever return comes with that spread, and it treats all risk as equally worth taking.

When the cap gets in the way: capped assets stay at the cap, and the free assets share risk equally among themselves. The app then reports how far the contributions are from equal.

### Risk parity: formula

The contribution of asset $i$ to the portfolio's variance is $w_i (\Sigma w)_i$. The code solves

$$\min_{w} \quad \tfrac{1}{2} w^\top \Sigma w - \lambda \sum_i \ln w_i \quad \text{subject to} \quad 0 < w_i \le w_{\max}$$

with $\lambda$ chosen so that $\sum_i w_i = 1$. At the solution $w_i (\Sigma w)_i = \lambda$ for every asset under the cap, and less for an asset held at the cap. Without a binding cap the solution exists and is unique. With a binding cap, uniqueness is established when no covariance is negative.

## Inverse volatility

Inverse volatility gives calmer assets a bigger share and bumpier assets a smaller one.

**The idea.** It is a simpler cousin of risk parity. Each asset's weight depends only on its own volatility: half the volatility, twice the weight. How the assets move together is not used.

**When it works well, and its main weakness.** It is simple and transparent, and it needs only each asset's own volatility. Its weakness is that it ignores correlations, so two assets that move as one are treated as if they diversified each other.

### Inverse volatility: formula

With $\sigma_i$ the volatility of asset $i$:

$$w_i = \frac{1/\sigma_i}{\sum_j 1/\sigma_j}$$

Then any $w_i > w_{\max}$ is set to $w_{\max}$ and the remainder is shared among the other assets, still in proportion to $1/\sigma_i$, repeating until no weight is above the cap.

## The cap and the 1/N rule

The cap is the largest weight any single asset may have. With $N$ assets each at the cap, the weights add up to $N \times w_{\max}$ at most, so a cap below $1/N$ can never reach 100%:

$$w_{\max} \ge \frac{1}{N}$$

When the cap is below $1/N$ the app shows a warning and no portfolio is computed until the cap is raised. At exactly $1/N$ there is only one possible portfolio, equal weight, and every method that has an answer returns it.

The slider starts at 100%, which means no cap: a method may put everything in one asset. Lowering it limits how much any single asset can hold.

## Data

Prices are daily adjusted closing prices from Yahoo Finance, read through the open-source `yfinance` library. "Adjusted" means dividends and stock splits are already included, so a price series reflects what a holder actually earned. The library is unofficial and the data may contain errors or delays.

**Which assets are accepted.** This version accepts stocks, ETFs and cryptocurrencies quoted in US dollars. Indices, futures, currency pairs and mutual funds are not supported, and an asset quoted in another currency is removed with a note saying so, because mixing currencies without converting them would give wrong returns and wrong covariances. If Yahoo Finance cannot confirm what an asset is or which currency it is quoted in, the asset is kept and a warning is shown.

**How the data is cleaned.** The same rules apply every time:

1. **Full history.** An asset whose first price is more than 7 days after the start of your period does not cover the period and is left out of that period (it can come back with another period). The 7 days allow for weekends and holidays.
2. **The trading days.** The dates used are the trading days of the stocks and ETFs in your selection: the dates on which more than half of them have a price. Dates outside those trading days are left out. When every asset is a cryptocurrency, every calendar day is used. An asset whose type Yahoo Finance cannot confirm is counted with the stocks.
3. **Missing data.** An asset with no price on more than 5% of those trading days is left out of that period (it can come back with another period). When exactly two assets set the trading days (two stocks or ETFs, or two cryptocurrencies on their own) there is no majority, so each is checked against the other's trading days: one with many missing prices is left out instead of costing the other its dates, and the one that remains keeps all of its own.
4. **Nothing is filled in.** If a remaining asset has no price on one of those days, that date is removed for every asset. No price is ever estimated, carried forward or interpolated.

After these steps all assets share exactly the same dates. Whenever an asset or a date is removed, the app tells you which one and why, in notes such as "X is left out of this period: no full history (first price on 27 Dec 2019, the period starts on 2 Dec 2016)" or "X is left out of this period: no price on 13.0% of the trading days (limit 5%)" for an asset, or "N dates left out: half or more of your stocks and ETFs had no price on them" for dates.

**Unusually large one-day moves.** This is a note, not a cleaning rule. When an asset moves +100% or more, or -50% or less, in a single day on the cleaned prices, the app says so in a note and removes nothing, because one such day weighs heavily on that asset's average return and volatility and on every portfolio that holds it.

**Cryptocurrencies next to stocks.** A cryptocurrency trades every day, stocks and ETFs do not. In a mixed selection the cryptocurrency is measured on the stock trading days, and what it did over a weekend or a holiday is included in the next trading day's return, so its first return after a weekend spans three days or more. No asset is removed because others trade on more days; a real gap in an asset's prices still follows the missing-data rules above. The app shows a note when this applies: "Crypto is measured on stock trading days; weekend moves are included in the next trading day's return." One more difference remains: Yahoo Finance's daily closing price for a cryptocurrency is taken at the end of the day in UTC, while a stock closes at about 4 pm New York time, so the two prices of one date are a few hours apart.

**The ready-made example and the saved prices.** The example the app opens with uses a saved copy of its prices, by design: nothing is downloaded for the first view, and its period ends on the last date in the saved file. The button "Use the latest prices" fetches fresh ones from Yahoo Finance. Any other selection, and the example on dates of your own, is downloaded from Yahoo Finance when you choose it. The saved copy is also the fallback: if Yahoo Finance does not answer, the app uses it and says so on screen. It only covers the example's assets. It ends on the last trading day of a month and is refreshed early in the following month.

**The risk-free rate.** The slider starts at a saved yield of the 3-month (13-week) US Treasury bill, shown with its date, whatever you select. It is not downloaded when you open the app. The saved value is the yield on the last trading day of a month, the same day the example's saved copy ends, and it is refreshed early in the following month. You can change the rate with the slider.

### Known limitations of the data

- The app follows Yahoo Finance's own label for what an asset is. It accepts anything Yahoo reports as an equity, an ETF or a cryptocurrency quoted in US dollars, so some things that are not ordinary stocks come through as equities, for example closed-end funds and business development companies, and are accepted in this version.
- How Yahoo labels warrants, units and exchange-traded notes has not been checked against live examples, so the app's behaviour for those is not confirmed.
- When Yahoo Finance's lookup of an asset's type fails, the app treats the asset as a stock or ETF for the trading days and shows a "Could not confirm ..." note; it does not guess the type from the ticker.
- Only companies and funds that exist today can be downloaded. See survivorship bias under Limitations.

## Period and minimum history

The period is the one you choose; the dates actually used are the first and last dates left after cleaning. Estimates from very little data are mostly noise, so the app asks for a minimum:

- at least 60 daily returns (about three months), and
- at least 2 daily returns per asset.

With less than that the app does not compute and asks for a longer period. An asset whose price does not move at all over the period (annualized volatility below 0.001%) cannot be used either, because several formulas divide by volatility.

When the period is under one year, measured from the first to the last daily return (fewer than 350 days), the app shows a note: "Short period: results are less reliable."

## Returns and inputs

**Daily simple returns.** The app works with daily simple returns: today's price divided by yesterday's, minus one. The first date of the period has no return, because it has no previous price.

$$r_{i,t} = \frac{P_{i,t}}{P_{i,t-1}} - 1$$

**Why simple returns and not logarithmic ones.** A portfolio's return on a given day is exactly the weighted sum of the simple returns of its assets:

$$r_{p,t} = \sum_{i=1}^{N} w_i r_{i,t}$$

That is not true of logarithmic returns, which add up neatly over time but not across assets. Since everything here is about combining assets into a portfolio, simple returns are the consistent choice: the portfolio's average return and volatility follow from the assets' numbers with no approximation.

**Average return of each asset.** The historical average of its daily returns over the period, annualized by multiplying by the number of periods in a year, $A$ (252 or 365, as explained below). With $T$ daily returns:

$$\mu_i = A \times \frac{1}{T} \sum_{t=1}^{T} r_{i,t}$$

The optimization uses this average as the asset's expected return. It is a description of the past, not a forecast, and it is the least reliable of the inputs: a few unusual months can move it a lot.

**Covariance.** How much each asset moves, and how the assets move together. The default is the sample covariance of the daily returns, with divisor $T - 1$, annualized by multiplying by the same $A$:

$$\Sigma_{ij} = A \times \frac{1}{T-1} \sum_{t=1}^{T} \left(r_{i,t} - \bar{r}_i\right)\left(r_{j,t} - \bar{r}_j\right)$$

An asset's volatility is $\sigma_i = \sqrt{\Sigma_{ii}}$.

**The Ledoit-Wolf option.** Under "More options" you can switch the covariance to the Ledoit-Wolf estimator. It blends the sample covariance with a much simpler one (every asset with the same variance and no co-movement), in a proportion chosen from the data. The result is less sensitive to noise, which helps most when there are many assets and a short period. The app uses scikit-learn's implementation, which computes the covariance with divisor $T$ rather than $T - 1$; it is annualized with $A$ in the same way.

**Annualizing: 252 or 365 periods a year.** Averages and covariances are annualized with 252 periods a year, the usual count of trading days, except when every selected asset is a cryptocurrency, which trades every day: then 365 is used. Volatilities are therefore multiplied by $\sqrt{252}$ or $\sqrt{365}$. A selection that mixes cryptocurrencies with stocks or ETFs is measured on stock trading days (see Data), so 252 applies to every asset in it; so does a selection with an asset whose type Yahoo Finance cannot confirm. The average return is annualized by simple multiplication, without compounding. One-day figures (VaR, CVaR, an asset's worst and best day) are not annualized.

The Inputs tab shows these inputs: the average return of each asset (the same with either estimator) and the annualized covariance matrix. The covariance matrix follows the estimator chosen under "More options" (sample or Ledoit-Wolf), so it holds the numbers the methods use. The correlation heatmap, built from the same covariance matrix, is on the Risk tab.

Every method, every metric and every chart uses these same inputs.

## The metrics

Each number in the comparison table is computed from a portfolio's weights $w$ and the inputs above.

### Average return

The portfolio's historical average return, annualized: the weighted sum of its assets' average returns. It describes the period you chose and is not a forecast.

$$\mu_p = w^\top \mu$$

### Volatility

How much the portfolio's value swings in a year. Lower is calmer. It depends on each asset's own volatility and on how the assets move together.

$$\sigma_p = \sqrt{w^\top \Sigma w}$$

### Sharpe

The return above the risk-free rate for each unit of volatility. Higher means more return for the risk taken.

$$S_p = \frac{\mu_p - r_f}{\sigma_p}$$

### Concentration

How much of the money sits in a few holdings. Three numbers describe it, each explained below: Effective N (how many equal-sized holdings the mix is worth), Largest weight (the biggest single holding) and Top 3 weight (the three biggest together). The Risk tab shows them side by side for every method you ticked. A portfolio can look spread out on one of them and not on another, so they are best read together: a high Effective N with a small top 3 means the money is truly spread, while a low Effective N means a few holdings carry most of it.

### Effective N

How many equal-sized holdings the mix is worth. $N$ assets held in equal shares give exactly $N$; if one asset holds almost everything the number falls towards 1.

$$N_{\text{eff}} = \frac{1}{\sum_i w_i^2}$$

### Largest weight

The share of money in the biggest single holding, $\max_i w_i$.

### Top 3 weight

The three biggest holdings together, as a share of the portfolio: the sum of the three largest weights. Equal weight over $N$ assets gives $3/N$; a value close to 100% means almost everything sits in three holdings.

$$\text{Top 3} = \sum_{k=1}^{3} w_{(k)}$$

where $w_{(1)} \ge w_{(2)} \ge w_{(3)}$ are the three largest weights. With fewer than three assets it is the sum of all of them.

### 1-day VaR (95%)

On 1 day in 20, the loss was at least this much. It comes from the portfolio's actual daily returns over the period (the weighted sum of its assets' simple returns each day, with the weights held constant): it is the loss at the 5% point of those returns, sorted from worst to best. With $q_{0.05}$ that 5% quantile:

$$\text{VaR}_{0.95} = -q_{0.05}$$

### 1-day CVaR (95%)

The average loss on those worst days, the worst 1 in 20 of the period.

$$\text{CVaR}_{0.95} = -\big(\text{average of } r_{p,t} \text{ over the days with } r_{p,t} \le q_{0.05}\big)$$

Both VaR and CVaR are losses shown as positive numbers, over one day. This is the historical method: no distribution is assumed, the days of the period are simply counted. They say what happened in this period, not what the worst case could be.

### Risk contribution

The share of the portfolio's risk that comes from each asset. It is not the same as the share of the money: an asset with 10% of the money can bring 25% of the risk if it is volatile and moves with the rest. The shares add up to 100%.

A share can be negative. Imagine one asset that tends to go up when the others go down. Holding it makes the portfolio's swings smaller, so it takes risk away instead of adding it, and its share is below zero. Because all the shares must still add up to 100%, the other assets then have to carry more than the whole: one of them, or all of them together, can show a share above 100%, with the negative share of the hedging asset bringing the total back to 100%. Neither is an error. It is what a hedge looks like in the numbers, and it is more likely when the assets differ a lot in how they move together.

The code measures it with variance, because variance adds up neatly across assets: the portfolio's variance is the sum over the assets of $w_i (\Sigma w)_i$, so each term, divided by the total, is that asset's share. With $w$ the weights and $\Sigma$ the covariance matrix:

$$RC_i = \frac{w_i (\Sigma w)_i}{w^\top \Sigma w}, \qquad \sum_i RC_i = 1$$

This is the same quantity that risk parity equalizes (see Risk parity: formula). Measured as shares of volatility instead, each asset's share is exactly the same number. What does not add up is each asset's own weighted volatility, because the portfolio's volatility is lower than the sum of those figures unless the assets held move perfectly together.

### Correlation

How closely two assets move together, from $-1$ (opposite) to $1$ (as one).

$$\rho_{ij} = \frac{\Sigma_{ij}}{\sigma_i \sigma_j}$$

The heatmap, on the Risk tab, is computed from the covariance estimator you chose (sample or Ledoit-Wolf, see Returns and inputs), so it is the same one the methods use. With Ledoit-Wolf the correlations are pulled towards zero, so they look less extreme than with the sample covariance, above all when there are many assets and a short period.

### Statistics for each asset

The Data tab shows each asset on its own, for the dates you chose: its average return and volatility, its worst and best single day, the coefficient of variation and its own Sharpe ratio. It also shows the daily prices (adjusted closes) and the daily returns, and lets you download them, together with these statistics, as CSV files.

The average return and the volatility are annualized with the same number of periods per year $A$ as everywhere else in the app. With $r_t$ the daily return of one asset over $T$ days and $\bar r$ their mean:

$$\mu = A \,\bar r \qquad \sigma = \sqrt{A}\,\sqrt{\frac{1}{T-1}\sum_{t=1}^{T}(r_t - \bar r)^2}$$

The volatility here is always the sample one (divisor $T - 1$), even when you choose Ledoit-Wolf for the methods, because this tab describes the data as it is, before any estimator is applied. The screen labels it as the sample volatility, so it can differ slightly from the volatility the methods use. The Inputs tab is the place that follows the estimator you chose.

The worst and best day are the lowest and highest single-day simple returns in the period. They are not annualized.

The coefficient of variation is the volatility divided by the average return, how much an asset moved for each unit of return it delivered. It uses these same sample figures, not the chosen estimator. When the average return is zero or negative the ratio means nothing, so the screen shows "n/a" instead.

$$\mathrm{CV} = \frac{\sigma}{\mu} \quad (\mu > 0) \qquad \mathrm{Sharpe} = \frac{\mu - r_f}{\sigma}$$

Each asset's Sharpe ratio uses the same risk-free rate $r_f$ as the portfolios, so the two can be compared directly.

## Returns over the period

The Returns tab shows what each method would have done over the period you chose: how 1 USD would have grown, how deep its worst fall was and how long that fall took to recover. All of it is in-sample: the weights come from the same prices they are then tested on, so it describes the past and says nothing certain about the future.

### Growth of 1 USD

What 1 USD invested on the first date of the period would be worth on each later date. The portfolio keeps the same weights every day: it is rebalanced daily back to them, not bought once and left alone (buy-and-hold). With $r_{p,t}$ the portfolio's daily return (see Returns and inputs), the value starts at 1 on the first price date and then grows by each day's return:

$$W_0 = 1, \qquad W_t = W_{t-1}\,(1 + r_{p,t})$$

The summary is the ending value, the last $W_t$, in USD.

### Growth per year (compound)

How fast the money actually grew each year, known as the compound annual growth rate (CAGR): the constant yearly rate that turns 1 USD into the ending value over the same period. With $W_T$ the ending value after $T$ daily returns and $P$ the periods per year used for the average return (252, or 365 when every asset is a cryptocurrency):

$$\text{CAGR} = W_T^{\,P/T} - 1$$

So a year is counted as $P$ daily returns, as in the average return, not as calendar days. The two figures are built differently. The average return is the average daily return times $P$, without compounding. This one compounds what actually happened day after day. Swings pull it down, so it can be lower than the average return, and even negative when the average return is positive. With small swings it can also come out slightly higher, because a year of compounding adds a little to the plain average.

Average return and growth are not the same number. If a portfolio gains 50% one year and loses 50% the next, its average return is 0%, but 1 USD became 1.50 USD and then 0.75 USD. The larger the swings, the wider that gap. That is why a portfolio can show a positive average return and still end the period with less money than it started with.

The chart can switch to a log scale. On that scale, equal distances mean equal percentage changes, so a doubling from 1 to 2 USD looks the same as one from 5 to 10 USD. It helps when one method ends far above the others. The values themselves do not change, only how the axis spaces them.

### Maximum drawdown

The deepest fall from a peak: how far the value dropped from its highest earlier point to its lowest point after it, before it climbed back. On each date the fall is measured against the highest value reached up to that date, and the maximum drawdown is the largest of those falls:

$$D_t = 1 - \frac{W_t}{\max_{s \le t} W_s}, \qquad \text{maximum drawdown} = \max_t D_t$$

It is shown as a fall, for example "-25.0%". When the value never falls below an earlier value there is no drawdown and it reads 0.0%.

### Recovery time of the deepest fall

How long the deepest fall took to recover: the time from its peak (the last date at the highest value before the fall) to the first date on which the value is back at or above that peak. It is counted in trading days, that is, in dates with a price; when every asset is a cryptocurrency it is counted in days with a price. If the period ends before the value gets back to the peak, it reads "not yet recovered".

This is the recovery time of the deepest fall only. It is not the longest time the portfolio spent below a peak, which is a different figure and can belong to a shallower fall, so it is not called the maximum drawdown duration.

## The efficient frontier

The efficient frontier is the line of best possible trade-offs: for each level of average return, the portfolio with the lowest volatility that the rules allow. No portfolio can sit above and to the left of it.

It runs from the minimum-variance portfolio up to the portfolio with the highest average return the cap allows (the best assets filled to the cap). Each point of the line is the solution of

$$\min_{w} \quad w^\top \Sigma w \quad \text{subject to} \quad w^\top \mu = \mu^{\ast}, \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

for one level of average return $\mu^{\ast}$, and the points are joined with straight segments. The app starts with 11 levels equally spaced in average return and then adds a point in the middle of every segment, again and again where the line bends, until no straight segment is further from the true curve than 0.5% of the line's width in volatility. The number of points therefore changes from one selection to the next: usually between 20 and 70, and a single point when only one portfolio is possible. If the solver cannot find one of the points, it is left out and the calculation reports that this part of the line could not be checked. When maximum Sharpe has an answer, that portfolio is itself one of the points, so its marker sits exactly on the line.

The frontier uses the same cap as the methods, so a tighter cap gives a shorter, lower line. The methods are marked on the same chart with the same numbers as in the comparison table.

## The cloud of random portfolios

The dots behind the frontier are random portfolios of the same assets. Each dot is one random set of weights, placed at the average return and volatility that mix would have had, using the same $\mu$ and $\Sigma$ as everything else.

**This is not a simulation of returns.** Nothing about the future is drawn, and no alternative histories are generated. Only the weights are random. The cloud shows the region that the allowed portfolios cover, which makes the frontier easy to read as its upper-left edge. It does not show how likely any outcome is, and the places where dots are dense reflect how the weights were drawn, not anything about the assets.

How the weights are drawn: for each portfolio, one uniform random number per asset is raised to a power between 1 and 32 that changes from one portfolio to the next, and the results are scaled to add up to 100%. A power of 1 gives mixes with a bit of everything; a large power puts almost everything in one or two assets, which is what lets the cloud reach the corners. Any weight above the cap is then set to the cap and the remainder is shared among the other assets, so every dot respects the same rules as the methods. The app draws 5,000 portfolios with a fixed random seed, so the picture does not change from one run to the next.

## The capital market line

If you can also hold cash that earns the risk-free rate, the best trade-offs lie on a straight line: it starts at the risk-free rate with zero volatility and passes through the maximum-Sharpe portfolio.

$$\mu = r_f + S_{\max} \times \sigma$$

where $S_{\max}$ is the maximum Sharpe ratio, which is the slope of the line. Every point between the risk-free rate and the maximum-Sharpe portfolio is a mix of cash and that one portfolio. Beyond the maximum-Sharpe portfolio the line would require borrowing at the risk-free rate, which this app does not offer; that stretch is shown only as theory.

When maximum Sharpe has no answer, because nothing within the cap beats the risk-free rate, there is no line to draw and the app says so.

## Single assets on the chart

Each grey dot is one asset held on its own: all the money in that asset. It sits at the asset's own average return, $\mu_i$, and its own volatility, $\sigma_i = \sqrt{\Sigma_{ii}}$, taken from the same $\mu$ and $\Sigma$ as everything else on the chart, so it follows the covariance estimator you chose.

Holding one asset is a portfolio like any other, but it is outside the rules whenever the max weight per asset is below 100%. That is why a dot can sit where the efficient frontier does not reach, beyond its end or even to its left: the methods and the line are not allowed to hold all the money in one asset. With the max weight at 100% the line ends at the asset with the highest average return, and no dot sits above and to the left of the line. With one asset there is nothing to compare, so no dot is added.

The tickers are written beside the dots when there are at most 12 assets and the labels do not cover each other; otherwise, and on a phone, pointing at a dot shows its ticker.

## The target-volatility portfolio

The slider in the Comparison tab lets you choose a volatility and shows the portfolio that had the highest average return at that volatility over the period you chose, long-only and without borrowing. Two answers are shown when both exist and their figures differ; when they print the same, as from the maximum-Sharpe volatility upwards, only the fully invested one is shown.

**With cash.** Call the volatility of the maximum-Sharpe portfolio $\sigma_T$ and your target $\sigma^{\ast}$.

- Below $\sigma_T$: hold a share $y = \sigma^{\ast} / \sigma_T$ in the maximum-Sharpe portfolio and $1 - y$ in cash. This is the point of the capital market line at your target, with average return $r_f + S_{\max} \times \sigma^{\ast}$.
- At $\sigma_T$: the maximum-Sharpe portfolio itself, with no cash.
- Above $\sigma_T$: going further along the line would need borrowing, so the answer is the fully invested portfolio described next, with no cash.

**Fully invested.** The point of the efficient frontier with that volatility, which is the highest average return any fully invested portfolio can have without being more volatile than the target:

$$\max_{w} \quad w^\top \mu \quad \text{subject to} \quad \sqrt{w^\top \Sigma w} \le \sigma^{\ast}, \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

The code finds it by searching along the frontier for the average return whose lowest-volatility portfolio has exactly the target volatility. This portfolio exists only from the minimum-variance volatility upwards, since no fully invested mix of these assets is steadier than that.

Below $\sigma_T$ the mix with cash has the higher average return of the two; from $\sigma_T$ upwards they are the same portfolio. The cap applies to the invested portion only (each asset's weight within the portfolio of assets, not its share of the total once cash is included), and below the maximum-Sharpe volatility the target-volatility portfolio is the maximum-Sharpe portfolio plus cash, as the capital market line shows.

The slider moves in steps of 0.1 percentage point. It goes from zero (everything in cash) to the last step at or below the volatility of the highest-return portfolio, the right end of the frontier. When maximum Sharpe has no answer there is no mix with cash to show, so the slider covers the fully invested portfolios only and starts at the first step at or above the minimum-variance volatility.

## The answer above the results

The answer above the results is two to six short sentences built from fixed wording filled with numbers the code has computed; none of it is written by hand or by a language model. The first names the method that earned the most above cash for the risk it took, with its figures after a colon; the second names the steadiest mix. It speaks only for the methods you have ticked, and only for those that have a result. Where the first sentence would pass 25 words, the count of methods that could be computed becomes a sentence of its own, and if that is not enough the best's figures get one too. Two sentences are the usual case; three appear when the best is a portfolio shared by several methods, when several methods tie, or when the long first sentence is split; four appear when a method you ticked has no result and the answer is also in one of those three-sentence forms with a count too long to stay inside the opener (for example, a portfolio shared by two methods, with one other method that could not be computed), or when the best ended below cash (see below); five only when both happen at once. A sixth is possible only when, on top of that, the best put everything in one asset (see below); in the usual case that sentence makes three.

- "Earned the most above cash for the risk it took" means the highest Sharpe ratio among those methods. "Cash" means the risk-free rate, which by default is the US Treasury bill rate described under Data.
- "The steadiest mix" is the one with the lowest volatility, and "swings" is volatility (the answer says so the first time it uses the word).
- Methods whose Sharpe ratio shows the same at two decimals, as in the comparison table, are named together as tied for the most above cash, and a method that did not beat cash is never among them. In the same way, methods whose volatility shows the same at one decimal are named together as the steadiest mixes. One exception: Maximum Sharpe has the highest Sharpe ratio by construction, so when it is among the tied it is named alone, and the others are said to have come close, within 0.01 in Sharpe ratio (the smallest step the table shows). Methods that land on its weights are one portfolio with it, named with it, never as close.
- A comparison says once that it is made looking back: "With hindsight" when all five methods are compared, "Looking back at the 3 methods you selected" (with your own count) when you have ticked only some of them, and, when a method has no result, how many could be computed. The short form "Looking back at the 4 methods you selected, ..." (or "Looking back, ..." with the count in the opening words) is used whenever the sentence stays within 25 words; only when it would pass 25 words does the count become a sentence of its own, as in "Of the 5 methods, 4 could be computed. Looking back, ...". Each is a reminder that the portfolios are built and measured on the same period.
- When none of the methods compared averaged more than cash, the answer says so and names only the steadiest mix.
- When the method named as the best ended the period with less money than cash would have given, a sentence right after its figures says so: what 1 USD in it was worth on the last day (the "Ending value of 1 USD" of the Returns tab), and why: with swings, money grows less than the average return suggests (see Growth per year (compound)). If the money still grew, the figure for cash is given too, in brackets. When several methods tie as the best, it is said only when every one of them ended below cash, with the highest of their ending values ("0.67 USD or less"). The two values are compared as shown, to two decimals, so the answer never sets two equal figures against each other. Nothing is said when the answer names no best (one method, a single asset, or methods that all land on one portfolio).
- When the method named as the best put everything in one asset (its weight shows as 100.0%, which can only happen with no cap), a sentence right after its figures names that asset: "It put everything in AAPL, the asset that did best for its risk." It is said only when that asset has the highest Sharpe ratio of the assets on its own, so "did best for its risk" is measured the same way as for the methods. The name is the ticker of an asset in the results, one that has prices. Nothing is said when the answer names no best, or when several methods are named together as the best.
- What cash would have given is 1 USD earning the risk-free rate on the slider, today's rate held over the whole period, compounded daily on the same days as the average return: $(1 + r_f / P)^{T}$, with $P$ and $T$ as in Growth per year (compound). So cash averages exactly $r_f$ a year, as in the Sharpe ratio. It is not what Treasury bills actually paid during the period.
- When every portfolio compared shows the same lowest volatility (at one decimal), one sentence says they were about equally steady instead of naming them all: "All 5 methods were about equally steady, with swings near 24.7%", or "Both methods ..." when there are two. The count is of the methods compared, those you ticked that have a result.
- Methods whose weights all agree to within 0.0001 percentage points are treated as one portfolio. The answer says the cap is the reason only when those methods, computed again without the cap, would differ.
- Percentages are rounded to one decimal, except the risk-free rate, which is shown with two decimals, as on its slider.

## Numerical tolerances

Minimum variance, maximum Sharpe and the frontier (and with it the target-volatility portfolio) are solved numerically with SciPy's SLSQP routine, so their answers are exact only up to a small tolerance. For the two methods the solver first tries its tightest stopping tolerance, $10^{-12}$, and moves to $10^{-10}$ and then $10^{-8}$ only if it cannot finish at the tighter one, with at most 1,000 iterations each time. The frontier needs dozens of solves for one line, so its points use $10^{-10}$ and then $10^{-8}$, with at most 200 iterations each time. An answer is accepted only if its weights add up to 1 and stay within zero and the cap to within $10^{-8}$; otherwise the method is reported as having no result rather than showing doubtful numbers. Weights smaller than $10^{-8}$ are solver noise and are set to exactly zero, and the rest is rescaled to add up to 1. A frontier point must hit its target return within $10^{-7}$, and a target-volatility portfolio its target volatility within $10^{-6}$. The search for a target-volatility portfolio is limited to 20 steps and to 2,000 evaluations of the portfolio's variance by the solver; if it reaches either limit before finishing, the app says the calculation took too long instead of leaving the page waiting. Risk parity uses its own Newton iteration, stopped at a tolerance of $10^{-10}$.

## Limitations

**No fees, taxes or trading costs.** Every figure is before costs: no commissions, no bid-ask spreads, no fund or management fees, no taxes. A real portfolio would have earned less.

**Survivorship bias.** Only assets that still trade today can be selected. Companies that went bankrupt, were delisted or were taken over are missing, so a set of today's assets looks better over the past than what an investor could have picked from at the time.

**Simplified model assumptions.** The inputs are historical. The optimization is mean-variance, a parametric approach: it summarizes each asset by its mean, its variance and its covariances with the others, and nothing else about how returns are distributed. It treats those historical averages and covariances as if they described the future, which they do only roughly. Return simulation (Monte Carlo, resampling) is not used in this version.

**Sensitivity to the period.** Results are in-sample: the portfolios are built and measured on the same period, so they show what would have worked in that period, which is easier than choosing well in advance. A different period can give quite different weights, above all for maximum Sharpe, which depends on average returns.

## Disclosures

Above the results the app shows a short reminder: "Educational tool. Not investment advice. Past performance does not guarantee future results." The full disclosures are:

1. For educational and informational purposes only. It is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method.
2. The author accepts no responsibility for the use of this tool or for decisions made with it.
3. Past performance does not guarantee future results.
4. Results are hypothetical and in-sample; they are not a forecast.
5. Data comes from a third party (Yahoo Finance through an unofficial library) and may contain errors or delays.
6. No fees, taxes or transaction costs are included.
7. Survivorship bias: only companies listed today are included.
8. The model assumes historical means and covariances represent the future, and results are sensitive to the period chosen.
