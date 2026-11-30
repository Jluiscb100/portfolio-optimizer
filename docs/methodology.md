# Methodology

This page explains how every number in the app is built. It starts with the five methods, one section each, and then covers the data, each metric, the charts, the limits and the disclosures. Each part begins in plain words; the formulas come after, for readers who want them.

You pick a set of assets and a period. The app downloads their prices, measures how each asset behaved over that period (its average return, how much it moved, and how the assets moved together) and builds five portfolios from those measurements, each with a different rule. It does not forecast, it does not simulate possible futures, and it does not tell you what to buy. Everything on the screen describes the period you chose.

Every portfolio follows the same three rules: no short selling (every weight is zero or more), fully invested (the weights add up to 100%), and no asset above the maximum weight you set (the cap).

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

$$\min_{w} \; w^\top \Sigma w \quad \text{subject to} \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

## Maximum Sharpe

Maximum Sharpe looks for the mix with the most return for the risk it takes.

**The idea.** Any return above what cash earns has to be paid for with risk. This method measures that price as average return above the risk-free rate divided by volatility, and picks the mix where it is best.

**When it works well, and its main weakness.** It gives the best trade-off between return and risk over the period you chose. Its weakness is that it leans hardest on historical average returns, the least reliable input, so a small change in the period can move its weights a lot. If no portfolio within the cap has an average return above the risk-free rate, this method has no answer and the app says so.

### Maximum Sharpe: formula

With $\mu$ the average returns and $r_f$ the risk-free rate:

$$\max_{w} \; \frac{w^\top \mu - r_f}{\sqrt{w^\top \Sigma w}} \quad \text{subject to} \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

## Risk parity

Risk parity sets the weights so that each asset adds the same amount of risk.

**The idea.** Splitting money equally is not the same as splitting risk equally: one volatile asset can account for most of a portfolio's swings. Risk parity gives calm assets more weight and volatile ones less, taking into account how they move together, until every asset contributes the same share of the total risk. It does not use average returns.

**When it works well, and its main weakness.** It works well for spreading risk rather than money, and it tends to stay diversified. Its weakness is that it accepts whatever return comes with that spread, and it treats all risk as equally worth taking.

When the cap gets in the way: capped assets stay at the cap, and the free assets share risk equally among themselves. The app then reports how far the contributions are from equal.

### Risk parity: formula

Asset $i$'s contribution to the portfolio's variance is $w_i (\Sigma w)_i$. The code solves

$$\min_{w} \; \tfrac{1}{2} w^\top \Sigma w - \lambda \sum_i \ln w_i \quad \text{subject to} \quad 0 < w_i \le w_{\max}$$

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

The slider starts at 30%, or at $1/N$ plus 5 percentage points when that is larger (never above 100%), rounded to a whole percent.

## Data

Prices are daily adjusted closing prices from Yahoo Finance, read through the open-source `yfinance` library. "Adjusted" means dividends and stock splits are already included, so a price series reflects what a holder actually earned. The library is unofficial and the data may contain errors or delays.

**Which assets are accepted.** This version accepts stocks, ETFs and cryptocurrencies quoted in US dollars. Indices, futures, currency pairs and mutual funds are not supported, and an asset quoted in another currency is removed with a note saying so, because mixing currencies without converting them would give wrong returns and wrong covariances. If Yahoo Finance cannot confirm what an asset is or which currency it is quoted in, the asset is kept and a warning is shown.

**How the data is cleaned.** The same rules apply every time:

1. **Full history.** An asset whose first price is more than 7 days after the start of your period does not cover the period and is removed. The 7 days allow for weekends and holidays.
2. **A common calendar.** The dates used are those on which more than half of the remaining assets have a price. This keeps one asset that trades on other days, such as a cryptocurrency next to stocks, from distorting the rest. Dates outside that calendar are left out.
3. **Missing data.** An asset with no price on more than 5% of those dates is removed.
4. **Nothing is filled in.** If a remaining asset has no price on a date, that date is removed for every asset. No price is ever estimated, carried forward or interpolated.

After these steps all assets share exactly the same dates. Whenever an asset or a date is removed, the app tells you which one and why.

**The saved fallback.** If Yahoo Finance does not answer, the app uses a saved copy of the prices for its ready-made example and says so on screen. The saved copy only covers the example's assets.

**The risk-free rate.** The default is the latest yield of the 13-week US Treasury bill as published by Yahoo Finance, shown with its date. If it cannot be downloaded, a saved value is used, also with its date. You can change the rate with the slider.

### Known limitations of the data

- The app follows Yahoo Finance's own label for what an asset is. It accepts anything Yahoo reports as an equity, an ETF or a cryptocurrency quoted in US dollars, so some things that are not ordinary stocks come through as equities, for example closed-end funds and business development companies, and are accepted in this version.
- How Yahoo labels warrants, units and exchange-traded notes has not been checked against live examples, so the app's behaviour for those is not confirmed.
- Only companies and funds that exist today can be downloaded. See survivorship bias in the disclosures.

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

