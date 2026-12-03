# Portfolio Optimizer

A free, educational web app. You pick a set of assets and compare five ways to build a portfolio from them: equal weight, minimum variance, maximum Sharpe, risk parity and inverse volatility. All five are built and measured side by side on the same price history, so the differences come from the method, not the data.

Live app: https://luiscruz-portfolio-optimizer.streamlit.app/

Educational tool. Not investment advice. Past performance does not guarantee future results. See [Limits](#limits).

![The ready-made example on the Comparison tab: the one-sentence answer, the comparison table and the efficient frontier with each method marked](docs/screenshots/readme-desktop-comparison.png)

![The Risk tab: how much of each portfolio's risk comes from each asset](docs/screenshots/readme-desktop-risk.png)

![The Returns tab: growth of 1 USD for each method over the period](docs/screenshots/readme-desktop-returns.png)

<img src="docs/screenshots/readme-phone.png" alt="The answer and the comparison table on a phone" width="320">

## What you can do with it

- **Start from an example or your own list.** The app opens on a ready-made example, so the first screen is never empty. You can type up to 30 tickers instead, choose 3, 5 or 10 years or exact dates, and set the risk-free rate and the maximum weight per asset.
- **Read the answer first.** One sentence above the results says which method earned the most above cash for the risk it took and which mix was the steadiest.
- **Compare in one table.** Average return, volatility, Sharpe, effective number of holdings, largest weight, and one-day VaR and CVaR, with the strongest value in each row highlighted. Tick the methods you want to see; the whole page follows.
- **Explore the seven tabs:**
  - **Comparison:** the efficient frontier with each method on it, plus optional random portfolios, the capital market line and a target-volatility slider.
  - **Weights:** every asset's weight under every method, as a shaded table.
  - **Risk:** each asset's share of the risk, correlations and concentration.
  - **Inputs:** the average returns, the covariance matrix and the correlation heatmap the methods use.
  - **Data:** statistics for each asset, the daily prices and returns, and CSV downloads.
  - **Returns:** growth of 1 USD for each method, its deepest fall and how long that fall took to recover.
  - **Methodology:** how every number is built, and the full disclosures.
- **Share a link.** Your selection lives in the page address, so a link opens the same view for someone else and survives a reload.
- **Help where you need it.** Each control has a short plain-language explanation, and each method and metric a "Learn more" link to its part of the methodology.

## How the numbers are built

Prices are daily adjusted closes from Yahoo Finance, read through the open-source `yfinance` library, and turned into daily simple returns. From those the app estimates each asset's average return and the covariance between assets (the sample covariance, or Ledoit-Wolf shrinkage under "More options"). Minimum variance, maximum Sharpe and the frontier are solved with SciPy's SLSQP optimizer, long-only, fully invested and under the maximum weight per asset you set. The example opens on a saved copy of its prices, which is also the fallback when Yahoo Finance does not answer. Every result on screen is computed by code.

The full formulas and assumptions are in [docs/methodology.md](docs/methodology.md), also shown in the app's [Methodology tab](https://luiscruz-portfolio-optimizer.streamlit.app/?tab=methodology).

## Limits

The app describes the past. It is a learning tool, and it is worth being clear about what it does not do.

- **For educational and informational purposes only.** It is not investment advice or a recommendation to buy or sell any security, and it does not consider your particular situation. Any securities named are used only to illustrate the method.
- **No responsibility for use.** The author accepts no responsibility for the use of this tool or for decisions made with it.
- **Past performance does not guarantee future results.**
- **Hypothetical and in-sample.** The portfolios are built and measured on the same period, so they show what would have worked then. They are not a forecast.
- **Third-party data.** Prices come from Yahoo Finance through an unofficial library and may contain errors or delays.
- **No costs.** Fees, taxes and trading costs are not included. A real portfolio would have earned less.
- **Survivorship bias.** Only assets that still trade today can be selected, so companies that failed or were delisted are missing.
- **History stands in for the future.** The model treats historical averages and covariances as if they described the future, and results can change a lot with the period chosen, above all for maximum Sharpe.
- **What it accepts.** Stocks, ETFs and cryptocurrencies quoted in US dollars, up to 30 at a time, with at least 60 daily returns in the period. Assets quoted in other currencies are removed with a note.

More detail in [Limitations](docs/methodology.md#limitations), [Known limitations of the data](docs/methodology.md#known-limitations-of-the-data) and [Disclosures](docs/methodology.md#disclosures).

## Run locally

Requires [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run streamlit run app/Home.py
```

## Develop

```
uv sync --group dev
uv run pytest
uv run ruff check
uv run ruff format --check
```

`src/optimizer/` is the calculation package and never imports Streamlit; `app/` is the Streamlit screen.

## About

I'm Luis Cruz, a CFA charterholder. I built this app to be checked: every result comes from code, and the Methodology tab shows the data, the assumptions and what the model leaves out.

I built it with Claude Code agents, working from a written plan. Each part of the build passed an independent review before it was merged. Where a part computes figures, the review recomputed them separately. The plan, the reviews and the tests are in this repo.

[LinkedIn](https://www.linkedin.com/in/joseluiscruzbalderas/)

## License

MIT. See [LICENSE](LICENSE).
