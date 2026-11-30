# Portfolio Optimizer

A free, educational web app to pick a set of stocks and compare five ways to build a portfolio: equal weight, minimum variance, maximum Sharpe, risk parity and inverse volatility. Educational only, not investment advice.

Live app: https://luiscruz-portfolio-optimizer.streamlit.app/

## Run locally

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

License: MIT.