$$r_{p,t} = \sum_{i=1}^{N} w_i \, r_{i,t}$$

That is not true of logarithmic returns, which add up neatly over time but not across assets. Since everything here is about combining assets into a portfolio, simple returns are the consistent choice: the portfolio's average return and volatility follow from the assets' numbers with no approximation.

**Average return of each asset.** The historical average of its daily returns over the period, annualized by multiplying by 252 (the usual count of trading days in a year). With $T$ daily returns:

$$\mu_i = 252 \times \frac{1}{T} \sum_{t=1}^{T} r_{i,t}$$

The optimization uses this average as the asset's expected return. It is a description of the past, not a forecast, and it is the least reliable of the inputs: a few unusual months can move it a lot.

**Covariance.** How much each asset moves, and how the assets move together. The default is the sample covariance of the daily returns, with divisor $T - 1$, annualized by multiplying by 252:

$$\Sigma_{ij} = 252 \times \frac{1}{T-1} \sum_{t=1}^{T} \left(r_{i,t} - \bar{r}_i\right)\left(r_{j,t} - \bar{r}_j\right)$$

An asset's volatility is $\sigma_i = \sqrt{\Sigma_{ii}}$.

**The Ledoit-Wolf option.** Under "More options" you can switch the covariance to the Ledoit-Wolf estimator. It blends the sample covariance with a much simpler one (every asset with the same variance and no co-movement), in a proportion chosen from the data. The result is less sensitive to noise, which helps most when there are many assets and a short period. The app uses scikit-learn's implementation, which computes the covariance with divisor $T$ rather than $T - 1$; it is annualized with 252 in the same way.

**Annualizing with 252.** Averages and covariances are multiplied by 252, so volatilities are multiplied by $\sqrt{252}$. The average return is annualized by simple multiplication, without compounding. The same 252 is used for every asset, including assets that trade every day of the year.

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

### Effective N

How many equal-sized holdings the mix is worth. $N$ assets held in equal shares give exactly $N$; if one asset holds almost everything the number falls towards 1.

$$N_{\text{eff}} = \frac{1}{\sum_i w_i^2}$$

### Largest weight

The share of money in the biggest single holding, $\max_i w_i$. The app also computes the top 3 weight, the three biggest holdings together.

### 1-day VaR (95%)

On 1 day in 20, the loss was at least this much. It comes from the portfolio's actual daily returns over the period (the weighted sum of its assets' simple returns each day, with the weights held constant): it is the loss at the 5% point of those returns, sorted from worst to best. With $q_{5\%}$ that 5% quantile:

$$\text{VaR}_{95\%} = -\,q_{5\%}$$

### 1-day CVaR (95%)

The average loss on those worst days, the worst 1 in 20 of the period.

$$\text{CVaR}_{95\%} = -\,\big(\text{average of } r_{p,t} \text{ over the days with } r_{p,t} \le q_{5\%}\big)$$

Both VaR and CVaR are losses shown as positive numbers, over one day. This is the historical method: no distribution is assumed, the days of the period are simply counted. They say what happened in this period, not what the worst case could be.

### Risk contribution

The share of the portfolio's variance that comes from each asset. The shares add up to 100%. A share can be negative: that asset lowers the portfolio's risk, because it tends to move against the others.

$$RC_i = \frac{w_i (\Sigma w)_i}{w^\top \Sigma w}$$

### Correlation

How closely two assets move together, from $-1$ (opposite) to $1$ (as one).

$$\rho_{ij} = \frac{\Sigma_{ij}}{\sigma_i \sigma_j}$$

### Statistics for each asset

The Data tab shows each asset on its own: its annualized average return and volatility, its worst and best single day, the coefficient of variation (volatility divided by average return) and its own Sharpe ratio.

## The efficient frontier

The efficient frontier is the line of best possible trade-offs: for each level of average return, the portfolio with the lowest volatility that the rules allow. No portfolio can sit above and to the left of it.

It runs from the minimum-variance portfolio up to the portfolio with the highest average return the cap allows (the best assets filled to the cap). Each point of the line is the solution of

$$\min_{w} \; w^\top \Sigma w \quad \text{subject to} \quad w^\top \mu = \mu^{*}, \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

for one level of average return $\mu^{*}$, and the points are joined with straight segments. The app starts with 11 levels equally spaced in average return and then adds a point in the middle of every segment, again and again where the line bends, until no straight segment is further from the true curve than 0.5% of the line's width in volatility. A typical line has 30 to 60 points. When maximum Sharpe has an answer, that portfolio is itself one of the points, so its marker sits exactly on the line.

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

## The target-risk portfolio

The slider in the Comparison tab lets you choose a volatility and shows the best portfolio for it. "Best" means the highest average return at that volatility, long-only and without borrowing. Two answers are shown when both exist.

**With cash.** Call the volatility of the maximum-Sharpe portfolio $\sigma_T$ and your target $\sigma^{*}$.

- Below $\sigma_T$: hold a share $y = \sigma^{*} / \sigma_T$ in the maximum-Sharpe portfolio and $1 - y$ in cash. This is the point of the capital market line at your target, with average return $r_f + S_{\max} \times \sigma^{*}$.
- At $\sigma_T$: the maximum-Sharpe portfolio itself, with no cash.
- Above $\sigma_T$: going further along the line would need borrowing, so the best you can hold is the fully invested portfolio described next, with no cash.

**Fully invested.** The point of the efficient frontier with that volatility, which is the highest average return any fully invested portfolio can have without being more volatile than the target:

$$\max_{w} \; w^\top \mu \quad \text{subject to} \quad \sqrt{w^\top \Sigma w} \le \sigma^{*}, \quad \sum_i w_i = 1, \quad 0 \le w_i \le w_{\max}$$

The code finds it by searching along the frontier for the average return whose lowest-volatility portfolio has exactly the target volatility. This portfolio exists only from the minimum-variance volatility upwards, since no fully invested mix of these assets is steadier than that.

Below $\sigma_T$ the mix with cash has the higher average return of the two; from $\sigma_T$ upwards they are the same portfolio. The cap applies to the invested portion only (each asset's weight within the portfolio of assets, not its share of the total once cash is included), and below the maximum-Sharpe volatility the target-risk portfolio is the maximum-Sharpe portfolio plus cash, as the capital market line shows.

The slider goes from zero (everything in cash) to the volatility of the highest-return portfolio, the right end of the frontier. When maximum Sharpe has no answer, holding cash never helps, and the slider starts at the minimum-variance volatility instead.

## The sentence above the results

The sentence above the results is built from fixed wording filled with numbers the code has computed; none of it is written by hand or by a language model. It speaks only for the methods you have ticked, and only for those that have a result.

- "Earned the most above cash for the risk it took" means the highest Sharpe ratio among those methods. "Cash" means the risk-free rate, which by default is the US Treasury bill rate described under Data.
- "The steadiest mix" is the one with the lowest volatility, and "swings" is volatility.
- "With hindsight", or "Looking back at the methods you selected" when you have ticked only some of them, is a reminder that the portfolios are built and measured on the same period.
- Methods whose weights agree to within 0.0001% are treated as one portfolio. The sentence says the cap is the reason only when those methods, computed again without the cap, would differ.
- Percentages are rounded to one decimal.

## Numerical tolerances

Minimum variance, maximum Sharpe and the frontier (and with it the target-risk portfolio) are solved numerically with SciPy's SLSQP routine, so their answers are exact only up to a small tolerance. For the two methods the solver first tries its tightest stopping tolerance, $10^{-12}$, and moves to $10^{-10}$ and then $10^{-8}$ only if it cannot finish at the tighter one, with at most 1,000 iterations each time. The frontier needs dozens of solves for one line, so its points use $10^{-10}$ and then $10^{-8}$, with at most 200 iterations each time. An answer is accepted only if its weights add up to 1 and stay within zero and the cap to within $10^{-8}$; otherwise the method is reported as having no result rather than showing doubtful numbers. Weights smaller than $10^{-8}$ are solver noise and are set to exactly zero, and the rest is rescaled to add up to 1. A frontier point must hit its target return within $10^{-7}$, and a target-risk portfolio its target volatility within $10^{-6}$. The search for a target-risk portfolio stops after 20 solves; if it has not finished by then, the app says the calculation took too long instead of leaving the page waiting. Risk parity uses its own Newton iteration, stopped at a tolerance of $10^{-10}$.

## Limitations

The inputs are historical. The optimization is mean-variance, a parametric approach: it summarizes each asset by its mean, its variance and its covariances with the others, and nothing else about how returns are distributed. Return simulation (Monte Carlo, resampling) is not used in this version. Results are in-sample: the portfolios are built and measured on the same period, so they show what would have worked in that period, which is easier than choosing well in advance.

## Disclosures

Above the results the app shows a short reminder: "Educational tool. Not investment advice. Past performance does not guarantee future results." The full disclosures are:

1. For educational and informational purposes only; not investment advice or a recommendation to buy or sell any security.
2. The author accepts no responsibility for the use of this tool or for decisions made with it.
3. Past performance does not guarantee future results.
4. Results are hypothetical and in-sample; they are not a forecast.
5. Data comes from a third party (Yahoo Finance through an unofficial library) and may contain errors or delays.
6. No fees, taxes or transaction costs are included.
7. Survivorship bias: only companies listed today are included.
8. The model assumes historical means and covariances represent the future, and results are sensitive to the period chosen.
